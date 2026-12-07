import re
import unicodedata
from typing import List, Dict, Optional, Tuple


# Pre-defined known skill patterns categorized for extraction and categorization
KNOWN_SKILLS: Dict[str, str] = {
    # Technical / Languages
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "c++": "C++",
    "c#": "C#",
    "c": "C",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "ruby": "Ruby",
    "php": "PHP",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "scala": "Scala",
    "r": "R",
    "matlab": "MATLAB",
    "html": "HTML",
    "html5": "HTML5",
    "css": "CSS",
    "css3": "CSS3",
    "sql": "SQL",
    "nosql": "NoSQL",
    "bash": "Bash",
    "shell": "Shell",

    # Frameworks & Libraries
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "react": "React",
    "react.js": "React",
    "reactjs": "React",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "angular": "Angular",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "express": "Express",
    "express.js": "Express",
    "spring": "Spring",
    "spring boot": "Spring Boot",
    "asp.net": "ASP.NET",
    ".net": ".NET",
    "laravel": "Laravel",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "keras": "Keras",
    "scikit-learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "spacy": "spaCy",
    "nltk": "NLTK",
    "huggingface": "Hugging Face",
    "opencv": "OpenCV",

    # Databases & Storage
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "cassandra": "Cassandra",
    "elasticsearch": "Elasticsearch",
    "dynamodb": "DynamoDB",
    "firebase": "Firebase",
    "oracle": "Oracle",
    "sql server": "SQL Server",

    # Cloud, DevOps & Tools
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "jenkins": "Jenkins",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "linux": "Linux",
    "nginx": "Nginx",
    "apache": "Apache",
    "graphql": "GraphQL",
    "rest api": "REST APIs",
    "restful api": "REST APIs",
    "rest apis": "REST APIs",
    "microservices": "Microservices",
    "kafka": "Kafka",
    "rabbitmq": "RabbitMQ",

    # Soft & Domain Skills
    "agile": "Agile",
    "scrum": "Scrum",
    "jira": "Jira",
    "communication": "Communication",
    "leadership": "Leadership",
    "problem solving": "Problem Solving",
    "teamwork": "Teamwork",
    "critical thinking": "Critical Thinking",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "natural language processing": "NLP",
    "nlp": "NLP",
    "computer vision": "Computer Vision",
    "data science": "Data Science",
    "data analysis": "Data Analysis",
    "system design": "System Design",
    "unit testing": "Unit Testing",
}

EDUCATION_KEYWORDS = [
    ("ph.d", "Ph.D"),
    ("phd", "Ph.D"),
    ("doctorate", "Doctorate"),
    ("master", "Master's"),
    ("m.s.", "Master's"),
    ("m.sc", "Master's"),
    ("m.tech", "M.Tech"),
    ("mtech", "M.Tech"),
    ("mba", "MBA"),
    ("bachelor", "Bachelor's"),
    ("b.s.", "Bachelor's"),
    ("b.sc", "Bachelor's"),
    ("b.tech", "B.Tech"),
    ("btech", "B.Tech"),
    ("b.e.", "B.E."),
    ("b.e", "B.E."),
    ("bachelor of engineering", "B.E."),
    ("associate", "Associate"),
    ("diploma", "Diploma"),
    ("high school", "High School"),
]


