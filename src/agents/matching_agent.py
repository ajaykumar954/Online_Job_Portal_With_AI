from typing import Dict, List, Tuple, Any, Optional
import numpy as np
from loguru import logger
from config import settings
from src.models.schemas import (
    CandidateProfile,
    StructuredJobDescription,
    ScoreBreakdown,
    MatchResult,
)


class MatchingAgent:
    """
    AI Matching Engine comparing Candidate profiles against Job requirements.
    Uses SentenceTransformer embeddings (all-MiniLM-L6-v2) with a robust
    TF-IDF Cosine Similarity deterministic fallback.
    """

    def __init__(self):
        self.embedding_model = None
        self.model_backend = "lazy"
        self._model_initialized = False

    def _init_model(self):
        """Try loading sentence-transformers lazily from local cache or fall back to TF-IDF immediately."""
        if self._model_initialized:
            return
        self._model_initialized = True

        import os
        if getattr(settings, "LIGHTWEIGHT_MODE", False) or os.environ.get("RENDER") == "true":
            logger.info("Lightweight/Render mode enabled: using Scikit-Learn TF-IDF + Cosine Similarity engine.")
            self.embedding_model = None
            self.model_backend = "scikit-learn-tfidf"
            return

        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Checking SentenceTransformer model: {settings.EMBEDDING_MODEL}")
            # Only attempt local files to prevent offline / DNS hanging
            self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
            self.model_backend = "sentence-transformers"
            logger.info(f"Successfully loaded '{settings.EMBEDDING_MODEL}' embedding model from local cache.")
        except Exception as e:
            logger.warning(
                f"SentenceTransformer not available in local cache or offline ({e}). Using Scikit-Learn TF-IDF + Cosine Similarity engine."
            )
            self.embedding_model = None
            self.model_backend = "scikit-learn-tfidf"

    def compute_semantic_similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two texts using either embeddings or TF-IDF."""
        if not text_a.strip() or not text_b.strip():
            return 0.0

        if self.embedding_model is None and not self._model_initialized:
            self._init_model()

        if self.embedding_model is not None:
            try:
                embeddings = self.embedding_model.encode([text_a, text_b])
                vec_a = embeddings[0]
                vec_b = embeddings[1]
                norm_a = np.linalg.norm(vec_a)
                norm_b = np.linalg.norm(vec_b)
                if norm_a == 0 or norm_b == 0:
                    return 0.0
                similarity = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
                # Clamp similarity between 0.0 and 1.0
                return max(0.0, min(1.0, (similarity + 1.0) / 2.0 if similarity < 0 else similarity))
            except Exception as e:
                logger.error(f"Error computing transformer embedding similarity: {e}. Falling back to TF-IDF.")

        # Fallback: TF-IDF vectorizer (word unigrams + character n-grams without 2-doc IDF penalty)
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity

            try:
                word_vectorizer = TfidfVectorizer(
                    stop_words="english",
                    ngram_range=(1, 1),
                    use_idf=False,
                )
                word_matrix = word_vectorizer.fit_transform([text_a, text_b])
                word_sim = float(cosine_similarity(word_matrix[0:1], word_matrix[1:2])[0][0])
            except ValueError:
                word_sim = 0.0

            char_vectorizer = TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                lowercase=True,
                use_idf=False,
            )
            char_matrix = char_vectorizer.fit_transform([text_a, text_b])
            char_sim = float(cosine_similarity(char_matrix[0:1], char_matrix[1:2])[0][0])

            sim = (0.5 * word_sim) + (0.5 * char_sim)
            return max(0.0, min(1.0, sim))
        except Exception as e:
            logger.error(f"Error in TF-IDF similarity calculation: {e}")
            return 0.5  # Neutral fallback

    def calculate_skills_score(
        self, candidate_skills: Any, required_skills: Any, preferred_skills: Any
    ) -> Tuple[float, List[str], List[str]]:
        """
        Evaluate skill overlap between candidate and job.
        Returns: (skills_score_0_to_100, matched_skills, missing_skills)
        """
        if hasattr(candidate_skills, "get_all_skills"):
            candidate_skills = candidate_skills.get_all_skills()
        elif not isinstance(candidate_skills, list):
            candidate_skills = list(candidate_skills) if candidate_skills else []

        if hasattr(required_skills, "get_all_skills"):
            required_skills = required_skills.get_all_skills()
        elif not isinstance(required_skills, list):
            required_skills = list(required_skills) if required_skills else []

        if hasattr(preferred_skills, "get_all_skills"):
            preferred_skills = preferred_skills.get_all_skills()
        elif not isinstance(preferred_skills, list):
            preferred_skills = list(preferred_skills) if preferred_skills else []

        cand_lower = {str(s).lower(): str(s) for s in candidate_skills}
        req_lower = {str(s).lower(): str(s) for s in required_skills}
        pref_lower = {str(s).lower(): str(s) for s in preferred_skills}

        if not req_lower and not pref_lower:
            # If no skills specified in JD, neutral base score
            return 75.0, candidate_skills[:5], []

        matched_skills: List[str] = []
        missing_skills: List[str] = []

        # Check required skills
        matched_req_count = 0
        for r_low, r_orig in req_lower.items():
            if r_low in cand_lower:
                matched_req_count += 1
                matched_skills.append(r_orig)
            else:
                missing_skills.append(r_orig)

        # Check preferred skills
        matched_pref_count = 0
        for p_low, p_orig in pref_lower.items():
            if p_low in cand_lower:
                matched_pref_count += 1
                if p_orig not in matched_skills:
                    matched_skills.append(p_orig)

        total_req = len(req_lower)
        total_pref = len(pref_lower)

        # Weighting: Required skills account for 85% of skills score, preferred for 15%
        req_ratio = (matched_req_count / total_req) if total_req > 0 else 1.0
        pref_ratio = (matched_pref_count / total_pref) if total_pref > 0 else 1.0

        if total_req > 0 and total_pref > 0:
            skills_score = (req_ratio * 0.85 + pref_ratio * 0.15) * 100.0
        elif total_req > 0:
            skills_score = req_ratio * 100.0
        else:
            skills_score = pref_ratio * 100.0

        return round(max(0.0, min(100.0, skills_score)), 2), matched_skills, missing_skills

    def calculate_experience_score(self, candidate_years: float, required_min_years: float) -> float:
        """
        Calculate experience match score (0-100).
        """
        if required_min_years <= 0:
            # No minimum requirement
            return 90.0 if candidate_years > 0 else 75.0

        ratio = candidate_years / required_min_years

        if ratio >= 1.5:
            # Exceeds requirement
            return 100.0
        elif ratio >= 1.0:
            # Meets requirement perfectly
            return 95.0
        elif ratio >= 0.75:
            # Close to requirement (e.g. 2.5 yrs vs 3 yrs)
            return 80.0
        elif ratio >= 0.5:
            # Partial experience
            return 60.0
        elif ratio > 0:
            # Minimal experience
            return 40.0
        else:
            # Fresher applying for experienced role
            return 20.0

    def calculate_education_score(self, candidate_degrees: List[str], required_degree: Optional[str]) -> float:
        """Calculate degree suitability (0-100)."""
        if not required_degree:
            # No specific degree required
            return 85.0

        degree_hierarchy = {
            "High School": 1,
            "Diploma": 2,
            "Associate": 2,
            "Bachelor's": 3,
            "B.Tech": 3,
            "B.E.": 3,
            "Master's": 4,
            "M.Tech": 4,
            "MBA": 4,
            "Ph.D": 5,
            "Doctorate": 5,
        }

        req_level = degree_hierarchy.get(required_degree, 3)

        cand_max_level = 0
        for d in candidate_degrees:
            level = degree_hierarchy.get(d, 2)
            if level > cand_max_level:
                cand_max_level = level

        if cand_max_level >= req_level:
            return 100.0
        elif cand_max_level == req_level - 1:
            return 75.0
        elif cand_max_level > 0:
            return 50.0
        else:
            return 40.0

    def generate_explanation_and_recommendations(
        self,
        candidate_name: str,
        total_score: float,
        matched_skills: List[str],
        missing_skills: List[str],
        candidate_exp: float,
        required_exp: float,
        skills_score: float,
        exp_score: float,
        semantic_sim: float,
    ) -> Tuple[str, List[str]]:
        """Generate human-readable recruiter explanation and actionable recommendations."""
        total_req_skills = len(matched_skills) + len(missing_skills)
        matched_count = len(matched_skills)

        # Build concise explanation
        parts = []
        if total_req_skills > 0:
            parts.append(f"matches {matched_count} of {total_req_skills} identified required/preferred skills ({', '.join(matched_skills[:4]) if matched_skills else 'none'})")
        else:
            parts.append(f"brings {len(matched_skills)} relevant technical skills")

        if required_exp > 0:
            if candidate_exp >= required_exp:
                parts.append(f"has {candidate_exp:g} years of experience exceeding the required {required_exp:g} years")
            else:
                parts.append(f"has {candidate_exp:g} years of experience vs {required_exp:g} years required")
        else:
            parts.append(f"has {candidate_exp:g} years of recorded experience")

        parts.append(f"semantic content alignment is {round(semantic_sim * 100)}%")

        explanation = f"{candidate_name or 'Candidate'} " + ", ".join(parts) + f". Overall matching score is {round(total_score, 1)}%."

        # Recommendations
        recommendations = []
        if missing_skills:
            recommendations.append(f"Assess competence or willingness to learn missing technologies: {', '.join(missing_skills[:3])}.")
        if candidate_exp < required_exp:
            recommendations.append(f"Explore hands-on depth during technical interview to compensate for {required_exp - candidate_exp:g} years experience gap.")
        if skills_score >= 85 and exp_score >= 80:
            recommendations.append("Strong candidate profile; prioritize for initial technical screening.")
        elif total_score >= 70:
            recommendations.append("Good potential match; evaluate problem-solving and portfolio projects.")
        else:
            recommendations.append("Candidate does not meet several primary criteria; consider alternative roles or review manually.")

        return explanation, recommendations

    def match(
        self,
        job: StructuredJobDescription,
        candidate: CandidateProfile,
        job_id: int,
        candidate_id: int,
    ) -> MatchResult:
        """
        Execute the full multi-factor matching evaluation between a job and candidate.
        Formula:
          Total = (Skills * 0.40) + (Experience * 0.30) + (Education * 0.20) + (Additional * 0.10)
        """
        # 1. Skills match
        req_skills = job.requirements.required_skills
        pref_skills = job.requirements.preferred_skills
        cand_skills = candidate.skills

        req_skills_list = req_skills.get_all_skills() if hasattr(req_skills, "get_all_skills") else (list(req_skills) if isinstance(req_skills, (list, tuple, set)) else [])
        cand_skills_list = cand_skills.get_all_skills() if hasattr(cand_skills, "get_all_skills") else (list(cand_skills) if isinstance(cand_skills, (list, tuple, set)) else [])

        skills_score, matched_skills, missing_skills = self.calculate_skills_score(
            cand_skills_list, req_skills_list, pref_skills
        )

        # 2. Experience match
        cand_exp = candidate.total_experience_years
        req_exp = job.requirements.min_experience_years
        exp_score = self.calculate_experience_score(cand_exp, req_exp)

        # 3. Education match
        cand_degrees = [e.degree for e in candidate.education if e.degree]
        edu_score = self.calculate_education_score(cand_degrees, job.requirements.education_required)

        # 4. Semantic similarity (Job description text vs Candidate resume text/skills)
        job_semantic_text = f"{job.title} {job.description or ''} {' '.join([str(s) for s in req_skills_list])}"
        cand_work_titles = " ".join([getattr(w, 'title', None) or getattr(w, 'job_title', None) or '' for w in candidate.work_experience])
        cand_semantic_text = f"{candidate.name or ''} {candidate.summary or ''} {' '.join([str(s) for s in cand_skills_list])} {cand_work_titles}"

        semantic_sim = self.compute_semantic_similarity(job_semantic_text, cand_semantic_text)
        # Additional score combines semantic similarity and profile completeness
        profile_completeness = 100.0 if (candidate.contact_info.email and candidate.work_experience) else 75.0
        additional_score = (semantic_sim * 100.0 * 0.7) + (profile_completeness * 0.3)

        # 5. Weighted formula calculation
        total_score = (
            (skills_score * settings.SKILLS_WEIGHT)
            + (exp_score * settings.EXPERIENCE_WEIGHT)
            + (edu_score * settings.EDUCATION_WEIGHT)
            + (additional_score * settings.ADDITIONAL_WEIGHT)
        )
        total_score = round(max(0.0, min(100.0, total_score)), 2)

        breakdown = ScoreBreakdown(
            skills_score=round(skills_score, 2),
            experience_score=round(exp_score, 2),
            education_score=round(edu_score, 2),
            additional_score=round(additional_score, 2),
            semantic_similarity=round(semantic_sim, 3),
            skills_weight=settings.SKILLS_WEIGHT,
            experience_weight=settings.EXPERIENCE_WEIGHT,
            education_weight=settings.EDUCATION_WEIGHT,
            additional_weight=settings.ADDITIONAL_WEIGHT,
        )

        # 6. Explanation and recommendations
        cand_name = candidate.name or candidate.contact_info.name or f"Candidate #{candidate_id}"
        explanation, recommendations = self.generate_explanation_and_recommendations(
            cand_name,
            total_score,
            matched_skills,
            missing_skills,
            cand_exp,
            req_exp,
            skills_score,
            exp_score,
            semantic_sim,
        )

        return MatchResult(
            job_description_id=job_id,
            candidate_id=candidate_id,
            total_score=total_score,
            score_breakdown=breakdown,
            explanation=explanation,
            recommendations=recommendations,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            candidate_name=cand_name,
            candidate_email=candidate.contact_info.email,
            candidate_experience_years=cand_exp,
        )

    async def initialize(self):
        """Async initialization."""
        self._init_model()

    async def match_candidate_to_job(self, candidate: CandidateProfile, job: StructuredJobDescription) -> MatchResult:
        """Async compatibility wrapper."""
        return self.match(
            job=job,
            candidate=candidate,
            job_id=getattr(job, "id", 1) or 1,
            candidate_id=getattr(candidate, "id", 1) or 1,
        )

    async def batch_match_candidates_to_job(self, candidates: List[CandidateProfile], job: StructuredJobDescription) -> List[MatchResult]:
        """Batch matching candidates to job."""
        results = []
        for i, cand in enumerate(candidates, start=1):
            res = self.match(
                job=job,
                candidate=cand,
                job_id=getattr(job, "id", 1) or 1,
                candidate_id=getattr(cand, "id", i) or i,
            )
            results.append(res)
        results.sort(key=lambda m: m.total_score, reverse=True)
        return results


matching_agent = MatchingAgent()
