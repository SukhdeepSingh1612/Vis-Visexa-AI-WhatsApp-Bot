# app/vis_agent.py - WhatsApp-optimized VIS agent with shorter responses - PART 1/2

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

# Set up OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ==================== PYDANTIC MODELS ====================

class ConversationResponse(BaseModel):
    response_text: str = Field(description="Main conversational response to the user")
    confidence_level: str = Field(description="Confidence level: high, medium, or low")
    follow_up_questions: List[str] = Field(description="Suggested follow-up questions")
    action_items: List[str] = Field(description="Specific action items")
    tools_used: List[str] = Field(description="List of tools used")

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
    
    async def _call_openai_whatsapp_optimized(self, messages: List[Dict]) -> str:
        """OpenAI call optimized for WhatsApp with shorter responses"""
        try:
            # Add WhatsApp-specific instructions
            whatsapp_instructions = """
IMPORTANT: Keep responses SHORT and WhatsApp-friendly:
- Maximum 1000 characters total
- Use 2-3 short paragraphs max
- Include relevant emojis for engagement
- Be conversational and direct
- Focus on key points only
- Avoid long explanations
- Use bullet points sparingly (max 3 items)
- End with a clear next step or question
"""
            
            # Add instructions to system message
            if messages and messages[0]["role"] == "system":
                messages[0]["content"] += "\n\n" + whatsapp_instructions
            else:
                messages.insert(0, {"role": "system", "content": whatsapp_instructions})
            
            response = client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                temperature=0.7,
                max_tokens=400  # Reduced token limit for shorter responses
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {e}")
            raise
    
    async def process_conversation(self, user_message: str, session_id: str) -> ConversationResponse:
        """Process conversation with WhatsApp-optimized responses"""
        try:
            # Get conversation history
            history = self._get_conversation_history(session_id)
            
            # Search knowledge base for context
            kb_results = search_knowledge(user_message, n_results=2)  # Reduced for shorter context
            
            # Prepare system message with context
            system_message = self._build_whatsapp_system_message(kb_results, history, user_message)
            
            # Prepare messages for OpenAI
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ]
            
            # Add only recent conversation history (last 2 messages for context)
            if history:
                for msg in history[-2:]:
                    messages.insert(-1, {
                        "role": msg["role"],
                        "content": msg["content"][:200]  # Truncate for context efficiency
                    })
            
            # Get response from OpenAI
            response_text = await self._call_openai_whatsapp_optimized(messages)
            
            # Determine if tools should be used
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
            
            # If we have tool results, create a concise enhanced response
            if tool_results:
                enhanced_prompt = f"""User asked: {user_message}

Original response: {response_text}

Tool data: {'; '.join(tool_results)[:300]}

Create a SHORT WhatsApp message (max 800 characters) that combines the response with key tool data. Be concise and actionable."""
                
                messages = [{"role": "user", "content": enhanced_prompt}]
                response_text = await self._call_openai_whatsapp_optimized(messages)
            
            # Generate concise follow-ups
            follow_ups, actions = self._generate_whatsapp_follow_ups(response_text, tools_used, user_message)
            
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
                response_text="I'm having some technical issues. Please try a shorter, more specific question! 😊",
                confidence_level="low",
                follow_up_questions=[],
                action_items=[],
                tools_used=[]
            )
    
    def _build_whatsapp_system_message(self, kb_results: List[str], history: List[Dict], user_message: str) -> str:
        """Build concise system message optimized for WhatsApp"""
        
        # Truncate knowledge base context
        kb_context = "\n".join(kb_results[:2])[:500] if kb_results else "No specific context."
        
        # Minimal history summary
        history_summary = ""
        if history:
            recent_topics = [msg["content"][:50] for msg in history[-2:]]
            history_summary = f"Recent: {'; '.join(recent_topics)}"
        
        return f"""You are Vis from ViseXA AI. Keep responses SHORT for WhatsApp (under 1000 chars).

VISEXA BASICS:
- AI platform by Sukhdeep Singh
- Plans: Starter $89, Pro $269, Enterprise $899
- Tools: AI Chat, Analytics, Image Generation
- Mission: Make AI accessible for businesses

CONTEXT: {kb_context[:300]}
HISTORY: {history_summary[:100]}

STYLE:
- Friendly, helpful, brief
- Use emojis appropriately 
- 2-3 short paragraphs max
- Focus on Visexa solutions
- End with clear next step
- Be conversational, not salesy

For financial audit: Focus on AI automation, fraud detection, document processing, compliance tracking."""
    
    def _determine_tools_needed(self, user_message: str) -> List[str]:
        """Determine which tools to use based on user message"""
        message_lower = user_message.lower()
        tools_needed = []
        
        # Financial audit specific tools
        if any(word in message_lower for word in ["audit", "financial", "finance", "compliance", "fraud"]):
            tools_needed.append("get_industry_insights")
        
        # Web search for current info
        if any(word in message_lower for word in ["search", "latest", "current", "news", "trends", "2024", "2025"]):
            tools_needed.append("web_search")
        
        # ROI calculation
        if any(word in message_lower for word in ["roi", "return", "investment", "cost", "savings"]):
            tools_needed.append("calculate_ai_roi")
        
        # AI readiness
        if any(word in message_lower for word in ["readiness", "assess", "ready", "evaluation"]):
            tools_needed.append("assess_ai_readiness")
        
        return tools_needed[:2]  # Limit to 2 tools for faster response

    def _execute_tool_from_message(self, tool_name: str, user_message: str) -> Dict:
        """Execute tool with parameters from message"""
        message_lower = user_message.lower()
        
        try:
            if tool_name == "web_search":
                query = user_message
                if any(word in message_lower for word in ["audit", "financial"]):
                    query = f"financial audit AI automation {user_message}"
                return self.tools_map[tool_name](query, 3)
            
            elif tool_name == "calculate_ai_roi":
                return self.tools_map[tool_name](250000, 25, 15, 18)
            
            elif tool_name == "get_industry_insights":
                if "finance" in message_lower or "audit" in message_lower:
                    return self.tools_map[tool_name]("finance")
                return self.tools_map[tool_name]("finance")
            
            elif tool_name == "assess_ai_readiness":
                return self.tools_map[tool_name]("medium", "moderate", "good", "200k-500k", "finance")
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return None
    
    def _generate_whatsapp_follow_ups(self, response_text: str, tools_used: List[str], user_message: str) -> tuple:
        """Generate concise follow-ups for WhatsApp"""
        
        follow_ups = []
        actions = []
        message_lower = user_message.lower()
        
        # Financial audit specific follow-ups
        if any(word in message_lower for word in ["audit", "financial", "finance"]):
            follow_ups = ["Want to see ViseXA's audit automation demo?"]
            actions = ["Try ViseXA's document processing tools"]
        
        # General ViseXA promotion
        elif any(word in message_lower for word in ["help", "how", "what"]):
            follow_ups = ["Ready to see ViseXA in action?"]
            actions = ["Schedule a 15-min ViseXA demo"]
        
        # Default for tools used
        elif tools_used:
            follow_ups = ["Need more specific analysis?"]
            actions = ["Book ViseXA consultation"]
        
        return follow_ups[:1], actions[:1]  # Single item each for brevity
    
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
            
            # Keep only last 10 messages (5 turns) for efficiency
            if len(history) > 10:
                history = history[-10:]
            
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
    """Process WhatsApp message with optimized short responses"""
    try:
        # Clean session ID
        session_id = phone_number.replace('+', '').replace('whatsapp:', '')
        
        # Get agent and process message
        agent = get_vis_agent()
        response = await agent.process_conversation(user_message, session_id)
        
        # Build WhatsApp response
        whatsapp_response = response.response_text
        
        # Add single follow-up if relevant and space allows
        if response.follow_up_questions and len(whatsapp_response) < 1200:
            question = response.follow_up_questions[0]
            if len(whatsapp_response + question) < 1400:
                whatsapp_response += f"\n\n💡 {question}"
        
        # Add action item if space allows
        if response.action_items and len(whatsapp_response) < 1300:
            action = response.action_items[0]
            if len(whatsapp_response + action) < 1500:
                whatsapp_response += f"\n\n🎯 {action}"
        
        return whatsapp_response
        
    except Exception as e:
        logger.error(f"Error processing WhatsApp message: {e}")
        return "I'm having some technical issues right now. Please try again with a shorter, more specific question! 😊\n\n💡 Try: 'How can ViseXA help my business?' or use /help for commands."