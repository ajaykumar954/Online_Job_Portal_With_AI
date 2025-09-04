"""Interview Scheduling Agent for automated interview invitation generation."""

import asyncio
import smtplib
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from loguru import logger

from src.models.schemas import (
    InterviewInvitation, CandidateProfile, StructuredJobDescription,
    ShortlistEntry, InterviewStatus
)
from config import settings


class InterviewSchedulingError(Exception):
    """Base exception for interview scheduling errors."""
    pass


class EmailSendError(InterviewSchedulingError):
    """Raised when email sending fails."""
    pass


@dataclass
class InterviewTemplate:
    """Interview invitation template."""
    subject_template: str
    body_template: str
    interview_type: str = "video"
    duration_minutes: int = 60


class InterviewAgent:
    """Advanced interview scheduling agent with personalized email generation."""
    
    def __init__(self):
        self.default_templates = self._load_default_templates()
        self._smtp_configured = self._check_smtp_configuration()
    
    def _load_default_templates(self) -> Dict[str, InterviewTemplate]:
        """Load default email templates."""
        return {
            "technical": InterviewTemplate(
                subject_template="Interview Invitation - {job_title} Position at {company}",
                body_template="""Dear {candidate_name},

Thank you for your interest in the {job_title} position. We were impressed with your background, particularly your experience in {key_skills}.

We would like to invite you to a technical interview to discuss your qualifications further.

Interview Details:
- Position: {job_title}
- Type: {interview_type}
- Duration: Approximately {duration} minutes
- Proposed dates: {proposed_dates}

Please reply with your preferred date and time, or suggest alternative times that work better for you.

We look forward to speaking with you soon.

Best regards,
{company} Recruitment Team""",
                interview_type="Technical Interview",
                duration_minutes=90
            ),
            
            "behavioral": InterviewTemplate(
                subject_template="Interview Invitation - {job_title} Position",
                body_template="""Dear {candidate_name},

We are pleased to invite you for an interview for the {job_title} position.

Your profile shows strong alignment with our requirements, especially your {experience_highlight}.

Interview Details:
- Position: {job_title}
- Type: {interview_type}
- Duration: Approximately {duration} minutes
- Proposed dates: {proposed_dates}

Please confirm your availability or suggest alternative times.

Looking forward to our conversation.

Best regards,
Hiring Team""",
                interview_type="Behavioral Interview",
                duration_minutes=60
            ),
            
            "final": InterviewTemplate(
                subject_template="Final Interview - {job_title} Position",
                body_template="""Dear {candidate_name},

Congratulations on progressing to the final interview stage for the {job_title} position!

We've been impressed with your {strengths} and would like to discuss the role and our company culture in more detail.

Interview Details:
- Position: {job_title}
- Type: {interview_type}
- Duration: Approximately {duration} minutes
- Proposed dates: {proposed_dates}

This will be your opportunity to meet with senior team members and ask any questions about the role.

Please confirm your preferred time slot.

Best regards,
{company} Leadership Team""",
                interview_type="Final Interview",
                duration_minutes=75
            )
        }
    
    def _check_smtp_configuration(self) -> bool:
        """Check if SMTP is properly configured."""
        return bool(
            settings.smtp_server and 
            settings.smtp_username and 
            settings.smtp_password
        )
    
    async def generate_interview_invitation(
        self,
        candidate_profile: CandidateProfile,
        job_description: StructuredJobDescription,
        shortlist_entry: ShortlistEntry,
        template_type: str = "technical",
        custom_template: Optional[InterviewTemplate] = None
    ) -> InterviewInvitation:
        """
        Generate a personalized interview invitation.
        
        Args:
            candidate_profile: Candidate's profile
            job_description: Job description
            shortlist_entry: Shortlist entry with ranking info
            template_type: Type of template to use
            custom_template: Custom template (overrides template_type)
            
        Returns:
            InterviewInvitation object
        """
        logger.info(f"Generating interview invitation for {candidate_profile.name}")
        
        try:
            # Select template
            template = custom_template or self.default_templates.get(template_type)
            if not template:
                raise InterviewSchedulingError(f"Template '{template_type}' not found")
            
            # Generate proposed dates (next 5 business days)
            proposed_dates = self._generate_proposed_dates()
            
            # Extract key information for personalization
            personalization_data = self._extract_personalization_data(
                candidate_profile, job_description, shortlist_entry
            )
            
            # Generate subject
            subject = template.subject_template.format(
                candidate_name=candidate_profile.name,
                job_title=job_description.title,
                company=self._extract_company_name(job_description),
                **personalization_data
            )
            
            # Generate body
            body = template.body_template.format(
                candidate_name=candidate_profile.name,
                job_title=job_description.title,
                company=self._extract_company_name(job_description),
                interview_type=template.interview_type,
                duration=template.duration_minutes,
                proposed_dates=self._format_proposed_dates(proposed_dates),
                **personalization_data
            )
            
            # Create invitation
            invitation = InterviewInvitation(
                candidate_id=shortlist_entry.candidate_id,
                job_description_id=shortlist_entry.job_description_id,
                subject=subject,
                content=body,
                interview_type=template.interview_type,
                proposed_dates=[date.isoformat() for date in proposed_dates],
                status=InterviewStatus.DRAFT
            )
            
            logger.info(f"Interview invitation generated for {candidate_profile.name}")
            
            return invitation
            
        except Exception as e:
            logger.error(f"Error generating interview invitation: {e}")
            raise InterviewSchedulingError(f"Failed to generate invitation: {e}")
    
    def _extract_personalization_data(
        self,
        candidate_profile: CandidateProfile,
        job_description: StructuredJobDescription,
        shortlist_entry: ShortlistEntry
    ) -> Dict[str, str]:
        """Extract data for personalizing the invitation."""
        data = {}
        
        # Key skills from matched skills
        if hasattr(shortlist_entry, 'matched_skills') and shortlist_entry.matched_skills:
            key_skills = ", ".join(shortlist_entry.matched_skills[:3])
        else:
            # Fallback to candidate's top skills
            all_skills = candidate_profile.skills.get_all_skills()
            key_skills = ", ".join(all_skills[:3]) if all_skills else "your technical background"
        
        data["key_skills"] = key_skills
        
        # Experience highlight
        if candidate_profile.work_experience:
            latest_job = candidate_profile.work_experience[0]
            experience_highlight = f"experience as {latest_job.job_title} at {latest_job.company}"
        else:
            experience_highlight = f"{candidate_profile.total_experience_years} years of professional experience"
        
        data["experience_highlight"] = experience_highlight
        
        # Strengths based on high scores
        strengths = []
        if candidate_profile.skills.technical:
            strengths.append("technical expertise")
        if candidate_profile.total_experience_years >= 5:
            strengths.append("extensive experience")
        if candidate_profile.education:
            strengths.append("strong educational background")
        
        data["strengths"] = " and ".join(strengths) if strengths else "qualifications"
        
        return data
    
    def _extract_company_name(self, job_description: StructuredJobDescription) -> str:
        """Extract company name from job description."""
        if job_description.company_info:
            # Try to extract company name from company info
            lines = job_description.company_info.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['company', 'about us', 'we are']):
                    # Simple extraction - can be enhanced
                    words = line.split()
                    if len(words) > 2:
                        return words[0] if words[0].istitle() else "Our Company"
        
        return "Our Company"  # Default fallback
    
    def _generate_proposed_dates(self, num_dates: int = 3) -> List[datetime]:
        """Generate proposed interview dates (business days only)."""
        dates = []
        current_date = datetime.now() + timedelta(days=1)  # Start from tomorrow
        
        while len(dates) < num_dates:
            # Skip weekends (Monday=0, Sunday=6)
            if current_date.weekday() < 5:  # Monday to Friday
                # Propose times at 10 AM, 2 PM, and 4 PM
                for hour in [10, 14, 16]:
                    if len(dates) < num_dates:
                        interview_time = current_date.replace(hour=hour, minute=0, second=0, microsecond=0)
                        dates.append(interview_time)
            
            current_date += timedelta(days=1)
        
        return dates[:num_dates]
    
    def _format_proposed_dates(self, dates: List[datetime]) -> str:
        """Format proposed dates for email."""
        formatted_dates = []
        for date in dates:
            formatted = date.strftime("%A, %B %d at %I:%M %p")
            formatted_dates.append(formatted)
        
        if len(formatted_dates) == 1:
            return formatted_dates[0]
        elif len(formatted_dates) == 2:
            return f"{formatted_dates[0]} or {formatted_dates[1]}"
        else:
            return ", ".join(formatted_dates[:-1]) + f", or {formatted_dates[-1]}"
    
    async def send_interview_invitation(
        self,
        invitation: InterviewInvitation,
        recipient_email: str
    ) -> bool:
        """
        Send interview invitation via email.
        
        Args:
            invitation: Interview invitation to send
            recipient_email: Recipient's email address
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self._smtp_configured:
            logger.warning("SMTP not configured, cannot send email")
            return False
        
        try:
            logger.info(f"Sending interview invitation to {recipient_email}")
            
            # Create email message
            msg = MIMEMultipart()
            msg['From'] = settings.from_email
            msg['To'] = recipient_email
            msg['Subject'] = invitation.subject
            
            # Add body
            msg.attach(MIMEText(invitation.content, 'plain'))
            
            # Send email
            with smtplib.SMTP(settings.smtp_server, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(msg)
            
            # Update invitation status
            invitation.status = InterviewStatus.SENT
            invitation.sent_at = datetime.now()
            
            logger.info(f"Interview invitation sent successfully to {recipient_email}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending interview invitation: {e}")
            raise EmailSendError(f"Failed to send email: {e}")
    
    async def batch_generate_invitations(
        self,
        shortlist_entries: List[Tuple[ShortlistEntry, CandidateProfile, StructuredJobDescription]],
        template_type: str = "technical"
    ) -> List[InterviewInvitation]:
        """
        Generate multiple interview invitations in batch.
        
        Args:
            shortlist_entries: List of (shortlist_entry, candidate_profile, job_description) tuples
            template_type: Template type to use for all invitations
            
        Returns:
            List of generated InterviewInvitation objects
        """
        logger.info(f"Generating {len(shortlist_entries)} interview invitations")
        
        invitations = []
        
        for shortlist_entry, candidate_profile, job_description in shortlist_entries:
            try:
                invitation = await self.generate_interview_invitation(
                    candidate_profile=candidate_profile,
                    job_description=job_description,
                    shortlist_entry=shortlist_entry,
                    template_type=template_type
                )
                invitations.append(invitation)
                
            except Exception as e:
                logger.error(f"Error generating invitation for candidate {shortlist_entry.candidate_id}: {e}")
                continue
        
        logger.info(f"Generated {len(invitations)} interview invitations successfully")
        
        return invitations
    
    async def schedule_interview_followup(
        self,
        invitation: InterviewInvitation,
        followup_days: int = 3
    ) -> datetime:
        """
        Schedule a follow-up reminder for interview invitation.
        
        Args:
            invitation: Interview invitation
            followup_days: Days after which to follow up
            
        Returns:
            Scheduled follow-up datetime
        """
        followup_time = datetime.now() + timedelta(days=followup_days)
        
        logger.info(f"Follow-up scheduled for invitation {invitation.candidate_id} at {followup_time}")
        
        return followup_time
    
    def get_invitation_statistics(self, invitations: List[InterviewInvitation]) -> Dict:
        """Get statistics about interview invitations."""
        if not invitations:
            return {}
        
        status_counts = {}
        for invitation in invitations:
            status = invitation.status.value if hasattr(invitation.status, 'value') else str(invitation.status)
            status_counts[status] = status_counts.get(status, 0) + 1
        
        response_rate = 0
        if status_counts.get('sent', 0) > 0:
            responded = status_counts.get('responded', 0)
            response_rate = (responded / status_counts['sent']) * 100
        
        return {
            "total_invitations": len(invitations),
            "status_breakdown": status_counts,
            "response_rate": round(response_rate, 2),
            "pending_responses": status_counts.get('sent', 0) - status_counts.get('responded', 0)
        }


# Global interview agent instance
interview_agent = InterviewAgent()