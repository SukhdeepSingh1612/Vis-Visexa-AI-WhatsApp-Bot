# app/vis_agent.py - Complete vector-enhanced VIS agent implementation

from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import json
import asyncio
import logging
from datetime import datetime

# Import business tools and updated knowledge base
from app.business_tools import (
    get_stock_data, calculate_ai_roi, get_industry_insights, assess_ai_readiness, web_search
)
from app.knowledge_base import get_knowledge_base, search_knowledge_with_context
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
    knowledge_sources: List[str] = Field(description="Knowledge base sources cited")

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
        
        # Configuration for knowledge retrieval
        self.max_context_tokens = int(os.getenv("MAX_CONTEXT_TOKENS", "2000"))
        self.context_priority_keywords = [
            "visexa", "pricing", "plan", "service", "feature", "company", "ai", "business"
        ]
        
        # Initialize knowledge base
        try:
            kb_info = self.knowledge_base.get_collection_info()
            document_count = kb_info.get("document_count", 0)
            
            if document_count == 0:
                logger.info("No documents in knowledge base - triggering initialization")
                self.knowledge_base.initialize_with_core_knowledge()
            else:
                logger.info(f"Knowledge base ready with {document_count} chunks")
                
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

When using retrieved context, cite sources naturally like "According to our documentation..." or "As mentioned in [filename]..."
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
        """Process conversation with vector-powered knowledge retrieval"""
        try:
            # Get conversation history
            history = self._get_conversation_history(session_id)
            
            # Enhanced knowledge retrieval with vector search
            kb_context = await self._get_knowledge_context(user_message)
            
            # Prepare system message with enhanced context
            system_message = self._build_enhanced_system_message(
                kb_context, history, user_message
            )
            
            # Prepare messages for OpenAI
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ]
            
            # Add recent conversation history (last 2 messages for context)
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
            follow_ups, actions = self._generate_whatsapp_follow_ups(
                response_text, tools_used, user_message, kb_context
            )
            
            # Save conversation
            self._save_conversation_turn(session_id, user_message, response_text)
            
            # Determine confidence level
            confidence = self._determine_confidence_level(kb_context, tools_used)
            
            return ConversationResponse(
                response_text=response_text,
                confidence_level=confidence,
                follow_up_questions=follow_ups,
                action_items=actions,
                tools_used=tools_used,
                knowledge_sources=kb_context.get('sources', [])
            )
            
        except Exception as e:
            logger.error(f"Error processing conversation: {e}")
            return ConversationResponse(
                response_text="I'm having some technical issues. Please try a shorter, more specific question! 😊",
                confidence_level="low",
                follow_up_questions=[],
                action_items=[],
                tools_used=[],
                knowledge_sources=[]
            )
    
    async def _get_knowledge_context(self, user_message: str) -> Dict[str, Any]:
        """Get relevant knowledge context using vector search"""
        try:
            # Enhance query for better retrieval
            enhanced_query = self._enhance_query_for_retrieval(user_message)
            
            # Get context using vector search
            context_result = search_knowledge_with_context(
                query=enhanced_query,
                max_tokens=self.max_context_tokens
            )
            
            # Log retrieval results
            if context_result.get('has_relevant_info'):
                logger.info(
                    f"Retrieved {context_result.get('chunks_used', 0)} chunks "
                    f"from {len(context_result.get('sources', []))} sources"
                )
            else:
                logger.debug(f"No relevant context found for: {user_message[:50]}...")
            
            return context_result
            
        except Exception as e:
            logger.error(f"Error getting knowledge context: {e}")
            return {
                'context': '',
                'chunks_used': 0,
                'sources': [],
                'has_relevant_info': False,
                'error': str(e)
            }
    
    def _enhance_query_for_retrieval(self, user_message: str) -> str:
        """Enhance user query for better knowledge retrieval"""
        message_lower = user_message.lower()
        
        # Add context keywords for better retrieval
        enhanced_terms = []
        
        # Check for business-related terms
        if any(word in message_lower for word in ["price", "cost", "plan", "subscription"]):
            enhanced_terms.append("pricing plans")
        
        if any(word in message_lower for word in ["feature", "capability", "tool"]):
            enhanced_terms.append("features capabilities")
        
        if any(word in message_lower for word in ["company", "about", "visexa"]):
            enhanced_terms.append("visexa company")
        
        if any(word in message_lower for word in ["help", "support", "contact"]):
            enhanced_terms.append("support contact")
        
        if any(word in message_lower for word in ["ai", "artificial", "intelligence"]):
            enhanced_terms.append("artificial intelligence AI")
        
        # Combine original message with enhanced terms
        if enhanced_terms:
            return f"{user_message} {' '.join(enhanced_terms)}"
        
        return user_message
    
    def _build_enhanced_system_message(self, kb_context: Dict[str, Any], history: List[Dict], user_message: str) -> str:
        """Build system message with vector-retrieved context"""
        
        # Base system prompt
        base_prompt = f"""You are Vis from ViseXA AI. Keep responses SHORT for WhatsApp (under 1000 chars).

VISEXA BASICS:
- AI platform by Sukhdeep Singh
- Plans: Starter $89, Pro $269, Enterprise $899
- Tools: AI Chat, Analytics, Image Generation
- Mission: Make AI accessible for businesses"""
        
        # Add retrieved knowledge context
        context_section = ""
        if kb_context.get('has_relevant_info'):
            context_text = kb_context.get('context', '')
            if context_text:
                context_section = f"""

RELEVANT VISEXA INFORMATION:
{context_text[:1500]}

Use this information to answer questions about Visexa accurately."""
        else:
            context_section = """

KNOWLEDGE STATUS: Limited context available. For detailed Visexa information, suggest uploading documentation PDFs."""
        
        # Add conversation history summary
        history_section = ""
        if history:
            recent_topics = [msg["content"][:50] for msg in history[-2:]]
            history_section = f"""

RECENT CONVERSATION: {'; '.join(recent_topics)}"""
        
        # Style instructions
        style_section = """

STYLE:
- Friendly, helpful, brief
- Use emojis appropriately 
- 2-3 short paragraphs max
- Focus on Visexa solutions
- End with clear next step
- Be conversational, not salesy
- Cite sources when using retrieved information"""
        
        return base_prompt + context_section + history_section + style_section
    
    def _determine_confidence_level(self, kb_context: Dict[str, Any], tools_used: List[str]) -> str:
        """Determine confidence level based on available context and tools"""
        
        # High confidence if we have relevant knowledge and tools
        if kb_context.get('has_relevant_info') and tools_used:
            return "high"
        
        # Medium confidence if we have either knowledge or tools
        if kb_context.get('has_relevant_info') or tools_used:
            return "medium"
        
        # Low confidence if no relevant context or tools
        return "low"
    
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
    
    def _generate_whatsapp_follow_ups(self, response_text: str, tools_used: List[str], user_message: str, kb_context: Dict[str, Any]) -> tuple:
        """Generate concise follow-ups for WhatsApp"""
        
        follow_ups = []
        actions = []
        message_lower = user_message.lower()
        
        # Knowledge-driven follow-ups
        if kb_context.get('has_relevant_info'):
            sources = kb_context.get('sources', [])
            if len(sources) > 1:
                follow_ups.append("Need more details from our documentation?")
            else:
                follow_ups.append("Want to see more Visexa capabilities?")
        else:
            # No relevant knowledge found
            if any(word in message_lower for word in ["visexa", "company", "service"]):
                follow_ups.append("Should I help you upload Visexa documentation?")
        
        # Financial audit specific follow-ups
        if any(word in message_lower for word in ["audit", "financial", "finance"]):
            actions.append("Try Visexa's document processing tools")
        
        # General Visexa promotion
        elif any(word in message_lower for word in ["help", "how", "what"]):
            actions.append("Schedule a 15-min Visexa demo")
        
        # Default for tools used
        elif tools_used:
            actions.append("Book Visexa consultation")
        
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
    """Process WhatsApp message with vector-powered knowledge"""
    try:
        # Clean session ID
        session_id = phone_number.replace('+', '').replace('whatsapp:', '')
        
        # Get agent and process message
        agent = get_vis_agent()
        response = await agent.process_conversation(user_message, session_id)
        
        # Build WhatsApp response
        whatsapp_response = response.response_text
        
        # Add knowledge source citations if available
        if response.knowledge_sources and len(whatsapp_response) < 1200:
            sources_text = f"\n\n📚 Sources: {', '.join(response.knowledge_sources[:2])}"
            if len(whatsapp_response + sources_text) < 1400:
                whatsapp_response += sources_text
        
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
        
        # Enhanced fallback with knowledge base status
        try:
            kb = get_knowledge_base()
            kb_info = kb.get_collection_info()
            doc_count = kb_info.get('document_count', 0)
            
            if doc_count == 0:
                return ("I'm having some technical issues right now, and my knowledge base needs PDF documentation to be uploaded. "
                       "Please try again with a shorter question, or contact support! 😊\n\n"
                       "💡 Try: 'How can ViseXA help my business?' or use /help for commands.")
            else:
                return ("I'm having some technical issues right now. Please try again with a shorter, more specific question! 😊\n\n"
                       "💡 Try: 'How can ViseXA help my business?' or use /help for commands.")
        except:
            return ("I'm having some technical issues right now. Please try again with a shorter, more specific question! 😊\n\n"
                   "💡 Try: 'How can ViseXA help my business?' or use /help for commands.")