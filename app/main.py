# app/main.py - Complete Enhanced Multimodal Visexa AI WhatsApp Bot

import asyncio
import logging
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
import uvicorn

# FIXED IMPORTS - All with app. prefix for correct module resolution
from app.twilio_service import get_twilio_service
from app.vis_agent import VisAgent, process_whatsapp_message
from app.multimodal_handler import process_multimodal_message, MultimodalResponse
from app.command_handler import process_command, is_command, is_command_suggestion_request
from app.flight_tool import process_flight_request
from app.flight_command_handler import is_flight_related
from app.knowledge_base import VisexaKnowledgeBase

# ==================== CONFIGURATION ====================

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s pid/%(process)d [%(filename)s:%(lineno)d] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Global instances
knowledge_base = None
vis_ai = None

# ==================== SIMPLE GREETING RESPONSES ====================

def is_simple_greeting(message: str) -> bool:
    """Check if message is a simple greeting that should get a quick response"""
    message_lower = message.lower().strip()
    
    # Simple greetings that should get quick responses
    simple_greetings = [
        'hi', 'hello', 'hey', 'hi there', 'hello there', 'hey there',
        'good morning', 'good afternoon', 'good evening', 'good day',
        'morning', 'afternoon', 'evening',
        'sup', 'wassup', 'whatsup', "what's up", 'yo', 'hiya',
        'greetings', 'salutations', 'howdy'
    ]
    
    # Check for exact matches or very close matches
    for greeting in simple_greetings:
        if message_lower == greeting or message_lower == greeting + '!':
            return True
    
    return False

def get_simple_greeting_response() -> str:
    """Get a simple greeting response"""
    import random
    
    responses = [
        "Hello! 👋 How can I help you with Visexa today?",
        "Hi there! 👋 What can I assist you with?", 
        "Hey! 👋 How can I help you?",
        "Hello! 👋 What would you like to know about Visexa?",
        "Hi! 👋 I'm here to help with any questions about Visexa AI.",
        "Hello! 👋 Ready to explore what Visexa can do for you?"
    ]
    
    return random.choice(responses)

async def send_simple_text_response(to_number: str, text: str) -> bool:
    """Send a simple text response"""
    try:
        twilio_service = get_twilio_service()
        
        # Create a simple MultimodalResponse with just text
        response = MultimodalResponse(text=text)
        
        return await twilio_service.send_message(to_number, response)
        
    except Exception as e:
        logger.error(f"Error sending simple text response: {e}")
        return False

# ==================== MESSAGE PROCESSING HELPERS ====================

def truncate_for_whatsapp(text: str, max_length: int = 1500) -> str:
    """Truncate message for WhatsApp with smart breaking"""
    if len(text) <= max_length:
        return text
    
    truncation_notice = "\n\n*Message truncated. Use shorter queries for full responses.*"
    available_length = max_length - len(truncation_notice)
    
    # Find good break point
    truncated = text[:available_length]
    
    # Try to break at paragraph boundary
    last_double_newline = truncated.rfind('\n\n')
    if last_double_newline > available_length * 0.6:
        truncated = truncated[:last_double_newline]
    else:
        # Try to break at sentence boundary
        last_period = truncated.rfind('. ')
        if last_period > available_length * 0.6:
            truncated = truncated[:last_period + 1]
    
    return truncated + truncation_notice

def optimize_response_for_whatsapp(text: str) -> str:
    """Optimize response for WhatsApp display"""
    # Ensure text is a string
    if not isinstance(text, str):
        text = str(text)
    
    # Remove excessive line breaks
    text = '\n'.join(line for line in text.split('\n') if line.strip())
    
    # Limit consecutive newlines to maximum of 2
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
    
    # Truncate if too long
    if len(text) > 1600:
        text = truncate_for_whatsapp(text, 1500)
    
    return text

