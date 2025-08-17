# app/command_handler.py - Complete command handler with image generation and all functionality

import asyncio
import json
import logging
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

# Import existing modules
from app.business_tools import (
    web_search, get_stock_data, calculate_ai_roi, 
    get_industry_insights, assess_ai_readiness
)
from app.knowledge_base import search_knowledge
from app.redis_utils import redis_conn
from app.image_generation import generate_image

logger = logging.getLogger(__name__)

@dataclass
class CommandResult:
    """Standard command result for backwards compatibility"""
    message: str
    success: bool = True
    follow_up_actions: Optional[List[str]] = None
    media_url: Optional[str] = None
    requires_confirmation: bool = False

@dataclass
class EnhancedCommandResult:
    """Enhanced result of command execution with media support"""
    message: str
    success: bool = True
    follow_up_actions: Optional[List[str]] = None
    media_url: Optional[str] = None
    media_type: Optional[str] = None  # 'image', 'video', 'audio', 'document'
    local_path: Optional[str] = None
    requires_confirmation: bool = False
    metadata: Optional[Dict] = None

class EnhancedCommandHandler:
    """Enhanced command handler with image generation and multimodal support"""
    
    def __init__(self):
        # Include original commands plus new multimodal ones
        self.commands = {
            # Basic Commands
            '/help': self.cmd_help,
            '/start': self.cmd_start,
            '/menu': self.cmd_menu,
            '/info': self.cmd_info,
            
            # Entertainment Commands
            '/play': self.cmd_play,
            '/joke': self.cmd_joke,
            '/quote': self.cmd_quote,
            '/fact': self.cmd_fact,
            '/riddle': self.cmd_riddle,
            
            # Business Commands
            '/search': self.cmd_search,
            '/roi': self.cmd_roi,
            '/industry': self.cmd_industry,
            '/assess': self.cmd_assess,
            '/stock': self.cmd_stock,
            '/news': self.cmd_news,
            
            # Visexa Commands
            '/pricing': self.cmd_pricing,
            '/tools': self.cmd_tools,
            '/demo': self.cmd_demo,
            '/contact': self.cmd_contact,
            '/testimonials': self.cmd_testimonials,
            
            # Utility Commands
            '/weather': self.cmd_weather,
            '/time': self.cmd_time,
            '/reminder': self.cmd_reminder,
            '/translate': self.cmd_translate,
            '/calculate': self.cmd_calculate,
            
            # NEW: Multimodal Commands
            '/image': self.cmd_image,
            '/generate': self.cmd_generate_image,
            '/create': self.cmd_create_image,
            '/draw': self.cmd_draw_image,
            '/art': self.cmd_art_image,
            '/picture': self.cmd_picture,
            
            # Admin Commands
            '/reset': self.cmd_reset,
            '/status': self.cmd_status,
            '/history': self.cmd_history,
        }
        
        # Enhanced command categories with multimodal section
        self.command_categories = {
            'basic': {
                'emoji': '📋',
                'title': 'Basic Commands',
                'commands': ['/help', '/start', '/menu', '/info']
            },
            'multimodal': {
                'emoji': '🎨',
                'title': 'Image Generation',
                'commands': ['/image', '/generate', '/create', '/draw', '/art', '/picture']
            },
            'entertainment': {
                'emoji': '🎮',
                'title': 'Entertainment',
                'commands': ['/play', '/joke', '/quote', '/fact', '/riddle']
            },
            'business': {
                'emoji': '💼',
                'title': 'Business Tools',
                'commands': ['/search', '/roi', '/industry', '/assess', '/stock', '/news']
            },
            'visexa': {
                'emoji': '🏢',
                'title': 'Visexa Services',
                'commands': ['/pricing', '/tools', '/demo', '/contact', '/testimonials']
            },
            'utilities': {
                'emoji': '🛠️',
                'title': 'Utilities',
                'commands': ['/weather', '/time', '/reminder', '/translate', '/calculate']
            },
            'admin': {
                'emoji': '⚙️',
                'title': 'Admin',
                'commands': ['/reset', '/status', '/history']
            }
        }
        
        # Enhanced command descriptions including image commands
        self.command_descriptions = {
            # Original commands (keeping existing descriptions)
            '/help': 'Show all available commands',
            '/start': 'Welcome message and introduction',
            '/menu': 'Display main menu options',
            '/info': 'Information about Visexa',
            
            # NEW: Image generation commands
            '/image': 'Generate AI images from text descriptions',
            '/generate': 'Generate images using AI (same as /image)',
            '/create': 'Create images from your descriptions',
            '/draw': 'Draw/sketch images using AI',
            '/art': 'Create artistic images and artwork',
            '/picture': 'Generate pictures from text',
            
            # Entertainment commands
            '/play': 'Play mini-games (guess, trivia, math)',
            '/joke': 'Get a random joke',
            '/quote': 'Get an inspirational quote',
            '/fact': 'Learn a fun fact',
            '/riddle': 'Get a riddle to solve',
            
            # Business commands
            '/search': 'Search the web for information',
            '/roi': 'Calculate AI return on investment',
            '/industry': 'Get industry-specific AI insights',
            '/assess': 'AI readiness assessment',
            '/stock': 'Get stock market information',
            '/news': 'Latest AI and tech news',
            
            # Visexa commands
            '/pricing': 'View Visexa pricing plans',
            '/tools': 'See available Visexa AI tools',
            '/demo': 'Schedule a Visexa demonstration',
            '/contact': 'Get Visexa contact information',
            '/testimonials': 'Read customer success stories',
            
            # Utility commands
            '/weather': 'Get weather information',
            '/time': 'Show current time',
            '/reminder': 'Set a reminder',
            '/translate': 'Translation services',
            '/calculate': 'Simple calculator',
            
            # Admin commands
            '/reset': 'Reset your conversation',
            '/status': 'Show your status and stats',
            '/history': 'View conversation history'
        }
        
        # Enhanced popular commands including image generation
        self.popular_commands = ['/help', '/pricing', '/demo', '/image', '/search', '/play', '/create', '/joke']

    # ==================== IMAGE GENERATION COMMANDS ====================
    
    async def cmd_image(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Generate an image from text description"""
        if not args:
            return EnhancedCommandResult(
                message="""🎨 *AI Image Generation*

**Usage:** `/image [your description]`

**Examples:**
• `/image a sunset over mountains`
• `/image a cute cat wearing sunglasses`
• `/image futuristic city at night, cyberpunk style`
• `/image realistic portrait of a business professional`

**Styles:** Add style keywords like:
• realistic, photorealistic
• artistic, painted, drawn
• cartoon, animated
• professional, business
• vintage, retro

**Sizes:** Mention size preferences:
• small (512x512)
• large (1792x1024) 
• square (1024x1024)
• wide/landscape or tall/portrait

✨ **Pro tip:** Be specific and descriptive for better results!

🚀 Ready to create? Just describe what you want to see!""",
                success=False
            )
        
        description = " ".join(args)
        return await self._generate_image_with_description(description, user_id, "realistic")
    
    async def cmd_generate_image(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Generate image (alias for /image)"""
        return await self.cmd_image(args, user_id)
    
    async def cmd_create_image(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Create image (alias for /image)"""
        return await self.cmd_image(args, user_id)
    
    async def cmd_draw_image(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Draw/sketch image with artistic style"""
        if not args:
            return EnhancedCommandResult(
                message="""🖌️ *AI Drawing & Sketching*

**Usage:** `/draw [what to draw]`

**Examples:**
• `/draw a pencil sketch of a tree`
• `/draw cartoon character with big eyes`
• `/draw architectural blueprint of a house`
• `/draw abstract art with vibrant colors`

This command creates images with an artistic, hand-drawn style!

✏️ Ready to draw? Describe what you'd like me to sketch!""",
                success=False
            )
        
        description = " ".join(args)
        enhanced_description = f"{description}, artistic style, hand-drawn, sketch"
        return await self._generate_image_with_description(enhanced_description, user_id, "artistic")
    
    async def cmd_art_image(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Create artistic images"""
        if not args:
            return EnhancedCommandResult(
                message="""🎭 *AI Art Creation*

**Usage:** `/art [artistic description]`

**Examples:**
• `/art abstract painting with swirling colors`
• `/art renaissance style portrait`
• `/art modern minimalist design`
• `/art impressionist landscape painting`

**Art Styles:** 
• Abstract, surreal, impressionist
• Renaissance, baroque, modern
• Minimalist, maximalist
• Oil painting, watercolor, digital art

🎨 Ready to create art? Describe your artistic vision!""",
                success=False
            )
        
        description = " ".join(args)
        enhanced_description = f"{description}, artistic masterpiece, creative art style, beautiful composition"
        return await self._generate_image_with_description(enhanced_description, user_id, "artistic")
    
    async def cmd_picture(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Generate pictures (photorealistic style)"""
        if not args:
            return EnhancedCommandResult(
                message="""📷 *AI Photo Generation*

**Usage:** `/picture [photo description]`

**Examples:**
• `/picture golden retriever playing in a park`
• `/picture modern office with glass windows`
• `/picture delicious pizza on a wooden table`
• `/picture scenic mountain landscape at sunrise`

This creates photorealistic images that look like real photographs!

📸 Ready to capture? Describe the photo you want!""",
                success=False
            )
        
        description = " ".join(args)
        enhanced_description = f"{description}, photorealistic, high quality photograph, professional photography"
        return await self._generate_image_with_description(enhanced_description, user_id, "realistic")
    
    async def _generate_image_with_description(self, description: str, user_id: str, style: str) -> EnhancedCommandResult:
        """Helper method to generate images with proper error handling"""
        try:
            # Log the image generation request
            logger.info(f"Generating image for user {user_id}: {description}")
            
            # Generate the image
            result = await generate_image(description, style, "1024x1024")
            
            if not result.get("success"):
                error_msg = result.get("error", "Unknown error occurred")
                return EnhancedCommandResult(
                    message=f"""🚫 **Image Generation Failed**

⚠️ **Error:** {error_msg}

💡 **Troubleshooting:**
• Try simplifying your description
• Remove any potentially inappropriate content
• Be more specific about what you want
• Check that image generation services are configured

🔄 **Example:** `/image a beautiful sunset over mountains`

Need help? Try `/help` for more commands!""",
                    success=False
                )
            
            # Success!
            service_used = result.get("service", "AI Service")
            local_path = result.get("local_path")
            image_url = result.get("image_url")
            
            success_message = f"""✅ **Image Created Successfully!**

🎨 **Description:** {description}
🤖 **Generated by:** {service_used}
🎭 **Style:** {style.title()}
📏 **Size:** 1024x1024

🚀 **Want another?** Just describe something else!

💡 **Try these commands:**
• `/image [description]` - Any style
• `/draw [description]` - Artistic style  
• `/art [description]` - Creative art
• `/picture [description]` - Photorealistic"""
            
            if "placeholder" in service_used.lower():
                success_message += f"\n\n⚠️ **Note:** This is a placeholder image. Configure image generation API keys for AI-generated images."
            
            return EnhancedCommandResult(
                message=success_message,
                media_url=image_url,
                media_type="image",
                local_path=local_path,
                success=True,
                metadata={
                    "prompt": description,
                    "style": style,
                    "service": service_used,
                    "user_id": user_id
                }
            )
            
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return EnhancedCommandResult(
                message=f"""🚫 **Image Generation Error**

⚠️ **Technical Error:** {str(e)}

🔄 Please try again with a simpler request.

💡 **Quick Examples:**
• `/image cat`
• `/image sunset`
• `/image robot`

🛠️ If this keeps happening, contact support via `/contact`""",
                success=False
            )

    # ==================== ENHANCED HELP COMMAND ====================
    
    async def cmd_help(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Enhanced help with image generation commands highlighted - WhatsApp optimized"""
        if args and args[0] in self.commands:
            # Show specific command help
            command = args[0]
            help_text = self._get_command_help(command)
            return EnhancedCommandResult(message=help_text)
        
        # Shorter help message for WhatsApp character limits
        help_text = """🤖 *Vis AI Assistant*

🆕 **Image Generation:**
• /image [description] - AI images
• /draw [sketch] - Artistic style
• /art [artwork] - Creative art

⚡ **Quick Commands:**
• /pricing - Visexa plans
• /demo - Schedule demo
• /search [query] - Web search
• /play - Mini-games
• /joke - Random humor

💼 **Business:**
• /tools - AI platform tools
• /contact - Get in touch
• /info - About Visexa

🎯 **Examples:**
• /image sunset over mountains
• /search latest AI trends
• /play guess

💡 Type **/** for suggestions
📱 Use /menu for full options

Ready to transform with AI? 🚀"""
        
        return EnhancedCommandResult(message=help_text)

    # ==================== ENTERTAINMENT COMMANDS ====================
    
    async def cmd_joke(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Tell a random joke"""
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything! 😄",
            "I told my computer a joke about AI... It didn't get it, but it laughed anyway to be polite! 🤖",
            "Why did the AI go to therapy? It had too many deep learning issues! 😅",
            "What do you call a robot that takes the long way around? R2-Detour! 🤖",
            "Why don't AIs ever get tired? They always get plenty of cloud storage rest! ☁️",
            "Why did the neural network break up? It had too many layers between them! 💔",
            "What's an AI's favorite type of music? Algo-rhythms! 🎵"
        ]
        joke = random.choice(jokes)
        return EnhancedCommandResult(message=f"😄 *Here's a joke for you:*\n\n{joke}")

    async def cmd_quote(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Share an inspirational quote"""
        quotes = [
            "The best time to plant a tree was 20 years ago. The second best time is now. - Chinese Proverb 🌱",
            "Innovation distinguishes between a leader and a follower. - Steve Jobs 💡",
            "The future belongs to organizations that can turn today's information into tomorrow's insight. - Unknown 📊",
            "AI is not going to replace humans, but humans with AI are going to replace humans without AI. - Karim Lakhani 🤖",
            "The biggest risk is not taking any risk. - Mark Zuckerberg 🚀",
            "Creativity is intelligence having fun. - Albert Einstein 🎨",
            "The only way to do great work is to love what you do. - Steve Jobs ❤️"
        ]
        quote = random.choice(quotes)
        return EnhancedCommandResult(message=f"✨ *Daily Inspiration:*\n\n{quote}")

    async def cmd_fact(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Share an interesting fact"""
        facts = [
            "🧠 The human brain contains approximately 86 billion neurons!",
            "🤖 AI can now generate images that are indistinguishable from reality!",
            "💰 Companies using AI see an average of 15% increase in revenue within the first year!",
            "🌍 There are more possible games of chess than atoms in the observable universe!",
            "⚡ Modern AI models can process millions of words per second!",
            "🎨 AI-generated art has sold for millions of dollars at auction!",
            "🔬 Machine learning was inspired by how the human brain works!"
        ]
        fact = random.choice(facts)
        return EnhancedCommandResult(message=f"🤓 *Fun Fact:*\n\n{fact}")

    async def cmd_riddle(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Present a riddle"""
        riddles = [
            "🧩 **Riddle:** What draws but never holds a pencil?\n\n*Think about it... Answer: An AI image generator!*",
            "🧩 **Riddle:** What learns without studying and teaches without talking?\n\n*Think about it... Answer: Machine Learning!*",
            "🧩 **Riddle:** What gets smarter the more mistakes it makes?\n\n*Think about it... Answer: Artificial Intelligence!*",
            "🧩 **Riddle:** What can see patterns humans miss but can't see the color blue?\n\n*Think about it... Answer: Computer Vision!*"
        ]
        riddle = random.choice(riddles)
        return EnhancedCommandResult(message=riddle)

    async def cmd_play(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Start interactive games"""
        if not args:
            return EnhancedCommandResult(
                message="""🎮 *Interactive Games & Challenges*

**Available Games:**
• `/play guess` - Number guessing game
• `/play trivia` - AI & Business trivia
• `/play math` - Quick math challenges

**Game Features:**
• Track your scores
• Increasing difficulty
• Fun AI-themed questions
• Business knowledge tests

🎯 **Choose a game:** Just type `/play [game_name]`

🏆 **Feeling competitive?** Try to beat your best score!""",
                success=False
            )
        
        game_type = args[0].lower()
        
        if game_type == "guess":
            return await self._start_guessing_game(user_id)
        elif game_type == "trivia":
            return await self._start_trivia_game(user_id)
        elif game_type == "math":
            return await self._start_math_game(user_id)
        else:
            return EnhancedCommandResult(
                message="🎮 Unknown game! Try `/play guess`, `/play trivia`, or `/play math`",
                success=False
            )

    async def _start_guessing_game(self, user_id: str) -> EnhancedCommandResult:
        """Start number guessing game"""
        number = random.randint(1, 100)
        game_data = {
            "type": "guess",
            "number": number,
            "attempts": 0,
            "max_attempts": 7
        }
        
        redis_conn.setex(f"game_{user_id}", 300, json.dumps(game_data))
        
        return EnhancedCommandResult(
            message="""🎯 *Number Guessing Game Started!*

I'm thinking of a number between **1 and 100**.

🎮 **Your Mission:** Guess my number in 7 tries or less!
🎯 **How to Play:** Just type your guess (like: 50)
💡 **Hints:** I'll tell you if your guess is too high or low

**Attempts remaining:** 7/7

🚀 **Make your first guess!**""",
            success=True
        )

    async def _start_trivia_game(self, user_id: str) -> EnhancedCommandResult:
        """Start AI/Business trivia game"""
        questions = [
            {
                "question": "What does 'AI' stand for?",
                "options": ["A) Automated Intelligence", "B) Artificial Intelligence", "C) Advanced Integration"],
                "answer": "B",
                "explanation": "AI stands for Artificial Intelligence!"
            },
            {
                "question": "Which company created ChatGPT?",
                "options": ["A) Google", "B) Microsoft", "C) OpenAI"],
                "answer": "C",
                "explanation": "OpenAI created ChatGPT!"
            },
            {
                "question": "What is machine learning?",
                "options": ["A) Robots learning to walk", "B) AI learning from data", "C) Computer programming"],
                "answer": "B",
                "explanation": "Machine learning is AI learning patterns from data!"
            }
        ]
        
        question = random.choice(questions)
        game_data = {
            "type": "trivia",
            "question": question,
            "score": 0
        }
        
        redis_conn.setex(f"game_{user_id}", 300, json.dumps(game_data))
        
        return EnhancedCommandResult(
            message=f"""🧠 *AI & Business Trivia*

**Question:** {question['question']}

{chr(10).join(question['options'])}

🎯 **How to Answer:** Type A, B, or C
🏆 **Score:** 0 points

**Ready? Type your answer!**""",
            success=True
        )

    async def _start_math_game(self, user_id: str) -> EnhancedCommandResult:
        """Start math challenge game"""
        num1 = random.randint(10, 99)
        num2 = random.randint(10, 99)
        operation = random.choice(['+', '-', '*'])
        
        if operation == '+':
            answer = num1 + num2
        elif operation == '-':
            answer = num1 - num2
        else:  # multiplication
            answer = num1 * num2
        
        game_data = {
            "type": "math",
            "problem": f"{num1} {operation} {num2}",
            "answer": answer,
            "score": 0,
            "streak": 0
        }
        
        redis_conn.setex(f"game_{user_id}", 300, json.dumps(game_data))
        
        return EnhancedCommandResult(
            message=f"""🔢 *Math Challenge*

**Problem:** {num1} {operation} {num2} = ?

🧮 **Your Mission:** Calculate the answer!
⚡ **Speed Bonus:** Quick answers earn more points!
🔥 **Streak:** Build a streak for bonus multipliers!

**Current Score:** 0 points
**Streak:** 0

🚀 **Type your answer!**""",
            success=True
        )

    # ==================== BUSINESS COMMANDS ====================
    
    async def cmd_search(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Web search command with enhanced formatting"""
        if not args:
            return EnhancedCommandResult(
                message="""🔍 *Web Search Command*

**Usage:** `/search [your query]`

**Examples:**
• `/search latest AI trends`
• `/search weather in Delhi`  
• `/search Python programming tips`
• `/search Visexa AI platform`

💡 **Tip:** Be specific in your queries for better results!

Type your search after `/search` and I'll find the latest information for you! 🌐""",
                success=False
            )
        
        query = " ".join(args)
        
        try:
            results = web_search(query, 3)
            
            if "error" in results:
                return EnhancedCommandResult(
                    message=f"🔍 **Search Error:** {results['error']}\n\nTry rephrasing your query or check your internet connection.",
                    success=False
                )
            
            search_results = results.get("results", [])
            if not search_results:
                return EnhancedCommandResult(
                    message=f"🔍 **No results found for:** {query}\n\nTry different keywords or a broader search term.",
                    success=False
                )
            
            response = f"🔍 *Search Results for:* **{query}**\n\n"
            
            for i, result in enumerate(search_results[:3], 1):
                title = result.get("title", "No title")
                snippet = result.get("snippet", "No description")
                link = result.get("link", "")
                
                response += f"**{i}. {title}**\n"
                response += f"{snippet[:150]}...\n"
                if link:
                    response += f"🔗 {link}\n\n"
            
            response += "💬 Need more specific information? Just ask me about any of these results!"
            
            return EnhancedCommandResult(message=response)
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return EnhancedCommandResult(
                message="🔍 Sorry, I couldn't perform the search right now. Please try again later or check your connection.",
                success=False
            )

    async def cmd_pricing(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Show Visexa pricing plans"""
        pricing_msg = """💰 *Visexa AI Pricing Plans*

🥉 *Starter Plan - $89/month*
• Up to 1,000 API calls/month
• 2 AI models included
• Basic analytics dashboard
• Email support
• Perfect for small businesses starting their AI journey

🥈 *Professional Plan - $269/month* ⭐ *MOST POPULAR*
• Up to 10,000 API calls/month  
• 5 AI models included
• Advanced analytics & insights
• Priority support
• Custom model training
• Great for growing businesses

🥇 *Enterprise Plan - $899/month*
• Unlimited API calls
• All AI models included
• Enterprise analytics
• 24/7 dedicated support
• Custom integrations
• Advanced security features
• Perfect for large organizations

🎯 *All plans include:*
• Neural Processing capabilities
• Lightning Fast performance
• Enterprise-grade security
• Smart integration features
• Global scale infrastructure
• **NEW:** AI Image Generation tools

💡 *Next Steps:*
• `/demo` - Schedule consultation
• `/tools` - See platform features
• `/contact` - Speak with our team

Ready to get started? 🚀"""
        
        return EnhancedCommandResult(message=pricing_msg)

    # ==================== UTILITY COMMANDS ====================
    
    async def cmd_calculate(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Simple calculator"""
        if not args:
            return EnhancedCommandResult(
                message="""🔢 *Calculator*

**Usage:** `/calculate [expression]`

**Examples:**
• `/calculate 25 + 37`
• `/calculate 150 * 12`  
• `/calculate 1000 / 8`
• `/calculate 2^10`

**Supported operations:** +, -, *, /, ^(power), %(modulo)

Just type your calculation after `/calculate`! 🧮""",
                success=False
            )
        
        expression = " ".join(args)
        
        try:
            # Simple calculation (replace ^ with ** for Python)
            clean_expr = expression.replace("^", "**").replace(" ", "")
            
            # Basic security check
            allowed_chars = set("0123456789+-*/.()%")
            if not all(c in allowed_chars for c in clean_expr):
                return EnhancedCommandResult(
                    message="🔢 Invalid characters in expression. Use only numbers and +, -, *, /, ^, %, ()", 
                    success=False
                )
            
            result = eval(clean_expr)
            
            return EnhancedCommandResult(message=f"🔢 *Calculator Result*\n\n**{expression}** = **{result}**")
            
        except Exception as e:
            return EnhancedCommandResult(
                message="🔢 Invalid expression. Please check your calculation and try again.", 
                success=False
            )

    async def cmd_time(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Show current time"""
        now = datetime.now()
        formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
        day_of_week = now.strftime("%A")
        
        return EnhancedCommandResult(
            message=f"🕐 *Current Time*\n\n📅 **Date:** {formatted_time}\n📆 **Day:** {day_of_week}\n🌍 **Timezone:** UTC"
        )

    # ==================== ADMIN & STATUS COMMANDS ====================
    
    async def cmd_start(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Enhanced welcome message with image generation - WhatsApp optimized"""
        welcome_msg = """🚀 *Welcome to Visexa AI!*

Hi! I'm Vis, your AI assistant.

🆕 **New:** AI Image Generation! 🎨

✨ **I can help with:**
• Generate images from text
• Business transformation
• Calculate ROI & assessments
• Games, jokes & riddles
• Web search & information

⚡ **Quick Start:**
• /image sunset - Create images
• /pricing - See plans
• /demo - Schedule demo
• /help - All commands

🎨 **Try:** /image cute robot
🏢 **About:** AI platform by Sukhdeep Singh

Ready to transform your business? 💪"""
        
        return EnhancedCommandResult(message=welcome_msg)

    async def cmd_menu(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Enhanced menu with image generation highlighted - WhatsApp optimized"""
        menu_msg = """📱 *Vis AI Menu*

🎨 **Image Generation:**
• /image [desc] - Any image
• /draw [sketch] - Artistic
• /art [style] - Creative
• /picture [photo] - Realistic

🎯 **Quick Actions:**
• /pricing - Plans
• /demo - Schedule demo
• /search [query] - Web search
• /tools - AI platform

🎮 **Fun:**
• /play - Games
• /joke - Humor
• /quote - Inspiration

💼 **Business:**
• /contact - Get in touch
• /info - About Visexa
• /testimonials - Success stories

🛠️ **Utils:**
• /calculate - Math
• /time - Current time

💡 Type **/** for suggestions!
✨ Try: /image robot dancing"""
        
        return EnhancedCommandResult(message=menu_msg)

    async def cmd_info(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Information about Visexa"""
        info_msg = """ℹ️ *About Visexa AI*

🏢 **Company Overview:**
Visexa is an AI-powered business solutions platform designed to help companies automate processes, gain insights, and accelerate growth using enterprise-grade artificial intelligence.

👨‍💼 **Founder:** Sukhdeep Singh
🎯 **Mission:** Make AI accessible, ethical, and transformative for businesses worldwide
🚀 **Tagline:** Transform Your Business with AI

🌍 **Global Offices:**
• 🇮🇳 Noida: Pinnacle Tower 142, UP 201301, India
• 🇮🇳 Chandigarh: Sector 17-C, 160017, India  
• 🇨🇦 Vancouver: Dunbar, BC V6T 1K2, Canada

🛠️ **Core Services:**
• Business process automation
• Advanced analytics & insights
• Custom AI model training
• Enterprise-grade security
• **NEW:** AI Image Generation

⭐ **Why Choose Visexa:**
• 300% efficiency increase (Emily Watson, InnovateLab)
• ROI visible in first month (Sarah Chen, TechFlow)
• Most intuitive AI solution (Michael Rodriguez)

📞 **Get Started:**
• `/demo` - Schedule consultation
• `/pricing` - View pricing plans
• `/contact` - Speak with our team

🎨 **Latest Feature:** AI-powered image generation - try `/image [your idea]`!"""
        
        return EnhancedCommandResult(message=info_msg)

    async def cmd_tools(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Enhanced tools showcase with image generation"""
        tools_msg = """🛠️ *Visexa AI Platform Tools*

🆕 **NEW: AI Image Generation** 🎨
• **Create Images** - Generate stunning visuals from text
• **Multiple Styles** - Realistic, artistic, cartoon, professional
• **Custom Sizes** - Square, landscape, portrait formats
• **Smart Enhancement** - AI improves your descriptions

🚀 **Core AI Tools:**
• **Start AI Chat** - Intelligent conversation interface
• **Sentiment Analysis** - Analyze text emotions & opinions
• **Data Visualization** - Transform data into insights
• **Document Q&A** - Chat with your documents
• **Image Analysis** - AI-powered image recognition

📊 **Business Intelligence:**
• **Upload Data Processing** - Handle various data formats
• **Text Summarization** - Condense long content
• **Translation Services** - Multi-language support
• **Code Assistant** - AI-powered programming help

⚡ **Platform Features:**
• **Neural Processing** - Advanced AI algorithms
• **Lightning Fast** - Process millions of data points
• **Enterprise Security** - Bank-level encryption
• **Smart Integration** - Connect with existing systems
• **Global Scale** - Automatic infrastructure scaling

🎯 **Why Choose Visexa?**
• 300% efficiency increase (Emily Watson, InnovateLab)
• ROI visible in first month (Sarah Chen, TechFlow)
• Most intuitive AI solution (Michael Rodriguez)

🎨 **Try Our Image Generation:**
• `/image professional business meeting`
• `/draw technical diagram`
• `/art company logo design`

Ready to see these in action? Try `/demo`! 🚀"""
        
        return EnhancedCommandResult(message=tools_msg)

    async def cmd_demo(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Schedule a demo"""
        demo_msg = """🎯 *Schedule Your Visexa AI Demo*

🚀 **What You'll Experience:**
• Live platform walkthrough
• Custom AI solutions for your business
• **NEW:** AI Image Generation showcase
• ROI calculations specific to your industry
• Q&A with our AI experts

⏱️ **Demo Details:**
• Duration: 30-45 minutes
• Format: Video call or in-person
• Customized to your business needs
• No sales pressure - just solutions

📋 **Before Your Demo:**
• Prepare your business challenges
• Think about your AI goals
• Consider your current tech stack
• Bring your team if helpful

📞 **Book Your Demo:**
• Email: demo@visexa.com
• Phone: +1 (555) VISEXA-1
• Calendar: visexa.com/book-demo

🎁 **Demo Bonus:**
Get a free AI readiness assessment (worth $500) with every demo booking!

🌟 **What Our Customers Say:**
"The demo showed us exactly how AI could transform our operations" - Sarah Chen, TechFlow

Ready to see Visexa in action? Book today! 📅"""
        
        return EnhancedCommandResult(message=demo_msg)

    async def cmd_contact(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Contact information"""
        contact_msg = """📞 *Contact Visexa AI*

🏢 **Headquarters:**
Visexa AI Solutions
Founded by Sukhdeep Singh

🌍 **Global Offices:**

**🇮🇳 India Office (Noida):**
📍 Pinnacle Tower 142
   Sector 142, Noida
   Uttar Pradesh 201301, India
📧 india@visexa.com
📱 +91-120-VISEXA1

**🇮🇳 India Office (Chandigarh):**
📍 Sector 17-C
   Chandigarh 160017, India
📧 chandigarh@visexa.com
📱 +91-172-VISEXA2

**🇨🇦 Canada Office (Vancouver):**
📍 Dunbar
   Vancouver, BC V6T 1K2, Canada
📧 canada@visexa.com
📱 +1-604-VISEXA3

🌐 **Digital Channels:**
📧 General: hello@visexa.com
🎯 Sales: sales@visexa.com
🛠️ Support: support@visexa.com
🚀 Demos: demo@visexa.com

🕐 **Business Hours:**
• India: 9 AM - 6 PM IST (Mon-Fri)
• Canada: 9 AM - 5 PM PST (Mon-Fri)
• 24/7 Support for Enterprise customers

💬 **Instant Help:**
• Try `/demo` to schedule consultation
• Use `/help` for immediate assistance
• Chat with me anytime for quick questions

Ready to transform your business with AI? We're here to help! 🚀"""
        
        return EnhancedCommandResult(message=contact_msg)

    async def cmd_testimonials(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        """Customer testimonials"""
        testimonials_msg = """⭐ *Customer Success Stories*

🌟 **What Our Customers Say About Visexa AI:**

**💼 Sarah Chen - CTO, TechFlow Inc**
*"ROI was visible within the first month. Visexa's AI solutions transformed our data processing from days to minutes. The support team is exceptional!"*
⭐⭐⭐⭐⭐

**🏭 Michael Rodriguez - Operations Director, ServicePro**
*"Most intuitive AI solution we've ever used. The learning curve was practically non-existent, and our team adopted it immediately."*
⭐⭐⭐⭐⭐

**🔬 Emily Watson - CEO, InnovateLab**
*"Efficiency increased by 300%! Visexa didn't just meet our expectations - it revolutionized how we approach problem-solving."*
⭐⭐⭐⭐⭐

**📊 David Kim - Data Scientist, DataCorp**
*"The future of business intelligence. Visexa's analytics capabilities gave us insights we never knew existed in our data."*
⭐⭐⭐⭐⭐

**🚀 Lisa Zhang - Startup Founder, NextGen Solutions**
*"As a small startup, we needed enterprise-level AI without the enterprise budget. Visexa delivered exactly that."*
⭐⭐⭐⭐⭐

📈 **Success Metrics:**
• 300% average efficiency improvement
• ROI visible within 30 days
• 99.9% customer satisfaction
• 24/7 enterprise support

🎯 **Industries We've Transformed:**
• Healthcare & Life Sciences
• Financial Services
• Manufacturing & Logistics
• Retail & E-commerce
• Technology & Startups

Ready to join our success stories? 

🚀 `/demo` - Schedule your consultation
💰 `/pricing` - View our plans
📞 `/contact` - Speak with our team"""
        
        return EnhancedCommandResult(message=testimonials_msg)

    # Placeholder implementations for remaining commands
    async def cmd_roi(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="💰 **ROI Calculator** - AI ROI calculations coming soon!", success=True)
    
    async def cmd_industry(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="🏭 **Industry Insights** - AI adoption insights coming soon!", success=True)
    
    async def cmd_assess(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="📊 **Assessment** - AI readiness assessment coming soon!", success=True)
    
    async def cmd_stock(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="📈 **Stock Data** - Market information coming soon!", success=True)
    
    async def cmd_news(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="📰 **News** - Latest AI and tech news coming soon!", success=True)
    
    async def cmd_weather(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="🌤️ **Weather** - Weather information coming soon!", success=True)
    
    async def cmd_reminder(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="⏰ **Reminder** - Set reminders coming soon!", success=True)
    
    async def cmd_translate(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="🌍 **Translate** - Translation services coming soon!", success=True)
    
    async def cmd_reset(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="🔄 **Reset** - Conversation reset!", success=True)
    
    async def cmd_status(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="📊 **Status** - System status!", success=True)
    
    async def cmd_history(self, args: List[str], user_id: str) -> EnhancedCommandResult:
        return EnhancedCommandResult(message="📜 **History** - Conversation history!", success=True)

    # ==================== COMMAND DETECTION AND PROCESSING ====================
    
    def detect_command_input(self, message: str) -> EnhancedCommandResult:
        """Detect if user is typing a command and provide suggestions"""
        message = message.strip()
        
        # Only show suggestions for "/" or very short incomplete commands
        if message == "/":
            return self._show_command_suggestions()
        
        # Only show partial suggestions for incomplete commands (not full commands)
        if message.startswith("/") and message != "/" and message not in self.commands:
            # Check if it looks like an incomplete command (short and no spaces)
            if len(message) <= 4 and " " not in message:
                return self._show_partial_command_suggestions(message)
        
        return None

    def _show_command_suggestions(self) -> EnhancedCommandResult:
        """Show all available commands when user types just '/'"""
        suggestion_msg = """🤖 *Vis AI Command Center*

You typed "/" - here are all available commands:

🆕 **NEW: Image Generation Commands:**
• /image - Generate any image from text
• /draw - Create artistic drawings
• /art - Make creative artwork
• /picture - Generate realistic photos

✨ *Popular Commands:*
• /help - See all commands
• /pricing - Visexa pricing plans
• /demo - Schedule demo
• /search - Web search
• /play - Mini-games
• /joke - Random jokes

📋 *Quick Categories:*
• /menu - Main menu
• /info - About Visexa
• /tools - AI tools
• /contact - Contact info
• /weather - Weather info
• /calculate - Calculator

💡 *Pro Tips:*
• Type /help for complete list
• Commands work with parameters (e.g., /search AI news)
• Try /image [description] for AI art!

Just type any command to use it! 🚀"""
        
        return EnhancedCommandResult(message=suggestion_msg)

    def _show_partial_command_suggestions(self, partial_command: str) -> EnhancedCommandResult:
        """Show suggestions based on partial command input"""
        partial = partial_command.lower()
        matching_commands = []
        
        # Find commands that start with the partial input
        for cmd in self.commands.keys():
            if cmd.lower().startswith(partial):
                matching_commands.append(cmd)
        
        # If no exact matches, find commands that contain the partial input
        if not matching_commands:
            for cmd in self.commands.keys():
                if partial[1:] in cmd.lower():  # Remove the "/" for substring search
                    matching_commands.append(cmd)
        
        if not matching_commands:
            return self._show_no_match_suggestions(partial)
        
        # Sort by relevance (exact prefix matches first)
        exact_matches = [cmd for cmd in matching_commands if cmd.lower().startswith(partial)]
        partial_matches = [cmd for cmd in matching_commands if cmd not in exact_matches]
        matching_commands = exact_matches + partial_matches
        
        suggestion_msg = f"""🔍 *Command Suggestions for "{partial}"*

"""
        
        # Show up to 8 matching commands
        for i, cmd in enumerate(matching_commands[:8]):
            description = self.command_descriptions.get(cmd, "No description available")
            suggestion_msg += f"• **{cmd}** - {description}\n"
        
        if len(matching_commands) > 8:
            suggestion_msg += f"\n... and {len(matching_commands) - 8} more commands"
        
        suggestion_msg += f"""

💡 *Just type the full command to use it!*
Example: `{matching_commands[0]}` 

Need help? Type /help for complete guide! 📚"""
        
        return EnhancedCommandResult(message=suggestion_msg)

    def _show_no_match_suggestions(self, partial: str) -> EnhancedCommandResult:
        """Show suggestions when no commands match"""
        return EnhancedCommandResult(
            message=f"""❓ *No commands found for "{partial}"*

🎨 **Try these popular commands:**
• `/image` - Generate AI images
• `/help` - See all commands
• `/pricing` - Visexa plans
• `/demo` - Schedule demo
• `/play` - Mini-games

💡 **Tip:** Type `/` to see all available commands!""",
            success=True
        )

    def _get_command_help(self, command: str) -> str:
        """Get detailed help for a specific command"""
        help_texts = {
            '/image': """🎨 **Image Generation Command**

Generate stunning AI images from text descriptions!

**Usage:**
• `/image [description]` - Generate any image
• `/image sunset over mountains` - Natural scenes
• `/image cute robot character` - Characters
• `/image professional office space` - Objects/places

**Style Keywords:**
• Add "realistic" or "photorealistic" for photos
• Add "artistic" or "painted" for art styles
• Add "cartoon" or "animated" for cartoons
• Add "professional" for business imagery

**Size Options:**
• Mention "small", "large", "square", "wide", or "tall"
• Default: 1024x1024 (square)

**Pro Tips:**
• Be specific and descriptive
• Mention colors, lighting, mood
• Add style preferences
• Use vivid, clear language

**Examples:**
• `/image golden retriever puppy playing in sunny park`
• `/image futuristic city skyline at night, neon lights`
• `/image professional headshot, business attire, studio lighting`""",
            
            '/help': "📚 **Help Command**\n\nShows all available commands and their usage.\n\n**Usage:**\n• `/help` - Show all commands\n• `/help [command]` - Get help for specific command\n\n**Example:** `/help image`",
            
            '/search': "🔍 **Search Command**\n\nSearch the web for current information.\n\n**Usage:** `/search [your query]`\n\n**Examples:**\n• `/search AI news 2024`\n• `/search weather Mumbai`\n• `/search Python tutorials`",
        }
        
        return help_texts.get(command, f"📖 **Command:** {command}\n\nNo detailed help available for this command yet.\n\nType `/help` to see all commands!")

    async def handle_command(self, message: str, user_id: str) -> EnhancedCommandResult:
        """Enhanced command handler with suggestion support and image generation"""
        try:
            # Check if this is just command discovery
            suggestion_result = self.detect_command_input(message)
            if suggestion_result:
                return suggestion_result
            
            # Parse command and arguments
            parts = message.strip().split()
            if not parts or not parts[0].startswith('/'):
                return EnhancedCommandResult(
                    message="❌ Not a valid command. Type **/** to see available commands!",
                    success=False
                )
            
            command = parts[0].lower()
            args = parts[1:] if len(parts) > 1 else []
            
            # Execute command
            if command in self.commands:
                result = await self.commands[command](args, user_id)
                
                # Add suggestion footer for successful commands (except help/menu)
                if result.success and command not in ['/help', '/menu'] and not result.media_url:
                    result.message += f"\n\n💡 Type **/** for more commands!"
                return result
            else:
                similar_commands = self._find_similar_commands(command)
                if similar_commands:
                    suggestion = f"\n\n🤔 **Did you mean:** {', '.join(similar_commands[:3])}"
                else:
                    suggestion = "\n\n💡 Type **/** to see all available commands"
                
                return EnhancedCommandResult(
                    message=f"❌ **Unknown command:** {command}{suggestion}",
                    success=False
                )
                
        except Exception as e:
            logger.error(f"Error handling command {message}: {e}")
            return EnhancedCommandResult(
                message="❌ Error processing command. Type **/** for available commands.",
                success=False
            )

    def _find_similar_commands(self, command: str) -> List[str]:
        """Find similar commands for suggestions using improved fuzzy matching"""
        available = list(self.commands.keys())
        similar = []
        
        command_lower = command.lower()
        
        # Exact substring matches
        for cmd in available:
            if command_lower in cmd.lower() or cmd.lower() in command_lower:
                similar.append(cmd)
        
        # If no substring matches, try character-based similarity
        if not similar:
            for cmd in available:
                # Simple character overlap scoring
                overlap = len(set(command_lower) & set(cmd.lower()))
                if overlap >= min(3, len(command_lower) - 1):
                    similar.append(cmd)
        
        # Return popular commands if still no matches
        if not similar:
            similar = self.popular_commands[:3]
        
        return similar[:5]  # Return top 5 similar commands

# ==================== INTEGRATION FUNCTIONS ====================

def is_command(message: str) -> bool:
    """Check if message is a command or command discovery"""
    stripped = message.strip()
    return stripped.startswith('/') or stripped == "/"

def is_command_suggestion_request(message: str) -> bool:
    """Check if user is requesting command suggestions"""
    stripped = message.strip()
    return stripped == "/" or (stripped.startswith("/") and len(stripped) <= 10)

async def process_command(message: str, user_id: str) -> EnhancedCommandResult:
    """Process a command message with enhanced suggestions and image generation"""
    handler = EnhancedCommandHandler()
    return await handler.handle_command(message, user_id)

# Game handling function for backwards compatibility
async def handle_game_or_riddle_response(message: str, user_id: str) -> CommandResult:
    """Handle game or riddle responses"""
    try:
        # Check if user has an active game
        game_data = redis_conn.get(f"game_{user_id}")
        if not game_data:
            return CommandResult(
                message="🎮 No active game. Start one with `/play [game_type]`!",
                success=False
            )
        
        game_info = json.loads(game_data)
        game_type = game_info.get("type")
        
        if game_type == "guess":
            return await _handle_guessing_game_response(message, user_id, game_info)
        elif game_type == "trivia":
            return await _handle_trivia_game_response(message, user_id, game_info)
        elif game_type == "math":
            return await _handle_math_game_response(message, user_id, game_info)
        else:
            return CommandResult(
                message="🎮 Unknown game type. Try starting a new game!",
                success=False
            )
            
    except Exception as e:
        logger.error(f"Error handling game response: {e}")
        return CommandResult(
            message="🎮 Game error. Try starting a new game with `/play`!",
            success=False
        )

async def _handle_guessing_game_response(message: str, user_id: str, game_info: Dict) -> CommandResult:
    """Handle guessing game responses"""
    try:
        guess = int(message.strip())
        target = game_info["number"]
        attempts = game_info["attempts"] + 1
        max_attempts = game_info["max_attempts"]
        
        if guess == target:
            redis_conn.delete(f"game_{user_id}")
            return CommandResult(
                message=f"🎉 **Congratulations!** You guessed it!\n\nThe number was **{target}**\nYou won in **{attempts}** attempts!\n\n🚀 Play again with `/play guess`",
                success=True
            )
        elif attempts >= max_attempts:
            redis_conn.delete(f"game_{user_id}")
            return CommandResult(
                message=f"😔 **Game Over!** You're out of attempts.\n\nThe number was **{target}**\n\n🚀 Try again with `/play guess`",
                success=True
            )
        else:
            hint = "📈 Too high!" if guess > target else "📉 Too low!"
            remaining = max_attempts - attempts
            
            # Update game state
            game_info["attempts"] = attempts
            redis_conn.setex(f"game_{user_id}", 300, json.dumps(game_info))
            
            return CommandResult(
                message=f"{hint}\n\n**Attempts remaining:** {remaining}/{max_attempts}\n\n🎯 Make your next guess!",
                success=True
            )
            
    except ValueError:
        return CommandResult(
            message="🔢 Please enter a valid number between 1 and 100!",
            success=False
        )

async def _handle_trivia_game_response(message: str, user_id: str, game_info: Dict) -> CommandResult:
    """Handle trivia game responses"""
    answer = message.strip().upper()
    correct_answer = game_info["question"]["answer"]
    explanation = game_info["question"]["explanation"]
    
    if answer == correct_answer:
        score = game_info["score"] + 10
        redis_conn.delete(f"game_{user_id}")
        return CommandResult(
            message=f"✅ **Correct!** {explanation}\n\n🏆 **Final Score:** {score} points\n\n🚀 Play again with `/play trivia`",
            success=True
        )
    else:
        redis_conn.delete(f"game_{user_id}")
        return CommandResult(
            message=f"❌ **Incorrect!** The correct answer was **{correct_answer}**\n\n💡 {explanation}\n\n🚀 Try again with `/play trivia`",
            success=True
        )

async def _handle_math_game_response(message: str, user_id: str, game_info: Dict) -> CommandResult:
    """Handle math game responses"""
    try:
        user_answer = int(message.strip())
        correct_answer = game_info["answer"]
        
        if user_answer == correct_answer:
            score = game_info["score"] + 5
            streak = game_info["streak"] + 1
            
            # Generate next problem
            num1 = random.randint(10, 99)
            num2 = random.randint(10, 99)
            operation = random.choice(['+', '-', '*'])
            
            if operation == '+':
                answer = num1 + num2
            elif operation == '-':
                answer = num1 - num2
            else:  # multiplication
                answer = num1 * num2
            
            game_info.update({
                "problem": f"{num1} {operation} {num2}",
                "answer": answer,
                "score": score,
                "streak": streak
            })
            
            redis_conn.setex(f"game_{user_id}", 300, json.dumps(game_info))
            
            return CommandResult(
                message=f"✅ **Correct!** \n\n🔢 **Next Problem:** {num1} {operation} {num2} = ?\n\n🏆 **Score:** {score} points\n🔥 **Streak:** {streak}\n\n⚡ Keep going!",
                success=True
            )
        else:
            redis_conn.delete(f"game_{user_id}")
            return CommandResult(
                message=f"❌ **Incorrect!** The answer was **{correct_answer}**\n\n🏆 **Final Score:** {game_info['score']} points\n🔥 **Final Streak:** {game_info['streak']}\n\n🚀 Try again with `/play math`",
                success=True
            )
            
    except ValueError:
        return CommandResult(
            message="🔢 Please enter a valid number!",
            success=False
        )

# Convert EnhancedCommandResult to standard CommandResult for compatibility
def convert_to_standard_result(enhanced_result: EnhancedCommandResult) -> CommandResult:
    """Convert enhanced result to standard command result for backwards compatibility"""
    return CommandResult(
        message=enhanced_result.message,
        success=enhanced_result.success,
        follow_up_actions=enhanced_result.follow_up_actions,
        media_url=enhanced_result.media_url,
        requires_confirmation=enhanced_result.requires_confirmation
    )