"""CV Processing Agent for extracting structured data from CVs."""

import asyncio
import re
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Set, Union
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

import spacy
from loguru import logger

from src.models.schemas import (
    CandidateProfile, ContactInfo, WorkExperience, Education, 
    Certification, CategorizedSkills, ExperienceLevel
)
from src.utils.pdf_processor import pdf_processor, ExtractionResult
from src.utils.text_cleaner import text_cleaner, TextType


class CVProcessingError(Exception):
    """Base exception for CV processing errors."""
    pass


class InvalidCVFormatError(CVProcessingError):
    """Raised when CV format is invalid or unreadable."""
    pass


@dataclass
class ProcessingResult:
    """Result of CV processing."""
    candidate_profile: Optional[CandidateProfile]
    success: bool
    error_message: Optional[str] = None
    confidence_score: float = 0.0
    processing_time: float = 0.0


class CVProcessingAgent:
    """Advanced CV processing agent with structured data extraction."""
    
    def __init__(self):
        self.nlp = None
        self._models_loaded = False
        self._date_patterns = self._compile_date_patterns()
        self._skill_keywords = self._load_skill_keywords()
    
    async def initialize(self):
        """Initialize NLP models."""
        if self._models_loaded:
            return
        
        logger.info("Initializing CV Processing Agent...")
        
        try:
            # Load spaCy model
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("✓ spaCy model loaded")
            
            self._models_loaded = True
            logger.info("CV Processing Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing CV processing models: {e}")
            raise CVProcessingError(f"Failed to load NLP models: {e}")
    
    def _compile_date_patterns(self) -> List[re.Pattern]:
        """Compile date regex patterns."""
        patterns = [
            # MM/YYYY, MM-YYYY
            r'(\d{1,2})[/-](\d{4})',
            # Month YYYY
            r'(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})',
            # YYYY-MM, YYYY/MM
            r'(\d{4})[/-](\d{1,2})',
            # Just year
            r'(\d{4})',
            # Present, Current, Now
            r'(present|current|now|ongoing)',
        ]
        
        return [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
    
    def _load_skill_keywords(self) -> Dict[str, Set[str]]:
        """Load skill keywords for categorization."""
        return {
            'technical': {
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust',
                'react', 'angular', 'vue', 'node.js', 'django', 'flask', 'spring',
                'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
                'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins',
                'machine learning', 'deep learning', 'tensorflow', 'pytorch',
                'html', 'css', 'sql', 'git', 'linux', 'windows'
            },
            'soft': {
                'leadership', 'communication', 'teamwork', 'problem solving',
                'project management', 'analytical thinking', 'creativity',
                'time management', 'adaptability', 'critical thinking'
            },
            'tools': {
                'jira', 'confluence', 'slack', 'teams', 'figma', 'sketch',
                'tableau', 'power bi', 'excel', 'photoshop', 'illustrator'
            }
        }
    
    async def process_cv(self, file_path: Union[str, Path]) -> ProcessingResult:
        """
        Process a CV file and extract structured data.
        
        Args:
            file_path: Path to CV file
            
        Returns:
            ProcessingResult with extracted candidate profile
        """
        start_time = asyncio.get_event_loop().time()
        
        if not self._models_loaded:
            await self.initialize()
        
        file_path = Path(file_path)
        logger.info(f"Processing CV: {file_path}")
        
        try:
            # Extract text from PDF
            extraction_result = await pdf_processor.process_pdf(file_path)
            
            if not extraction_result.success:
                return ProcessingResult(
                    candidate_profile=None,
                    success=False,
                    error_message=f"PDF extraction failed: {extraction_result.error_message}",
                    processing_time=asyncio.get_event_loop().time() - start_time
                )
            
            # Clean and process text
            cleaned_text = text_cleaner.clean_text(extraction_result.text, TextType.CV)
            
            if not cleaned_text or len(cleaned_text.strip()) < 50:
                return ProcessingResult(
                    candidate_profile=None,
                    success=False,
                    error_message="Insufficient text content in CV",
                    processing_time=asyncio.get_event_loop().time() - start_time
                )
            
            # Extract structured data
            candidate_profile = await self._extract_candidate_profile(cleaned_text, str(file_path))
            
            # Calculate confidence score
            confidence = self._calculate_confidence(candidate_profile, cleaned_text)
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            logger.info(f"CV processed successfully: {candidate_profile.name} (confidence: {confidence:.2f})")
            
            return ProcessingResult(
                candidate_profile=candidate_profile,
                success=True,
                confidence_score=confidence,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error processing CV {file_path}: {e}")
            return ProcessingResult(
                candidate_profile=None,
                success=False,
                error_message=str(e),
                processing_time=asyncio.get_event_loop().time() - start_time
            )
    
    async def _extract_candidate_profile(self, text: str, file_path: str) -> CandidateProfile:
        """Extract candidate profile from CV text."""
        
        # Extract sections
        sections = text_cleaner.extract_sections(text, TextType.CV)
        
        # Extract basic information
        name = self._extract_name(text)
        contact_info = self._extract_contact_info(text)
        summary = self._extract_summary(sections, text)
        
        # Extract work experience
        work_experience = self._extract_work_experience(sections, text)
        
        # Extract education
        education = self._extract_education(sections, text)
        
        # Extract certifications
        certifications = self._extract_certifications(sections, text)
        
        # Extract skills
        skills = self._extract_skills(sections, text)
        
        # Calculate total experience
        total_experience = self._calculate_total_experience(work_experience)
        
        # Extract languages
        languages = self._extract_languages(text)
        
        return CandidateProfile(
            name=name,
            contact_info=contact_info,
            summary=summary,
            skills=skills,
            work_experience=work_experience,
            education=education,
            certifications=certifications,
            total_experience_years=total_experience,
            cv_file_path=file_path,
            languages_spoken=languages
        )
    
    def _extract_name(self, text: str) -> str:
        """Extract candidate name from CV text."""
        lines = text.split('\n')
        
        # Look for name in first few lines
        for line in lines[:5]:
            line = line.strip()
            if not line or len(line) < 3:
                continue
            
            # Skip common headers
            if any(header in line.lower() for header in ['curriculum vitae', 'resume', 'cv']):
                continue
            
            # Check if line looks like a name (2-4 words, proper case)
            words = line.split()
            if 2 <= len(words) <= 4:
                if all(word.istitle() or word.isupper() for word in words):
                    if not any(char.isdigit() for char in line):
                        return line
        
        # Fallback: use NLP to find person names
        doc = self.nlp(text[:500])  # Check first 500 chars
        for ent in doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                return ent.text
        
        return "Unknown Candidate"
    
    def _extract_contact_info(self, text: str) -> ContactInfo:
        """Extract contact information."""
        contact_data = text_cleaner.extract_contact_info(text)
        
        # Extract additional location info
        location = self._extract_location(text)
        
        return ContactInfo(
            email=contact_data.get('email'),
            phone=contact_data.get('phone'),
            linkedin=contact_data.get('linkedin'),
            github=contact_data.get('github'),
            website=contact_data.get('website'),
            location=location
        )
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from CV text."""
        location_patterns = [
            r'(?:address|location|based in|lives in):\s*([^\n]+)',
            r'([A-Z][a-z]+,\s*[A-Z]{2,})',  # City, State/Country
            r'([A-Z][a-z]+\s+[A-Z][a-z]+,\s*[A-Z]{2,})',  # City Name, State
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                if 3 <= len(location) <= 100:
                    return location
        
        return None
    
    def _extract_summary(self, sections: Dict[str, str], text: str) -> Optional[str]:
        """Extract professional summary."""
        # Check sections first
        for section_name in ['summary', 'profile', 'objective', 'about']:
            if section_name in sections:
                summary = sections[section_name]
                if len(summary) > 20:
                    return summary[:500]  # Limit length
        
        # Look for summary patterns
        summary_patterns = [
            r'(?:professional\s+)?(?:summary|profile|objective|about\s+me):\s*([^.]+(?:\.[^.]+)*)',
            r'(?:summary|profile):\s*([^.]+(?:\.[^.]+)*)',
        ]
        
        for pattern in summary_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                if len(summary) > 20:
                    return summary[:500]
        
        return None
    
    def _extract_work_experience(self, sections: Dict[str, str], text: str) -> List[WorkExperience]:
        """Extract work experience."""
        experiences = []
        
        # Get experience text
        exp_text = ""
        for section_name in ['experience', 'work experience', 'employment', 'professional experience']:
            if section_name in sections:
                exp_text = sections[section_name]
                break
        
        if not exp_text:
            # Look for experience patterns in full text
            exp_patterns = [
                r'(?:work\s+)?experience:\s*([^.]+(?:\.[^.]+)*)',
                r'(?:professional\s+)?experience:\s*([^.]+(?:\.[^.]+)*)',
            ]
            
            for pattern in exp_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    exp_text = match.group(1)
                    break
        
        if exp_text:
            # Parse individual experiences
            experiences = self._parse_work_experiences(exp_text)
        
        return experiences
    
    def _parse_work_experiences(self, text: str) -> List[WorkExperience]:
        """Parse individual work experiences from text."""
        experiences = []
        
        # Split by common delimiters
        entries = re.split(r'\n\s*\n|\n(?=[A-Z][^a-z]*[A-Z])', text)
        
        for entry in entries:
            entry = entry.strip()
            if len(entry) < 20:  # Skip very short entries
                continue
            
            experience = self._parse_single_experience(entry)
            if experience:
                experiences.append(experience)
        
        return experiences
    
    def _parse_single_experience(self, text: str) -> Optional[WorkExperience]:
        """Parse a single work experience entry."""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        # Extract job title and company (usually in first line)
        first_line = lines[0]
        job_title, company = self._parse_title_company(first_line)
        
        # Extract dates
        start_date, end_date, duration_months, is_current = self._extract_dates_from_text(text)
        
        # Extract responsibilities and achievements
        responsibilities = []
        achievements = []
        technologies = []
        
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
            
            # Remove bullet points
            line = re.sub(r'^[\-\*\•\d+\.\)]\s*', '', line)
            
            if len(line) > 10:
                # Categorize based on keywords
                if any(keyword in line.lower() for keyword in ['achieved', 'improved', 'increased', 'reduced']):
                    achievements.append(line)
                elif any(keyword in line.lower() for keyword in ['python', 'java', 'react', 'aws']):
                    technologies.extend(self._extract_technologies_from_line(line))
                else:
                    responsibilities.append(line)
        
        if not job_title or not company:
            return None
        
        return WorkExperience(
            job_title=job_title,
            company=company,
            duration_months=duration_months,
            start_date=start_date,
            end_date=end_date,
            is_current=is_current,
            responsibilities=responsibilities[:5],  # Limit to 5
            technologies_used=list(set(technologies)),
            achievements=achievements[:3]  # Limit to 3
        )
    
    def _parse_title_company(self, line: str) -> Tuple[str, str]:
        """Parse job title and company from a line."""
        # Common patterns: "Title at Company", "Title - Company", "Title, Company"
        patterns = [
            r'^(.+?)\s+at\s+(.+)$',
            r'^(.+?)\s*[-–—]\s*(.+)$',
            r'^(.+?),\s*(.+)$',
        ]
        
        for pattern in patterns:
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
                company = match.group(2).strip()
                if title and company:
                    return title, company
        
        # Fallback: assume entire line is job title
        return line, "Unknown Company"
    
    def _extract_dates_from_text(self, text: str) -> Tuple[Optional[str], Optional[str], int, bool]:
        """Extract start date, end date, duration, and current status."""
        dates_found = []
        is_current = False
        
        # Check for "present", "current", etc.
        if re.search(r'\b(present|current|now|ongoing)\b', text, re.IGNORECASE):
            is_current = True
        
        # Extract all dates
        for pattern in self._date_patterns:
            matches = pattern.findall(text)
            for match in matches:
                if isinstance(match, tuple):
                    dates_found.extend([m for m in match if m and not m.lower() in ['present', 'current', 'now']])
                else:
                    if match and not match.lower() in ['present', 'current', 'now']:
                        dates_found.append(match)
        
        # Parse dates
        parsed_dates = []
        for date_str in dates_found:
            parsed_date = self._parse_date_string(date_str)
            if parsed_date:
                parsed_dates.append(parsed_date)
        
        # Sort dates
        parsed_dates.sort()
        
        start_date = None
        end_date = None
        duration_months = 0
        
        if parsed_dates:
            start_date = parsed_dates[0]
            if len(parsed_dates) > 1 and not is_current:
                end_date = parsed_dates[-1]
            elif is_current:
                end_date = None
            
            # Calculate duration
            if start_date:
                start_year, start_month = self._parse_year_month(start_date)
                if is_current:
                    end_year, end_month = datetime.now().year, datetime.now().month
                elif end_date:
                    end_year, end_month = self._parse_year_month(end_date)
                else:
                    end_year, end_month = start_year, start_month
                
                duration_months = (end_year - start_year) * 12 + (end_month - start_month)
                duration_months = max(1, duration_months)  # At least 1 month
        
        return start_date, end_date, duration_months, is_current
    
    def _parse_date_string(self, date_str: str) -> Optional[str]:
        """Parse a date string into standardized format."""
        try:
            # Handle different date formats
            if re.match(r'^\d{4}$', date_str):
                return f"{date_str}-01"  # Year only
            elif re.match(r'^\d{1,2}/\d{4}$', date_str):
                month, year = date_str.split('/')
                return f"{year}-{month.zfill(2)}"
            elif re.match(r'^\d{4}/\d{1,2}$', date_str):
                year, month = date_str.split('/')
                return f"{year}-{month.zfill(2)}"
            
            # Handle month names
            month_map = {
                'january': '01', 'jan': '01', 'february': '02', 'feb': '02',
                'march': '03', 'mar': '03', 'april': '04', 'apr': '04',
                'may': '05', 'june': '06', 'jun': '06', 'july': '07', 'jul': '07',
                'august': '08', 'aug': '08', 'september': '09', 'sep': '09',
                'october': '10', 'oct': '10', 'november': '11', 'nov': '11',
                'december': '12', 'dec': '12'
            }
            
            for month_name, month_num in month_map.items():
                if month_name in date_str.lower():
                    year_match = re.search(r'\d{4}', date_str)
                    if year_match:
                        return f"{year_match.group()}-{month_num}"
            
        except Exception:
            pass
        
        return None
    
    def _parse_year_month(self, date_str: str) -> Tuple[int, int]:
        """Parse year and month from date string."""
        try:
            if '-' in date_str:
                year, month = date_str.split('-')
                return int(year), int(month)
            else:
                return int(date_str), 1
        except Exception:
            return datetime.now().year, 1
    
    def _extract_technologies_from_line(self, line: str) -> List[str]:
        """Extract technologies from a line of text."""
        technologies = []
        
        for category, skills in self._skill_keywords.items():
            if category == 'technical':
                for skill in skills:
                    if skill.lower() in line.lower():
                        technologies.append(skill)
        
        return technologies
    
    def _extract_education(self, sections: Dict[str, str], text: str) -> List[Education]:
        """Extract education information."""
        education_list = []
        
        # Get education text
        edu_text = ""
        for section_name in ['education', 'academic background', 'qualifications']:
            if section_name in sections:
                edu_text = sections[section_name]
                break
        
        if not edu_text:
            # Look for education patterns
            edu_patterns = [
                r'education:\s*([^.]+(?:\.[^.]+)*)',
                r'academic\s+background:\s*([^.]+(?:\.[^.]+)*)',
            ]
            
            for pattern in edu_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    edu_text = match.group(1)
                    break
        
        if edu_text:
            education_list = self._parse_education_entries(edu_text)
        
        return education_list
    
    def _parse_education_entries(self, text: str) -> List[Education]:
        """Parse education entries from text."""
        education_list = []
        
        # Split by lines or double newlines
        entries = re.split(r'\n\s*\n|\n(?=[A-Z])', text)
        
        for entry in entries:
            entry = entry.strip()
            if len(entry) < 10:
                continue
            
            education = self._parse_single_education(entry)
            if education:
                education_list.append(education)
        
        return education_list
    
    def _parse_single_education(self, text: str) -> Optional[Education]:
        """Parse a single education entry."""
        # Extract degree patterns
        degree_patterns = [
            r'(bachelor[\'s]*|bs|ba|b\.s\.|b\.a\.)\s+(?:of\s+|in\s+)?([^,\n]+)',
            r'(master[\'s]*|ms|ma|m\.s\.|m\.a\.)\s+(?:of\s+|in\s+)?([^,\n]+)',
            r'(phd|ph\.d\.|doctorate)\s+(?:in\s+)?([^,\n]+)',
            r'(diploma|certificate)\s+(?:in\s+)?([^,\n]+)',
        ]
        
        degree = None
        field_of_study = None
        
        for pattern in degree_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                degree = match.group(1).title()
                field_of_study = match.group(2).strip()
                break
        
        # Extract institution
        institution_patterns = [
            r'(?:from|at)\s+([^,\n]+(?:university|college|institute|school)[^,\n]*)',
            r'([^,\n]+(?:university|college|institute|school)[^,\n]*)',
        ]
        
        institution = None
        for pattern in institution_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                institution = match.group(1).strip()
                break
        
        # Extract graduation year
        year_match = re.search(r'\b(19|20)\d{2}\b', text)
        graduation_year = int(year_match.group()) if year_match else None
        
        # Extract GPA
        gpa_match = re.search(r'gpa[:\s]*(\d+\.?\d*)', text, re.IGNORECASE)
        gpa = float(gpa_match.group(1)) if gpa_match else None
        
        if not degree and not institution:
            return None
        
        return Education(
            degree=degree or "Unknown Degree",
            institution=institution or "Unknown Institution",
            field_of_study=field_of_study,
            graduation_year=graduation_year,
            gpa=gpa
        )
    
    def _extract_certifications(self, sections: Dict[str, str], text: str) -> List[Certification]:
        """Extract certifications."""
        certifications = []
        
        # Get certifications text
        cert_text = ""
        for section_name in ['certifications', 'certificates', 'licenses']:
            if section_name in sections:
                cert_text = sections[section_name]
                break
        
        if not cert_text:
            # Look for certification patterns
            cert_patterns = [
                r'certifications?:\s*([^.]+(?:\.[^.]+)*)',
                r'certificates?:\s*([^.]+(?:\.[^.]+)*)',
                r'licenses?:\s*([^.]+(?:\.[^.]+)*)',
            ]
            
            for pattern in cert_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    cert_text = match.group(1)
                    break
        
        if cert_text:
            certifications = self._parse_certifications(cert_text)
        
        return certifications
    
    def _parse_certifications(self, text: str) -> List[Certification]:
        """Parse certifications from text."""
        certifications = []
        
        # Split by lines
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        for line in lines:
            # Remove bullet points
            line = re.sub(r'^[\-\*\•\d+\.\)]\s*', '', line)
            
            if len(line) < 5:
                continue
            
            # Extract certification name and issuer
            cert_patterns = [
                r'^([^,]+),\s*(.+)$',  # "Cert Name, Issuer"
                r'^(.+?)\s+(?:by|from)\s+(.+)$',  # "Cert Name by Issuer"
                r'^(.+?)\s*[-–—]\s*(.+)$',  # "Cert Name - Issuer"
            ]
            
            name = line
            issuer = "Unknown Issuer"
            
            for pattern in cert_patterns:
                match = re.match(pattern, line)
                if match:
                    name = match.group(1).strip()
                    issuer = match.group(2).strip()
                    break
            
            # Extract dates
            issue_date = None
            expiry_date = None
            
            date_matches = re.findall(r'\b(19|20)\d{2}\b', line)
            if date_matches:
                if len(date_matches) == 1:
                    issue_date = date_matches[0]
                elif len(date_matches) >= 2:
                    issue_date = date_matches[0]
                    expiry_date = date_matches[1]
            
            certifications.append(Certification(
                name=name,
                issuer=issuer,
                issue_date=issue_date,
                expiry_date=expiry_date
            ))
        
        return certifications
    
    def _extract_skills(self, sections: Dict[str, str], text: str) -> CategorizedSkills:
        """Extract and categorize skills."""
        skills = CategorizedSkills()
        
        # Get skills text
        skills_text = ""
        for section_name in ['skills', 'technical skills', 'core competencies', 'expertise']:
            if section_name in sections:
                skills_text = sections[section_name]
                break
        
        if not skills_text:
            skills_text = text  # Use full text as fallback
        
        # Extract skills by category
        for category, keywords in self._skill_keywords.items():
            found_skills = []
            
            for skill in keywords:
                if skill.lower() in skills_text.lower():
                    found_skills.append(skill)
            
            # Set skills by category
            if category == 'technical':
                skills.technical = found_skills
            elif category == 'soft':
                skills.soft = found_skills
            elif category == 'tools':
                skills.tools = found_skills
        
        # Extract additional skills from skills section
        if skills_text and skills_text != text:
            additional_skills = self._extract_additional_skills(skills_text)
            skills.technical.extend(additional_skills)
        
        # Remove duplicates and sort
        skills.technical = sorted(list(set(skills.technical)))
        skills.soft = sorted(list(set(skills.soft)))
        skills.tools = sorted(list(set(skills.tools)))
        
        return skills
    
    def _extract_additional_skills(self, text: str) -> List[str]:
        """Extract additional skills from skills section."""
        skills = []
        
        # Split by common delimiters
        skill_items = re.split(r'[,;/\n\|]', text)
        
        for item in skill_items:
            item = item.strip()
            # Remove bullet points
            item = re.sub(r'^[\-\*\•\d+\.\)]\s*', '', item)
            
            if 2 <= len(item) <= 30 and not any(char.isdigit() for char in item):
                skills.append(item)
        
        return skills
    
    def _extract_languages(self, text: str) -> List[str]:
        """Extract spoken languages."""
        languages = []
        
        # Common language patterns
        language_patterns = [
            r'languages?:\s*([^.\n]+)',
            r'(?:fluent|native|proficient)\s+(?:in\s+)?([^.\n]+)',
            r'(?:speaks?|speaking)\s+([^.\n]+)',
        ]
        
        for pattern in language_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Split by common delimiters
                lang_items = re.split(r'[,;/&\n]', match)
                for item in lang_items:
                    item = item.strip()
                    if 2 <= len(item) <= 20 and item.isalpha():
                        languages.append(item.title())
        
        # Common languages to look for
        common_languages = [
            'english', 'spanish', 'french', 'german', 'chinese', 'japanese',
            'korean', 'portuguese', 'italian', 'russian', 'arabic', 'hindi'
        ]
        
        for lang in common_languages:
            if lang in text.lower():
                languages.append(lang.title())
        
        # Remove duplicates and return
        return list(set(languages))
    
    def _calculate_total_experience(self, work_experience: List[WorkExperience]) -> float:
        """Calculate total years of experience."""
        if not work_experience:
            return 0.0
        
        total_months = sum(exp.duration_months for exp in work_experience)
        return round(total_months / 12, 1)
    
    def _calculate_confidence(self, candidate_profile: CandidateProfile, text: str) -> float:
        """Calculate confidence score for extracted profile."""
        score = 0.0
        
        # Name extraction (20%)
        if candidate_profile.name and candidate_profile.name != "Unknown Candidate":
            score += 20.0
        
        # Contact info (20%)
        contact_score = 0.0
        if candidate_profile.contact_info.email:
            contact_score += 10.0
        if candidate_profile.contact_info.phone:
            contact_score += 5.0
        if candidate_profile.contact_info.location:
            contact_score += 5.0
        score += contact_score
        
        # Work experience (25%)
        if candidate_profile.work_experience:
            exp_score = min(25.0, len(candidate_profile.work_experience) * 8)
            score += exp_score
        
        # Education (15%)
        if candidate_profile.education:
            edu_score = min(15.0, len(candidate_profile.education) * 7)
            score += edu_score
        
        # Skills (15%)
        total_skills = len(candidate_profile.skills.get_all_skills())
        if total_skills > 0:
            skills_score = min(15.0, total_skills * 2)
            score += skills_score
        
        # Text quality (5%)
        if len(text) > 500:
            score += 5.0
        elif len(text) > 200:
            score += 3.0
        
        return min(100.0, score)
    
    def _extract_languages(self, text: str) -> List[str]:
        """Extract spoken languages."""
        languages = []
        
        # Common language patterns
        language_patterns = [
            r'languages?:\s*([^.\n]+)',
            r'(?:fluent|native|proficient)\s+(?:in\s+)?([^.\n]+)',
        ]
        
        for pattern in language_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                lang_text = match.group(1)
                # Split by common delimiters
                lang_items = re.split(r'[,;/\n]', lang_text)
                for item in lang_items:
                    item = item.strip().lower()
                    if 2 <= len(item) <= 20:
                        languages.append(item.title())
        
        return list(set(languages))
    
    def _calculate_total_experience(self, work_experience: List[WorkExperience]) -> float:
        """Calculate total years of experience."""
        if not work_experience:
            return 0.0
        
        total_months = sum(exp.duration_months for exp in work_experience)
        return round(total_months / 12, 1)
        common_languages = [
            'english', 'spanish', 'french', 'german', 'chinese', 'japanese',
            'korean', 'portuguese', 'italian', 'russian', 'arabic', 'hindi'
        ]
        
        for lang in common_languages:
            if lang in text.lower() and lang not in [l.lower() for l in languages]:
                languages.append(lang.title())
        
        return languages[:5]  # Limit to 5 languages
    
    def _calculate_confidence(self, profile: CandidateProfile, text: str) -> float:
        """Calculate confidence score for extracted profile."""
        score = 0.0
        
        # Name extraction (20%)
        if profile.name and profile.name != "Unknown Candidate":
            score += 0.2
        
        # Contact info (20%)
        contact_score = 0
        if profile.contact_info.email:
            contact_score += 0.1
        if profile.contact_info.phone:
            contact_score += 0.05
        if profile.contact_info.linkedin:
            contact_score += 0.05
        score += min(contact_score, 0.2)
        
        # Work experience (30%)
        if profile.work_experience:
            exp_score = min(len(profile.work_experience) * 0.1, 0.3)
            score += exp_score
        
        # Education (15%)
        if profile.education:
            edu_score = min(len(profile.education) * 0.075, 0.15)
            score += edu_score
        
        # Skills (15%)
        total_skills = len(profile.skills.get_all_skills())
        if total_skills > 0:
            skills_score = min(total_skills * 0.02, 0.15)
            score += skills_score
        
        return min(score, 1.0)
    
    async def batch_process_cvs(
        self, 
        file_paths: List[Union[str, Path]], 
        max_concurrent: int = 5
    ) -> List[ProcessingResult]:
        """
        Process multiple CV files concurrently.
        
        Args:
            file_paths: List of CV file paths
            max_concurrent: Maximum concurrent processing
            
        Returns:
            List of ProcessingResults
        """
        if not self._models_loaded:
            await self.initialize()
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_single(file_path):
            async with semaphore:
                return await self.process_cv(file_path)
        
        logger.info(f"Starting batch processing of {len(file_paths)} CVs")
        
        tasks = [process_single(path) for path in file_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error processing {file_paths[i]}: {result}")
                processed_results.append(ProcessingResult(
                    candidate_profile=None,
                    success=False,
                    error_message=str(result)
                ))
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in processed_results if r.success)
        logger.info(f"Batch processing complete: {successful}/{len(file_paths)} successful")
        
        return processed_results


# Global CV processing agent instance
cv_processing_agent = CVProcessingAgent()