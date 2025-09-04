"""Tests for Job Description Agent."""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock

from src.agents.job_description_agent import JobDescriptionAgent, AnalysisError
from src.models.schemas import ExperienceLevel, CategorizedSkills


class TestJobDescriptionAgent:
    """Test cases for Job Description Agent."""
    
    @pytest.fixture
    def agent(self):
        """Create job description agent instance."""
        return JobDescriptionAgent()
    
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
        - Participate in code reviews
        
        Requirements:
        - Bachelor's degree in Computer Science or related field
        - 5+ years of experience in software development
        - Proficiency in Python, JavaScript, and React
        - Experience with AWS and Docker
        - Strong problem-solving skills
        - Excellent communication abilities
        
        Preferred:
        - Master's degree preferred
        - Experience with Kubernetes
        - AWS certification
        
        Benefits:
        - Competitive salary: $120,000 - $150,000
        - Health insurance
        - Remote work options
        
        Location: San Francisco, CA
        Employment Type: Full-time
        """
    
    def test_initialization(self, agent):
        """Test agent initialization."""
        assert agent is not None
        assert agent.text_cleaner is not None
        assert agent.skill_taxonomy is not None
        assert not agent._models_loaded
    
    def test_skill_taxonomy_loading(self, agent):
        """Test skill taxonomy loading."""
        taxonomy = agent.skill_taxonomy
        
        assert len(taxonomy.technical_skills) > 0
        assert len(taxonomy.soft_skills) > 0
        assert len(taxonomy.domain_skills) > 0
        assert len(taxonomy.tools) > 0
        assert len(taxonomy.languages) > 0
        assert len(taxonomy.certifications) > 0
        
        # Check some expected skills
        assert 'python' in taxonomy.technical_skills
        assert 'javascript' in taxonomy.technical_skills
        assert 'communication' in taxonomy.soft_skills
        assert 'leadership' in taxonomy.soft_skills
    
    @pytest.mark.asyncio
    @patch('spacy.load')
    @patch('transformers.pipeline')
    async def test_model_initialization(self, mock_pipeline, mock_spacy_load, agent):
        """Test model initialization."""
        # Mock spaCy model
        mock_nlp = Mock()
        mock_spacy_load.return_value = mock_nlp
        
        # Mock transformers pipelines
        mock_classifier = Mock()
        mock_skill_extractor = Mock()
        mock_pipeline.side_effect = [mock_classifier, mock_skill_extractor]
        
        await agent.initialize()
        
        assert agent._models_loaded
        assert agent.nlp == mock_nlp
        assert agent.classifier == mock_classifier
        assert agent.skill_extractor == mock_skill_extractor
        
        mock_spacy_load.assert_called_once_with("en_core_web_sm")
        assert mock_pipeline.call_count == 2
    
    def test_extract_job_title(self, agent, sample_job_description):
        """Test job title extraction."""
        title = agent._extract_job_title(sample_job_description)
        assert title == "Senior Software Engineer"
    
    def test_extract_job_title_with_patterns(self, agent):
        """Test job title extraction with various patterns."""
        # Test different title formats
        test_cases = [
            ("Software Engineer Position\nDescription...", "Software Engineer"),
            ("Job: Data Scientist\nWe are looking...", "Data Scientist"),
            ("Product Manager - Job Description\nRole overview...", "Product Manager"),
        ]
        
        for text, expected_title in test_cases:
            title = agent._extract_job_title(text)
            assert expected_title in title
    
    def test_extract_summary(self, agent, sample_job_description):
        """Test summary extraction."""
        sections = {'description': 'We are seeking a skilled Senior Software Engineer to join our dynamic team.'}
        summary = agent._extract_summary(sections, sample_job_description)
        
        assert "skilled Senior Software Engineer" in summary
        assert len(summary) <= 500
    
    def test_extract_experience_level(self, agent):
        """Test experience level extraction."""
        test_cases = [
            ("5+ years of experience", ExperienceLevel.SENIOR),
            ("Entry level position", ExperienceLevel.ENTRY),
            ("Junior developer role", ExperienceLevel.JUNIOR),
            ("Senior engineer with 8+ years", ExperienceLevel.SENIOR),
            ("Lead developer position", ExperienceLevel.LEAD),
            ("Director of Engineering", ExperienceLevel.EXECUTIVE),
        ]
        
        for text, expected_level in test_cases:
            level = agent._extract_experience_level(text)
            assert level == expected_level
    
    def test_extract_experience_years(self, agent):
        """Test experience years extraction."""
        test_cases = [
            ("5+ years of experience", (5, None)),
            ("3-5 years experience", (3, 5)),
            ("minimum 2 years", (2, None)),
            ("at least 4 years", (4, None)),
            ("3 to 7 years experience", (3, 7)),
        ]
        
        for text, expected_years in test_cases:
            min_years, max_years = agent._extract_experience_years(text)
            assert (min_years, max_years) == expected_years
    
    def test_extract_education_requirements(self, agent):
        """Test education requirements extraction."""
        text = """
        Requirements:
        - Bachelor's degree in Computer Science or related field
        - Master's degree preferred
        - PhD in Machine Learning is a plus
        """
        
        education_reqs = agent._extract_education_requirements(text)
        
        assert len(education_reqs) > 0
        assert any("computer science" in req.lower() for req in education_reqs)
    
    def test_extract_certifications(self, agent):
        """Test certification extraction."""
        text = """
        Required:
        - AWS Certified Solutions Architect
        - PMP certification required
        
        Preferred:
        - Azure certification preferred
        - Scrum Master certification is a plus
        """
        
        required_certs, preferred_certs = agent._extract_certifications(text)
        
        assert len(required_certs) > 0
        assert len(preferred_certs) > 0
    
    def test_extract_responsibilities(self, agent, sample_job_description):
        """Test responsibilities extraction."""
        sections = {
            'responsibilities': """
            - Design and develop scalable web applications
            - Collaborate with cross-functional teams
            - Mentor junior developers
            """
        }
        
        responsibilities = agent._extract_responsibilities(sections, sample_job_description)
        
        assert len(responsibilities) > 0
        assert any("scalable web applications" in resp for resp in responsibilities)
        assert any("cross-functional teams" in resp for resp in responsibilities)
    
    def test_extract_salary_range(self, agent, sample_job_description):
        """Test salary range extraction."""
        salary = agent._extract_salary_range(sample_job_description)
        
        assert salary is not None
        assert "$120,000" in salary and "$150,000" in salary
    
    def test_extract_location(self, agent, sample_job_description):
        """Test location extraction."""
        location = agent._extract_location(sample_job_description)
        
        assert location is not None
        assert "San Francisco" in location
    
    def test_extract_employment_type(self, agent, sample_job_description):
        """Test employment type extraction."""
        emp_type = agent._extract_employment_type(sample_job_description)
        
        assert emp_type == "full-time"
    
    def test_detect_remote_work(self, agent, sample_job_description):
        """Test remote work detection."""
        is_remote = agent._detect_remote_work(sample_job_description)
        
        assert is_remote is True  # Sample JD mentions "Remote work options"
    
    def test_detect_remote_work_false(self, agent):
        """Test remote work detection when not available."""
        text = "On-site position in our downtown office"
        is_remote = agent._detect_remote_work(text)
        
        assert is_remote is False
    
    @pytest.mark.asyncio
    @patch('spacy.load')
    @patch('transformers.pipeline')
    async def test_extract_skills(self, mock_pipeline, mock_spacy_load, agent):
        """Test skills extraction."""
        # Mock spaCy
        mock_doc = Mock()
        mock_nlp = Mock()
        mock_nlp.return_value = mock_doc
        mock_spacy_load.return_value = mock_nlp
        
        # Mock skill extractor
        mock_skill_extractor = Mock()
        mock_skill_extractor.return_value = [
            {'entity_group': 'ORG', 'word': 'python'},
            {'entity_group': 'MISC', 'word': 'javascript'}
        ]
        mock_pipeline.return_value = mock_skill_extractor
        
        await agent.initialize()
        
        text = "Experience with Python, JavaScript, and React required"
        skills = await agent._extract_skills(text, is_required=True)
        
        assert isinstance(skills, CategorizedSkills)
        # Should find Python and JavaScript in technical skills
        assert len(skills.technical) > 0
    
    @pytest.mark.asyncio
    @patch('spacy.load')
    @patch('transformers.pipeline')
    async def test_analyze_job_description_full(self, mock_pipeline, mock_spacy_load, agent, sample_job_description):
        """Test full job description analysis."""
        # Mock spaCy
        mock_doc = Mock()
        mock_nlp = Mock()
        mock_nlp.return_value = mock_doc
        mock_spacy_load.return_value = mock_nlp
        
        # Mock pipelines
        mock_classifier = Mock()
        mock_skill_extractor = Mock()
        mock_skill_extractor.return_value = []
        mock_pipeline.side_effect = [mock_classifier, mock_skill_extractor]
        
        result = await agent.analyze_job_description(sample_job_description)
        
        assert result.title == "Senior Software Engineer"
        assert "skilled Senior Software Engineer" in result.summary
        assert result.requirements.experience_level == ExperienceLevel.SENIOR
        assert result.requirements.min_experience_years == 5
        assert len(result.responsibilities) > 0
        assert result.salary_range is not None
        assert result.location == "San Francisco, CA"
        assert result.employment_type == "full-time"
        assert result.remote_work is True
    
    @pytest.mark.asyncio
    @patch('spacy.load')
    @patch('transformers.pipeline')
    async def test_batch_analyze_job_descriptions(self, mock_pipeline, mock_spacy_load, agent):
        """Test batch analysis of job descriptions."""
        # Mock models
        mock_nlp = Mock()
        mock_nlp.return_value = Mock()
        mock_spacy_load.return_value = mock_nlp
        
        mock_classifier = Mock()
        mock_skill_extractor = Mock()
        mock_skill_extractor.return_value = []
        mock_pipeline.side_effect = [mock_classifier, mock_skill_extractor]
        
        job_descriptions = [
            "Software Engineer\nPython developer needed",
            "Data Scientist\nMachine learning expert required",
            "Product Manager\nLead product development"
        ]
        
        results = await agent.batch_analyze_job_descriptions(job_descriptions, max_concurrent=2)
        
        assert len(results) == 3
        assert all(hasattr(result, 'title') for result in results)
        assert all(hasattr(result, 'requirements') for result in results)
    
    @pytest.mark.asyncio
    async def test_analyze_empty_job_description(self, agent):
        """Test analysis of empty job description."""
        with pytest.raises(AnalysisError):
            await agent.analyze_job_description("")
    
    @pytest.mark.asyncio
    @patch('spacy.load')
    async def test_model_load_error(self, mock_spacy_load, agent):
        """Test handling of model loading errors."""
        mock_spacy_load.side_effect = Exception("Model not found")
        
        with pytest.raises(Exception):
            await agent.initialize()
    
    def test_skill_categorization(self, agent):
        """Test skill categorization logic."""
        # Test that skills are properly categorized
        taxonomy = agent.skill_taxonomy
        
        # Technical skills
        assert 'python' in taxonomy.technical_skills
        assert 'react' in taxonomy.technical_skills
        assert 'aws' in taxonomy.technical_skills
        
        # Soft skills
        assert 'communication' in taxonomy.soft_skills
        assert 'leadership' in taxonomy.soft_skills
        assert 'teamwork' in taxonomy.soft_skills
        
        # Tools
        assert 'git' in taxonomy.tools
        assert 'jira' in taxonomy.tools
        
        # Certifications
        assert 'aws certified' in taxonomy.certifications
        assert 'pmp' in taxonomy.certifications


if __name__ == "__main__":
    pytest.main([__file__])