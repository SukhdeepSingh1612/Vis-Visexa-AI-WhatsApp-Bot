# app/image_generation.py - Enhanced Image Generation Service

import os
import asyncio
import logging
import requests
import base64
import hashlib
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
from io import BytesIO
from PIL import Image
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ImageGenerationResult:
    """Result of image generation"""
    success: bool
    url: Optional[str] = None
    local_path: Optional[str] = None
    error: Optional[str] = None
    service_used: Optional[str] = None
    generation_time: Optional[float] = None
    metadata: Optional[Dict] = None

class ImageGenerator:
    """Enhanced image generation service with multiple AI providers"""
    
    def __init__(self):
        # API Keys
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.stability_api_key = os.getenv("STABILITY_API_KEY") 
        self.huggingface_api_key = os.getenv("HUGGINGFACE_API_KEY")
        
        # Configuration
        self.base_url = os.getenv("BASE_URL", "http://localhost:3002")
        self.image_dir = Path("./generated_images")
        self.image_dir.mkdir(exist_ok=True)
        
        # Service configuration
        self.max_retries = 3
        self.timeout = 30
        self.generation_cache = {}
        
        logger.info(f"ImageGenerator initialized with {self._get_available_services()} services")
    
    def _get_available_services(self) -> List[str]:
        """Get list of available image generation services"""
        services = []
        if self.openai_api_key:
            services.append("OpenAI DALL-E")
        if self.stability_api_key:
            services.append("Stability AI")
        if self.huggingface_api_key:
            services.append("HuggingFace")
        services.append("Fallback Generator")
        return services
    
    async def generate_image(self, prompt: str, style: str = "realistic", 
                           size: str = "1024x1024", user_id: str = "default") -> ImageGenerationResult:
        """
        Generate image using available AI services with fallback
        
        Args:
            prompt: Text description of the image
            style: Image style (realistic, artistic, cartoon, etc.)
            size: Image dimensions (1024x1024, 512x512, etc.)
            user_id: User identifier for rate limiting
        
        Returns:
            ImageGenerationResult with generation details
        """
        start_time = datetime.now()
        
        try:
            # Validate inputs
            if not prompt or len(prompt.strip()) < 3:
                return ImageGenerationResult(
                    success=False,
                    error="Prompt too short. Please provide a detailed description."
                )
            
            # Check cache first
            cache_key = self._get_cache_key(prompt, style, size)
            if cache_key in self.generation_cache:
                logger.info("Returning cached image")
                cached = self.generation_cache[cache_key]
                return ImageGenerationResult(
                    success=True,
                    url=cached["url"],
                    local_path=cached["local_path"],
                    service_used="Cache",
                    generation_time=0.1
                )
            
            # Try services in priority order
            services = [
                ("OpenAI DALL-E", self._generate_with_openai),
                ("Stability AI", self._generate_with_stability),
                ("HuggingFace", self._generate_with_huggingface),
                ("Fallback", self._generate_with_fallback)
            ]
            
            for service_name, service_func in services:
                try:
                    logger.info(f"Attempting image generation with {service_name}")
                    
                    if service_name == "OpenAI DALL-E" and not self.openai_api_key:
                        continue
                    elif service_name == "Stability AI" and not self.stability_api_key:
                        continue
                    elif service_name == "HuggingFace" and not self.huggingface_api_key:
                        continue
                    
                    result = await service_func(prompt, style, size, user_id)
                    
                    if result.success:
                        generation_time = (datetime.now() - start_time).total_seconds()
                        result.generation_time = generation_time
                        result.service_used = service_name
                        
                        # Cache successful result
                        self.generation_cache[cache_key] = {
                            "url": result.url,
                            "local_path": result.local_path,
                            "timestamp": datetime.now()
                        }
                        
                        logger.info(f"Image generated successfully with {service_name} in {generation_time:.2f}s")
                        return result
                    else:
                        logger.warning(f"{service_name} failed: {result.error}")
                        
                except Exception as e:
                    logger.error(f"Error with {service_name}: {e}")
                    continue
            
            # All services failed
            return ImageGenerationResult(
                success=False,
                error="All image generation services are currently unavailable. Please try again later.",
                generation_time=(datetime.now() - start_time).total_seconds()
            )
            
        except Exception as e:
            logger.error(f"Critical error in image generation: {e}")
            return ImageGenerationResult(
                success=False,
                error=f"Image generation failed: {str(e)}",
                generation_time=(datetime.now() - start_time).total_seconds()
            )
    
    async def _generate_with_openai(self, prompt: str, style: str, size: str, user_id: str) -> ImageGenerationResult:
        """Generate image using OpenAI DALL-E"""
        try:
            import openai
            from openai import OpenAI
            
            client = OpenAI(api_key=self.openai_api_key)
            
            # Enhance prompt and map size
            enhanced_prompt = self._enhance_prompt_for_openai(prompt, style)
            openai_size = self._map_size_for_openai(size)
            
            logger.info(f"OpenAI request - Prompt: {enhanced_prompt[:50]}..., Size: {openai_size}")
            
            response = await asyncio.to_thread(
                client.images.generate,
                model="dall-e-3",
                prompt=enhanced_prompt,
                size=openai_size,
                quality="standard",
                n=1
            )
            
            image_url = response.data[0].url
            local_path = await self._download_and_save_image(image_url, prompt, "openai")
            
            # Create public URL
            public_url = f"{self.base_url}/media/{Path(local_path).name}"
            
            return ImageGenerationResult(
                success=True,
                url=public_url,
                local_path=local_path,
                metadata={
                    "prompt_used": enhanced_prompt,
                    "original_size": openai_size,
                    "model": "dall-e-3"
                }
            )
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return ImageGenerationResult(success=False, error=f"OpenAI error: {str(e)}")
    
    async def _generate_with_stability(self, prompt: str, style: str, size: str, user_id: str) -> ImageGenerationResult:
        """Generate image using Stability AI"""
        try:
            import aiohttp
            
            # Enhance prompt for Stability AI
            enhanced_prompt = self._enhance_prompt_for_stability(prompt, style)
            width, height = self._parse_size(size)
            
            # Stability AI API endpoint
            url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
            
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.stability_api_key}",
            }
            
            body = {
                "text_prompts": [
                    {
                        "text": enhanced_prompt,
                        "weight": 1
                    }
                ],
                "cfg_scale": 7,
                "height": height,
                "width": width,
                "samples": 1,
                "steps": 30,
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=body, timeout=self.timeout) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Stability AI API error: {response.status} - {error_text}")
                    
                    response_data = await response.json()
                    
                    if not response_data.get("artifacts"):
                        raise Exception("No image artifacts returned from Stability AI")
                    
                    # Get first image
                    image_data = response_data["artifacts"][0]
                    base64_image = image_data["base64"]
                    
                    # Save image locally
                    local_path = await self._save_base64_image(base64_image, prompt, "stability")
                    public_url = f"{self.base_url}/media/{Path(local_path).name}"
                    
                    return ImageGenerationResult(
                        success=True,
                        url=public_url,
                        local_path=local_path,
                        metadata={
                            "prompt_used": enhanced_prompt,
                            "dimensions": f"{width}x{height}",
                            "model": "stable-diffusion-xl-1024-v1-0"
                        }
                    )
                    
        except Exception as e:
            logger.error(f"Stability AI generation error: {e}")
            return ImageGenerationResult(success=False, error=f"Stability AI error: {str(e)}")
    
    async def _generate_with_huggingface(self, prompt: str, style: str, size: str, user_id: str) -> ImageGenerationResult:
        """Generate image using HuggingFace"""
        try:
            import aiohttp
            
            # Use a free HuggingFace model
            model_id = "stabilityai/stable-diffusion-2-1"
            api_url = f"https://api-inference.huggingface.co/models/{model_id}"
            
            headers = {
                "Authorization": f"Bearer {self.huggingface_api_key}",
                "Content-Type": "application/json"
            }
            
            enhanced_prompt = self._enhance_prompt_for_huggingface(prompt, style)
            
            payload = {
                "inputs": enhanced_prompt,
                "parameters": {
                    "guidance_scale": 7.5,
                    "num_inference_steps": 20
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(api_url, headers=headers, json=payload, timeout=self.timeout) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"HuggingFace API error: {response.status} - {error_text}")
                    
                    image_bytes = await response.read()
                    
                    # Save image locally
                    local_path = await self._save_image_bytes(image_bytes, prompt, "huggingface")
                    public_url = f"{self.base_url}/media/{Path(local_path).name}"
                    
                    return ImageGenerationResult(
                        success=True,
                        url=public_url,
                        local_path=local_path,
                        metadata={
                            "prompt_used": enhanced_prompt,
                            "model": model_id
                        }
                    )
                    
        except Exception as e:
            logger.error(f"HuggingFace generation error: {e}")
            return ImageGenerationResult(success=False, error=f"HuggingFace error: {str(e)}")
    
    async def _generate_with_fallback(self, prompt: str, style: str, size: str, user_id: str) -> ImageGenerationResult:
        """Generate placeholder image as fallback"""
        try:
            width, height = self._parse_size(size)
            
            # Create a simple placeholder image
            img = Image.new('RGB', (width, height), color='lightblue')
            
            # You could add text to the image here using PIL's ImageDraw
            # For now, just create a solid color
            
            filename = self._generate_filename(prompt, "fallback")
            local_path = self.image_dir / filename
            
            img.save(local_path, 'PNG')
            public_url = f"{self.base_url}/media/{filename}"
            
            return ImageGenerationResult(
                success=True,
                url=public_url,
                local_path=str(local_path),
                metadata={
                    "type": "fallback",
                    "prompt": prompt[:50],
                    "dimensions": f"{width}x{height}"
                }
            )
            
        except Exception as e:
            logger.error(f"Fallback generation error: {e}")
            return ImageGenerationResult(success=False, error=f"Fallback error: {str(e)}")
    
    # Helper methods
    def _get_cache_key(self, prompt: str, style: str, size: str) -> str:
        """Generate cache key for image"""
        content = f"{prompt}_{style}_{size}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _enhance_prompt_for_openai(self, prompt: str, style: str) -> str:
        """Enhance prompt for OpenAI DALL-E"""
        enhanced = prompt
        
        # Add quality modifiers
        if "high quality" not in enhanced.lower():
            enhanced += ", high quality, detailed"
        
        # Add style-specific enhancements
        style_enhancements = {
            "realistic": ", photorealistic, sharp focus",
            "artistic": ", artistic style, painted, creative",
            "cartoon": ", cartoon style, animated, colorful",
            "professional": ", professional, clean, business style"
        }
        
        if style in style_enhancements:
            enhanced += style_enhancements[style]
        
        return enhanced
    
    def _enhance_prompt_for_stability(self, prompt: str, style: str) -> str:
        """Enhance prompt for Stability AI"""
        enhanced = prompt
        
        style_modifiers = {
            "realistic": ", photorealistic, high detail, sharp focus, professional photography",
            "artistic": ", artistic, painted, creative, beautiful, masterpiece",
            "cartoon": ", cartoon style, animated, colorful, fun, illustration",
            "professional": ", professional, clean, business style, corporate",
            "vintage": ", vintage style, retro, classic, aged"
        }
        
        if style in style_modifiers:
            enhanced += style_modifiers[style]
        
        # Add general quality terms
        enhanced += ", high quality, detailed"
        
        return enhanced
    
    def _enhance_prompt_for_huggingface(self, prompt: str, style: str) -> str:
        """Enhance prompt for HuggingFace models"""
        enhanced = prompt
        
        # Add basic quality terms
        enhanced += ", high quality, detailed"
        
        if style == "artistic":
            enhanced += ", artistic, painted"
        elif style == "realistic":
            enhanced += ", photorealistic"
        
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
    
    def _generate_filename(self, prompt: str, service: str, extension: str = '.png') -> str:
        """Generate unique filename for image"""
        # Create safe filename from prompt
        safe_prompt = "".join(c for c in prompt[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_prompt = safe_prompt.replace(' ', '_')
        
        # Add timestamp and service
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{service}_{safe_prompt}_{timestamp}{extension}"
        
        return filename
    
    async def _download_and_save_image(self, url: str, prompt: str, service: str) -> str:
        """Download image from URL and save locally"""
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=self.timeout) as response:
                    if response.status != 200:
                        raise Exception(f"Failed to download image: {response.status}")
                    
                    image_data = await response.read()
                    
            filename = self._generate_filename(prompt, service)
            local_path = self.image_dir / filename
            
            with open(local_path, 'wb') as f:
                f.write(image_data)
            
            logger.info(f"Image saved to {local_path}")
            return str(local_path)
            
        except Exception as e:
            logger.error(f"Error downloading image: {e}")
            raise
    
    async def _save_base64_image(self, base64_data: str, prompt: str, service: str) -> str:
        """Save base64 encoded image"""
        try:
            image_data = base64.b64decode(base64_data)
            filename = self._generate_filename(prompt, service)
            local_path = self.image_dir / filename
            
            with open(local_path, 'wb') as f:
                f.write(image_data)
            
            logger.info(f"Base64 image saved to {local_path}")
            return str(local_path)
            
        except Exception as e:
            logger.error(f"Error saving base64 image: {e}")
            raise
    
    async def _save_image_bytes(self, image_bytes: bytes, prompt: str, service: str) -> str:
        """Save image from bytes"""
        try:
            filename = self._generate_filename(prompt, service)
            local_path = self.image_dir / filename
            
            with open(local_path, 'wb') as f:
                f.write(image_bytes)
            
            logger.info(f"Image bytes saved to {local_path}")
            return str(local_path)
            
        except Exception as e:
            logger.error(f"Error saving image bytes: {e}")
            raise
    
    def cleanup_old_images(self, days_old: int = 7) -> int:
        """Clean up images older than specified days"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_old)
            deleted_count = 0
            
            for image_file in self.image_dir.glob("*.png"):
                file_time = datetime.fromtimestamp(image_file.stat().st_mtime)
                if file_time < cutoff_date:
                    image_file.unlink()
                    deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} old images")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up images: {e}")
            return 0
    
    def get_generation_stats(self) -> Dict[str, Any]:
        """Get image generation statistics"""
        try:
            image_files = list(self.image_dir.glob("*.png"))
            total_size = sum(f.stat().st_size for f in image_files)
            
            return {
                "total_images": len(image_files),
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "cache_entries": len(self.generation_cache),
                "available_services": self._get_available_services(),
                "storage_path": str(self.image_dir)
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {"error": str(e)}

# Global instance
_image_generator = None

def get_image_generator() -> ImageGenerator:
    """Get the global image generator instance"""
    global _image_generator
    if _image_generator is None:
        _image_generator = ImageGenerator()
    return _image_generator

# Convenience function
async def generate_image(prompt: str, style: str = "realistic", 
                        size: str = "1024x1024", user_id: str = "default") -> ImageGenerationResult:
    """Generate image using the global generator instance"""
    generator = get_image_generator()
    return await generator.generate_image(prompt, style, size, user_id)