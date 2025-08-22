# app/twilio_service.py

import os
import re
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from dataclasses import dataclass

# Setup logging
logger = logging.getLogger(__name__)

# ==================== DATA CLASSES ====================

@dataclass
class MultimodalResponse:
    """Data class for multimodal responses containing text and media"""
    text: str
    media_url: Optional[str] = None
    media_type: Optional[str] = None
    
    def __post_init__(self):
        """Ensure text is always a string"""
        if self.text is None:
            self.text = ""
        elif not isinstance(self.text, str):
            self.text = str(self.text)

# ==================== TWILIO SERVICE CLASS ====================

class TwilioService:
    """Enhanced Twilio service for WhatsApp with multimodal support"""
    
    def __init__(self):
        """Initialize Twilio service with environment variables"""
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN') 
        self.from_number = os.getenv('TWILIO_WHATSAPP_NUMBER')
        
        if not all([self.account_sid, self.auth_token, self.from_number]):
            raise ValueError("Missing required Twilio configuration")
        
        self.client = Client(self.account_sid, self.auth_token)
        
        # WhatsApp message limits
        self.max_message_length = 1600
        self.safe_message_length = 1500
        
        logger.info(f"TwilioService initialized with number: {self.from_number}")
    
    def _extract_text_from_response(self, response: Union[str, MultimodalResponse, Any]) -> str:
        """Extract text from various response types"""
        try:
            if isinstance(response, str):
                return response
            elif isinstance(response, MultimodalResponse):
                return response.text or ""
            elif hasattr(response, 'text'):
                return str(response.text) or ""
            elif hasattr(response, '__dict__'):
                # Handle object with text attribute
                text_attr = getattr(response, 'text', None)
                if text_attr is not None:
                    return str(text_attr)
                # Try other common text attributes
                for attr in ['message', 'content', 'body']:
                    if hasattr(response, attr):
                        return str(getattr(response, attr))
            
            # Last resort: convert to string
            return str(response)
            
        except Exception as e:
            logger.error(f"Error extracting text from response: {e}")
            return "Error processing message"
    
    def _extract_media_from_response(self, response: Union[str, MultimodalResponse, Any]) -> Tuple[Optional[str], Optional[str]]:
        """Extract media URL and type from response"""
        try:
            if isinstance(response, MultimodalResponse):
                return response.media_url, response.media_type
            elif hasattr(response, 'media_url'):
                media_type = getattr(response, 'media_type', 'image')
                return response.media_url, media_type
            
            return None, None
            
        except Exception as e:
            logger.error(f"Error extracting media from response: {e}")
            return None, None
    
    def _chunk_message(self, text: str) -> List[str]:
        """Split long message into chunks"""
        if len(text) <= self.safe_message_length:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        for paragraph in paragraphs:
            # If adding this paragraph would exceed limit, save current chunk
            if len(current_chunk) + len(paragraph) + 2 > self.safe_message_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = ""
                
                # If paragraph itself is too long, split by sentences
                if len(paragraph) > self.safe_message_length:
                    sentences = re.split(r'(?<=[.!?])\s+', paragraph)
                    for sentence in sentences:
                        if len(current_chunk) + len(sentence) + 1 > self.safe_message_length:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                                current_chunk = ""
                        
                        current_chunk += sentence + " "
                else:
                    current_chunk = paragraph
            else:
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
        
        # Add final chunk if exists
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text[:self.safe_message_length]]
    
    def _truncate_message(self, text: str) -> str:
        """Truncate message to safe length"""
        if len(text) <= self.safe_message_length:
            return text
        
        truncation_notice = "\n\n*Message truncated. Use shorter queries for full responses.*"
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
    
    async def send_message(self, to_number: str, response: Union[str, MultimodalResponse, Any], 
                          chunk_messages: bool = True) -> bool:
        """
        Send WhatsApp message with automatic response type handling
        
        Args:
            to_number: Recipient's WhatsApp number
            response: Message response (string, MultimodalResponse, or other object)
            chunk_messages: Whether to split long messages into chunks
        
        Returns:
            Bool indicating success
        """
        try:
            # Extract text and media from response
            text = self._extract_text_from_response(response)
            media_url, media_type = self._extract_media_from_response(response)
            
            logger.info(f"Sending message to {to_number}")
            logger.info(f"Text length: {len(text)}")
            logger.info(f"Media URL: {media_url}")
            
            # Handle long messages
            if chunk_messages and len(text) > self.safe_message_length:
                chunks = self._chunk_message(text)
                
                # Send first chunk with media if available
                first_result = await self._send_single_message(
                    to_number, chunks[0], media_url
                )
                
                if not first_result:
                    logger.error("Failed to send first chunk")
                    return False
                
                # Send remaining chunks without media
                for i, chunk in enumerate(chunks[1:], 1):
                    await asyncio.sleep(0.5)  # Prevent rate limiting
                    chunk_result = await self._send_single_message(to_number, chunk)
                    if not chunk_result:
                        logger.error(f"Failed to send chunk {i+1}")
                        return False
                
                logger.info(f"Successfully sent {len(chunks)} message chunks")
                return True
            
            else:
                # Send single message (truncate if too long)
                if len(text) > self.safe_message_length:
                    text = self._truncate_message(text)
                
                return await self._send_single_message(to_number, text, media_url)
                
        except Exception as e:
            logger.error(f"Error in send_message: {e}")
            return False
    
    async def _send_single_message(self, to_number: str, text: str, 
                                  media_url: Optional[str] = None) -> bool:
        """Send a single message via Twilio API"""
        try:
            # Prepare message parameters
            message_params = {
                'body': text,
                'from_': self.from_number,
                'to': to_number
            }
            
            # Add media if provided
            if media_url:
                message_params['media_url'] = [media_url]
            
            # Send message
            message = self.client.messages.create(**message_params)
            
            logger.info(f"Message sent successfully. SID: {message.sid}")
            return True
            
        except TwilioRestException as e:
            logger.error(f"Twilio REST error: {e}")
            
            # Handle specific Twilio errors
            if "concatenated message body exceeds" in str(e).lower():
                logger.error("Message too long for Twilio. Attempting to truncate...")
                truncated_text = self._truncate_message(text)
                
                # Retry with truncated message
                try:
                    message_params['body'] = truncated_text
                    message = self.client.messages.create(**message_params)
                    logger.info(f"Truncated message sent successfully. SID: {message.sid}")
                    return True
                except Exception as retry_error:
                    logger.error(f"Failed to send truncated message: {retry_error}")
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"Unexpected error sending message: {e}")
            return False
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get Twilio account information"""
        try:
            account = self.client.api.accounts(self.account_sid).fetch()
            return {
                "account_sid": account.sid,
                "friendly_name": account.friendly_name,
                "status": account.status,
                "type": account.type
            }
        except Exception as e:
            logger.error(f"Error fetching account info: {e}")
            return {"error": str(e)}

# ==================== GLOBAL INSTANCE ====================

_twilio_service = None

def get_twilio_service() -> TwilioService:
    """Get the global Twilio service instance"""
    global _twilio_service
    if _twilio_service is None:
        _twilio_service = TwilioService()
    return _twilio_service

# ==================== BACKWARDS COMPATIBILITY ====================

async def send_whatsapp_message(to_number: str, message: str, media_url: Optional[str] = None) -> bool:
    """Backwards compatible function for sending WhatsApp messages"""
    try:
        service = get_twilio_service()
        
        # Create a MultimodalResponse for consistency
        response = MultimodalResponse(
            text=message,
            media_url=media_url,
            media_type="image" if media_url else None
        )
        
        return await service.send_message(to_number, response)
        
    except Exception as e:
        logger.error(f"Error in send_whatsapp_message: {e}")
        return False

async def send_message_with_media(to_number: str, text: str, media_url: str, media_type: str = "image") -> bool:
    """Send message with media attachment"""
    try:
        service = get_twilio_service()
        
        response = MultimodalResponse(
            text=text,
            media_url=media_url,
            media_type=media_type
        )
        
        return await service.send_message(to_number, response)
        
    except Exception as e:
        logger.error(f"Error in send_message_with_media: {e}")
        return False

async def send_chunked_message(to_number: str, long_text: str) -> bool:
    """Send a long message as chunks"""
    try:
        service = get_twilio_service()
        return await service.send_message(to_number, long_text, chunk_messages=True)
        
    except Exception as e:
        logger.error(f"Error in send_chunked_message: {e}")
        return False

# ==================== UTILITY FUNCTIONS ====================

def validate_phone_number(phone_number: str) -> bool:
    """Validate WhatsApp phone number format"""
    # Remove whatsapp: prefix if present
    cleaned = phone_number.replace('whatsapp:', '')
    
    # Should start with + and contain only digits after that
    pattern = r'^\+\d{10,15}$'
    return bool(re.match(pattern, cleaned))

def format_whatsapp_number(phone_number: str) -> str:
    """Format phone number for WhatsApp"""
    if phone_number.startswith('whatsapp:'):
        return phone_number
    elif phone_number.startswith('+'):
        return f"whatsapp:{phone_number}"
    else:
        return f"whatsapp:+{phone_number}"

def clean_message_text(text: str) -> str:
    """Clean and prepare text for WhatsApp"""
    if not isinstance(text, str):
        text = str(text)
    
    # Remove excessive whitespace
    text = ' '.join(text.split())
    
    # Remove control characters except newlines and tabs
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
    
    # Limit consecutive newlines
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
    
    return text.strip()

def estimate_message_chunks(text: str, chunk_size: int = 1500) -> int:
    """Estimate how many chunks a message will be split into"""
    if len(text) <= chunk_size:
        return 1
    
    # Simple estimation - actual chunking may vary due to smart breaking
    return (len(text) + chunk_size - 1) // chunk_size

def get_service_status() -> Dict[str, Any]:
    """Get status of the Twilio service"""
    try:
        service = get_twilio_service()
        account_info = service.get_account_info()
        
        return {
            "service_active": True,
            "account_status": account_info.get("status", "unknown"),
            "from_number": service.from_number,
            "message_limits": {
                "max_length": service.max_message_length,
                "safe_length": service.safe_message_length
            }
        }
        
    except Exception as e:
        return {
            "service_active": False,
            "error": str(e)
        }

# ==================== ERROR HANDLING ====================

class TwilioServiceError(Exception):
    """Custom exception for Twilio service errors"""
    pass

class MessageTooLongError(TwilioServiceError):
    """Exception for messages that are too long"""
    pass

class InvalidPhoneNumberError(TwilioServiceError):
    """Exception for invalid phone numbers"""
    pass

class MediaUploadError(TwilioServiceError):
    """Exception for media upload failures"""
    pass

# ==================== TESTING UTILITIES ====================

async def test_connection() -> bool:
    """Test Twilio connection"""
    try:
        service = get_twilio_service()
        account_info = service.get_account_info()
        return "error" not in account_info
        
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False

async def send_test_message(to_number: str) -> bool:
    """Send a test message to verify functionality"""
    try:
        test_text = "🤖 Test message from Visexa AI Bot - Service is working correctly!"
        return await send_whatsapp_message(to_number, test_text)
        
    except Exception as e:
        logger.error(f"Test message failed: {e}")
        return False