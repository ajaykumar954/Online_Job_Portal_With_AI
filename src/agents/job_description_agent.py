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


class JobDescriptionAgent:
    """Agent responsible for parsing and structuring Job Descriptions with NLP and heuristic extraction."""

    def __init__(self):
        self.nlp = None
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
