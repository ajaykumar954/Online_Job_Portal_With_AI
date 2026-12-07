# RecruitIQ — AI-Powered Recruitment and Candidate Matching System

> **Tagline:** *"Smarter Hiring. Better Talent."*

RecruitIQ is a production-grade, full-stack autonomous recruitment management platform. It transforms raw, unstructured job descriptions and candidate CVs (PDF, DOCX, TXT) into explainable AI-driven candidate rankings, automated shortlists, and tailored multi-round interview invitations.

---

## Architecture Overview

```
                          ┌─────────────────────────────┐
                          │   React + Vite Frontend     │
                          │   (http://localhost:5173)   │
                          └──────────────┬──────────────┘
                                         │ HTTP REST (JSON / Multipart)
                                         ▼
                          ┌─────────────────────────────┐
                          │     FastAPI 0.110+ App      │
                          │   (http://localhost:8000)   │
                          └──────────────┬──────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
   ┌───────────────────────────┐                   ┌───────────────────────────┐
   │    Agent Orchestrator     │                   │   Async SQLAlchemy 2.x    │
   │  ┌──────────────────────┐ │                   │       Database Engine     │
   │  │  CV Processing Agent │ │                   └─────────────┬─────────────┘
   │  ├──────────────────────┤ │                                 │
   │  │ Job Description Agent│ │                                 ▼
   │  ├──────────────────────┤ │                   ┌───────────────────────────┐
   │  │   AI Matching Engine │ │                   │    SQLite (aiosqlite)     │
   │  ├──────────────────────┤ │                   │     (recruitment.db)      │
   │  │  Shortlisting Agent  │ │                   └───────────────────────────┘
   │  ├──────────────────────┤ │
   │  │   Interview Agent    │ │
   │  └──────────────────────┘ │
   └───────────────────────────┘
```

---

## Core Capabilities & Features

1. **Job Description Parsing & Requirements Structuring**:
   - Accepts manual text input or uploaded documents (.txt, .pdf, .docx).
   - NLP extracts responsibilities, required skills, preferred skills, minimum experience years, education level, and work mode.
2. **Multi-Format CV Ingestion & Processing**:
   - Extracts text securely from PDF, Word (.docx), and Plain Text (.txt).
   - Section segmentation parses candidate summaries, education history, work history, and certifications.
   - Extracts contact details (name, email, phone).
   - Calculates total experience in years and assigns levels: `FRESHER` (0–1y), `JUNIOR` (1–3y), `MID` (3–6y), `SENIOR` (6+y).
3. **Explainable AI Matching Engine**:
   - Generates semantic embeddings with `all-MiniLM-L6-v2` (`sentence-transformers`).
   - Deterministic **TF-IDF + Cosine Similarity fallback** when offline or if PyTorch/Transformers dependencies are absent.
   - Deterministic rule-based fallback if `spaCy` (`en_core_web_sm`) is absent.
   - Multi-factor weighted formula (0–100 scale):
     $$\text{Total Score} = (\text{Skills} \times 0.40) + (\text{Experience} \times 0.30) + (\text{Education} \times 0.20) + (\text{Additional} \times 0.10)$$
   - Human-readable recruiter narrative explanations, explicit matched skills, missing skills, and actionable recommendations.
   - Strictly unbiased: excludes protected attributes (age, gender, ethnicity, religion, etc.).
4. **Automated Shortlisting & Curation**:
   - Filters matches by minimum threshold (default 60%).
   - Ranks candidates in descending score order.
   - Provides recruiter status controls: `SHORTLISTED`, `REVIEW`, `REJECTED`, `PENDING`.
5. **Multi-Stage Interview Management**:
   - AI generation of tailored interview invitation emails for `Technical`, `Behavioral`, and `Final` rounds.
   - Lifecycle tracking: `DRAFT`, `SENT`, `CANCELLED`, `COMPLETED`.
   - Optional SMTP email dispatching; safely persists as `DRAFT` if SMTP is disabled.
6. **Live Recruiter Dashboard**:
   - Live aggregated metrics for total jobs, candidates, matches, shortlists, and scheduled interviews.
   - Never uses mock counters; all statistics query SQLite directly.

---

## Technology Stack

### Backend
- **Python 3.11+**
- **FastAPI**: High-performance asynchronous REST API framework.
- **Uvicorn**: Lightning-fast ASGI web server.
- **SQLAlchemy 2.x & aiosqlite**: Asynchronous ORM and SQLite driver. Auto-creates `recruitment.db` on first startup.
- **Pydantic v2 & pydantic-settings**: Robust data schema validation and environment management.
- **Loguru**: Structured, rotating file and console logging (`logs/app.log`).

### AI / NLP Layer
- **sentence-transformers (`all-MiniLM-L6-v2`)**: High-speed semantic similarity embeddings.
- **scikit-learn**: TF-IDF vectorization and cosine similarity fallback engine.
- **spaCy (`en_core_web_sm`)**: Named Entity Recognition (NER) with regex rule-based fallback.
- **NumPy**: Vectorized matrix computations.

