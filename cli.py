#!/usr/bin/env python3
"""Command Line Interface for AI Recruitment System."""

import asyncio
import argparse
import sys
from pathlib import Path
from typing import List, Optional

from loguru import logger
from src.agents.orchestrator import recruitment_orchestrator, RecruitmentWorkflowConfig
from src.models.schemas import ShortlistingCriteria
from src.database.database import init_database


async def run_recruitment_workflow(
    cv_directory: Optional[str] = None,
    job_descriptions_file: Optional[str] = None,
    job_description_text: Optional[str] = None,
    matching_threshold: float = 70.0,
    max_candidates: int = 10,
    send_emails: bool = False
):
    """Run the complete recruitment workflow."""
    
    # Initialize database
    await init_database()
    
    # Prepare job descriptions
    job_descriptions = []
    
    if job_description_text:
        job_descriptions.append(job_description_text)
    elif job_descriptions_file:
        job_file = Path(job_descriptions_file)
        if job_file.exists():
            job_descriptions.append(job_file.read_text())
        else:
            logger.error(f"Job descriptions file not found: {job_descriptions_file}")
            return
    else:
        logger.error("No job description provided. Use --job-text or --job-file")
        return
    
    # Prepare CV directory
    cv_dir = None
    if cv_directory:
        cv_dir = Path(cv_directory)
        if not cv_dir.exists():
            logger.error(f"CV directory not found: {cv_directory}")
            return
    
    # Configure workflow
    config = RecruitmentWorkflowConfig(
        cv_directory=cv_dir,
        job_descriptions=job_descriptions,
        matching_threshold=matching_threshold,
        shortlisting_criteria=ShortlistingCriteria(
            min_score=matching_threshold,
            max_candidates=max_candidates
        ),
        send_interview_invitations=send_emails,
        max_concurrent_processing=5
    )
    
    logger.info("Starting AI Recruitment System workflow...")
    
    # Run workflow
    final_state = await recruitment_orchestrator.run_complete_workflow(config)
    
    # Print results
    print("\n" + "="*60)
    print("RECRUITMENT WORKFLOW RESULTS")
    print("="*60)
    
    print(f"Status: {final_state.stage.value.upper()}")
    print(f"Progress: {final_state.progress:.1%}")
    
    print(f"\nStatistics:")
    print(f"  CVs Processed: {final_state.processed_cvs}/{final_state.total_cvs}")
    print(f"  Jobs Processed: {final_state.processed_jobs}/{final_state.total_jobs}")
    print(f"  Matches Created: {final_state.matches_created}")
    print(f"  Shortlists Created: {final_state.shortlists_created}")
    print(f"  Invitations Sent: {final_state.invitations_sent}")
    
    if final_state.errors:
        print(f"\nErrors ({len(final_state.errors)}):")
        for error in final_state.errors[:5]:  # Show first 5 errors
            print(f"  - {error}")
        if len(final_state.errors) > 5:
            print(f"  ... and {len(final_state.errors) - 5} more errors")
    
    print("\n" + "="*60)
    
    if final_state.stage.value == "completed":
        print("✅ Workflow completed successfully!")
        print("\nNext steps:")
        print("1. Review the match results in the database")
        print("2. Check shortlisted candidates")
        print("3. Follow up on interview invitations")
        if not send_emails:
            print("4. Consider running with --send-emails to automatically send invitations")
    else:
        print("❌ Workflow failed. Check the errors above.")
        return 1
    
    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AI Recruitment System - Automated candidate matching and shortlisting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process CVs from a directory with a job description file
  python cli.py --cv-dir ./cvs --job-file job.txt
  
  # Process with inline job description
  python cli.py --cv-dir ./cvs --job-text "Software Engineer position..."
  
  # Adjust matching threshold and candidate limit
  python cli.py --cv-dir ./cvs --job-file job.txt --threshold 80 --max-candidates 5
  
  # Send interview invitations automatically
  python cli.py --cv-dir ./cvs --job-file job.txt --send-emails
        """
    )
    
    parser.add_argument(
        "--cv-dir",
        type=str,
        help="Directory containing CV files (PDF format)"
    )
    
    parser.add_argument(
        "--job-file",
        type=str,
        help="File containing job description text"
    )
    
    parser.add_argument(
        "--job-text",
        type=str,
        help="Job description text (inline)"
    )
    
    parser.add_argument(
        "--threshold",
        type=float,
        default=70.0,
        help="Minimum matching score threshold (0-100, default: 70)"
    )
    
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=10,
        help="Maximum candidates to shortlist (default: 10)"
    )
    
    parser.add_argument(
        "--send-emails",
        action="store_true",
        help="Send interview invitations via email (requires SMTP configuration)"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        logger.remove()
        logger.add(sys.stderr, level="DEBUG")
    else:
        logger.remove()
        logger.add(sys.stderr, level="INFO")
    
    # Validate arguments
    if not args.job_file and not args.job_text:
        parser.error("Either --job-file or --job-text must be provided")
    
    if args.threshold < 0 or args.threshold > 100:
        parser.error("Threshold must be between 0 and 100")
    
    if args.max_candidates < 1:
        parser.error("Max candidates must be at least 1")
    
    # Run workflow
    try:
        exit_code = asyncio.run(run_recruitment_workflow(
            cv_directory=args.cv_dir,
            job_descriptions_file=args.job_file,
            job_description_text=args.job_text,
            matching_threshold=args.threshold,
            max_candidates=args.max_candidates,
            send_emails=args.send_emails
        ))
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        logger.info("Workflow interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()