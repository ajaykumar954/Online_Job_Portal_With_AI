"""Agent Orchestrator for coordinating the recruitment workflow."""

import asyncio
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from loguru import logger

from src.models.schemas import (
    CandidateProfile, StructuredJobDescription, MatchResult,
    ShortlistEntry, InterviewInvitation, ProcessingBatch,
    ProcessingStatus, ShortlistingCriteria
)
from src.agents.cv_processing_agent import cv_processing_agent
from src.agents.job_description_agent import job_description_agent
from src.agents.matching_agent import matching_agent
from src.agents.shortlisting_agent import shortlisting_agent
from src.agents.interview_agent import interview_agent


class WorkflowStage(Enum):
    """Workflow stages."""
    INITIALIZATION = "initialization"
    CV_PROCESSING = "cv_processing"
    JOB_ANALYSIS = "job_analysis"
    MATCHING = "matching"
    SHORTLISTING = "shortlisting"
    INTERVIEW_SCHEDULING = "interview_scheduling"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowState:
    """Current state of the recruitment workflow."""
    stage: WorkflowStage
    progress: float  # 0.0 to 1.0
    processed_cvs: int = 0
    total_cvs: int = 0
    processed_jobs: int = 0
    total_jobs: int = 0
    matches_created: int = 0
    shortlists_created: int = 0
    invitations_sent: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


@dataclass
class RecruitmentWorkflowConfig:
    """Configuration for recruitment workflow."""
    cv_directory: Optional[Path] = None
    job_descriptions: Optional[List[str]] = None
    matching_threshold: float = 70.0
    shortlisting_criteria: Optional[ShortlistingCriteria] = None
    send_interview_invitations: bool = False
    max_concurrent_processing: int = 5
    batch_size: int = 50


