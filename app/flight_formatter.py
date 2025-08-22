# app/flight_formatter.py - Complete file optimized for free tier data

from typing import Dict, Any, List
from datetime import datetime, timedelta
from app.flight_api import FlightInfo, FlightStatus
import pytz

class FlightStatusFormatter:
    """Format flight status information for WhatsApp messages - Free tier optimized"""
    
    def __init__(self):
        self.status_emojis = {
            FlightStatus.SCHEDULED: "🕐",
            FlightStatus.ACTIVE: "✈️", 
            FlightStatus.LANDED: "🛬",
            FlightStatus.CANCELLED: "❌",
            FlightStatus.INCIDENT: "⚠️",
            FlightStatus.DIVERTED: "🔄",
            FlightStatus.DELAYED: "⏰",
            FlightStatus.UNKNOWN: "❓"
        }
        
        self.status_colors = {
            FlightStatus.SCHEDULED: "🟢",
            FlightStatus.ACTIVE: "🔵",
            FlightStatus.LANDED: "🟢",
            FlightStatus.CANCELLED: "🔴",
            FlightStatus.INCIDENT: "🟠",
            FlightStatus.DIVERTED: "🟡",
            FlightStatus.DELAYED: "🟡",
            FlightStatus.UNKNOWN: "⚪"
        }
    
    def _format_datetime(self, dt: datetime, timezone_str: str = None) -> str:
        """Format datetime for display"""
        if not dt:
            return "N/A"
        
        try:
            # Convert to local timezone if provided
            if timezone_str and timezone_str != 'UTC':
                try:
                    tz = pytz.timezone(timezone_str)
                    dt = dt.astimezone(tz)
                except:
                    pass  # Fallback to original datetime
            
            return dt.strftime("%b %d at %I:%M %p")
        except:
            return dt.strftime("%b %d at %H:%M")
    
    def _format_time_only(self, dt: datetime, timezone_str: str = None) -> str:
        """Format time only for display"""
        if not dt:
            return "N/A"
        
        try:
            if timezone_str and timezone_str != 'UTC':
                try:
                    tz = pytz.timezone(timezone_str)
                    dt = dt.astimezone(tz)
                except:
                    pass
            
            return dt.strftime("%I:%M %p")
        except:
            return dt.strftime("%H:%M")
    
    def _calculate_duration_text(self, departure: datetime, arrival: datetime) -> str:
        """Calculate and format flight duration"""
        if not departure or not arrival:
            return "N/A"
        
        duration = arrival - departure
        total_minutes = int(duration.total_seconds() / 60)
        hours, minutes = divmod(total_minutes, 60)
        
        if hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"
    
    def _get_delay_text(self, delay_minutes: int) -> str:
        """Format delay information"""
        if not delay_minutes or delay_minutes <= 0:
            return ""
        
        hours, minutes = divmod(delay_minutes, 60)
        if hours > 0:
            return f"⏰ *Delayed by {hours}h {minutes}m*"
        else:
            return f"⏰ *Delayed by {minutes}m*"
    
    def _format_airport_info(self, airport, is_departure: bool = True) -> str:
        """Format airport information"""
        direction = "From" if is_departure else "To"
        
        # Handle cases where airport name might be empty
        airport_name = airport.name or f"{airport.iata} Airport"
        
        airport_text = f"📍 *{direction}:* {airport_name}"
        if airport.iata:
            airport_text += f" ({airport.iata})"
        
        if airport.city and airport.city != airport.name:
            city_country = airport.city
            if airport.country and airport.country != airport.city:
                city_country += f", {airport.country}"
            airport_text += f"\n   📌 {city_country}"
        
        return airport_text
    
    def _format_aircraft_info(self, aircraft) -> str:
        """Format aircraft information"""
        if not aircraft:
            return ""
        
        aircraft_parts = []
        if aircraft.type:
            aircraft_parts.append(aircraft.type)
        if aircraft.model and aircraft.model != aircraft.type:
            aircraft_parts.append(f"({aircraft.model})")
        
        if aircraft_parts:
            aircraft_text = f"✈️ *Aircraft:* {' '.join(aircraft_parts)}"
            if aircraft.registration:
                aircraft_text += f"\n   🔖 Registration: {aircraft.registration}"
            return aircraft_text
        
        return ""
    
    def _format_live_tracking(self, live_data: Dict[str, Any]) -> str:
        """Format live tracking information (rarely available in free tier)"""
        if not live_data or live_data.get('demo_mode'):
            return ""
        
        tracking_info = []
        
        try:
            if live_data.get('latitude') and live_data.get('longitude'):
                lat = float(live_data['latitude'])
                lon = float(live_data['longitude'])
                tracking_info.append(f"📍 Position: {lat:.2f}, {lon:.2f}")
        except (ValueError, TypeError):
            pass
        
        try:
            if live_data.get('altitude'):
                altitude_ft = int(float(live_data['altitude']))
                tracking_info.append(f"📏 Altitude: {altitude_ft:,} ft")
        except (ValueError, TypeError):
            pass
        
        try:
            if live_data.get('speed'):
                speed_kts = int(float(live_data['speed']))
                tracking_info.append(f"🚀 Speed: {speed_kts} kt")
        except (ValueError, TypeError):
            pass
        
        try:
            if live_data.get('direction'):
                direction = int(float(live_data['direction']))
                tracking_info.append(f"🧭 Heading: {direction}°")
        except (ValueError, TypeError):
            pass
        
        if tracking_info:
            return "🛰️ *Live Tracking:*\n   " + "\n   ".join(tracking_info)
        
        return ""
    
    def format_single_flight(self, flight: FlightInfo) -> str:
        """Format a single flight's information"""
        
        # Header with status
        status_emoji = self.status_emojis.get(flight.status, "❓")
        status_color = self.status_colors.get(flight.status, "⚪")
        
        # Build flight number display
        flight_display = f"{flight.airline_iata}{flight.flight_number}" if flight.airline_iata else flight.flight_number
        
        header = f"{status_emoji} *Flight {flight_display}*\n"
        header += f"{status_color} *Status: {flight.status.value.title()}*\n"
        
        if flight.airline:
            header += f"🏢 *Airline:* {flight.airline}\n"
        
        # Delay information
        delay_text = ""
        if flight.delay and flight.delay > 0:
            delay_text = f"\n{self._get_delay_text(flight.delay)}\n"
        
        # Route information
        route_info = f"\n{self._format_airport_info(flight.departure, True)}\n"
        route_info += f"{self._format_airport_info(flight.arrival, False)}\n"
        
        # Schedule information
        schedule_info = "\n⏰ *Schedule:*\n"
        
        # Departure times
        if flight.scheduled_departure:
            scheduled_dep = self._format_time_only(flight.scheduled_departure, flight.departure.timezone)
            schedule_info += f"   🛫 Departure: {scheduled_dep}"
            
            # Show estimated time if different from scheduled
            if flight.estimated_departure and flight.estimated_departure != flight.scheduled_departure:
                estimated_dep = self._format_time_only(flight.estimated_departure, flight.departure.timezone)
                schedule_info += f" → {estimated_dep}"
            
            # Show actual time if available
            if flight.actual_departure:
                actual_dep = self._format_time_only(flight.actual_departure, flight.departure.timezone)
                schedule_info += f" (Actual: {actual_dep})"
            
            schedule_info += "\n"
        
        # Arrival times
        if flight.scheduled_arrival:
            scheduled_arr = self._format_time_only(flight.scheduled_arrival, flight.arrival.timezone)
            schedule_info += f"   🛬 Arrival: {scheduled_arr}"
            
            # Show estimated time if different from scheduled
            if flight.estimated_arrival and flight.estimated_arrival != flight.scheduled_arrival:
                estimated_arr = self._format_time_only(flight.estimated_arrival, flight.arrival.timezone)
                schedule_info += f" → {estimated_arr}"
            
            # Show actual time if available
            if flight.actual_arrival:
                actual_arr = self._format_time_only(flight.actual_arrival, flight.arrival.timezone)
                schedule_info += f" (Actual: {actual_arr})"
            
            schedule_info += "\n"
        
        # Duration
        duration_text = ""
        if flight.scheduled_departure and flight.scheduled_arrival:
            duration = self._calculate_duration_text(flight.scheduled_departure, flight.scheduled_arrival)
            duration_text = f"   ⏱️ Duration: {duration}\n"
        elif flight.duration:
            hours, minutes = divmod(flight.duration, 60)
            if hours > 0:
                duration_text = f"   ⏱️ Duration: {hours}h {minutes}m\n"
            else:
                duration_text = f"   ⏱️ Duration: {minutes}m\n"
        
        # Gate and terminal information
        gate_info = ""
        if flight.gate or flight.terminal:
            gate_info = "\n🚪 *Gate/Terminal:*\n"
            if flight.terminal:
                gate_info += f"   🏢 Terminal: {flight.terminal}\n"
            if flight.gate:
                gate_info += f"   🚪 Gate: {flight.gate}\n"
        
        # Aircraft information
        aircraft_info = ""
        if flight.aircraft:
            aircraft_text = self._format_aircraft_info(flight.aircraft)
            if aircraft_text:
                aircraft_info = f"\n{aircraft_text}\n"
        
        # Live tracking (rarely available in free tier)
        live_info = ""
        if flight.live and flight.status == FlightStatus.ACTIVE:
            live_text = self._format_live_tracking(flight.live)
            if live_text:
                live_info = f"\n{live_text}\n"
        
        # Codeshare information
        codeshare_info = ""
        if flight.codeshare and len(flight.codeshare) > 0:
            codeshare_flights = [cs for cs in flight.codeshare if cs]  # Filter out empty strings
            if codeshare_flights:
                codeshare_info = f"\n🤝 *Codeshare:* {', '.join(codeshare_flights[:3])}\n"  # Limit to 3
        
        # Combine all parts
        message = (
            header + 
            delay_text + 
            route_info + 
            schedule_info + 
            duration_text + 
            gate_info + 
            aircraft_info + 
            live_info + 
            codeshare_info
        )
        
        return message.strip()
    
    def format_multiple_flights(self, flights: List[FlightInfo], query_info: Dict[str, Any]) -> str:
        """Format multiple flights information"""
        
        if not flights:
            return "❌ No flights found matching your criteria."
        
        # Header
        if 'flight_number' in query_info:
            header = f"✈️ *Flight Status for {query_info['flight_number']}*\n"
            header += f"📅 Date: {query_info.get('date', 'Today')}\n"
        elif 'origin' in query_info and 'destination' in query_info:
            header = f"✈️ *Flights from {query_info.get('origin', 'N/A')} to {query_info.get('destination', 'N/A')}*\n"
            header += f"📅 Date: {query_info.get('date', 'Today')}\n"
        else:
            header = f"✈️ *Flight Search Results*\n"
            header += f"📅 Date: {query_info.get('date', 'Today')}\n"
        
        header += f"📊 Found {len(flights)} flight(s)\n"
        
        # Add data source info if available
        source = query_info.get('source', '')
        if 'free_tier' in source:
            header += "📝 *Free tier data - upgrade for more details*\n"
        
        header += "─" * 30 + "\n\n"
        
        # Format each flight
        flight_messages = []
        for i, flight in enumerate(flights[:5]):  # Limit to 5 flights for WhatsApp
            flight_msg = self.format_single_flight(flight)
            flight_messages.append(flight_msg)
            
            # Add separator between flights
            if i < len(flights) - 1 and i < 4:
                flight_messages.append("\n" + "─" * 20 + "\n")
        
        # Footer if more flights available
        footer = ""
        if len(flights) > 5:
            footer = f"\n\n📝 *Note:* Showing first 5 of {len(flights)} flights."
            footer += "\nAsk for specific flight number for detailed info."
        
        # Add strategy info for debugging if available
        strategy_used = query_info.get('strategy_used')
        if strategy_used:
            footer += f"\n\n🔧 *Data source:* Strategy {strategy_used}"
        
        return header + "\n".join(flight_messages) + footer
    
    def format_error_message(self, error: str, suggestion: str = None, error_type: str = None) -> str:
        """Format error message for WhatsApp with specific handling for free tier"""
        
        # Customize error message based on error type
        if error_type == "subscription_required":
            message = f"⚠️ *Free Tier Limitation*\n\n{error}"
            if suggestion:
                message += f"\n\n💡 *What you can do:*\n{suggestion}"
            message += "\n\n🔧 *Free tier alternatives:*"
            message += "\n• Try basic flight numbers: AA100, DL1234"
            message += "\n• Search popular routes: JFK LAX"
            message += "\n• Use recent flight numbers"
        elif error_type == "authentication":
            message = f"🔑 *API Authentication Error*\n\n{error}"
            if suggestion:
                message += f"\n\n🔧 *Fix:* {suggestion}"
            message += "\n\n📝 *Setup steps:*"
            message += "\n1. Get free API key from aviationstack.com"
            message += "\n2. Add AVIATIONSTACK_API_KEY to .env file"
            message += "\n3. Restart the bot"
        elif error_type == "rate_limit":
            message = f"⏱️ *Rate Limit Reached*\n\n{error}"
            if suggestion:
                message += f"\n\n⏳ *Wait:* {suggestion}"
            message += "\n\n📊 *Free tier limits:*"
            message += "\n• 1,000 calls per month"
            message += "\n• 1 request per second"
        else:
            message = f"❌ *Flight Status Error*\n\n{error}"
            if suggestion:
                message += f"\n\n💡 *Suggestion:* {suggestion}"
        
        # Always add valid formats
        message += "\n\n📝 *Valid formats:*"
        message += "\n• Flight number: AA100, DL1234, BA101"
        message += "\n• With date: AA100 2024-08-20"
        message += "\n• Route search: JFK to LAX"
        message += "\n• Help: flight help"
        
        return message
    
    def format_help_message(self) -> str:
        """Format help message for flight status commands"""
        help_text = """✈️ *Flight Status Help*

🔍 *Available Commands:*

📍 *Check Flight Status:*
• `AA100` - Current status
• `DL1234 2024-08-20` - Specific date
• `/flight BA101` - Command format
• `flight status UA789` - Alternative format

🗺️ *Search Flights:*
• `JFK to LAX` - Route search
• `DEL BOM` - Simple route format
• `NYC to LAX 2024-08-20` - With date

📋 *Information Provided:*
• ✅ Flight status and airline
• ✅ Departure/arrival times
• ✅ Airport and city information
• ✅ Flight duration
• ✅ Delay information
• ⚠️ Gate/terminal (when available)
• ⚠️ Aircraft details (limited in free tier)

💡 *Tips for Free Tier:*
• Use major airline codes (AA, DL, UA, BA, etc.)
• Recent flights have better data availability
• Popular routes work best
• Some features require paid subscription

🛫 *Popular Airlines:*
• **US**: AA, DL, UA, SW, AS, JB
• **Europe**: BA, LH, AF, KL, FR, EI
• **Asia**: SQ, CX, JL, NH, AI, 6E
• **Middle East**: EK, QR, ET, TK

🏛️ *Major Airports:*
• **US**: JFK, LAX, ORD, DFW, ATL, SFO
• **Europe**: LHR, CDG, FRA, AMS, MAD
• **Asia**: SIN, NRT, ICN, DEL, BOM, BLR

📊 *Free Tier Features:*
• ✅ 1,000 API calls per month
• ✅ Basic flight data
• ✅ Scheduled times
• ✅ Airport information
• ❌ Live tracking (paid only)
• ❌ Historical data (limited)

❓ *Need more help?*
• Type `flight help` anytime
• Try `AA100` for a sample flight
• Visit aviationstack.com for API upgrade

🚀 *Upgrade Benefits:*
• Real-time flight tracking
• Extended historical data
• Higher API call limits
• Priority support"""
        
        return help_text
    
    def format_free_tier_notice(self) -> str:
        """Format a notice about free tier limitations"""
        notice = """📊 *AviationStack Free Tier*

🆓 *What's Included:*
• 1,000 API calls per month
• Basic flight information
• Scheduled departure/arrival times
• Airport and airline details

⬆️ *Upgrade for More:*
• Real-time flight tracking
• Live aircraft position
• Extended historical data
• Higher API limits

💡 *Current Status:*
Using free tier - upgrade at aviationstack.com for enhanced features!"""
        
        return notice

# Global formatter instance
_flight_formatter = None

def get_flight_formatter() -> FlightStatusFormatter:
    """Get the global flight formatter instance"""
    global _flight_formatter
    if _flight_formatter is None:
        _flight_formatter = FlightStatusFormatter()
    return _flight_formatter