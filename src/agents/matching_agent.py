"""Matching Agent for candidate-job matching using semantic similarity."""

import asyncio
import numpy as np
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from loguru import logger

from src.models.schemas import (
    CandidateProfile, StructuredJobDescription, MatchResult, 
    ScoreBreakdown, ExperienceLevel, CategorizedSkills
)
from config import settings


@dataclass
class DetailedSkillsScore:
    """Detailed skills scoring breakdown."""
    skills_score: float = 0.0
    technical_skills_score: float = 0.0
    soft_skills_score: float = 0.0
    domain_skills_score: float = 0.0
    tools_score: float = 0.0
    certifications_score: float = 0.0
    matched_skills: List[str] = None
    missing_skills: List[str] = None
    
    def __post_init__(self):
        if self.matched_skills is None:
            self.matched_skills = []
        if self.missing_skills is None:
            self.missing_skills = []


class MatchingError(Exception):
    """Base exception for matching errors."""
    pass


class ModelLoadError(MatchingError):
    """Raised when embedding models fail to load."""
    pass


@dataclass
class MatchingWeights:
    """Weights for different matching components."""
    skills: float = 0.4
    experience: float = 0.3
    education: float = 0.2
    additional: float = 0.1


class MatchingAgent:
    """Advanced matching agent using semantic similarity and weighted scoring."""
    
    def __init__(self):
        self.embedding_model = None
        self.weights = MatchingWeights(
            skills=settings.skills_weight,
            experience=settings.experience_weight,
            education=settings.education_weight,
            additional=settings.additional_weight
        )
        self._models_loaded = False
        self._skill_cache = {}
        self._experience_levels = self._create_experience_mapping()
    
    async def initialize(self):
        """Initialize embedding models."""
        if self._models_loaded:
            return
        
        logger.info("Initializing Matching Agent...")
        
        try:
            # Load sentence transformer model
            self.embedding_model = SentenceTransformer(settings.embedding_model)
            logger.info(f"✓ Embedding model loaded: {settings.embedding_model}")
            
            self._models_loaded = True
            logger.info("Matching Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing matching models: {e}")
            raise ModelLoadError(f"Failed to load embedding models: {e}")
    
    def _create_experience_mapping(self) -> Dict[ExperienceLevel, Tuple[int, int]]:
        """Create experience level to years mapping."""
        return {
            ExperienceLevel.ENTRY: (0, 2),
            ExperienceLevel.JUNIOR: (1, 4),
            ExperienceLevel.MID: (3, 7),
            ExperienceLevel.SENIOR: (5, 12),
            ExperienceLevel.LEAD: (8, 20),
            ExperienceLevel.EXECUTIVE: (15, 50)
        }
    
    async def match_candidate_to_job(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> MatchResult:
        """
        Match a candidate to a job description.
        
        Args:
            candidate: Candidate profile
            job_description: Structured job description
            
        Returns:
            MatchResult with detailed scoring
        """
        if not self._models_loaded:
            await self.initialize()
        
        logger.debug(f"Matching candidate {candidate.name} to job {job_description.title}")
        
        try:
            # Calculate individual scores
            skills_score = await self._calculate_skills_score(candidate, job_description)
            experience_score = self._calculate_experience_score(candidate, job_description)
            education_score = self._calculate_education_score(candidate, job_description)
            additional_score = self._calculate_additional_score(candidate, job_description)
            
            # Calculate weighted total score
            total_score = (
                skills_score.skills_score * self.weights.skills +
                experience_score * self.weights.experience +
                education_score * self.weights.education +
                additional_score * self.weights.additional
            )
            
            # Generate explanation and recommendations
            explanation = self._generate_explanation(
                candidate, job_description, skills_score, 
                experience_score, education_score, additional_score, total_score
            )
            
            recommendations = self._generate_recommendations(
                candidate, job_description, skills_score, total_score
            )
            
            # Create detailed score breakdown
            score_breakdown = ScoreBreakdown(
                skills_score=skills_score.skills_score,
                experience_score=experience_score,
                education_score=education_score,
                additional_score=additional_score,
                technical_skills_score=skills_score.technical_skills_score,
                soft_skills_score=skills_score.soft_skills_score,
                domain_skills_score=skills_score.domain_skills_score,
                tools_score=skills_score.tools_score,
                certifications_score=skills_score.certifications_score
            )
            
            return MatchResult(
                candidate_id=0,  # Will be set by caller
                job_description_id=0,  # Will be set by caller
                total_score=round(total_score, 2),
                score_breakdown=score_breakdown,
                explanation=explanation,
                recommendations=recommendations,
                matched_skills=skills_score.matched_skills,
                missing_skills=skills_score.missing_skills
            )
            
        except Exception as e:
            logger.error(f"Error matching candidate to job: {e}")
            raise MatchingError(f"Failed to match candidate: {e}")
    
    async def _calculate_skills_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> 'DetailedSkillsScore':
        """Calculate detailed skills matching score."""
        
        # Get all candidate skills
        candidate_skills = candidate.skills.get_all_skills()
        
        # Get required and preferred skills
        required_skills = job_description.requirements.required_skills.get_all_skills()
        preferred_skills = job_description.requirements.preferred_skills.get_all_skills()
        
        if not required_skills and not preferred_skills:
            return DetailedSkillsScore()
        
        # Calculate semantic similarity for each skill category
        technical_score = await self._calculate_category_similarity(
            candidate.skills.technical,
            job_description.requirements.required_skills.technical + 
            job_description.requirements.preferred_skills.technical
        )
        
        soft_skills_score = await self._calculate_category_similarity(
            candidate.skills.soft,
            job_description.requirements.required_skills.soft + 
            job_description.requirements.preferred_skills.soft
        )
        
        domain_score = await self._calculate_category_similarity(
            candidate.skills.domain,
            job_description.requirements.required_skills.domain + 
            job_description.requirements.preferred_skills.domain
        )
        
        tools_score = await self._calculate_category_similarity(
            candidate.skills.tools,
            job_description.requirements.required_skills.tools + 
            job_description.requirements.preferred_skills.tools
        )
        
        certifications_score = await self._calculate_category_similarity(
            candidate.skills.certifications,
            job_description.requirements.required_skills.certifications + 
            job_description.requirements.preferred_skills.certifications
        )
        
        # Find matched and missing skills
        matched_skills = self._find_matched_skills(candidate_skills, required_skills + preferred_skills)
        missing_skills = self._find_missing_skills(candidate_skills, required_skills)
        
        # Calculate overall skills score (weighted average)
        overall_score = (
            technical_score * 0.4 +
            soft_skills_score * 0.2 +
            domain_score * 0.2 +
            tools_score * 0.1 +
            certifications_score * 0.1
        )
        
        return DetailedSkillsScore(
            skills_score=overall_score,
            technical_skills_score=technical_score,
            soft_skills_score=soft_skills_score,
            domain_skills_score=domain_score,
            tools_score=tools_score,
            certifications_score=certifications_score,
            matched_skills=matched_skills,
            missing_skills=missing_skills
        )
    
    async def _calculate_category_similarity(
        self, 
        candidate_skills: List[str], 
        job_skills: List[str]
    ) -> float:
        """Calculate semantic similarity between skill categories."""
        if not candidate_skills or not job_skills:
            return 0.0
        
        try:
            # Get embeddings for candidate and job skills
            candidate_embeddings = await self._get_skill_embeddings(candidate_skills)
            job_embeddings = await self._get_skill_embeddings(job_skills)
            
            if candidate_embeddings is None or job_embeddings is None:
                return 0.0
            
            # Calculate cosine similarity matrix
            similarity_matrix = cosine_similarity(candidate_embeddings, job_embeddings)
            
            # Use maximum similarity for each job skill
            max_similarities = np.max(similarity_matrix, axis=0)
            
            # Return average of maximum similarities
            return float(np.mean(max_similarities)) * 100
            
        except Exception as e:
            logger.warning(f"Error calculating semantic similarity: {e}")
            # Fallback to exact matching
            return self._calculate_exact_match_score(candidate_skills, job_skills)
    
    async def _get_skill_embeddings(self, skills: List[str]) -> Optional[np.ndarray]:
        """Get embeddings for skills with caching."""
        if not skills:
            return None
        
        try:
            # Check cache first
            cache_key = tuple(sorted(skills))
            if cache_key in self._skill_cache:
                return self._skill_cache[cache_key]
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(skills)
            
            # Cache results
            self._skill_cache[cache_key] = embeddings
            
            return embeddings
            
        except Exception as e:
            logger.warning(f"Error generating embeddings: {e}")
            return None
    
    def _calculate_exact_match_score(self, candidate_skills: List[str], job_skills: List[str]) -> float:
        """Fallback exact matching score."""
        if not candidate_skills or not job_skills:
            return 0.0
        
        candidate_set = {skill.lower().strip() for skill in candidate_skills}
        job_set = {skill.lower().strip() for skill in job_skills}
        
        matches = len(candidate_set.intersection(job_set))
        return (matches / len(job_set)) * 100
    
    def _find_matched_skills(self, candidate_skills: List[str], job_skills: List[str]) -> List[str]:
        """Find skills that match between candidate and job."""
        candidate_set = {skill.lower().strip() for skill in candidate_skills}
        job_set = {skill.lower().strip() for skill in job_skills}
        
        matched = candidate_set.intersection(job_set)
        return list(matched)
    
    def _find_missing_skills(self, candidate_skills: List[str], required_skills: List[str]) -> List[str]:
        """Find required skills that candidate is missing."""
        candidate_set = {skill.lower().strip() for skill in candidate_skills}
        required_set = {skill.lower().strip() for skill in required_skills}
        
        missing = required_set - candidate_set
        return list(missing)
    
    def _calculate_experience_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate experience matching score."""
        
        # Get job requirements
        required_level = job_description.requirements.experience_level
        min_years = job_description.requirements.min_experience_years
        max_years = job_description.requirements.max_experience_years
        
        # Get candidate experience
        candidate_years = candidate.total_experience_years
        
        score = 0.0
        
        # Experience level matching (60% of experience score)
        level_score = self._calculate_experience_level_score(candidate_years, required_level)
        score += level_score * 0.6
        
        # Years of experience matching (40% of experience score)
        years_score = self._calculate_experience_years_score(candidate_years, min_years, max_years)
        score += years_score * 0.4
        
        return score
    
    def _calculate_experience_level_score(self, candidate_years: float, required_level: ExperienceLevel) -> float:
        """Calculate score based on experience level match."""
        if required_level not in self._experience_levels:
            return 50.0  # Default score if level not found
        
        min_required, max_required = self._experience_levels[required_level]
        
        if min_required <= candidate_years <= max_required:
            return 100.0  # Perfect match
        elif candidate_years < min_required:
            # Under-qualified
            gap = min_required - candidate_years
            return max(0.0, 100.0 - (gap * 20))  # Penalty for each year under
        else:
            # Over-qualified
            excess = candidate_years - max_required
            return max(70.0, 100.0 - (excess * 5))  # Smaller penalty for being over-qualified
    
    def _calculate_experience_years_score(
        self, 
        candidate_years: float, 
        min_years: Optional[int], 
        max_years: Optional[int]
    ) -> float:
        """Calculate score based on specific years requirement."""
        if min_years is None and max_years is None:
            return 100.0  # No specific requirement
        
        if min_years is not None and max_years is not None:
            # Range specified
            if min_years <= candidate_years <= max_years:
                return 100.0
            elif candidate_years < min_years:
                gap = min_years - candidate_years
                return max(0.0, 100.0 - (gap * 15))
            else:
                excess = candidate_years - max_years
                return max(80.0, 100.0 - (excess * 5))
        
        elif min_years is not None:
            # Only minimum specified
            if candidate_years >= min_years:
                return 100.0
            else:
                gap = min_years - candidate_years
                return max(0.0, 100.0 - (gap * 20))
        
        elif max_years is not None:
            # Only maximum specified
            if candidate_years <= max_years:
                return 100.0
            else:
                excess = candidate_years - max_years
                return max(70.0, 100.0 - (excess * 10))
        
        return 50.0  # Default
    
    def _calculate_education_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate education matching score."""
        
        education_requirements = job_description.requirements.education_requirements
        
        if not education_requirements:
            return 100.0  # No education requirements
        
        if not candidate.education:
            return 0.0  # No education provided
        
        score = 0.0
        
        # Check each requirement
        for requirement in education_requirements:
            req_lower = requirement.lower()
            
            # Check candidate's education
            for edu in candidate.education:
                edu_score = self._calculate_single_education_score(edu, req_lower)
                score = max(score, edu_score)  # Take best match
        
        return score
    
    def _calculate_single_education_score(self, education, requirement: str) -> float:
        """Calculate score for a single education entry against requirement."""
        degree_lower = education.degree.lower() if education.degree else ""
        field_lower = education.field_of_study.lower() if education.field_of_study else ""
        
        # Degree level matching
        degree_score = 0.0
        
        if "bachelor" in requirement or "bs" in requirement or "ba" in requirement:
            if any(term in degree_lower for term in ["bachelor", "bs", "ba", "b.s", "b.a"]):
                degree_score = 100.0
            elif any(term in degree_lower for term in ["master", "ms", "ma", "phd", "doctorate"]):
                degree_score = 100.0  # Higher degree satisfies lower requirement
            else:
                degree_score = 50.0  # Partial match
        
        elif "master" in requirement or "ms" in requirement or "ma" in requirement:
            if any(term in degree_lower for term in ["master", "ms", "ma", "m.s", "m.a"]):
                degree_score = 100.0
            elif any(term in degree_lower for term in ["phd", "doctorate"]):
                degree_score = 100.0  # Higher degree satisfies requirement
            elif any(term in degree_lower for term in ["bachelor", "bs", "ba"]):
                degree_score = 70.0  # Lower degree partial match
            else:
                degree_score = 30.0
        
        elif "phd" in requirement or "doctorate" in requirement:
            if any(term in degree_lower for term in ["phd", "ph.d", "doctorate"]):
                degree_score = 100.0
            elif any(term in degree_lower for term in ["master", "ms", "ma"]):
                degree_score = 80.0  # Close match
            else:
                degree_score = 40.0
        
        else:
            # General degree requirement
            if degree_lower:
                degree_score = 80.0
        
        # Field of study matching (if specified in requirement)
        field_score = 100.0  # Default if no field specified
        
        # Extract field from requirement
        field_keywords = [
            "computer science", "engineering", "business", "mathematics",
            "science", "technology", "management", "finance", "marketing"
        ]
        
        for keyword in field_keywords:
            if keyword in requirement:
                if keyword in field_lower:
                    field_score = 100.0
                    break
                else:
                    field_score = 60.0  # Field mismatch penalty
        
        # Combine degree and field scores
        return (degree_score * 0.7 + field_score * 0.3)
    
    def _calculate_additional_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate additional factors score."""
        
        score = 0.0
        
        # Certifications matching (40%)
        cert_score = self._calculate_certifications_score(candidate, job_description)
        score += cert_score * 0.4
        
        # Location matching (30%)
        location_score = self._calculate_location_score(candidate, job_description)
        score += location_score * 0.3
        
        # Language matching (20%)
        language_score = self._calculate_language_score(candidate, job_description)
        score += language_score * 0.2
        
        # Profile completeness (10%)
        completeness_score = self._calculate_completeness_score(candidate)
        score += completeness_score * 0.1
        
        return score
    
    def _calculate_certifications_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate certifications matching score."""
        
        required_certs = job_description.requirements.certifications_required
        preferred_certs = job_description.requirements.certifications_preferred
        
        if not required_certs and not preferred_certs:
            return 100.0  # No certification requirements
        
        if not candidate.certifications:
            return 0.0 if required_certs else 50.0  # No certifications
        
        candidate_cert_names = {cert.name.lower() for cert in candidate.certifications}
        
        score = 0.0
        
        # Check required certifications
        if required_certs:
            required_matches = 0
            for req_cert in required_certs:
                if any(req_cert.lower() in cert_name for cert_name in candidate_cert_names):
                    required_matches += 1
            
            required_score = (required_matches / len(required_certs)) * 100
            score += required_score * 0.7  # Required certs are 70% of cert score
        else:
            score += 70.0  # No required certs
        
        # Check preferred certifications
        if preferred_certs:
            preferred_matches = 0
            for pref_cert in preferred_certs:
                if any(pref_cert.lower() in cert_name for cert_name in candidate_cert_names):
                    preferred_matches += 1
            
            preferred_score = (preferred_matches / len(preferred_certs)) * 100
            score += preferred_score * 0.3  # Preferred certs are 30% of cert score
        else:
            score += 30.0  # No preferred certs
        
        return score
    
    def _calculate_location_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate location matching score."""
        
        job_location = job_description.location
        candidate_location = candidate.contact_info.location
        
        # If job allows remote work, location is less important
        if job_description.remote_work:
            return 90.0
        
        if not job_location:
            return 100.0  # No location requirement
        
        if not candidate_location:
            return 50.0  # No candidate location info
        
        # Simple location matching (can be enhanced with geocoding)
        job_loc_lower = job_location.lower()
        candidate_loc_lower = candidate_location.lower()
        
        if job_loc_lower == candidate_loc_lower:
            return 100.0  # Exact match
        
        # Check for city/state matches
        job_parts = job_loc_lower.split(',')
        candidate_parts = candidate_loc_lower.split(',')
        
        matches = 0
        for job_part in job_parts:
            job_part = job_part.strip()
            for candidate_part in candidate_parts:
                candidate_part = candidate_part.strip()
                if job_part in candidate_part or candidate_part in job_part:
                    matches += 1
                    break
        
        if matches > 0:
            return min(100.0, (matches / len(job_parts)) * 100)
        
        return 20.0  # No location match
    
    def _calculate_language_score(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription
    ) -> float:
        """Calculate language matching score."""
        
        # Simple implementation - can be enhanced based on job requirements
        if candidate.languages_spoken:
            # Bonus for multilingual candidates
            return min(100.0, 80.0 + len(candidate.languages_spoken) * 5)
        
        return 70.0  # Default score
    
    def _calculate_completeness_score(self, candidate: CandidateProfile) -> float:
        """Calculate profile completeness score."""
        
        score = 0.0
        
        # Basic info (30%)
        if candidate.name and candidate.name != "Unknown Candidate":
            score += 10.0
        if candidate.contact_info.email:
            score += 10.0
        if candidate.contact_info.phone:
            score += 10.0
        
        # Experience (25%)
        if candidate.work_experience:
            score += 25.0
        
        # Education (20%)
        if candidate.education:
            score += 20.0
        
        # Skills (15%)
        if candidate.skills.get_all_skills():
            score += 15.0
        
        # Summary (10%)
        if candidate.summary:
            score += 10.0
        
        return score
    
    def _generate_explanation(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription,
        skills_score: 'DetailedSkillsScore',
        experience_score: float,
        education_score: float,
        additional_score: float,
        total_score: float
    ) -> str:
        """Generate human-readable explanation of the match."""
        
        explanation_parts = []
        
        # Overall assessment
        if total_score >= 90:
            explanation_parts.append("Excellent match for this position.")
        elif total_score >= 80:
            explanation_parts.append("Very good match for this position.")
        elif total_score >= 70:
            explanation_parts.append("Good match for this position.")
        elif total_score >= 60:
            explanation_parts.append("Moderate match for this position.")
        else:
            explanation_parts.append("Limited match for this position.")
        
        # Skills assessment
        if skills_score.skills_score >= 80:
            explanation_parts.append(f"Strong skills alignment ({skills_score.skills_score:.1f}%).")
        elif skills_score.skills_score >= 60:
            explanation_parts.append(f"Moderate skills alignment ({skills_score.skills_score:.1f}%).")
        else:
            explanation_parts.append(f"Limited skills alignment ({skills_score.skills_score:.1f}%).")
        
        # Experience assessment
        if experience_score >= 80:
            explanation_parts.append(f"Experience level is well-suited ({experience_score:.1f}%).")
        elif experience_score >= 60:
            explanation_parts.append(f"Experience level is adequate ({experience_score:.1f}%).")
        else:
            explanation_parts.append(f"Experience level may not fully meet requirements ({experience_score:.1f}%).")
        
        # Education assessment
        if education_score >= 80:
            explanation_parts.append(f"Educational background aligns well ({education_score:.1f}%).")
        elif education_score >= 60:
            explanation_parts.append(f"Educational background is adequate ({education_score:.1f}%).")
        else:
            explanation_parts.append(f"Educational background may not fully meet requirements ({education_score:.1f}%).")
        
        # Matched skills highlight
        if skills_score.matched_skills:
            top_matches = skills_score.matched_skills[:5]  # Show top 5
            explanation_parts.append(f"Key matching skills: {', '.join(top_matches)}.")
        
        return " ".join(explanation_parts)
    
    def _generate_recommendations(
        self, 
        candidate: CandidateProfile, 
        job_description: StructuredJobDescription,
        skills_score: 'DetailedSkillsScore',
        total_score: float
    ) -> List[str]:
        """Generate recommendations for improving the match."""
        
        recommendations = []
        
        # Skills recommendations
        if skills_score.missing_skills:
            top_missing = skills_score.missing_skills[:3]  # Show top 3
            recommendations.append(f"Consider developing skills in: {', '.join(top_missing)}")
        
        # Experience recommendations
        required_level = job_description.requirements.experience_level
        candidate_years = candidate.total_experience_years
        
        if required_level in self._experience_levels:
            min_required, _ = self._experience_levels[required_level]
            if candidate_years < min_required:
                gap = min_required - candidate_years
                recommendations.append(f"Gain {gap:.1f} more years of relevant experience")
        
        # Education recommendations
        education_reqs = job_description.requirements.education_requirements
        if education_reqs and not candidate.education:
            recommendations.append("Consider obtaining relevant educational qualifications")
        
        # Certification recommendations
        required_certs = job_description.requirements.certifications_required
        if required_certs:
            candidate_cert_names = {cert.name.lower() for cert in candidate.certifications}
            missing_certs = []
            
            for req_cert in required_certs:
                if not any(req_cert.lower() in cert_name for cert_name in candidate_cert_names):
                    missing_certs.append(req_cert)
            
            if missing_certs:
                recommendations.append(f"Obtain certifications: {', '.join(missing_certs[:2])}")
        
        # General recommendations based on score
        if total_score < 70:
            recommendations.append("Focus on developing core competencies for this role")
        
        return recommendations[:5]  # Limit to 5 recommendations
    
    async def batch_match_candidates(
        self, 
        candidates: List[CandidateProfile], 
        job_description: StructuredJobDescription,
        max_concurrent: int = 10
    ) -> List[MatchResult]:
        """
        Match multiple candidates to a job description concurrently.
        
        Args:
            candidates: List of candidate profiles
            job_description: Job description to match against
            max_concurrent: Maximum concurrent matching operations
            
        Returns:
            List of MatchResults
        """
        if not self._models_loaded:
            await self.initialize()
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def match_single(candidate):
            async with semaphore:
                return await self.match_candidate_to_job(candidate, job_description)
        
        logger.info(f"Starting batch matching of {len(candidates)} candidates")
        
        tasks = [match_single(candidate) for candidate in candidates]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error matching candidate {i}: {result}")
                # Create a default low-score match result
                processed_results.append(MatchResult(
                    candidate_id=0,
                    job_description_id=0,
                    total_score=0.0,
                    score_breakdown=ScoreBreakdown(
                        skills_score=0.0,
                        experience_score=0.0,
                        education_score=0.0,
                        additional_score=0.0
                    ),
                    explanation=f"Error during matching: {str(result)}",
                    recommendations=["Review candidate profile for completeness"],
                    matched_skills=[],
                    missing_skills=[]
                ))
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(f"Batch matching complete: {successful}/{len(candidates)} successful")
        
        return processed_results
    
    async def batch_match_candidates_to_job(
        self,
        candidates: List[CandidateProfile],
        job_description: StructuredJobDescription,
        max_concurrent: int = 5
    ) -> List[MatchResult]:
        """
        Match multiple candidates to a single job.
        
        Args:
            candidates: List of candidate profiles
            job_description: Job description to match against
            max_concurrent: Maximum concurrent matching operations
            
        Returns:
            List of MatchResults
        """
        if not self._models_loaded:
            await self.initialize()
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def match_single(candidate):
            async with semaphore:
                return await self.match_candidate_to_job(candidate, job_description)
        
        logger.info(f"Batch matching {len(candidates)} candidates to job: {job_description.title}")
        
        tasks = [match_single(candidate) for candidate in candidates]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error matching candidate {i}: {result}")
                # Create a default failed match result
                processed_results.append(MatchResult(
                    candidate_id=0,
                    job_description_id=0,
                    total_score=0.0,
                    score_breakdown=ScoreBreakdown(
                        skills_score=0.0,
                        experience_score=0.0,
                        education_score=0.0,
                        additional_score=0.0
                    ),
                    explanation=f"Error during matching: {str(result)}",
                    recommendations=["Review candidate profile for completeness"],
                    matched_skills=[],
                    missing_skills=[]
                ))
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(f"Batch matching complete: {successful}/{len(candidates)} successful")
        
        return processed_results


@dataclass
class DetailedSkillsScore:
    """Detailed skills scoring result."""
    skills_score: float = 0.0
    technical_skills_score: float = 0.0
    soft_skills_score: float = 0.0
    domain_skills_score: float = 0.0
    tools_score: float = 0.0
    certifications_score: float = 0.0
    matched_skills: List[str] = None
    missing_skills: List[str] = None
    
    def __post_init__(self):
        if self.matched_skills is None:
            self.matched_skills = []
        if self.missing_skills is None:
            self.missing_skills = []


# Global matching agent instance
matching_agent = MatchingAgent()    missing_
skills: List[str] = None
    
    def __post_init__(self):
        if self.matched_skills is None:
            self.matched_skills = []
        if self.missing_skills is None:
            self.missing_skills = []


# Global matching agent instance
matching_agent = MatchingAgent()