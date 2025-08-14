# app/business_tools.py

import yfinance as yf
import requests
from typing import Dict, Any, List
from datetime import datetime, timedelta
import json
import logging
import os

logger = logging.getLogger(__name__)

def web_search(query: str, num_results: int = 5) -> Dict[str, Any]:
    """Search the web for current information using Serper API"""
    try:
        serper_api_key = os.getenv("SERPER_API_KEY")
        if not serper_api_key:
            return {"error": "SERPER_API_KEY not configured"}
        
        # Use Serper API (serper.dev) instead of SerpAPI
        url = "https://google.serper.dev/search"
        
        payload = {
            "q": query,
            "num": num_results,
            "gl": "us",  # Country
            "hl": "en"   # Language
        }
        
        headers = {
            "X-API-KEY": serper_api_key,
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code != 200:
            return {"error": f"Search API error: HTTP {response.status_code} - {response.text}"}
        
        results = response.json()
        
        if "error" in results:
            return {"error": f"Search API error: {results['error']}"}
        
        # Extract useful information
        search_results = []
        
        # Process organic results
        if "organic" in results:
            for result in results["organic"][:num_results]:
                search_results.append({
                    "title": result.get("title", ""),
                    "link": result.get("link", ""),
                    "snippet": result.get("snippet", ""),
                    "date": result.get("date", "")
                })
        
        # Add answer box if available
        answer_box = results.get("answerBox", {})
        
        return {
            "query": query,
            "results": search_results,
            "answer_box": answer_box,
            "search_metadata": {
                "total_results": results.get("searchInformation", {}).get("totalResults", 0),
                "search_time": results.get("searchInformation", {}).get("searchTime", 0)
            }
        }
        
    except Exception as e:
        logger.error(f"Error in web search: {e}")
        return {"error": f"Web search failed: {str(e)}"}

def get_stock_data(symbol: str) -> Dict[str, Any]:
    """Get current stock price and basic financial data for a company"""
    try:
        stock = yf.Ticker(symbol)
        info = stock.info
        history = stock.history(period="5d")
        
        if history.empty:
            return {"error": f"No data available for symbol {symbol}"}
        
        current_price = history['Close'].iloc[-1]
        prev_close = history['Close'].iloc[-2] if len(history) > 1 else current_price
        price_change = current_price - prev_close
        price_change_percent = (price_change / prev_close) * 100 if prev_close != 0 else 0
        
        return {
            "symbol": symbol.upper(),
            "company_name": info.get('longName', symbol),
            "current_price": round(float(current_price), 2),
            "price_change": round(float(price_change), 2),
            "price_change_percent": round(price_change_percent, 2),
            "market_cap": info.get('marketCap', 'N/A'),
            "pe_ratio": info.get('trailingPE', 'N/A'),
            "sector": info.get('sector', 'N/A'),
            "industry": info.get('industry', 'N/A'),
            "employee_count": info.get('fullTimeEmployees', 'N/A'),
            "revenue": info.get('totalRevenue', 'N/A')
        }
    except Exception as e:
        logger.error(f"Error fetching stock data for {symbol}: {e}")
        return {"error": f"Could not fetch data for {symbol}: {str(e)}"}

def calculate_ai_roi(investment_amount: float, efficiency_gain_percent: float, 
                    cost_reduction_percent: float, timeframe_months: int) -> Dict[str, Any]:
    """Calculate potential ROI for AI implementation"""
    try:
        if investment_amount <= 0 or timeframe_months <= 0:
            return {"error": "Investment amount and timeframe must be positive"}
        
        # Calculate monthly benefits
        monthly_efficiency_savings = (investment_amount * efficiency_gain_percent / 100) / 12
        monthly_cost_reduction = (investment_amount * cost_reduction_percent / 100) / 12
        total_monthly_savings = monthly_efficiency_savings + monthly_cost_reduction
        
        # Calculate totals over timeframe
        total_savings = total_monthly_savings * timeframe_months
        net_benefit = total_savings - investment_amount
        roi_percent = (net_benefit / investment_amount) * 100
        
        # Calculate payback period
        payback_months = investment_amount / total_monthly_savings if total_monthly_savings > 0 else float('inf')
        
        return {
            "investment_amount": round(investment_amount, 2),
            "timeframe_months": timeframe_months,
            "efficiency_gain_percent": efficiency_gain_percent,
            "cost_reduction_percent": cost_reduction_percent,
            "monthly_savings": round(total_monthly_savings, 2),
            "total_savings": round(total_savings, 2),
            "net_benefit": round(net_benefit, 2),
            "roi_percent": round(roi_percent, 2),
            "payback_months": round(payback_months, 1) if payback_months != float('inf') else "Never",
            "break_even_date": (datetime.now() + timedelta(days=payback_months * 30)).strftime("%Y-%m-%d") if payback_months != float('inf') else "Never"
        }
    except Exception as e:
        logger.error(f"Error calculating AI ROI: {e}")
        return {"error": f"ROI calculation error: {str(e)}"}

def get_industry_insights(industry: str) -> Dict[str, Any]:
    """Get AI adoption insights for a specific industry"""
    
    industry_data = {
        "healthcare": {
            "ai_adoption_rate": "45%",
            "market_size": "$45B by 2026",
            "top_use_cases": [
                "Medical imaging and diagnostics",
                "Drug discovery and development", 
                "Patient monitoring and care",
                "Clinical decision support",
                "Administrative automation"
            ],
            "avg_implementation_cost": "$500K-$2M",
            "regulatory_considerations": [
                "HIPAA compliance required",
                "FDA approval for medical devices",
                "Patient data privacy laws",
                "Clinical trial regulations"
            ],
            "roi_timeline": "12-18 months",
            "key_challenges": [
                "Data privacy and security",
                "Regulatory compliance",
                "Integration with legacy systems",
                "Staff training and adoption"
            ],
            "success_metrics": [
                "Diagnostic accuracy improvement",
                "Patient outcome enhancement",
                "Cost per patient reduction",
                "Time to treatment reduction"
            ]
        },
        "finance": {
            "ai_adoption_rate": "67%",
            "market_size": "$26B by 2026",
            "top_use_cases": [
                "Fraud detection and prevention",
                "Algorithmic trading",
                "Credit scoring and risk assessment",
                "Customer service automation",
                "Regulatory compliance monitoring"
            ],
            "avg_implementation_cost": "$200K-$1M", 
            "regulatory_considerations": [
                "SOX compliance",
                "Basel III requirements",
                "GDPR and data protection",
                "Anti-money laundering (AML)"
            ],
            "roi_timeline": "6-12 months",
            "key_challenges": [
                "Model explainability",
                "Regulatory compliance",
                "Data quality and bias",
                "Real-time processing requirements"
            ],
            "success_metrics": [
                "Fraud detection rate",
                "False positive reduction",
                "Customer acquisition cost",
                "Processing time improvement"
            ]
        },
        "retail": {
            "ai_adoption_rate": "52%",
            "market_size": "$19B by 2026",
            "top_use_cases": [
                "Personalized recommendations",
                "Inventory optimization",
                "Dynamic pricing",
                "Customer service chatbots",
                "Supply chain optimization"
            ],
            "avg_implementation_cost": "$100K-$500K",
            "regulatory_considerations": [
                "GDPR compliance",
                "CCPA (California)",
                "Consumer privacy laws",
                "E-commerce regulations"
            ],
            "roi_timeline": "3-9 months",
            "key_challenges": [
                "Data integration across channels",
                "Customer privacy concerns",
                "Seasonal demand variations",
                "Omnichannel consistency"
            ],
            "success_metrics": [
                "Conversion rate improvement",
                "Average order value increase",
                "Customer lifetime value",
                "Inventory turnover rate"
            ]
        },
        "manufacturing": {
            "ai_adoption_rate": "38%",
            "market_size": "$16B by 2026",
            "top_use_cases": [
                "Predictive maintenance",
                "Quality control and inspection",
                "Supply chain optimization",
                "Production planning",
                "Equipment monitoring"
            ],
            "avg_implementation_cost": "$300K-$1.5M",
            "regulatory_considerations": [
                "ISO quality standards",
                "Safety regulations (OSHA)",
                "Environmental compliance",
                "Industry-specific standards"
            ],
            "roi_timeline": "9-15 months",
            "key_challenges": [
                "Legacy equipment integration",
                "Skilled workforce shortage",
                "Data standardization",
                "Production disruption during implementation"
            ],
            "success_metrics": [
                "Equipment uptime improvement",
                "Defect rate reduction",
                "Energy efficiency gains",
                "Production cost savings"
            ]
        },
        "technology": {
            "ai_adoption_rate": "78%",
            "market_size": "$35B by 2026",
            "top_use_cases": [
                "Code generation and review",
                "Automated testing",
                "DevOps optimization",
                "User experience personalization",
                "Security threat detection"
            ],
            "avg_implementation_cost": "$150K-$800K",
            "regulatory_considerations": [
                "Data privacy laws",
                "Intellectual property protection",
                "Security compliance",
                "Industry standards"
            ],
            "roi_timeline": "3-8 months",
            "key_challenges": [
                "Rapid technology evolution",
                "Integration complexity",
                "Talent competition",
                "Scalability requirements"
            ],
            "success_metrics": [
                "Development velocity",
                "Bug detection rate",
                "System performance",
                "User engagement"
            ]
        }
    }
    
    industry_key = industry.lower().strip()
    if industry_key in industry_data:
        return industry_data[industry_key]
    else:
        return {
            "message": f"Industry data for '{industry}' not available in our database.",
            "available_industries": list(industry_data.keys()),
            "recommendation": "Consider general AI adoption strategies or contact Visexa for custom industry analysis."
        }

def assess_ai_readiness(company_size: str, current_tech_stack: str, 
                       data_quality: str, budget_range: str, industry: str = "") -> Dict[str, Any]:
    """Assess a company's readiness for AI implementation"""
    
    try:
        # Scoring system (1-4 scale)
        size_scores = {
            "startup": 2, "small": 2, "medium": 3, "large": 4, "enterprise": 4
        }
        
        tech_scores = {
            "basic": 1, "low": 1, "moderate": 2, "medium": 2, 
            "good": 3, "high": 3, "advanced": 4, "excellent": 4
        }
        
        data_scores = {
            "poor": 1, "low": 1, "fair": 2, "medium": 2,
            "good": 3, "high": 3, "excellent": 4
        }
        
        budget_scores = {
            "<50k": 1, "50k-200k": 2, "200k-500k": 3, "500k-1m": 4, ">1m": 4
        }
        
        # Calculate scores
        size_score = size_scores.get(company_size.lower(), 2)
        tech_score = tech_scores.get(current_tech_stack.lower(), 2)
        data_score = data_scores.get(data_quality.lower(), 2)
        budget_score = budget_scores.get(budget_range.lower(), 2)
        
        # Calculate overall readiness score
        total_score = (size_score + tech_score + data_score + budget_score) / 4
        
        # Determine readiness level and recommendations
        if total_score >= 3.5:
            readiness_level = "High"
            readiness_description = "Ready for AI implementation"
            next_steps = [
                "Conduct detailed technical assessment",
                "Define specific AI use cases and priorities",
                "Begin vendor evaluation and selection",
                "Develop implementation roadmap and timeline",
                "Establish AI governance and ethics framework"
            ]
            timeline = "2-4 months to begin implementation"
            
        elif total_score >= 2.5:
            readiness_level = "Medium"
            readiness_description = "Some preparation needed before implementation"
            next_steps = [
                "Improve data infrastructure and quality",
                "Upskill technical team through training",
                "Start with pilot AI project",
                "Establish data governance policies",
                "Secure additional budget for infrastructure"
            ]
            timeline = "4-8 months preparation needed"
            
        else:
            readiness_level = "Low"
            readiness_description = "Significant preparation required"
            next_steps = [
                "Invest in foundational data infrastructure",
                "Hire or train AI/data science talent",
                "Focus on data collection and organization",
                "Establish basic analytics capabilities",
                "Develop digital transformation strategy"
            ]
            timeline = "8-12 months preparation needed"
        
        # Industry-specific adjustments
        industry_factor = 1.0
        if industry.lower() in ["healthcare", "finance"]:
            industry_factor = 0.8  # More complex due to regulations
        elif industry.lower() in ["technology", "retail"]:
            industry_factor = 1.2  # Generally easier to implement
        
        adjusted_score = min(4.0, total_score * industry_factor)
        
        return {
            "readiness_level": readiness_level,
            "readiness_description": readiness_description,
            "readiness_score": round(adjusted_score, 2),
            "max_score": 4.0,
            "component_scores": {
                "company_size": size_score,
                "technology_stack": tech_score,
                "data_quality": data_score,
                "budget": budget_score
            },
            "next_steps": next_steps,
            "estimated_timeline": timeline,
            "recommendations": {
                "priority_areas": _get_priority_areas(size_score, tech_score, data_score, budget_score),
                "quick_wins": _get_quick_wins(industry),
                "investment_priorities": _get_investment_priorities(tech_score, data_score, budget_score)
            }
        }
        
    except Exception as e:
        logger.error(f"Error in AI readiness assessment: {e}")
        return {"error": f"Assessment error: {str(e)}"}

def _get_priority_areas(size_score: int, tech_score: int, data_score: int, budget_score: int) -> List[str]:
    """Identify priority areas for improvement"""
    priorities = []
    
    if data_score < 2:
        priorities.append("Data infrastructure and quality improvement")
    if tech_score < 2:
        priorities.append("Technology stack modernization")
    if budget_score < 2:
        priorities.append("Secure additional AI implementation budget")
    if size_score < 3:
        priorities.append("Build AI-capable team and processes")
    
    if not priorities:
        priorities.append("Define specific AI use cases and success metrics")
    
    return priorities

def _get_quick_wins(industry: str) -> List[str]:
    """Get industry-specific quick wins"""
    quick_wins = {
        "retail": [
            "Implement basic recommendation engine",
            "Automate customer service FAQs",
            "Optimize email marketing with AI"
        ],
        "finance": [
            "Deploy fraud detection rules",
            "Automate document processing",
            "Implement chatbot for customer queries"
        ],
        "healthcare": [
            "Automate appointment scheduling",
            "Implement basic patient triage",
            "Optimize staff scheduling"
        ],
        "manufacturing": [
            "Monitor equipment performance",
            "Automate quality inspections",
            "Optimize inventory levels"
        ]
    }
    
    return quick_wins.get(industry.lower(), [
        "Automate repetitive tasks",
        "Implement basic analytics dashboards",
        "Deploy chatbot for customer support"
    ])

def _get_investment_priorities(tech_score: int, data_score: int, budget_score: int) -> List[str]:
    """Get investment priorities based on current capabilities"""
    priorities = []
    
    if data_score < tech_score:
        priorities.append("Data infrastructure and storage solutions")
        priorities.append("Data quality and governance tools")
    
    if tech_score < 3:
        priorities.append("Cloud infrastructure and computing resources")
        priorities.append("AI/ML development platforms")
    
    if budget_score >= 3:
        priorities.append("Advanced AI tools and enterprise solutions")
        priorities.append("Specialized AI talent acquisition")
    else:
        priorities.append("Cost-effective AI tools and platforms")
        priorities.append("Team training and skill development")
    
    return priorities