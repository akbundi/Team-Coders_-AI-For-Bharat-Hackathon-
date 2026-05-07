#!/usr/bin/env python3
"""
Setup script for Court Judgment Processing System
Initializes database and creates sample data for testing
"""

import os
import sys
from datetime import datetime, timedelta
import json
import uuid
from app import app, db, Judgment, ActionItem
from ai_extractor import AIExtractor
from action_planner import ActionPlanner

def create_database():
    """Create database tables"""
    print("Creating database tables...")
    with app.app_context():
        db.create_all()
    print("Database tables created successfully!")

def create_sample_judgment():
    """Create a sample judgment for testing"""
    print("Creating sample judgment...")
    
    with app.app_context():
        # Check if sample already exists
        existing = Judgment.query.filter_by(filename='sample_judgment.pdf').first()
        if existing:
            print("Sample judgment already exists!")
            return
        
        # Create sample judgment
        judgment = Judgment(
            filename='sample_judgment.pdf',
            status='verified',
            case_number='WP(C) No. 1234/2023',
            case_title='State of Maharashtra vs. John Doe - Environmental Compliance Case',
            order_date='15 March 2023',
            parties_involved='Petitioner: State of Maharashtra; Respondent: John Doe Manufacturing Unit',
            key_directions='The respondent shall comply with environmental regulations within 30 days; The Pollution Control Board shall monitor compliance; The respondent shall pay a penalty of Rs. 50,000 for violations',
            timelines='Compliance period: 30 days from date of order; Appeal period: 90 days; Monitoring: Quarterly',
            verified_by='System Administrator',
            verification_date=datetime.utcnow() - timedelta(days=5),
            verification_notes='Sample judgment for system testing purposes'
        )
        
        # Create sample extracted data
        extracted_data = {
            'case_number': 'WP(C) No. 1234/2023',
            'case_title': 'State of Maharashtra vs. John Doe - Environmental Compliance Case',
            'order_date': '15 March 2023',
            'parties_involved': 'Petitioner: State of Maharashtra; Respondent: John Doe Manufacturing Unit',
            'key_directions': 'The respondent shall comply with environmental regulations within 30 days; The Pollution Control Board shall monitor compliance; The respondent shall pay a penalty of Rs. 50,000 for violations',
            'timelines': 'Compliance period: 30 days from date of order; Appeal period: 90 days; Monitoring: Quarterly',
            'court_name': 'Bombay High Court',
            'amounts': 'Rs. 50,000',
            'departments': 'Pollution Control Board; Environmental Department',
            'confidence_score': 0.85
        }
        
        # Create sample action plan
        action_plan = {
            'actions': [
                {
                    'type': 'compliance',
                    'description': 'Ensure compliance with environmental regulations within 30 days',
                    'department': 'Pollution Control Board',
                    'priority': 'high',
                    'deadline': 'within 30 days',
                    'source_text': 'The respondent shall comply with environmental regulations within 30 days',
                    'action_category': 'compliance'
                },
                {
                    'type': 'compliance',
                    'description': 'Pay penalty of Rs. 50,000 for environmental violations',
                    'department': 'Revenue Department',
                    'priority': 'medium',
                    'deadline': 'within 45 days',
                    'source_text': 'The respondent shall pay a penalty of Rs. 50,000 for violations',
                    'action_category': 'financial'
                },
                {
                    'type': 'reporting',
                    'description': 'Monitor quarterly compliance with environmental regulations',
                    'department': 'Pollution Control Board',
                    'priority': 'low',
                    'deadline': 'quarterly',
                    'source_text': 'The Pollution Control Board shall monitor compliance',
                    'action_category': 'monitoring'
                },
                {
                    'type': 'appeal',
                    'description': 'Consider filing appeal against the judgment within limitation period',
                    'department': 'Legal Department',
                    'priority': 'high',
                    'deadline': 'within 90 days',
                    'source_text': 'Appeal period: 90 days',
                    'action_category': 'legal_review'
                }
            ],
            'summary': 'Generated 4 action items from the court judgment. 2 high-priority actions require immediate attention. Actions include: 2 compliance, 1 reporting, 1 appeal.',
            'recommendations': [
                'Immediate attention required for high-priority compliance actions',
                'Legal Department should review appeal options within limitation period',
                'Pollution Control Board to establish monitoring mechanism'
            ],
            'total_actions': 4,
            'high_priority_actions': 2,
            'medium_priority_actions': 1,
            'low_priority_actions': 1,
            'generation_metadata': {
                'confidence_score': 0.85,
                'extraction_quality': 'high',
                'generated_at': datetime.now().isoformat()
            }
        }
        
        judgment.extracted_data = json.dumps(extracted_data)
        judgment.action_plan = json.dumps(action_plan)
        judgment.confidence_score = 0.85
        
        db.session.add(judgment)
        db.session.commit()
        
        # Create action items
        for action_data in action_plan['actions']:
            action_item = ActionItem(
                judgment_id=judgment.id,
                action_type=action_data['type'],
                description=action_data['description'],
                responsible_department=action_data['department'],
                deadline=action_data['deadline'],
                priority=action_data['priority'],
                status='pending'
            )
            db.session.add(action_item)
        
        db.session.commit()
        print("Sample judgment created successfully!")

