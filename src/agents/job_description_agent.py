import re
from typing import Dict, List, Optional, Any
from loguru import logger
from src.utils.text_utils import (
    clean_text,
    extract_skills_from_text,
    calculate_years_from_text,
    EDUCATION_KEYWORDS,
    KNOWN_SKILLS,
)
from src.models.schemas import (
    StructuredJobDescription,
    JobRequirements,
    CategorizedSkills,
    ExperienceLevel,
)


class SkillTaxonomy:
    """Skill taxonomy database for categorization."""
    technical_skills = [
        'python', 'javascript', 'typescript', 'java', 'c++', 'c#', 'go', 'rust', 'ruby', 'php',
        'react', 'angular', 'vue', 'node.js', 'django', 'flask', 'fastapi', 'spring',
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ci/cd',
        'sql', 'postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch',
        'machine learning', 'deep learning', 'nlp', 'computer vision', 'data science',
        'microservices', 'rest apis', 'graphql', 'websockets', 'grpc',
        'system design', 'data structures', 'algorithms', 'unit testing', 'tdd',
    ]
    soft_skills = [
        'communication', 'leadership', 'teamwork', 'problem solving', 'critical thinking',
        'agile', 'scrum', 'time management', 'adaptability', 'collaboration',
        'mentoring', 'presentation', 'negotiation', 'conflict resolution',
    ]
    domain_skills = [
        'fintech', 'healthcare', 'e-commerce', 'saas', 'enterprise software',
        'data analysis', 'business intelligence', 'product management',
    ]
    tools = [
        'git', 'github', 'gitlab', 'jira', 'confluence', 'slack', 'jenkins',
        'ansible', 'nginx', 'linux', 'bash', 'powershell', 'figma', 'postman',
    ]
    languages = [
        'python', 'javascript', 'typescript', 'java', 'c++', 'c#', 'c', 'go', 'rust',
        'ruby', 'php', 'swift', 'kotlin', 'scala', 'r', 'sql', 'bash',
    ]
    certifications = [
        'aws certified', 'azure certified', 'gcp certified', 'pmp', 'cissp',
        'cka', 'ckad', 'comptia', 'itil', 'scrum master', 'safe', 'togaf',
    ]


class AnalysisError(Exception):
    """Raised when job description analysis fails."""
    pass