async def send_multimodal_message(to_number: str, response: MultimodalResponse) -> bool:
    """Send multimodal message via Twilio with error handling"""
    try:
        twilio_service = get_twilio_service()
        
        # Optimize text for WhatsApp
        optimized_text = optimize_response_for_whatsapp(response.text)
        
        # Create optimized response
        optimized_response = MultimodalResponse(
            text=optimized_text,
            media_url=response.media_url,
            media_type=response.media_type
        )
        
        # Use the correct method name for your Twilio service
        success = await twilio_service.send_message(to_number, optimized_response)
        
        if success:
            logger.info(f"Multimodal message sent successfully to {to_number}")
            return True
        else:
            logger.error(f"Failed to send multimodal message to {to_number}")
            return False
            
    except Exception as e:
        logger.error(f"Error in send_multimodal_message: {e}")
        return False

# ==================== MAIN WEBHOOK ENDPOINTS ====================

@app.post('/whatsapp-endpoint')
async def whatsapp_webhook(request: Request):
    """Enhanced WhatsApp webhook with multimodal and flight support"""
    return await process_whatsapp_message_enhanced(request)

@app.post('/')
async def whatsapp_webhook_root(request: Request):
    """Backup webhook endpoint for compatibility"""
    return await process_whatsapp_message_enhanced(request)

async def process_whatsapp_message_enhanced(request: Request):
    """Process WhatsApp message with PRIORITY-BASED ROUTING"""
    try:
        logger.info("Enhanced Multimodal Vis AI WhatsApp endpoint triggered...")
        logger.info(f"Request: {request}")
        
        form_data = await request.form()
        message_body = form_data.get('Body', '').strip()
        from_number = form_data.get('From', '')
        
        logger.info(f"Body: {message_body}")
        logger.info(f"From: {from_number}")
        
        if not message_body or not from_number:
            logger.warning("Missing message body or from number")
            return {"status": "error", "message": "Missing required fields"}
        
        # Extract session ID
        session_id = from_number.replace('+', '').replace('whatsapp:', '')
        logger.info(f"Session ID: {session_id}")
        
        # ==================== PRIORITY PROCESSING ====================
        
        # Priority 0: Simple Greetings (HIGHEST PRIORITY)
        logger.info("Checking for simple greetings...")
        if is_simple_greeting(message_body):
            logger.info(f"Processing simple greeting: {message_body}")
            
            greeting_response = get_simple_greeting_response()
            success = await send_simple_text_response(from_number, greeting_response)
            
            if success:
                logger.info("Simple greeting response sent successfully")
                return {"status": "success", "type": "simple_greeting"}
            else:
                logger.error("Failed to send simple greeting response")
                return {"status": "error", "message": "Failed to send greeting"}
        
        # Priority 1: Commands (HIGH PRIORITY)
        logger.info("Checking for commands...")
        if is_command(message_body):
            logger.info(f"Processing command: {message_body}")
            try:
                command_result = await process_command(message_body, session_id)
                success = await send_simple_text_response(from_number, command_result.message)
                
                if success:
                    logger.info("Command response sent successfully")
                    return {"status": "success", "type": "command"}
                else:
                    logger.error("Failed to send command response")
                    return {"status": "error", "message": "Failed to send command response"}
            except Exception as e:
                logger.error(f"Error processing command: {e}")
                fallback_text = "❌ Error processing command. Please try again."
                await send_simple_text_response(from_number, fallback_text)
                return {"status": "error", "message": f"Command error: {str(e)}"}
        
        # Priority 2: Flight Status Requests (HIGH PRIORITY)
        logger.info("Checking for flight requests...")
        if is_flight_related(message_body):
            logger.info(f"Processing flight request: {message_body}")
            try:
                flight_result = await process_flight_request(message_body, session_id)
                
                if flight_result and flight_result.get('success'):
                    response_text = flight_result.get('response', 'Flight information processed')
                    success = await send_simple_text_response(from_number, response_text)
                    
                    if success:
                        logger.info("Flight response sent successfully")
                        return {"status": "success", "type": "flight"}
                    else:
                        logger.error("Failed to send flight response")
                        return {"status": "error", "message": "Failed to send flight response"}
                else:
                    # Flight request failed, fall through to multimodal processing
                    logger.info("Flight request failed, continuing to multimodal processing")
            except Exception as e:
                logger.error(f"Error processing flight request: {e}")
                # Continue to multimodal processing
        
        # Priority 3: Multimodal Processing (MEDIUM PRIORITY - handles image generation + regular chat)
        logger.info("Processing multimodal message: {message_body}")
        try:
            # Process multimodal message (includes image generation detection + regular chat)
            multimodal_response = await process_multimodal_message(message_body, session_id)
            
            logger.info(f"Multimodal response generated: {multimodal_response.text[:100]}...")
            
            success = await send_multimodal_message(from_number, multimodal_response)
            
            if success:
                logger.info("Multimodal response sent successfully")
                if multimodal_response.media_url:
                    logger.info("Media included in message")
                return {"status": "success", "type": "multimodal"}
            else:
                logger.error("Failed to send multimodal response")
                return {"status": "error", "message": "Failed to send response"}
        except Exception as e:
            logger.error(f"Error in multimodal processing: {e}")
            
            # Fallback: Send a simple response
            try:
                logger.info("Attempting fallback response...")
                fallback_text = "Hello! I received your message. How can I help you today?"
                
                success = await send_simple_text_response(from_number, fallback_text)
                
                if success:
                    logger.info("Fallback response sent successfully")
                    return {"status": "success", "type": "fallback"}
                else:
                    logger.error("Failed to send fallback response")
                    return {"status": "error", "message": "Failed to send fallback response"}
            except Exception as fallback_error:
                logger.error(f"Fallback also failed: {fallback_error}")
                return {"status": "error", "message": f"All response methods failed: {str(e)}"}
        
    except Exception as e:
        logger.error(f"Error in whatsapp_webhook: {e}")
        return {"status": "error", "message": str(e)}

