# app/kb_ingestion.py - PDF ingestion pipeline for knowledge base

import os
import logging
import hashlib
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import re

try:
    import PyPDF2
    PDF_READER_AVAILABLE = True
except ImportError:
    try:
        import pypdf
        import pypdf as PyPDF2  # Use pypdf as fallback
        PDF_READER_AVAILABLE = True
    except ImportError:
        PDF_READER_AVAILABLE = False
        logging.warning("No PDF reader available. Please install: pip install pypdf or PyPDF2")

from app.vector_store import get_vector_store, ChunkMetadata

logger = logging.getLogger(__name__)

class DocumentChunk:
    """Represents a chunk of text from a document"""
    
    def __init__(self, content: str, metadata: ChunkMetadata):
        self.content = content
        self.metadata = metadata
        self.id = self._generate_id()
    
    def _generate_id(self) -> str:
        """Generate unique ID for this chunk"""
        source_name = os.path.basename(self.metadata.source_file)
        content_hash = hashlib.md5(self.content.encode()).hexdigest()[:8]
        return f"{source_name}_chunk_{self.metadata.chunk_index}_{content_hash}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for vector store"""
        return {
            'id': self.id,
            'content': self.content,
            'metadata': {
                'source_file': self.metadata.source_file,
                'page_start': self.metadata.page_start,
                'page_end': self.metadata.page_end,
                'chunk_index': self.metadata.chunk_index,
                'timestamp': self.metadata.timestamp,
                'file_hash': self.metadata.file_hash,
                'chunk_size': self.metadata.chunk_size
            }
        }

class PDFProcessor:
    """Processes PDF files into text chunks"""
    
    def __init__(self):
        self.chunk_size = int(os.getenv("CHUNK_SIZE", "800"))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "150"))
        self.min_chunk_size = int(os.getenv("MIN_CHUNK_SIZE", "100"))
    
    def extract_text_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extract text from PDF file
        
        Returns:
            List of dictionaries with 'text' and 'page_number'
        """
        if not PDF_READER_AVAILABLE:
            raise ImportError("No PDF reader library available")
        
        pages = []
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        text = page.extract_text()
                        if text.strip():  # Only add pages with content
                            pages.append({
                                'text': text,
                                'page_number': page_num + 1  # 1-indexed
                            })
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num + 1} from {pdf_path}: {e}")
                        continue
            
            logger.info(f"Extracted text from {len(pages)} pages in {pdf_path}")
            return pages
            
        except Exception as e:
            logger.error(f"Error reading PDF {pdf_path}: {e}")
            return []
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page headers/footers (simple heuristic)
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            
            # Skip very short lines that might be headers/footers
            if len(line) < 5:
                continue
            
            # Skip lines that are all caps and short (likely headers)
            if len(line) < 50 and line.isupper():
                continue
            
            # Skip lines with just numbers (page numbers)
            if line.isdigit():
                continue
            
            cleaned_lines.append(line)
        
        return ' '.join(cleaned_lines).strip()
    
    def split_text_into_chunks(self, text: str, source_file: str, page_start: int, page_end: int, file_hash: str) -> List[DocumentChunk]:
        """Split text into overlapping chunks"""
        # Clean the text first
        text = self.clean_text(text)
        
        if len(text) < self.min_chunk_size:
            logger.debug(f"Text too short to chunk: {len(text)} chars")
            return []
        
        chunks = []
        chunk_index = 0
        start = 0
        
        while start < len(text):
            # Find the end of this chunk
            end = start + self.chunk_size
            
            # If this isn't the last chunk, try to break at a sentence or word boundary
            if end < len(text):
                # Look for sentence endings
                sentence_end = text.rfind('. ', start, end)
                if sentence_end > start + self.chunk_size // 2:
                    end = sentence_end + 1
                else:
                    # Look for word boundaries
                    word_end = text.rfind(' ', start, end)
                    if word_end > start + self.chunk_size // 2:
                        end = word_end
            
            # Extract chunk content
            chunk_content = text[start:end].strip()
            
            if len(chunk_content) >= self.min_chunk_size:
                # Create chunk metadata
                metadata = ChunkMetadata(
                    source_file=source_file,
                    page_start=page_start,
                    page_end=page_end,
                    chunk_index=chunk_index,
                    timestamp=datetime.now().isoformat(),
                    file_hash=file_hash,
                    chunk_size=len(chunk_content)
                )
                
                chunk = DocumentChunk(chunk_content, metadata)
                chunks.append(chunk)
                chunk_index += 1
            
            # Move to next chunk with overlap
            if end >= len(text):
                break
            
            start = max(start + self.chunk_size - self.chunk_overlap, end)
        
        logger.debug(f"Split {len(text)} chars into {len(chunks)} chunks")
        return chunks
    
    def process_pdf(self, pdf_path: str) -> List[DocumentChunk]:
        """Process a single PDF file into chunks"""
        logger.info(f"Processing PDF: {pdf_path}")
        
        # Calculate file hash for versioning
        file_hash = self._calculate_file_hash(pdf_path)
        
        # Extract text from PDF
        pages = self.extract_text_from_pdf(pdf_path)
        
        if not pages:
            logger.warning(f"No text extracted from {pdf_path}")
            return []
        
        all_chunks = []
        
        # Process pages in groups to create meaningful chunks
        current_text = ""
        current_page_start = pages[0]['page_number']
        current_page_end = pages[0]['page_number']
        
        for page in pages:
            page_text = page['text']
            current_text += " " + page_text
            current_page_end = page['page_number']
            
            # If we have enough text, create chunks
            if len(current_text) > self.chunk_size * 2:
                chunks = self.split_text_into_chunks(
                    current_text, 
                    pdf_path, 
                    current_page_start, 
                    current_page_end, 
                    file_hash
                )
                all_chunks.extend(chunks)
                
                # Reset for next group (with some overlap)
                overlap_text = current_text[-self.chunk_overlap:] if len(current_text) > self.chunk_overlap else ""
                current_text = overlap_text
                current_page_start = current_page_end
        
        # Process remaining text
        if current_text.strip():
            chunks = self.split_text_into_chunks(
                current_text, 
                pdf_path, 
                current_page_start, 
                current_page_end, 
                file_hash
            )
            all_chunks.extend(chunks)
        
        logger.info(f"Created {len(all_chunks)} chunks from {pdf_path}")
        return all_chunks
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file for change detection"""
        hash_sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating hash for {file_path}: {e}")
            return "unknown"

