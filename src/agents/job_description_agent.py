"""Job Description Agent for analyzing and structuring job descriptions using NLP."""

import asyncio
import re
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum

import spacy
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from loguru import logger

from src.models.schemas import (
    StructuredJobDescription, JobRequirements, CategorizedSkills, 
    ExperienceLevel, ContactInfo
)
from src.utils.text_cleaner import TextCleaner, TextType


class AnalysisError(Exception):
    """Base exception for job description analysis errors."""
    pass


class ModelLoadError(AnalysisError):
    """Raised when AI models fail to load."""
    pass


@dataclass
class SkillTaxonomy:
    """Skill taxonomy for consistent categorization."""
    technical_skills: Set[str]
    soft_skills: Set[str]
    domain_skills: Set[str]
    tools: Set[str]
    languages: Set[str]
    certifications: Set[str]


class JobDescriptionAgent:
    """Advanced job description analyzer using multiple NLP models."""
    
    def __init__(self):
        self.text_cleaner = TextCleaner()
        self.nlp = None
        self.classifier = None
        self.skill_extractor = None
        self.skill_taxonomy = self._load_skill_taxonomy()
        self._models_loaded = False
    
    async def initialize(self):
        """Initialize NLP models asynchronously."""
        if self._models_loaded:
            return
        
        logger.info("Initializing Job Description Agent models...")
        
        try:
            # Load spaCy model
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("✓ spaCy model loaded")
            
            # Load classification model for experience level detection
            self.classifier = pipeline(
                "text-classification",
                model="microsoft/DialoGPT-medium",
                return_all_scores=True
            )
            logger.info("✓ Classification model loaded")
            
            # Load skill extraction model (using NER)
            self.skill_extractor = pipeline(
                "ner",
                model="dbmdz/bert-large-cased-finetuned-conll03-english",
                aggregation_strategy="simple"
            )
            logger.info("✓ Skill extraction model loaded")
            
            self._models_loaded = True
            logger.info("Job Description Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing models: {e}")
            raise ModelLoadError(f"Failed to load NLP models: {e}")
    
    def _load_skill_taxonomy(self) -> SkillTaxonomy:
        """Load predefined skill taxonomy for categorization."""
        return SkillTaxonomy(
            technical_skills={
                # Programming Languages
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust',
                'php', 'ruby', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql',
                
                # Web Technologies
                'html', 'css', 'react', 'angular', 'vue', 'node.js', 'express',
                'django', 'flask', 'spring', 'asp.net', 'laravel', 'rails',
                
                # Databases
                'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
                'oracle', 'sqlite', 'cassandra', 'dynamodb',
                
                # Cloud & DevOps
                'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins',
                'terraform', 'ansible', 'chef', 'puppet', 'gitlab', 'github',
                
                # Data & AI
                'machine learning', 'deep learning', 'tensorflow', 'pytorch',
                'scikit-learn', 'pandas', 'numpy', 'spark', 'hadoop', 'kafka',
                
                # Mobile
                'ios', 'android', 'react native', 'flutter', 'xamarin',
                
                # Other Technologies
                'microservices', 'rest api', 'graphql', 'websockets', 'grpc',
                'blockchain', 'ethereum', 'solidity'
            },
            
            soft_skills={
                'communication', 'leadership', 'teamwork', 'problem solving',
                'critical thinking', 'creativity', 'adaptability', 'time management',
                'project management', 'analytical thinking', 'attention to detail',
                'collaboration', 'mentoring', 'presentation', 'negotiation',
                'customer service', 'conflict resolution', 'decision making',
                'strategic thinking', 'innovation', 'emotional intelligence'
            },
            
            domain_skills={
                'fintech', 'healthcare', 'e-commerce', 'gaming', 'education',
                'automotive', 'aerospace', 'telecommunications', 'media',
                'retail', 'manufacturing', 'logistics', 'real estate',
                'cybersecurity', 'data science', 'artificial intelligence',
                'machine learning', 'blockchain', 'iot', 'ar/vr'
            },
            
            tools={
                'git', 'jira', 'confluence', 'slack', 'teams', 'zoom',
                'figma', 'sketch', 'adobe', 'photoshop', 'illustrator',
                'tableau', 'power bi', 'excel', 'google analytics',
                'postman', 'swagger', 'vs code', 'intellij', 'eclipse'
            },
            
            languages={
                'english', 'spanish', 'french', 'german', 'chinese', 'japanese',
                'korean', 'portuguese', 'italian', 'russian', 'arabic', 'hindi'
            },
            
            certifications={
                'aws certified', 'azure certified', 'google cloud certified',
                'pmp', 'scrum master', 'cissp', 'ceh', 'comptia', 'cisco',
                'microsoft certified', 'oracle certified', 'salesforce certified'
            }
        )
    
    async def analyze_job_description(self, jd_text: str) -> StructuredJobDescription:
        """
        Analyze and structure a job description.
        
        Args:
            jd_text: Raw job description text
            
        Returns:
            StructuredJobDescription object
        """
        if not self._models_loaded:
            await self.initialize()
        
        logger.info("Analyzing job description...")
        
        try:
            # Clean the text
            cleaned_text = self.text_cleaner.clean_text(jd_text, TextType.JOB_DESCRIPTION)
            
            # Extract sections
            sections = self.text_cleaner.extract_sections(cleaned_text, TextType.JOB_DESCRIPTION)
            
            # Extract basic information
            title = self._extract_job_title(cleaned_text)
            summary = self._extract_summary(sections, cleaned_text)
            
            # Extract requirements
            requirements = await self._extract_requirements(sections, cleaned_text)
            
            # Extract responsibilities
            responsibilities = self._extract_responsibilities(sections, cleaned_text)
            
            # Extract company information
            company_info = self._extract_company_info(sections, cleaned_text)
            
            # Extract additional details
            salary_range = self._extract_salary_range(cleaned_text)
            location = self._extract_location(cleaned_text)
            employment_type = self._extract_employment_type(cleaned_text)
            remote_work = self._detect_remote_work(cleaned_text)
            
            structured_jd = StructuredJobDescription(
                title=title,
                summary=summary,
                requirements=requirements,
                responsibilities=responsibilities,
                company_info=company_info,
                salary_range=salary_range,
                location=location,
                employment_type=employment_type,
                remote_work=remote_work
            )
            
            logger.info(f"Job description analyzed successfully: {title}")
            return structured_jd
            
        except Exception as e:
            logger.error(f"Error analyzing job description: {e}")
            raise AnalysisError(f"Failed to analyze job description: {e}")
    
    def _extract_job_title(self, text: str) -> str:
        """Extract job title from text."""
        lines = text.split('\n')
        
        # Look for title patterns in first few lines
        title_patterns = [
            r'^(.+?)\s*(?:position|role|job|opening)?\s*$',
            r'^(?:position|role|job):\s*(.+)$',
            r'^(.+?)\s*-\s*job\s+description',
        ]
        
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            if not line or len(line) < 3:
                continue
                
            for pattern in title_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    title = match.group(1).strip()
                    if 3 <= len(title) <= 100:  # Reasonable title length
                        return title
        
        # Fallback: use first non-empty line
        for line in lines[:3]:
            line = line.strip()
            if line and 3 <= len(line) <= 100:
                return line
        
        return "Unknown Position"
    
    def _extract_summary(self, sections: Dict[str, str], text: str) -> str:
        """Extract job summary."""
        # Try to get from sections first
        for section_name in ['description', 'summary', 'overview']:
            if section_name in sections:
                summary = sections[section_name]
                if len(summary) > 50:
                    return summary[:500]  # Limit summary length
        
        # Fallback: use first paragraph
        paragraphs = text.split('\n\n')
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if len(paragraph) > 50:
                return paragraph[:500]
        
        return "No summary available"
    
    async def _extract_requirements(self, sections: Dict[str, str], text: str) -> JobRequirements:
        """Extract job requirements including skills and experience."""
        # Get requirements text
        requirements_text = ""
        for section_name in ['requirements', 'qualifications', 'skills']:
            if section_name in sections:
                requirements_text += sections[section_name] + "\n"
        
        if not requirements_text:
            requirements_text = text  # Use full text as fallback
        
        # Extract skills
        required_skills = await self._extract_skills(requirements_text, is_required=True)
        preferred_skills = await self._extract_skills(requirements_text, is_required=False)
        
        # Extract experience level
        experience_level = self._extract_experience_level(requirements_text)
        min_exp, max_exp = self._extract_experience_years(requirements_text)
        
        # Extract education requirements
        education_requirements = self._extract_education_requirements(requirements_text)
        
        # Extract certifications
        required_certs, preferred_certs = self._extract_certifications(requirements_text)
        
        return JobRequirements(
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            experience_level=experience_level,
            min_experience_years=min_exp,
            max_experience_years=max_exp,
            education_requirements=education_requirements,
            certifications_required=required_certs,
            certifications_preferred=preferred_certs
        )
    
    async def _extract_skills(self, text: str, is_required: bool = True) -> CategorizedSkills:
        """Extract and categorize skills from text."""
        skills = CategorizedSkills()
        
        # Use NLP to extract entities
        doc = self.nlp(text.lower())
        
        # Extract skills using multiple methods
        extracted_skills = set()
        
        # Method 1: Direct matching with taxonomy
        for skill in self.skill_taxonomy.technical_skills:
            if skill.lower() in text.lower():
                extracted_skills.add(skill)
        
        # Method 2: NER extraction for organizations/technologies
        try:
            entities = self.skill_extractor(text)
            for entity in entities:
                if entity['entity_group'] in ['ORG', 'MISC'] and len(entity['word']) > 2:
                    extracted_skills.add(entity['word'].lower())
        except Exception as e:
            logger.warning(f"NER extraction failed: {e}")
        
        # Method 3: Pattern-based extraction
        skill_patterns = [
            r'(?:experience with|knowledge of|proficient in|skilled in)\s+([^.]+)',
            r'(?:must have|required|essential):\s*([^.]+)',
            r'(?:technologies|tools|languages):\s*([^.]+)',
        ]
        
        for pattern in skill_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Split by common delimiters
                skill_items = re.split(r'[,;/&\n]', match)
                for item in skill_items:
                    item = item.strip().lower()
                    if 2 <= len(item) <= 30:
                        extracted_skills.add(item)
        
        # Categorize extracted skills
        for skill in extracted_skills:
            skill_lower = skill.lower()
            
            if skill_lower in self.skill_taxonomy.technical_skills:
                skills.technical.append(skill)
            elif skill_lower in self.skill_taxonomy.soft_skills:
                skills.soft.append(skill)
            elif skill_lower in self.skill_taxonomy.domain_skills:
                skills.domain.append(skill)
            elif skill_lower in self.skill_taxonomy.tools:
                skills.tools.append(skill)
            elif skill_lower in self.skill_taxonomy.languages:
                skills.languages.append(skill)
            elif skill_lower in self.skill_taxonomy.certifications:
                skills.certifications.append(skill)
            else:
                # Default to technical if uncertain
                skills.technical.append(skill)
        
        # Remove duplicates and sort
        skills.technical = sorted(list(set(skills.technical)))
        skills.soft = sorted(list(set(skills.soft)))
        skills.domain = sorted(list(set(skills.domain)))
        skills.tools = sorted(list(set(skills.tools)))
        skills.languages = sorted(list(set(skills.languages)))
        skills.certifications = sorted(list(set(skills.certifications)))
        
        return skills
    
    def _extract_experience_level(self, text: str) -> ExperienceLevel:
        """Extract experience level from text."""
        text_lower = text.lower()
        
        # Define patterns for each level
        level_patterns = {
            ExperienceLevel.ENTRY: [
                r'entry.?level', r'junior', r'graduate', r'new grad', r'0.?2 years',
                r'fresh', r'beginner', r'trainee', r'intern'
            ],
            ExperienceLevel.JUNIOR: [
                r'junior', r'1.?3 years', r'2.?4 years', r'early career'
            ],
            ExperienceLevel.MID: [
                r'mid.?level', r'intermediate', r'3.?5 years', r'4.?6 years',
                r'5.?7 years', r'experienced'
            ],
            ExperienceLevel.SENIOR: [
                r'senior', r'5\+ years', r'6\+ years', r'7\+ years', r'8\+ years',
                r'lead', r'principal', r'expert'
            ],
            ExperienceLevel.LEAD: [
                r'lead', r'team lead', r'tech lead', r'principal', r'architect',
                r'10\+ years', r'manager'
            ],
            ExperienceLevel.EXECUTIVE: [
                r'director', r'vp', r'vice president', r'cto', r'ceo', r'head of',
                r'15\+ years', r'executive'
            ]
        }
        
        # Score each level
        level_scores = {}
        for level, patterns in level_patterns.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, text_lower))
                score += matches
            level_scores[level] = score
        
        # Return level with highest score
        if level_scores:
            best_level = max(level_scores, key=level_scores.get)
            if level_scores[best_level] > 0:
                return best_level
        
        # Default to mid-level if no clear indication
        return ExperienceLevel.MID
    
    def _extract_experience_years(self, text: str) -> Tuple[Optional[int], Optional[int]]:
        """Extract minimum and maximum experience years."""
        # Patterns for experience years
        patterns = [
            r'(\d+)\+?\s*(?:to|\-)\s*(\d+)\s*years?',  # "3-5 years", "3 to 5 years"
            r'(\d+)\+\s*years?',  # "5+ years"
            r'minimum\s+(\d+)\s*years?',  # "minimum 3 years"
            r'at least\s+(\d+)\s*years?',  # "at least 2 years"
            r'(\d+)\s*years?\s*(?:of\s+)?experience',  # "5 years experience"
        ]
        
        min_years = None
        max_years = None
        
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                if isinstance(match, tuple):
                    # Range pattern
                    try:
                        start, end = int(match[0]), int(match[1])
                        if not min_years or start < min_years:
                            min_years = start
                        if not max_years or end > max_years:
                            max_years = end
                    except ValueError:
                        continue
                else:
                    # Single number pattern
                    try:
                        years = int(match)
                        if '+' in pattern or 'minimum' in pattern or 'at least' in pattern:
                            if not min_years or years < min_years:
                                min_years = years
                        else:
                            if not min_years:
                                min_years = years
                            if not max_years:
                                max_years = years
                    except ValueError:
                        continue
        
        return min_years, max_years
    
    def _extract_education_requirements(self, text: str) -> List[str]:
        """Extract education requirements."""
        education_requirements = []
        
        # Common degree patterns
        degree_patterns = [
            r'bachelor[\'s]*\s+(?:degree\s+)?(?:in\s+)?([^.]+)',
            r'master[\'s]*\s+(?:degree\s+)?(?:in\s+)?([^.]+)',
            r'phd\s+(?:in\s+)?([^.]+)',
            r'doctorate\s+(?:in\s+)?([^.]+)',
            r'(?:bs|ba|ms|ma|mba|phd)\s+(?:in\s+)?([^.]+)',
        ]
        
        text_lower = text.lower()
        
        for pattern in degree_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                field = match.strip()
                if field and len(field) < 100:
                    education_requirements.append(field.title())
        
        # General education requirements
        general_patterns = [
            r'(?:bachelor|master|phd|doctorate|degree)',
            r'(?:university|college)\s+(?:degree|education)',
            r'(?:undergraduate|graduate)\s+degree',
        ]
        
        for pattern in general_patterns:
            if re.search(pattern, text_lower):
                education_requirements.append("Degree required")
                break
        
        return list(set(education_requirements))
    
    def _extract_certifications(self, text: str) -> Tuple[List[str], List[str]]:
        """Extract required and preferred certifications."""
        required_certs = []
        preferred_certs = []
        
        # Look for certification mentions
        cert_patterns = [
            r'(?:certified|certification)\s+(?:in\s+)?([^.]+)',
            r'([^.\s]+)\s+certified',
            r'(?:aws|azure|google cloud|microsoft|oracle|cisco|comptia|pmp|scrum)\s+certified',
        ]
        
        text_lower = text.lower()
        
        for pattern in cert_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                cert = match.strip()
                if cert and 2 <= len(cert) <= 50:
                    # Determine if required or preferred based on context
                    if any(keyword in text_lower for keyword in ['required', 'must have', 'essential']):
                        required_certs.append(cert.title())
                    else:
                        preferred_certs.append(cert.title())
        
        # Check against known certifications
        for cert in self.skill_taxonomy.certifications:
            if cert.lower() in text_lower:
                if any(keyword in text_lower for keyword in ['required', 'must have', 'essential']):
                    required_certs.append(cert.title())
                else:
                    preferred_certs.append(cert.title())
        
        return list(set(required_certs)), list(set(preferred_certs))
    
    def _extract_responsibilities(self, sections: Dict[str, str], text: str) -> List[str]:
        """Extract job responsibilities."""
        responsibilities = []
        
        # Get responsibilities text
        resp_text = ""
        for section_name in ['responsibilities', 'duties', 'role']:
            if section_name in sections:
                resp_text = sections[section_name]
                break
        
        if not resp_text:
            # Look for responsibility patterns in full text
            resp_patterns = [
                r'(?:responsibilities|duties|you will):\s*([^.]+(?:\.[^.]+)*)',
                r'(?:key responsibilities|main duties):\s*([^.]+(?:\.[^.]+)*)',
            ]
            
            for pattern in resp_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    resp_text = match.group(1)
                    break
        
        if resp_text:
            # Split into individual responsibilities
            lines = resp_text.split('\n')
            for line in lines:
                line = line.strip()
                # Remove bullet points and numbering
                line = re.sub(r'^[\-\*\•\d+\.\)]\s*', '', line)
                if line and len(line) > 10:
                    responsibilities.append(line)
        
        return responsibilities[:10]  # Limit to 10 responsibilities
    
    def _extract_company_info(self, sections: Dict[str, str], text: str) -> Optional[str]:
        """Extract company information."""
        # Look for company section
        for section_name in ['company', 'about us', 'about the company']:
            if section_name in sections:
                return sections[section_name][:500]  # Limit length
        
        # Look for company patterns
        company_patterns = [
            r'(?:about us|about the company|company overview):\s*([^.]+(?:\.[^.]+)*)',
            r'(?:we are|our company):\s*([^.]+(?:\.[^.]+)*)',
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1)[:500]
        
        return None
    
    def _extract_salary_range(self, text: str) -> Optional[str]:
        """Extract salary range information."""
        salary_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:to|\-)\s*\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:per year|annually|/year)',
            r'salary:\s*\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'(\d{1,3}(?:,\d{3})*)\s*(?:to|\-)\s*(\d{1,3}(?:,\d{3})*)\s*(?:k|thousand)',
        ]
        
        for pattern in salary_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)
        
        return None
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract job location."""
        location_patterns = [
            r'location:\s*([^.\n]+)',
            r'based in\s+([^.\n]+)',
            r'(?:city|state|country):\s*([^.\n]+)',
            r'([A-Z][a-z]+,\s*[A-Z]{2})',  # City, State format
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                if 2 <= len(location) <= 100:
                    return location
        
        return None
    
    def _extract_employment_type(self, text: str) -> Optional[str]:
        """Extract employment type."""
        text_lower = text.lower()
        
        employment_types = {
            'full-time': ['full time', 'full-time', 'fulltime'],
            'part-time': ['part time', 'part-time', 'parttime'],
            'contract': ['contract', 'contractor', 'freelance'],
            'temporary': ['temporary', 'temp', 'interim'],
            'internship': ['internship', 'intern', 'co-op'],
        }
        
        for emp_type, keywords in employment_types.items():
            if any(keyword in text_lower for keyword in keywords):
                return emp_type
        
        return None
    
    def _detect_remote_work(self, text: str) -> bool:
        """Detect if remote work is available."""
        text_lower = text.lower()
        
        remote_keywords = [
            'remote', 'work from home', 'wfh', 'telecommute',
            'distributed', 'virtual', 'anywhere'
        ]
        
        return any(keyword in text_lower for keyword in remote_keywords)
    
    async def batch_analyze_job_descriptions(
        self, 
        job_descriptions: List[str],
        max_concurrent: int = 5
    ) -> List[StructuredJobDescription]:
        """
        Analyze multiple job descriptions concurrently.
        
        Args:
            job_descriptions: List of job description texts
            max_concurrent: Maximum concurrent processing
            
        Returns:
            List of StructuredJobDescription objects
        """
        if not self._models_loaded:
            await self.initialize()
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def analyze_single(jd_text):
            async with semaphore:
                return await self.analyze_job_description(jd_text)
        
        logger.info(f"Starting batch analysis of {len(job_descriptions)} job descriptions")
        
        tasks = [analyze_single(jd) for jd in job_descriptions]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error analyzing job description {i}: {result}")
                # Create a minimal structured JD for failed analysis
                processed_results.append(StructuredJobDescription(
                    title="Analysis Failed",
                    summary=f"Failed to analyze: {str(result)}",
                    requirements=JobRequirements(
                        required_skills=CategorizedSkills(),
                        preferred_skills=CategorizedSkills(),
                        experience_level=ExperienceLevel.MID,
                        education_requirements=[]
                    ),
                    responsibilities=[]
                ))
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(f"Batch analysis complete: {successful}/{len(job_descriptions)} successful")
        
        return processed_results


# Global job description agent instance
job_description_agent = JobDescriptionAgent()