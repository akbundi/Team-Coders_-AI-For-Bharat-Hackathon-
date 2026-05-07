# Court Judgment Processing System

An AI-powered system for processing court judgments, extracting key information, and generating verified action plans for government departments.

## Features

### 🤖 AI-Powered Processing
- **PDF Text Extraction**: Advanced text extraction from court judgment PDFs using multiple methods
- **Information Extraction**: AI-based extraction of case details, parties, directions, and timelines
- **Action Plan Generation**: Automatic generation of structured action plans with priorities and deadlines
- **Confidence Scoring**: Real-time confidence assessment for extracted information

### 👥 Human Verification
- **Interactive Verification Interface**: Side-by-side comparison of original text and extracted data
- **Source Highlighting**: Visual highlighting of extracted information sources
- **Edit & Approve Workflow**: Complete verification workflow with approval, editing, and rejection options
- **Audit Trail**: Complete tracking of verification decisions and notes

### 📊 Dashboard & Analytics
- **Real-time Dashboard**: Comprehensive view of verified action plans
- **Department-wise Views**: Filter and view actions by responsible departments
- **Priority Management**: Visual indicators for high, medium, and low priority actions
- **Status Tracking**: Track pending, in-progress, and completed actions
- **Analytics**: Charts and statistics for action distribution and trends

## System Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   PDF Upload    │───▶│   AI Processor   │───▶│  Verification   │
│                 │    │                  │    │   Interface     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                                        │
                                                        ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│    Database     │◀───│  Action Planner  │◀───│   Human Review  │
│                 │    │                  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                                        │
                                                        ▼
                                              ┌─────────────────┐
                                              │   Dashboard     │
                                              │                 │
                                              └─────────────────┘
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Quick Start

1. **Clone or download the project**
   ```bash
   cd "Court_judgment_processing_system"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run setup script**
   ```bash
   python setup.py
   ```
   This will:
   - Create necessary directories
   - Initialize the database
   - Create sample data for testing

4. **Start the application**
   ```bash
   python app.py
   ```

5. **Access the system**
   Open your browser and go to: `http://localhost:5000`

## Usage Guide

### 1. Upload Court Judgment
- Navigate to the Upload page
- Drag and drop or browse to select a PDF file
- System will automatically process the file

### 2. Review Extracted Information
- Verify case details, parties, and directions
- Check confidence scores
- Edit any incorrect information

### 3. Review Action Plan
- Examine generated action items
- Check priorities and deadlines
- Verify responsible departments

### 4. Human Verification
- Review all extracted information
- Add verification notes
- Approve, edit, or reject the processing

### 5. Dashboard Management
- View all verified action plans
- Filter by department, priority, or status
- Update action statuses
- Monitor overdue actions

## File Structure

```
Court_judgment_processing_system/
├── app.py                 # Main Flask application
├── pdf_processor.py        # PDF text extraction module
├── ai_extractor.py        # AI-based information extraction
├── action_planner.py      # Action plan generation logic
├── setup.py              # Database setup and initialization
├── requirements.txt       # Python dependencies
├── README.md            # This file
├── templates/           # HTML templates
│   ├── index.html       # Upload and processing interface
│   ├── verification.html # Human verification interface
│   └── dashboard.html   # Dashboard and analytics
├── uploads/             # Uploaded PDF files
├── static/              # Static assets
└── court_judgments.db   # SQLite database
```

## API Endpoints

### File Processing
- `POST /upload` - Upload and process PDF file
- `GET /judgment/<id>` - Get specific judgment details

### Verification
- `POST /verify/<id>` - Submit verification decision
- `GET /verification` - Access verification interface

### Dashboard
- `GET /judgments` - Get all verified judgments
- `GET /dashboard` - Access dashboard interface

## Database Schema

### Judgment Table
- Stores case information and extracted data
- Tracks processing status and verification details
- Maintains audit trail

### ActionItem Table
- Stores individual action items
- Tracks status, priority, and deadlines
- Links to responsible departments

## Configuration

### Environment Variables
- `FLASK_ENV`: Development/production environment
- `DATABASE_URL`: Database connection string
- `UPLOAD_FOLDER`: File upload directory

### Customization
- Modify `action_planner.py` to adjust action generation rules
- Update department mappings in the same file
- Customize extraction patterns in `ai_extractor.py`

## Security Features

- File upload validation (PDF only, max 16MB)
- SQL injection protection via SQLAlchemy ORM
- Input sanitization and validation
- Secure file handling

## Performance Optimization

- Efficient PDF processing with multiple extraction methods
- Caching of processed documents
- Optimized database queries
- Responsive web interface

## Troubleshooting

### Common Issues

1. **PDF Processing Errors**
   - Ensure PDF is not password-protected
   - Check file size (max 16MB)
   - Verify PDF is not corrupted

2. **Low Confidence Scores**
   - Check PDF quality (scanned vs digital)
   - Ensure text is selectable in PDF
   - Try re-uploading the file

3. **Database Issues**
   - Run `python setup.py` to reinitialize
   - Check file permissions
   - Ensure SQLite is available

### Logs and Debugging
- Check console output for error messages
- Review upload directory permissions
- Verify all dependencies are installed

## Sample Data

The system includes sample data for testing:
- Sample judgment with extracted information
- Pre-configured action items
- Dashboard with example analytics

## Future Enhancements

### Planned Features
- Multi-language support
- Advanced OCR for scanned documents
- Integration with court APIs
- Email notifications for deadlines
- Mobile-responsive design improvements
- Advanced analytics and reporting

### Scalability
- Support for multiple file formats
- Cloud deployment options
- Load balancing for high-volume processing
- Integration with government systems

## Support

For technical support or questions:
1. Check the troubleshooting section
2. Review the console logs
3. Verify all dependencies are installed
4. Ensure proper file permissions

## License

This project is developed for the Centre for e-Governance and follows government software development guidelines.

---

**System Requirements:**
- Python 3.8+
- 4GB RAM minimum
- 2GB disk space
- Modern web browser

**Note:** This system is designed for government use and includes features specifically tailored for court judgment processing and action plan management.
