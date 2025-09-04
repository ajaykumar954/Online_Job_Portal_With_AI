# AI Recruitment System

[![CI/CD Pipeline](https://github.com/siddi7/ai-recruitment-system/workflows/CI/CD%20Pipeline/badge.svg)](https://github.com/siddi7/ai-recruitment-system/actions)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=flat&logo=docker&logoColor=white)](https://www.docker.com/)

A sophisticated multi-agentic AI system that automates the entire recruitment workflow from job description analysis to candidate shortlisting and interview scheduling.

## 🚀 Features

- **Multi-Agent Architecture**: Specialized AI agents for different recruitment tasks
- **Advanced CV Processing**: Extract and structure candidate information from PDF CVs
- **Intelligent Job Matching**: Semantic similarity matching using state-of-the-art embeddings
- **Automated Shortlisting**: Configurable candidate filtering and ranking
- **Interview Scheduling**: Personalized email generation and scheduling
- **Real-time Dashboard**: Web interface with progress tracking and analytics
- **Open Source Models**: Uses latest Hugging Face models for accessibility

## 🏗️ Architecture

The system consists of specialized AI agents:

1. **Job Description Agent**: Analyzes and structures job requirements
2. **CV Processing Agent**: Extracts candidate information from PDFs
3. **Matching Agent**: Calculates semantic similarity scores
4. **Shortlisting Agent**: Applies business logic for candidate selection
5. **Interview Scheduling Agent**: Generates personalized communications
6. **Agent Orchestrator**: Coordinates the entire workflow

## 🛠️ Technology Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy, Pydantic
- **AI/ML**: Hugging Face Transformers, Sentence Transformers, spaCy, scikit-learn
- **Database**: SQLite with async support
- **Processing**: Concurrent processing with asyncio
- **Web Interface**: FastAPI with interactive dashboard

## 📦 Installation

### Prerequisites

- Python 3.11 or higher
- pip package manager

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai-recruitment-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Download spaCy model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

5. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

6. **Initialize database**
   ```bash
   python -c "from src.database.database import init_database; import asyncio; asyncio.run(init_database())"
   ```

## 🚀 Quick Start

### Running the Application

```bash
python main.py
```

The application will be available at `http://localhost:8000`

### Using Docker

```bash
docker-compose up --build
```

### Processing CVs and Job Descriptions

1. **Upload Job Descriptions**: Place your CSV file in the data directory
2. **Upload CVs**: Place PDF files in the `data/cvs` directory
3. **Start Processing**: Use the web interface or API endpoints
4. **View Results**: Check the dashboard for match results and shortlists

## 📊 API Endpoints

- `GET /`: Dashboard and web interface
- `POST /api/jobs/upload`: Upload job descriptions
- `POST /api/cvs/upload`: Upload CV files
- `POST /api/process/batch`: Start batch processing
- `GET /api/matches/{job_id}`: Get match results
- `GET /api/shortlist/{job_id}`: Get shortlisted candidates
- `POST /api/interviews/send`: Send interview invitations

## 🧪 Testing

Run the test suite:

```bash
pytest tests/ -v --cov=src
```

## 📈 Performance

The system is designed to handle:
- 200+ CVs in a single batch
- Multiple job descriptions simultaneously
- Concurrent processing with configurable limits
- Real-time progress tracking

## 🔧 Configuration

Key configuration options in `.env`:

- `MAX_CONCURRENT_CVS`: Number of CVs to process simultaneously
- `MATCH_THRESHOLD`: Minimum score for candidate shortlisting
- `EMBEDDING_MODEL`: Sentence transformer model for embeddings
- `LLM_MODEL`: Language model for text processing

## 📝 Data Formats

### Job Description CSV Format
```csv
Job Title,Job Description
Software Engineer,"Description: We are seeking..."
```

### CV Requirements
- PDF format
- Standard CV layouts supported
- Multiple languages supported through spaCy models

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Hugging Face for providing excellent open-source models
- spaCy team for NLP capabilities
- FastAPI for the web framework
- All contributors to the open-source AI community

## 📞 Support

For questions and support, please open an issue on GitHub or contact the development team.

---

Built with ❤️ for the AI community
## 🚀 
Quick Start

### Method 1: Command Line Interface (Recommended)

The easiest way to use the system is through the CLI:

```bash
# Basic usage - process CVs with a job description
python cli.py --cv-dir ./path/to/cvs --job-text "Software Engineer position requiring Python, React, and 5+ years experience..."

# Using a job description file
python cli.py --cv-dir ./cvs --job-file job_description.txt

# Adjust matching threshold and candidate limit
python cli.py --cv-dir ./cvs --job-file job.txt --threshold 80 --max-candidates 5

# Send interview invitations automatically (requires email config)
python cli.py --cv-dir ./cvs --job-file job.txt --send-emails --verbose
```

### Method 2: Web API

1. **Start the web server**
   ```bash
   python main.py
   ```

2. **Access the API documentation**
   - Open http://localhost:8000/docs in your browser
   - Interactive API documentation with Swagger UI

3. **Basic API workflow**
   ```bash
   # Upload job description
   curl -X POST "http://localhost:8000/job-descriptions/" \
        -H "Content-Type: application/json" \
        -d '{"title": "Software Engineer", "description": "..."}'
   
   # Upload CV
   curl -X POST "http://localhost:8000/candidates/upload-cv" \
        -F "file=@cv.pdf" -F "process_immediately=true"
   
   # Get matches
   curl "http://localhost:8000/matching/match-job/1?min_score=70"
   ```

### Method 3: Python API

```python
import asyncio
from pathlib import Path
from src.agents.orchestrator import recruitment_orchestrator, RecruitmentWorkflowConfig
from src.models.schemas import ShortlistingCriteria

async def run_recruitment():
    config = RecruitmentWorkflowConfig(
        cv_directory=Path("./cvs"),
        job_descriptions=["Software Engineer position..."],
        matching_threshold=70.0,
        shortlisting_criteria=ShortlistingCriteria(max_candidates=10)
    )
    
    result = await recruitment_orchestrator.run_complete_workflow(config)
    print(f"Processed {result.processed_cvs} CVs, created {result.matches_created} matches")

asyncio.run(run_recruitment())
```

## 📊 Example Output

When you run the CLI, you'll see output like this:

```
Starting AI Recruitment System workflow...
Processing 50 CV files...
Job description processing completed: 1 jobs analyzed
Matching 45 candidates to 1 jobs...
Shortlisting completed: 1 shortlists created

============================================================
RECRUITMENT WORKFLOW RESULTS
============================================================
Status: COMPLETED
Progress: 100.0%

Statistics:
  CVs Processed: 45/50
  Jobs Processed: 1/1
  Matches Created: 23
  Shortlists Created: 1
  Invitations Sent: 5

============================================================
✅ Workflow completed successfully!

Next steps:
1. Review the match results in the database
2. Check shortlisted candidates
3. Follow up on interview invitations
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following optional configurations:

```env
# Database
DATABASE_URL=sqlite+aiosqlite:///./recruitment.db

# AI Models
EMBEDDING_MODEL=all-MiniLM-L6-v2
SPACY_MODEL=en_core_web_sm

# Matching Configuration
MATCH_THRESHOLD=70.0
SKILLS_WEIGHT=0.4
EXPERIENCE_WEIGHT=0.3
EDUCATION_WEIGHT=0.2

# Email Configuration (for interview invitations)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
FROM_EMAIL=noreply@yourcompany.com

# Performance
MAX_CONCURRENT_CVS=10
BATCH_SIZE=50
```

### Email Setup (Optional)

To send interview invitations automatically:

1. **Gmail Setup**
   - Enable 2-factor authentication
   - Generate an app password
   - Use the app password in `SMTP_PASSWORD`

2. **Other Email Providers**
   - Update `SMTP_SERVER` and `SMTP_PORT`
   - Use appropriate credentials

## 🧪 Testing

Run the test suite to verify everything is working:

```bash
# Run all tests
python -m pytest

# Run specific test categories
python -m pytest tests/test_pdf_processing.py
python -m pytest tests/test_job_description_agent.py
python -m pytest tests/test_integration.py

# Run with coverage
python -m pytest --cov=src tests/
```

## 🔧 Troubleshooting

### Common Issues

1. **spaCy model not found**
   ```bash
   python -m spacy download en_core_web_sm
   ```

2. **Memory issues with large batches**
   - Reduce `MAX_CONCURRENT_CVS` in config
   - Process CVs in smaller batches

3. **PDF processing errors**
   - Ensure PDFs are not password-protected
   - Check file permissions
   - Try different PDF files to isolate issues

4. **Email sending fails**
   - Verify SMTP credentials
   - Check firewall/network settings
   - Test with a simple email client first

### Performance Tips

- **For large CV batches**: Increase `MAX_CONCURRENT_CVS` if you have sufficient RAM
- **For better accuracy**: Use higher quality job descriptions with detailed requirements
- **For faster processing**: Use SSD storage and ensure adequate RAM

## 📈 Monitoring

The system provides detailed logging and progress tracking:

```bash
# Enable verbose logging
python cli.py --verbose --cv-dir ./cvs --job-file job.txt

# Check system status via API
curl http://localhost:8000/health
curl http://localhost:8000/status
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install black isort flake8 mypy pytest pytest-cov

# Run code formatting
black src/ tests/
isort src/ tests/

# Run linting
flake8 src/ tests/
mypy src/

# Run tests
pytest tests/
```