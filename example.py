#!/usr/bin/env python3
"""
Example script demonstrating the AI Recruitment System.

This script shows how to use the system programmatically to:
1. Process a job description
2. Process candidate CVs
3. Match candidates to the job
4. Create a shortlist
5. Generate interview invitations
"""

import asyncio
import tempfile
from pathlib import Path

from loguru import logger

# Sample data
SAMPLE_JOB_DESCRIPTION = """
Senior Software Engineer - Full Stack

We are seeking an experienced Senior Software Engineer to join our growing engineering team. 
You will be responsible for designing, developing, and maintaining scalable web applications.

Key Responsibilities:
- Design and develop full-stack web applications using modern technologies
- Collaborate with cross-functional teams to deliver high-quality software
- Mentor junior developers and contribute to technical decisions
- Participate in code reviews and maintain coding standards
- Work with cloud infrastructure and DevOps practices

Requirements:
- Bachelor's degree in Computer Science or related field
- 5+ years of professional software development experience
- Strong proficiency in Python and JavaScript
- Experience with React, Node.js, and modern web frameworks
- Knowledge of databases (PostgreSQL, MongoDB)
- Experience with cloud platforms (AWS, Azure, or GCP)
- Familiarity with Docker and containerization
- Strong problem-solving and communication skills

Preferred Qualifications:
- Experience with microservices architecture
- Knowledge of DevOps practices and CI/CD pipelines
- Experience with machine learning or data science
- Contributions to open-source projects

Location: San Francisco, CA (Remote work available)
Employment Type: Full-time
Salary Range: $120,000 - $160,000
"""

SAMPLE_CV_1 = """
John Smith
Senior Software Developer

Contact Information:
Email: john.smith@email.com
Phone: +1-555-123-4567
LinkedIn: linkedin.com/in/johnsmith
Location: San Francisco, CA

Professional Summary:
Experienced full-stack developer with 6 years of experience building scalable web applications. 
Passionate about clean code, modern technologies, and mentoring junior developers.

Work Experience:

Senior Software Developer | Tech Innovations Inc. | 2021 - Present
- Lead development of microservices architecture serving 1M+ users
- Built React-based dashboard reducing customer support tickets by 40%
- Mentored 3 junior developers and established code review processes
- Technologies: Python, React, Node.js, PostgreSQL, AWS, Docker

Software Developer | StartupXYZ | 2019 - 2021
- Developed REST APIs using Django and Flask frameworks
- Implemented CI/CD pipelines reducing deployment time by 60%
- Collaborated with product team to deliver features on tight deadlines
- Technologies: Python, Django, MySQL, Jenkins, Git

Junior Developer | WebSolutions Co. | 2018 - 2019
- Built responsive web applications using HTML, CSS, and JavaScript
- Participated in agile development processes and daily standups
- Fixed bugs and implemented small features under senior guidance
- Technologies: JavaScript, jQuery, PHP, MySQL

Education:
Bachelor of Science in Computer Science
University of California, Berkeley | 2018
GPA: 3.7/4.0

Skills:
Technical: Python, JavaScript, React, Node.js, Django, Flask, PostgreSQL, MongoDB, AWS, Docker, Git
Soft Skills: Leadership, Problem Solving, Communication, Mentoring, Team Collaboration

Certifications:
- AWS Certified Solutions Architect (2022)
- Certified Scrum Master (2021)
"""