### File Extraction
- **pypdf**: PDF document parsing.
- **python-docx**: Microsoft Word document extraction.
- **python-multipart**: Streaming multi-file uploads.

### Frontend
- **React 18** & **Vite**: Rapid, modern SPA architecture.
- **Lucide React**: Clean, accessible SaaS icons.
- **Native CSS3**: Responsive B2B dashboard theme with CSS variables, modal dialogs, and progress bars.

---

## Project Structure

```
ai-recruitment-system/
├── main.py                     # Application entry point (Uvicorn launcher)
├── config.py                   # Pydantic Settings & environment loader
├── requirements.txt            # Python dependencies
├── .env.example                # Configuration blueprint
├── .gitignore                  # Git ignore rules
├── README.md                   # Full documentation
├── recruitment.db              # Auto-generated SQLite database (on startup)
│
├── data/
│   ├── uploads/                # Temporary file uploads
│   ├── cvs/                    # Securely stored candidate CVs
│   └── temp/                   # Scratch processing space
│
├── logs/
│   └── app.log                 # Rotating application logs
│
├── src/
│   ├── api/
│   │   ├── app.py              # FastAPI factory, CORS, exception handlers
│   │   └── routes/
│   │       ├── job_descriptions.py  # Job CRUD & demo seed
│   │       ├── candidates.py        # CV upload & candidate pool
│   │       ├── matching.py          # AI matching execution & results
│   │       ├── shortlisting.py      # Shortlist ranking & status
│   │       ├── interviews.py        # Interview drafts & sending
│   │       └── dashboard.py         # Live analytics stats
│   │
│   ├── database/
│   │   ├── database.py         # Async engine & session lifecycle
│   │   └── models.py           # SQLAlchemy database models
│   │
│   ├── models/
│   │   └── schemas.py          # Pydantic v2 schemas & validators
│   │
│   ├── agents/
│   │   ├── cv_processing_agent.py   # Multi-format CV parser & NER
│   │   ├── job_description_agent.py # Job requirements extraction
│   │   ├── matching_agent.py        # Multi-factor explainable matching
│   │   ├── shortlisting_agent.py    # Shortlist ranking algorithms
│   │   ├── interview_agent.py       # Email invitation generator
│   │   └── orchestrator.py          # Central workflow coordination
│   │
│   └── utils/
│       ├── file_utils.py       # Safe storage & extension validators
│       ├── text_utils.py       # Text cleaning, regex & skill sets
│       └── logging_utils.py    # Loguru configuration
│
├── tests/
│   ├── test_api.py             # End-to-end FastAPI endpoint tests
│   └── test_matching.py        # Deterministic scoring tests
│
└── frontend/
    ├── package.json            # Node dependencies
    ├── vite.config.js          # Vite config
    ├── index.html              # HTML shell
    └── src/
        ├── main.jsx            # React root
        ├── App.jsx             # Main dashboard & state coordinator
        ├── App.css             # SaaS styles & design tokens
        ├── api.js              # Centralized client API service
        └── components/
            ├── Sidebar.jsx     # Navigation tabs & counts
            ├── Header.jsx      # Top bar & action buttons
            ├── Dashboard.jsx   # Metrics, charts & quick actions
            ├── JobList.jsx     # Job opening cards & actions
            ├── JobForm.jsx     # Job creation/edit modal
            ├── JobDetails.jsx  # Structured requirements inspector
            ├── CandidateList.jsx   # Talent pool table
            ├── CandidateDetails.jsx# Candidate profile modal
            ├── CVUpload.jsx    # Multi-file drag-and-drop uploader
            ├── MatchingResults.jsx # Match rankings & score breakdown
            ├── Shortlist.jsx   # Ranked shortlist with manual reviews
            └── InterviewManager.jsx# Interview rounds & email manager
```

---

## Installation & Setup

### 1. Backend Setup

Open PowerShell or terminal in the project directory:

```powershell
# Create Python virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Download spaCy English model for enhanced NER
python -m spacy download en_core_web_sm
```

> **Note on Model Availability:** If `sentence-transformers` or `spaCy` cannot download due to network firewalls or offline environments, RecruitIQ automatically engages its **Scikit-Learn TF-IDF + Regex Rule Engine**. The system will start and run without errors.

### 2. Configure Environment

Copy `.env.example` to `.env` (optional; default settings will run out-of-the-box):

```powershell
cp .env.example .env
```

### 3. Run the Backend

```powershell



```
- Backend starts at: `http://localhost:8000`
- Interactive Swagger API Documentation: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### 4. Frontend Setup

In a new terminal window:

```powershell
cd frontend
npm install
npm run dev
```
- Frontend application will open at: `http://localhost:5173`

---

## End-to-End Demo Workflow

1. **Launch**: Start both backend and frontend as detailed above.
2. **Open Application**: Navigate to `http://localhost:5173` in your browser.
3. **Seed Sample Data**: Click **"Seed Demo Data"** in the top header.
   - This creates the sample **Python Backend Developer** job opening.
   - This parses and uploads the candidate profile for **Ajay Kumar** (3 years experience, FastAPI, SQL, Docker).
