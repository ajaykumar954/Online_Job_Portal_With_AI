import pytest
from src.agents.matching_agent import matching_agent
from src.models.schemas import (
    CandidateProfile,
    StructuredJobDescription,
    JobRequirements,
    ContactInfo,
    Education,
    WorkExperience,
    ExperienceLevel,
)


def test_matching_score_range_and_high_skills_match():
    """Verify that a candidate matching all required skills receives a high score within [0, 100]."""
    job = StructuredJobDescription(
        title="Python Backend Developer",
        description="Looking for Python backend developer with FastAPI and SQL.",
        requirements=JobRequirements(
            required_skills=["Python", "FastAPI", "SQL", "Docker"],
            preferred_skills=["PostgreSQL"],
            min_experience_years=2.0,
            experience_level=ExperienceLevel.MID,
            education_required="Bachelor's",
        ),
    )

    candidate = CandidateProfile(
        name="Ajay Kumar",
        contact_info=ContactInfo(email="ajay@example.com", phone="1234567890"),
        skills=["Python", "FastAPI", "SQL", "Docker", "Git"],
        total_experience_years=3.0,
        experience_level=ExperienceLevel.MID,
        education=[Education(degree="Bachelor's", institution="State University", year="2021")],
        work_experience=[
            WorkExperience(title="Software Engineer", company="Tech Corp", years=3.0, description="FastAPI APIs")
        ],
    )

    result = matching_agent.match(job=job, candidate=candidate, job_id=1, candidate_id=1)

    # Assertions
    assert 0.0 <= result.total_score <= 100.0
    assert 0.0 <= result.score_breakdown.skills_score <= 100.0
    assert 0.0 <= result.score_breakdown.experience_score <= 100.0
    assert 0.0 <= result.score_breakdown.education_score <= 100.0

    # Skills score should be high (all 4 required skills present)
    assert result.score_breakdown.skills_score >= 80.0
    assert "Python" in result.matched_skills
    assert "FastAPI" in result.matched_skills
    assert "SQL" in result.matched_skills
    assert "Docker" in result.matched_skills

    # Explanation and recommendations generated
    assert len(result.explanation) > 10
    assert isinstance(result.recommendations, list)


def test_matching_missing_skills():
    """Verify missing skills are correctly identified when candidate lacks requirements."""
    job = StructuredJobDescription(
        title="Rust Systems Engineer",
        description="Systems engineer needed with Rust, C++, Kubernetes.",
        requirements=JobRequirements(
            required_skills=["Rust", "C++", "Kubernetes"],
            min_experience_years=5.0,
        ),
    )

    candidate = CandidateProfile(
        name="Frontend Dev",
        skills=["JavaScript", "React", "HTML"],
        total_experience_years=1.0,
    )

    result = matching_agent.match(job=job, candidate=candidate, job_id=2, candidate_id=2)

    assert result.total_score < 60.0
    assert "Rust" in result.missing_skills
    assert "C++" in result.missing_skills
    assert "Kubernetes" in result.missing_skills
    assert len(result.matched_skills) == 0


def test_experience_scoring_logic():
    """Verify experience scoring behaves predictably based on ratios."""
    agent = matching_agent

    # Exceeds requirement
    score_exceed = agent.calculate_experience_score(candidate_years=5.0, required_min_years=2.0)
    assert score_exceed == 100.0

    # Meets requirement
    score_meet = agent.calculate_experience_score(candidate_years=3.0, required_min_years=3.0)
    assert score_meet >= 90.0

    # Below requirement
    score_low = agent.calculate_experience_score(candidate_years=1.0, required_min_years=5.0)
    assert score_low <= 50.0


def test_semantic_similarity_fallback():
    """Verify semantic similarity returns valid float between 0.0 and 1.0 even without GPU."""
    text1 = "Python backend developer building REST APIs and microservices."
    text2 = "Software engineer experienced in Python, FastAPI, and scalable web services."
    sim = matching_agent.compute_semantic_similarity(text1, text2)

    assert 0.0 <= sim <= 1.0
    assert sim > 0.1  # Highly related texts should have positive similarity