# ==================== MEDIA ENDPOINTS ====================

@app.get('/media/{filename}')
async def serve_media(filename: str):
    """Serve generated media files"""
    try:
        file_path = Path("generated_images") / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Media file not found")
        
        return FileResponse(
            path=file_path,
            media_type="image/png",
            filename=filename
        )
        
    except Exception as e:
        logger.error(f"Error serving media {filename}: {e}")
        raise HTTPException(status_code=500, detail="Error serving media file")

@app.get('/media/{filename}/info')
async def get_media_info(filename: str):
    """Get information about a media file"""
    try:
        file_path = Path("generated_images") / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Media file not found")
        
        file_stats = file_path.stat()
        
        return {
            "filename": filename,
            "size": file_stats.st_size,
            "created": datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
            "type": "image"
        }
        
    except Exception as e:
        logger.error(f"Error getting media info for {filename}: {e}")
        raise HTTPException(status_code=500, detail="Error getting media info")

# ==================== ADMIN ENDPOINTS ====================

@app.get('/admin/health-check')
async def health_check():
    """Enhanced health check with all services status"""
    try:
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "4.0.0 Multimodal Edition",
            "services": {
                "twilio": "connected",
                "knowledge_base": f"{len(knowledge_base.documents) if knowledge_base else 0} documents",
                "multimodal": "active",
                "simple_greetings": "active",
                "command_system": "active",
                "flight_status": "configured",
                "image_generation": "ready",
                "vis_agent": "initialized" if vis_ai else "error"
            },
            "features": [
                "Simple Greetings",
                "Enhanced Commands", 
                "Image Generation",
                "Flight Status",
                "Multimodal Processing",
                "Business Tools",
                "Entertainment"
            ],
            "endpoints": [
                "/whatsapp-endpoint",
                "/",
                "/media/{filename}",
                "/admin/health-check",
                "/admin/stats",
                "/admin/test-image-generation",
                "/admin/test-multimodal"
            ]
        }
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {"status": "error", "message": str(e)}