def clean_text(text: str) -> str:
    """Normalize unicode, whitespace, and strip unwanted control chars."""
    if not text:
        return ""
    # Normalize unicode
    text = unicodedata.normalize("NFKD", text)
    # Replace carriage returns & tabs
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    # Replace non-breaking spaces
    text = re.sub(r"[\u00A0\u1680\u180e\u2000-\u200b\u202f\u205f\u3000\ufeff]", " ", text)
    # Condense consecutive multiple spaces, keep newlines
    lines = [re.sub(r" +", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    # Condense excessive blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_emails(text: str) -> List[str]:
    """Extract all valid emails from text."""
    pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    matches = re.findall(pattern, text)
    # Filter and lowercase
    seen = set()
    emails = []
    for m in matches:
        clean = m.strip(".").lower()
        if clean not in seen and "@" in clean:
            seen.add(clean)
            emails.append(clean)
    return emails


def extract_phone_numbers(text: str) -> List[str]:
    """Extract plausible international/national phone numbers."""
    # Matches patterns like +1 (555) 123-4567, +91 9876543210, 555-123-4567
    pattern = r"(?:\+?\d{1,3}[\s-]?)?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}"
    raw_matches = re.findall(pattern, text)
    phones = []
    for raw in raw_matches:
        cleaned = re.sub(r"[^\d+]", "", raw)
        # Length check for reasonable phone numbers (7 to 15 digits)
        digits_only = re.sub(r"\D", "", cleaned)
        if 7 <= len(digits_only) <= 15:
            phones.append(raw.strip())
    # Return unique phone numbers
    return list(dict.fromkeys(phones))


def extract_skills_from_text(text: str) -> List[str]:
    """Extract known technical and soft skills from raw text using boundary matching."""
    lower_text = " " + text.lower() + " "
    found_skills = set()

    for skill_key, standard_name in KNOWN_SKILLS.items():
        # Escape for regex
        escaped_key = re.escape(skill_key)
        # Handle word boundary: allow punctuation or whitespace around skills
        pattern = rf"(?:^|[\s,;()\/:|•\-\*])({escaped_key})(?=[\s,;()\/:|•\-\*]|$)"
        if re.search(pattern, lower_text):
            found_skills.add(standard_name)

    return sorted(list(found_skills))


def segment_sections(text: str) -> Dict[str, str]:
    """
    Segment text into standard resume sections:
    summary, skills, experience, education, certifications, projects, other
    """
    section_headers = {
        "experience": [
            r"work\s+experience",
            r"professional\s+experience",
            r"experience",
            r"employment\s+history",
            r"work\s+history",
            r"career\s+history",
        ],
        "education": [
            r"education",
            r"academic\s+background",
            r"academic\s+qualifications",
            r"qualifications",
            r"degrees",
        ],
        "skills": [
            r"skills",
            r"technical\s+skills",
            r"core\s+competencies",
            r"technologies",
            r"expertise",
            r"tools\s+and\s+technologies",
        ],
        "certifications": [
            r"certifications?",
            r"certificates?",
            r"licenses?",
            r"credentials?",
        ],
        "summary": [
            r"professional\s+summary",
            r"summary",
            r"profile",
            r"about\s+me",
            r"objective",
            r"career\s+objective",
        ],
        "projects": [
            r"projects",
            r"key\s+projects",
            r"personal\s+projects",
            r"academic\s+projects",
        ],
    }

    # Build regex to split into sections
    all_header_patterns = []
    header_to_section = {}
    for sec_name, patterns in section_headers.items():
        for p in patterns:
            pat = rf"^(?:[\d\.\-\*\#\s]*)(?:{p})[\s\:\-]*$"
            all_header_patterns.append(pat)
            header_to_section[pat] = sec_name

    combined_regex = re.compile("|".join(all_header_patterns), re.IGNORECASE | re.MULTILINE)

    lines = text.split("\n")
    sections: Dict[str, List[str]] = {
        "header": [],
        "summary": [],
        "skills": [],
        "experience": [],
        "education": [],
        "certifications": [],
        "projects": [],
        "other": [],
    }

    current_section = "header"

    for line in lines:
        stripped = line.strip()
        matched = False
        for pat, sec_name in header_to_section.items():
            if re.match(pat, stripped, re.IGNORECASE):
                current_section = sec_name
                matched = True
                break
        if not matched:
            sections[current_section].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def calculate_years_from_text(text: str) -> float:
    """
    Search for explicit year statements like '3+ years', '5 years of experience',
    or date ranges like '2018 - 2022', '2019 - Present'.
    """
    # 1. Look for explicit statements: "X+ years of experience" or "X years"
    explicit_matches = re.findall(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+experience)?",
        text,
        re.IGNORECASE,
    )
    if explicit_matches:
        try:
            nums = [float(m) for m in explicit_matches if 0 < float(m) < 45]
            if nums:
                return max(nums)
        except Exception:
            pass

    # 2. Extract year ranges: (YYYY - YYYY) or (YYYY - Present)
    year_ranges = re.findall(
        r"\b(19\d\d|20\d\d)\s*(?:-|–|—|to)\s*(19\d\d|20\d\d|present|current|now)\b",
        text,
        re.IGNORECASE,
    )
    total_months = 0.0
    current_year = 2026.0

    if year_ranges:
        for start, end in year_ranges:
            try:
                start_yr = float(start)
                end_yr = current_year if end.lower() in ["present", "current", "now"] else float(end)
                if end_yr >= start_yr and (end_yr - start_yr) <= 40:
                    total_months += (end_yr - start_yr)
            except Exception:
                continue

    if total_months > 0:
        return min(round(total_months, 1), 35.0)

    return 0.0
