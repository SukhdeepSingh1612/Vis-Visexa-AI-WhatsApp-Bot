from typing import List, Dict, Optional
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class VisexaKnowledgeBase:
    def __init__(self, persist_directory: str = "./chroma_data"):
        """Initialize simple knowledge base without ML dependencies"""
        try:
            # Simple in-memory storage for now
            self.documents = []
            self.metadata = []
            logger.info("Simple knowledge base initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing knowledge base: {e}")
            raise
    
    def add_documents(self, documents: List[str], metadata: List[Dict] = None, source: str = "manual"):
        """Add documents to the simple knowledge base"""
        try:
            if not documents:
                return
            
            # Prepare metadata
            if metadata is None:
                metadata = []
            
            # Ensure metadata list matches documents length
            while len(metadata) < len(documents):
                metadata.append({
                    "source": source,
                    "added_date": datetime.now().isoformat(),
                    "category": "general"
                })
            
            # Add to simple storage
            for i, doc in enumerate(documents):
                self.documents.append(doc)
                self.metadata.append(metadata[i] if i < len(metadata) else metadata[-1])
            
            logger.info(f"Added {len(documents)} documents to knowledge base")
            
        except Exception as e:
            logger.error(f"Error adding documents to knowledge base: {e}")
            raise
    
    def search(self, query: str, n_results: int = 3, filter_metadata: Dict = None) -> List[str]:
        """Simple keyword-based search"""
        try:
            if not query.strip():
                return []
            
            # Simple keyword matching
            query_lower = query.lower()
            results = []
            
            for i, doc in enumerate(self.documents):
                if any(word in doc.lower() for word in query_lower.split()):
                    results.append(doc)
                    if len(results) >= n_results:
                        break
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def search_with_metadata(self, query: str, n_results: int = 3) -> List[Dict]:
        """Search and return documents with their metadata"""
        try:
            if not query.strip():
                return []
            
            query_lower = query.lower()
            results = []
            
            for i, doc in enumerate(self.documents):
                if any(word in doc.lower() for word in query_lower.split()):
                    result = {
                        'document': doc,
                        'metadata': self.metadata[i] if i < len(self.metadata) else {},
                        'similarity_score': 0.8  # Fixed score for simple search
                    }
                    results.append(result)
                    if len(results) >= n_results:
                        break
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching knowledge base with metadata: {e}")
            return []
    
    def get_collection_info(self) -> Dict:
        """Get information about the knowledge base collection"""
        try:
            return {
                "document_count": len(self.documents),
                "collection_name": "simple_knowledge_base",
                "status": "active"
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {"error": str(e)}
    
    def initialize_with_core_knowledge(self):
        """Initialize the knowledge base with core Visexa knowledge"""
        core_documents = [
            # Visexa Company Information
            "Visexa is an AI-powered business solutions platform designed to help companies automate processes, gain insights, and accelerate growth using enterprise-grade artificial intelligence. Mission: To make artificial intelligence accessible, ethical, and transformative for businesses worldwide.",
            
            "Visexa was founded by Sukhdeep Singh, former ML researcher at University of British Columbia. The company tagline is 'Transform Your Business with AI'.",
            
            "Visexa core offerings include automation of business processes, advanced analytics, custom AI model training, and enterprise-grade security for businesses worldwide.",
            
            "Visexa offers three pricing plans: Starter ($89/month) with 1,000 API calls and 2 AI models, Professional ($269/month, most popular) with 10,000 API calls and 5 AI models plus custom training, and Enterprise ($899/month) with unlimited calls and all features.",
            
            "Visexa key features include Neural Processing with advanced AI algorithms, Lightning Fast processing of millions of data points, Enterprise Security with bank-level encryption, Smart Integration with existing systems, Global Scale cloud infrastructure, and AI Optimization through continuous machine learning.",
            
            "Visexa tools include Start AI Chat, Sentiment Analysis, Data Visualization, Upload Data processing, Document Q&A, Image Analysis, Text Summarization, Code Assistant, and Translation services.",
            
            "Visexa has global offices in Noida (Pinnacle Tower 142, UP 201301, India), Chandigarh (Sector 17-C, 160017, India), and Vancouver (Dunbar, BC V6T 1K2, Canada).",
            
            "Visexa customer testimonials include Sarah Chen (TechFlow Inc): 'ROI was visible within the first month', Michael Rodriguez (ServicePro): 'Most intuitive AI solution', Emily Watson (InnovateLab): 'Efficiency increased by 300%', and David Kim (DataCorp): 'The future of business intelligence'.",
            
            "Visexa Starter plan costs $89/month and includes up to 1,000 API calls per month, 2 AI models, basic analytics, email support, but no custom model training, priority support, or advanced analytics.",
            
            "Visexa Professional plan costs $269/month (most popular) and includes up to 10,000 API calls per month, 5 AI models, advanced analytics, priority support, custom model training, but no 24/7 phone support or custom integrations.",
            
            "Visexa Enterprise plan costs $899/month and includes unlimited API calls, all AI models, enterprise analytics, 24/7 dedicated support, and custom integrations for large organizations.",
            
            "Visexa provides enterprise-grade security with bank-level encryption and security protocols, smart integration that connects seamlessly with existing systems and workflows, and global scale cloud infrastructure that scales automatically.",
            
            # AI Implementation Strategy
            "AI adoption typically increases operational efficiency by 15-40% in the first year of implementation. Success depends on proper data infrastructure, skilled workforce, and executive commitment.",
            
            "Companies with strong data infrastructure see 3x faster AI implementation compared to those without. Data quality and accessibility are critical success factors.",
            
            "The average ROI for AI projects is 5-15% in year one, increasing to 20-35% by year three. Manufacturing and finance see highest returns, while healthcare has longer payback periods due to regulatory requirements.",
            
            # Industry-Specific Knowledge
            "Healthcare AI implementations require HIPAA compliance and FDA approval for patient-facing applications. Focus areas include medical imaging, drug discovery, and clinical decision support.",
            
            "Financial services AI must comply with regulations including SOX, Basel III, and anti-money laundering requirements. Primary use cases are fraud detection, algorithmic trading, and credit scoring.",
            
            "Retail AI implementations typically focus on personalization engines, inventory optimization, and customer service automation. Average implementation cost ranges from $100K-$500K.",
            
            "Manufacturing AI use cases include predictive maintenance, quality control, and supply chain optimization. ROI timeline is typically 9-15 months with investment range of $300K-$1.5M.",
            
            # Implementation Best Practices
            "Small to medium businesses should start with pilot AI projects to demonstrate value before scaling. Focus on high-impact, low-risk use cases first.",
            
            "Change management is critical for AI adoption success, with 70% of failures attributed to poor organizational readiness rather than technical issues.",
            
            "Cloud infrastructure is essential for scalable AI implementations. AWS, Azure, and GCP are primary platforms, with costs ranging from $50K-$200K annually for mid-size companies.",
            
            # Business Transformation
            "Digital transformation with AI requires cultural change, process optimization, and technology integration. Companies should expect 12-24 month transformation timelines.",
            
            "AI talent shortage affects 80% of companies. Consider partnerships, training programs, and managed AI services as alternatives to hiring full-time AI specialists.",
            
            # Visexa Services
            "Visexa specializes in business transformation through AI adoption. Services include readiness assessments, implementation roadmaps, custom AI model training, and ongoing optimization support.",
            
            "Visexa's AI readiness assessment evaluates data maturity, technical infrastructure, organizational capacity, and budget allocation to create customized implementation strategies.",
            
            "Visexa's typical client engagement spans 6-18 months, from initial assessment through pilot implementation and scaling. Focus is on measurable business outcomes and ROI achievement.",
            
            "Visexa provides enterprise-grade security with bank-level encryption, smart integration with existing systems, and global scale cloud infrastructure that automatically scales.",
            
            # Additional Visexa Details
            "Visexa Neural Processing uses advanced AI algorithms that learn and adapt to business needs, providing intelligent automation and insights for enterprise customers.",
            
            "Visexa Lightning Fast processing can handle millions of data points in seconds, enabling real-time analytics and decision-making for time-critical business operations.",
            
            "Visexa Smart Integration connects seamlessly with existing business systems and workflows, reducing implementation time and ensuring smooth adoption across organizations.",
            
            "Visexa AI Optimization improves performance through continuous machine learning insights, automatically enhancing system efficiency and business outcomes over time."
        ]
        
        # Metadata for core documents
        metadata = []
        categories = [
            "Visexa_overview", "Visexa_founder", "Visexa_services", "Visexa_pricing",  # Visexa info
            "Visexa_features", "Visexa_tools", "Visexa_locations", "Visexa_testimonials",  # Visexa details
            "Visexa_starter", "Visexa_professional", "Visexa_enterprise", "Visexa_security",  # Visexa plans
            "ai_strategy", "ai_strategy", "roi_analysis",  # AI strategy
            "healthcare", "finance", "retail", "manufacturing",  # Industry specific
            "implementation", "change_management", "infrastructure",  # Best practices
            "transformation", "talent",  # Business transformation
            "Visexa_services", "Visexa_assessment", "Visexa_engagement", "Visexa_technical",  # Visexa specific
            "Visexa_neural", "Visexa_speed", "Visexa_integration", "Visexa_optimization"  # Visexa features
        ]
        
        for i, category in enumerate(categories):
            metadata.append({
                "source": "Visexa_core_knowledge",
                "category": category,
                "added_date": datetime.now().isoformat(),
                "importance": "high"
            })
        
        self.add_documents(core_documents, metadata, "Visexa_core")
        logger.info("Knowledge base initialized with comprehensive Visexa knowledge")

# Global knowledge base instance
_knowledge_base = None

def get_knowledge_base() -> VisexaKnowledgeBase:
    """Get the global knowledge base instance"""
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = VisexaKnowledgeBase()
    return _knowledge_base

# Convenience functions
def search_knowledge(query: str, n_results: int = 3) -> List[str]:
    """Search the knowledge base"""
    kb = get_knowledge_base()
    return kb.search(query, n_results)

def add_knowledge(documents: List[str], metadata: List[Dict] = None, source: str = "manual"):
    """Add documents to the knowledge base"""
    kb = get_knowledge_base()
    return kb.add_documents(documents, metadata, source)