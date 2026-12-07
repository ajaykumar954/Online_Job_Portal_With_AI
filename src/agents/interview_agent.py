import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional, Tuple
from loguru import logger
from config import settings
from src.models.schemas import InterviewType, InterviewStatus


class InterviewAgent:
    """Agent responsible for drafting, generating, and optionally dispatching interview invitations."""

    def generate_invitation_content(
        self,
        candidate_name: str,
        job_title: str,
        interview_type: InterviewType,
        scheduled_at: Optional[datetime] = None,
        custom_notes: Optional[str] = None,
    ) -> Tuple[str, str]:
        """
        Generate tailored professional interview subject and email body.
        Supports technical, behavioral, and final round templates.
        """
        date_str = (
            scheduled_at.strftime("%A, %B %d, %Y at %I:%M %p UTC")
            if scheduled_at
            else "[Date & Time to be scheduled]"
        )

        name = candidate_name or "Candidate"

        if interview_type == InterviewType.TECHNICAL:
            subject = f"Technical Interview Invitation: {job_title} at RecruitIQ"
            body = f"""Dear {name},

Thank you for your application for the {job_title} position. We were impressed by your background and technical qualifications.

We would like to invite you to a Technical Interview round to discuss your hands-on experience, system architecture approach, and problem-solving skills.

Interview Details:
- Position: {job_title}
- Round: Technical Assessment & Deep-Dive
- Scheduled Time: {date_str}
- Format: Video Conference (link will be sent prior to the call)
- Duration: Approximately 45-60 minutes

{f'Additional Notes from Recruiter:\n{custom_notes}\n' if custom_notes else ''}
Please let us know if this time works for you or if you need to reschedule.

Best regards,
Talent Acquisition Team
RecruitIQ — Smarter Hiring. Better Talent.
"""

        elif interview_type == InterviewType.BEHAVIORAL:
            subject = f"Behavioral & Culture Interview: {job_title} at RecruitIQ"
            body = f"""Dear {name},

We are pleased to invite you to the next stage of our interview process for the {job_title} role.

In this Behavioral Interview, we will explore your collaborative experiences, teamwork, past projects, and how your values align with our engineering culture.

Interview Details:
- Position: {job_title}
- Round: Behavioral & Culture Alignment
- Scheduled Time: {date_str}
- Format: Video Conference
- Duration: Approximately 30-45 minutes

{f'Additional Notes from Recruiter:\n{custom_notes}\n' if custom_notes else ''}
We look forward to speaking with you!

Best regards,
Talent Acquisition Team
RecruitIQ
"""

        else:  # FINAL
            subject = f"Final Executive Interview: {job_title} at RecruitIQ"
            body = f"""Dear {name},

Congratulations on reaching the final round of our recruitment process for the {job_title} position!

This conversation will be with leadership to discuss strategic vision, career goals, offer expectations, and final team fit.

Interview Details:
- Position: {job_title}
- Round: Final Leadership Review
- Scheduled Time: {date_str}
- Format: Video Conference
- Duration: 45 minutes

{f'Additional Notes from Recruiter:\n{custom_notes}\n' if custom_notes else ''}
Congratulations once again on your progress through our selection process.

Best regards,
Head of Talent Acquisition
RecruitIQ
"""

        return subject, body

    def send_email(self, recipient_email: str, subject: str, body: str) -> Dict[str, Any]:
        """
        Dispatch email using SMTP if enabled, otherwise return simulated delivery state.
        Never crashes if SMTP is disabled or connection fails.
        """
        if not settings.SMTP_ENABLED or not settings.SMTP_HOST:
            logger.info(
                f"SMTP is disabled in configuration. Invitation to '{recipient_email}' recorded as DRAFT."
            )
            return {
                "success": False,
                "sent": False,
                "message": "SMTP is disabled or not configured. Invitation saved as DRAFT in system.",
            }

        try:
            msg = MIMEMultipart()
            msg["From"] = settings.SMTP_FROM or "recruitment@recruitiq.local"
            msg["To"] = recipient_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain", "utf-8"))

            logger.info(f"Connecting to SMTP server {settings.SMTP_HOST}:{settings.SMTP_PORT}...")
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
            server.starttls()
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
            server.quit()

            logger.info(f"Successfully dispatched interview invitation email to {recipient_email}")
            return {
                "success": True,
                "sent": True,
                "message": f"Invitation email sent successfully to {recipient_email}.",
            }

        except Exception as e:
            logger.error(f"Failed to send email to {recipient_email}: {e}")
            return {
                "success": False,
                "sent": False,
                "message": f"SMTP delivery failed: {str(e)}. Invitation recorded as DRAFT.",
            }

    async def generate_interview_invitation(
        self,
        candidate_profile: Any,
        job_description: Any,
        shortlist_entry: Any,
        interview_type: InterviewType = InterviewType.TECHNICAL,
    ):
        """Async compatibility method returning an invitation with content and proposed dates."""
        name = getattr(candidate_profile, "name", "Candidate") or "Candidate"
        title = getattr(job_description, "title", "Position") or "Position"
        subject, body = self.generate_invitation_content(
            candidate_name=name,
            job_title=title,
            interview_type=interview_type,
        )

        class InvitationResult:
            def __init__(self, subject: str, content: str, proposed_dates: list):
                self.subject = subject
                self.content = content
                self.body = content
                self.proposed_dates = proposed_dates

        import datetime
        now = datetime.datetime.now()
        dates = [
            (now + datetime.timedelta(days=i)).strftime("%Y-%m-%d 10:00 AM")
            for i in range(1, 4)
        ]
        return InvitationResult(subject=subject, content=body, proposed_dates=dates)


interview_agent = InterviewAgent()
