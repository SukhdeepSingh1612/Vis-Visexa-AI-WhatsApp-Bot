# app/multimodal_handler.py - Enhanced WhatsApp handler with image generation

import os
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
import asyncio

from app.image_generation import generate_image, get_image_generator
from app.vis_agent import process_whatsapp_message as process_vis_message
from app.command_handler import process_command, is_command, CommandResult

logger = logging.getLogger(__name__)

@dataclass
class MultimodalResponse:
    """Response that can contain text, images, and other media"""
    text: str
    media_url: Optional[str] = None
    media_type: Optional[str] = None  # 'image', 'video', 'audio', 'document'
    local_path: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None
    metadata: Optional[Dict] = None

class MultimodalMessageHandler:
    """Handle multimodal WhatsApp messages including image generation"""
    
    def __init__(self):
        self.image_generator = get_image_generator()
        
        # Image generation triggers
        self.image_triggers = [
            r'create\s+(?:an?\s+)?image\s+(?:of\s+)?(.+)',
            r'generate\s+(?:an?\s+)?(?:image|picture|photo)\s+(?:of\s+)?(.+)',
            r'draw\s+(?:me\s+)?(?:an?\s+)?(.+)',
            r'make\s+(?:me\s+)?(?:an?\s+)?(?:image|picture|photo)\s+(?:of\s+)?(.+)',
            r'show\s+(?:me\s+)?(?:an?\s+)?(?:image|picture|photo)\s+(?:of\s+)?(.+)',
            r'(?:can\s+you\s+)?(?:please\s+)?(?:create|generate|make|draw)\s+(.+?)(?:\s+image|\s+picture|\s+photo)?$',
            r'i\s+want\s+(?:an?\s+)?(?:image|picture|photo)\s+(?:of\s+)?(.+)',
            r'(?:could\s+you\s+)?(?:please\s+)?paint\s+(.+)',
            r'(?:visualize|illustrate)\s+(.+)',
        ]
        
        # Compile patterns for efficiency
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.image_triggers]
        
        # Style detection keywords
        self.style_keywords = {
            "realistic": ["realistic", "photorealistic", "real", "photo", "photograph"],
            "artistic": ["artistic", "art", "painting", "painted", "creative", "stylized"],
            "cartoon": ["cartoon", "animated", "anime", "comic", "illustration"],
            "abstract": ["abstract", "modern", "contemporary", "surreal"],
            "vintage": ["vintage", "retro", "old", "classic", "antique"],
            "minimalist": ["minimalist", "simple", "clean", "minimal"]
        }
    
    async def process_message(self, message: str, user_id: str) -> MultimodalResponse:
        """Process a message and return multimodal response"""
        try:
            logger.info(f"Processing multimodal message: {message}")
            
            # Check if it's an image generation request
            image_prompt = self._extract_image_prompt(message)
            if image_prompt:
                logger.info(f"Image generation request detected: {image_prompt}")
                return await self._handle_image_generation(image_prompt, message, user_id)
            
            # Check if it's a command
            if is_command(message):
                logger.info(f"Command detected: {message}")
                command_result = await process_command(message, user_id)
                return self._convert_command_result(command_result)
            
            # Regular text processing via vis_agent
            logger.info("Processing as regular text message")
            response_text = await process_vis_message(message, user_id)
            
            # Add image generation suggestion occasionally
            if self._should_suggest_image_generation(message):
                response_text += self._get_image_generation_suggestion()
            
            return MultimodalResponse(
                text=response_text,
                success=True
            )
            
        except Exception as e:
            logger.error(f"Error in multimodal processing: {e}")
            return MultimodalResponse(
                text="I'm having trouble processing your message. Please try again in a moment.",
                success=False,
                error_message=str(e)
            )
    
    def _extract_image_prompt(self, message: str) -> Optional[str]:
        """Extract image generation prompt from message"""
        for pattern in self.compiled_patterns:
            match = pattern.search(message)
            if match:
                # Extract the main prompt
                prompt = match.group(1).strip()
                
                # Clean up the prompt
                prompt = self._clean_prompt(prompt)
                
                if len(prompt) > 5:  # Minimum viable prompt length
                    return prompt
        
        return None
    
    def _clean_prompt(self, prompt: str) -> str:
        """Clean and enhance the image prompt"""
        # Remove common filler words at the end
        filler_words = ['please', 'for me', 'if you can', 'thank you']
        for filler in filler_words:
            if prompt.lower().endswith(filler):
                prompt = prompt[:-len(filler)].strip()
        
        # Remove quotes if present
        prompt = prompt.strip('"\'')
        
        return prompt
    
    def _detect_style(self, message: str) -> str:
        """Detect requested image style from message"""
        message_lower = message.lower()
        
        for style, keywords in self.style_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                return style
        
        return "realistic"  # Default style
    
    def _detect_size(self, message: str) -> str:
        """Detect requested image size from message"""
        size_patterns = [
            r'(\d+)x(\d+)',
            r'(\d+)\s*by\s*(\d+)',
            r'(\d+)\s*×\s*(\d+)'
        ]
        
        for pattern in size_patterns:
            match = re.search(pattern, message)
            if match:
                width, height = match.groups()
                return f"{width}x{height}"
        
        # Check for common size descriptors
        if any(word in message.lower() for word in ['large', 'big', 'huge']):
            return "1792x1024"
        elif any(word in message.lower() for word in ['small', 'tiny', 'thumbnail']):
            return "512x512"
        elif any(word in message.lower() for word in ['square']):
            return "1024x1024"
        elif any(word in message.lower() for word in ['wide', 'landscape']):
            return "1792x1024"
        elif any(word in message.lower() for word in ['tall', 'portrait']):
            return "1024x1792"
        
        return "1024x1024"  # Default size
    
    async def _handle_image_generation(self, prompt: str, original_message: str, user_id: str) -> MultimodalResponse:
        """Handle image generation request"""
        try:
            # Detect style and size preferences
            style = self._detect_style(original_message)
            size = self._detect_size(original_message)
            
            logger.info(f"Generating image with prompt: '{prompt}', style: {style}, size: {size}")
            
            # Generate the image
            image_result = await generate_image(
                prompt=prompt,
                size=size,
                style=style,
                user_id=user_id
            )
            
            if image_result.success:
                response_text = f"🎨 Here's your generated image: '{prompt}'"
                
                # Add style info if specified
                if style != "realistic":
                    response_text += f" (Style: {style})"
                
                return MultimodalResponse(
                    text=response_text,
                    media_url=image_result.url,
                    media_type="image",
                    local_path=image_result.local_path,
                    success=True,
                    metadata={
                        "prompt": prompt,
                        "style": style,
                        "size": size,
                        "generation_time": image_result.generation_time
                    }
                )
            else:
                return MultimodalResponse(
                    text=f"❌ Sorry, I couldn't generate the image: {image_result.error}",
                    success=False,
                    error_message=image_result.error
                )
                
        except Exception as e:
            logger.error(f"Error in image generation: {e}")
            return MultimodalResponse(
                text="❌ Sorry, image generation is temporarily unavailable. Please try again later.",
                success=False,
                error_message=str(e)
            )
    
    def _should_suggest_image_generation(self, message: str) -> bool:
        """Determine if we should suggest image generation capabilities"""
        # Don't suggest if message is very short
        if len(message) < 10:
            return False
        
        # Don't suggest if it's already about images
        if any(word in message.lower() for word in ['image', 'picture', 'photo', 'draw', 'create']):
            return False
        
        # Don't suggest if it's a question about facts/info
        if any(word in message.lower() for word in ['what', 'how', 'when', 'where', 'why', 'who']):
            return False
        
        # Suggest occasionally for descriptive messages
        descriptive_words = ['beautiful', 'amazing', 'colorful', 'bright', 'dark', 'scenic', 'lovely']
        if any(word in message.lower() for word in descriptive_words):
            import random
            return random.random() < 0.3  # 30% chance
        
        return False
    
    def _get_image_generation_suggestion(self) -> str:
        """Get a random image generation suggestion"""
        suggestions = [
            "\n\n💡 **Tip:** I can create an image for you! Just say 'create an image of [description]'",
            "\n\n🖼️ **Visual learner?** Try asking me to generate an image: 'draw me [what you want to see]'",
            "\n\n🎭 **Need a visual?** I can create images! Example: 'make an image of [your idea]'"
        ]
        
        import random
        return random.choice(suggestions)
    
    def _convert_command_result(self, command_result: CommandResult) -> MultimodalResponse:
        """Convert CommandResult to MultimodalResponse"""
        return MultimodalResponse(
            text=command_result.message,
            success=command_result.success,
            metadata={
                "follow_up_actions": command_result.follow_up_actions,
                "requires_confirmation": getattr(command_result, 'requires_confirmation', False)
            }
        )

# Global handler instance
_multimodal_handler = None

def get_multimodal_handler() -> MultimodalMessageHandler:
    """Get the global multimodal handler instance"""
    global _multimodal_handler
    if _multimodal_handler is None:
        _multimodal_handler = MultimodalMessageHandler()
    return _multimodal_handler

# Convenience function
async def process_multimodal_message(message: str, user_id: str) -> MultimodalResponse:
    """Process a multimodal message"""
    handler = get_multimodal_handler()
    return await handler.process_message(message, user_id)