SAMPLE_CV_2 = """
Sarah Johnson
Frontend Developer

Contact:
Email: sarah.johnson@email.com
Phone: +1-555-987-6543
GitHub: github.com/sarahjohnson
Location: Remote (Based in Austin, TX)

About Me:
Creative frontend developer with 4 years of experience creating beautiful and functional user interfaces. 
Specialized in React ecosystem and modern JavaScript frameworks.

Experience:

Frontend Developer | Digital Agency Pro | 2020 - Present
- Developed responsive web applications for 20+ clients
- Implemented modern React applications with Redux state management
- Collaborated with designers to create pixel-perfect UI implementations
- Improved website performance by 50% through optimization techniques
- Stack: React, TypeScript, Redux, Styled Components, Webpack

UI Developer | Creative Studios | 2019 - 2020
- Built interactive websites using vanilla JavaScript and CSS
- Worked closely with UX team to implement design systems
- Maintained and updated existing client websites
- Technologies: HTML5, CSS3, JavaScript, jQuery, Bootstrap

Junior Web Developer | Local Marketing Firm | 2018 - 2019
- Created landing pages and marketing websites
- Learned modern development practices and version control
- Assisted senior developers with larger projects
- Tools: HTML, CSS, JavaScript, WordPress, Git

Education:
Bachelor of Arts in Graphic Design
University of Texas at Austin | 2018
Minor in Computer Science

Technical Skills:
Frontend: React, Vue.js, TypeScript, JavaScript, HTML5, CSS3, SASS
Tools: Webpack, Babel, npm, Git, Figma, Adobe Creative Suite
Basic Backend: Node.js, Express, MongoDB

Projects:
- E-commerce Platform: React-based shopping site with payment integration
- Portfolio Website: Personal portfolio showcasing design and development skills
- Open Source Contributions: Contributor to several React component libraries
"""


