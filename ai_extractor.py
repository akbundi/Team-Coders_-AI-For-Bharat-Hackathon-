import re
import json
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime, timedelta
import spacy
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from nltk.chunk import ne_chunk
from nltk.tag import pos_tag
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIExtractor:
    def __init__(self):
        self._setup_nlp()
        self._setup_patterns()
        
    def _setup_nlp(self):
        """Setup NLP models and resources"""
        try:
            # Download required NLTK data
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('averaged_perceptron_tagger', quiet=True)
            nltk.download('maxent_ne_chunker', quiet=True)
            nltk.download('words', quiet=True)
            
            # Load spaCy model
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.warning("spaCy model not found. Using basic NLP only.")
                self.nlp = None
                
        except Exception as e:
            logger.warning(f"NLP setup incomplete: {str(e)}")
            self.nlp = None
    
    def _setup_patterns(self):
        """Setup regex patterns for legal document extraction"""
        self.patterns = {
            'case_number': [
                r'(?:Case\s+No\.?|Civil\s+Appeal\s+No\.?|Criminal\s+Appeal\s+No\.?|Writ\s+Petition\s+No\.?)\s*([A-Z0-9\-/]+)',
                r'\b(?:WP|CA|CR|FA|LP|SU)\s*[-/]?\s*\d+[-/]?\d*[-/]?\d*\b',
                r'\b\d{4}[-/]\d{2,4}[-/]\d+\b',
                r'\b(?:S\.?|C\.?|W\.?)\s*A\.?\s*\d+/\d{4}\b'
            ],
            'date': [
                r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b',
                r'\b\d{2,4}[-/]\d{1,2}[-/]\d{1,2}\b',
                r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
                r'\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b'
            ],
            'court': [
                r'(?:High Court|Supreme Court|District Court|Sessions Court|Civil Court)[^.!?]*',
                r'\b[A-Z][a-z]+\s+(?:High|Supreme|District|Sessions|Civil)\s+Court\b'
            ],
            'directions': [
                r'(?:directed|ordered|decreed|held|ruled)\s+that\s+([^.!?]+[.!?])',
                r'(?:shall|must|should|is\s+required\s+to)\s+([^.!?]+[.!?])',
                r'(?:hereby\s+)?(?:directed|ordered|instructed)\s+the\s+([^.!?]+[.!?])',
                r'The\s+(?:court|tribunal)\s+(?:directs|orders|instructs)\s+that\s+([^.!?]+[.!?])'
            ],
            'timeline': [
                r'(?:within|period\s+of|time\s+limit)\s+(\d+\s+(?:days|months|weeks|years))',
                r'(?:by|before|on\s+or\s+before)\s+(?:the\s+)?(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})',
                r'(?:(?:not\s+later\s+than|no\s+later\s+than)\s+)(?:the\s+)?(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})'
            ],
            'appeal': [
                r'(?:appeal|revision|review)\s+(?:may|shall|can)\s+be\s+([^.!?]*[.!?])',
                r'(?:limitation|period)\s+for\s+(?:appeal|revision|review)\s+is\s+([^.!?]*[.!?])',
                r'(?:(?:any|no)\s+)?(?:appeal|revision|review)\s+(?:against|from)\s+(?:this\s+)?(?:order|judgment|decree)\s+([^.!?]*[.!?])'
            ],
            'parties': [
                r'(?:Petitioner|Appellant|Plaintiff|Complainant)[s]?:?\s*([^\n]+)',
                r'(?:Respondent|Defendant|Opposite\s+Party)[s]?:?\s*([^\n]+)',
                r'(?:(?:And|vs\.?|v\.?)\s+)([A-Z][a-z\s]+(?:\s+and\s+[A-Z][a-z\s]+)?)',
                r'\b(?:Mr\.|Ms\.|Mrs\.|Dr\.|Smt\.|Shri)\s+[A-Z][a-z\s]+(?:\s+vs\.?\s+[A-Z][a-z\s]+)?'
            ],
            'amount': [
                r'(?:Rs\.?|INR|\u20b9)\s*[\d,]+(?:\.\d{2})?',
                r'[\d,]+(?:\.\d{2})?\s*(?:rupees|Rs\.?|lakhs|crores)',
                r'\b(?:Rs\.?|INR|\u20b9)\s*\d+\s*(?:lakh|crore|thousand)s?\b'
            ],
            'department': [
                r'\b(?:Department|Ministry|Directorate|Office|Authority|Board|Commission)\s+of\s+[A-Za-z\s]+',
                r'\b(?:Collector|Commissioner|Secretary|Director|Officer)\s+of\s+[A-Za-z\s]+'
            ]
        }
        
        # Keywords for different action types
        self.action_keywords = {
            'compliance': [
                'comply', 'implement', 'execute', 'follow', 'adhere', 'observe',
                'pay', 'deposit', 'refund', 'compensate', 'reimburse', 'release',
                'grant', 'issue', 'provide', 'furnish', 'deliver', 'hand over'
            ],
            'appeal': [
                'appeal', 'revision', 'review', 'challenge', 'contested',
                'appealable', 'revisionable', 'reviewable', 'aggrieved'
            ],
            'consideration': [
                'consider', 'examine', 'investigate', 'inquire', 'look into',
                'study', 'analyze', 'evaluate', 'assess', 'determine',
                'decide', 'pass orders', 'take decision'
            ],
            'reporting': [
                'report', 'submit', 'file', 'furnish', 'provide', 'intimate',
                'inform', 'notify', 'communicate', 'forward', 'transmit'
            ]
        }
    
    def extract_information(self, text_content: Dict) -> Dict:
        """
        Extract key information from court judgment text
        """
        try:
            text = text_content.get('text', '')
            structured = text_content.get('structured_content', {})
            
            # Extract basic information
            case_number = self._extract_case_number(text)
            case_title = self._extract_case_title(text)
            order_date = self._extract_order_date(text)
            parties_involved = self._extract_parties(text)
            key_directions = self._extract_directions(text)
            timelines = self._extract_timelines(text)
            
            # Extract additional structured information
            court_name = self._extract_court_name(text)
            amounts = self._extract_amounts(text)
            departments = self._extract_departments(text)
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score({
                'case_number': case_number,
                'case_title': case_title,
                'order_date': order_date,
                'parties_involved': parties_involved,
                'key_directions': key_directions,
                'timelines': timelines
            })
            
            extracted_data = {
                'case_number': case_number,
                'case_title': case_title,
                'order_date': order_date,
                'parties_involved': parties_involved,
                'key_directions': key_directions,
                'timelines': timelines,
                'court_name': court_name,
                'amounts': amounts,
                'departments': departments,
                'confidence_score': confidence_score,
                'extraction_metadata': {
                    'text_length': len(text),
                    'page_count': text_content.get('page_count', 0),
                    'extraction_method': text_content.get('extraction_method', 'unknown')
                }
            }
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error extracting information: {str(e)}")
            raise Exception(f"Information extraction failed: {str(e)}")
    
    def _extract_case_number(self, text: str) -> str:
        """Extract case number with highest confidence"""
        candidates = []
        
        for pattern in self.patterns['case_number']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0] if match[0] else match[1]
                candidates.append(match.strip())
        
        # Return the most likely case number (longest match with proper format)
        if candidates:
            # Prefer matches with proper case number format
            formatted_candidates = [c for c in candidates if re.search(r'[A-Z]{2,}\s*[/\-]\s*\d+', c, re.IGNORECASE)]
            if formatted_candidates:
                return max(formatted_candidates, key=len)
            return max(candidates, key=len)
        
        return ""
    
    def _extract_case_title(self, text: str) -> str:
        """Extract case title from the beginning of the document"""
        lines = text.split('\n')[:20]  # Check first 20 lines
        title_candidates = []
        
        for line in lines:
            line = line.strip()
            # Look for lines that contain "vs" or party names
            if len(line) > 20 and ('vs' in line.lower() or 'v.' in line.lower()):
                # Clean up the title
                title = re.sub(r'\s+', ' ', line)
                title = re.sub(r'^\d+\.\s*', '', title)  # Remove numbering
                if len(title) > 30:
                    title_candidates.append(title)
        
        return title_candidates[0] if title_candidates else ""
    
    def _extract_order_date(self, text: str) -> str:
        """Extract the most recent/order date"""
        dates = []
        
        for pattern in self.patterns['date']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        # Try to find dates near judgment/order keywords
        context_patterns = [
            r'(?:judgment|order|decree|dated|passed|pronounced)\s+(?:on\s+)?([^.!?\n]*\d{1,2}[-/]\d{1,2}[-/]\d{2,4}[^.!?\n]*)',
            r'([^.!?\n]*\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}[^.!?\n]*(?:judgment|order|decree))'
        ]
        
        for pattern in context_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        # Return the most likely date (prefer dates in judgment context)
        if dates:
            # Clean and format dates
            cleaned_dates = []
            for date in dates:
                cleaned = re.sub(r'\s+', ' ', date.strip())
                if len(cleaned) > 6:
                    cleaned_dates.append(cleaned)
            
            return cleaned_dates[0] if cleaned_dates else ""
        
        return ""
    
    def _extract_parties(self, text: str) -> str:
        """Extract parties involved"""
        parties = []
        
        for pattern in self.patterns['parties']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                party = match.strip()
                if len(party) > 3 and len(party) < 200:
                    parties.append(party)
        
        # Remove duplicates and format
        unique_parties = list(set(parties))
        return '; '.join(unique_parties[:5])  # Limit to top 5 parties
    
    def _extract_directions(self, text: str) -> str:
        """Extract key directions and orders"""
        directions = []
        
        for pattern in self.patterns['directions']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                direction = match.strip()
                if len(direction) > 10:
                    directions.append(direction)
        
        # Also look for sentences with action keywords
        sentences = sent_tokenize(text)
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in self.action_keywords['compliance']):
                if len(sentence) > 15 and len(sentence) < 300:
                    directions.append(sentence.strip())
        
        # Remove duplicates and format
        unique_directions = list(set(directions))
        return '; '.join(unique_directions[:10])  # Limit to top 10 directions
    
    def _extract_timelines(self, text: str) -> str:
        """Extract timelines and deadlines"""
        timelines = []
        
        for pattern in self.patterns['timeline']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                timeline = match.strip()
                if len(timeline) > 5:
                    timelines.append(timeline)
        
        # Also look for appeal periods
        for pattern in self.patterns['appeal']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                appeal_info = match.strip()
                if 'period' in appeal_info.lower() or 'within' in appeal_info.lower():
                    timelines.append(appeal_info)
        
        # Remove duplicates and format
        unique_timelines = list(set(timelines))
        return '; '.join(unique_timelines[:8])  # Limit to top 8 timelines
    
    def _extract_court_name(self, text: str) -> str:
        """Extract court name"""
        for pattern in self.patterns['court']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                return matches[0].strip()
        return ""
    
    def _extract_amounts(self, text: str) -> str:
        """Extract monetary amounts"""
        amounts = []
        
        for pattern in self.patterns['amount']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            amounts.extend(matches)
        
        # Remove duplicates and format
        unique_amounts = list(set(amounts))
        return '; '.join(unique_amounts[:5])  # Limit to top 5 amounts
    
    def _extract_departments(self, text: str) -> str:
        """Extract government departments mentioned"""
        departments = []
        
        for pattern in self.patterns['department']:
            matches = re.findall(pattern, text, re.IGNORECASE)
            departments.extend(matches)
        
        # Remove duplicates and format
        unique_departments = list(set(departments))
        return '; '.join(unique_departments[:5])  # Limit to top 5 departments
    
    def _calculate_confidence_score(self, extracted_data: Dict) -> float:
        """Calculate confidence score based on extraction quality"""
        score = 0.0
        total_fields = 0
        
        # Weight different fields differently
        field_weights = {
            'case_number': 0.2,
            'case_title': 0.15,
            'order_date': 0.15,
            'parties_involved': 0.15,
            'key_directions': 0.2,
            'timelines': 0.15
        }
        
        for field, weight in field_weights.items():
            total_fields += weight
            value = extracted_data.get(field, '')
            
            if value:
                # Check quality of extraction
                if field == 'case_number':
                    # High confidence if proper format
                    if re.search(r'[A-Z]{2,}\s*[/\-]\s*\d+', value, re.IGNORECASE):
                        score += weight
                    elif len(value) > 5:
                        score += weight * 0.7
                        
                elif field == 'order_date':
                    # High confidence if proper date format
                    if re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', value):
                        score += weight
                    elif re.search(r'(?:January|February|March|April|May|June|July|August|September|October|November|December)', value, re.IGNORECASE):
                        score += weight * 0.8
                        
                elif field in ['parties_involved', 'key_directions', 'timelines']:
                    # Confidence based on length and content
                    if len(value) > 50:
                        score += weight * 0.9
                    elif len(value) > 20:
                        score += weight * 0.6
                    else:
                        score += weight * 0.3
                        
                elif field == 'case_title':
                    if len(value) > 30 and 'vs' in value.lower():
                        score += weight
                    elif len(value) > 20:
                        score += weight * 0.7
        
        # Normalize score
        if total_fields > 0:
            score = score / total_fields
        
        return round(score, 3)
