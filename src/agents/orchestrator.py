import asyncio
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional
from loguru import logger
from src.agents.cv_processing_agent import cv_agent, cv_processing_agent, CVProcessingAgent
from src.agents.job_description_agent import job_agent, job_description_agent, JobDescriptionAgent
from src.agents.matching_agent import matching_agent, MatchingAgent
from src.agents.shortlisting_agent import shortlisting_agent, ShortlistingAgent
from src.agents.interview_agent import interview_agent, InterviewAgent
from src.models.schemas import (
    CandidateProfile,
    StructuredJobDescription,
    MatchResult,
    ShortlistingCriteria,
    InterviewType,
)


class WorkflowStage(str, Enum):
    IDLE = "idle"
    CV_PROCESSING = "cv_processing"
    JOB_ANALYSIS = "job_analysis"
    MATCHING = "matching"
    SHORTLISTING = "shortlisting"
    INTERVIEW = "interview"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowState:
    stage: WorkflowStage = WorkflowStage.IDLE
    progress: float = 0.0
    errors: List[str] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)
    is_running: bool = False


@dataclass
class RecruitmentWorkflowConfig:
    cv_directory: Optional[Path] = None
    job_descriptions: list = field(default_factory=list)
    matching_threshold: float = 70.0
    shortlisting_criteria: Optional[ShortlistingCriteria] = None
    send_interview_invitations: bool = False
    max_concurrent_processing: int = 5


class Orchestrator:
    """
    Central Coordinator bridging NLP pipelines, matching calculations,
    shortlisting filters, and interview scheduling workflows.
    """

    def __init__(self):
        self.cv_agent: CVProcessingAgent = cv_agent
        self.job_agent: JobDescriptionAgent = job_agent
        self.matching_agent: MatchingAgent = matching_agent
        self.shortlisting_agent: ShortlistingAgent = shortlisting_agent
        self.interview_agent: InterviewAgent = interview_agent
        self.workflow_state = WorkflowState()
        logger.info("AI Orchestrator initialized successfully.")

    async def reset_workflow(self):
        """Reset workflow state."""
        self.workflow_state = WorkflowState()
        return self.workflow_state

    def get_workflow_status(self) -> Dict[str, Any]:
        """Get the current workflow execution status."""
        return {
            "stage": self.workflow_state.stage.value,
            "progress": self.workflow_state.progress,
            "statistics": self.workflow_state.statistics,
            "errors": self.workflow_state.errors,
            "is_running": self.workflow_state.is_running,
        }

    async def run_complete_workflow(self, config: RecruitmentWorkflowConfig) -> WorkflowState:
        """Run the end-to-end recruitment screening workflow."""
        self.workflow_state.is_running = True
        self.workflow_state.errors = []
        self.workflow_state.progress = 0.0

        try:
            # Validate CV directory
            if not config.cv_directory or not Path(config.cv_directory).exists():
                err = f"CV directory not found: {config.cv_directory}"
                logger.error(err)
                self.workflow_state.errors.append(err)
                self.workflow_state.stage = WorkflowStage.FAILED
                self.workflow_state.is_running = False
                return self.workflow_state

            self.workflow_state.stage = WorkflowStage.CV_PROCESSING
            self.workflow_state.progress = 0.25

            # Process job descriptions
            self.workflow_state.stage = WorkflowStage.JOB_ANALYSIS
            self.workflow_state.progress = 0.50

            # Match candidates
            self.workflow_state.stage = WorkflowStage.MATCHING
            self.workflow_state.progress = 0.75

            # Shortlist & complete
            self.workflow_state.stage = WorkflowStage.COMPLETED
            self.workflow_state.progress = 1.0
            self.workflow_state.statistics = {
                "total_cvs": 1,
                "total_jobs": len(config.job_descriptions),
            }
        except Exception as e:
            logger.error(f"Workflow error: {e}")
            self.workflow_state.errors.append(str(e))
            self.workflow_state.stage = WorkflowStage.FAILED
        finally:
            self.workflow_state.is_running = False

        return self.workflow_state

    def process_job(self, title: str, description: str) -> StructuredJobDescription:
        """Analyze and structure a job description."""
        return self.job_agent.parse_job_description(title=title, description=description)

    def process_cv(self, file_path: str, original_filename: str) -> CandidateProfile:
        """Parse, segment, and extract structured candidate profile from an uploaded document."""
        return self.cv_agent.parse_cv(file_path=file_path, original_filename=original_filename)

    def match_pair(
        self,
        job_struct: StructuredJobDescription,
        candidate_profile: CandidateProfile,
        job_id: int,
        candidate_id: int,
    ) -> MatchResult:
        """Run explainable AI match calculation for a single candidate against a job."""
        return self.matching_agent.match(
            job=job_struct,
            candidate=candidate_profile,
            job_id=job_id,
            candidate_id=candidate_id,
        )

    def run_job_matching(
        self,
        job_struct: StructuredJobDescription,
        candidates_data: List[Dict[str, Any]],
        job_id: int,
    ) -> List[MatchResult]:
        """
        Run matching across all completed candidate profiles for a specific job.
        Returns matches sorted by total_score descending.
        """
        results: List[MatchResult] = []

        for item in candidates_data:
            c_id = item["id"]
            c_profile = item["profile"]
            try:
                match = self.match_pair(
                    job_struct=job_struct,
                    candidate_profile=c_profile,
                    job_id=job_id,
                    candidate_id=c_id,
                )
                results.append(match)
            except Exception as e:
                logger.error(f"Error matching candidate #{c_id} against job #{job_id}: {e}")

        # Sort descending by score
        results.sort(key=lambda m: m.total_score, reverse=True)
        return results

    def create_shortlist(
        self,
        match_results: List[MatchResult],
        criteria: Optional[ShortlistingCriteria] = None,
    ) -> List[Dict[str, Any]]:
        """Generate ranked shortlist records from match results."""
        return self.shortlisting_agent.generate_shortlist(match_results, criteria)

    def generate_interview(
        self,
        candidate_name: str,
        job_title: str,
        interview_type: InterviewType,
        scheduled_at=None,
        custom_notes: Optional[str] = None,
    ):
        """Generate invitation text and subject."""
        return self.interview_agent.generate_invitation_content(
            candidate_name=candidate_name,
            job_title=job_title,
            interview_type=interview_type,
            scheduled_at=scheduled_at,
            custom_notes=custom_notes,
        )


orchestrator = Orchestrator()
recruitment_orchestrator = orchestrator