def create_additional_samples():
    """Create additional sample judgments for testing"""
    print("Creating additional sample judgments...")
    
    with app.app_context():
        # Sample 2: Land Acquisition Case
        judgment2 = Judgment(
            filename='land_acquisition_case.pdf',
            status='verified',
            case_number='RA No. 5678/2023',
            case_title='Railway Land Acquisition vs. Property Owners Association',
            order_date='20 April 2023',
            parties_involved='Petitioner: Indian Railways; Respondent: Property Owners Association',
            key_directions='Railways shall pay compensation as per latest market rates; District Collector shall supervise compensation distribution; Land acquisition to be completed within 60 days',
            timelines='Compensation payment: 30 days; Land acquisition: 60 days; Appeal period: 90 days',
            verified_by='Legal Officer',
            verification_date=datetime.utcnow() - timedelta(days=3),
            verification_notes='Land acquisition case with compensation directives'
        )
        
        extracted_data2 = {
            'case_number': 'RA No. 5678/2023',
            'case_title': 'Railway Land Acquisition vs. Property Owners Association',
            'order_date': '20 April 2023',
            'parties_involved': 'Petitioner: Indian Railways; Respondent: Property Owners Association',
            'key_directions': 'Railways shall pay compensation as per latest market rates; District Collector shall supervise compensation distribution; Land acquisition to be completed within 60 days',
            'timelines': 'Compensation payment: 30 days; Land acquisition: 60 days; Appeal period: 90 days',
            'court_name': 'District Court',
            'amounts': 'As per market rates',
            'departments': 'Revenue Department; District Administration',
            'confidence_score': 0.78
        }
        
        action_plan2 = {
            'actions': [
                {
                    'type': 'compliance',
                    'description': 'Pay compensation as per latest market rates to affected property owners',
                    'department': 'Revenue Department',
                    'priority': 'high',
                    'deadline': 'within 30 days',
                    'source_text': 'Railways shall pay compensation as per latest market rates',
                    'action_category': 'financial'
                },
                {
                    'type': 'compliance',
                    'description': 'Supervise compensation distribution process',
                    'department': 'District Administration',
                    'priority': 'high',
                    'deadline': 'within 45 days',
                    'source_text': 'District Collector shall supervise compensation distribution',
                    'action_category': 'supervision'
                },
                {
                    'type': 'compliance',
                    'description': 'Complete land acquisition process',
                    'department': 'Revenue Department',
                    'priority': 'medium',
                    'deadline': 'within 60 days',
                    'source_text': 'Land acquisition to be completed within 60 days',
                    'action_category': 'implementation'
                }
            ],
            'summary': 'Generated 3 action items from the land acquisition judgment. 2 high-priority actions require immediate attention. Actions include: 3 compliance.',
            'recommendations': [
                'Immediate attention required for compensation payment',
                'District Collector to oversee fair distribution',
                'Revenue Department to expedite land acquisition'
            ],
            'total_actions': 3,
            'high_priority_actions': 2,
            'medium_priority_actions': 1,
            'low_priority_actions': 0,
            'generation_metadata': {
                'confidence_score': 0.78,
                'extraction_quality': 'medium',
                'generated_at': datetime.now().isoformat()
            }
        }
        
        judgment2.extracted_data = json.dumps(extracted_data2)
        judgment2.action_plan = json.dumps(action_plan2)
        judgment2.confidence_score = 0.78
        
        db.session.add(judgment2)
        db.session.commit()
        
        # Create action items for second judgment
        for action_data in action_plan2['actions']:
            action_item = ActionItem(
                judgment_id=judgment2.id,
                action_type=action_data['type'],
                description=action_data['description'],
                responsible_department=action_data['department'],
                deadline=action_data['deadline'],
                priority=action_data['priority'],
                status='pending'
            )
            db.session.add(action_item)
        
        db.session.commit()
        print("Additional sample judgments created successfully!")

def verify_setup():
    """Verify that setup was successful"""
    print("\nVerifying setup...")
    
    with app.app_context():
        judgments = Judgment.query.all()
        actions = ActionItem.query.all()
        
        print(f"✓ Database initialized with {len(judgments)} judgments")
        print(f"✓ Created {len(actions)} action items")
        
        for judgment in judgments:
            print(f"  - {judgment.case_title} ({judgment.case_number})")
        
        print("\n✓ Setup completed successfully!")
        print("\nYou can now start the application with:")
        print("  python app.py")
        print("\nThen visit: http://localhost:5000")

def main():
    """Main setup function"""
    print("=" * 60)
    print("Court Judgment Processing System - Setup")
    print("=" * 60)
    
    try:
        # Create necessary directories
        directories = ['uploads', 'logs', 'instance', 'static/css', 'static/js', 'templates']
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
        
        print("✓ Directories created")
        
        # Create database
        create_database()
        
        # Create sample data
        create_sample_judgment()
        create_additional_samples()
        
        # Verify setup
        verify_setup()
        
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
