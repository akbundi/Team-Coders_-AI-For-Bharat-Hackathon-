import re
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ActionPlanner:
    def __init__(self):
        self._setup_action_patterns()
        self._setup_department_mapping()
        
    def _setup_action_patterns(self):
        """Setup patterns for identifying different types of actions"""
        self.action_patterns = {
            'compliance': {
                'keywords': [
                    'comply', 'implement', 'execute', 'follow', 'adhere', 'observe',
                    'pay', 'deposit', 'refund', 'compensate', 'reimburse', 'release',
                    'grant', 'issue', 'provide', 'furnish', 'deliver', 'hand over'
                ],
                'urgency_indicators': [
                    'immediately', 'forthwith', 'without delay', 'promptly',
                    'within days', 'urgent', 'expeditiously'
                ],
                'patterns': [
                    r'(?:shall|must|is\s+required\s+to)\s+([^.!?]*comply[^.!?]*[.!?])',
                    r'(?:directed|ordered)\s+that\s+([^.!?]*[.!?])',
                    r'(?:is\s+hereby\s+)?(?:directed|ordered)\s+to\s+([^.!?]*[.!?])'
                ]
            },
            'appeal': {
                'keywords': [
                    'appeal', 'revision', 'review', 'challenge', 'contested',
                    'appealable', 'revisionable', 'reviewable', 'aggrieved'
                ],
                'time_patterns': [
                    r'(?:period|time)\s+of\s+(\d+)\s+(days|months|weeks|years)',
                    r'within\s+(\d+)\s+(days|months|weeks|years)',
                    r'limitation\s+period\s+of\s+(\d+)\s+(days|months|weeks|years)'
                ],
                'patterns': [
                    r'(?:appeal|revision|review)\s+(?:may|shall|can)\s+be\s+([^.!?]*[.!?])',
                    r'(?:any\s+)?(?:appeal|revision|review)\s+(?:against|from)\s+([^.!?]*[.!?])'
                ]
            },
            'consideration': {
                'keywords': [
                    'consider', 'examine', 'investigate', 'inquire', 'look into',
                    'study', 'analyze', 'evaluate', 'assess', 'determine',
                    'decide', 'pass orders', 'take decision'
                ],
                'patterns': [
                    r'(?:is\s+required\s+to|shall)\s+([^.!?]*consider[^.!?]*[.!?])',
                    r'(?:directed|ordered)\s+to\s+([^.!?]*examine[^.!?]*[.!?])',
                    r'(?:shall\s+be\s+)?(?:examined|considered|investigated)\s+([^.!?]*[.!?])'
                ]
            },
            'reporting': {
                'keywords': [
                    'report', 'submit', 'file', 'furnish', 'provide', 'intimate',
                    'inform', 'notify', 'communicate', 'forward', 'transmit'
                ],
                'patterns': [
                    r'(?:shall|must)\s+([^.!?]*report[^.!?]*[.!?])',
                    r'(?:directed|ordered)\s+to\s+([^.!?]*submit[^.!?]*[.!?])',
                    r'(?:is\s+required\s+to)\s+([^.!?]*inform[^.!?]*[.!?])'
                ]
            }
        }
        
        # Priority mapping
        self.priority_mapping = {
            'immediately': 'high',
            'forthwith': 'high',
            'without delay': 'high',
            'urgent': 'high',
            'within 15 days': 'high',
            'within 30 days': 'medium',
            'within 60 days': 'medium',
            'within 90 days': 'low',
            'within 3 months': 'medium',
            'within 6 months': 'low'
        }
    
    def _setup_department_mapping(self):
        """Setup mapping for identifying responsible departments"""
        self.department_mapping = {
            'revenue': ['Revenue Department', 'District Collector', 'Tahsildar', 'Revenue Officer'],
            'police': ['Police Department', 'Commissioner of Police', 'Superintendent of Police', 'Station House Officer'],
            'education': ['Education Department', 'Director of Education', 'School Education'],
            'health': ['Health Department', 'Director of Health Services', 'Chief Medical Officer'],
            'public_works': ['Public Works Department', 'PWD', 'Chief Engineer', 'Executive Engineer'],
            'municipal': ['Municipal Corporation', 'Municipality', 'Mayor', 'Commissioner'],
            'legal': ['Legal Department', 'Law Department', 'Government Pleader', 'Public Prosecutor'],
            'finance': ['Finance Department', 'Treasury', 'Accountant General', 'Chief Financial Officer'],
            'administrative': ['General Administration', 'Secretary', 'Under Secretary', 'Section Officer'],
            'forest': ['Forest Department', 'Chief Conservator of Forests', 'Forest Officer'],
            'agriculture': ['Agriculture Department', 'Director of Agriculture', 'Agricultural Officer'],
            'social_welfare': ['Social Welfare Department', 'Director of Social Welfare'],
            'home': ['Home Department', 'Home Secretary'],
            'personnel': ['Personnel Department', 'Director of Personnel'],
            'planning': ['Planning Department', 'Planning Commission'],
            'district_administration': ['District Administration', 'District Collector', 'District Magistrate']
        }
        
        # Keywords for department identification
        self.department_keywords = {
            'revenue': ['land', 'property', 'tax', 'revenue', 'survey', 'registration', 'stamp duty'],
            'police': ['police', 'crime', 'investigation', 'fir', 'complaint', 'law and order'],
            'education': ['education', 'school', 'college', 'university', 'student', 'teacher'],
            'health': ['health', 'medical', 'hospital', 'doctor', 'treatment', 'medicine'],
            'public_works': ['road', 'building', 'construction', 'maintenance', 'infrastructure', 'pwd'],
            'municipal': ['municipal', 'corporation', 'council', 'water supply', 'sanitation'],
            'legal': ['legal', 'law', 'court', 'advocate', 'prosecution', 'pleader'],
            'finance': ['finance', 'budget', 'fund', 'money', 'payment', 'account'],
            'administrative': ['administration', 'secretary', 'office', 'procedure'],
            'forest': ['forest', 'tree', 'wildlife', 'environment', 'conservation'],
            'agriculture': ['agriculture', 'farm', 'crop', 'irrigation', 'farmer'],
            'social_welfare': ['welfare', 'social', 'pension', 'poverty', 'relief'],
            'home': ['home', 'security', 'internal', 'governance'],
            'personnel': ['personnel', 'staff', 'employee', 'service', 'appointment'],
            'planning': ['planning', 'development', 'scheme', 'project', 'plan']
        }
    
    def generate_action_plan(self, extracted_data: Dict) -> Dict:
        """
        Generate structured action plan from extracted data
        """
        try:
            actions = []
            
            # Extract key information
            key_directions = extracted_data.get('key_directions', '')
            timelines = extracted_data.get('timelines', '')
            departments = extracted_data.get('departments', '')
            case_title = extracted_data.get('case_title', '')
            order_date = extracted_data.get('order_date', '')
            
            # Generate compliance actions
            compliance_actions = self._generate_compliance_actions(key_directions, departments)
            actions.extend(compliance_actions)
            
            # Generate appeal actions
            appeal_actions = self._generate_appeal_actions(timelines, case_title)
            actions.extend(appeal_actions)
            
            # Generate consideration actions
            consideration_actions = self._generate_consideration_actions(key_directions, departments)
            actions.extend(consideration_actions)
            
            # Generate reporting actions
            reporting_actions = self._generate_reporting_actions(key_directions, departments)
            actions.extend(reporting_actions)
            
            # Calculate deadlines based on order date and timelines
            actions = self._calculate_deadlines(actions, order_date, timelines)
            
            # Assign priorities
            actions = self._assign_priorities(actions, key_directions)
            
            # Generate summary and recommendations
            summary = self._generate_summary(actions, extracted_data)
            recommendations = self._generate_recommendations(actions, extracted_data)
            
            action_plan = {
                'actions': actions,
                'summary': summary,
                'recommendations': recommendations,
                'total_actions': len(actions),
                'high_priority_actions': len([a for a in actions if a.get('priority') == 'high']),
                'medium_priority_actions': len([a for a in actions if a.get('priority') == 'medium']),
                'low_priority_actions': len([a for a in actions if a.get('priority') == 'low']),
                'generation_metadata': {
                    'confidence_score': extracted_data.get('confidence_score', 0.0),
                    'extraction_quality': self._assess_extraction_quality(extracted_data),
                    'generated_at': datetime.now().isoformat()
                }
            }
            
            return action_plan
            
        except Exception as e:
            logger.error(f"Error generating action plan: {str(e)}")
            raise Exception(f"Action plan generation failed: {str(e)}")
    
    def _generate_compliance_actions(self, key_directions: str, departments: str) -> List[Dict]:
        """Generate compliance-related actions"""
        actions = []
        
        if not key_directions:
            return actions
        
        # Split directions into sentences
        sentences = re.split(r'[.!?]+', key_directions)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 10:
                continue
            
            # Check if sentence contains compliance keywords
            if any(keyword in sentence.lower() for keyword in self.action_patterns['compliance']['keywords']):
                
                # Identify responsible department
                department = self._identify_responsible_department(sentence, departments)
                
                action = {
                    'type': 'compliance',
                    'description': sentence,
                    'department': department,
                    'priority': 'medium',  # Will be updated later
                    'deadline': None,  # Will be calculated later
                    'source_text': sentence,
                    'action_category': self._categorize_action(sentence)
                }
                
                actions.append(action)
        
        return actions
    
    def _generate_appeal_actions(self, timelines: str, case_title: str) -> List[Dict]:
        """Generate appeal-related actions"""
        actions = []
        
        # Check for appeal information in timelines
        if timelines and any(keyword in timelines.lower() for keyword in self.action_patterns['appeal']['keywords']):
            
            # Extract appeal period
            appeal_period = self._extract_appeal_period(timelines)
            
            action = {
                'type': 'appeal',
                'description': f"Consider filing appeal against the judgment in: {case_title}",
                'department': 'Legal Department',
                'priority': 'high' if appeal_period and '30' in appeal_period else 'medium',
                'deadline': appeal_period,
                'source_text': timelines,
                'action_category': 'legal_review'
            }
            
            actions.append(action)
        
        return actions
    
    def _generate_consideration_actions(self, key_directions: str, departments: str) -> List[Dict]:
        """Generate consideration/examination actions"""
        actions = []
        
        if not key_directions:
            return actions
        
        sentences = re.split(r'[.!?]+', key_directions)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 10:
                continue
            
            # Check for consideration keywords
            if any(keyword in sentence.lower() for keyword in self.action_patterns['consideration']['keywords']):
                
                department = self._identify_responsible_department(sentence, departments)
                
                action = {
                    'type': 'consideration',
                    'description': sentence,
                    'department': department,
                    'priority': 'medium',
                    'deadline': None,
                    'source_text': sentence,
                    'action_category': 'review_analysis'
                }
                
                actions.append(action)
        
        return actions
    
    def _generate_reporting_actions(self, key_directions: str, departments: str) -> List[Dict]:
        """Generate reporting-related actions"""
        actions = []
        
        if not key_directions:
            return actions
        
        sentences = re.split(r'[.!?]+', key_directions)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 10:
                continue
            
            # Check for reporting keywords
            if any(keyword in sentence.lower() for keyword in self.action_patterns['reporting']['keywords']):
                
                department = self._identify_responsible_department(sentence, departments)
                
                action = {
                    'type': 'reporting',
                    'description': sentence,
                    'department': department,
                    'priority': 'medium',
                    'deadline': None,
                    'source_text': sentence,
                    'action_category': 'information_submission'
                }
                
                actions.append(action)
        
        return actions
    
    def _identify_responsible_department(self, sentence: str, mentioned_departments: str) -> str:
        """Identify the most appropriate department for an action"""
        
        # First check if specific departments are mentioned
        if mentioned_departments:
            dept_list = [d.strip() for d in mentioned_departments.split(';')]
            if dept_list and len(dept_list[0]) > 0:
                return dept_list[0]
        
        # Use keyword matching to identify department
        sentence_lower = sentence.lower()
        
        for dept_type, keywords in self.department_keywords.items():
            if any(keyword in sentence_lower for keyword in keywords):
                departments = self.department_mapping.get(dept_type, [])
                if departments:
                    return departments[0]  # Return the primary department
        
        # Default based on action type
        if any(keyword in sentence_lower for keyword in self.action_patterns['appeal']['keywords']):
            return 'Legal Department'
        elif any(keyword in sentence_lower for keyword in self.action_patterns['compliance']['keywords']):
            return 'Administrative Department'
        else:
            return 'General Administration'
    
    def _categorize_action(self, sentence: str) -> str:
        """Categorize action based on content"""
        sentence_lower = sentence.lower()
        
        if any(word in sentence_lower for word in ['pay', 'deposit', 'refund', 'compensate', 'amount']):
            return 'financial'
        elif any(word in sentence_lower for word in ['implement', 'execute', 'carry out']):
            return 'implementation'
        elif any(word in sentence_lower for word in ['provide', 'issue', 'furnish', 'supply']):
            return 'provision'
        elif any(word in sentence_lower for word in ['appoint', 'nominate', 'designate']):
            return 'appointment'
        else:
            return 'general'
    
    def _extract_appeal_period(self, timelines: str) -> str:
        """Extract appeal period from timelines"""
        if not timelines:
            return None
        
        # Look for time patterns
        for pattern in self.action_patterns['appeal']['time_patterns']:
            matches = re.findall(pattern, timelines, re.IGNORECASE)
            if matches:
                number, unit = matches[0]
                return f"within {number} {unit}"
        
        return None
    
    def _calculate_deadlines(self, actions: List[Dict], order_date: str, timelines: str) -> List[Dict]:
        """Calculate specific deadlines for actions"""
        for action in actions:
            # Use existing deadline if available
            if action.get('deadline'):
                continue
            
            # Calculate based on action type and priority
            if action['priority'] == 'high':
                action['deadline'] = 'within 30 days'
            elif action['priority'] == 'medium':
                action['deadline'] = 'within 60 days'
            else:
                action['deadline'] = 'within 90 days'
        
        return actions
    
    def _assign_priorities(self, actions: List[Dict], key_directions: str) -> List[Dict]:
        """Assign priorities to actions based on urgency indicators"""
        
        for action in actions:
            description = action['description'].lower()
            
            # Check for urgency indicators
            for indicator in self.action_patterns['compliance']['urgency_indicators']:
                if indicator in description:
                    action['priority'] = 'high'
                    break
            
            # Check for specific time constraints
            if 'within 15' in description or 'within 30' in description:
                action['priority'] = 'high'
            elif 'within 60' in description:
                action['priority'] = 'medium'
            
            # Appeal actions are generally high priority
            if action['type'] == 'appeal':
                action['priority'] = 'high'
        
        return actions
    
    def _generate_summary(self, actions: List[Dict], extracted_data: Dict) -> str:
        """Generate summary of action plan"""
        total_actions = len(actions)
        high_priority = len([a for a in actions if a.get('priority') == 'high'])
        
        summary = f"Generated {total_actions} action items from the court judgment. "
        
        if high_priority > 0:
            summary += f"{high_priority} high-priority actions require immediate attention. "
        
        # Identify main action types
        action_types = [a['type'] for a in actions]
        type_counts = {}
        for action_type in action_types:
            type_counts[action_type] = type_counts.get(action_type, 0) + 1
        
        main_types = [f"{count} {action_type}" for action_type, count in type_counts.items() if count > 0]
        if main_types:
            summary += f"Actions include: {', '.join(main_types)}."
        
        return summary
    
    def _generate_recommendations(self, actions: List[Dict], extracted_data: Dict) -> List[str]:
        """Generate recommendations based on action plan"""
        recommendations = []
        
        high_priority_actions = [a for a in actions if a.get('priority') == 'high']
        
        if high_priority_actions:
            recommendations.append("Immediate attention required for high-priority compliance actions")
        
        appeal_actions = [a for a in actions if a['type'] == 'appeal']
        if appeal_actions:
            recommendations.append("Legal Department should review appeal options within limitation period")
        
        compliance_actions = [a for a in actions if a['type'] == 'compliance']
        if len(compliance_actions) > 3:
            recommendations.append("Multiple compliance actions identified - consider creating implementation timeline")
        
        # Check confidence score
        confidence = extracted_data.get('confidence_score', 0.0)
        if confidence < 0.7:
            recommendations.append("Low confidence score detected - manual verification recommended")
        
        return recommendations
    
    def _assess_extraction_quality(self, extracted_data: Dict) -> str:
        """Assess the quality of data extraction"""
        confidence = extracted_data.get('confidence_score', 0.0)
        
        if confidence >= 0.8:
            return 'high'
        elif confidence >= 0.6:
            return 'medium'
        else:
            return 'low'
