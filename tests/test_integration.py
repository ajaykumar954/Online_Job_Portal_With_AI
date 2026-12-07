"""Integration tests for the AI Recruitment System."""

import asyncio
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from src.agents.cv_processing_agent import cv_processing_agent
from src.agents.job_description_agent import job_description_agent
from src.agents.matching_agent import matching_agent
from src.agents.shortlisting_agent import shortlisting_agent
from src.agents.interview_agent import interview_agent
from src.agents.orchestrator import recruitment_orchestrator, RecruitmentWorkflowConfig
from src.models.schemas import ShortlistingCriteria, CategorizedSkills, ExperienceLevel

class TestIntegration:
    """Integration tests for the complete recruitment workflow."""
    
    @pytest.fixture
    def sample_job_description(self):
        """Sample job description text."""
        return """
        Senior Software Engineer
        
        We are seeking a skilled Senior Software Engineer to join our dynamic team.
        
        Responsibilities:
        - Design and develop scalable web applications
        - Collaborate with cross-functional teams
        - Mentor junior developers
        
        Requirements:
        - Bachelor's degree in Computer Science
        - 5+ years of experience in software development
        - Proficiency in Python, JavaScript, and React
        - Experience with AWS and Docker
        - Strong problem-solving skills
        
        Location: San Francisco, CA
        Employment Type: Full-time
        """
    
    @pytest.fixture
    def sample_cv_text(self):
        """Sample CV text."""
        return """
        John Doe
        Software Engineer
        
        Contact:
        Email: john.doe@email.com
        Phone: +1-555-123-4567
        Location: San Francisco, CA
        
        Experience:
        Senior Developer at Tech Corp (2020-2023)
        - Developed web applications using Python and React
        - Worked with AWS cloud services
        - Led a team of 3 developers
        
        Junior Developer at StartupXYZ (2018-2020)
        - Built REST APIs using Django
        - Implemented CI/CD pipelines with Docker
        
        Education:
        BS Computer Science, University of California (2018)
        
        Skills:
        Python, JavaScript, React, Django, AWS, Docker, Git
        """
    
    @pytest.mark.asyncio
    async def test_job_description_processing(self, sample_job_description):
        """Test job description processing."""
        # Mock spaCy and transformers to avoid model loading
        with patch('spacy.load'), patch('transformers.pipeline'):
            structured_jd = await job_description_agent.analyze_job_description(sample_job_description)
            
            assert structured_jd.title == "Senior Software Engineer"
            assert "Senior Software Engineer" in structured_jd.summary
            assert len(structured_jd.responsibilities) > 0
            assert structured_jd.requirements.min_experience_years == 5
            assert "python" in [skill.lower() for skill in structured_jd.requirements.required_skills.get_all_skills()]
    
    @pytest.mark.asyncio
    async def test_cv_processing_workflow(self, sample_cv_text):
        """Test CV processing workflow."""
        # Create temporary CV file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp_file:
            tmp_file.write(sample_cv_text)
            tmp_path = Path(tmp_file.name)
        
        try:
            # Mock PDF processing to return our sample text
            with patch('src.utils.pdf_processor.pdf_processor.process_pdf') as mock_pdf:
                from src.utils.pdf_processor import ExtractionResult, ExtractionMethod
                
                mock_pdf.return_value = ExtractionResult(
                    text=sample_cv_text,
                    method_used=ExtractionMethod.HYBRID,
                    page_count=1,
                    success=True,
                    confidence_score=0.9
                )
                
                # Mock spaCy
                with patch('spacy.load') as mock_spacy:
                    mock_nlp = Mock()
                    mock_nlp.return_value = Mock()
                    mock_spacy.return_value = mock_nlp
                    
                    result = await cv_processing_agent.process_cv(tmp_path)
                    
                    assert result.success
                    assert result.candidate_profile is not None
                    assert result.candidate_profile.name == "John Doe"
                    assert result.candidate_profile.contact_info.email == "john.doe@email.com"
                    assert len(result.candidate_profile.work_experience) >= 2
                    assert result.candidate_profile.total_experience_years > 0
        
        finally:
            tmp_path.unlink()
    
    @pytest.mark.asyncio
    async def test_matching_workflow(self, sample_job_description, sample_cv_text):
        """Test candidate-job matching workflow."""
        # Mock models
        with patch('spacy.load'), patch('transformers.pipeline'), patch('sentence_transformers.SentenceTransformer'):
            # Process job description
            structured_jd = await job_description_agent.analyze_job_description(sample_job_description)
            
            # Create mock candidate profile
            from src.models.schemas import CandidateProfile, ContactInfo, CategorizedSkills, WorkExperience
            
            candidate_profile = CandidateProfile(
                name="John Doe",
                contact_info=ContactInfo(email="john.doe@email.com", location="San Francisco, CA"),
                skills=CategorizedSkills(
                    technical=["python", "javascript", "react", "aws", "docker"],
                    soft=["problem solving", "leadership"]
                ),
                work_experience=[
                    WorkExperience(
                        job_title="Senior Developer",
                        company="Tech Corp",
                        duration_months=36,
                        is_current=False
                    )
                ],
                total_experience_years=5.0,
                cv_file_path="/tmp/test.pdf"
            )
            
            # Mock embedding model
            with patch.object(matching_agent, 'embedding_model') as mock_model:
                import numpy as np
                mock_model.encode.return_value = np.random.rand(5, 384)  # Mock embeddings
                
                # Perform matching
                match_result = await matching_agent.match_candidate_to_job(candidate_profile, structured_jd)
                
                assert match_result.total_score > 0
                assert match_result.score_breakdown is not None
                assert len(match_result.explanation) > 0
                assert len(match_result.matched_skills) > 0
    
    @pytest.mark.asyncio
    async def test_shortlisting_workflow(self):
        """Test shortlisting workflow."""
        from src.models.schemas import MatchResult, ScoreBreakdown
        
        # Create mock match results
        match_results = []
        for i in range(10):
            score = 90 - i * 5  # Scores from 90 to 45
            match_result = MatchResult(
                candidate_id=i,
                job_description_id=1,
                total_score=score,
                score_breakdown=ScoreBreakdown(
                    skills_score=score,
                    experience_score=score,
                    education_score=score,
                    additional_score=score
                ),
                explanation=f"Candidate {i} explanation",
                recommendations=[],
                matched_skills=["python", "javascript"],
                missing_skills=[]
            )
            match_results.append(match_result)
        
        # Create mock job description
        from src.models.schemas import StructuredJobDescription, JobRequirements, CategorizedSkills, ExperienceLevel
        
        job_description = StructuredJobDescription(
            title="Software Engineer",
            summary="Test job",
            requirements=JobRequirements(
                required_skills=CategorizedSkills(),
                preferred_skills=CategorizedSkills(),
                experience_level=ExperienceLevel.SENIOR
            ),
            responsibilities=[]
        )
        
        # Create shortlist
        criteria = ShortlistingCriteria(min_score=70.0, max_candidates=5)
        result = await shortlisting_agent.create_shortlist(match_results, job_description, criteria)
        
        assert result.success
        assert len(result.shortlist) == 5  # Top 5 candidates above 70 score
        assert result.shortlist[0].rank == 1
        assert result.shortlist[0].match_score == 90
    
    @pytest.mark.asyncio
    async def test_interview_invitation_generation(self):
        """Test interview invitation generation."""
        from src.models.schemas import (
            CandidateProfile, ContactInfo, StructuredJobDescription, 
            JobRequirements, ShortlistEntry, ProcessingStatus
        )
        
        # Create mock data
        candidate_profile = CandidateProfile(
            name="Jane Smith",
            contact_info=ContactInfo(email="jane.smith@email.com"),
            skills=CategorizedSkills(technical=["python", "react"]),
            work_experience=[],
            cv_file_path="/tmp/test.pdf"
        )
        
        job_description = StructuredJobDescription(
            title="Frontend Developer",
            summary="Great opportunity",
            requirements=JobRequirements(
                required_skills=CategorizedSkills(),
                preferred_skills=CategorizedSkills(),
                experience_level=ExperienceLevel.MID
            ),
            responsibilities=[]
        )
        
        shortlist_entry = ShortlistEntry(
            candidate_id=1,
            job_description_id=1,
            rank=1,
            match_score=85.0,
            status=ProcessingStatus.PENDING
        )
        
        # Generate invitation
        invitation = await interview_agent.generate_interview_invitation(
            candidate_profile, job_description, shortlist_entry
        )
        
        assert invitation.subject
        assert invitation.content
        assert "Jane Smith" in invitation.content
        assert "Frontend Developer" in invitation.content
        assert len(invitation.proposed_dates) > 0
    
    @pytest.mark.asyncio
    async def test_complete_workflow_orchestration(self, sample_job_description):
        """Test complete workflow orchestration."""
        # Create temporary directory with mock CV
        temp_dir = Path(tempfile.mkdtemp())
        
        try:
            # Create mock CV file
            cv_file = temp_dir / "test_cv.pdf"
            cv_file.write_text("Mock CV content")
            
            # Configure workflow
            config = RecruitmentWorkflowConfig(
                cv_directory=temp_dir,
                job_descriptions=[sample_job_description],
                matching_threshold=60.0,
                shortlisting_criteria=ShortlistingCriteria(min_score=60.0, max_candidates=3),
                send_interview_invitations=False,  # Don't send emails in test
                max_concurrent_processing=2
            )
            
            # Mock all the heavy processing
            with patch.multiple(
                'src.agents.cv_processing_agent.cv_processing_agent',
                initialize=Mock(),
                batch_process_cvs=Mock()
            ), patch.multiple(
                'src.agents.job_description_agent.job_description_agent',
                initialize=Mock(),
                batch_analyze_job_descriptions=Mock()
            ), patch.multiple(
                'src.agents.matching_agent.matching_agent',
                initialize=Mock(),
                batch_match_candidates_to_job=Mock()
            ):
                
                # Mock return values
                from src.agents.cv_processing_agent import ProcessingResult
                from src.models.schemas import CandidateProfile, ContactInfo
                
                mock_candidate = CandidateProfile(
                    name="Test Candidate",
                    contact_info=ContactInfo(email="test@email.com"),
                    skills=CategorizedSkills(),
                    work_experience=[],
                    cv_file_path=str(cv_file)
                )
                
                cv_processing_agent.batch_process_cvs.return_value = [
                    ProcessingResult(
                        candidate_profile=mock_candidate,
                        success=True,
                        confidence_score=0.8
                    )
                ]
                
                # Reset orchestrator
                await recruitment_orchestrator.reset_workflow()
                
                # Run workflow
                final_state = await recruitment_orchestrator.run_complete_workflow(config)
                
                assert final_state.stage.value in ["completed", "failed"]
                assert final_state.progress >= 0.0
        
        finally:
            shutil.rmtree(temp_dir)
    
    @pytest.mark.asyncio
    async def test_error_handling_in_workflow(self):
        """Test error handling in workflow."""
        # Configure workflow with invalid directory
        config = RecruitmentWorkflowConfig(
            cv_directory=Path("/nonexistent/directory"),
            job_descriptions=["Invalid job description"],
            matching_threshold=60.0
        )
        
        # Reset orchestrator
        await recruitment_orchestrator.reset_workflow()
        
        # Run workflow (should handle errors gracefully)
        final_state = await recruitment_orchestrator.run_complete_workflow(config)
        
        # Should complete without crashing, even with errors
        assert final_state.stage.value in ["completed", "failed"]
        assert isinstance(final_state.errors, list)
    
    def test_workflow_status_reporting(self):
        """Test workflow status reporting."""
        status = recruitment_orchestrator.get_workflow_status()
        
        assert "stage" in status
        assert "progress" in status
        assert "statistics" in status
        assert "errors" in status
        assert "is_running" in status
        
        assert isinstance(status["progress"], (int, float))
        assert 0.0 <= status["progress"] <= 1.0


if __name__ == "__main__":
    pytest.main([__file__])