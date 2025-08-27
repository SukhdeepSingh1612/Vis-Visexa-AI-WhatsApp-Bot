# app/knowledge_base.py - Complete vector-powered knowledge base implementation - THRESHOLD FIX

from typing import List, Dict, Optional, Any
import logging
from datetime import datetime

from app.vector_store import get_vector_store, RetrievedChunk
from app.kb_ingestion import get_ingestion_service

logger = logging.getLogger(__name__)

class VisexaKnowledgeBase:
    """
    Vector-powered knowledge base that replaces hardcoded documents with PDF ingestion
    
    Maintains backward compatibility with the original interface while
    providing semantic search capabilities powered by ChromaDB and OpenAI embeddings
    """
    
    def __init__(self):
        """Initialize vector-powered knowledge base"""
        try:
            self.vector_store = get_vector_store()
            self.ingestion_service = get_ingestion_service()
            
            # Configuration from environment - FIXED: Use vector store's threshold
            self.max_results = 5
            # CRITICAL FIX: Use the vector store's similarity threshold instead of hardcoding
            self.similarity_threshold = self.vector_store.similarity_threshold
            self.max_context_length = 2000
            
            logger.info(f"Vector-powered knowledge base initialized successfully with threshold {self.similarity_threshold}")
            
        except Exception as e:
            logger.error(f"Error initializing knowledge base: {e}")
            raise
    
    def search(self, query: str, n_results: int = 3, filter_metadata: Dict = None) -> List[str]:
        """
        Search knowledge base using semantic similarity
        
        Args:
            query: Search query
            n_results: Number of results to return
            filter_metadata: Not used in vector implementation (kept for compatibility)
        
        Returns:
            List of relevant text chunks
        """
        try:
            if not query.strip():
                return []
            
            # FIXED: Use instance threshold instead of hardcoded value
            chunks = self.vector_store.similarity_search(
                query=query,
                top_k=n_results,
                min_score=self.similarity_threshold  # Use instance threshold
            )
            
            # Extract just the text content for backward compatibility
            results = [chunk.content for chunk in chunks]
            
            logger.debug(f"Vector search for '{query}' returned {len(results)} results with threshold {self.similarity_threshold}")
            return results
            
        except Exception as e:
            logger.error(f"Error in vector search: {e}")
            return self._fallback_search(query, n_results)
    
    def search_with_metadata(self, query: str, n_results: int = 3) -> List[Dict]:
        """
        Search and return documents with their metadata and citations
        
        Args:
            query: Search query
            n_results: Number of results to return
        
        Returns:
            List of dictionaries with document content, metadata, and citations
        """
        try:
            if not query.strip():
                return []
            
            # FIXED: Use instance threshold
            chunks = self.vector_store.similarity_search(
                query=query,
                top_k=n_results,
                min_score=self.similarity_threshold  # Use instance threshold
            )
            
            # Format results with metadata
            results = []
            for chunk in chunks:
                result = {
                    'document': chunk.content,
                    'metadata': {
                        'source_file': chunk.metadata.source_file,
                        'page_start': chunk.metadata.page_start,
                        'page_end': chunk.metadata.page_end,
                        'chunk_index': chunk.metadata.chunk_index,
                        'timestamp': chunk.metadata.timestamp,
                        'file_hash': chunk.metadata.file_hash
                    },
                    'similarity_score': chunk.similarity_score,
                    'citation': chunk.get_citation()
                }
                results.append(result)
            
            logger.debug(f"Vector search with metadata for '{query}' returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Error in vector search with metadata: {e}")
            return []
    
    def search_for_context(self, query: str, max_tokens: int = None) -> Dict[str, Any]:
        """
        Search and format results for LLM context injection
        
        Args:
            query: Search query
            max_tokens: Maximum token budget for context
        
        Returns:
            Dictionary with formatted context and metadata
        """
        try:
            if max_tokens is None:
                max_tokens = self.max_context_length
            
            logger.info(f"DEBUG CONTEXT: Searching with threshold {self.similarity_threshold} for query: '{query[:50]}...'")
            
            # CRITICAL FIX: Use instance threshold instead of hardcoded value
            chunks = self.vector_store.similarity_search(
                query=query,
                top_k=self.max_results * 2,
                min_score=self.similarity_threshold  # FIXED: Use instance threshold, not hardcoded 0.7
            )
            
            logger.info(f"DEBUG CONTEXT: Retrieved {len(chunks)} chunks with threshold {self.similarity_threshold}")
            
            if not chunks:
                logger.info(f"DEBUG CONTEXT: No chunks found for query with threshold {self.similarity_threshold}")
                return {
                    'context': '',
                    'chunks_used': 0,
                    'sources': [],
                    'has_relevant_info': False,
                    'threshold_used': self.similarity_threshold
                }
            
            # Build context within token budget
            context_parts = []
            sources = set()
            total_length = 0
            chunks_used = 0
            
            for chunk in chunks:
                chunk_text = chunk.content.strip()
                
                # Estimate token count (rough approximation: 1 token ≈ 4 characters)
                estimated_tokens = len(chunk_text) // 4
                
                if total_length + estimated_tokens > max_tokens:
                    break
                
                # Add chunk with citation
                citation = chunk.get_citation()
                formatted_chunk = f"• {chunk_text} {citation}"
                
                context_parts.append(formatted_chunk)
                sources.add(chunk.get_citation())
                total_length += estimated_tokens
                chunks_used += 1
                
                logger.info(f"DEBUG CONTEXT: Added chunk {chunks_used} with score {chunk.similarity_score:.3f}")
            
            # Format final context
            context = "\n\n".join(context_parts) if context_parts else ""
            
            logger.info(f"DEBUG CONTEXT: Final context has {chunks_used} chunks, {len(context)} chars")
            
            return {
                'context': context,
                'chunks_used': chunks_used,
                'sources': list(sources),
                'has_relevant_info': len(context_parts) > 0,
                'estimated_tokens': total_length,
                'threshold_used': self.similarity_threshold
            }
            
        except Exception as e:
            logger.error(f"Error building context for '{query}': {e}")
            return {
                'context': '',
                'chunks_used': 0,
                'sources': [],
                'has_relevant_info': False,
                'error': str(e),
                'threshold_used': self.similarity_threshold
            }
    
    def update_similarity_threshold(self, new_threshold: float) -> bool:
        """Update similarity threshold for this knowledge base instance"""
        try:
            old_threshold = self.similarity_threshold
            self.similarity_threshold = float(new_threshold)
            # Also update the vector store's threshold
            self.vector_store.update_similarity_threshold(new_threshold)
            
            logger.info(f"Updated knowledge base similarity threshold from {old_threshold} to {self.similarity_threshold}")
            return True
        except Exception as e:
            logger.error(f"Error updating similarity threshold: {e}")
            return False
    
    def _fallback_search(self, query: str, n_results: int) -> List[str]:
        """
        Fallback search when vector search fails
        Returns minimal Visexa information
        """
        fallback_info = [
            "Visexa is an AI-powered business solutions platform that helps companies automate processes and accelerate growth.",
            "Visexa offers three pricing plans: Starter ($89/month), Professional ($269/month), and Enterprise ($899/month).",
            "For more detailed information, please upload Visexa documentation PDFs to the knowledge base."
        ]
        
        # Simple keyword matching as fallback
        query_lower = query.lower()
        relevant_info = []
        
        for info in fallback_info:
            if any(word in info.lower() for word in query_lower.split()):
                relevant_info.append(info)
        
        return relevant_info[:n_results] if relevant_info else fallback_info[:n_results]
    
    def add_documents(self, documents: List[str], metadata: List[Dict] = None, source: str = "manual"):
        """
        Add documents to knowledge base (kept for compatibility)
        
        Note: In the vector implementation, documents should be added via PDF ingestion.
        This method logs a warning and suggests using PDF ingestion instead.
        """
        logger.warning(
            "add_documents() called on vector-powered knowledge base. "
            "Consider using PDF ingestion instead for better search capabilities."
        )
        
        # Could implement by creating temporary text files and ingesting them
        # For now, just log the attempt
        logger.info(f"Attempted to add {len(documents)} documents manually")
    
    def get_collection_info(self) -> Dict:
        """Get information about the knowledge base"""
        try:
            # Get vector store info
            vector_info = self.vector_store.get_collection_info()
            
            # Get ingestion status
            ingestion_status = self.ingestion_service.get_ingestion_status()
            
            return {
                "document_count": vector_info.get('total_chunks', 0),
                "collection_name": vector_info.get('collection_name', 'unknown'),
                "status": "active",
                "source_files": vector_info.get('source_files', []),
                "embedding_model": vector_info.get('embedding_model', 'unknown'),
                "similarity_threshold": self.similarity_threshold,  # Use instance threshold
                "vector_store_threshold": vector_info.get('similarity_threshold', 'unknown'),
                "pdf_files_available": ingestion_status.get('pdf_files_found', 0),
                "knowledge_folder": ingestion_status.get('knowledge_folder', 'unknown'),
                "last_updated": datetime.now().isoformat(),
                "type": "vector_powered"
            }
            
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {
                "error": str(e),
                "document_count": 0,
                "collection_name": "error",
                "status": "error",
                "type": "vector_powered",
                "similarity_threshold": self.similarity_threshold
            }
    
    def initialize_with_core_knowledge(self):
        """
        Initialize with core knowledge (replaced by PDF ingestion)
        
        This method now triggers PDF ingestion instead of loading hardcoded documents.
        """
        logger.info("initialize_with_core_knowledge() called - triggering PDF ingestion")
        
        try:
            # Check if we have any PDFs to ingest
            status = self.ingestion_service.get_ingestion_status()
            pdf_count = status.get('pdf_files_found', 0)
            
            if pdf_count == 0:
                logger.warning(
                    "No PDF files found in knowledge folder. "
                    "Please add Visexa documentation PDFs to enable knowledge base."
                )
                return
            
            # Check if we already have documents in the vector store
            collection_info = self.vector_store.get_collection_info()
            existing_chunks = collection_info.get('total_chunks', 0)
            
            if existing_chunks == 0:
                logger.info(f"Found {pdf_count} PDF files. Starting ingestion...")
                result = self.ingestion_service.ingest_folder(force_rebuild=False)
                
                if result.get('success'):
                    logger.info(
                        f"Successfully ingested {result.get('processed_files', 0)} files "
                        f"with {result.get('total_chunks', 0)} chunks"
                    )
                else:
                    logger.error(f"Ingestion failed: {result.get('errors', [])}")
            else:
                logger.info(f"Knowledge base already contains {existing_chunks} chunks")
                
        except Exception as e:
            logger.error(f"Error in initialize_with_core_knowledge: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on knowledge base components"""
        try:
            # Check vector store health
            vector_health = self.vector_store.health_check()
            
            # Check ingestion service
            ingestion_status = self.ingestion_service.get_ingestion_status()
            
            # Overall health assessment
            is_healthy = (
                vector_health.get('status') == 'healthy' and
                ingestion_status.get('pdf_files_found', 0) > 0
            )
            
            return {
                'status': 'healthy' if is_healthy else 'degraded',
                'vector_store': vector_health,
                'ingestion_service': ingestion_status,
                'similarity_threshold': self.similarity_threshold,
                'recommendations': self._get_health_recommendations(vector_health, ingestion_status)
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'similarity_threshold': self.similarity_threshold,
                'recommendations': ['Check system logs', 'Restart knowledge base service']
            }
    
    def _get_health_recommendations(self, vector_health: Dict, ingestion_status: Dict) -> List[str]:
        """Generate health recommendations based on current status"""
        recommendations = []
        
        # Check if vector store is healthy
        if vector_health.get('status') != 'healthy':
            recommendations.append('Vector store is unhealthy - check ChromaDB connection')
        
        # Check if we have PDF files
        pdf_count = ingestion_status.get('pdf_files_found', 0)
        if pdf_count == 0:
            recommendations.append('No PDF files found - add Visexa documentation to knowledge_base/ folder')
        
        # Check if we have chunks
        total_chunks = vector_health.get('total_chunks', 0)
        if total_chunks == 0 and pdf_count > 0:
            recommendations.append('PDFs found but no chunks indexed - run ingestion process')
        
        # Check embedding service
        if not vector_health.get('embedding_ok', False):
            recommendations.append('Embedding service unavailable - check OpenAI API key')
        
        # Check threshold configuration
        vector_threshold = vector_health.get('similarity_threshold')
        if vector_threshold != self.similarity_threshold:
            recommendations.append(f'Threshold mismatch: KB={self.similarity_threshold}, VS={vector_threshold}')
        
        if not recommendations:
            recommendations.append('Knowledge base is healthy and ready')
        
        return recommendations

# Global knowledge base instance
_knowledge_base = None

def get_knowledge_base() -> VisexaKnowledgeBase:
    """Get the global knowledge base instance"""
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = VisexaKnowledgeBase()
    return _knowledge_base

# Convenience functions (updated to use vector search)
def search_knowledge(query: str, n_results: int = 3) -> List[str]:
    """Search the knowledge base using vector similarity"""
    kb = get_knowledge_base()
    return kb.search(query, n_results)

def search_knowledge_with_context(query: str, max_tokens: int = 2000) -> Dict[str, Any]:
    """Search knowledge base and format for LLM context"""
    kb = get_knowledge_base()
    return kb.search_for_context(query, max_tokens)

def add_knowledge(documents: List[str], metadata: List[Dict] = None, source: str = "manual"):
    """Add documents to the knowledge base (deprecated - use PDF ingestion)"""
    kb = get_knowledge_base()
    return kb.add_documents(documents, metadata, source)

def get_knowledge_base_status() -> Dict[str, Any]:
    """Get comprehensive knowledge base status"""
    kb = get_knowledge_base()
    return kb.health_check()

def update_knowledge_base_threshold(new_threshold: float) -> bool:
    """Update the knowledge base similarity threshold"""
    kb = get_knowledge_base()
    return kb.update_similarity_threshold(new_threshold)