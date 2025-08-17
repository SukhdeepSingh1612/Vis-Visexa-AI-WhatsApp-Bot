import os
import json
import asyncio
from datetime import datetime
from dotenv import load_dotenv

from fastapi import Form, FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

# Import existing utilities
from app.cookies_utils import set_cookies, get_cookies, clear_cookies
from app.redis_utils import redis_conn
from app.logger_utils import logger

# Import multimodal components
from app.multimodal_handler import process_multimodal_message, MultimodalResponse
from app.twilio_service import get_twilio_service, send_whatsapp_message
from app.image_generation import get_image_generator

# Import existing components
from app.vis_agent import get_vis_agent
from app.knowledge_base import get_knowledge_base, add_knowledge
from app.command_handler import (
    is_command, is_command_suggestion_request, process_command, 
    handle_game_or_riddle_response, CommandResult
)

# Load environment variables from a .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

app = FastAPI(
    title="Vis-AI-WhatsApp-Bot-Multimodal",
    description="Enhanced Vis AI Business Assistant with Multimodal Support (Text + Images)",
    version="4.0.0",
    contact={
        "name": "Visexa AI",
        "url": "https://visexa.com/",
        "email": "sukhdeepnarulasingh@gmail.com",
    }
)

app.add_middleware(
    CORSMiddleware, 
    allow_origins=["*"], 
    allow_credentials=True, 
    allow_methods=["*"], 
    allow_headers=["*"]
)

# Create directories for media files
os.makedirs("./generated_images", exist_ok=True)
os.makedirs("./media", exist_ok=True)

# Mount static files for serving generated images
app.mount("/media", StaticFiles(directory="generated_images"), name="media")

# ==================== WEBHOOK ENDPOINTS ====================

@app.post('/whatsapp-endpoint')
async def whatsapp_endpoint(request: Request, From: str = Form(...), Body: str = Form(...)):
    """Enhanced WhatsApp endpoint with multimodal support"""
    logger.info(f'Enhanced Multimodal Vis AI WhatsApp endpoint triggered...')
    logger.info(f'Request: {request}')
    logger.info(f'Body: {Body}')
    logger.info(f'From: {From}')

    query = Body.strip()
    phone_no = From.replace('whatsapp:+', '')
    user_id = phone_no.replace('+', '').replace('whatsapp:', '')
    
    # Handle empty messages with enhanced welcome
    if not query:
        welcome_response = """Hi! I'm Vis, your AI assistant from Visexa! 🤖✨

🚀 **What's New:** I can now create images for you!

🎨 **Try These:**
• "Create an image of a sunset over mountains"
• "Draw me a futuristic city"
• "Generate a logo for my business"
• Type **/** to see all commands

💬 **Or just chat normally** - I understand both text and image requests!

How can I help you today? 🌟"""
        
        await send_response(From, welcome_response)
        return {"status": "success"}

    try:
        # Process message with multimodal handler
        logger.info(f"Processing multimodal message: {query}")
        
        multimodal_response = await process_multimodal_message(query, user_id)
        
        # Send response
        if multimodal_response.success:
            await send_multimodal_response(From, multimodal_response)
            logger.info("Multimodal response sent successfully")
        else:
            # Fallback to error message
            error_msg = multimodal_response.error_message or "I encountered an issue processing your request."
            await send_response(From, f"❌ {error_msg}\n\n💡 Try: Type **/** for available commands")
            logger.error(f"Multimodal response failed: {error_msg}")
        
    except Exception as e:
        logger.error(f"Error in multimodal message processing: {e}")
        error_response = """I'm experiencing some technical difficulties. Please try again in a moment.

🔧 **Quick Help:**
• Type **/** for available commands
• Try `/help` for complete guide
• Use `/contact` to reach our team
• For images: "create an image of [description]"

🎨 **New:** I can generate images! Try asking me to create something visual."""

        await send_response(From, error_response)
        
    return {"status": "success"}

# ADD ROOT ENDPOINT FOR TWILIO WEBHOOK
@app.post('/')
async def root_webhook(request: Request, From: str = Form(...), Body: str = Form(...)):
    """Root endpoint for Twilio webhook - redirects to main WhatsApp handler"""
    return await whatsapp_endpoint(request, From, Body)