async def demonstrate_recruitment_system():
    """Demonstrate the complete recruitment workflow."""
    
    logger.info("🚀 Starting AI Recruitment System Demonstration")
    
    try:
        # Import agents
        from src.agents.job_description_agent import job_description_agent
        from src.agents.cv_processing_agent import cv_processing_agent
        from src.agents.matching_agent import matching_agent
        from src.agents.shortlisting_agent import shortlisting_agent
        from src.agents.interview_agent import interview_agent
        from src.database.database import init_database
        
        # Initialize database
        logger.info("📊 Initializing database...")
        await init_database()
        
        # Step 1: Process Job Description
        logger.info("📋 Processing job description...")
        structured_job = await job_description_agent.analyze_job_description(SAMPLE_JOB_DESCRIPTION)
        
        print(f"\n✅ Job Analysis Complete:")
        print(f"   Title: {structured_job.title}")
        print(f"   Experience Level: {structured_job.requirements.experience_level}")
        print(f"   Required Skills: {len(structured_job.requirements.required_skills.get_all_skills())} skills identified")
        print(f"   Location: {structured_job.location}")
        print(f"   Remote Work: {'Yes' if structured_job.remote_work else 'No'}")
        
        # Step 2: Process CVs
        logger.info("📄 Processing candidate CVs...")
        
        # Create temporary CV files
        cv_results = []
        sample_cvs = [SAMPLE_CV_1, SAMPLE_CV_2]
        
        for i, cv_text in enumerate(sample_cvs, 1):
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp_file:
                tmp_file.write(cv_text)
                tmp_path = Path(tmp_file.name)
            
            try:
                # Mock PDF processing to use our text
                from unittest.mock import patch
                from src.utils.pdf_processor import ExtractionResult, ExtractionMethod
                
                with patch('src.utils.pdf_processor.pdf_processor.process_pdf') as mock_pdf:
                    mock_pdf.return_value = ExtractionResult(
                        text=cv_text,
                        method_used=ExtractionMethod.HYBRID,
                        page_count=1,
                        success=True,
                        confidence_score=0.9
                    )
                    
                    result = await cv_processing_agent.process_cv(tmp_path)
                    cv_results.append(result)
                    
                    if result.success:
                        candidate = result.candidate_profile
                        print(f"\n✅ CV {i} Processed:")
                        print(f"   Name: {candidate.name}")
                        print(f"   Email: {candidate.contact_info.email}")
                        print(f"   Experience: {candidate.total_experience_years} years")
                        print(f"   Skills: {len(candidate.skills.get_all_skills())} skills identified")
                    else:
                        print(f"\n❌ CV {i} Processing Failed: {result.error_message}")
            
            finally:
                tmp_path.unlink()  # Clean up temporary file
        
        # Step 3: Match Candidates to Job
        logger.info("🎯 Matching candidates to job...")
        
        match_results = []
        successful_candidates = [r.candidate_profile for r in cv_results if r.success]
        
        for i, candidate in enumerate(successful_candidates, 1):
            match_result = await matching_agent.match_candidate_to_job(candidate, structured_job)
            match_results.append(match_result)
            
            print(f"\n🎯 Match Result {i}:")
            print(f"   Candidate: {candidate.name}")
            print(f"   Overall Score: {match_result.total_score:.1f}%")
            print(f"   Skills Score: {match_result.score_breakdown.skills_score:.1f}%")
            print(f"   Experience Score: {match_result.score_breakdown.experience_score:.1f}%")
            print(f"   Matched Skills: {', '.join(match_result.matched_skills[:5])}")
            if match_result.missing_skills:
                print(f"   Missing Skills: {', '.join(match_result.missing_skills[:3])}")
        
        # Step 4: Create Shortlist
        logger.info("📝 Creating shortlist...")
        
        from src.models.schemas import ShortlistingCriteria
        criteria = ShortlistingCriteria(min_score=70.0, max_candidates=5)
        
        shortlist_result = await shortlisting_agent.create_shortlist(
            match_results, structured_job, criteria
        )
        
        if shortlist_result.success:
            print(f"\n📝 Shortlist Created:")
            print(f"   Total Candidates Evaluated: {shortlist_result.total_candidates}")
            print(f"   Shortlisted Candidates: {len(shortlist_result.shortlist)}")
            
            for entry in shortlist_result.shortlist:
                candidate_name = next(
                    (c.name for c in successful_candidates if c.name), 
                    f"Candidate {entry.candidate_id}"
                )
                print(f"   #{entry.rank}: {candidate_name} (Score: {entry.match_score:.1f}%)")
        
        # Step 5: Generate Interview Invitations
        logger.info("📧 Generating interview invitations...")
        
        if shortlist_result.success and shortlist_result.shortlist:
            # Generate invitation for top candidate
            top_entry = shortlist_result.shortlist[0]
            top_candidate = successful_candidates[0]  # Simplified mapping
            
            invitation = await interview_agent.generate_interview_invitation(
                candidate_profile=top_candidate,
                job_description=structured_job,
                shortlist_entry=top_entry,
                template_type="technical"
            )
            
            print(f"\n📧 Interview Invitation Generated:")
            print(f"   Recipient: {top_candidate.name}")
            print(f"   Subject: {invitation.subject}")
            print(f"   Interview Type: {invitation.interview_type}")
            print(f"   Proposed Dates: {len(invitation.proposed_dates)} time slots")
            print(f"\n   Email Preview:")
            print("   " + "="*50)
            print("   " + invitation.content[:200] + "...")
            print("   " + "="*50)
        
        # Summary
        print(f"\n🎉 Demonstration Complete!")
        print(f"\n📊 Summary:")
        print(f"   ✅ Job description processed successfully")
        print(f"   ✅ {len([r for r in cv_results if r.success])}/{len(cv_results)} CVs processed successfully")
        print(f"   ✅ {len(match_results)} candidate matches generated")
        print(f"   ✅ Shortlist created with {len(shortlist_result.shortlist) if shortlist_result.success else 0} candidates")
        print(f"   ✅ Interview invitation generated")
        
        print(f"\n💡 Next Steps:")
        print(f"   1. Try the CLI: python cli.py --help")
        print(f"   2. Start the web server: python main.py")
        print(f"   3. Process your own CVs and job descriptions")
        print(f"   4. Configure email settings to send real invitations")
        
    except Exception as e:
        logger.error(f"❌ Demonstration failed: {e}")
        print(f"\n❌ Error: {e}")
        print(f"\n🔧 Troubleshooting:")
        print(f"   1. Ensure all dependencies are installed: pip install -r requirements.txt")
        print(f"   2. Download spaCy model: python -m spacy download en_core_web_sm")
        print(f"   3. Check the logs for detailed error information")


if __name__ == "__main__":
    print("🤖 AI Recruitment System - Interactive Demonstration")
    print("="*60)
    
    asyncio.run(demonstrate_recruitment_system())