class RecruitmentOrchestrator:
    """Orchestrator for the complete recruitment workflow."""
    
    def __init__(self):
        self.current_state = WorkflowState(
            stage=WorkflowStage.INITIALIZATION,
            progress=0.0
        )
        self._workflow_lock = asyncio.Lock()
    
    async def run_complete_workflow(
        self,
        config: RecruitmentWorkflowConfig
    ) -> WorkflowState:
        """
        Run the complete recruitment workflow.
        
        Args:
            config: Workflow configuration
            
        Returns:
            Final workflow state
        """
        async with self._workflow_lock:
            logger.info("Starting complete recruitment workflow")
            
            try:
                # Initialize agents
                await self._initialize_agents()
                
                # Process CVs
                candidate_profiles = await self._process_cvs(config)
                
                # Process job descriptions
                job_descriptions = await self._process_job_descriptions(config)
                
                # Perform matching
                match_results = await self._perform_matching(candidate_profiles, job_descriptions, config)
                
                # Create shortlists
                shortlists = await self._create_shortlists(match_results, job_descriptions, config)
                
                # Send interview invitations (if configured)
                if config.send_interview_invitations:
                    await self._send_interview_invitations(shortlists, candidate_profiles, job_descriptions)
                
                # Mark as completed
                self.current_state.stage = WorkflowStage.COMPLETED
                self.current_state.progress = 1.0
                
                logger.info("Recruitment workflow completed successfully")
                
                return self.current_state
                
            except Exception as e:
                logger.error(f"Workflow failed: {e}")
                self.current_state.stage = WorkflowStage.FAILED
                self.current_state.errors.append(str(e))
                return self.current_state
    
    async def _initialize_agents(self):
        """Initialize all AI agents."""
        self.current_state.stage = WorkflowStage.INITIALIZATION
        self.current_state.progress = 0.05
        
        logger.info("Initializing AI agents...")
        
        # Initialize agents concurrently
        await asyncio.gather(
            cv_processing_agent.initialize(),
            job_description_agent.initialize(),
            matching_agent.initialize()
        )
        
        logger.info("All agents initialized successfully")
    
    async def _process_cvs(self, config: RecruitmentWorkflowConfig) -> List[CandidateProfile]:
        """Process CV files."""
        self.current_state.stage = WorkflowStage.CV_PROCESSING
        self.current_state.progress = 0.1
        
        if not config.cv_directory:
            logger.warning("No CV directory specified, skipping CV processing")
            return []
        
        # Find all PDF files in directory
        cv_files = list(config.cv_directory.glob("*.pdf"))
        self.current_state.total_cvs = len(cv_files)
        
        if not cv_files:
            logger.warning(f"No PDF files found in {config.cv_directory}")
            return []
        
        logger.info(f"Processing {len(cv_files)} CV files")
        
        # Process CVs in batches
        candidate_profiles = []
        batch_size = config.batch_size
        
        for i in range(0, len(cv_files), batch_size):
            batch_files = cv_files[i:i + batch_size]
            
            try:
                # Process batch
                results = await cv_processing_agent.batch_process_cvs(
                    batch_files, 
                    max_concurrent=config.max_concurrent_processing
                )
                
                # Extract successful profiles
                for result in results:
                    if result.success and result.candidate_profile:
                        candidate_profiles.append(result.candidate_profile)
                        self.current_state.processed_cvs += 1
                    else:
                        self.current_state.errors.append(f"CV processing failed: {result.error_message}")
                
                # Update progress
                self.current_state.progress = 0.1 + (self.current_state.processed_cvs / self.current_state.total_cvs) * 0.3
                
                logger.info(f"Processed batch {i//batch_size + 1}: {len(batch_files)} files")
                
            except Exception as e:
                logger.error(f"Error processing CV batch: {e}")
                self.current_state.errors.append(f"Batch processing error: {e}")
        
        logger.info(f"CV processing completed: {len(candidate_profiles)} profiles extracted")
        
        return candidate_profiles
    
    async def _process_job_descriptions(self, config: RecruitmentWorkflowConfig) -> List[StructuredJobDescription]:
        """Process job descriptions."""
        self.current_state.stage = WorkflowStage.JOB_ANALYSIS
        self.current_state.progress = 0.4
        
        if not config.job_descriptions:
            logger.warning("No job descriptions provided")
            return []
        
        self.current_state.total_jobs = len(config.job_descriptions)
        
        logger.info(f"Processing {len(config.job_descriptions)} job descriptions")
        
        try:
            # Process job descriptions in batch
            structured_jobs = await job_description_agent.batch_analyze_job_descriptions(
                config.job_descriptions,
                max_concurrent=config.max_concurrent_processing
            )
            
            self.current_state.processed_jobs = len(structured_jobs)
            self.current_state.progress = 0.5
            
            logger.info(f"Job description processing completed: {len(structured_jobs)} jobs analyzed")
            
            return structured_jobs
            
        except Exception as e:
            logger.error(f"Error processing job descriptions: {e}")
            self.current_state.errors.append(f"Job processing error: {e}")
            return []
    
    async def _perform_matching(
        self,
        candidate_profiles: List[CandidateProfile],
        job_descriptions: List[StructuredJobDescription],
        config: RecruitmentWorkflowConfig
    ) -> Dict[int, List[MatchResult]]:
        """Perform candidate-job matching."""
        self.current_state.stage = WorkflowStage.MATCHING
        self.current_state.progress = 0.5
        
        if not candidate_profiles or not job_descriptions:
            logger.warning("No candidates or jobs available for matching")
            return {}
        
        logger.info(f"Matching {len(candidate_profiles)} candidates to {len(job_descriptions)} jobs")
        
        match_results = {}
        total_matches = len(candidate_profiles) * len(job_descriptions)
        completed_matches = 0
        
        # Match each job to all candidates
        for job_idx, job_description in enumerate(job_descriptions):
            job_matches = []
            
            try:
                # Process candidates in batches for this job
                batch_size = config.batch_size
                
                for i in range(0, len(candidate_profiles), batch_size):
                    batch_candidates = candidate_profiles[i:i + batch_size]
                    
                    # Match batch to job
                    batch_results = await matching_agent.batch_match_candidates_to_job(
                        batch_candidates,
                        job_description,
                        max_concurrent=config.max_concurrent_processing
                    )
                    
                    # Filter by threshold
                    for result in batch_results:
                        if result.total_score >= config.matching_threshold:
                            job_matches.append(result)
                            self.current_state.matches_created += 1
                    
                    completed_matches += len(batch_candidates)
                    
                    # Update progress
                    progress_increment = (completed_matches / total_matches) * 0.3
                    self.current_state.progress = 0.5 + progress_increment
                
                # Sort matches by score
                job_matches.sort(key=lambda x: x.total_score, reverse=True)
                match_results[job_idx] = job_matches
                
                logger.info(f"Job {job_idx + 1} matched to {len(job_matches)} candidates")
                
            except Exception as e:
                logger.error(f"Error matching job {job_idx}: {e}")
                self.current_state.errors.append(f"Matching error for job {job_idx}: {e}")
        
        logger.info(f"Matching completed: {self.current_state.matches_created} matches created")
        
        return match_results
    
    async def _create_shortlists(
        self,
        match_results: Dict[int, List[MatchResult]],
        job_descriptions: List[StructuredJobDescription],
        config: RecruitmentWorkflowConfig
    ) -> Dict[int, List[ShortlistEntry]]:
        """Create shortlists from match results."""
        self.current_state.stage = WorkflowStage.SHORTLISTING
        self.current_state.progress = 0.8
        
        if not match_results:
            logger.warning("No match results available for shortlisting")
            return {}
        
        logger.info(f"Creating shortlists for {len(match_results)} jobs")
        
        shortlists = {}
        criteria = config.shortlisting_criteria or ShortlistingCriteria()
        
        for job_idx, matches in match_results.items():
            try:
                if not matches:
                    continue
                
                job_description = job_descriptions[job_idx]
                
                # Create shortlist
                shortlist_result = await shortlisting_agent.create_shortlist(
                    matches,
                    job_description,
                    criteria
                )
                
                if shortlist_result.success:
                    shortlists[job_idx] = shortlist_result.shortlist
                    self.current_state.shortlists_created += 1
                    
                    logger.info(f"Shortlist created for job {job_idx + 1}: {len(shortlist_result.shortlist)} candidates")
                else:
                    self.current_state.errors.append(f"Shortlisting failed for job {job_idx}: {shortlist_result.error_message}")
                
            except Exception as e:
                logger.error(f"Error creating shortlist for job {job_idx}: {e}")
                self.current_state.errors.append(f"Shortlisting error for job {job_idx}: {e}")
        
        self.current_state.progress = 0.9
        
        logger.info(f"Shortlisting completed: {self.current_state.shortlists_created} shortlists created")
        
        return shortlists
    
    async def _send_interview_invitations(
        self,
        shortlists: Dict[int, List[ShortlistEntry]],
        candidate_profiles: List[CandidateProfile],
        job_descriptions: List[StructuredJobDescription]
    ):
        """Send interview invitations to shortlisted candidates."""
        self.current_state.stage = WorkflowStage.INTERVIEW_SCHEDULING
        self.current_state.progress = 0.9
        
        if not shortlists:
            logger.warning("No shortlists available for interview scheduling")
            return
        
        logger.info("Sending interview invitations to shortlisted candidates")
        
        # Create candidate lookup
        candidate_lookup = {i: profile for i, profile in enumerate(candidate_profiles)}
        
        for job_idx, shortlist in shortlists.items():
            try:
                job_description = job_descriptions[job_idx]
                
                # Prepare invitation data
                invitation_data = []
                for entry in shortlist[:5]:  # Top 5 candidates
                    # Find candidate profile (this is simplified - in real implementation, use IDs)
                    candidate_profile = None
                    for profile in candidate_profiles:
                        if profile.name:  # Match by name (simplified)
                            candidate_profile = profile
                            break
                    
                    if candidate_profile:
                        invitation_data.append((entry, candidate_profile, job_description))
                
                # Generate invitations
                invitations = await interview_agent.batch_generate_invitations(
                    invitation_data,
                    template_type="technical"
                )
                
                # Send invitations (if email is configured)
                for invitation in invitations:
                    try:
                        # Find candidate email
                        candidate_email = None
                        for entry, profile, _ in invitation_data:
                            if entry.candidate_id == invitation.candidate_id:
                                candidate_email = profile.contact_info.email
                                break
                        
                        if candidate_email:
                            success = await interview_agent.send_interview_invitation(
                                invitation,
                                candidate_email
                            )
                            
                            if success:
                                self.current_state.invitations_sent += 1
                        
                    except Exception as e:
                        logger.warning(f"Failed to send invitation: {e}")
                        self.current_state.errors.append(f"Email sending error: {e}")
                
                logger.info(f"Interview invitations processed for job {job_idx + 1}")
                
            except Exception as e:
                logger.error(f"Error processing invitations for job {job_idx}: {e}")
                self.current_state.errors.append(f"Interview scheduling error for job {job_idx}: {e}")
        
        logger.info(f"Interview scheduling completed: {self.current_state.invitations_sent} invitations sent")
    
    def get_workflow_status(self) -> Dict[str, Any]:
        """Get current workflow status."""
        return {
            "stage": self.current_state.stage.value,
            "progress": self.current_state.progress,
            "statistics": {
                "processed_cvs": self.current_state.processed_cvs,
                "total_cvs": self.current_state.total_cvs,
                "processed_jobs": self.current_state.processed_jobs,
                "total_jobs": self.current_state.total_jobs,
                "matches_created": self.current_state.matches_created,
                "shortlists_created": self.current_state.shortlists_created,
                "invitations_sent": self.current_state.invitations_sent
            },
            "errors": self.current_state.errors,
            "is_running": self.current_state.stage not in [WorkflowStage.COMPLETED, WorkflowStage.FAILED]
        }
    
    async def reset_workflow(self):
        """Reset workflow state."""
        async with self._workflow_lock:
            self.current_state = WorkflowState(
                stage=WorkflowStage.INITIALIZATION,
                progress=0.0
            )
            logger.info("Workflow state reset")


# Global orchestrator instance
recruitment_orchestrator = RecruitmentOrchestrator()