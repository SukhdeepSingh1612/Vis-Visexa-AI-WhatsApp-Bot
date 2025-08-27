# app/flight_command_handler.py - COMPLETE file optimized for free tier - FIXED

import re
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timedelta
import asyncio
import logging

from app.flight_api import get_flight_api, AviationStackAPI
from app.flight_formatter import get_flight_formatter, FlightStatusFormatter
from app.command_handler import CommandResult

logger = logging.getLogger(__name__)

class FlightCommandHandler:
    """Handle flight-related commands and queries optimized for free tier"""
    
    def __init__(self):
        self.flight_api = get_flight_api()
        self.formatter = get_flight_formatter()
        
        # Flight number patterns
        self.flight_number_pattern = re.compile(r'^([A-Z]{1,3})(\d{1,4}[A-Z]?)$')
        
        # Comprehensive airline codes (popular ones that work well with free tier)
        self.airline_codes = {
            # Major US Airlines
            'AA': 'American Airlines',
            'DL': 'Delta Air Lines', 
            'UA': 'United Airlines',
            'SW': 'Southwest Airlines',
            'AS': 'Alaska Airlines',
            'JB': 'JetBlue Airways',
            'B6': 'JetBlue Airways',
            'NK': 'Spirit Airlines',
            'F9': 'Frontier Airlines',
            'G4': 'Allegiant Air',
            'SY': 'Sun Country Airlines',
            
            # Major European Airlines
            'BA': 'British Airways',
            'LH': 'Lufthansa',
            'AF': 'Air France',
            'KL': 'KLM Royal Dutch Airlines',
            'IB': 'Iberia',
            'LX': 'Swiss International Air Lines',
            'OS': 'Austrian Airlines',
            'SK': 'SAS Scandinavian Airlines',
            'AZ': 'ITA Airways',
            'TP': 'TAP Air Portugal',
            'FR': 'Ryanair',
            'U2': 'easyJet',
            'W6': 'Wizz Air',
            'VY': 'Vueling',
            'EW': 'Eurowings',
            'BE': 'FlyBe',
            'MT': 'Thomas Cook Airlines',
            
            # Middle East & African Airlines
            'EK': 'Emirates',
            'QR': 'Qatar Airways',
            'EY': 'Etihad Airways',
            'WY': 'Oman Air',
            'MS': 'EgyptAir',
            'ET': 'Ethiopian Airlines',
            'TK': 'Turkish Airlines',
            'RJ': 'Royal Jordanian',
            'GF': 'Gulf Air',
            'KU': 'Kuwait Airways',
            'SV': 'Saudi Arabian Airlines',
            'AT': 'Royal Air Maroc',
            'UG': 'Tunisia Airways',
            'SD': 'Sudan Airways',
            
            # Asian Airlines
            'SQ': 'Singapore Airlines',
            'CX': 'Cathay Pacific',
            'JL': 'Japan Airlines',
            'NH': 'All Nippon Airways',
            'KE': 'Korean Air',
            'OZ': 'Asiana Airlines',
            'TG': 'Thai Airways',
            'MH': 'Malaysia Airlines',
            'PR': 'Philippine Airlines',
            'CI': 'China Airlines',
            'BR': 'EVA Air',
            'TR': 'Scoot',
            'FD': 'Thai AirAsia',
            'AK': 'AirAsia',
            'GA': 'Garuda Indonesia',
            'SL': 'Thai Lion Air',
            'VN': 'Vietnam Airlines',
            'BL': 'Jetstar Pacific',
            'HX': 'Hong Kong Airlines',
            'UO': 'HK Express',
            
            # Indian Airlines
            'AI': 'Air India',
            '6E': 'IndiGo',
            'SG': 'SpiceJet',
            'UK': 'Vistara',
            'G8': 'Go First',
            'I5': 'AirAsia India',
            'IX': 'Air India Express',
            '9W': 'Jet Airways',
            'S2': 'JetLite',
            'DN': 'Air Deccan',
            
            # Canadian Airlines
            'AC': 'Air Canada',
            'WS': 'WestJet',
            'PD': 'Porter Airlines',
            'F8': 'Flair Airlines',
            'Y9': 'Kenn Borek Air',
            
            # Australian & Oceania Airlines
            'QF': 'Qantas',
            'VA': 'Virgin Australia',
            'JQ': 'Jetstar Airways',
            'TT': 'Tigerair Australia',
            'NZ': 'Air New Zealand',
            'DJ': 'Virgin Blue',
            'FJ': 'Fiji Airways',
            
            # Latin American Airlines
            'LA': 'LATAM Airlines',
            'AV': 'Avianca',
            'AM': 'AeroméÍxico',
            'AR': 'AerolÃneas Argentinas',
            'G3': 'GOL Linhas AÃ©reas',
            'JJ': 'TAM Airlines',
            'AD': 'Azul Brazilian Airlines',
            'CM': 'Copa Airlines',
            'TA': 'TACA Airlines',
            'UX': 'Air Europa',
            '4M': 'LATAM Argentina',
            'LP': 'LAN Peru',
            
            # Chinese Airlines
            'CA': 'Air China',
            'MU': 'China Eastern Airlines',
            'CZ': 'China Southern Airlines',
            'HU': 'Hainan Airlines',
            'SC': 'Shandong Airlines',
            'MF': 'Xiamen Airlines',
            'JD': 'Capital Airlines',
            'GS': 'Tianjin Airlines',
            'EU': 'Chengdu Airlines',
            
            # Russian & Eastern European Airlines
            'SU': 'Aeroflot',
            'S7': 'S7 Airlines',
            'UT': 'UTair',
            'FV': 'Rossiya Airlines',
            'U6': 'Ural Airlines',
            'DP': 'Pobeda',
            'LO': 'LOT Polish Airlines',
            'OK': 'Czech Airlines',
            'RO': 'Tarom',
            'JU': 'Air Serbia',
            'OU': 'Croatia Airlines'
        }
        
        # Major airport codes that work well with free tier
        self.airport_codes = {
            # US Major Airports
            'JFK': 'John F. Kennedy International Airport',
            'LAX': 'Los Angeles International Airport',
            'ORD': 'Chicago O\'Hare International Airport',
            'DFW': 'Dallas/Fort Worth International Airport',
            'DEN': 'Denver International Airport',
            'SFO': 'San Francisco International Airport',
            'SEA': 'Seattle-Tacoma International Airport',
            'LAS': 'McCarran International Airport',
            'PHX': 'Phoenix Sky Harbor International Airport',
            'IAH': 'George Bush Intercontinental Airport',
            'ATL': 'Hartsfield-Jackson Atlanta International Airport',
            'MIA': 'Miami International Airport',
            'BOS': 'Logan International Airport',
            'EWR': 'Newark Liberty International Airport',
            'LGA': 'LaGuardia Airport',
            'IAD': 'Washington Dulles International Airport',
            'DCA': 'Ronald Reagan Washington National Airport',
            'BWI': 'Baltimore/Washington International Airport',
            'CLT': 'Charlotte Douglas International Airport',
            'MCO': 'Orlando International Airport',
            'MSP': 'Minneapolis-Saint Paul International Airport',
            'DTW': 'Detroit Metropolitan Wayne County Airport',
            'PHL': 'Philadelphia International Airport',
            'LAS': 'Harry Reid International Airport',
            'SLC': 'Salt Lake City International Airport',
            'PDX': 'Portland International Airport',
            'SAN': 'San Diego International Airport',
            'TPA': 'Tampa International Airport',
            'BNA': 'Nashville International Airport',
            'AUS': 'Austin-Bergstrom International Airport',
            'RDU': 'Raleigh-Durham International Airport',
            'STL': 'Lambert-St. Louis International Airport',
            'CLE': 'Cleveland Hopkins International Airport',
            'PIT': 'Pittsburgh International Airport',
            'CMH': 'John Glenn Columbus International Airport',
            'IND': 'Indianapolis International Airport',
            'MKE': 'Mitchell International Airport',
            'MSY': 'Louis Armstrong New Orleans International Airport',
            'JAX': 'Jacksonville International Airport',
            'RSW': 'Southwest Florida International Airport',
            'SAT': 'San Antonio International Airport',
            'OAK': 'Oakland International Airport',
            'SJC': 'Norman Y. Mineta San José International Airport',
            'SMF': 'Sacramento International Airport',
            'BUR': 'Hollywood Burbank Airport',
            'LGB': 'Long Beach Airport',
            'ONT': 'Ontario International Airport',
            'SNA': 'John Wayne Airport',
            
            # European Major Airports
            'LHR': 'London Heathrow Airport',
            'LGW': 'London Gatwick Airport',
            'STN': 'London Stansted Airport',
            'LTN': 'London Luton Airport',
            'LCY': 'London City Airport',
            'CDG': 'Charles de Gaulle Airport',
            'ORY': 'Paris Orly Airport',
            'FRA': 'Frankfurt Airport',
            'MUC': 'Munich Airport',
            'DUS': 'Düsseldorf Airport',
            'TXL': 'Berlin Tegel Airport',
            'SXF': 'Berlin Schönefeld Airport',
            'BER': 'Berlin Brandenburg Airport',
            'HAM': 'Hamburg Airport',
            'CGN': 'Cologne Bonn Airport',
            'STR': 'Stuttgart Airport',
            'AMS': 'Amsterdam Schiphol Airport',
            'BRU': 'Brussels Airport',
            'MAD': 'Madrid-Barajas Airport',
            'BCN': 'Barcelona-El Prat Airport',
            'PMI': 'Palma de Mallorca Airport',
            'FCO': 'Rome Fiumicino Airport',
            'MXP': 'Milan Malpensa Airport',
            'LIN': 'Milan Linate Airport',
            'BGY': 'Milan Bergamo Airport',
            'NAP': 'Naples International Airport',
            'VCE': 'Venice Marco Polo Airport',
            'BLQ': 'Bologna Airport',
            'FLR': 'Florence Airport',
            'VIE': 'Vienna International Airport',
            'ZUR': 'Zurich Airport',
            'GVA': 'Geneva Airport',
            'BSL': 'Basel-Mulhouse Airport',
            'ARN': 'Stockholm Arlanda Airport',
            'GOT': 'Gothenburg-Landvetter Airport',
            'CPH': 'Copenhagen Airport',
            'BLL': 'Billund Airport',
            'OSL': 'Oslo Airport',
            'BGO': 'Bergen Airport',
            'TRD': 'Trondheim Airport',
            'SVG': 'Stavanger Airport',
            'HEL': 'Helsinki Airport',
            'TMP': 'Tampere-Pirkkala Airport',
            'IST': 'Istanbul Airport',
            'SAW': 'Sabiha Gökçen International Airport',
            'AYT': 'Antalya Airport',
            'ESB': 'Esenboğa International Airport',
            'ATH': 'Athens International Airport',
            'SKG': 'Thessaloniki Airport',
            'LIS': 'Lisbon Airport',
            'OPO': 'Porto Airport',
            'DUB': 'Dublin Airport',
            'ORK': 'Cork Airport',
            'EDI': 'Edinburgh Airport',
            'GLA': 'Glasgow Airport',
            'MAN': 'Manchester Airport',
            'BHX': 'Birmingham Airport',
            'LBA': 'Leeds Bradford Airport',
            'NCL': 'Newcastle Airport',
            'LPL': 'Liverpool John Lennon Airport',
            
            # Indian Major Airports
            'DEL': 'Indira Gandhi International Airport',
            'BOM': 'Chhatrapati Shivaji Maharaj International Airport',
            'BLR': 'Kempegowda International Airport',
            'MAA': 'Chennai International Airport',
            'CCU': 'Netaji Subhas Chandra Bose International Airport',
            'HYD': 'Rajiv Gandhi International Airport',
            'AMD': 'Sardar Vallabhbhai Patel International Airport',
            'COK': 'Cochin International Airport',
            'TRV': 'Trivandrum International Airport',
            'CJB': 'Coimbatore International Airport',
            'MDU': 'Madurai Airport',
            'GOI': 'Goa International Airport',
            'PNQ': 'Pune Airport',
            'NAG': 'Dr. Babasaheb Ambedkar International Airport',
            'BHO': 'Raja Bhoj Airport',
            'IDR': 'Devi Ahilya Bai Holkar Airport',
            'JAI': 'Jaipur International Airport',
            'UDR': 'Maharana Pratap Airport',
            'IXC': 'Chandigarh Airport',
            'ATQ': 'Sri Guru Ram Dass Jee International Airport',
            'SXR': 'Sheikh ul-Alam International Airport',
            'IXL': 'Kushok Bakula Rimpochee Airport',
            'GAU': 'Lokpriya Gopinath Bordoloi International Airport',
            'IMP': 'Imphal Airport',
            'AJL': 'Lengpui Airport',
            'IXS': 'Kazi Nazrul Islam Airport',
            'RDP': 'Daporijo Airport',
            'ZER': 'Zero Airport',
            'IXB': 'Bagdogra Airport',
            'IXA': 'Agartala Airport'
        }
    
    def is_flight_command(self, message: str) -> bool:
        """Check if message is a flight-related command"""
        message_lower = message.lower().strip()
        
        # Flight command keywords
        flight_keywords = [
            '/flight', 'flight status', 'flight info', 'check flight',
            'flight number', 'flight details', 'track flight',
            'airline status', 'departure time', 'arrival time',
            'flight delay', 'flight schedule', 'flight tracking'
        ]
        
        # Check for flight keywords
        for keyword in flight_keywords:
            if keyword in message_lower:
                return True
        
        # Check for flight number pattern (e.g., AA100, DL1234)
        if self.flight_number_pattern.search(message.upper()):
            return True
        
        # Check for airport codes pattern (e.g., JFK to LAX, NYC LAX)
        airport_patterns = [
            r'\b([A-Z]{3})\s+to\s+([A-Z]{3})\b',
            r'\bfrom\s+([A-Z]{3})\s+to\s+([A-Z]{3})\b',
            r'\b([A-Z]{3})\s+([A-Z]{3})\b'
        ]
        
        for pattern in airport_patterns:
            if re.search(pattern, message.upper()):
                return True
        
        return False
    
    def _parse_flight_number(self, text: str) -> Optional[str]:
        """Extract flight number from text"""
        # Look for pattern like AA100, DL1234, etc.
        words = text.upper().split()
        
        for word in words:
            match = self.flight_number_pattern.match(word)
            if match:
                airline_code, flight_num = match.groups()
                return f"{airline_code}{flight_num}"
        
        return None
    
    def _parse_date(self, text: str) -> Optional[str]:
        """Extract date from text"""
        # Look for date patterns
        date_patterns = [
            r'(\d{4}-\d{2}-\d{2})',  # YYYY-MM-DD
            r'(\d{2}/\d{2}/\d{4})',  # MM/DD/YYYY
            r'(\d{2}-\d{2}-\d{4})',  # MM-DD-YYYY
            r'(\d{1,2}/\d{1,2}/\d{4})',  # M/D/YYYY
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1)
                try:
                    # Convert to YYYY-MM-DD format
                    if '/' in date_str:
                        parts = date_str.split('/')
                        if len(parts[0]) <= 2:  # MM/DD/YYYY or M/D/YYYY
                            month, day, year = parts
                            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                        else:  # YYYY/MM/DD
                            year, month, day = parts
                            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    elif '-' in date_str and len(date_str.split('-')[0]) == 2:
                        month, day, year = date_str.split('-')
                        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    else:
                        return date_str  # Already in YYYY-MM-DD format
                except:
                    continue
        
        # Check for relative dates
        text_lower = text.lower()
        today = datetime.now()
        
        if 'today' in text_lower:
            return today.strftime('%Y-%m-%d')
        elif 'tomorrow' in text_lower:
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        elif 'yesterday' in text_lower:
            return (today - timedelta(days=1)).strftime('%Y-%m-%d')
        
        return None
    
    def _parse_airport_route(self, text: str) -> Optional[Tuple[str, str]]:
        """Extract origin and destination airports from text"""
        # Patterns: JFK to LAX, FROM JFK TO LAX, JFK LAX
        patterns = [
            r'\b([A-Z]{3})\s+to\s+([A-Z]{3})\b',
            r'\bfrom\s+([A-Z]{3})\s+to\s+([A-Z]{3})\b',
            r'\b([A-Z]{3})\s+([A-Z]{3})\b'  # Simple pattern: JFK LAX
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                origin, destination = match.groups()
                # Validate airport codes (at least check if they're known)
                if origin in self.airport_codes or destination in self.airport_codes:
                    return origin, destination
                # Even if not in our list, might be valid IATA codes
                elif len(origin) == 3 and len(destination) == 3:
                    return origin, destination
        
        return None
    
    def _validate_flight_number(self, flight_number: str) -> bool:
        """Validate flight number format"""
        if not flight_number:
            return False
        
        match = self.flight_number_pattern.match(flight_number.upper())
        if not match:
            return False
        
        airline_code = match.group(1)
        # Check if airline code is known (more lenient for free tier)
        return len(airline_code) >= 2 and airline_code.isalpha()
    
    def _get_airline_name(self, airline_code: str) -> str:
        """Get airline name from code"""
        return self.airline_codes.get(airline_code.upper(), f"{airline_code} Airlines")
    
    def _get_airport_name(self, airport_code: str) -> str:
        """Get airport name from code"""
        return self.airport_codes.get(airport_code.upper(), f"{airport_code} Airport")

    async def handle_flight_command(self, message: str, session_id: str) -> CommandResult:
        """Handle flight-related commands optimized for free tier"""
        try:
            message_clean = message.strip()
            message_lower = message_clean.lower()
            
            # Help command
            if any(keyword in message_lower for keyword in ['flight help', '/flight help', 'flight commands', 'flight info help']):
                help_text = self.formatter.format_help_message()
                return CommandResult(success=True, message=help_text)
            
            # Free tier info command
            if any(keyword in message_lower for keyword in ['flight tier', 'flight limits', 'flight plan']):
                tier_info = self.formatter.format_free_tier_notice()
                return CommandResult(success=True, message=tier_info)
            
            # Parse the message to determine command type
            flight_number = self._parse_flight_number(message_clean)
            date = self._parse_date(message_clean)
            airport_route = self._parse_airport_route(message_clean)
            
            # Flight status by number
            if flight_number:
                if not self._validate_flight_number(flight_number):
                    error_msg = self.formatter.format_error_message(
                        f"Invalid flight number format: {flight_number}",
                        "Use format like AA100, DL1234, BA101",
                        "validation"
                    )
                    return CommandResult(success=False, message=error_msg)
                
                logger.info(f"Getting flight status for {flight_number}, date: {date}")
                
                try:
                    result = await self.flight_api.get_flight_status(flight_number, date)
                    
                    if 'error' in result:
                        error_type = result.get('error_type', 'unknown')
                        error_msg = self.formatter.format_error_message(
                            result['error'],
                            result.get('suggestion'),
                            error_type
                        )
                        return CommandResult(success=False, message=error_msg)
                    
                    if result.get('success') and result.get('flights'):
                        response = self.formatter.format_multiple_flights(
                            result['flights'], 
                            result['query']
                        )
                        return CommandResult(success=True, message=response)
                    
                except Exception as e:
                    logger.error(f"Error getting flight status: {e}")
                    error_msg = self.formatter.format_error_message(
                        "Flight service temporarily unavailable",
                        "Please try again in a moment",
                        "service_error"
                    )
                    return CommandResult(success=False, message=error_msg)
            
            # Route search
            elif airport_route:
                origin, destination = airport_route
                logger.info(f"Searching flights from {origin} to {destination}, date: {date}")
                
                try:
                    result = await self.flight_api.search_flights(origin, destination, date)
                    
                    if 'error' in result:
                        error_type = result.get('error_type', 'unknown')
                        error_msg = self.formatter.format_error_message(
                            result['error'],
                            result.get('suggestion'),
                            error_type
                        )
                        return CommandResult(success=False, message=error_msg)
                    
                    if result.get('success') and result.get('flights'):
                        response = self.formatter.format_multiple_flights(
                            result['flights'], 
                            result['route']
                        )
                        return CommandResult(success=True, message=response)
                    
                except Exception as e:
                    logger.error(f"Error searching flights: {e}")
                    error_msg = self.formatter.format_error_message(
                        "Flight search temporarily unavailable", 
                        "Please try again in a moment",
                        "service_error"
                    )
                    return CommandResult(success=False, message=error_msg)
            
            # General flight command without specific details
            else:
                help_text = """✈️ *Flight Status Service*

🔍 *How to check flights:*

📍 *Flight Number Examples:*
- `AA100` - American Airlines flight 100
- `DL1234` - Delta flight 1234
- `BA101 2024-08-20` - British Airways with date
- `/flight UA789` - Command format

🗺️ *Route Search Examples:*
- `JFK to LAX` - New York to Los Angeles
- `DEL BOM` - Delhi to Mumbai
- `LHR JFK 2024-08-20` - London to New York with date

💡 *Popular Airlines (Free Tier):*
**US**: AA, DL, UA, SW, AS, JB
**Europe**: BA, LH, AF, KL, FR
**Asia**: SQ, CX, AI, 6E, SG
**Middle East**: EK, QR, EY

🛍️ *Major Airports:*
**US**: JFK, LAX, ORD, DFW, ATL
**Europe**: LHR, CDG, FRA, AMS
**Asia**: SIN, NRT, DEL, BOM, BLR

❓ Type `flight help` for detailed commands!"""
                
                return CommandResult(success=True, message=help_text)
            
            # Fallback
            error_msg = self.formatter.format_error_message(
                "Could not understand flight request",
                "Please provide a flight number (like AA100) or route (like JFK to LAX)",
                "parsing_error"
            )
            return CommandResult(success=False, message=error_msg)
            
        except Exception as e:
            logger.error(f"Error in flight command handler: {e}")
            error_msg = self.formatter.format_error_message(
                "Flight service temporarily unavailable",
                "Please try again in a moment",
                "system_error"
            )
            return CommandResult(success=False, message=error_msg)

# Global flight command handler instance
_flight_command_handler = None

def get_flight_command_handler() -> FlightCommandHandler:
    """Get the global flight command handler instance"""
    global _flight_command_handler
    if _flight_command_handler is None:
        _flight_command_handler = FlightCommandHandler()
    return _flight_command_handler

# Convenience functions for integration
async def handle_flight_request(message: str, session_id: str) -> CommandResult:
    """Handle flight request - convenience function"""
    handler = get_flight_command_handler()
    return await handler.handle_flight_command(message, session_id)

def is_flight_related(message: str) -> bool:
    """Check if message is flight-related - convenience function"""
    handler = get_flight_command_handler()
    return handler.is_flight_command(message)