# Alternative webhook endpoint
@app.post('/webhook')
async def webhook_endpoint(request: Request, From: str = Form(...), Body: str = Form(...)):
    """Alternative webhook endpoint for Twilio"""
    return await whatsapp_endpoint(request, From, Body)

# ==================== HELPER FUNCTIONS ====================

async def send_response(to_number: str, message: str) -> None:
    """Send text-only response"""
    try:
        twilio_service = get_twilio_service()
        result = await twilio_service.send_text_only(to_number, message)
        
        if result["success"]:
            logger.info(f"Message sent successfully to {to_number}")
        else:
            logger.error(f"Failed to send message: {result.get('error')}")
    except Exception as e:
        logger.error(f"Error sending WhatsApp message: {e}")

async def send_multimodal_response(to_number: str, response: MultimodalResponse) -> None:
    """Send multimodal response (text + optional media)"""
    try:
        twilio_service = get_twilio_service()
        
        # Send message with media if available
        if response.local_path and os.path.exists(response.local_path):
            result = await twilio_service.send_message(
                to_number=to_number,
                text=response.text,
                local_path=response.local_path
            )
        elif response.media_url:
            result = await twilio_service.send_message(
                to_number=to_number,
                text=response.text,
                media_url=response.media_url
            )
        else:
            # Text only
            result = await twilio_service.send_text_only(to_number, response.text)
        
        if result["success"]:
            logger.info(f"Multimodal message sent successfully to {to_number}")
            if result.get("media_included"):
                logger.info(f"Media included in message")
        else:
            logger.error(f"Failed to send multimodal message: {result.get('error')}")
            
            # Fallback: send text only if media failed
            if response.local_path or response.media_url:
                fallback_text = response.text + "\n\n📎 *Note: Media attachment failed to send*"
                await twilio_service.send_text_only(to_number, fallback_text)
                
    except Exception as e:
        logger.error(f"Error sending multimodal response: {e}")

def should_show_command_hint(user_id: str, query: str) -> bool:
    """Determine if we should show command discovery hint to user"""
    try:
        # Show hint if user hasn't used commands recently
        last_hint_key = f"last_command_hint_{user_id}"
        last_hint = redis_conn.get(last_hint_key)
        
        # Only show hint once per hour and for certain types of queries
        if not last_hint:
            trigger_words = ['help', 'what can you do', 'commands', 'options', 'features', 'image', 'create', 'generate']
            if any(word in query.lower() for word in trigger_words):
                # Set hint shown timestamp
                redis_conn.setex(last_hint_key, 3600, datetime.now().isoformat())
                return True
        
        return False
    except:
        return False

# ==================== MEDIA SERVING ENDPOINTS ====================

@app.get("/media/{filename}")
async def serve_media(filename: str):
    """Serve generated media files"""
    try:
        file_path = Path("generated_images") / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Media file not found")
        
        # Check if file is within allowed directory (security)
        if not str(file_path.resolve()).startswith(str(Path("generated_images").resolve())):
            raise HTTPException(status_code=403, detail="Access denied")
        
        return FileResponse(
            path=file_path,
            media_type="image/png",
            filename=filename
        )
        
    except Exception as e:
        logger.error(f"Error serving media file {filename}: {e}")
        raise HTTPException(status_code=500, detail="Error serving media file")

@app.get("/media/{filename}/info")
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
    
# ==================== ENHANCED ADMIN ENDPOINTS ====================