class KnowledgeBaseIngestion:
    """Main ingestion coordinator"""
    
    def __init__(self, knowledge_folder: str = None):
        self.knowledge_folder = knowledge_folder or os.getenv("KNOWLEDGE_FOLDER", "./knowledge_base")
        self.pdf_processor = PDFProcessor()
        self.vector_store = get_vector_store()
        
        # Create knowledge folder if it doesn't exist
        os.makedirs(self.knowledge_folder, exist_ok=True)
    
    def scan_pdf_files(self) -> List[str]:
        """Scan the knowledge folder for PDF files"""
        pdf_files = []
        
        try:
            for file_path in Path(self.knowledge_folder).glob("*.pdf"):
                if file_path.is_file():
                    pdf_files.append(str(file_path))
            
            logger.info(f"Found {len(pdf_files)} PDF files in {self.knowledge_folder}")
            return sorted(pdf_files)
            
        except Exception as e:
            logger.error(f"Error scanning PDF files: {e}")
            return []
    
    def ingest_folder(self, force_rebuild: bool = False) -> Dict[str, Any]:
        """
        Ingest all PDFs in the knowledge folder
        
        Args:
            force_rebuild: If True, clear existing data and rebuild from scratch
        
        Returns:
            Dictionary with ingestion results
        """
        logger.info(f"Starting ingestion of folder: {self.knowledge_folder}")
        
        results = {
            'success': True,
            'total_files': 0,
            'processed_files': 0,
            'total_chunks': 0,
            'errors': [],
            'files_processed': []
        }
        
        try:
            # Clear collection if force rebuild
            if force_rebuild:
                logger.info("Force rebuild: clearing existing collection")
                self.vector_store.clear_collection()
            
            # Scan for PDF files
            pdf_files = self.scan_pdf_files()
            results['total_files'] = len(pdf_files)
            
            if not pdf_files:
                logger.warning("No PDF files found to ingest")
                return results
            
            # Process each PDF file
            for pdf_path in pdf_files:
                try:
                    logger.info(f"Processing: {pdf_path}")
                    
                    # Remove existing chunks from this file (for updates)
                    if not force_rebuild:
                        self.vector_store.delete_by_source(pdf_path)
                    
                    # Process PDF into chunks
                    chunks = self.pdf_processor.process_pdf(pdf_path)
                    
                    if chunks:
                        # Convert to dict format for vector store
                        chunk_dicts = [chunk.to_dict() for chunk in chunks]
                        
                        # Upsert chunks to vector store
                        success = self.vector_store.upsert_chunks(chunk_dicts)
                        
                        if success:
                            results['processed_files'] += 1
                            results['total_chunks'] += len(chunks)
                            results['files_processed'].append({
                                'file': os.path.basename(pdf_path),
                                'chunks': len(chunks)
                            })
                            logger.info(f"Successfully processed {pdf_path}: {len(chunks)} chunks")
                        else:
                            error_msg = f"Failed to upsert chunks for {pdf_path}"
                            results['errors'].append(error_msg)
                            logger.error(error_msg)
                    else:
                        error_msg = f"No chunks created from {pdf_path}"
                        results['errors'].append(error_msg)
                        logger.warning(error_msg)
                
                except Exception as e:
                    error_msg = f"Error processing {pdf_path}: {str(e)}"
                    results['errors'].append(error_msg)
                    logger.error(error_msg)
            
            if results['errors']:
                results['success'] = len(results['errors']) < len(pdf_files)
            
            logger.info(f"Ingestion complete: {results['processed_files']}/{results['total_files']} files, {results['total_chunks']} total chunks")
            
        except Exception as e:
            error_msg = f"Fatal error during ingestion: {str(e)}"
            results['errors'].append(error_msg)
            results['success'] = False
            logger.error(error_msg)
        
        return results
    
    def ingest_single_file(self, pdf_path: str) -> Dict[str, Any]:
        """Ingest a single PDF file"""
        logger.info(f"Ingesting single file: {pdf_path}")
        
        results = {
            'success': False,
            'file': pdf_path,
            'chunks': 0,
            'error': None
        }
        
        try:
            if not os.path.exists(pdf_path):
                results['error'] = f"File not found: {pdf_path}"
                return results
            
            # Remove existing chunks from this file
            self.vector_store.delete_by_source(pdf_path)
            
            # Process PDF
            chunks = self.pdf_processor.process_pdf(pdf_path)
            
            if chunks:
                # Convert to dict format
                chunk_dicts = [chunk.to_dict() for chunk in chunks]
                
                # Upsert to vector store
                success = self.vector_store.upsert_chunks(chunk_dicts)
                
                if success:
                    results['success'] = True
                    results['chunks'] = len(chunks)
                    logger.info(f"Successfully ingested {pdf_path}: {len(chunks)} chunks")
                else:
                    results['error'] = "Failed to upsert chunks to vector store"
            else:
                results['error'] = "No chunks created from PDF"
        
        except Exception as e:
            results['error'] = str(e)
            logger.error(f"Error ingesting {pdf_path}: {e}")
        
        return results
    
    def get_ingestion_status(self) -> Dict[str, Any]:
        """Get current status of the knowledge base"""
        try:
            collection_info = self.vector_store.get_collection_info()
            pdf_files = self.scan_pdf_files()
            
            return {
                'knowledge_folder': self.knowledge_folder,
                'pdf_files_found': len(pdf_files),
                'pdf_files': [os.path.basename(f) for f in pdf_files],
                'vector_store_info': collection_info,
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting ingestion status: {e}")
            return {
                'error': str(e),
                'knowledge_folder': self.knowledge_folder
            }

# Global ingestion instance
_ingestion_service = None

def get_ingestion_service() -> KnowledgeBaseIngestion:
    """Get the global ingestion service instance"""
    global _ingestion_service
    if _ingestion_service is None:
        _ingestion_service = KnowledgeBaseIngestion()
    return _ingestion_service

# Convenience functions
def ingest_knowledge_base(force_rebuild: bool = False) -> Dict[str, Any]:
    """Ingest the entire knowledge base"""
    service = get_ingestion_service()
    return service.ingest_folder(force_rebuild=force_rebuild)

def ingest_pdf_file(pdf_path: str) -> Dict[str, Any]:
    """Ingest a single PDF file"""
    service = get_ingestion_service()
    return service.ingest_single_file(pdf_path)

def get_knowledge_status() -> Dict[str, Any]:
    """Get knowledge base status"""
    service = get_ingestion_service()
    return service.get_ingestion_status()