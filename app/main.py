import os
import json
import asyncio
from datetime import datetime
from dotenv import load_dotenv

from fastapi import Form, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from twilio.rest import Client

# Import existing utilities
from app.cookies_utils import set_cookies, get_cookies, clear_cookies
from app.redis_utils import redis_conn
from app.logger_utils import logger

# Import new Vis agent
from app.vis_agent import process_whatsapp_message, get_vis_agent
from app.knowledge_base import get_knowledge_base, add_knowledge

# Load environment variables from a .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

app = FastAPI(
    title="Vis-AI-WhatsApp-Bot",
    description="Vis AI Business Assistant for WhatsApp with Web Search",
    version="2.1.0",
    contact={
        "name": "Visexa AI",
        "url": "http://visexa.ai/",
        "email": "info@visexa.ai",
    }
)

app.add_middleware(
    CORSMiddleware, 
    allow_origins=["*"], 
    allow_credentials=True, 
    allow_methods=["*"], 
    allow_headers=["*"]
)

def respond(to_number, message) -> None:
    """ Send a message via Twilio WhatsApp """
    try:
        TWILIO_WHATSAPP_PHONE_NUMBER = "whatsapp:" + TWILIO_WHATSAPP_NUMBER
        twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        from_whatsapp_number = TWILIO_WHATSAPP_PHONE_NUMBER
        twilio_client.messages.create(
            body=message,
            from_=from_whatsapp_number,
            to=to_number
        )
        logger.info(f"Message sent successfully to {to_number}")
    except Exception as e:
        logger.error(f"Error sending WhatsApp message: {e}")

@app.post('/whatsapp-endpoint')
async def whatsapp_endpoint(request: Request, From: str = Form(...), Body: str = Form(...)):
    """Enhanced WhatsApp endpoint using Vis AI agent"""
    logger.info(f'Vis AI WhatsApp endpoint triggered...')
    logger.info(f'Request: {request}')
    logger.info(f'Body: {Body}')
    logger.info(f'From: {From}')

    query = Body.strip()
    phone_no = From.replace('whatsapp:+', '')
    
    # Handle empty messages
    if not query:
        respond(From, "Hi! I'm Vis, your AI business assistant. How can I help you with AI transformation today?")
        return {"status": "success"}

    try:
        # Process message using Vis agent
        logger.info(f"Processing message with Vis agent: {query}")
        chatbot_response = await process_whatsapp_message(query, phone_no)
        logger.info(f"Vis agent response: {chatbot_response[:100]}...")
        
    except Exception as e:
        logger.error(f"Error in Vis agent processing: {e}")
        chatbot_response = "I'm experiencing some technical difficulties. Please try again in a moment. If this persists, contact Visexa support."

    # Send response back via WhatsApp
    try:
        respond(From, chatbot_response)
        logger.info("Response sent successfully")
    except Exception as e:
        logger.error(f"Error sending response: {e}")
        
    return {"status": "success"}

# ==================== ADMIN ENDPOINTS ====================

