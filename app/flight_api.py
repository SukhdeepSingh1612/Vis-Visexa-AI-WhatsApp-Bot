# app/flight_api.py - Complete file optimized for AviationStack Free Tier

import os
import requests
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class FlightStatus(Enum):
    """Flight status enumeration"""
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    LANDED = "landed"
    CANCELLED = "cancelled"
    INCIDENT = "incident"
    DIVERTED = "diverted"
    DELAYED = "delayed"
    UNKNOWN = "unknown"

@dataclass
class Airport:
    """Airport information"""
    iata: str
    icao: str
    name: str
    city: str
    country: str
    timezone: str

@dataclass
class Aircraft:
    """Aircraft information"""
    registration: str
    type: str
    model: str
    age: Optional[int] = None

@dataclass
class FlightInfo:
    """Complete flight information"""
    flight_number: str
    airline: str
    airline_iata: str
    status: FlightStatus
    departure: Airport
    arrival: Airport
    aircraft: Optional[Aircraft]
    scheduled_departure: Optional[datetime]
    estimated_departure: Optional[datetime]
    actual_departure: Optional[datetime]
    scheduled_arrival: Optional[datetime]
    estimated_arrival: Optional[datetime]
    actual_arrival: Optional[datetime]
    duration: Optional[int]  # in minutes
    delay: Optional[int]  # in minutes
    gate: Optional[str]
    terminal: Optional[str]
    codeshare: Optional[List[str]]
    live: Optional[Dict[str, Any]]  # Live tracking data

