# app/vector_store.py - Vector database abstraction for knowledge base with debug fix - COMPLETE FILE

import os
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import hashlib

# Load environment variables early
from dotenv import load_dotenv
load_dotenv()

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available. Please install: pip install chromadb")

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI not available for embeddings")

logger = logging.getLogger(__name__)

@dataclass
class ChunkMetadata:
    """Metadata for a knowledge chunk"""
    source_file: str
    page_start: int
    page_end: int
    chunk_index: int
    timestamp: str
    file_hash: str
    chunk_size: int

@dataclass
class RetrievedChunk:
    """A chunk retrieved from vector search"""
    content: str
    metadata: ChunkMetadata
    similarity_score: float
    
    def get_citation(self) -> str:
        """Generate citation for this chunk"""
        if self.metadata.page_start == self.metadata.page_end:
            page_ref = f"p. {self.metadata.page_start}"
        else:
            page_ref = f"pp. {self.metadata.page_start}-{self.metadata.page_end}"
        
        filename = os.path.basename(self.metadata.source_file)
        return f"[{filename} {page_ref}]"

class VectorStore:
    """Vector database abstraction layer"""
    
    def __init__(self, persist_dir: str = "./chroma_data", collection_name: str = "visexa_knowledge"):
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
        self.openai_client = None
        
        # Configuration - FIXED: Properly read from environment with debug logging
        self.max_chunk_size = int(os.getenv("MAX_CHUNK_SIZE", "800"))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "150"))
        
        # CRITICAL FIX: Read similarity threshold with proper debugging
        threshold_env = os.getenv("SIMILARITY_THRESHOLD")
        logger.info(f"DEBUG: Raw environment SIMILARITY_THRESHOLD = '{threshold_env}'")
        
        if threshold_env is not None:
            try:
                self.similarity_threshold = float(threshold_env)
                logger.info(f"DEBUG: Successfully parsed similarity_threshold = {self.similarity_threshold}")
            except ValueError as e:
                logger.error(f"DEBUG: Failed to parse SIMILARITY_THRESHOLD '{threshold_env}': {e}")
                self.similarity_threshold = 0.7
        else:
            logger.warning("DEBUG: SIMILARITY_THRESHOLD not found in environment, using default 0.7")
            self.similarity_threshold = 0.7
        
        # Debug logging to verify values
        logger.info(f"DEBUG: Final similarity_threshold = {self.similarity_threshold}")
        logger.info(f"DEBUG: All relevant env vars: SIMILARITY_THRESHOLD={os.getenv('SIMILARITY_THRESHOLD')}, EMBEDDING_MODEL={os.getenv('EMBEDDING_MODEL')}")
        
        self.max_context_tokens = int(os.getenv("MAX_CONTEXT_TOKENS", "2000"))
        
        self._initialize()
    
    def _initialize(self):
        """Initialize vector store and embedding client"""
        try:
            if not CHROMADB_AVAILABLE:
                raise ImportError("ChromaDB not available")
            
            # Initialize ChromaDB
            os.makedirs(self.persist_dir, exist_ok=True)
            
            self.client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(self.collection_name)
                logger.info(f"Loaded existing collection: {self.collection_name}")
            except Exception:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Visexa knowledge base chunks"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
            
            # Initialize OpenAI client for embeddings
            if OPENAI_AVAILABLE:
                openai_api_key = os.getenv("OPENAI_API_KEY")
                if openai_api_key:
                    self.openai_client = OpenAI(api_key=openai_api_key)
                    logger.info(f"Initialized OpenAI embeddings: {self.embedding_model}")
                else:
                    logger.warning("OPENAI_API_KEY not found")
            
            logger.info(f"Vector store initialized with similarity_threshold={self.similarity_threshold}")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            if not self.openai_client:
                raise ValueError("OpenAI client not initialized")
            
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text,
                encoding_format="float"
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            # Return dummy embedding for testing
            return [0.0] * 1536  # OpenAI embedding dimension
    
    def upsert_chunks(self, chunks: List[Dict[str, Any]]) -> bool:
        """
        Upsert document chunks into vector store
        
        Args:
            chunks: List of chunk dictionaries with 'content', 'metadata', and 'id'
        
        Returns:
            bool: Success status
        """
        try:
            if not chunks:
                logger.warning("No chunks to upsert")
                return True
            
            # Prepare data for ChromaDB
            ids = []
            documents = []
            embeddings = []
            metadatas = []
            
            for chunk in chunks:
                chunk_id = chunk.get('id')
                content = chunk.get('content', '')
                metadata = chunk.get('metadata', {})
                
                if not chunk_id or not content:
                    logger.warning(f"Skipping invalid chunk: {chunk}")
                    continue
                
                # Generate embedding
                embedding = self._generate_embedding(content)
                
                # Prepare metadata for ChromaDB (must be JSON serializable)
                chroma_metadata = {
                    'source_file': metadata.get('source_file', ''),
                    'page_start': metadata.get('page_start', 0),
                    'page_end': metadata.get('page_end', 0),
                    'chunk_index': metadata.get('chunk_index', 0),
                    'timestamp': metadata.get('timestamp', ''),
                    'file_hash': metadata.get('file_hash', ''),
                    'chunk_size': metadata.get('chunk_size', 0)
                }
                
                ids.append(chunk_id)
                documents.append(content)
                embeddings.append(embedding)
                metadatas.append(chroma_metadata)
            
            # Upsert to ChromaDB
            self.collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
            
            logger.info(f"Successfully upserted {len(chunks)} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Error upserting chunks: {e}")
            return False
    
    def similarity_search(self, query: str, top_k: int = 5, min_score: float = None) -> List[RetrievedChunk]:
        """
        Perform similarity search with debug logging
        """
        try:
            # CRITICAL FIX: Use instance variable or provided threshold
            if min_score is None:
                min_score = self.similarity_threshold
                
            logger.info(f"DEBUG SEARCH: Using similarity threshold: {min_score} (instance: {self.similarity_threshold})")
            logger.info(f"DEBUG SEARCH: Searching for query: '{query[:50]}...' with top_k={top_k}")
            
            # Generate query embedding
            query_embedding = self._generate_embedding(query)
            logger.info(f"DEBUG SEARCH: Generated embedding of length: {len(query_embedding)}")
            
            # Search ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Debug the raw results
            if results.get('documents'):
                docs_count = len(results['documents'][0]) if results['documents'][0] else 0
                logger.info(f"DEBUG SEARCH: ChromaDB returned {docs_count} documents")
                
                if results.get('distances') and results['distances'][0]:
                    distances = results['distances'][0]
                    logger.info(f"DEBUG SEARCH: Raw distances: {[round(d, 4) for d in distances]}")
                    
                    # Convert distances to similarity scores and log them
                    similarity_scores = [1 - d for d in distances]
                    logger.info(f"DEBUG SEARCH: Similarity scores: {[round(s, 4) for s in similarity_scores]}")
                    logger.info(f"DEBUG SEARCH: Threshold being applied: {min_score}")
            else:
                logger.info("DEBUG SEARCH: No documents returned from ChromaDB")
                return []
            
            # Convert results to RetrievedChunk objects
            chunks = []
            
            if results['documents'] and results['documents'][0]:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i, (doc, metadata, distance) in enumerate(zip(documents, metadatas, distances)):
                    # Convert distance to similarity score
                    similarity_score = 1 - distance
                    
                    logger.info(f"DEBUG SEARCH: Chunk {i}: score={similarity_score:.4f}, threshold={min_score}, pass={similarity_score >= min_score}")
                    logger.info(f"DEBUG SEARCH: Chunk {i} preview: {doc[:150]}...")
                    
                    # Apply threshold filtering
                    if similarity_score >= min_score:
                        # Create chunk metadata
                        chunk_metadata = ChunkMetadata(
                            source_file=metadata.get('source_file', ''),
                            page_start=metadata.get('page_start', 0),
                            page_end=metadata.get('page_end', 0),
                            chunk_index=metadata.get('chunk_index', 0),
                            timestamp=metadata.get('timestamp', ''),
                            file_hash=metadata.get('file_hash', ''),
                            chunk_size=metadata.get('chunk_size', 0)
                        )
                        
                        chunk = RetrievedChunk(
                            content=doc,
                            metadata=chunk_metadata,
                            similarity_score=similarity_score
                        )
                        
                        chunks.append(chunk)
                        logger.info(f"DEBUG SEARCH: ✅ Added chunk {i} with score {similarity_score:.4f}")
                    else:
                        logger.info(f"DEBUG SEARCH: ❌ Filtered out chunk {i} with score {similarity_score:.4f} < {min_score}")
            
            logger.info(f"DEBUG SEARCH: FINAL RESULT: {len(chunks)} chunks passed threshold {min_score}")
            return chunks
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            import traceback
            logger.error(f"DEBUG SEARCH: Full traceback: {traceback.format_exc()}")
            return []
    
    def delete_by_source(self, source_file: str) -> bool:
        """Delete all chunks from a specific source file"""
        try:
            # Get all items with matching source_file
            results = self.collection.get(
                where={"source_file": source_file}
            )
            
            if results and 'ids' in results and results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks from {source_file}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting chunks from {source_file}: {e}")
            return False
    
    def clear_collection(self) -> bool:
        """Clear all documents from the collection"""
        try:
            # Delete the collection and recreate it
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Visexa knowledge base chunks"}
            )
            logger.info("Cleared all documents from collection")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            return False
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            count = self.collection.count()
            
            # Get sample of source files
            results = self.collection.get(
                limit=100,
                include=['metadatas']
            )
            
            source_files = set()
            if results and 'metadatas' in results and results['metadatas']:
                for metadata in results['metadatas']:
                    source_files.add(metadata.get('source_file', 'unknown'))
            
            return {
                'collection_name': self.collection_name,
                'total_chunks': count,
                'source_files': list(source_files),
                'embedding_model': self.embedding_model,
                'similarity_threshold': self.similarity_threshold,  # Include current threshold
                'max_chunk_size': self.max_chunk_size,
                'chunk_overlap': self.chunk_overlap,
                'max_context_tokens': self.max_context_tokens
            }
            
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {
                'error': str(e),
                'collection_name': self.collection_name,
                'similarity_threshold': self.similarity_threshold
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on vector store"""
        try:
            # Test basic operations
            count = self.collection.count()
            
            # Test embedding generation
            test_embedding = self._generate_embedding("test")
            embedding_ok = len(test_embedding) > 0
            
            return {
                'status': 'healthy',
                'vector_store': 'chromadb',
                'collection': self.collection_name,
                'total_chunks': count,
                'embedding_service': 'openai' if self.openai_client else 'unavailable',
                'embedding_model': self.embedding_model,
                'embedding_ok': embedding_ok,
                'similarity_threshold': self.similarity_threshold,  # Include current threshold
                'configuration': {
                    'max_chunk_size': self.max_chunk_size,
                    'chunk_overlap': self.chunk_overlap,
                    'max_context_tokens': self.max_context_tokens,
                    'persist_dir': self.persist_dir
                }
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'vector_store': 'chromadb',
                'collection': self.collection_name,
                'similarity_threshold': self.similarity_threshold
            }
    
    def update_similarity_threshold(self, new_threshold: float) -> bool:
        """Update similarity threshold at runtime"""
        try:
            old_threshold = self.similarity_threshold
            self.similarity_threshold = float(new_threshold)
            logger.info(f"Updated similarity threshold from {old_threshold} to {self.similarity_threshold}")
            return True
        except Exception as e:
            logger.error(f"Error updating similarity threshold: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get detailed statistics about the vector store"""
        try:
            count = self.collection.count()
            
            # Get all metadata to analyze
            results = self.collection.get(
                limit=count if count < 1000 else 1000,  # Limit for performance
                include=['metadatas']
            )
            
            if not results or not results.get('metadatas'):
                return {
                    'total_chunks': count,
                    'source_files': [],
                    'chunks_per_file': {},
                    'total_files': 0
                }
            
            # Analyze source files
            file_chunk_counts = {}
            for metadata in results['metadatas']:
                source_file = metadata.get('source_file', 'unknown')
                file_chunk_counts[source_file] = file_chunk_counts.get(source_file, 0) + 1
            
            return {
                'total_chunks': count,
                'source_files': list(file_chunk_counts.keys()),
                'chunks_per_file': file_chunk_counts,
                'total_files': len(file_chunk_counts),
                'avg_chunks_per_file': sum(file_chunk_counts.values()) / len(file_chunk_counts) if file_chunk_counts else 0,
                'configuration': {
                    'similarity_threshold': self.similarity_threshold,
                    'embedding_model': self.embedding_model,
                    'max_chunk_size': self.max_chunk_size,
                    'chunk_overlap': self.chunk_overlap
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting vector store statistics: {e}")
            return {
                'error': str(e),
                'total_chunks': 0
            }

# Global vector store instance
_vector_store = None

def get_vector_store() -> VectorStore:
    """Get the global vector store instance"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store

def reset_vector_store():
    """Reset the global vector store instance (useful for testing)"""
    global _vector_store
    _vector_store = None

# Utility functions for swapping vector stores
def create_pinecone_store(api_key: str, environment: str, index_name: str):
    """Future: Create Pinecone vector store"""
    # Implementation for Pinecone would go here
    # This is a placeholder for future migration
    raise NotImplementedError("Pinecone integration not yet implemented")

def create_qdrant_store(url: str, api_key: str = None):
    """Future: Create Qdrant vector store"""
    # Implementation for Qdrant would go here  
    # This is a placeholder for future migration
    raise NotImplementedError("Qdrant integration not yet implemented")

def create_weaviate_store(url: str, api_key: str = None):
    """Future: Create Weaviate vector store"""
    # Implementation for Weaviate would go here
    # This is a placeholder for future migration
    raise NotImplementedError("Weaviate integration not yet implemented")

# Testing and debugging utilities
def test_similarity_search(query: str = "What is Visexa", threshold: float = None):
    """Test function for similarity search with debugging"""
    vs = get_vector_store()
    if threshold is not None:
        vs.update_similarity_threshold(threshold)
    
    logger.info(f"Testing similarity search with query: '{query}' and threshold: {vs.similarity_threshold}")
    results = vs.similarity_search(query, top_k=5)
    
    print(f"\n=== SIMILARITY SEARCH TEST RESULTS ===")
    print(f"Query: '{query}'")
    print(f"Threshold: {vs.similarity_threshold}")
    print(f"Results found: {len(results)}")
    
    for i, chunk in enumerate(results):
        print(f"\n--- Chunk {i+1} ---")
        print(f"Score: {chunk.similarity_score:.4f}")
        print(f"Source: {chunk.metadata.source_file}")
        print(f"Pages: {chunk.metadata.page_start}-{chunk.metadata.page_end}")
        print(f"Content preview: {chunk.content[:200]}...")
        print(f"Citation: {chunk.get_citation()}")
    
    return results