from typing import List, Dict, Any, Optional
from loguru import logger
from src.models.schemas import (
    MatchResult,
    ShortlistingCriteria,
    ShortlistEntry,
    ShortlistStatus,
)


class ShortlistingAgent:
    """
    Automated shortlisting and ranking engine.
    Filters candidate match results based on configurable thresholds
    and assigns ranks and review statuses.
    """

    def generate_shortlist(
        self,
        match_results: List[MatchResult],
        criteria: Optional[ShortlistingCriteria] = None,
    ) -> List[Dict[str, Any]]:
        """
        Rank and filter candidates to create a structured shortlist.
        """
        if not criteria:
            criteria = ShortlistingCriteria(min_score=60.0)

        logger.info(f"Generating shortlist for {len(match_results)} matches with min_score={criteria.min_score}")

        # 1. Sort matches descending by total_score
        sorted_matches = sorted(match_results, key=lambda m: m.total_score, reverse=True)

        shortlist_records = []
        rank = 1

        for match in sorted_matches:
            # Check min score
            if match.total_score >= criteria.min_score:
                status = ShortlistStatus.SHORTLISTED.value
            elif match.total_score >= (criteria.min_score - 15.0):
                status = ShortlistStatus.REVIEW.value
            else:
                status = ShortlistStatus.REJECTED.value

            # Optional required skills check
            if criteria.required_skills_filter:
                missing = [s for s in criteria.required_skills_filter if s not in match.matched_skills]
                if missing:
                    # Downgrade status if mandatory skills missing
                    status = ShortlistStatus.REVIEW.value if status == ShortlistStatus.SHORTLISTED.value else status

            notes = (
                f"Rank #{rank}: {round(match.total_score, 1)}% match. "
                f"{len(match.matched_skills)} matched skills. "
                f"Status auto-assigned based on threshold {criteria.min_score}%."
            )

            record = {
                "job_description_id": match.job_description_id,
                "candidate_id": match.candidate_id,
                "rank": rank,
                "score": match.total_score,
                "status": status,
                "notes": notes,
                "candidate_name": match.candidate_name,
                "candidate_email": match.candidate_email,
                "candidate_skills": match.matched_skills,
                "candidate_experience_years": match.candidate_experience_years,
            }
            shortlist_records.append(record)
            rank += 1

        return shortlist_records

    async def create_shortlist(
        self,
        match_results: List[MatchResult],
        job_description: Any,
        criteria: Optional[ShortlistingCriteria] = None,
    ):
        """Async compatibility method returning a structured shortlist result."""
        raw_list = self.generate_shortlist(match_results, criteria)
        min_s = getattr(criteria, "min_score", 0.0) if criteria else 0.0
        max_c = getattr(criteria, "max_candidates", None) if criteria else None

        filtered = [
            ShortlistEntry(
                id=r.get("id"),
                job_description_id=r["job_description_id"],
                candidate_id=r["candidate_id"],
                rank=r["rank"],
                match_score=r["score"],
                score=r["score"],
                status=r["status"],
                notes=r.get("notes"),
                candidate_name=r.get("candidate_name"),
                candidate_email=r.get("candidate_email"),
                candidate_skills=r.get("candidate_skills", []),
                candidate_experience_years=r.get("candidate_experience_years", 0.0),
            )
            for r in raw_list
            if r["score"] >= min_s
        ]

        if max_c:
            filtered = filtered[:max_c]

        class ShortlistResult:
            def __init__(self, shortlist: List[ShortlistEntry], success: bool = True):
                self.shortlist = shortlist
                self.success = success

        return ShortlistResult(shortlist=filtered, success=True)


shortlisting_agent = ShortlistingAgent()
