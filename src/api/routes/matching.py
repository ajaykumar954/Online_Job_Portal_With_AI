"""Matching API endpoints."""

import asyncio
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from src.database.database import get_db
from src.database.models import (
    Candidate as CandidateModel, 
    JobDescription as JobDescriptionModel,
    MatchResult as MatchResultModel
)
from src.models.schemas import (
    CandidateProfile, StructuredJobDescription, MatchResult,
    MatchResultsResponse, ShortlistingCriteria, ProcessingStatus
)
from src.agents.matching_agent import matching_agent
from src.agents.cv_processing_agent import cv_processing_agent
route
r = APIRouter(prefix="/matching", tags=["Matching"])


@router.post("/match/{job_id}/{candidate_id}", response_model=MatchResult)
async def match_candidate_to_job(
    job_id: int,
    candidate_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Match a specific candidate to a specific job."""
    try:
        # Get job description
        job_result = await db.execute(
            select(JobDescriptionModel).where(JobDescriptionModel.id == job_id)
        )
        job_description_db = job_result.scalar_one_or_none()
        
        if not job_description_db:
            raise HTTPException(status_code=404, detail="Job description not found")
        
        # Get candidate
        candidate_result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        candidate_db = candidate_result.scalar_one_or_none()
        
        if not candidate_db:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        if candidate_db.processing_status != ProcessingStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="Candidate not fully processed")
        
        # Convert to structured objects
        job_description = StructuredJobDescription(**job_description_db.structured_data)
        candidate_profile = CandidateProfile(**candidate_db.structured_data)
        
        # Perform matching
        match_result = await matching_agent.match_candidate_to_job(candidate_profile, job_description)
        
        # Set IDs
        match_result.candidate_id = candidate_id
        match_result.job_description_id = job_id
        
        # Save match result to database
        db_match = MatchResultModel(
            job_description_id=job_id,
            candidate_id=candidate_id,
            total_score=match_result.total_score,
            skills_score=match_result.score_breakdown.skills_score,
            experience_score=match_result.score_breakdown.experience_score,
            education_score=match_result.score_breakdown.education_score,
            additional_score=match_result.score_breakdown.additional_score,
            score_breakdown=match_result.score_breakdown.dict(),
            explanation=match_result.explanation,
            recommendations=match_result.recommendations,
            matched_skills=match_result.matched_skills,
            missing_skills=match_result.missing_skills
        )
        
        db.add(db_match)
        await db.commit()
        await db.refresh(db_match)
        
        logger.info(f"Match completed: Job {job_id} - Candidate {candidate_id} - Score: {match_result.total_score}")
        
        return match_result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error matching candidate {candidate_id} to job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")


@router.post("/match-job/{job_id}", response_model=MatchResultsResponse)
async def match_job_to_all_candidates(
    job_id: int,
    min_score: float = Query(60.0, description="Minimum match score"),
    limit: int = Query(50, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db)
):
    """Match a job to all available candidates."""
    try:
        # Get job description
        job_result = await db.execute(
            select(JobDescriptionModel).where(JobDescriptionModel.id == job_id)
        )
        job_description_db = job_result.scalar_one_or_none()
        
        if not job_description_db:
            raise HTTPException(status_code=404, detail="Job description not found")
        
        # Get all processed candidates
        candidates_result = await db.execute(
            select(CandidateModel).where(CandidateModel.processing_status == ProcessingStatus.COMPLETED)
        )
        candidates_db = candidates_result.scalars().all()
        
        if not candidates_db:
            raise HTTPException(status_code=404, detail="No processed candidates found")
        
        # Convert to structured objects
        job_description = StructuredJobDescription(**job_description_db.structured_data)
        
        # Perform matching for all candidates
        match_results = []
        
        for candidate_db in candidates_db:
            try:
                candidate_profile = CandidateProfile(**candidate_db.structured_data)
                
                match_result = await matching_agent.match_candidate_to_job(candidate_profile, job_description)
                match_result.candidate_id = candidate_db.id
                match_result.job_description_id = job_id
                
                # Only include results above minimum score
                if match_result.total_score >= min_score:
                    match_results.append(match_result)
                
            except Exception as e:
                logger.warning(f"Error matching candidate {candidate_db.id}: {e}")
                continue
        
        # Sort by score (descending) and limit results
        match_results.sort(key=lambda x: x.total_score, reverse=True)
        match_results = match_results[:limit]
        
        # Calculate statistics
        total_matches = len(match_results)
        average_score = sum(r.total_score for r in match_results) / total_matches if total_matches > 0 else 0
        top_score = match_results[0].total_score if match_results else 0
        
        # Save match results to database
        for match_result in match_results:
            try:
                # Check if match already exists
                existing_result = await db.execute(
                    select(MatchResultModel).where(
                        and_(
                            MatchResultModel.job_description_id == job_id,
                            MatchResultModel.candidate_id == match_result.candidate_id
                        )
                    )
                )
                
                if not existing_result.scalar_one_or_none():
                    db_match = MatchResultModel(
                        job_description_id=job_id,
                        candidate_id=match_result.candidate_id,
                        total_score=match_result.total_score,
                        skills_score=match_result.score_breakdown.skills_score,
                        experience_score=match_result.score_breakdown.experience_score,
                        education_score=match_result.score_breakdown.education_score,
                        additional_score=match_result.score_breakdown.additional_score,
                        score_breakdown=match_result.score_breakdown.dict(),
                        explanation=match_result.explanation,
                        recommendations=match_result.recommendations,
                        matched_skills=match_result.matched_skills,
                        missing_skills=match_result.missing_skills
                    )
                    
                    db.add(db_match)
                    
            except Exception as e:
                logger.warning(f"Error saving match result: {e}")
                continue
        
        await db.commit()
        
        logger.info(f"Job {job_id} matched to {total_matches} candidates (avg score: {average_score:.1f})")
        
        return MatchResultsResponse(
            job_description_id=job_id,
            total_matches=total_matches,
            matches=match_results,
            average_score=round(average_score, 2),
            top_score=round(top_score, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error matching job {job_id} to candidates: {e}")
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")


@router.post("/match-candidate/{candidate_id}", response_model=List[MatchResult])
async def match_candidate_to_all_jobs(
    candidate_id: int,
    min_score: float = Query(60.0, description="Minimum match score"),
    limit: int = Query(20, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db)
):
    """Match a candidate to all available jobs."""
    try:
        # Get candidate
        candidate_result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        candidate_db = candidate_result.scalar_one_or_none()
        
        if not candidate_db:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        if candidate_db.processing_status != ProcessingStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="Candidate not fully processed")
        
        # Get all job descriptions
        jobs_result = await db.execute(select(JobDescriptionModel))
        jobs_db = jobs_result.scalars().all()
        
        if not jobs_db:
            raise HTTPException(status_code=404, detail="No job descriptions found")
        
        # Convert to structured objects
        candidate_profile = CandidateProfile(**candidate_db.structured_data)
        
        # Perform matching for all jobs
        match_results = []
        
        for job_db in jobs_db:
            try:
                job_description = StructuredJobDescription(**job_db.structured_data)
                
                match_result = await matching_agent.match_candidate_to_job(candidate_profile, job_description)
                match_result.candidate_id = candidate_id
                match_result.job_description_id = job_db.id
                
                # Only include results above minimum score
                if match_result.total_score >= min_score:
                    match_results.append(match_result)
                
            except Exception as e:
                logger.warning(f"Error matching to job {job_db.id}: {e}")
                continue
        
        # Sort by score (descending) and limit results
        match_results.sort(key=lambda x: x.total_score, reverse=True)
        match_results = match_results[:limit]
        
        logger.info(f"Candidate {candidate_id} matched to {len(match_results)} jobs")
        
        return match_results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error matching candidate {candidate_id} to jobs: {e}")
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")


@router.get("/results/{job_id}", response_model=MatchResultsResponse)
async def get_job_match_results(
    job_id: int,
    min_score: float = Query(0.0, description="Minimum match score filter"),
    limit: int = Query(50, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db)
):
    """Get existing match results for a job."""
    try:
        # Get match results from database
        query = select(MatchResultModel).where(MatchResultModel.job_description_id == job_id)
        
        if min_score > 0:
            query = query.where(MatchResultModel.total_score >= min_score)
        
        query = query.order_by(MatchResultModel.total_score.desc()).limit(limit)
        
        result = await db.execute(query)
        match_results_db = result.scalars().all()
        
        if not match_results_db:
            raise HTTPException(status_code=404, detail="No match results found for this job")
        
        # Convert to MatchResult objects
        match_results = []
        for match_db in match_results_db:
            match_result = MatchResult(
                candidate_id=match_db.candidate_id,
                job_description_id=match_db.job_description_id,
                total_score=match_db.total_score,
                score_breakdown=match_db.score_breakdown,
                explanation=match_db.explanation,
                recommendations=match_db.recommendations or [],
                matched_skills=match_db.matched_skills or [],
                missing_skills=match_db.missing_skills or [],
                created_at=match_db.created_at
            )
            match_results.append(match_result)
        
        # Calculate statistics
        total_matches = len(match_results)
        average_score = sum(r.total_score for r in match_results) / total_matches
        top_score = match_results[0].total_score if match_results else 0
        
        return MatchResultsResponse(
            job_description_id=job_id,
            total_matches=total_matches,
            matches=match_results,
            average_score=round(average_score, 2),
            top_score=round(top_score, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving match results for job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve match results")


@router.delete("/results/{job_id}")
async def delete_job_match_results(
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete all match results for a job."""
    try:
        # Delete match results
        result = await db.execute(
            select(MatchResultModel).where(MatchResultModel.job_description_id == job_id)
        )
        match_results = result.scalars().all()
        
        if not match_results:
            raise HTTPException(status_code=404, detail="No match results found for this job")
        
        for match_result in match_results:
            await db.delete(match_result)
        
        await db.commit()
        
        logger.info(f"Deleted {len(match_results)} match results for job {job_id}")
        
        return {"message": f"Deleted {len(match_results)} match results"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting match results for job {job_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Failed to delete match results")


@router.post("/batch-match", response_model=Dict[str, Any])
async def batch_match_all(
    background_tasks: BackgroundTasks,
    min_score: float = Query(60.0, description="Minimum match score"),
    db: AsyncSession = Depends(get_db)
):
    """Start batch matching of all candidates to all jobs."""
    try:
        # Get counts
        jobs_result = await db.execute(select(JobDescriptionModel))
        jobs_count = len(jobs_result.scalars().all())
        
        candidates_result = await db.execute(
            select(CandidateModel).where(CandidateModel.processing_status == ProcessingStatus.COMPLETED)
        )
        candidates_count = len(candidates_result.scalars().all())
        
        if jobs_count == 0:
            raise HTTPException(status_code=400, detail="No job descriptions available")
        
        if candidates_count == 0:
            raise HTTPException(status_code=400, detail="No processed candidates available")
        
        # Start background task
        background_tasks.add_task(
            _batch_match_background,
            min_score=min_score
        )
        
        logger.info(f"Started batch matching: {candidates_count} candidates × {jobs_count} jobs")
        
        return {
            "message": "Batch matching started",
            "total_jobs": jobs_count,
            "total_candidates": candidates_count,
            "estimated_matches": jobs_count * candidates_count,
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting batch matching: {e}")
        raise HTTPException(status_code=500, detail="Failed to start batch matching")


async def _batch_match_background(min_score: float = 60.0):
    """Background task for batch matching."""
    try:
        from src.database.database import db_manager
        
        async with db_manager.get_session() as db:
            # Get all jobs and candidates
            jobs_result = await db.execute(select(JobDescriptionModel))
            jobs_db = jobs_result.scalars().all()
            
            candidates_result = await db.execute(
                select(CandidateModel).where(CandidateModel.processing_status == ProcessingStatus.COMPLETED)
            )
            candidates_db = candidates_result.scalars().all()
            
            total_matches = 0
            
            for job_db in jobs_db:
                try:
                    job_description = StructuredJobDescription(**job_db.structured_data)
                    
                    for candidate_db in candidates_db:
                        try:
                            # Check if match already exists
                            existing_result = await db.execute(
                                select(MatchResultModel).where(
                                    and_(
                                        MatchResultModel.job_description_id == job_db.id,
                                        MatchResultModel.candidate_id == candidate_db.id
                                    )
                                )
                            )
                            
                            if existing_result.scalar_one_or_none():
                                continue  # Skip existing matches
                            
                            candidate_profile = CandidateProfile(**candidate_db.structured_data)
                            
                            match_result = await matching_agent.match_candidate_to_job(
                                candidate_profile, job_description
                            )
                            
                            # Only save results above minimum score
                            if match_result.total_score >= min_score:
                                db_match = MatchResultModel(
                                    job_description_id=job_db.id,
                                    candidate_id=candidate_db.id,
                                    total_score=match_result.total_score,
                                    skills_score=match_result.score_breakdown.skills_score,
                                    experience_score=match_result.score_breakdown.experience_score,
                                    education_score=match_result.score_breakdown.education_score,
                                    additional_score=match_result.score_breakdown.additional_score,
                                    score_breakdown=match_result.score_breakdown.dict(),
                                    explanation=match_result.explanation,
                                    recommendations=match_result.recommendations,
                                    matched_skills=match_result.matched_skills,
                                    missing_skills=match_result.missing_skills
                                )
                                
                                db.add(db_match)
                                total_matches += 1
                            
                        except Exception as e:
                            logger.warning(f"Error matching candidate {candidate_db.id} to job {job_db.id}: {e}")
                            continue
                    
                    # Commit after each job to avoid large transactions
                    await db.commit()
                    
                except Exception as e:
                    logger.error(f"Error processing job {job_db.id}: {e}")
                    continue
            
            logger.info(f"Batch matching completed: {total_matches} matches created")
            
    except Exception as e:
        logger.error(f"Error in batch matching background task: {e}")