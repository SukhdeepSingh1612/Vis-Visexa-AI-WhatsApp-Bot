# app/image_generation.py - Image Generation Service

import os
import requests
import base64
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json
from io import BytesIO
from PIL import Image
import hashlib

logger = logging.getLogger(__name__)

class ImageGenerator:
    """Handle image generation using various AI services"""
    
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.stability_api_key = os.getenv("STABILITY_API_KEY")
        self.replicate_api_key = os.getenv("REPLICATE_API_TOKEN")
        self.huggingface_api_key = os.getenv("HUGGINGFACE_API_KEY")
        
        # Image storage directory
        self.image_dir = "./generated_images"
        os.makedirs(self.image_dir, exist_ok=True)
        
        # Rate limiting and caching
        self.generation_cache = {}
    
    async def generate_image(self, prompt: str, style: str = "realistic", size: str = "1024x1024") -> Dict[str, Any]:
        """
        Generate image using available AI services
        
        Args:
            prompt: Text description of the image
            style: Image style (realistic, artistic, cartoon, etc.)
            size: Image dimensions (1024x1024, 512x512, etc.)
        
        Returns:
            Dict with image_url, local_path, success status
        """
        try:
            # Check cache first
            cache_key = self._get_cache_key(prompt, style, size)
            if cache_key in self.generation_cache:
                logger.info("Returning cached image")
                return self.generation_cache[cache_key]
            
            # Try different services in order of preference
            result = None
            
            # 1. Try OpenAI DALL-E (most reliable)
            if self.openai_api_key:
                result = await self._generate_with_openai(prompt, size)
                if result.get("success"):
                    self.generation_cache[cache_key] = result
                    return result
            
            # 2. Try Stability AI
            if self.stability_api_key:
                result = await self._generate_with_stability(prompt, style, size)
                if result.get("success"):
                    self.generation_cache[cache_key] = result
                    return result
            
            # 3. Try Hugging Face (free tier available)
            if self.huggingface_api_key:
                result = await self._generate_with_huggingface(prompt)
                if result.get("success"):
                    self.generation_cache[cache_key] = result
                    return result
            
            # 4. Fallback to free service
            result = await self._generate_with_free_service(prompt)
            if result.get("success"):
                self.generation_cache[cache_key] = result
                return result
            
            return {
                "success": False,
                "error": "No image generation services available. Please configure API keys.",
                "image_url": None,
                "local_path": None
            }
            
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return {
                "success": False,
                "error": f"Image generation failed: {str(e)}",
                "image_url": None,
                "local_path": None
            }
    
    async def _generate_with_openai(self, prompt: str, size: str) -> Dict[str, Any]:
        """Generate image using OpenAI DALL-E"""
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.openai_api_key)
            
            # Map size to OpenAI format
            openai_size = self._map_size_for_openai(size)
            
            response = client.images.generate(
                model="dall-e-3",
                prompt=self._enhance_prompt(prompt),
                size=openai_size,
                quality="standard",
                n=1,
            )
            
            image_url = response.data[0].url
            
            # Download and save image locally
            local_path = await self._download_and_save_image(image_url, prompt)
            
            return {
                "success": True,
                "image_url": image_url,
                "local_path": local_path,
                "service": "OpenAI DALL-E 3",
                "prompt_used": self._enhance_prompt(prompt)
            }
            
        except Exception as e:
            logger.error(f"OpenAI image generation error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _generate_with_stability(self, prompt: str, style: str, size: str) -> Dict[str, Any]:
        """Generate image using Stability AI"""
        try:
            url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
            
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.stability_api_key}",
            }
            
            # Map size to width/height
            width, height = self._parse_size(size)
            
            body = {
                "text_prompts": [
                    {
                        "text": self._enhance_prompt_for_stability(prompt, style)
                    }
                ],
                "cfg_scale": 7,
                "height": height,
                "width": width,
                "samples": 1,
                "steps": 30,
            }
            
            response = requests.post(url, headers=headers, json=body)
            
            if response.status_code != 200:
                return {"success": False, "error": f"Stability API error: {response.status_code}"}
            
            data = response.json()
            
            # Save base64 image
            image_base64 = data["artifacts"][0]["base64"]
            local_path = await self._save_base64_image(image_base64, prompt)
            
            return {
                "success": True,
                "image_url": None,  # Stability returns base64, not URL
                "local_path": local_path,
                "service": "Stability AI",
                "prompt_used": self._enhance_prompt_for_stability(prompt, style)
            }
            
        except Exception as e:
            logger.error(f"Stability AI error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _generate_with_huggingface(self, prompt: str) -> Dict[str, Any]:
        """Generate image using Hugging Face"""
        try:
            # Use Stable Diffusion on Hugging Face
            api_url = "https://api-inference.huggingface.co/models/runwayml/stable-diffusion-v1-5"
            headers = {"Authorization": f"Bearer {self.huggingface_api_key}"}
            
            response = requests.post(
                api_url,
                headers=headers,
                json={"inputs": self._enhance_prompt(prompt)}
            )
            
            if response.status_code != 200:
                return {"success": False, "error": f"HuggingFace API error: {response.status_code}"}
            
            # Save image bytes
            local_path = await self._save_image_bytes(response.content, prompt)
            
            return {
                "success": True,
                "image_url": None,
                "local_path": local_path,
                "service": "Hugging Face",
                "prompt_used": self._enhance_prompt(prompt)
            }
            
        except Exception as e:
            logger.error(f"Hugging Face error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _generate_with_free_service(self, prompt: str) -> Dict[str, Any]:
        """Generate placeholder or use free service"""
        try:
            # Create a simple placeholder image with the prompt text
            local_path = await self._create_placeholder_image(prompt)
            
            return {
                "success": True,
                "image_url": None,
                "local_path": local_path,
                "service": "Placeholder Generator",
                "prompt_used": prompt,
                "note": "This is a placeholder. Configure image generation APIs for AI-generated images."
            }
            
        except Exception as e:
            logger.error(f"Placeholder generation error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _download_and_save_image(self, image_url: str, prompt: str) -> str:
        """Download image from URL and save locally"""
        try:
            response = requests.get(image_url)
            response.raise_for_status()
            
            # Generate filename
            filename = self._generate_filename(prompt)
            local_path = os.path.join(self.image_dir, filename)
            
            with open(local_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Image saved to {local_path}")
            return local_path
            
        except Exception as e:
            logger.error(f"Error downloading image: {e}")
            raise
    
    async def _save_base64_image(self, base64_string: str, prompt: str) -> str:
        """Save base64 image to file"""
        try:
            image_data = base64.b64decode(base64_string)
            filename = self._generate_filename(prompt)
            local_path = os.path.join(self.image_dir, filename)
            
            with open(local_path, 'wb') as f:
                f.write(image_data)
            
            logger.info(f"Base64 image saved to {local_path}")
            return local_path
            
        except Exception as e:
            logger.error(f"Error saving base64 image: {e}")
            raise
    
    async def _save_image_bytes(self, image_bytes: bytes, prompt: str) -> str:
        """Save image bytes to file"""
        try:
            filename = self._generate_filename(prompt)
            local_path = os.path.join(self.image_dir, filename)
            
            with open(local_path, 'wb') as f:
                f.write(image_bytes)
            
            logger.info(f"Image bytes saved to {local_path}")
            return local_path
            
        except Exception as e:
            logger.error(f"Error saving image bytes: {e}")
            raise
    
    async def _create_placeholder_image(self, prompt: str) -> str:
        """Create a placeholder image with text"""
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # Create image
            img = Image.new('RGB', (512, 512), color='lightblue')
            draw = ImageDraw.Draw(img)
            
            # Add text
            try:
                font = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Wrap text
            wrapped_text = self._wrap_text(prompt, 40)
            
            # Calculate text position
            bbox = draw.textbbox((0, 0), wrapped_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (512 - text_width) // 2
            y = (512 - text_height) // 2
            
            # Draw text
            draw.text((x, y), wrapped_text, fill='black', font=font, align='center')
            
            # Add border
            draw.rectangle([10, 10, 502, 502], outline='darkblue', width=3)
            
            # Add title
            draw.text((20, 20), "AI Image Request:", fill='darkblue', font=font)
            
            # Save
            filename = self._generate_filename(prompt, extension='.png')
            local_path = os.path.join(self.image_dir, filename)
            img.save(local_path)
            
            return local_path
            
        except Exception as e:
            logger.error(f"Error creating placeholder: {e}")
            raise
    
    def _enhance_prompt(self, prompt: str) -> str:
        """Enhance prompt for better image generation"""
        enhanced = prompt
        
        # Add quality modifiers
        if "high quality" not in enhanced.lower():
            enhanced += ", high quality, detailed"
        
        # Add style hints if none present
        style_words = ["realistic", "artistic", "cartoon", "photo", "painting", "sketch"]
        if not any(word in enhanced.lower() for word in style_words):
            enhanced += ", photorealistic"
        
        return enhanced
    
    def _enhance_prompt_for_stability(self, prompt: str, style: str) -> str:
        """Enhance prompt specifically for Stability AI"""
        enhanced = self._enhance_prompt(prompt)
        
        style_modifiers = {
            "realistic": ", photorealistic, high detail, sharp focus",
            "artistic": ", artistic, painted, creative, beautiful",
            "cartoon": ", cartoon style, animated, colorful, fun",
            "professional": ", professional, clean, business style",
            "vintage": ", vintage style, retro, classic"
        }
        
        if style in style_modifiers:
            enhanced += style_modifiers[style]
        
        return enhanced
    
    def _map_size_for_openai(self, size: str) -> str:
        """Map size to OpenAI supported formats"""
        size_map = {
            "512x512": "1024x1024",  # OpenAI doesn't support 512x512 in DALL-E 3
            "1024x1024": "1024x1024",
            "1792x1024": "1792x1024",
            "1024x1792": "1024x1792"
        }
        return size_map.get(size, "1024x1024")
    
    def _parse_size(self, size: str) -> tuple:
        """Parse size string to width, height"""
        try:
            width, height = map(int, size.split('x'))
            return width, height
        except:
            return 1024, 1024
    
    def _generate_filename(self, prompt: str, extension: str = '.png') -> str:
        """Generate unique filename for image"""
        # Create hash of prompt + timestamp
        hash_input = f"{prompt}_{datetime.now().isoformat()}"
        hash_object = hashlib.md5(hash_input.encode())
        hash_hex = hash_object.hexdigest()[:8]
        
        # Clean prompt for filename
        clean_prompt = "".join(c for c in prompt[:20] if c.isalnum() or c in (' ', '-', '_')).rstrip()
        clean_prompt = clean_prompt.replace(' ', '_')
        
        return f"{clean_prompt}_{hash_hex}{extension}"
    
    def _get_cache_key(self, prompt: str, style: str, size: str) -> str:
        """Generate cache key"""
        return hashlib.md5(f"{prompt}_{style}_{size}".encode()).hexdigest()
    
    def _wrap_text(self, text: str, width: int) -> str:
        """Wrap text to specified width"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= width:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)

# Global image generator instance
_image_generator = None

def get_image_generator() -> ImageGenerator:
    """Get the global image generator instance"""
    global _image_generator
    if _image_generator is None:
        _image_generator = ImageGenerator()
    return _image_generator

# Convenience function
async def generate_image(prompt: str, style: str = "realistic", size: str = "1024x1024") -> Dict[str, Any]:
    """Generate an image with the given prompt"""
    generator = get_image_generator()
    return await generator.generate_image(prompt, style, size)