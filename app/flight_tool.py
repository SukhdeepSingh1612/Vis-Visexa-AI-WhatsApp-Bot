# app/flight_tool.py - Complete file for free tier integration

from typing import Dict, Any, Optional, List
import logging
from app.flight_command_handler import get_flight_command_handler, is_flight_related
from app.command_handler import CommandResult

logger = logging.getLogger(__name__)

class FlightStatusTool:
    """Tool for handling flight status requests in the bot - Free tier optimized"""
    
    def __init__(self):
        self.name = "flight_status"
        self.description = "Get real-time flight status and information using AviationStack API (Free Tier)"
        self.flight_handler = get_flight_command_handler()
        
        # Free tier specific configuration
        self.free_tier_features = {
            "flight_status_lookup": True,
            "basic_route_search": True,
            "scheduled_times": True,
            "airport_information": True,
            "airline_information": True,
            "delay_information": True,
            "live_tracking": False,  # Usually not available in free tier
            "historical_data": "limited",
            "api_calls_per_month": 1000
        }
    
    def can_handle(self, message: str) -> bool:
        """Check if this tool can handle the given message"""
        return is_flight_related(message)
    
    async def execute(self, message: str, session_id: str = None) -> Dict[str, Any]:
        """
        Execute flight status lookup optimized for free tier
        
        Args:
            message: User message containing flight request
            session_id: User session identifier
            
        Returns:
            Dict with tool execution results
        """
        try:
            logger.info(f"Flight tool executing for message: {message}")
            
            # Use the flight command handler
            result = await self.flight_handler.handle_flight_command(message, session_id or "default")
            
            # Add free tier specific metadata
            metadata = {
                "query": message,
                "session_id": session_id,
                "tool_description": self.description,
                "free_tier_features": self.free_tier_features,
                "data_source": "aviationstack_free_tier"
            }
            
            # Add performance notes for free tier
            if result.success:
                metadata["performance_notes"] = [
                    "Using AviationStack free tier",
                    "Limited to 1,000 API calls per month",
                    "Basic flight data available",
                    "Upgrade for live tracking and extended features"
                ]
            
            return {
                "tool": self.name,
                "success": result.success,
                "response": result.message,
                "requires_followup": False,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"Flight tool execution error: {e}")
            
            # Free tier specific error message
            error_response = """❌ *Flight Service Temporarily Unavailable*

🔧 *Possible Issues:*
- Free tier API limit reached
- Network connectivity problem
- AviationStack service maintenance

💡 *What to try:*
- Wait a moment and try again
- Check your internet connection
- Try a different flight number

📊 *Free Tier Limits:*
- 1,000 API calls per month
- Basic flight information only
- No live tracking features

❓ *Need help?* Type `flight help`"""
            
            return {
                "tool": self.name,
                "success": False,
                "response": error_response,
                "requires_followup": False,
                "error": str(e),
                "error_type": "execution_error"
            }
    
    def get_help(self) -> str:
        """Get help text for this tool"""
        return self.flight_handler.formatter.format_help_message()
    
    def get_free_tier_info(self) -> str:
        """Get information about free tier capabilities"""
        return self.flight_handler.formatter.format_free_tier_notice()
    
    def get_supported_airlines(self) -> Dict[str, str]:
        """Get list of supported airlines"""
        return self.flight_handler.airline_codes
    
    def get_supported_airports(self) -> Dict[str, str]:
        """Get list of supported airports"""
        return self.flight_handler.airport_codes
    
    async def test_api_connection(self) -> Dict[str, Any]:
        """Test API connection and return status"""
        try:
            # Test with a known flight number
            test_result = await self.flight_handler.flight_api.get_flight_status("AA100")
            
            if 'error' in test_result:
                error_type = test_result.get('error_type', 'unknown')
                return {
                    "api_status": "error",
                    "error_type": error_type,
                    "error_message": test_result['error'],
                    "free_tier_compatible": error_type not in ['authentication', 'configuration']
                }
            else:
                return {
                    "api_status": "working",
                    "test_flight": "AA100",
                    "data_available": test_result.get('success', False),
                    "free_tier_compatible": True
                }
                
        except Exception as e:
            return {
                "api_status": "error",
                "error_type": "connection_error",
                "error_message": str(e),
                "free_tier_compatible": False
            }

# Global flight tool instance
_flight_tool = None

def get_flight_tool() -> FlightStatusTool:
    """Get the global flight tool instance"""
    global _flight_tool
    if _flight_tool is None:
        _flight_tool = FlightStatusTool()
    return _flight_tool

# Integration function for the main bot
async def process_flight_request(message: str, session_id: str) -> Optional[Dict[str, Any]]:
    """
    Process a potential flight request
    
    Args:
        message: User message
        session_id: User session ID
        
    Returns:
        Tool response dict if it's a flight request, None otherwise
    """
    flight_tool = get_flight_tool()
    
    if flight_tool.can_handle(message):
        return await flight_tool.execute(message, session_id)
    
    return None

# Utility functions for free tier management
def get_flight_examples() -> List[str]:
    """Get example flight queries that work well with free tier"""
    return [
        "AA100",  # American Airlines
        "DL1234",  # Delta
        "BA101",  # British Airways
        "UA789",  # United
        "JFK to LAX",  # Popular route
        "DEL BOM",  # Indian route
        "LHR JFK",  # International route
        "flight help"  # Help command
    ]

def get_popular_routes() -> List[Dict[str, str]]:
    """Get popular routes that work well with free tier"""
    return [
        {"route": "JFK to LAX", "description": "New York to Los Angeles"},
        {"route": "LHR to JFK", "description": "London to New York"},
        {"route": "DEL to BOM", "description": "Delhi to Mumbai"},
        {"route": "SIN to SYD", "description": "Singapore to Sydney"},
        {"route": "FRA to CDG", "description": "Frankfurt to Paris"},
        {"route": "DXB to LHR", "description": "Dubai to London"},
        {"route": "ORD to LAX", "description": "Chicago to Los Angeles"},
        {"route": "ATL to MIA", "description": "Atlanta to Miami"}
    ]

def validate_free_tier_request(message: str) -> Dict[str, Any]:
    """Validate if a request is suitable for free tier"""
    flight_tool = get_flight_tool()
    
    # Check if it's a flight request
    if not flight_tool.can_handle(message):
        return {
            "valid": False,
            "reason": "Not a flight-related request",
            "suggestion": "Try flight number like AA100 or route like JFK to LAX"
        }
    
    # Check for complex requests that might not work well with free tier
    complex_keywords = ['live tracking', 'real-time position', 'flight path', 'historical data']
    message_lower = message.lower()
    
    for keyword in complex_keywords:
        if keyword in message_lower:
            return {
                "valid": False,
                "reason": f"'{keyword}' requires paid subscription",
                "suggestion": "Try basic flight status or route search instead",
                "free_tier_alternative": "Basic flight information available"
            }
    
    return {
        "valid": True,
        "reason": "Request compatible with free tier",
        "expected_data": ["flight status", "scheduled times", "airline info", "airport info"]
    }