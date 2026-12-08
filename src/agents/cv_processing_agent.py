import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from loguru import logger
from src.utils.text_utils import (
    clean_text,
    extract_emails,
    extract_phone_numbers,
    extract_skills_from_text,
    segment_sections,
    calculate_years_from_text,
    EDUCATION_KEYWORDS,
    KNOWN_SKILLS,
)
from src.utils.file_utils import extract_text_from_file
from src.models.schemas import (
    CandidateProfile,
    ContactInfo,
    CategorizedSkills,
    WorkExperience,
    Education,
    Certification,
    ExperienceLevel,
    ProcessingStatus,
)


class ProcessingResult:
    """Wrapper for CV extraction results."""
    def __init__(
        self,
        candidate_profile: Optional[CandidateProfile] = None,
        success: bool = True,
        confidence_score: float = 1.0,
        error: Optional[str] = None,
    ):
        self.candidate_profile = candidate_profile
        self.success = success
        self.confidence_score = confidence_score
        self.error = error


class CVProcessingAgent:
    """Agent responsible for parsing, extracting, and structuring candidate resumes."""

    def __init__(self):
        self.nlp = None
        self._spacy_attempted = False

    def _init_spacy(self):
        """Attempt to load spaCy model lazily with graceful fallback."""
        if self._spacy_attempted:
            return
        self._spacy_attempted = True
        try:
            import spacy
            from config import settings
            self.nlp = spacy.load(settings.SPACY_MODEL)
            logger.info(f"Loaded spaCy NLP model '{settings.SPACY_MODEL}' successfully.")
        except Exception as e:
            logger.warning(
                f"spaCy model not loaded ({e}). Operating in deterministic rule-based NLP fallback mode."
            )
            self.nlp = None

    def extract_name(self, text: str, sections: Dict[str, str]) -> Optional[str]:
        """Extract candidate name from header or top lines of resume."""
        header_text = sections.get("header", "")
        candidate_lines = [line.strip() for line in (header_text or text).split("\n") if line.strip()]

        if self.nlp is None and not self._spacy_attempted:
            self._init_spacy()

        # Try spaCy NER if available
        if self.nlp:
            # Check first 300 characters
            snippet = "\n".join(candidate_lines[:5])
            doc = self.nlp(snippet)
            ents = getattr(doc, "ents", [])
            try:
                iter(ents)
            except TypeError:
                ents = []
            for ent in ents:
                if ent.label_ == "PERSON":
                    clean_name = ent.text.strip()
                    if "\n" in clean_name:
                        clean_name = clean_name.split("\n")[0].strip()
                    lowered = clean_name.lower()
                    # Filter out false positives, URLs, emails, and labels
                    invalid_tokens = [
                        "curriculum", "resume", "cv", "profile", "engineer",
                        "developer", "software", "http", "www", ".com", ".in",
                        ".org", ".net", "website", "email", "@",
                    ]
                    if (
                        2 <= len(clean_name.split()) <= 4
                        and not any(ch.isdigit() or ch in ":/\\" for ch in clean_name)
                        and not any(k in lowered for k in invalid_tokens)
                    ):
                        return clean_name

        # Fallback: inspect top non-empty lines
        for line in candidate_lines[:5]:
            # Skip emails, links, phones, titles
            if "@" in line or "http" in line or any(char.isdigit() for char in line):
                continue
            words = line.split()
            if 2 <= len(words) <= 4:
                # Check if words look like proper names (Title Case)
                if all(w[0].isupper() for w in words if w.isalpha()):
                    lowered = line.lower()
                    if not any(stop in lowered for stop in ["resume", "curriculum", "vitae", "summary", "profile", "contact"]):
                        return line

        return None

    def extract_education(self, text: str, sections: Dict[str, str]) -> List[Education]:
        """Extract degree and academic qualifications."""
        edu_text = sections.get("education", text)
        results: List[Education] = []
        lines = edu_text.split("\n")

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            lower_line = stripped.lower()
            for kw, standard_degree in EDUCATION_KEYWORDS:
                if kw in lower_line:
                    # Look for year (4 digits)
                    year_match = re.search(r"\b(19\d\d|20\d\d)\b", stripped)
                    year = year_match.group(0) if year_match else None

                    # Deduplicate degree entry
                    if not any(e.degree == standard_degree for e in results):
                        results.append(
                            Education(
                                degree=standard_degree,
                                institution=stripped if len(stripped) < 120 else stripped[:120],
                                year=year,
                                field_of_study=None,
                            )
                        )
                    break
        return results

    def extract_certifications(self, text: str, sections: Dict[str, str]) -> List[Certification]:
        """Extract certificates from certification section or full text."""
        cert_text = sections.get("certifications", "")
        certs: List[Certification] = []
        if not cert_text:
            return certs

        for line in cert_text.split("\n"):
            line = line.strip()
            # Clean bullet points
            cleaned = re.sub(r"^[\*•\-\d\.]+\s*", "", line).strip()
            if 4 <= len(cleaned) <= 100:
                year_match = re.search(r"\b(20\d\d)\b", cleaned)
                certs.append(
                    Certification(
                        name=cleaned,
                        issuer=None,
                        year=year_match.group(0) if year_match else None,
                    )
                )
        return certs

    def extract_projects(self, text: str, sections: Dict[str, str]) -> List[Dict[str, str]]:
        """Extract projects from the projects section of the resume."""
        proj_text = sections.get("projects", "")
        projects: List[Dict[str, str]] = []
        if not proj_text:
            return projects

        blocks = [b.strip() for b in proj_text.split("\n\n") if b.strip()]
        if len(blocks) == 1 and "\n" in blocks[0]:
            # Group by lines when blank lines are absent
            lines = [re.sub(r"^[\*•\-\d\.]+\s*", "", l.strip()).strip() for l in proj_text.split("\n") if l.strip()]
            for line in lines[:8]:
                if len(line) > 5:
                    parts = line.split(":", 1) if ":" in line else line.split(" - ", 1)
                    title = parts[0].strip()[:120]
                    desc = parts[1].strip()[:300] if len(parts) > 1 else line[:300]
                    projects.append({"title": title, "description": desc})
            return projects

        for block in blocks[:8]:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue
            title = re.sub(r"^[\*•\-\d\.]+\s*", "", lines[0]).strip()[:120]
            desc = " ".join(lines[1:])[:400] if len(lines) > 1 else title
            projects.append({"title": title, "description": desc})
        return projects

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

    def determine_experience_level(self, years: float) -> ExperienceLevel:
        """Determine standard experience level from years."""
        if years < 1.0:
            return ExperienceLevel.FRESHER
        elif years < 3.0:
            return ExperienceLevel.JUNIOR
        elif years < 6.0:
            return ExperienceLevel.MID
        else:
            return ExperienceLevel.SENIOR

    def parse_cv(self, file_path: str, original_filename: str) -> CandidateProfile:
        """Execute the full end-to-end CV parsing pipeline on a local file."""
        logger.info(f"Processing candidate CV from file: {file_path}")

        # 1. Extract raw text
        raw_text = extract_text_from_file(file_path)
        if not raw_text.strip():
            raise ValueError(f"Extracted document content is empty in '{original_filename}'.")

        # 2. Segment into sections
        sections = segment_sections(raw_text)

        # 3. Extract contact info
        emails = extract_emails(raw_text)
        phones = extract_phone_numbers(raw_text)
        name = self.extract_name(raw_text, sections)

        contact = ContactInfo(
            name=name,
            email=emails[0] if emails else None,
            phone=phones[0] if phones else None,
        )

        # 4. Extract skills
        skills = extract_skills_from_text(raw_text)
        categorized_skills = self.categorize_skills(skills)

        # 5. Extract experience & calculate years
        exp_text = sections.get("experience", "")
        total_years = calculate_years_from_text(exp_text if exp_text else raw_text)
        exp_level = self.determine_experience_level(total_years)

        work_experiences: List[WorkExperience] = []
        if exp_text:
            # Segment into jobs by double newlines or bullets
            paragraphs = [p.strip() for p in exp_text.split("\n\n") if len(p.strip()) > 20]
            for p in paragraphs[:5]:
                first_line = p.split("\n")[0]
                work_experiences.append(
                    WorkExperience(
                        title=first_line[:100],
                        description=p[:300],
                        years=round(total_years / max(1, len(paragraphs)), 1),
                    )
                )

        # 6. Extract education, certifications, and projects
        education = self.extract_education(raw_text, sections)
        certifications = self.extract_certifications(raw_text, sections)
        projects = self.extract_projects(raw_text, sections)

        # 7. Summary
        summary = sections.get("summary", "")
        if not summary and len(raw_text) > 0:
            # First 250 characters as summary preview
            summary = raw_text[:250].replace("\n", " ").strip()

        profile = CandidateProfile(
            name=name or (Path(original_filename).stem.replace("_", " ").title()),
            contact_info=contact,
            skills=skills,
            categorized_skills=categorized_skills,
            work_experience=work_experiences,
            total_experience_years=total_years,
            experience_level=exp_level,
            education=education,
            certifications=certifications,
            projects=projects,
            summary=summary,
            raw_text=raw_text[:2000],  # keep truncated raw for inspection
        )

        logger.info(
            f"Successfully parsed CV for '{profile.name}' | Skills: {len(skills)} | Exp: {total_years} yrs ({exp_level.value})"
        )
        return profile

    async def initialize(self):
        """Async initialization."""
        self._init_spacy()

    async def process_cv(self, file_path) -> ProcessingResult:
        """Async wrapper for processing a CV document."""
        try:
            p = Path(file_path)
            profile = self.parse_cv(file_path=str(p), original_filename=p.name)
            return ProcessingResult(candidate_profile=profile, success=True, confidence_score=0.9)
        except Exception as e:
            logger.error(f"Failed to process CV {file_path}: {e}")
            return ProcessingResult(candidate_profile=None, success=False, error=str(e))

    async def batch_process_cvs(self, file_paths: list, max_concurrent: int = 5) -> list:
        """Batch process multiple CV documents."""
        results = []
        for fp in file_paths:
            res = await self.process_cv(fp)
            results.append(res)
        return results


# Singleton instance
cv_agent = CVProcessingAgent()
cv_processing_agent = cv_agent
