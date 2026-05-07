from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import os
from werkzeug.utils import secure_filename
import fitz  # PyMuPDF
import re
import uuid
from datetime import datetime
import json
import nltk

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('tokenizers/punkt_tab')
except Exception as e:
    nltk.download('punkt')
    nltk.download('punkt_tab')

app = Flask(__name__)
CORS(app)

# Configure database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///court_judgments.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

db = SQLAlchemy(app)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database Models
class Judgment(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='uploaded')  # uploaded, processed, verified, rejected
    
    # Extracted information
    case_number = db.Column(db.Text)
    case_title = db.Column(db.Text)
    order_date = db.Column(db.Text)
    parties_involved = db.Column(db.Text)
    key_directions = db.Column(db.Text)
    timelines = db.Column(db.Text)
    
    # AI processing
    extracted_data = db.Column(db.Text)  # JSON
    action_plan = db.Column(db.Text)  # JSON
    confidence_score = db.Column(db.Float)
    
    # Verification
    verified_by = db.Column(db.String(255))
    verification_date = db.Column(db.DateTime)
    verification_notes = db.Column(db.Text)

class ActionItem(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    judgment_id = db.Column(db.String(36), db.ForeignKey('judgment.id'), nullable=False)
    action_type = db.Column(db.String(100))  # compliance, appeal, consideration
    description = db.Column(db.Text, nullable=False)
    responsible_department = db.Column(db.String(255))
    deadline = db.Column(db.String(100))
    priority = db.Column(db.String(20))  # high, medium, low
    status = db.Column(db.String(50), default='pending')
    created_date = db.Column(db.DateTime, default=datetime.utcnow)

# Import processing modules
from pdf_processor import PDFProcessor
from ai_extractor import AIExtractor
from action_planner import ActionPlanner

# Initialize processors
pdf_processor = PDFProcessor()
ai_extractor = AIExtractor()
action_planner = ActionPlanner()

@app.route('/')
def index():
    return render_template('home.html')

@app.route('/upload')
def upload():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.lower().endswith('.pdf'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Create judgment record
        judgment = Judgment(filename=filename)
        db.session.add(judgment)
        db.session.commit()
        
        try:
            # Process PDF
            text_content = pdf_processor.extract_text(filepath)
            
            # Extract information using AI
            extracted_data = ai_extractor.extract_information(text_content)
            
            # Generate action plan
            action_plan = action_planner.generate_action_plan(extracted_data)
            
            # Update judgment record
            judgment.extracted_data = json.dumps(extracted_data)
            judgment.action_plan = json.dumps(action_plan)
            judgment.confidence_score = extracted_data.get('confidence_score', 0.0)
            judgment.status = 'processed'
            
            # Save extracted fields
            judgment.case_number = extracted_data.get('case_number', '')
            judgment.case_title = extracted_data.get('case_title', '')
            judgment.order_date = extracted_data.get('order_date', '')
            judgment.parties_involved = extracted_data.get('parties_involved', '')
            judgment.key_directions = extracted_data.get('key_directions', '')
            judgment.timelines = extracted_data.get('timelines', '')
            
            db.session.commit()
            
            return jsonify({
                'judgment_id': judgment.id,
                'status': 'success',
                'extracted_data': extracted_data,
                'action_plan': action_plan
            })
            
        except Exception as e:
            judgment.status = 'error'
            db.session.commit()
            return jsonify({'error': f'Processing failed: {str(e)}'}), 500
    
    return jsonify({'error': 'Invalid file format. Please upload a PDF file.'}), 400

@app.route('/judgments')
def get_judgments():
    judgments = Judgment.query.filter_by(status='verified').order_by(Judgment.verification_date.desc()).all()
    
    result = []
    for judgment in judgments:
        action_items = ActionItem.query.filter_by(judgment_id=judgment.id).all()
        
        result.append({
            'id': judgment.id,
            'filename': judgment.filename,
            'case_number': judgment.case_number,
            'case_title': judgment.case_title,
            'order_date': judgment.order_date,
            'verification_date': judgment.verification_date.isoformat() if judgment.verification_date else None,
            'action_items': [
                {
                    'id': item.id,
                    'action_type': item.action_type,
                    'description': item.description,
                    'responsible_department': item.responsible_department,
                    'deadline': item.deadline,
                    'priority': item.priority,
                    'status': item.status
                }
                for item in action_items
            ]
        })
    
    return jsonify(result)

@app.route('/judgment/<judgment_id>')
def get_judgment(judgment_id):
    judgment = Judgment.query.get_or_404(judgment_id)
    
    return jsonify({
        'id': judgment.id,
        'filename': judgment.filename,
        'status': judgment.status,
        'case_number': judgment.case_number,
        'case_title': judgment.case_title,
        'order_date': judgment.order_date,
        'parties_involved': judgment.parties_involved,
        'key_directions': judgment.key_directions,
        'timelines': judgment.timelines,
        'extracted_data': json.loads(judgment.extracted_data) if judgment.extracted_data else None,
        'action_plan': json.loads(judgment.action_plan) if judgment.action_plan else None,
        'confidence_score': judgment.confidence_score,
        'verified_by': judgment.verified_by,
        'verification_date': judgment.verification_date.isoformat() if judgment.verification_date else None,
        'verification_notes': judgment.verification_notes
    })

@app.route('/verify/<judgment_id>', methods=['POST'])
def verify_judgment(judgment_id):
    judgment = Judgment.query.get_or_404(judgment_id)
    data = request.get_json()
    
    action = data.get('action')  # approve, edit, reject
    
    if action == 'approve':
        judgment.status = 'verified'
        judgment.verified_by = data.get('verified_by', 'System User')
        judgment.verification_date = datetime.utcnow()
        judgment.verification_notes = data.get('notes', '')
        
        # Create action items from action plan
        if judgment.action_plan:
            action_plan = json.loads(judgment.action_plan)
            for action_item in action_plan.get('actions', []):
                item = ActionItem(
                    judgment_id=judgment.id,
                    action_type=action_item.get('type'),
                    description=action_item.get('description'),
                    responsible_department=action_item.get('department'),
                    deadline=action_item.get('deadline'),
                    priority=action_item.get('priority', 'medium')
                )
                db.session.add(item)
        
        db.session.commit()
        return jsonify({'status': 'approved'})
        
    elif action == 'edit':
        # Update with edited data
        judgment.extracted_data = json.dumps(data.get('extracted_data', {}))
        judgment.action_plan = json.dumps(data.get('action_plan', {}))
        judgment.case_number = data.get('case_number', judgment.case_number)
        judgment.case_title = data.get('case_title', judgment.case_title)
        judgment.order_date = data.get('order_date', judgment.order_date)
        judgment.parties_involved = data.get('parties_involved', judgment.parties_involved)
        judgment.key_directions = data.get('key_directions', judgment.key_directions)
        judgment.timelines = data.get('timelines', judgment.timelines)
        
        db.session.commit()
        return jsonify({'status': 'updated'})
        
    elif action == 'reject':
        judgment.status = 'rejected'
        judgment.verification_notes = data.get('notes', '')
        db.session.commit()
        return jsonify({'status': 'rejected'})
    
    return jsonify({'error': 'Invalid action'}), 400

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/verification')
def verification():
    judgment_id = request.args.get('judgment_id')
    return render_template('verification.html', judgment_id=judgment_id)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