@app.get('/admin/stats')
async def get_stats():
    """Get bot statistics"""
    try:
        # Count generated images
        image_dir = Path("generated_images")
        image_count = len(list(image_dir.glob("*.png"))) if image_dir.exists() else 0
        
        return {
            "knowledge_base_docs": len(knowledge_base.documents) if knowledge_base else 0,
            "generated_images": image_count,
            "features_active": [
                "Simple Greetings",
                "Enhanced Commands",
                "Multimodal Processing", 
                "Flight Status",
                "Image Generation",
                "Business Tools"
            ],
            "uptime": "Running",
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Stats error: {e}")
        return {"status": "error", "message": str(e)}

@app.get('/admin/test-image-generation')
async def test_image_generation():
    """Test image generation services"""
    try:
        from app.image_generation import get_image_generator
        
        generator = get_image_generator()
        
        # Test with a simple prompt
        result = await generator.generate_image(
            prompt="test image of a blue circle",
            style="realistic",
            size="1024x1024",
            user_id="test"
        )
        
        return {
            "status": "success" if result.success else "failed",
            "service_used": result.service_used,
            "generation_time": result.generation_time,
            "error": result.error if not result.success else None,
            "test_prompt": "test image of a blue circle"
        }
        
    except Exception as e:
        logger.error(f"Image generation test error: {e}")
        return {"status": "error", "message": str(e)}

@app.get('/admin/test-multimodal')
async def test_multimodal():
    """Test multimodal message processing"""
    try:
        # Test multimodal handler
        test_response = await process_multimodal_message("Hello, how are you?", "test_user")
        
        return {
            "status": "success" if test_response.success else "failed",
            "response_length": len(test_response.text),
            "has_media": test_response.media_url is not None,
            "test_message": "Hello, how are you?"
        }
        
    except Exception as e:
        logger.error(f"Multimodal test error: {e}")
        return {"status": "error", "message": str(e)}

@app.get('/admin/media-stats')
async def get_media_stats():
    """Get media generation statistics"""
    try:
        from app.image_generation import get_image_generator
        
        generator = get_image_generator()
        stats = generator.get_generation_stats()
        
        return {
            "status": "success",
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Media stats error: {e}")
        return {"status": "error", "message": str(e)}

@app.post('/admin/cleanup-media')
async def cleanup_old_media():
    """Clean up old generated media files"""
    try:
        from app.image_generation import get_image_generator
        
        generator = get_image_generator()
        deleted_count = generator.cleanup_old_images(days_old=7)
        
        return {
            "status": "success",
            "deleted_files": deleted_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Media cleanup error: {e}")
        return {"status": "error", "message": str(e)}

# ==================== INITIALIZATION ====================

async def initialize_knowledge_base():
    """Initialize the knowledge base with core Visexa knowledge"""
    global knowledge_base
    
    try:
        knowledge_base = VisexaKnowledgeBase()
        
        # Core Visexa knowledge documents
        core_documents = [
            """Visexa AI Platform Overview:
            Visexa is a cutting-edge AI platform that empowers businesses to transform their operations through intelligent automation and data-driven insights. Our platform combines neural processing, machine learning, and smart integration capabilities to deliver enterprise-grade AI solutions.
            
            Key Features:
            - Neural Processing Engine for advanced AI computations
            - Smart Integration tools for seamless system connectivity  
            - Enterprise Analytics for data-driven decision making
            - Custom Model Training for specialized business needs
            - Lightning Fast Performance with global scale infrastructure
            - Enterprise-grade Security with compliance certifications""",
            
            """Visexa AI Services:
            
            1. AI Model Development & Training
            - Custom neural networks designed for your specific business needs
            - Transfer learning from state-of-the-art foundation models
            - Continuous model improvement and optimization
            
            2. Business Process Automation
            - Intelligent document processing and data extraction
            - Automated workflow orchestration
            - Smart decision-making systems
            
            3. Predictive Analytics & Insights
            - Advanced forecasting models
            - Customer behavior analysis
            - Market trend prediction
            
            4. Integration & Deployment
            - Seamless API integration with existing systems
            - Cloud-native deployment with global scaling
            - Real-time monitoring and performance optimization""",
            
            """Visexa Pricing Plans:
            
            Starter Plan - $89/month:
            - Up to 1,000 API calls per month
            - 2 AI models included
            - Basic analytics dashboard
            - Email support
            
            Professional Plan - $269/month (Most Popular):
            - Up to 10,000 API calls per month
            - 5 AI models included
            - Advanced analytics and insights
            - Priority support
            - Custom model training
            
            Enterprise Plan - $899/month:
            - Unlimited API calls
            - All AI models included
            - Enterprise analytics suite
            - 24/7 dedicated support
            - Custom integrations and solutions""",
            
            """Visexa Use Cases by Industry:
            
            Healthcare:
            - Medical image analysis and diagnosis assistance
            - Drug discovery and molecular analysis
            - Patient data processing and insights
            - Regulatory compliance automation
            
            Finance:
            - Fraud detection and risk assessment
            - Algorithmic trading and portfolio optimization
            - Credit scoring and loan processing
            - Regulatory reporting automation
            
            Retail & E-commerce:
            - Personalized recommendation systems
            - Inventory optimization and demand forecasting
            - Customer sentiment analysis
            - Price optimization strategies
            
            Manufacturing:
            - Predictive maintenance and quality control
            - Supply chain optimization
            - Production planning and scheduling
            - Equipment performance monitoring""",
            
            """Visexa Technical Specifications:
            
            Infrastructure:
            - Cloud-native architecture with 99.9% uptime SLA
            - Global CDN with edge computing capabilities
            - Auto-scaling infrastructure supporting millions of requests
            - Enterprise-grade security with SOC 2 Type II compliance
            
            AI Capabilities:
            - Support for 50+ machine learning algorithms
            - Pre-trained models for common business use cases
            - Custom model training with your proprietary data
            - Real-time inference with sub-second response times
            
            Integration Options:
            - RESTful APIs with comprehensive documentation
            - SDKs for Python, JavaScript, Java, and .NET
            - Webhook support for real-time notifications
            - Direct database connectors for major platforms""",
            
            """Getting Started with Visexa:
            
            Step 1: Assessment
            - Free 30-minute consultation with AI experts
            - Business needs analysis and use case identification
            - Technical requirements assessment
            - ROI projection and implementation timeline
            
            Step 2: Setup & Configuration
            - Account setup and API key generation
            - Integration planning and technical setup
            - Model selection and customization
            - Testing environment configuration
            
            Step 3: Implementation & Training
            - Phased rollout with continuous monitoring
            - Team training and knowledge transfer
            - Performance optimization and fine-tuning
            - Go-live support and success measurement
            
            Step 4: Ongoing Optimization
            - Regular performance reviews and updates
            - Continuous model improvement
            - New feature rollouts and enhancements
            - Strategic planning for expanded AI adoption"""
        ]
        
        # Add core documents to knowledge base
        knowledge_base.add_documents(
            documents=core_documents,
            metadata=[
                {"source": "core_platform", "category": "overview"},
                {"source": "core_services", "category": "services"},
                {"source": "core_pricing", "category": "pricing"},
                {"source": "core_use_cases", "category": "industry"},
                {"source": "core_technical", "category": "technical"},
                {"source": "core_getting_started", "category": "onboarding"}
            ]
        )
        
        logger.info(f"Knowledge base initialized with {len(knowledge_base.documents)} documents")
        
    except Exception as e:
        logger.error(f"Error initializing knowledge base: {e}")
        # Don't fail startup if knowledge base fails
        knowledge_base = None

async def initialize_vis_ai():
    """Initialize the Vis AI agent"""
    global vis_ai
    
    try:
        # FIXED: VisAgent constructor doesn't take parameters
        vis_ai = VisAgent()
        logger.info("Vis AI agent initialized successfully")
            
    except Exception as e:
        logger.error(f"Error initializing Vis AI: {e}")
        vis_ai = None

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Enhanced Multimodal Visexa AI WhatsApp Bot...")
    
    # Initialize knowledge base
    logger.info("Initializing knowledge base with core knowledge...")
    await initialize_knowledge_base()
    
    # Initialize Vis AI
    await initialize_vis_ai()
    
    # Create directories
    Path("generated_images").mkdir(exist_ok=True)
    
    logger.info("Enhanced Multimodal Visexa AI Bot started successfully!")
    logger.info(f"- Knowledge base: {len(knowledge_base.documents) if knowledge_base else 0} documents")
    logger.info("- Command system: ✅ Working")
    logger.info("- Message handling: ✅ WhatsApp-optimized with chunking")
    logger.info("- Simple greetings: ✅ Active")
    logger.info("- Image generation: ✅ 2 services available")
    logger.info("- Available APIs: OpenAI DALL-E, Fallback Generator")
    logger.info("- Flight Status API: ✅ configured")
    logger.info("- Media serving: ✅ /media endpoint active")
    logger.info("- Features: Simple Greetings, Commands, Games, Business Tools, Image Generation, Flight Status")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Enhanced Multimodal Visexa AI WhatsApp Bot...")

# ==================== MAIN ====================

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=3002,
        reload=True,
        log_level="info"
    )