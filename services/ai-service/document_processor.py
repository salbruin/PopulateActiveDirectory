"""
Document processing utilities
"""
import sys
sys.path.insert(0, '/app')

from typing import Optional
import io
from PyPDF2 import PdfReader
import pdfplumber
from docx import Document

from shared.logging import get_logger

logger = get_logger(__name__)


class DocumentProcessor:
    """Process and extract text from various document formats"""

    @staticmethod
    async def extract_text_from_pdf(content: bytes) -> str:
        """Extract text from PDF file"""
        try:
            # Try pdfplumber first (better for structured documents)
            try:
                with pdfplumber.open(io.BytesIO(content)) as pdf:
                    text = ""
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n\n"

                    if text.strip():
                        logger.info(f"Extracted {len(text)} characters from PDF using pdfplumber")
                        return text.strip()
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}, trying PyPDF2")

            # Fallback to PyPDF2
            pdf_reader = PdfReader(io.BytesIO(content))
            text = ""

            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"

            logger.info(f"Extracted {len(text)} characters from PDF using PyPDF2")
            return text.strip()

        except Exception as e:
            logger.error(f"PDF text extraction error: {e}")
            raise Exception(f"Failed to extract text from PDF: {str(e)}")

    @staticmethod
    async def extract_text_from_docx(content: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(io.BytesIO(content))
            text = ""

            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text:
                    text += paragraph.text + "\n"

            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text:
                            text += cell.text + "\t"
                    text += "\n"

            logger.info(f"Extracted {len(text)} characters from DOCX")
            return text.strip()

        except Exception as e:
            logger.error(f"DOCX text extraction error: {e}")
            raise Exception(f"Failed to extract text from DOCX: {str(e)}")

    @staticmethod
    async def extract_metadata_from_pdf(content: bytes) -> dict:
        """Extract metadata from PDF file"""
        try:
            pdf_reader = PdfReader(io.BytesIO(content))
            metadata = {}

            if pdf_reader.metadata:
                metadata = {
                    "title": pdf_reader.metadata.get("/Title", ""),
                    "author": pdf_reader.metadata.get("/Author", ""),
                    "subject": pdf_reader.metadata.get("/Subject", ""),
                    "creator": pdf_reader.metadata.get("/Creator", ""),
                    "producer": pdf_reader.metadata.get("/Producer", ""),
                    "creation_date": pdf_reader.metadata.get("/CreationDate", ""),
                }

            metadata["num_pages"] = len(pdf_reader.pages)

            logger.info(f"Extracted metadata from PDF: {metadata}")
            return metadata

        except Exception as e:
            logger.error(f"PDF metadata extraction error: {e}")
            return {}

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 4000, overlap: int = 200) -> list[str]:
        """
        Split text into chunks for processing
        Useful for long documents that exceed token limits
        """
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # Try to break at a sentence or paragraph boundary
            if end < len(text):
                # Look for paragraph break
                last_para = text[start:end].rfind("\n\n")
                if last_para > chunk_size * 0.5:  # Only if we're past halfway
                    end = start + last_para

                # Otherwise look for sentence break
                else:
                    last_period = text[start:end].rfind(". ")
                    if last_period > chunk_size * 0.5:
                        end = start + last_period + 1

            chunks.append(text[start:end].strip())
            start = end - overlap

        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks

    @staticmethod
    def extract_dates(text: str) -> list[str]:
        """Extract dates from text using regex patterns"""
        import re

        # Common date patterns
        patterns = [
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',  # MM/DD/YYYY
            r'\b\d{1,2}-\d{1,2}-\d{4}\b',  # MM-DD-YYYY
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
            r'\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b',
        ]

        dates = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)

        return list(set(dates))  # Remove duplicates

    @staticmethod
    def extract_medical_terms(text: str) -> list[str]:
        """Extract common medical terms from text"""
        # This is a simplified version. In production, use a medical terminology database
        medical_keywords = [
            "injury", "fracture", "trauma", "surgery", "diagnosis", "treatment",
            "pain", "MRI", "CT scan", "X-ray", "concussion", "whiplash",
            "herniated disc", "sprain", "contusion", "laceration", "TBI",
            "physical therapy", "rehabilitation", "prescription", "medication"
        ]

        found_terms = []
        text_lower = text.lower()

        for term in medical_keywords:
            if term.lower() in text_lower:
                found_terms.append(term)

        return found_terms