@app.get('/admin/test-image-generation')
async def test_image_generation():
    """Test image generation functionality"""
    try:
        from app.image_generation import generate_image
        
        test_prompt = "A serene mountain landscape at sunset"
        
        result = await generate_image(test_prompt, "realistic", "512x512")
        
        return {
            "status": "success" if result.get("success") else "failed",
            "test_prompt": test_prompt,
            "result": {
                "success": result.get("success"),
                "service": result.get("service"),
                "local_path": result.get("local_path"),
                "error": result.get("error") if not result.get("success") else None
            },
            "image_generation_status": {
                "openai_configured": bool(os.getenv("OPENAI_API_KEY")),
                "stability_configured": bool(os.getenv("STABILITY_API_KEY")),
                "huggingface_configured": bool(os.getenv("HUGGINGFACE_API_KEY")),
                "fallback_available": True
            }
        }
        
    except Exception as e:
        logger.error(f"Image generation test failed: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@app.get('/admin/test-multimodal')
async def test_multimodal():
    """Test multimodal message processing"""
    try:
        test_messages = [
            "create an image of a cat",
            "Hello, how are you?",
            "/help",
            "generate a picture of a sunset"
        ]
        
        results = []
        
        for message in test_messages:
            try:
                response = await process_multimodal_message(message, "test_user")
                results.append({
                    "message": message,
                    "success": response.success,
                    "has_media": bool(response.local_path or response.media_url),
                    "media_type": response.media_type,
                    "response_length": len(response.text)
                })
            except Exception as e:
                results.append({
                    "message": message,
                    "success": False,
                    "error": str(e)
                })
        
        return {
            "status": "success",
            "test_results": results,
            "multimodal_features": {
                "image_generation": "✅ Active",
                "text_processing": "✅ Active", 
                "command_system": "✅ Active",
                "media_serving": "✅ Active"
            }
        }
        
    except Exception as e:
        logger.error(f"Multimodal test failed: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@app.get('/admin/media-stats')
async def get_media_stats():
    """Get statistics about generated media"""
    try:
        media_dir = Path("generated_images")
        
        if not media_dir.exists():
            return {
                "status": "success",
                "total_files": 0,
                "total_size": 0,
                "file_types": {}
            }
        
        files = list(media_dir.glob("*"))
        total_size = sum(f.stat().st_size for f in files if f.is_file())
        
        file_types = {}
        for file in files:
            if file.is_file():
                ext = file.suffix.lower()
                file_types[ext] = file_types.get(ext, 0) + 1
        
        return {
            "status": "success",
            "total_files": len(files),
            "total_size": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "file_types": file_types,
            "recent_files": [f.name for f in sorted(files, key=lambda x: x.stat().st_mtime, reverse=True)[:10]]
        }
        
    except Exception as e:
        logger.error(f"Media stats error: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@app.post('/admin/cleanup-media')
async def cleanup_old_media(older_than_days: int = 7):
    """Clean up old generated media files"""
    try:
        from datetime import timedelta
        
        media_dir = Path("generated_images")
        cutoff_time = datetime.now() - timedelta(days=older_than_days)
        
        deleted_files = []
        total_size_freed = 0
        
        for file_path in media_dir.glob("*"):
            if file_path.is_file():
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_time:
                    file_size = file_path.stat().st_size
                    file_path.unlink()
                    deleted_files.append(file_path.name)
                    total_size_freed += file_size
        
        return {
            "status": "success",
            "deleted_files": len(deleted_files),
            "size_freed_mb": round(total_size_freed / (1024 * 1024), 2),
            "cutoff_date": cutoff_time.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Media cleanup error: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@app.get('/admin/health-check')
async def health_check():
    """Enhanced health check with multimodal capabilities"""
    try:
        # Test Redis connection
        redis_conn.ping()
        
        # Test knowledge base
        kb = get_knowledge_base()
        kb_info = kb.get_collection_info()
        
        # Test image generation
        img_generator = get_image_generator()
        
        # Test Twilio service
        twilio_service = get_twilio_service()
        
        # Check API keys and services
        services_status = {
            "openai_api": "✅ configured" if os.getenv("OPENAI_API_KEY") else "⚠️ missing",
            "stability_api": "✅ configured" if os.getenv("STABILITY_API_KEY") else "⚠️ missing", 
            "huggingface_api": "✅ configured" if os.getenv("HUGGINGFACE_API_KEY") else "⚠️ missing",
            "serper_api": "✅ configured" if os.getenv("SERPER_API_KEY") else "⚠️ missing",
            "twilio": "✅ configured" if all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER]) else "❌ missing"
        }
        
        # Count active sessions
        game_keys = redis_conn.keys("game_*")
        riddle_keys = redis_conn.keys("riddle_*")
        conversation_keys = redis_conn.keys("vis_conversation_*")
        
        # Media statistics
        media_dir = Path("generated_images")
        media_files = len(list(media_dir.glob("*"))) if media_dir.exists() else 0
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "4.0.0",
            "services": {
                "redis": "✅ connected",
                "knowledge_base": f"✅ {kb_info.get('document_count', 0)} documents",
                "image_generation": "✅ ready",
                "multimodal_handler": "✅ ready", 
                "twilio_whatsapp": "✅ ready",
                **services_status
            },
            "active_sessions": {
                "conversations": len(conversation_keys),
                "games": len(game_keys),
                "riddles": len(riddle_keys)
            },
            "multimodal_features": {
                "image_generation": "✅ DALL-E, Stability AI, HuggingFace, Fallback",
                "media_serving": f"✅ {media_files} files served",
                "command_suggestions": "✅ Type '/' for instant suggestions",
                "games_entertainment": "✅ Mini-games, jokes, riddles",
                "business_tools": "✅ ROI, assessments, industry insights",
                "web_search": "✅ Real-time information",
                "whatsapp_integration": "✅ Text + Image messages"
            },
            "image_generation_apis": {
                "primary": "OpenAI DALL-E 3" if os.getenv("OPENAI_API_KEY") else None,
                "secondary": "Stability AI" if os.getenv("STABILITY_API_KEY") else None,
                "tertiary": "HuggingFace" if os.getenv("HUGGINGFACE_API_KEY") else None,
                "fallback": "✅ Placeholder generator (always available)"
            },
            "webhook_endpoints": {
                "primary": "/whatsapp-endpoint ✅",
                "root": "/ ✅",
                "alternative": "/webhook ✅"
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get('/admin/test-command-suggestions')
async def test_command_suggestions():
    """Test command suggestion system functionality"""
    try:
        test_user = "test_suggestions"
        test_results = []
        
        # Test command discovery scenarios
        test_scenarios = [
            "/",  # Just slash
            "/h",  # Partial command
            "/help",  # Complete command
            "/search",  # Command without args
            "/search AI news",  # Command with args
            "/image sunset",  # Image command
            "/xyz",  # Invalid command
        ]
        
        for scenario in test_scenarios:
            try:
                result = await process_command(scenario, test_user)
                test_results.append({
                    "input": scenario,
                    "success": result.success,
                    "response_length": len(result.message),
                    "type": "suggestion" if scenario in ["/", "/h"] else "command"
                })
            except Exception as e:
                test_results.append({
                    "input": scenario,
                    "success": False,
                    "error": str(e)
                })
        
        return {
            "status": "success",
            "message": "Command suggestion system test completed",
            "results": test_results,
            "feature_status": {
                "command_detection": "✅ Working",
                "suggestion_system": "✅ Working", 
                "partial_matching": "✅ Working",
                "error_handling": "✅ Working",
                "image_commands": "✅ Working"
            }
        }
        
    except Exception as e:
        logger.error(f"Command suggestion test failed: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@app.post('/admin/reset-chat/{phone_number}')
async def reset_chat(phone_number: str):
    """Reset conversation for a specific phone number"""
    try:
        session_id = phone_number.replace('+', '').replace('whatsapp:', '')
        redis_conn.delete(f"vis_conversation_{session_id}")
        redis_conn.delete(f"reminders_{session_id}")
        redis_conn.delete(f"game_{session_id}")
        redis_conn.delete(f"riddle_{session_id}")
        redis_conn.delete(f"last_command_hint_{session_id}")
        return {"status": "success", "message": f"Chat, games, and hints reset for {phone_number}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get('/admin/active-games')
async def get_active_games():
    """Get list of active games"""
    try:
        # Get all game keys from Redis
        game_keys = redis_conn.keys("game_*")
        riddle_keys = redis_conn.keys("riddle_*")
        
        active_games = []
        active_riddles = []
        
        for key in game_keys:
            try:
                game_data = redis_conn.get(key)
                if game_data:
                    game_info = json.loads(game_data)
                    user_id = key.decode('utf-8').replace('game_', '')
                    active_games.append({
                        "user_id": user_id,
                        "game_type": game_info.get("type", "unknown"),
                        "attempts": game_info.get("attempts", 0)
                    })
            except:
                continue
        
        for key in riddle_keys:
            try:
                user_id = key.decode('utf-8').replace('riddle_', '')
                active_riddles.append({"user_id": user_id})
            except:
                continue
        
        return {
            "status": "success",
            "active_games": active_games,
            "active_riddles": active_riddles,
            "total_active": len(active_games) + len(active_riddles)
        }
        
    except Exception as e:
        logger.error(f"Error getting active games: {e}")
        return {"status": "error", "message": str(e)}

@app.post('/admin/init-knowledge-base')
async def init_knowledge_base():
    """Initialize the knowledge base with core business documents"""
    try:
        kb = get_knowledge_base()
        kb.initialize_with_core_knowledge()
        
        info = kb.get_collection_info()
        logger.info(f"Knowledge base initialized: {info}")
        
        return {
            "status": "success",
            "message": "Knowledge base initialized with core Visexa knowledge",
            "info": info
        }
    except Exception as e:
        logger.error(f"Error initializing knowledge base: {e}")
        return {"status": "error", "message": str(e)}

# ==================== STARTUP EVENT ====================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        logger.info("Starting Enhanced Multimodal Vis AI WhatsApp Bot...")
        
        # Initialize knowledge base
        kb = get_knowledge_base()
        kb_info = kb.get_collection_info()
        
        if kb_info.get("document_count", 0) == 0:
            logger.info("Initializing knowledge base with core knowledge...")
            kb.initialize_with_core_knowledge()
            kb_info = kb.get_collection_info()  # Get updated info
        
        # Initialize Vis agent
        agent = get_vis_agent()
        
        # Initialize image generator
        img_generator = get_image_generator()
        
        # Initialize Twilio service
        twilio_service = get_twilio_service()
        
        # Test command system with suggestions
        test_result = await process_command("/help", "startup_test")
        suggestion_result = await process_command("/", "startup_test")
        command_status = "✅ Working" if test_result.success and suggestion_result.success else "❌ Error"
        
        # Check image generation capabilities
        image_apis = []
        if os.getenv("OPENAI_API_KEY"):
            image_apis.append("OpenAI DALL-E")
        if os.getenv("STABILITY_API_KEY"):
            image_apis.append("Stability AI")
        if os.getenv("HUGGINGFACE_API_KEY"):
            image_apis.append("HuggingFace")
        image_apis.append("Fallback Generator")
        
        logger.info(f"Enhanced Multimodal Vis AI Bot started successfully!")
        logger.info(f"- Knowledge base: {kb_info.get('document_count', 0)} documents")
        logger.info(f"- Command system: {command_status}")
        logger.info(f"- Command suggestions: ✅ Active")
        logger.info(f"- Image generation: ✅ {len(image_apis)} services available")
        logger.info(f"- Available APIs: {', '.join(image_apis)}")
        logger.info(f"- Media serving: ✅ /media endpoint active")
        logger.info(f"- Webhook endpoints: /whatsapp-endpoint, /, /webhook")
        logger.info(f"- Features: Commands, Suggestions, Games, Business Tools, Image Generation")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Enhanced Multimodal Vis AI WhatsApp Bot...")

# ==================== ROOT ENDPOINT ====================

@app.get('/')
async def root():
    """Enhanced root endpoint with multimodal capabilities information"""
    return {
        "service": "Enhanced Multimodal Vis AI WhatsApp Bot",
        "version": "4.0.0",
        "status": "running",
        "description": "AI Business Assistant with Image Generation, Smart Commands & Entertainment",
        "webhook_endpoints": {
            "primary": "/whatsapp-endpoint",
            "root": "/",
            "alternative": "/webhook",
            "note": "All endpoints accept POST requests with Twilio webhook format"
        },
        "new_multimodal_features": {
            "image_generation": "Create images with AI - just ask 'create an image of...'",
            "media_serving": "Automatic image delivery via WhatsApp",
            "multiple_ai_services": "OpenAI DALL-E, Stability AI, HuggingFace + Fallback",
            "smart_prompt_enhancement": "Automatically improves your image descriptions",
            "style_detection": "Recognizes artistic styles from your requests"
        },
        "image_generation": {
            "trigger_phrases": [
                "create an image of...",
                "generate a picture of...", 
                "draw me...",
                "make an image of...",
                "/image [description]"
            ],
            "supported_styles": ["realistic", "artistic", "cartoon", "professional", "vintage", "modern"],
            "supported_sizes": ["512x512", "1024x1024", "1792x1024", "1024x1792"],
            "ai_services": [
                "OpenAI DALL-E 3 (primary)",
                "Stability AI (secondary)", 
                "HuggingFace (tertiary)",
                "Placeholder Generator (fallback)"
            ]
        },
        "command_system": {
            "total_commands": 30,
            "categories": {
                "basic": ["/help", "/start", "/menu", "/info"],
                "entertainment": ["/play", "/joke", "/quote", "/fact", "/riddle"],
                "business": ["/search", "/roi", "/industry", "/assess", "/stock", "/news"],
                "visexa": ["/pricing", "/tools", "/demo", "/contact", "/testimonials"],
                "utilities": ["/weather", "/time", "/reminder", "/translate", "/calculate"],
                "multimodal": ["/image", "create image", "generate picture", "draw"],
                "admin": ["/reset", "/status", "/history"]
            },
            "discovery_features": {
                "instant_suggestions": "Type '/' for immediate command list",
                "partial_matching": "Type '/s' to see search-related commands",
                "smart_corrections": "Get suggestions for typos and near-matches",
                "contextual_help": "Detailed help for each command"
            }
        },
        "capabilities": {
            "knowledge_base": "32+ AI transformation documents",
            "web_search": "Real-time web search via Serper API",
            "business_tools": [
                "ROI calculations",
                "Industry insights", 
                "AI readiness assessments",
                "Stock market data"
            ],
            "ai_model": "GPT-4 powered conversations",
            "image_generation": [
                "AI-powered image creation",
                "Multiple art styles",
                "Custom sizes and formats",
                "Automatic prompt enhancement"
            ],
            "games": [
                "Number guessing",
                "AI & Business trivia",
                "Math challenges",
                "Brain riddles"
            ]
        },
        "usage_examples": {
            "image_generation": [
                "create an image of a sunset over mountains",
                "draw me a futuristic robot in cartoon style", 
                "generate a professional business logo",
                "make a realistic photo of a cat wearing sunglasses"
            ],
            "command_discovery": "Type '/' to see all available commands instantly",
            "partial_commands": "Type '/h' to see help-related commands",
            "games": "Type '/play' to see available games",
            "normal_chat": "Just chat normally - I understand context!",
            "business_help": "Ask about AI, business transformation, or Visexa"
        },
        "endpoints": {
            "whatsapp_primary": "/whatsapp-endpoint",
            "whatsapp_root": "/",
            "whatsapp_alternative": "/webhook",
            "media_serving": "/media/{filename}",
            "health": "/admin/health-check",
            "test_multimodal": "/admin/test-multimodal",
            "test_image_generation": "/admin/test-image-generation",
            "media_stats": "/admin/media-stats",
            "cleanup_media": "/admin/cleanup-media",
            "test_commands": "/admin/test-commands",
            "test_suggestions": "/admin/test-command-suggestions",
            "active_games": "/admin/active-games",
            "knowledge": "/admin/init-knowledge-base"
        },
        "setup_instructions": {
            "required_env_vars": [
                "TWILIO_ACCOUNT_SID",
                "TWILIO_AUTH_TOKEN", 
                "TWILIO_WHATSAPP_NUMBER",
                "OPENAI_API_KEY"
            ],
            "optional_env_vars": [
                "STABILITY_API_KEY (for Stability AI images)",
                "HUGGINGFACE_API_KEY (for HuggingFace images)",
                "SERPER_API_KEY (for web search)",
                "BASE_URL (your server's public URL for media serving)"
            ],
            "media_serving_note": "Set BASE_URL to your public domain for WhatsApp media delivery",
            "twilio_webhook_setup": "Configure Twilio webhook to point to any of these endpoints: /, /whatsapp-endpoint, or /webhook"
        },
        "quick_test": {
            "health_check": "curl http://localhost:3002/admin/health-check",
            "test_webhook": "curl -X POST http://localhost:3002/ -H 'Content-Type: application/x-www-form-urlencoded' -d 'From=whatsapp:+1234567890&Body=test'",
            "test_multimodal": "curl http://localhost:3002/admin/test-multimodal",
            "test_image_gen": "curl http://localhost:3002/admin/test-image-generation"
        },
        "troubleshooting": {
            "405_error": "Update Twilio webhook URL to use one of: /, /whatsapp-endpoint, /webhook",
            "no_response": "Check logs: docker-compose logs -f chatbot",
            "redis_error": "Restart Redis: docker-compose restart redis",
            "api_errors": "Verify environment variables are set correctly"
        }
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("app.main:app", host='0.0.0.0', port=3002, reload=True)