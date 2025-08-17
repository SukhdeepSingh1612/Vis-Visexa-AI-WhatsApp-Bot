# app/multimodal_handler.py - Enhanced WhatsApp handler with image generation

import os
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
import asyncio

from app.image_generation import generate_image, get_image_generator
from app.vis_agent import process_whatsapp_message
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
            r'(?:can\s+you\s+)?(?:please\s+)?(?:create|generate|make|draw)\s+(.+?)(?:\s+image|\s+picture|\s+photo)?',
            r'/image\s+(.+)',  # Command format
        ]
        
        # Compiled regex patterns
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.image_triggers]
        
        # Style detection keywords
        self.style_keywords = {
            'realistic': ['realistic', 'photorealistic', 'photo', 'real'],
            'artistic': ['artistic', 'art', 'painting', 'painted', 'drawn'],
            'cartoon': ['cartoon', 'animated', 'anime', 'comic'],
            'professional': ['professional', 'business', 'corporate', 'formal'],
            'vintage': ['vintage', 'retro', 'old', 'classic'],
            'modern': ['modern', 'contemporary', 'sleek', 'minimalist']
        }
    
    async def process_message(self, message: str, user_id: str) -> MultimodalResponse:
        """Process a message that might contain multimodal requests"""
        try:
            # Check if it's an image generation request
            image_prompt = self._extract_image_prompt(message)
            if image_prompt:
                return await self._handle_image_generation(image_prompt, message, user_id)
            
            # Check if it's a regular command
            if is_command(message):
                command_result = await process_command(message, user_id)
                return self._convert_command_result(command_result)
            
            # Handle as regular conversation
            response_text = await process_whatsapp_message(message, user_id)
            
            # Check if the response suggests creating an image
            if self._should_suggest_image_creation(message, response_text):
                response_text += self._add_image_creation_suggestion(message)
            
            return MultimodalResponse(
                text=response_text,
                success=True
            )
            
        except Exception as e:
            logger.error(f"Error processing multimodal message: {e}")
            return MultimodalResponse(
                text="I'm experiencing some technical difficulties. Please try again in a moment.",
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
            
            # Generate processing message
            processing_text = f"🎨 **Creating your image...**\n\n🖼️ **Prompt:** {prompt}\n🎭 **Style:** {style.title()}\n📐 **Size:** {size}\n\n⏳ This might take a moment..."
            
            # Start image generation
            logger.info(f"Generating image for user {user_id}: {prompt}")
            
            result = await generate_image(prompt, style, size)
            
            if not result.get("success"):
                error_msg = result.get("error", "Unknown error occurred")
                
                return MultimodalResponse(
                    text=f"🚫 **Image Generation Failed**\n\n❌ Error: {error_msg}\n\n💡 **Try:**\n• Simplifying your description\n• Being more specific\n• Checking your request doesn't violate content policies\n\n🔄 Example: `/image a sunset over mountains`",
                    success=False,
                    error_message=error_msg
                )
            
            # Successful generation
            service_used = result.get("service", "AI Service")
            prompt_used = result.get("prompt_used", prompt)
            local_path = result.get("local_path")
            image_url = result.get("image_url")
            
            success_text = f"✅ **Image Created Successfully!**\n\n🎨 **Generated by:** {service_used}\n🖼️ **Prompt:** {prompt_used}\n🎭 **Style:** {style.title()}\n📐 **Dimensions:** {size}"
            
            # Add service-specific notes
            if "Placeholder" in service_used:
                success_text += f"\n\n⚠️ **Note:** {result.get('note', 'Placeholder image created')}"
                success_text += "\n\n🔧 **To get AI-generated images:** Configure image generation API keys in your environment."
            else:
                success_text += f"\n\n🚀 **Want another?** Just ask me to create something else!"
            
            # Add image creation tips
            success_text += f"\n\n💡 **Pro Tips:**\n• Be specific in descriptions\n• Try different styles: realistic, artistic, cartoon\n• Specify sizes: small, large, square, wide"
            
            return MultimodalResponse(
                text=success_text,
                media_url=image_url,
                media_type="image",
                local_path=local_path,
                success=True,
                metadata={
                    "prompt": prompt,
                    "style": style,
                    "size": size,
                    "service": service_used,
                    "generation_time": result.get("generation_time")
                }
            )
            
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return MultimodalResponse(
                text=f"🚫 **Image Generation Error**\n\n❌ Technical error: {str(e)}\n\n🔄 Please try again with a simpler request.\n\n💡 Example: `create an image of a cat`",
                success=False,
                error_message=str(e)
            )
    
    def _should_suggest_image_creation(self, message: str, response: str) -> bool:
        """Determine if we should suggest image creation"""
        # Suggest image creation for visual concepts
        visual_keywords = [
            'look like', 'appearance', 'visual', 'design', 'color', 'shape',
            'picture', 'photo', 'image', 'drawing', 'sketch', 'illustration',
            'show', 'see', 'visualize', 'imagine', 'envision'
        ]
        
        message_lower = message.lower()
        
        # Don't suggest if they already asked for an image
        if self._extract_image_prompt(message):
            return False
        
        # Don't suggest for commands
        if is_command(message):
            return False
        
        # Suggest if they're asking about visual things
        return any(keyword in message_lower for keyword in visual_keywords)
    
    def _add_image_creation_suggestion(self, message: str) -> str:
        """Add image creation suggestion to response"""
        suggestions = [
            "\n\n🎨 **Want to see it?** I can create an image for you! Just say 'create an image of [description]'",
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
                "requires_confirmation": command_result.requires_confirmation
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