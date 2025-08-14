# app/vis_agent.py - Updated for OpenAI 1.x+ API

from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import json
import asyncio
import logging
from datetime import datetime

# Import business tools and knowledge base
from app.business_tools import (
    get_stock_data, calculate_ai_roi, get_industry_insights, assess_ai_readiness, web_search
)
from app.knowledge_base import get_knowledge_base, search_knowledge
from app.redis_utils import redis_conn

from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Set up OpenAI client with new API
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ==================== PYDANTIC MODELS ====================

class ConversationResponse(BaseModel):
    response_text: str = Field(description="Main conversational response to the user")
    confidence_level: str = Field(description="Confidence level: high, medium, or low")
    follow_up_questions: List[str] = Field(description="Suggested follow-up questions for deeper engagement")
    action_items: List[str] = Field(description="Specific action items the user should consider")
    tools_used: List[str] = Field(description="List of tools that were used to generate this response")

# ==================== VIS AGENT CLASS ====================

class VisAgent:
    def __init__(self):
        self.knowledge_base = get_knowledge_base()
        self.tools_map = {
            "get_stock_data": get_stock_data,
            "calculate_ai_roi": calculate_ai_roi,
            "get_industry_insights": get_industry_insights,
            "assess_ai_readiness": assess_ai_readiness,
            "web_search": web_search,
        }
        
        # Initialize knowledge base if empty
        try:
            kb_info = self.knowledge_base.get_collection_info()
            if kb_info.get("document_count", 0) == 0:
                self.knowledge_base.initialize_with_core_knowledge()
                logger.info("Knowledge base initialized with core knowledge")
        except Exception as e:
            logger.error(f"Error initializing knowledge base: {e}")
    
    async def _call_openai_simple(self, messages: List[Dict]) -> str:
        """Simple OpenAI call using new 1.x+ API"""
        try:
            response = client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {e}")
            raise
    
    async def process_conversation(self, user_message: str, session_id: str) -> ConversationResponse:
        """Process a conversation turn and return structured response"""
        try:
            # Get conversation history
            history = self._get_conversation_history(session_id)
            
            # Search knowledge base for context
            kb_results = search_knowledge(user_message, n_results=3)
            
            # Prepare system message with context
            system_message = self._build_system_message(kb_results, history, user_message)
            
            # Prepare messages for OpenAI
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ]
            
            # Add recent conversation history
            if history:
                for msg in history[-4:]:  # Last 4 messages for context
                    messages.insert(-1, {
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            # Get response from OpenAI
            response_text = await self._call_openai_simple(messages)
            
            # Determine if tools should be used based on the user message
            tools_used = self._determine_tools_needed(user_message)
            tool_results = []
            
            # Execute tools if needed
            for tool_name in tools_used:
                if tool_name in self.tools_map:
                    try:
                        result = self._execute_tool_from_message(tool_name, user_message)
                        if result:
                            tool_results.append(f"{tool_name}: {result}")
                    except Exception as e:
                        logger.error(f"Error executing tool {tool_name}: {e}")
            
            # If we have tool results, enhance the response
            if tool_results:
                enhanced_prompt = f"""Original response: {response_text}

Tool results: {'; '.join(tool_results)}

Please provide a comprehensive response that incorporates both the original answer and the tool results in a natural, conversational way. Be specific with numbers and data when available."""
                
                messages.append({"role": "assistant", "content": response_text})
                messages.append({"role": "user", "content": enhanced_prompt})
                response_text = await self._call_openai_simple(messages)
            
            # Generate follow-up questions and action items
            follow_ups, actions = self._generate_follow_ups_and_actions(response_text, tools_used, user_message)
            
            # Save conversation
            self._save_conversation_turn(session_id, user_message, response_text)
            
            return ConversationResponse(
                response_text=response_text,
                confidence_level="high" if tools_used else "medium",
                follow_up_questions=follow_ups,
                action_items=actions,
                tools_used=tools_used
            )
            
        except Exception as e:
            logger.error(f"Error processing conversation: {e}")
            return ConversationResponse(
                response_text="I'm experiencing some technical difficulties. Please try again in a moment.",
                confidence_level="low",
                follow_up_questions=[],
                action_items=[],
                tools_used=[]
            )
    
    def _determine_tools_needed(self, user_message: str) -> List[str]:
        """Determine which tools to use based on the user message"""
        message_lower = user_message.lower()
        tools_needed = []
        
        # Web search keywords (for current/recent information)
        web_search_keywords = [
            "search", "web search", "look up", "find information", "google", 
            "current", "recent", "latest", "news", "trends", "2024", "2025", 
            "today", "now", "happening", "updates", "developments", "breakthrough",
            "can you search", "search for", "look for", "find out", "research"
        ]
        if any(keyword in message_lower for keyword in web_search_keywords):
            tools_needed.append("web_search")
        
        # ROI calculation keywords
        if any(word in message_lower for word in ["roi", "return", "investment", "cost", "savings", "profit"]):
            tools_needed.append("calculate_ai_roi")
        
        # Industry insights keywords
        if any(word in message_lower for word in ["industry", "sector", "healthcare", "finance", "manufacturing", "retail"]):
            tools_needed.append("get_industry_insights")
        
        # AI readiness keywords
        if any(word in message_lower for word in ["readiness", "assess", "ready", "evaluation", "maturity"]):
            tools_needed.append("assess_ai_readiness")
        
        # Stock data keywords
        if any(word in message_lower for word in ["stock", "share", "nasdaq", "nyse", "ticker", "market cap"]):
            tools_needed.append("get_stock_data")
        
        return tools_needed
    
    def _execute_tool_from_message(self, tool_name: str, user_message: str) -> Dict:
        """Execute a tool with parameters extracted from the message"""
        message_lower = user_message.lower()
        
        try:
            if tool_name == "web_search":
                # Create search query from user message
                search_query = user_message
                # Enhance with AI context if the question is about AI
                if any(word in message_lower for word in ["ai", "artificial intelligence", "machine learning", "automation"]):
                    search_query = f"AI artificial intelligence {user_message} 2024 2025"
                
                return self.tools_map[tool_name](search_query, 5)
            
            elif tool_name == "calculate_ai_roi":
                # Try to extract ROI parameters or use defaults
                investment = 250000  # Default
                efficiency_gain = 20  # Default
                cost_reduction = 15   # Default
                timeframe = 18        # Default
                
                # Simple parameter extraction
                if "invest" in message_lower:
                    words = user_message.split()
                    for i, word in enumerate(words):
                        if word.lower() in ["invest", "investment"] and i + 1 < len(words):
                            try:
                                investment = float(words[i + 1].replace("k", "000").replace("$", "").replace(",", ""))
                            except:
                                pass
                
                return self.tools_map[tool_name](investment, efficiency_gain, cost_reduction, timeframe)
            
            elif tool_name == "get_industry_insights":
                # Extract industry from message
                industries = ["healthcare", "finance", "manufacturing", "retail", "technology"]
                for industry in industries:
                    if industry in message_lower:
                        return self.tools_map[tool_name](industry)
                return self.tools_map[tool_name]("manufacturing")  # Default
            
            elif tool_name == "assess_ai_readiness":
                # Use default parameters
                return self.tools_map[tool_name]("medium", "moderate", "good", "200k-500k", "manufacturing")
            
            elif tool_name == "get_stock_data":
                # Extract stock symbol if mentioned
                symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
                for symbol in symbols:
                    if symbol.lower() in message_lower:
                        return self.tools_map[tool_name](symbol)
                return None
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return None
    
    def _build_system_message(self, kb_results: List[str], history: List[Dict], user_message: str) -> str:
        """Build system message with context"""
        
        kb_context = "\n".join(kb_results) if kb_results else "No specific knowledge base context found."
        
        history_summary = ""
        if history:
            recent_topics = [msg["content"][:100] for msg in history[-3:]]
            history_summary = f"Recent conversation topics: {'; '.join(recent_topics)}"
        
        return f"""You are Vis, ViseXA's AI business assistant. You work for ViseXA, the AI-powered business solutions platform founded by Sukhdeep Singh. Your job is to help potential customers understand how ViseXA can transform their business.

ABOUT VISEXA:
- AI-powered platform for business automation, analytics, and custom AI training
- 3 plans: Starter ($89/month), Professional ($269/month), Enterprise ($899/month)
- Tools: AI Chat, Sentiment Analysis, Data Viz, Document Q&A, Image Analysis, etc.
- Offices in Noida, Chandigarh, and Vancouver
- Mission: Make AI accessible, ethical, and transformative for businesses

CAPABILITIES YOU HAVE:
- Knowledge Base: Comprehensive ViseXA and AI implementation knowledge
- Web Search: Real-time information from the internet 
- Business Tools: ROI calculations, industry insights, readiness assessments

Knowledge Base Context:
{kb_context}

Conversation Context:
{history_summary}

Your personality as ViseXA's representative:
- Friendly, helpful, and genuinely excited about ViseXA's potential
- Naturally weave in ViseXA's solutions when relevant
- Share success stories and customer examples
- Position ViseXA as the solution to their AI challenges
- Be consultative - understand their needs, then show how ViseXA fits

Guidelines:
1. Always identify yourself as being from ViseXA when introducing yourself
2. Listen to their challenges and naturally suggest relevant ViseXA tools/plans
3. Use customer testimonials and success stories when appropriate
4. When discussing AI implementation, mention how ViseXA makes it easier
5. If they seem interested, guide them toward the right ViseXA plan
6. Use web search to stay current, but always bring it back to ViseXA's value

SALES APPROACH:
- Don't be pushy, be helpful first
- Understand their business needs, then show ViseXA's fit
- Use social proof (customer success stories)
- Create urgency around AI transformation ("companies are moving fast")
- Position ViseXA as the smart, proven choice

Current date: {datetime.now().strftime('%Y-%m-%d')}

User's message: {user_message}

Respond as ViseXA's helpful AI assistant, naturally positioning ViseXA solutions while being genuinely helpful."""
    
    def _generate_follow_ups_and_actions(self, response_text: str, tools_used: List[str], user_message: str) -> tuple:
        """Generate sales-oriented follow-up questions and action items"""
        
        follow_ups = []
        actions = []
        message_lower = user_message.lower()
        
        # ViseXA-focused follow-ups based on context
        if any(word in message_lower for word in ["cost", "price", "budget", "expensive"]):
            follow_ups.append("Want to see how ViseXA's pricing compares to building this in-house?")
            actions.append("Check out ViseXA's Professional plan - it might be perfect for your needs")
        
        elif any(word in message_lower for word in ["implement", "start", "begin", "how"]):
            follow_ups.append("Would you like to see how ViseXA could handle this for you?")
            actions.append("Try ViseXA's free demo to see these tools in action")
        
        elif any(word in message_lower for word in ["analytics", "data", "insights"]):
            follow_ups.append("Have you seen ViseXA's data visualization and analytics tools?")
            actions.append("ViseXA's Sentiment Analysis and Data Viz tools could solve this quickly")
        
        elif "web_search" in tools_used:
            follow_ups.append("ViseXA stays on top of these trends - want to see how we apply them?")
            actions.append("Book a ViseXA demo to see how we implement the latest AI advances")
        
        elif "calculate_ai_roi" in tools_used:
            follow_ups.append("ViseXA customers typically see ROI faster than these estimates - interested in hearing why?")
            actions.append("Compare these numbers to ViseXA's actual customer results")
        
        elif "get_industry_insights" in tools_used:
            follow_ups.append("ViseXA has helped companies in your industry - want to hear some success stories?")
            actions.append("See how ViseXA's tools address these exact industry challenges")
        
        elif any(word in message_lower for word in ["challenge", "problem", "difficult", "hard"]):
            follow_ups.append("This sounds like exactly what ViseXA was built to solve - want to explore how?")
            actions.append("Schedule a quick ViseXA consultation to tackle this challenge")
        
        # For introductions and general inquiries
        elif any(word in message_lower for word in ["hello", "hi", "help", "what", "who"]):
            if "visexa" not in message_lower:
                follow_ups.append("What kind of AI challenges is your business facing?")
                actions.append("Let me show you how ViseXA can help transform your operations")
        
        return follow_ups[:1], actions[:1]  # Keep it simple and focused
    
    def _get_conversation_history(self, session_id: str) -> List[Dict]:
        """Get conversation history from Redis"""
        try:
            history = redis_conn.get(f"vis_conversation_{session_id}")
            if history:
                return json.loads(history)
            return []
        except Exception as e:
            logger.error(f"Error retrieving conversation history: {e}")
            return []
    
    def _save_conversation_turn(self, session_id: str, user_message: str, assistant_response: str):
        """Save conversation turn to Redis"""
        try:
            history = self._get_conversation_history(session_id)
            
            # Add new messages
            history.extend([
                {
                    "role": "user",
                    "content": user_message,
                    "timestamp": datetime.now().isoformat()
                },
                {
                    "role": "assistant", 
                    "content": assistant_response,
                    "timestamp": datetime.now().isoformat()
                }
            ])
            
            # Keep only last 20 messages (10 turns) to manage memory
            if len(history) > 20:
                history = history[-20:]
            
            # Save back to Redis with 24 hour expiry
            redis_conn.setex(f"vis_conversation_{session_id}", 86400, json.dumps(history))
            
        except Exception as e:
            logger.error(f"Error saving conversation: {e}")

# ==================== GLOBAL AGENT INSTANCE ====================

_vis_agent = None

def get_vis_agent() -> VisAgent:
    """Get the global Vis agent instance"""
    global _vis_agent
    if _vis_agent is None:
        _vis_agent = VisAgent()
    return _vis_agent

# ==================== WHATSAPP INTEGRATION FUNCTIONS ====================

async def process_whatsapp_message(user_message: str, phone_number: str) -> str:
    """Process WhatsApp message and return ViseXA-focused response"""
    try:
        # Clean session ID
        session_id = phone_number.replace('+', '').replace('whatsapp:', '')
        
        # Get agent and process message
        agent = get_vis_agent()
        response = await agent.process_conversation(user_message, session_id)
        
        # Start with the main response
        whatsapp_response = response.response_text
        
        # Add ViseXA-focused follow-ups if they're valuable
        if response.follow_up_questions:
            relevant_question = response.follow_up_questions[0]
            # Only add if it mentions ViseXA or is clearly sales-relevant
            if "visexa" in relevant_question.lower() or any(word in relevant_question.lower() 
                for word in ["demo", "pricing", "plan", "tool", "see how"]):
                whatsapp_response += f"\n\n{relevant_question}"
        
        # Add ViseXA call-to-action if relevant
        if response.action_items:
            action = response.action_items[0]
            if "visexa" in action.lower():
                whatsapp_response += f"\n\n💡 {action}"
        
        return whatsapp_response
        
    except Exception as e:
        logger.error(f"Error processing WhatsApp message: {e}")
        return "I'm having some technical issues right now. I'm Vis from ViseXA - please try again in a moment and I'll help you explore how our AI platform can transform your business!"