class JobDescriptionAgent:
    """Agent responsible for parsing and structuring Job Descriptions with NLP and heuristic extraction."""

    def __init__(self):
        self.nlp = None
        self._models_loaded = False
        self.classifier = None
        self.skill_extractor = None
        self.text_cleaner = lambda t: clean_text(t) if t else t
        self.skill_taxonomy = SkillTaxonomy()
        self._init_spacy()

    def _init_spacy(self):
        try:
            import spacy
            from config import settings
            self.nlp = spacy.load(settings.SPACY_MODEL)
            logger.info(f"JobDescriptionAgent initialized with spaCy model '{settings.SPACY_MODEL}'.")
        except Exception as e:
            logger.warning(f"JobDescriptionAgent: spaCy not loaded ({e}), using rule-based parsing.")
            self.nlp = None

    async def initialize(self):
        """Explicit async model initialization."""
        import spacy
        import transformers
        from config import settings
        self.nlp = spacy.load(settings.SPACY_MODEL)
        self.classifier = transformers.pipeline("zero-shot-classification")
        self.skill_extractor = transformers.pipeline("token-classification")
        self._models_loaded = True

    async def analyze_job_description(self, text: str) -> StructuredJobDescription:
        """Async analysis of a job description with error validation."""
        if not text or not text.strip():
            raise AnalysisError("Job description text cannot be empty.")
        title = self._extract_job_title(text)
        result = self.parse_job_description(title=title, description=text)
        # Populate top-level fields
        result.salary_range = self._extract_salary_range(text)
        result.location = self._extract_location(text)
        result.employment_type = self._extract_employment_type(text)
        result.remote_work = self._detect_remote_work(text)
        result.responsibilities = self.extract_responsibilities(text)
        result.summary = self._extract_summary({}, text)
        return result

    async def batch_analyze_job_descriptions(self, job_descriptions: list, max_concurrent: int = 5) -> list:
        """Analyze multiple job descriptions."""
        import asyncio
        sem = asyncio.Semaphore(max_concurrent)
        async def _analyze(jd):
            async with sem:
                try:
                    return await self.analyze_job_description(jd)
                except Exception:
                    title = self._extract_job_title(jd)
                    return self.parse_job_description(title=title, description=jd)
        return await asyncio.gather(*[_analyze(jd) for jd in job_descriptions])

    def _extract_job_title(self, text: str) -> str:
        """Extract job title from header or first lines."""
        lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
        for line in lines[:5]:
            cleaned = re.sub(r"\s*[-–|]\s*(?:Job Description|Position|Role|Opening).*$", "", line, flags=re.IGNORECASE).strip()
            cleaned = re.sub(r"^(?:Job|Role|Position|Title)\s*:\s*", "", cleaned, flags=re.IGNORECASE).strip()
            if cleaned and 3 < len(cleaned) < 80:
                return cleaned
        return lines[0] if lines else "Software Engineer"

    def _extract_summary(self, sections: dict, text: str) -> str:
        """Extract or compose summary."""
        desc = sections.get("description", "")
        if not desc:
            lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
            desc_lines = []
            for line in lines[1:]:
                if any(k in line.lower() for k in ["responsibilities:", "requirements:", "qualifications:"]):
                    break
                desc_lines.append(line)
            desc = " ".join(desc_lines)
        if not desc:
            desc = text[:300]
        summary = desc[:500].strip()
        return summary

    def _extract_experience_level(self, text: str) -> ExperienceLevel:
        """Classify experience level."""
        lower = text.lower()
        if any(k in lower for k in ["director", "vp ", "vice president", "chief", "cto", "ceo", "executive"]):
            return ExperienceLevel.EXECUTIVE
        if any(k in lower for k in ["lead", "principal", "staff engineer", "tech lead"]):
            return ExperienceLevel.LEAD
        if any(k in lower for k in ["senior", "8+ years", "7+ years", "6+ years", "5+ years"]):
            return ExperienceLevel.SENIOR
        if any(k in lower for k in ["mid", "mid-level", "3+ years", "4+ years"]):
            return ExperienceLevel.MID
        if any(k in lower for k in ["junior", "associate", "1+ year", "2+ years"]):
            return ExperienceLevel.JUNIOR
        if any(k in lower for k in ["entry", "entry level", "fresher", "graduate", "intern", "entry-level"]):
            return ExperienceLevel.ENTRY
        return ExperienceLevel.MID

    def _extract_experience_years(self, text: str) -> tuple:
        """Extract (min, max) years tuple."""
        range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text, re.IGNORECASE)
        if range_match:
            return (float(range_match.group(1)), float(range_match.group(2)))
        single_match = re.search(r"(?:minimum|at least|over)?\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+experience)?", text, re.IGNORECASE)
        if single_match:
            return (float(single_match.group(1)), None)
        return (0.0, None)

    def _extract_education_requirements(self, text: str) -> list:
        """Extract education requirements list."""
        education = []
        edu_patterns = [
            r"(Bachelor(?:'s|s)?\s+(?:degree\s+)?(?:in\s+[\w\s]+)?)",
            r"(Master(?:'s|s)?\s+(?:degree\s+)?(?:in\s+[\w\s]+)?)",
            r"(PhD\s+(?:in\s+[\w\s]+)?)",
            r"((?:BS|BA|MS|MA|MBA|PhD)\s+(?:in\s+)?[\w\s]+)",
        ]
        for pattern in edu_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            education.extend([m.strip() for m in matches if m.strip()])
        return list(dict.fromkeys(education))

    def _extract_certifications(self, text: str) -> tuple:
        """Extract (required, preferred) certifications."""
        required = []
        preferred = []
        cert_keywords = ["certified", "certification", "pmp", "aws", "azure", "gcp", "cissp", "cka", "scrum", "itil"]
        in_preferred = False
        for line in text.split("\n"):
            lower = line.lower()
            if any(k in lower for k in ["preferred:", "nice to have", "bonus:", "plus:"]):
                in_preferred = True
            elif any(k in lower for k in ["required:", "requirements:", "must have"]):
                in_preferred = False
            if any(kw in lower for kw in cert_keywords):
                cleaned = line.strip().lstrip("- *•").strip()
                if cleaned:
                    if in_preferred:
                        preferred.append(cleaned)
                    else:
                        required.append(cleaned)
        return required, preferred

    def _extract_responsibilities(self, sections: dict, text: str) -> list:
        """Extract responsibilities from sections or text."""
        resp_text = sections.get("responsibilities", "")
        if resp_text:
            resps = []
            for line in resp_text.split("\n"):
                cleaned = re.sub(r"^[\*•\-\d\.]+\s*", "", line.strip()).strip()
                if len(cleaned) > 5:
                    resps.append(cleaned)
            if resps:
                return resps
        return self.extract_responsibilities(text)

    def _extract_salary_range(self, text: str) -> Optional[str]:
        """Extract salary range string."""
        pattern = r"(\$[\d,]+)\s*(?:-|–|to)\s*(\$[\d,]+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return f"{match.group(1)} - {match.group(2)}"
        return self.extract_salary(text)

    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location string."""
        loc_match = re.search(r"(?:Location|Based in|Office):\s*([^\n,]+(?:,\s*[A-Z]{2})?)", text, re.IGNORECASE)
        if loc_match:
            return loc_match.group(1).strip()
        city_match = re.search(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)*,\s*(?:[A-Z]{2}|[A-Z][a-z]+))\b", text)
        if city_match:
            return city_match.group(1)
        return None

    def _extract_employment_type(self, text: str) -> Optional[str]:
        """Extract employment type."""
        lower = text.lower()
        if "part-time" in lower or "part time" in lower:
            return "part-time"
        if "contract" in lower or "freelance" in lower:
            return "contract"
        if "internship" in lower or "intern" in lower:
            return "internship"
        return "full-time"

    def _detect_remote_work(self, text: str) -> bool:
        """Detect if remote work is supported."""
        lower = text.lower()
        if "on-site position" in lower or "on-site role" in lower:
            return False
        return any(k in lower for k in ["remote", "work from home", "wfh", "distributed team", "remote work", "remote option"])

    async def _extract_skills(self, text: str, is_required: bool = True) -> CategorizedSkills:
        """Extract and categorize skills."""
        all_skills = extract_skills_from_text(text)
        return self.categorize_skills(all_skills)

    def extract_responsibilities(self, text: str) -> List[str]:
        """Extract bulleted or line-by-line responsibilities."""
        responsibilities = []
        in_resp_section = False
        lines = text.split("\n")

        for line in lines:
            stripped = line.strip()
            lower = stripped.lower()

            if any(k in lower for k in ["responsibilities", "duties", "what you will do", "what you'll do", "the role:"]):
                in_resp_section = True
                continue
            elif in_resp_section and any(k in lower for k in ["requirements", "qualifications", "skills", "benefits", "what we offer", "about us"]):
                in_resp_section = False

            if in_resp_section and stripped:
                # Remove bullets (*, -, •, 1.)
                cleaned = re.sub(r"^[\*•\-\d\.]+\s*", "", stripped).strip()
                if len(cleaned) > 10:
                    responsibilities.append(cleaned)

        return responsibilities[:10]

    def extract_experience_requirements(self, text: str) -> tuple[float, Optional[float], ExperienceLevel]:
        """Extract minimum and maximum years of experience and level."""
        min_years = 0.0
        max_years = None

        # Look for explicit min years pattern: e.g., "2+ years", "3 to 5 years", "minimum 4 years"
        range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text, re.IGNORECASE)
        if range_match:
            min_years = float(range_match.group(1))
            max_years = float(range_match.group(2))
        else:
            single_match = re.search(r"(?:minimum|at least|over)?\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+experience)?", text, re.IGNORECASE)
            if single_match:
                min_years = float(single_match.group(1))

        # Determine level
        if min_years < 1.0:
            level = ExperienceLevel.FRESHER
        elif min_years <= 2.5:
            level = ExperienceLevel.JUNIOR
        elif min_years <= 5.5:
            level = ExperienceLevel.MID
        else:
            level = ExperienceLevel.SENIOR

        # Override if explicit keyword in text
        lower = text.lower()
        if "senior" in lower or "lead" in lower or "principal" in lower:
            level = ExperienceLevel.SENIOR
        elif "junior" in lower or "entry level" in lower or "associate" in lower:
            level = ExperienceLevel.JUNIOR
        elif "intern" in lower or "fresh graduate" in lower or "fresher" in lower:
            level = ExperienceLevel.FRESHER

        return min_years, max_years, level

    def extract_education_requirement(self, text: str) -> Optional[str]:
        """Detect minimum degree requirements in JD."""
        lower = text.lower()
        for kw, degree in EDUCATION_KEYWORDS:
            if kw in lower:
                return degree
        return None

    def extract_work_type(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """Determine remote/hybrid/on-site and employment type."""
        lower = text.lower()
        remote = "On-site"
        if "remote" in lower or "work from home" in lower:
            remote = "Remote"
        elif "hybrid" in lower:
            remote = "Hybrid"

        emp_type = "Full-time"
        if "part-time" in lower or "part time" in lower:
            emp_type = "Part-time"
        elif "contract" in lower or "freelance" in lower:
            emp_type = "Contract"
        elif "intern" in lower or "internship" in lower:
            emp_type = "Internship"

        return remote, emp_type

    def extract_salary(self, text: str) -> Optional[str]:
        """Detect salary ranges if mentioned."""
        pattern = r"(\$|€|£|₹|\bUSD|\bEUR|\bINR)\s*[\d,]+(?:\s*(?:-|–|—|to)\s*[\d,]+)?(?:\s*(?:k|per year|annually|\/yr|\/year|\/month|\/hr|p\.a\.))?"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
        return None

    def categorize_skills(self, skills: List[str]) -> CategorizedSkills:
        """Partition skills into technical, soft, tools, domain, and languages."""
        categorized = CategorizedSkills()
        lang_set = {"Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "C", "Go", "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "SQL", "Bash", "Shell"}
        tools_set = {"Docker", "Kubernetes", "Git", "GitHub", "GitLab", "CI/CD", "Jenkins", "Terraform", "Ansible", "Linux", "Nginx", "Jira"}
        soft_set = {"Agile", "Scrum", "Communication", "Leadership", "Problem Solving", "Teamwork", "Critical Thinking"}
        domain_set = {"Machine Learning", "Deep Learning", "NLP", "Computer Vision", "Data Science", "Data Analysis", "System Design", "Unit Testing", "Microservices", "REST APIs"}

        for s in skills:
            if s in lang_set:
                categorized.languages.append(s)
            elif s in tools_set:
                categorized.tools.append(s)
            elif s in soft_set:
                categorized.soft.append(s)
            elif s in domain_set:
                categorized.domain.append(s)
            else:
                categorized.technical.append(s)

        return categorized

    def parse_job_description(self, title: str, description: str) -> StructuredJobDescription:
        """Analyze job description text and construct structured requirements."""
        cleaned_desc = clean_text(description)
        combined_text = f"{title}\n{cleaned_desc}"

        # 1. Extract skills
        all_skills = extract_skills_from_text(combined_text)
        categorized_skills = self.categorize_skills(all_skills)

        # Separate required vs preferred if explicit sections exist
        required_skills = []
        preferred_skills = []
        lines = cleaned_desc.split("\n")
        in_preferred = False

        for line in lines:
            lower = line.lower()
            if any(k in lower for k in ["preferred", "nice to have", "plus", "bonus", "good to have"]):
                in_preferred = True
                continue
            elif in_preferred and any(k in lower for k in ["responsibilities", "about us", "benefits", "what we offer"]):
                in_preferred = False

            line_skills = extract_skills_from_text(line)
            if in_preferred:
                preferred_skills.extend(line_skills)
            else:
                required_skills.extend(line_skills)

        # Deduplicate while preserving order
        required_skills = list(dict.fromkeys(required_skills))
        preferred_skills = [s for s in list(dict.fromkeys(preferred_skills)) if s not in required_skills]

        # If no explicit partitioning was found, treat all extracted skills as required
        if not required_skills and not preferred_skills:
            required_skills = all_skills

        # 2. Extract Experience
        min_exp, max_exp, exp_level = self.extract_experience_requirements(combined_text)

        # 3. Extract Education
        edu_req = self.extract_education_requirement(combined_text)

        # 4. Responsibilities
        responsibilities = self.extract_responsibilities(cleaned_desc)

        # 5. Remote and Employment Type
        remote_work, emp_type = self.extract_work_type(combined_text)

        # 6. Salary
        salary = self.extract_salary(combined_text)

        # 7. Summary
        summary = cleaned_desc[:250].replace("\n", " ").strip() if cleaned_desc else None

        reqs = JobRequirements(
            required_skills=required_skills or all_skills,
            preferred_skills=preferred_skills,
            categorized_skills=categorized_skills,
            min_experience_years=min_exp,
            max_experience_years=max_exp,
            experience_level=exp_level,
            education_required=edu_req,
            responsibilities=responsibilities,
            remote_work=remote_work,
            employment_type=emp_type,
            salary_range=salary,
        )

        return StructuredJobDescription(
            title=title.strip(),
            summary=summary,
            description=cleaned_desc,
            requirements=reqs,
        )


job_agent = JobDescriptionAgent()
job_description_agent = job_agent
