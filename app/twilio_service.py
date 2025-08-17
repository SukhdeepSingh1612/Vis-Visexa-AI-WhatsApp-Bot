# app/twilio_service.py - Enhanced Twilio service with media support

import os
import logging
from typing import Optional, Dict, Any
from urllib.parse import urljoin
import mimetypes
from pathlib import Path

from twilio.rest import Client
from twilio.base.exceptions import TwilioException

logger = logging.getLogger(__name__)

class TwilioWhatsAppService:
    """Enhanced Twilio WhatsApp service with multimodal support"""
    
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
        self.base_url = os.getenv("BASE_URL", "https://your-domain.com")  # Your server's public URL
        
        if not all([self.account_sid, self.auth_token, self.whatsapp_number]):
            logger.error("Missing required Twilio environment variables")
            raise ValueError("Twilio configuration incomplete")
        
        self.client = Client(self.account_sid, self.auth_token)
        self.from_number = f"whatsapp:{self.whatsapp_number}"
        
        # Supported media types for WhatsApp
        self.supported_image_types = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
        self.supported_document_types = ['.pdf', '.doc', '.docx', '.txt', '.csv', '.xlsx']
        self.supported_audio_types = ['.mp3', '.wav', '.ogg', '.m4a']
        self.supported_video_types = ['.mp4', '.3gp', '.mov']
        
        # File size limits (in bytes)
        self.max_image_size = 5 * 1024 * 1024  # 5MB
        self.max_document_size = 100 * 1024 * 1024  # 100MB
        self.max_audio_size = 16 * 1024 * 1024  # 16MB
        self.max_video_size = 16 * 1024 * 1024  # 16MB
    
    async def send_message(self, to_number: str, text: str, media_url: Optional[str] = None, 
                          local_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Send WhatsApp message with optional media
        
        Args:
            to_number: Recipient's WhatsApp number (format: whatsapp:+1234567890)
            text: Message text
            media_url: URL to media file (if already hosted)
            local_path: Local path to media file (will be served via your server)
        
        Returns:
            Dict with success status and message details
        """
        try:
            message_params = {
                "body": text,
                "from_": self.from_number,
                "to": to_number
            }
            
            # Handle media attachment
            if media_url:
                message_params["media_url"] = [media_url]
                logger.info(f"Sending message with external media: {media_url}")
            elif local_path and os.path.exists(local_path):
                # Serve local file via your server
                served_url = await self._serve_local_file(local_path)
                if served_url:
                    message_params["media_url"] = [served_url]
                    logger.info(f"Sending message with local media: {served_url}")
                else:
                    logger.warning(f"Could not serve local file: {local_path}")
            
            # Send message via Twilio
            message = self.client.messages.create(**message_params)
            
            logger.info(f"WhatsApp message sent successfully. SID: {message.sid}")
            
            return {
                "success": True,
                "message_sid": message.sid,
                "status": message.status,
                "media_included": bool(media_url or local_path),
                "to": to_number,
                "from": self.from_number
            }
            
        except TwilioException as e:
            logger.error(f"Twilio error sending message: {e}")
            return {
                "success": False,
                "error": f"Twilio error: {str(e)}",
                "error_code": getattr(e, 'code', None)
            }
        except Exception as e:
            logger.error(f"Unexpected error sending message: {e}")
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}"
            }
    
    async def send_text_only(self, to_number: str, text: str) -> Dict[str, Any]:
        """Send text-only message"""
        return await self.send_message(to_number, text)
    
    async def send_image(self, to_number: str, text: str, image_path: str) -> Dict[str, Any]:
        """Send message with image attachment"""
        if not self._validate_media_file(image_path, 'image'):
            return {
                "success": False,
                "error": "Invalid image file or file too large"
            }
        
        return await self.send_message(to_number, text, local_path=image_path)
    
    async def send_document(self, to_number: str, text: str, document_path: str) -> Dict[str, Any]:
        """Send message with document attachment"""
        if not self._validate_media_file(document_path, 'document'):
            return {
                "success": False,
                "error": "Invalid document file or file too large"
            }
        
        return await self.send_message(to_number, text, local_path=document_path)
    
    def _validate_media_file(self, file_path: str, media_type: str) -> bool:
        """Validate media file for WhatsApp compatibility"""
        if not os.path.exists(file_path):
            logger.error(f"Media file not found: {file_path}")
            return False
        
        file_ext = Path(file_path).suffix.lower()
        file_size = os.path.getsize(file_path)
        
        # Check file type
        if media_type == 'image':
            if file_ext not in self.supported_image_types:
                logger.error(f"Unsupported image type: {file_ext}")
                return False
            if file_size > self.max_image_size:
                logger.error(f"Image file too large: {file_size} bytes")
                return False
        
        elif media_type == 'document':
            if file_ext not in self.supported_document_types:
                logger.error(f"Unsupported document type: {file_ext}")
                return False
            if file_size > self.max_document_size:
                logger.error(f"Document file too large: {file_size} bytes")
                return False
        
        elif media_type == 'audio':
            if file_ext not in self.supported_audio_types:
                logger.error(f"Unsupported audio type: {file_ext}")
                return False
            if file_size > self.max_audio_size:
                logger.error(f"Audio file too large: {file_size} bytes")
                return False
        
        elif media_type == 'video':
            if file_ext not in self.supported_video_types:
                logger.error(f"Unsupported video type: {file_ext}")
                return False
            if file_size > self.max_video_size:
                logger.error(f"Video file too large: {file_size} bytes")
                return False
        
        return True
    
    async def _serve_local_file(self, local_path: str) -> Optional[str]:
        """
        Create a public URL for a local file
        This assumes you have a file serving endpoint in your FastAPI app
        """
        try:
            # Get relative path from the project root
            abs_path = os.path.abspath(local_path)
            
            # Create a URL path
            filename = os.path.basename(local_path)
            
            # Construct public URL
            # This assumes you have an endpoint like /media/{filename} in your FastAPI app
            public_url = urljoin(self.base_url, f"/media/{filename}")
            
            logger.info(f"Serving local file {local_path} at {public_url}")
            return public_url
            
        except Exception as e:
            logger.error(f"Error serving local file: {e}")
            return None
    
    def get_media_info(self, media_url: str) -> Dict[str, Any]:
        """Get information about media from Twilio"""
        try:
            # This would typically be used to retrieve media sent TO your bot
            # Implementation depends on your specific needs
            return {
                "success": True,
                "media_url": media_url,
                "content_type": "unknown"
            }
        except Exception as e:
            logger.error(f"Error getting media info: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def format_whatsapp_number(self, phone_number: str) -> str:
        """Format phone number for WhatsApp"""
        # Remove any existing whatsapp: prefix
        clean_number = phone_number.replace("whatsapp:", "")
        
        # Add + if not present
        if not clean_number.startswith("+"):
            clean_number = "+" + clean_number
        
        return f"whatsapp:{clean_number}"
    
    def extract_phone_number(self, whatsapp_number: str) -> str:
        """Extract clean phone number from WhatsApp format"""
        return whatsapp_number.replace("whatsapp:", "").replace("+", "")

# Global service instance
_twilio_service = None

def get_twilio_service() -> TwilioWhatsAppService:
    """Get the global Twilio service instance"""
    global _twilio_service
    if _twilio_service is None:
        _twilio_service = TwilioWhatsAppService()
    return _twilio_service

# Convenience functions
async def send_whatsapp_message(to_number: str, text: str, media_url: Optional[str] = None, 
                               local_path: Optional[str] = None) -> Dict[str, Any]:
    """Send WhatsApp message with optional media"""
    service = get_twilio_service()
    return await service.send_message(to_number, text, media_url, local_path)

async def send_whatsapp_image(to_number: str, text: str, image_path: str) -> Dict[str, Any]:
    """Send WhatsApp message with image"""
    service = get_twilio_service()
    return await service.send_image(to_number, text, image_path)