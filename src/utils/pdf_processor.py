"""PDF processing utilities with multi-stage extraction and error handling."""

import asyncio
import io
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum

import PyPDF2
import pdfplumber
from loguru import logger

from src.utils.text_cleaner import TextCleaner


class ExtractionMethod(Enum):
    """PDF extraction methods."""
    PYPDF2 = "pypdf2"
    PDFPLUMBER = "pdfplumber"
    HYBRID = "hybrid"


class PDFProcessingError(Exception):
    """Base exception for PDF processing errors."""
    pass


class CorruptedPDFError(PDFProcessingError):
    """Raised when PDF is corrupted or unreadable."""
    pass


class PasswordProtectedError(PDFProcessingError):
    """Raised when PDF is password protected."""
    pass


class EmptyPDFError(PDFProcessingError):
    """Raised when PDF contains no extractable text."""
    pass


@dataclass
class ExtractionResult:
    """Result of PDF text extraction."""
    text: str
    method_used: ExtractionMethod
    page_count: int
    success: bool
    error_message: Optional[str] = None
    metadata: Optional[Dict] = None
    confidence_score: float = 0.0


class PDFProcessor:
    """Advanced PDF processor with multiple extraction strategies."""
    
    def __init__(self):
        self.text_cleaner = TextCleaner()
        self.supported_extensions = {'.pdf'}
    
    async def process_pdf(
        self, 
        file_path: Union[str, Path], 
        method: ExtractionMethod = ExtractionMethod.HYBRID
    ) -> ExtractionResult:
        """
        Process PDF file and extract text using specified method.
        
        Args:
            file_path: Path to PDF file
            method: Extraction method to use
            
        Returns:
            ExtractionResult with extracted text and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return ExtractionResult(
                text="",
                method_used=method,
                page_count=0,
                success=False,
                error_message=f"File not found: {file_path}"
            )
        
        if file_path.suffix.lower() not in self.supported_extensions:
            return ExtractionResult(
                text="",
                method_used=method,
                page_count=0,
                success=False,
                error_message=f"Unsupported file type: {file_path.suffix}"
            )
        
        logger.info(f"Processing PDF: {file_path} using method: {method.value}")
        
        try:
            if method == ExtractionMethod.HYBRID:
                return await self._extract_hybrid(file_path)
            elif method == ExtractionMethod.PYPDF2:
                return await self._extract_pypdf2(file_path)
            elif method == ExtractionMethod.PDFPLUMBER:
                return await self._extract_pdfplumber(file_path)
            else:
                raise ValueError(f"Unknown extraction method: {method}")
                
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
            return ExtractionResult(
                text="",
                method_used=method,
                page_count=0,
                success=False,
                error_message=str(e)
            )
    
    async def _extract_hybrid(self, file_path: Path) -> ExtractionResult:
        """
        Hybrid extraction using multiple methods for best results.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            ExtractionResult with best extraction
        """
        results = []
        
        # Try pdfplumber first (usually better for structured documents)
        try:
            result = await self._extract_pdfplumber(file_path)
            if result.success and len(result.text.strip()) > 100:
                result.method_used = ExtractionMethod.HYBRID
                result.confidence_score = self._calculate_confidence(result.text)
                return result
            results.append(result)
        except Exception as e:
            logger.warning(f"pdfplumber extraction failed: {e}")
        
        # Try PyPDF2 as fallback
        try:
            result = await self._extract_pypdf2(file_path)
            if result.success:
                result.method_used = ExtractionMethod.HYBRID
                result.confidence_score = self._calculate_confidence(result.text)
                results.append(result)
        except Exception as e:
            logger.warning(f"PyPDF2 extraction failed: {e}")
        
        # Return best result or combine results
        if results:
            best_result = max(results, key=lambda r: len(r.text) if r.success else 0)
            if best_result.success:
                return best_result
        
        # If all methods failed, return error
        return ExtractionResult(
            text="",
            method_used=ExtractionMethod.HYBRID,
            page_count=0,
            success=False,
            error_message="All extraction methods failed"
        )
    
    async def _extract_pypdf2(self, file_path: Path) -> ExtractionResult:
        """
        Extract text using PyPDF2.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            ExtractionResult
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Check if PDF is encrypted
                if pdf_reader.is_encrypted:
                    raise PasswordProtectedError(f"PDF is password protected: {file_path}")
                
                page_count = len(pdf_reader.pages)
                if page_count == 0:
                    raise EmptyPDFError(f"PDF has no pages: {file_path}")
                
                # Extract text from all pages
                text_parts = []
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num}: {e}")
                        continue
                
                raw_text = "\n".join(text_parts)
                
                if not raw_text.strip():
                    raise EmptyPDFError(f"No extractable text found: {file_path}")
                
                # Clean and process text
                cleaned_text = self.text_cleaner.clean_text(raw_text)
                
                # Extract metadata
                metadata = self._extract_metadata_pypdf2(pdf_reader)
                
                return ExtractionResult(
                    text=cleaned_text,
                    method_used=ExtractionMethod.PYPDF2,
                    page_count=page_count,
                    success=True,
                    metadata=metadata,
                    confidence_score=self._calculate_confidence(cleaned_text)
                )
                
        except (PasswordProtectedError, EmptyPDFError):
            raise
        except Exception as e:
            if "corrupted" in str(e).lower() or "invalid" in str(e).lower():
                raise CorruptedPDFError(f"PDF appears to be corrupted: {e}")
            raise PDFProcessingError(f"PyPDF2 extraction failed: {e}")
    
    async def _extract_pdfplumber(self, file_path: Path) -> ExtractionResult:
        """
        Extract text using pdfplumber.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            ExtractionResult
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                
                if page_count == 0:
                    raise EmptyPDFError(f"PDF has no pages: {file_path}")
                
                # Extract text from all pages
                text_parts = []
                tables_data = []
                
                for page_num, page in enumerate(pdf.pages):
                    try:
                        # Extract regular text
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                        
                        # Extract tables if present
                        tables = page.extract_tables()
                        if tables:
                            for table in tables:
                                table_text = self._format_table(table)
                                if table_text:
                                    tables_data.append(table_text)
                                    
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num}: {e}")
                        continue
                
                # Combine text and tables
                all_text = "\n".join(text_parts)
                if tables_data:
                    all_text += "\n\nTables:\n" + "\n".join(tables_data)
                
                if not all_text.strip():
                    raise EmptyPDFError(f"No extractable text found: {file_path}")
                
                # Clean and process text
                cleaned_text = self.text_cleaner.clean_text(all_text)
                
                # Extract metadata
                metadata = self._extract_metadata_pdfplumber(pdf)
                
                return ExtractionResult(
                    text=cleaned_text,
                    method_used=ExtractionMethod.PDFPLUMBER,
                    page_count=page_count,
                    success=True,
                    metadata=metadata,
                    confidence_score=self._calculate_confidence(cleaned_text)
                )
                
        except EmptyPDFError:
            raise
        except Exception as e:
            if "corrupted" in str(e).lower() or "invalid" in str(e).lower():
                raise CorruptedPDFError(f"PDF appears to be corrupted: {e}")
            raise PDFProcessingError(f"pdfplumber extraction failed: {e}")
    
    def _format_table(self, table: List[List[str]]) -> str:
        """
        Format extracted table data into readable text.
        
        Args:
            table: Table data as list of rows
            
        Returns:
            Formatted table text
        """
        if not table:
            return ""
        
        try:
            # Filter out empty rows and cells
            filtered_table = []
            for row in table:
                if row and any(cell and str(cell).strip() for cell in row):
                    filtered_row = [str(cell).strip() if cell else "" for cell in row]
                    filtered_table.append(filtered_row)
            
            if not filtered_table:
                return ""
            
            # Format as simple text table
            formatted_rows = []
            for row in filtered_table:
                formatted_row = " | ".join(row)
                if formatted_row.strip():
                    formatted_rows.append(formatted_row)
            
            return "\n".join(formatted_rows)
            
        except Exception as e:
            logger.warning(f"Error formatting table: {e}")
            return ""
    
    def _extract_metadata_pypdf2(self, pdf_reader: PyPDF2.PdfReader) -> Dict:
        """Extract metadata using PyPDF2."""
        metadata = {}
        
        try:
            if pdf_reader.metadata:
                for key, value in pdf_reader.metadata.items():
                    if value:
                        clean_key = key.replace('/', '').lower()
                        metadata[clean_key] = str(value)
            
            metadata['page_count'] = len(pdf_reader.pages)
            metadata['encrypted'] = pdf_reader.is_encrypted
            
        except Exception as e:
            logger.warning(f"Error extracting metadata: {e}")
        
        return metadata
    
    def _extract_metadata_pdfplumber(self, pdf) -> Dict:
        """Extract metadata using pdfplumber."""
        metadata = {}
        
        try:
            if hasattr(pdf, 'metadata') and pdf.metadata:
                for key, value in pdf.metadata.items():
                    if value:
                        clean_key = key.replace('/', '').lower()
                        metadata[clean_key] = str(value)
            
            metadata['page_count'] = len(pdf.pages)
            
            # Extract page dimensions (useful for layout analysis)
            if pdf.pages:
                first_page = pdf.pages[0]
                metadata['page_width'] = first_page.width
                metadata['page_height'] = first_page.height
            
        except Exception as e:
            logger.warning(f"Error extracting metadata: {e}")
        
        return metadata
    
    def _calculate_confidence(self, text: str) -> float:
        """
        Calculate confidence score for extracted text.
        
        Args:
            text: Extracted text
            
        Returns:
            Confidence score between 0 and 1
        """
        if not text or not text.strip():
            return 0.0
        
        score = 0.0
        
        # Length factor (longer text usually means better extraction)
        length_score = min(len(text) / 1000, 1.0) * 0.3
        score += length_score
        
        # Word count factor
        words = text.split()
        word_count_score = min(len(words) / 200, 1.0) * 0.2
        score += word_count_score
        
        # Readability factor (presence of common words)
        common_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        common_word_count = sum(1 for word in words if word.lower() in common_words)
        readability_score = min(common_word_count / len(words), 0.3) * 0.3 if words else 0
        score += readability_score
        
        # Structure factor (presence of typical CV sections)
        cv_keywords = ['experience', 'education', 'skills', 'work', 'employment', 'qualification']
        structure_score = sum(0.02 for keyword in cv_keywords if keyword in text.lower())
        score += min(structure_score, 0.2)
        
        return min(score, 1.0)
    
    async def batch_process_pdfs(
        self, 
        file_paths: List[Union[str, Path]], 
        max_concurrent: int = 5
    ) -> List[ExtractionResult]:
        """
        Process multiple PDF files concurrently.
        
        Args:
            file_paths: List of PDF file paths
            max_concurrent: Maximum concurrent processing
            
        Returns:
            List of ExtractionResults
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_single(file_path):
            async with semaphore:
                return await self.process_pdf(file_path)
        
        logger.info(f"Starting batch processing of {len(file_paths)} PDFs")
        
        tasks = [process_single(path) for path in file_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error processing {file_paths[i]}: {result}")
                processed_results.append(ExtractionResult(
                    text="",
                    method_used=ExtractionMethod.HYBRID,
                    page_count=0,
                    success=False,
                    error_message=str(result)
                ))
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in processed_results if r.success)
        logger.info(f"Batch processing complete: {successful}/{len(file_paths)} successful")
        
        return processed_results
    
    def get_processing_stats(self, results: List[ExtractionResult]) -> Dict:
        """
        Get statistics from processing results.
        
        Args:
            results: List of extraction results
            
        Returns:
            Statistics dictionary
        """
        if not results:
            return {}
        
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]
        
        stats = {
            'total_files': len(results),
            'successful': len(successful),
            'failed': len(failed),
            'success_rate': len(successful) / len(results) * 100,
            'average_pages': sum(r.page_count for r in successful) / len(successful) if successful else 0,
            'average_text_length': sum(len(r.text) for r in successful) / len(successful) if successful else 0,
            'average_confidence': sum(r.confidence_score for r in successful) / len(successful) if successful else 0,
            'methods_used': {},
            'error_types': {}
        }
        
        # Method usage statistics
        for result in successful:
            method = result.method_used.value
            stats['methods_used'][method] = stats['methods_used'].get(method, 0) + 1
        
        # Error type statistics
        for result in failed:
            if result.error_message:
                error_type = type(result.error_message).__name__
                stats['error_types'][error_type] = stats['error_types'].get(error_type, 0) + 1
        
        return stats


# Global PDF processor instance
pdf_processor = PDFProcessor()