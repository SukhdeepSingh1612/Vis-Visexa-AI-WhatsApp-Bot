# app/twilio_service.py - Enhanced Twilio service with message chunking

import os
import logging
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin
import mimetypes
from pathlib import Path

from twilio.rest import Client
from twilio.base.exceptions import TwilioException

logger = logging.getLogger(__name__)

class TwilioWhatsAppService:
    """Enhanced Twilio WhatsApp service with message length handling"""
    
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
        self.base_url = os.getenv("BASE_URL", "https://your-domain.com")
        
        if not all([self.account_sid, self.auth_token, self.whatsapp_number]):
            logger.error("Missing required Twilio environment variables")
            raise ValueError("Twilio configuration incomplete")
        
        self.client = Client(self.account_sid, self.auth_token)
        self.from_number = f"whatsapp:{self.whatsapp_number}"
        
        # WhatsApp message limits
        self.max_message_length = 1600  # Twilio's WhatsApp limit
        self.safe_message_length = 1500  # Safe limit with buffer
        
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
    
    def _chunk_message(self, text: str) -> List[str]:
        """Split long messages into chunks that fit WhatsApp limits"""
        if len(text) <= self.safe_message_length:
            return [text]
        
        chunks = []
        remaining_text = text
        
        while remaining_text:
            if len(remaining_text) <= self.safe_message_length:
                chunks.append(remaining_text)
                break
            
            # Find the best place to break the message
            chunk = remaining_text[:self.safe_message_length]
            
            # Try to break at paragraph boundaries first
            last_double_newline = chunk.rfind('\n\n')
            if last_double_newline > self.safe_message_length * 0.5:
                break_point = last_double_newline + 2
            else:
                # Try to break at single newlines
                last_newline = chunk.rfind('\n')
                if last_newline > self.safe_message_length * 0.5:
                    break_point = last_newline + 1
                else:
                    # Try to break at sentence boundaries
                    last_period = chunk.rfind('. ')
                    if last_period > self.safe_message_length * 0.5:
                        break_point = last_period + 2
                    else:
                        # Break at word boundaries as last resort
                        last_space = chunk.rfind(' ')
                        if last_space > self.safe_message_length * 0.5:
                            break_point = last_space + 1
                        else:
                            # Force break if no good break point found
                            break_point = self.safe_message_length
            
            # Add chunk
            chunk_text = remaining_text[:break_point].strip()
            if chunk_text:
                chunks.append(chunk_text)
            
            # Update remaining text
            remaining_text = remaining_text[break_point:].strip()
        
        # Add continuation indicators
        if len(chunks) > 1:
            for i, chunk in enumerate(chunks):
                if i == 0:
                    chunks[i] = f"{chunk}\n\n📱 *Message continues...*"
                elif i == len(chunks) - 1:
                    chunks[i] = f"📱 *...continued from above*\n\n{chunk}"
                else:
                    chunks[i] = f"📱 *...continued ({i+1}/{len(chunks)})*\n\n{chunk}\n\n📱 *Message continues...*"
        
        return chunks
    
    def _truncate_message(self, text: str) -> str:
        """Truncate message if it's too long and add truncation notice"""
        if len(text) <= self.safe_message_length:
            return text
        
        # Calculate space for truncation notice
        truncation_notice = "\n\n📱 *Message truncated. Use shorter queries for full responses.*"
        available_length = self.safe_message_length - len(truncation_notice)
        
        # Find good break point
        truncated = text[:available_length]
        
        # Try to break at sentence boundary
        last_period = truncated.rfind('. ')
        if last_period > available_length * 0.7:
            truncated = truncated[:last_period + 1]
        else:
            # Break at word boundary
            last_space = truncated.rfind(' ')
            if last_space > available_length * 0.7:
                truncated = truncated[:last_space]
            # Otherwise use hard truncation
        
        return truncated + truncation_notice
    
    async def send_message(self, to_number: str, text: str, media_url: Optional[str] = None, 
                          local_path: Optional[str] = None, chunk_messages: bool = True) -> Dict[str, Any]:
        """
        Send WhatsApp message with optional media and automatic chunking
        
        Args:
            to_number: Recipient's WhatsApp number
            text: Message text
            media_url: URL to media file
            local_path: Local path to media file
            chunk_messages: Whether to split long messages into chunks
        
        Returns:
            Dict with success status and message details
        """
        try:
            # Handle long messages
            if chunk_messages and len(text) > self.safe_message_length:
                chunks = self._chunk_message(text)
                
                # Send first chunk with media if available
                first_result = await self._send_single_message(
                    to_number, chunks[0], media_url, local_path
                )
                
                if not first_result["success"]:
                    return first_result
                
                # Send remaining chunks
                results = [first_result]
                for chunk in chunks[1:]:
                    result = await self._send_single_message(to_number, chunk)
                    results.append(result)
                    
                    if not result["success"]:
                        logger.warning(f"Failed to send chunk: {result.get('error')}")
                        break
                
                return {
                    "success": True,
                    "message_sid": first_result["message_sid"],
                    "chunks_sent": len([r for r in results if r["success"]]),
                    "total_chunks": len(chunks),
                    "media_included": bool(media_url or local_path),
                    "to": to_number,
                    "from": self.from_number
                }
            else:
                # Single message (truncate if necessary)
                if not chunk_messages and len(text) > self.safe_message_length:
                    text = self._truncate_message(text)
                
                return await self._send_single_message(to_number, text, media_url, local_path)
                
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}"
            }
    
    async def _send_single_message(self, to_number: str, text: str, 
                                 media_url: Optional[str] = None, 
                                 local_path: Optional[str] = None) -> Dict[str, Any]:
        """Send a single message without chunking"""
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
                "from": self.from_number,
                "message_length": len(text)
            }
            
        except TwilioException as e:
            logger.error(f"Twilio error sending message: {e}")
            
            # Handle specific Twilio errors
            error_msg = str(e)
            if "1600 character limit" in error_msg:
                # This shouldn't happen with our chunking, but just in case
                return {
                    "success": False,
                    "error": "Message too long - please use shorter messages",
                    "error_code": "message_too_long",
                    "suggestion": "Try breaking your request into smaller parts"
                }
            
            return {
                "success": False,
                "error": f"Twilio error: {str(e)}",
                "error_code": getattr(e, 'code', None)
            }
    
    async def send_text_only(self, to_number: str, text: str, chunk_messages: bool = True) -> Dict[str, Any]:
        """Send text-only message with automatic chunking"""
        return await self.send_message(to_number, text, chunk_messages=chunk_messages)
    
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
        
        # Check file type and size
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
        
        return True
    
    async def _serve_local_file(self, local_path: str) -> Optional[str]:
        """Create a public URL for a local file"""
        try:
            filename = os.path.basename(local_path)
            public_url = urljoin(self.base_url, f"/media/{filename}")
            
            logger.info(f"Serving local file {local_path} at {public_url}")
            return public_url
            
        except Exception as e:
            logger.error(f"Error serving local file: {e}")
            return None
    
    def get_media_info(self, media_url: str) -> Dict[str, Any]:
        """Get information about media from Twilio"""
        try:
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
        clean_number = phone_number.replace("whatsapp:", "")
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
                               local_path: Optional[str] = None, chunk_messages: bool = True) -> Dict[str, Any]:
    """Send WhatsApp message with optional media and chunking"""
    service = get_twilio_service()
    return await service.send_message(to_number, text, media_url, local_path, chunk_messages)

async def send_whatsapp_image(to_number: str, text: str, image_path: str) -> Dict[str, Any]:
    """Send WhatsApp message with image"""
    service = get_twilio_service()
    return await service.send_image(to_number, text, image_path)