@app.get('/admin/test-web-search')
async def test_web_search():
    """Test web search functionality directly"""
    try:
        from app.business_tools import web_search
        
        # Test with a simple query
        result = web_search("AI news 2025", 3)
        
        return {
            "status": "success",
            "test_query": "AI news 2025", 
            "result": result
        }
    except Exception as e:
        logger.error(f"Web search test failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }

@app.get('/admin/debug-web-search')
async def debug_web_search():
    """Debug web search step by step"""
    debug_info = {
        "serper_api_key_set": bool(os.getenv("SERPER_API_KEY")),
        "serper_api_key_length": len(os.getenv("SERPER_API_KEY", "")),
        "steps": []
    }
    
    try:
        # Test 1: Import serpapi
        debug_info["steps"].append("Testing serpapi import...")
        from serpapi import GoogleSearch
        debug_info["steps"].append("✅ serpapi import successful")
        
        # Test 2: Import web_search
        debug_info["steps"].append("Testing web_search import...")
        from app.business_tools import web_search
        debug_info["steps"].append("✅ web_search import successful")
        
        # Test 3: Test actual search
        debug_info["steps"].append("Testing actual web search...")
        result = web_search("test query", 1)
        
        if isinstance(result, dict) and "error" in result:
            debug_info["steps"].append(f"❌ Web search error: {result['error']}")
            debug_info["web_search_error"] = result["error"]
        else:
            debug_info["steps"].append("✅ Web search successful")
            debug_info["search_result_keys"] = list(result.keys()) if isinstance(result, dict) else str(type(result))
        
        return {
            "status": "debug_complete",
            "debug_info": debug_info
        }
        
    except Exception as e:
        debug_info["steps"].append(f"❌ Exception: {str(e)}")
        debug_info["exception"] = str(e)
        debug_info["exception_type"] = type(e).__name__
        
        return {
            "status": "debug_failed",
            "debug_info": debug_info
        }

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

@app.post('/admin/add-knowledge')
async def add_knowledge_endpoint(documents: list, metadata: list = None, source: str = "admin"):
    """Add documents to the knowledge base"""
    try:
        add_knowledge(documents, metadata, source)
        return {
            "status": "success",
            "message": f"Added {len(documents)} documents to knowledge base"
        }
    except Exception as e:
        logger.error(f"Error adding knowledge: {e}")
        return {"status": "error", "message": str(e)}

@app.get('/admin/knowledge-base-info')
async def get_knowledge_base_info():
    """Get information about the knowledge base"""
    try:
        kb = get_knowledge_base()
        info = kb.get_collection_info()
        return {"status": "success", "info": info}
    except Exception as e:
        logger.error(f"Error getting knowledge base info: {e}")
        return {"status": "error", "message": str(e)}
    
@app.post('/admin/reset-chat/{phone_number}')
async def reset_chat(phone_number: str):
    """Reset conversation for a specific phone number"""
    try:
        session_id = phone_number.replace('+', '').replace('whatsapp:', '')
        redis_conn.delete(f"vis_conversation_{session_id}")
        return {"status": "success", "message": f"Chat reset for {phone_number}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get('/admin/health-check')
async def health_check():
    """Health check endpoint for monitoring"""
    try:
        # Test Redis connection
        redis_conn.ping()
        
        # Test knowledge base
        kb = get_knowledge_base()
        kb_info = kb.get_collection_info()
        
        # Test Vis agent
        agent = get_vis_agent()
        
        # Check API keys
        openai_status = "configured" if OPENAI_API_KEY else "missing"
        serper_status = "configured" if os.getenv("SERPER_API_KEY") else "missing"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "redis": "connected",
                "knowledge_base": f"{kb_info.get('document_count', 0)} documents",
                "vis_agent": "ready",
                "openai_api": openai_status,
                "web_search": serper_status
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

# ==================== STARTUP EVENT ====================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        logger.info("Starting Vis AI WhatsApp Bot...")
        
        # Initialize knowledge base
        kb = get_knowledge_base()
        kb_info = kb.get_collection_info()
        
        if kb_info.get("document_count", 0) == 0:
            logger.info("Initializing knowledge base with core knowledge...")
            kb.initialize_with_core_knowledge()
            kb_info = kb.get_collection_info()  # Get updated info
        
        # Initialize Vis agent
        agent = get_vis_agent()
        
        logger.info(f"Vis AI Bot started successfully with {kb_info.get('document_count', 0)} knowledge documents")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Vis AI WhatsApp Bot...")

# ==================== ROOT ENDPOINT ====================

@app.get('/')
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Vis AI WhatsApp Bot",
        "version": "2.1.0",
        "status": "running",
        "description": "AI Business Transformation Assistant by Visexa with Web Search",
        "capabilities": {
            "knowledge_base": "30+ AI transformation documents",
            "web_search": "Real-time web search via Serper API",
            "business_tools": [
                "ROI calculations",
                "Industry insights", 
                "AI readiness assessments",
                "Stock market data"
            ],
            "ai_model": "GPT-4 powered conversations"
        },
        "endpoints": {
            "whatsapp": "/whatsapp-endpoint",
            "health": "/admin/health-check",
            "knowledge": "/admin/knowledge-base-info",
            "test_search": "/admin/test-web-search",
            "debug_search": "/admin/debug-web-search"
        }
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("app.main:app", host='0.0.0.0', port=3002, reload=True)