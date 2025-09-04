"""Shortlisting Agent for candidate selection and ranking."""

import asyncio
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum

from loguru import logger

from src.models.schemas import (
    MatchResult, ShortlistingCriteria, ShortlistEntry, 
    CandidateProfile, StructuredJobDescription, ProcessingStatus
)


class ShortlistingError(Exception):
    """Base exception for shortlisting errors."""
    pass


@dataclass
class ShortlistingResult:
    """Result of shortlisting process."""
    shortlist: List[ShortlistEntry]
    total_candidates: int
    criteria_used: ShortlistingCriteria
    success: bool
    error_message: Optional[str] = None


class ShortlistingAgent:
    """Advanced shortlisting agent with configurable criteria and bias mitigation."""
    
    def __init__(self):
        self.default_criteria = ShortlistingCriteria()
    
    async def create_shortlist(
        self,
        match_results: List[MatchResult],
        job_description: StructuredJobDescription,
        criteria: Optional[ShortlistingCriteria] = None
    ) -> ShortlistingResult:
        """
        Create a shortlist from match results.
        
        Args:
            match_results: List of candidate match results
            job_description: Job description for context
            criteria: Shortlisting criteria (uses default if None)
            
        Returns:
            ShortlistingResult with selected candidates
        """
        criteria = criteria or self.default_criteria
        
        logger.info(f"Creating shortlist from {len(match_results)} candidates")
        
        try:
            # Filter by minimum score
            qualified_candidates = [
                result for result in match_results 
                if result.total_score >= criteria.min_score
            ]
            
            logger.info(f"Candidates above minimum score ({criteria.min_score}): {len(qualified_candidates)}")
            
            if not qualified_candidates:
                return ShortlistingResult(
                    shortlist=[],
                    total_candidates=len(match_results),
                    criteria_used=criteria,
                    success=True,
                    error_message="No candidates meet minimum score requirement"
                )
            
            # Apply required skills filter
            if criteria.required_skills:
                qualified_candidates = self._filter_by_required_skills(
                    qualified_candidates, criteria.required_skills
                )
                logger.info(f"Candidates with required skills: {len(qualified_candidates)}")
            
            # Apply experience level filter
            if criteria.preferred_experience_levels:
                qualified_candidates = self._filter_by_experience_level(
                    qualified_candidates, criteria.preferred_experience_levels
                )
                logger.info(f"Candidates with preferred experience: {len(qualified_candidates)}")
            
            # Apply location filter
            if criteria.location_preferences:
                qualified_candidates = self._filter_by_location(
                    qualified_candidates, criteria.location_preferences, job_description
                )
                logger.info(f"Candidates matching location preferences: {len(qualified_candidates)}")
            
            # Sort by score (descending)
            qualified_candidates.sort(key=lambda x: x.total_score, reverse=True)
            
            # Apply diversity considerations
            if criteria.diversity_factors:
                qualified_candidates = self._apply_diversity_factors(
                    qualified_candidates, criteria.diversity_factors
                )
            
            # Limit to maximum candidates
            final_candidates = qualified_candidates[:criteria.max_candidates]
            
            # Create shortlist entries
            shortlist = []
            for rank, match_result in enumerate(final_candidates, 1):
                entry = ShortlistEntry(
                    candidate_id=match_result.candidate_id,
                    job_description_id=match_result.job_description_id,
                    rank=rank,
                    match_score=match_result.total_score,
                    status=ProcessingStatus.PENDING,
                    notes=self._generate_shortlist_notes(match_result, rank)
                )
                shortlist.append(entry)
            
            logger.info(f"Shortlist created with {len(shortlist)} candidates")
            
            return ShortlistingResult(
                shortlist=shortlist,
                total_candidates=len(match_results),
                criteria_used=criteria,
                success=True
            )
            
        except Exception as e:
            logger.error(f"Error creating shortlist: {e}")
            return ShortlistingResult(
                shortlist=[],
                total_candidates=len(match_results),
                criteria_used=criteria,
                success=False,
                error_message=str(e)
            )
    
    def _filter_by_required_skills(
        self, 
        candidates: List[MatchResult], 
        required_skills: List[str]
    ) -> List[MatchResult]:
        """Filter candidates by required skills."""
        if not required_skills:
            return candidates
        
        filtered = []
        required_set = {skill.lower().strip() for skill in required_skills}
        
        for candidate in candidates:
            matched_skills_set = {skill.lower().strip() for skill in candidate.matched_skills}
            
            # Check if candidate has all required skills
            if required_set.issubset(matched_skills_set):
                filtered.append(candidate)
        
        return filtered
    
    def _filter_by_experience_level(
        self, 
        candidates: List[MatchResult], 
        preferred_levels: List[str]
    ) -> List[MatchResult]:
        """Filter candidates by experience level."""
        if not preferred_levels:
            return candidates
        
        # This would require access to candidate profiles
        # For now, return all candidates (can be enhanced with database access)
        return candidates
    
    def _filter_by_location(
        self, 
        candidates: List[MatchResult], 
        location_preferences: List[str],
        job_description: StructuredJobDescription
    ) -> List[MatchResult]:
        """Filter candidates by location preferences."""
        if not location_preferences:
            return candidates
        
        # If job allows remote work, location is less important
        if job_description.remote_work:
            return candidates
        
        # This would require access to candidate profiles
        # For now, return all candidates (can be enhanced with database access)
        return candidates
    
    def _apply_diversity_factors(
        self, 
        candidates: List[MatchResult], 
        diversity_factors: Dict
    ) -> List[MatchResult]:
        """Apply diversity considerations to candidate selection."""
        # Basic implementation - can be enhanced with more sophisticated algorithms
        
        if not diversity_factors or not candidates:
            return candidates
        
        # For now, just ensure we don't over-optimize for score alone
        # by introducing some randomization for candidates with similar scores
        
        # Group candidates by score ranges
        score_groups = {}
        for candidate in candidates:
            score_range = int(candidate.total_score // 5) * 5  # Group by 5-point ranges
            if score_range not in score_groups:
                score_groups[score_range] = []
            score_groups[score_range].append(candidate)
        
        # Reorder within each group to promote diversity
        reordered = []
        for score_range in sorted(score_groups.keys(), reverse=True):
            group = score_groups[score_range]
            # Simple shuffle within group (can be enhanced with actual diversity metrics)
            import random
            random.shuffle(group)
            reordered.extend(group)
        
        return reordered
    
    def _generate_shortlist_notes(self, match_result: MatchResult, rank: int) -> str:
        """Generate notes for shortlist entry."""
        notes = []
        
        # Rank-based notes
        if rank == 1:
            notes.append("Top candidate")
        elif rank <= 3:
            notes.append("High-priority candidate")
        
        # Score-based notes
        if match_result.total_score >= 90:
            notes.append("Excellent match")
        elif match_result.total_score >= 80:
            notes.append("Very good match")
        elif match_result.total_score >= 70:
            notes.append("Good match")
        
        # Skills-based notes
        if len(match_result.matched_skills) >= 5:
            notes.append(f"Strong skills alignment ({len(match_result.matched_skills)} matched skills)")
        
        if match_result.missing_skills:
            if len(match_result.missing_skills) <= 2:
                notes.append("Minor skill gaps")
            else:
                notes.append("Some skill development needed")
        
        return "; ".join(notes) if notes else "Qualified candidate"
    
    async def update_shortlist_entry(
        self,
        entry: ShortlistEntry,
        status: Optional[ProcessingStatus] = None,
        notes: Optional[str] = None
    ) -> ShortlistEntry:
        """Update a shortlist entry."""
        if status is not None:
            entry.status = status
        
        if notes is not None:
            entry.notes = notes
        
        return entry
    
    async def rerank_shortlist(
        self,
        shortlist: List[ShortlistEntry],
        new_criteria: ShortlistingCriteria
    ) -> List[ShortlistEntry]:
        """Re-rank an existing shortlist with new criteria."""
        # This would require re-running the matching process
        # For now, just re-sort by score
        
        shortlist.sort(key=lambda x: x.match_score, reverse=True)
        
        # Update ranks
        for i, entry in enumerate(shortlist, 1):
            entry.rank = i
        
        return shortlist[:new_criteria.max_candidates]
    
    def get_shortlist_statistics(self, shortlist: List[ShortlistEntry]) -> Dict:
        """Get statistics about a shortlist."""
        if not shortlist:
            return {}
        
        scores = [entry.match_score for entry in shortlist]
        
        return {
            "total_candidates": len(shortlist),
            "average_score": sum(scores) / len(scores),
            "top_score": max(scores),
            "score_range": max(scores) - min(scores),
            "candidates_above_80": len([s for s in scores if s >= 80]),
            "candidates_above_90": len([s for s in scores if s >= 90])
        }


# Global shortlisting agent instance
shortlisting_agent = ShortlistingAgent()