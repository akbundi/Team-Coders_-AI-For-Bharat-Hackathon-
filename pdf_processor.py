import PyPDF2
import pdfplumber
import os
import re
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PDFProcessor:
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def extract_text(self, file_path: str) -> Dict:
        """
        Extract text from PDF file using multiple methods for better accuracy.
        Returns structured text content with metadata.
        """
        try:
            # Try pdfplumber first (better for complex layouts)
            text_content = self._extract_with_pdfplumber(file_path)
            
            # If pdfplumber fails or returns minimal content, try PyPDF2
            if not text_content or len(text_content.strip()) < 100:
                text_content = self._extract_with_pypdf2(file_path)
            
            # Clean and structure the text
            structured_content = self._structure_text(text_content)
            
            return {
                'text': text_content,
                'structured_content': structured_content,
                'page_count': self._get_page_count(file_path),
                'file_size': os.path.getsize(file_path),
                'extraction_method': 'pdfplumber' if len(text_content.strip()) > 100 else 'pypdf2'
            }
            
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise Exception(f"PDF processing failed: {str(e)}")
    
    def _extract_with_pdfplumber(self, file_path: str) -> str:
        """Extract text using pdfplumber (better for tables and complex layouts)"""
        text_content = ""
        
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_content += f"\n--- Page {page_num} ---\n"
                            text_content += page_text + "\n"
                        
                        # Extract tables if present
                        tables = page.extract_tables()
                        for table in tables:
                            table_text = self._table_to_text(table)
                            if table_text:
                                text_content += f"\n--- Table on Page {page_num} ---\n"
                                text_content += table_text + "\n"
                    
                    except Exception as e:
                        logger.warning(f"Error processing page {page_num}: {str(e)}")
                        continue
        
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {str(e)}")
            raise
        
        return text_content.strip()
    
    def _extract_with_pypdf2(self, file_path: str) -> str:
        """Extract text using PyPDF2 (fallback method)"""
        text_content = ""
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_content += f"\n--- Page {page_num} ---\n"
                            text_content += page_text + "\n"
                    except Exception as e:
                        logger.warning(f"Error processing page {page_num} with PyPDF2: {str(e)}")
                        continue
        
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {str(e)}")
            raise
        
        return text_content.strip()
    
    def _table_to_text(self, table: List[List[str]]) -> str:
        """Convert table data to readable text format"""
        if not table:
            return ""
        
        text = ""
        for row_num, row in enumerate(table):
            if row:
                # Clean cell content and join with tabs
                clean_row = [cell.strip() if cell else "" for cell in row]
                text += "\t".join(clean_row) + "\n"
        
        return text.strip()
    
    def _structure_text(self, text: str) -> Dict:
        """
        Structure the extracted text into meaningful sections.
        Identifies potential case numbers, dates, parties, etc.
        """
        if not text:
            return {}
        
        structured = {
            'raw_text': text,
            'sections': self._identify_sections(text),
            'potential_case_numbers': self._extract_case_numbers(text),
            'potential_dates': self._extract_dates(text),
            'potential_parties': self._extract_parties(text),
            'key_phrases': self._extract_key_phrases(text)
        }
        
        return structured
    
    def _identify_sections(self, text: str) -> List[Dict]:
        """Identify different sections in the judgment text"""
        sections = []
        
        # Common section headers in court judgments
        section_patterns = [
            r'(?:JUDGMENT|ORDER|DECREE)[\s\-:]*',
            r'(?:BACKGROUND|FACTS OF THE CASE)[\s\-:]*',
            r'(?:ARGUMENTS|SUBMISSIONS)[\s\-:]*',
            r'(?:FINDINGS|OBSERVATIONS)[\s\-:]*',
            r'(?:CONCLUSION|DIRECTIONS)[\s\-:]*',
            r'(?:PARTIES|PETITIONER|RESPONDENT)[\s\-:]*'
        ]
        
        lines = text.split('\n')
        current_section = {'title': 'INTRODUCTION', 'content': ''}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this line matches a section header
            for pattern in section_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    if current_section['content'].strip():
                        sections.append(current_section)
                    current_section = {
                        'title': line.upper(),
                        'content': ''
                    }
                    break
            else:
                current_section['content'] += line + ' '
        
        if current_section['content'].strip():
            sections.append(current_section)
        
        return sections
    
    def _extract_case_numbers(self, text: str) -> List[str]:
        """Extract potential case numbers from text"""
        case_patterns = [
            r'(?:Case\s+No\.?|Civil\s+Appeal\s+No\.?|Criminal\s+Appeal\s+No\.?|Writ\s+Petition\s+No\.?)\s*[\d\-/]+',
            r'(?:WP|CA|CR|FA)\s*[\d\-/]+',
            r'\b\d{4}[-/]\d{2,4}[-/]\d+\b'  # Year-based numbering
        ]
        
        case_numbers = []
        for pattern in case_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            case_numbers.extend(matches)
        
        return list(set(case_numbers))  # Remove duplicates
    
    def _extract_dates(self, text: str) -> List[str]:
        """Extract potential dates from text"""
        date_patterns = [
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',  # DD-MM-YYYY or DD/MM/YYYY
            r'\d{2,4}[-/]\d{1,2}[-/]\d{1,2}',  # YYYY-MM-DD or YYYY/MM/DD
            r'(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{2,4}',
            r'\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{2,4}'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        return list(set(dates))
    
    def _extract_parties(self, text: str) -> List[str]:
        """Extract potential party names from text"""
        party_patterns = [
            r'(?:Petitioner|Appellant|Plaintiff)[s]?:?\s*([^\n]+)',
            r'(?:Respondent|Defendant)[s]?:?\s*([^\n]+)',
            r'vs\.?\s+([^\n]+)',
            r'v\.?\s+([^\n]+)'
        ]
        
        parties = []
        for pattern in party_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            parties.extend(matches)
        
        return [party.strip() for party in parties if len(party.strip()) > 3]
    
    def _extract_key_phrases(self, text: str) -> List[str]:
        """Extract key legal phrases and directions"""
        key_phrases_patterns = [
            r'(?:directed|ordered|decreed)\s+that\s+([^.!?]+[.!?])',
            r'(?:shall|must|should)\s+([^.!?]+[.!?])',
            r'(?:within|period)\s+(\d+\s+(?:days|months|weeks|years)[^.!?]*[.!?])',
            r'(?:appeal|revision|review)\s+([^.!?]*[.!?])'
        ]
        
        phrases = []
        for pattern in key_phrases_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            phrases.extend(matches)
        
        return [phrase.strip() for phrase in phrases if len(phrase.strip()) > 10]
    
    def _get_page_count(self, file_path: str) -> int:
        """Get the number of pages in the PDF"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                return len(pdf_reader.pages)
        except:
            return 0
    
    def validate_pdf(self, file_path: str) -> bool:
        """Validate if the file is a readable PDF"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                # Try to read first page to validate
                if len(pdf_reader.pages) > 0:
                    pdf_reader.pages[0].extract_text()
                return True
        except:
            return False