4. **Create a Job Description**:
   - Click **"Create Job"** in the top header.
   - Enter a title (e.g. *Senior Full-Stack Engineer*) and description.
   - RecruitIQ automatically parses skills, responsibilities, and experience requirements using NLP.
5. **Upload Candidate CVs**:
   - Click **"Upload CV"** in the header.
   - Drag and drop any PDF, DOCX, or TXT resumes.
   - Observe automatic skill extraction and experience classification in the **Candidates** tab.
6. **Run AI Matching**:
   - Navigate to the **AI Matching** tab via the sidebar.
   - Select the target job opening from the dropdown.
   - Click **"Run AI Matching"**.
   - RecruitIQ evaluates candidates using semantic embeddings and skill analysis, rendering candidate cards sorted by score.
7. **Inspect Match Analysis**:
   - Click **"View Analysis"** on any candidate card.
   - Review the detailed score weights (Skills 40%, Experience 30%, Education 20%, Semantic 10%), matched skills, missing skills, and the recruiter explanation.
8. **Generate Shortlist**:
   - Click **"Generate Shortlist"** to rank eligible candidates above the chosen score threshold.
   - Switch candidate statuses between `SHORTLISTED`, `REVIEW`, and `REJECTED`.
9. **Schedule Interview**:
   - Click **"Schedule Interview"** next to any candidate.
   - Select the round (`Technical`, `Behavioral`, or `Final`) and date.
   - The AI generates a customized invitation letter.
   - Click **"Send Invitation Email"** to dispatch via SMTP (or save as DRAFT if SMTP is offline).

---

## Running Automated Tests

RecruitIQ includes an automated test suite verifying endpoints, deterministic matching score ranges, and error handling:

```powershell
pytest tests -v
```

---

## Deploying on Render

RecruitIQ is ready for one-click or manual deployment on **Render** using either **Blueprint (`render.yaml`)**, **Native Python**, or **Docker**:

1. **Blueprint (`render.yaml`) — Recommended:**
   - Push the repository to GitHub.
   - In Render Dashboard, click **New + -> Blueprint** and select your repository.
   - Render automatically reads `render.yaml`, runs `./build.sh` (installs lightweight dependencies, downloads `en_core_web_sm`, and builds `frontend/dist`), and starts FastAPI serving both the API and the React UI on `$PORT`.
2. **Manual Python Web Service:**
   - **Build Command:** `chmod +x build.sh && ./build.sh`
   - **Start Command:** `uvicorn src.api.app:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
   - **Environment Variables:** `DEBUG=false`, `LIGHTWEIGHT_MODE=true`, `PYTHON_VERSION=3.11.9`, `NODE_VERSION=20.11.1`
3. **Docker Web Service:**
   - Render builds the multi-stage `Dockerfile` (which compiles `frontend/dist` and installs lightweight ML dependencies so it runs comfortably within Render's 512 MB Free Tier RAM).

---

## API Documentation Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | System root and status |
| `GET` | `/health` | Live database health probe |
| `GET` | `/dashboard/stats` | Live aggregated system metrics |
| `POST`| `/job-descriptions/` | Create and NLP-parse job description |
| `GET` | `/job-descriptions/` | List all job descriptions |
| `GET` | `/job-descriptions/{id}` | Retrieve single job description |
| `PUT` | `/job-descriptions/{id}` | Update job description and re-parse |
| `DELETE` | `/job-descriptions/{id}` | Delete job opening |
| `POST`| `/job-descriptions/seed-demo` | Populate standard demo job & candidate |
| `POST`| `/candidates/upload-cv` | Upload and parse single CV document |
| `POST`| `/candidates/batch-upload` | Upload multiple CVs in one request |
| `GET` | `/candidates/` | List candidate talent pool |
| `GET` | `/candidates/{id}` | Retrieve candidate structured profile |
| `DELETE`| `/candidates/{id}` | Delete candidate profile |
| `POST`| `/matching/match-job/{job_id}` | **Run AI matching for all candidates against job** |
| `POST`| `/matching/match/{job_id}/{candidate_id}` | Match single candidate against a job |
| `GET` | `/matching/results/{job_id}` | Retrieve stored match rankings |
| `POST`| `/shortlisting/{job_id}` | Generate ranked shortlist |
| `GET` | `/shortlisting/{job_id}` | View ranked shortlist |
| `PUT` | `/shortlisting/{id}` | Update candidate shortlist status |
| `POST`| `/interviews/generate` | Generate tailored interview invitation draft |
| `POST`| `/interviews/send/{id}` | Send interview invitation email |
| `GET` | `/interviews/` | List scheduled interviews |
| `PUT` | `/interviews/{id}` | Update interview details or status |
| `DELETE`| `/interviews/{id}` | Remove interview record |

---

## License

MIT License. Designed and engineered for high-performance talent acquisition.
"# ai-recruitment-system" 