class AviationStackAPI:
    """AviationStack API client optimized for free tier"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("AVIATIONSTACK_API_KEY")
        self.base_url = "http://api.aviationstack.com/v1"
        self.session = requests.Session()
        
        # Free tier configuration
        self.free_tier_config = {
            "max_requests_per_month": 1000,
            "rate_limit_delay": 1.5,  # Seconds between requests
            "max_results_per_request": 10,
            "supported_endpoints": ["flights", "airlines", "airports"],
            "live_data_available": False,
            "historical_data_available": True
        }
        
        if not self.api_key:
            logger.warning("AVIATIONSTACK_API_KEY not found in environment variables")
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request to AviationStack with free tier optimizations"""
        try:
            params['access_key'] = self.api_key
            url = f"{self.base_url}/{endpoint}"
            
            # Optimize parameters for free tier
            if 'limit' not in params:
                params['limit'] = self.free_tier_config["max_results_per_request"]
            
            # Remove parameters that might not be supported in free tier
            restricted_params = ['live', 'callback', 'flight_status']
            for param in restricted_params:
                if param in params:
                    del params[param]
            
            logger.info(f"Making AviationStack free tier request: {endpoint}")
            logger.debug(f"Request params: {list(params.keys())}")
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check for API errors
                if 'error' in data:
                    error_info = data['error']
                    error_code = error_info.get('code', '') if isinstance(error_info, dict) else str(error_info)
                    error_message = error_info.get('message', '') if isinstance(error_info, dict) else str(error_info)
                    
                    logger.error(f"AviationStack API error: {error_code} - {error_message}")
                    
                    # Handle specific free tier errors
                    if 'function_access_restricted' in error_code:
                        return {
                            "error": "This feature requires a paid subscription",
                            "suggestion": "Free tier has limited access. Try basic flight search.",
                            "error_type": "subscription_required"
                        }
                    elif 'invalid_access_key' in error_code:
                        return {
                            "error": "Invalid API key",
                            "suggestion": "Check your AviationStack API key in .env file",
                            "error_type": "authentication"
                        }
                    elif 'usage_limit_reached' in error_code:
                        return {
                            "error": "Monthly API limit reached",
                            "suggestion": "Wait for next month or upgrade your plan",
                            "error_type": "rate_limit"
                        }
                    else:
                        return {"error": f"{error_code}: {error_message}", "error_type": "api_error"}
                
                return data
                
            elif response.status_code == 401:
                return {
                    "error": "Unauthorized - check your API key",
                    "suggestion": "Verify AVIATIONSTACK_API_KEY in your .env file",
                    "error_type": "authentication"
                }
            elif response.status_code == 403:
                return {
                    "error": "Access forbidden - subscription required",
                    "suggestion": "This endpoint requires a paid AviationStack subscription",
                    "error_type": "subscription_required"
                }
            elif response.status_code == 429:
                return {
                    "error": "Rate limit exceeded",
                    "suggestion": "Free tier rate limit reached. Wait before making another request.",
                    "error_type": "rate_limit"
                }
            else:
                logger.error(f"AviationStack API HTTP error: {response.status_code}")
                return {
                    "error": f"API returned status {response.status_code}",
                    "suggestion": "Try again later or check AviationStack service status",
                    "error_type": "http_error"
                }
                
        except requests.exceptions.Timeout:
            logger.error("AviationStack API request timeout")
            return {
                "error": "Request timeout",
                "suggestion": "The API is slow. Try again in a moment.",
                "error_type": "timeout"
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"AviationStack API request error: {e}")
            return {
                "error": f"Network error: {str(e)}",
                "suggestion": "Check your internet connection",
                "error_type": "network"
            }
        except Exception as e:
            logger.error(f"Unexpected error in AviationStack API: {e}")
            return {
                "error": f"Unexpected error: {str(e)}",
                "error_type": "unknown"
            }
    
    def _parse_datetime(self, date_str: str) -> Optional[datetime]:
        """Parse datetime string from API response"""
        if not date_str:
            return None
        try:
            # Handle different datetime formats from AviationStack
            formats = [
                "%Y-%m-%dT%H:%M:%S%z",  # ISO with timezone
                "%Y-%m-%dT%H:%M:%S.%f%z",  # ISO with microseconds
                "%Y-%m-%dT%H:%M:%S",  # ISO without timezone
                "%Y-%m-%d %H:%M:%S",  # Standard format
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str.replace('Z', '+0000'), fmt)
                except ValueError:
                    continue
                    
            # Fallback: try to parse with fromisoformat
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except (ValueError, AttributeError) as e:
            logger.warning(f"Could not parse datetime: {date_str} - {e}")
            return None
    
    def _parse_airport(self, airport_data: Dict[str, Any]) -> Airport:
        """Parse airport data from API response"""
        return Airport(
            iata=airport_data.get('iata', ''),
            icao=airport_data.get('icao', ''),
            name=airport_data.get('airport', airport_data.get('name', '')),
            city=airport_data.get('city', ''),
            country=airport_data.get('country_name', airport_data.get('country', '')),
            timezone=airport_data.get('timezone', 'UTC')
        )
    
    def _parse_aircraft(self, aircraft_data: Dict[str, Any]) -> Optional[Aircraft]:
        """Parse aircraft data from API response"""
        if not aircraft_data:
            return None
        
        return Aircraft(
            registration=aircraft_data.get('registration', ''),
            type=aircraft_data.get('type', ''),
            model=aircraft_data.get('model', ''),
            age=aircraft_data.get('age')
        )
    
    def _determine_status(self, flight_data: Dict[str, Any]) -> FlightStatus:
        """Determine flight status from API data"""
        status = flight_data.get('flight_status', '').lower()
        
        status_mapping = {
            'scheduled': FlightStatus.SCHEDULED,
            'active': FlightStatus.ACTIVE,
            'landed': FlightStatus.LANDED,
            'cancelled': FlightStatus.CANCELLED,
            'incident': FlightStatus.INCIDENT,
            'diverted': FlightStatus.DIVERTED,
            'delayed': FlightStatus.DELAYED
        }
        
        return status_mapping.get(status, FlightStatus.UNKNOWN)
    
    def _calculate_delay(self, scheduled: Optional[datetime], estimated: Optional[datetime]) -> Optional[int]:
        """Calculate delay in minutes"""
        if not scheduled or not estimated:
            return None
        
        delay = (estimated - scheduled).total_seconds() / 60
        return int(delay) if delay > 0 else None
    
    def _parse_flight_data(self, flight_data: Dict[str, Any]) -> FlightInfo:
        """Parse complete flight data from API response"""
        
        # Parse departure and arrival airports
        departure = self._parse_airport(flight_data.get('departure', {}))
        arrival = self._parse_airport(flight_data.get('arrival', {}))
        
        # Parse aircraft information
        aircraft = self._parse_aircraft(flight_data.get('aircraft'))
        
        # Parse datetime fields
        departure_info = flight_data.get('departure', {})
        arrival_info = flight_data.get('arrival', {})
        
        scheduled_departure = self._parse_datetime(departure_info.get('scheduled'))
        estimated_departure = self._parse_datetime(departure_info.get('estimated'))
        actual_departure = self._parse_datetime(departure_info.get('actual'))
        
        scheduled_arrival = self._parse_datetime(arrival_info.get('scheduled'))
        estimated_arrival = self._parse_datetime(arrival_info.get('estimated'))
        actual_arrival = self._parse_datetime(arrival_info.get('actual'))
        
        # Calculate delay
        delay = self._calculate_delay(scheduled_departure, estimated_departure)
        
        # Extract flight details
        airline_data = flight_data.get('airline', {})
        flight_details = flight_data.get('flight', {})
        
        return FlightInfo(
            flight_number=flight_details.get('number', ''),
            airline=airline_data.get('name', ''),
            airline_iata=airline_data.get('iata', ''),
            status=self._determine_status(flight_data),
            departure=departure,
            arrival=arrival,
            aircraft=aircraft,
            scheduled_departure=scheduled_departure,
            estimated_departure=estimated_departure,
            actual_departure=actual_departure,
            scheduled_arrival=scheduled_arrival,
            estimated_arrival=estimated_arrival,
            actual_arrival=actual_arrival,
            duration=flight_data.get('duration'),
            delay=delay,
            gate=departure_info.get('gate'),
            terminal=departure_info.get('terminal'),
            codeshare=flight_data.get('codeshare', []),
            live=flight_data.get('live', {}) if self.free_tier_config["live_data_available"] else None
        )
    
    async def get_flight_status(self, flight_number: str, date: str = None) -> Dict[str, Any]:
        """
        Get flight status optimized for free tier
        
        Args:
            flight_number: Flight number (e.g., 'AA100', 'DL1234')
            date: Date in YYYY-MM-DD format (defaults to today)
        
        Returns:
            Dict containing flight information or error
        """
        if not self.api_key:
            return {
                "error": "AviationStack API key not configured",
                "suggestion": "Add AVIATIONSTACK_API_KEY to your .env file",
                "error_type": "configuration"
            }
        
        # Clean up flight number
        flight_number = flight_number.upper().strip()
        
        # Extract airline code and flight number
        if len(flight_number) < 3:
            return {
                "error": f"Invalid flight number format: {flight_number}",
                "suggestion": "Use format like AA100, DL1234, BA101",
                "error_type": "validation"
            }
        
        airline_code = flight_number[:2]
        flight_num = flight_number[2:]
        
        # Free tier strategies - try different parameter combinations
        strategies = [
            # Strategy 1: Flight IATA (most common for free tier)
            {
                'flight_iata': flight_number,
                'limit': 5
            },
            # Strategy 2: Separate airline and flight number
            {
                'airline_iata': airline_code,
                'flight_number': flight_num,
                'limit': 5
            },
            # Strategy 3: Just airline search (broader)
            {
                'airline_iata': airline_code,
                'limit': 10
            }
        ]
        
        # Add date if provided (some free tiers don't support date filtering)
        if date:
            strategies[0]['flight_date'] = date
            strategies[1]['flight_date'] = date
        
        for i, params in enumerate(strategies):
            try:
                logger.info(f"Trying strategy {i+1} for flight {flight_number}")
                
                # Add rate limiting delay for free tier
                if i > 0:
                    await asyncio.sleep(self.free_tier_config["rate_limit_delay"])
                
                # Make API request in async context
                loop = asyncio.get_event_loop()
                response_data = await loop.run_in_executor(
                    None, self._make_request, 'flights', params
                )
                
                if 'error' in response_data:
                    error_type = response_data.get('error_type', 'unknown')
                    
                    # If it's a subscription/access issue, stop trying
                    if error_type in ['subscription_required', 'authentication']:
                        return response_data
                    
                    # For other errors, try next strategy
                    logger.warning(f"Strategy {i+1} failed: {response_data['error']}")
                    continue
                
                flights = response_data.get('data', [])
                
                if not flights:
                    logger.info(f"No flights returned by strategy {i+1}")
                    continue
                
                # Filter flights to match our specific flight number if we got airline results
                if params.get('airline_iata') and not params.get('flight_number'):
                    filtered_flights = []
                    for flight in flights:
                        flight_info = flight.get('flight', {})
                        if flight_info.get('number') == flight_num:
                            filtered_flights.append(flight)
                    flights = filtered_flights
                
                if not flights:
                    logger.info(f"No matching flights after filtering in strategy {i+1}")
                    continue
                
                # Parse flights
                parsed_flights = []
                for flight_data in flights[:3]:  # Limit to 3 results for WhatsApp
                    try:
                        flight_info = self._parse_flight_data(flight_data)
                        parsed_flights.append(flight_info)
                    except Exception as e:
                        logger.error(f"Error parsing flight data: {e}")
                        continue
                
                if parsed_flights:
                    return {
                        "success": True,
                        "flight_count": len(parsed_flights),
                        "flights": parsed_flights,
                        "query": {
                            "flight_number": flight_number,
                            "date": date or "today"
                        },
                        "source": "aviationstack_free_tier",
                        "strategy_used": i + 1
                    }
                
            except Exception as e:
                logger.error(f"Error in strategy {i+1}: {e}")
                continue
        
        # If all strategies failed
        return {
            "error": f"No flights found for {flight_number}",
            "suggestion": "Flight may not exist, or try a different date. Free tier has limited data access.",
            "query": flight_number,
            "strategies_tried": len(strategies)
        }
    
    async def search_flights(self, origin: str, destination: str, date: str = None) -> Dict[str, Any]:
        """
        Search flights by route (limited in free tier)
        
        Args:
            origin: Origin airport code (IATA)
            destination: Destination airport code (IATA)
            date: Date in YYYY-MM-DD format (defaults to today)
        
        Returns:
            Dict containing flight information or error
        """
        if not self.api_key:
            return {
                "error": "AviationStack API key not configured",
                "suggestion": "Add AVIATIONSTACK_API_KEY to your .env file"
            }
        
        # Clean up airport codes
        origin = origin.upper().strip()
        destination = destination.upper().strip()
        
        params = {
            'dep_iata': origin,
            'arr_iata': destination,
            'limit': 15
        }
        
        # Add date if provided
        if date:
            params['flight_date'] = date
        
        try:
            loop = asyncio.get_event_loop()
            response_data = await loop.run_in_executor(
                None, self._make_request, 'flights', params
            )
            
            if 'error' in response_data:
                return response_data
            
            flights = response_data.get('data', [])
            
            if not flights:
                return {
                    "error": f"No flights found from {origin} to {destination}",
                    "suggestion": "Try different airport codes or dates. Free tier has limited route data.",
                    "route": f"{origin} → {destination}"
                }
            
            # Parse flights
            parsed_flights = []
            for flight_data in flights[:5]:  # Limit to 5 results for WhatsApp
                try:
                    flight_info = self._parse_flight_data(flight_data)
                    parsed_flights.append(flight_info)
                except Exception as e:
                    logger.error(f"Error parsing flight data: {e}")
                    continue
            
            return {
                "success": True,
                "flight_count": len(parsed_flights),
                "flights": parsed_flights,
                "route": {
                    "origin": origin,
                    "destination": destination,
                    "date": date or "today"
                },
                "source": "aviationstack_free_tier"
            }
            
        except Exception as e:
            logger.error(f"Error in search_flights: {e}")
            return {"error": f"Failed to search flights: {str(e)}"}

# Global instance
_flight_api = None

def get_flight_api() -> AviationStackAPI:
    """Get the global AviationStack API instance"""
    global _flight_api
    if _flight_api is None:
        _flight_api = AviationStackAPI()
    return _flight_api