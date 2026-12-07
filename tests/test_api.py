import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from src.api.app import app
from src.database.database import init_database, close_database


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_test_db():
    """Ensure database tables exist for tests and clean up connections after."""
    await init_database()
    yield
    await close_database()


@pytest.mark.asyncio
async def test_root_endpoint():
    """Verify GET / returns welcome payload."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "running"
        assert "Welcome to RecruitIQ" in data["message"]


@pytest.mark.asyncio
async def test_root_serves_frontend_html_for_browser():
    """Verify GET / serves built React UI when browser sends Accept: text/html."""
    from pathlib import Path
    from src.database.database import _normalize_db_url

    assert _normalize_db_url("postgres://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"
    assert _normalize_db_url("postgresql://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"
    assert _normalize_db_url("sqlite+aiosqlite:///./recruitment.db") == "sqlite+aiosqlite:///./recruitment.db"

    dist_index = Path(__file__).resolve().parent.parent / "frontend" / "dist" / "index.html"
    if dist_index.exists():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            res = await ac.get("/", headers={"Accept": "text/html"})
            assert res.status_code == 200
            assert "text/html" in res.headers.get("content-type", "")
            assert '<div id="root">' in res.text


@pytest.mark.asyncio
async def test_health_check_endpoint():
    """Verify GET /health returns database connection health."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"


@pytest.mark.asyncio
async def test_job_crud_flow():
    """Verify Job creation, retrieval, update, and deletion."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create Job
        job_payload = {
            "title": "Senior Python Architect",
            "description": "Looking for Python, FastAPI, Docker, and Microservices expertise. 5+ years experience required.",
        }
        create_res = await ac.post("/job-descriptions/", json=job_payload)
        assert create_res.status_code == 201
        job_data = create_res.json()
        job_id = job_data["id"]
        assert job_id is not None
        assert job_data["title"] == "Senior Python Architect"

        # 2. Retrieve Job
        get_res = await ac.get(f"/job-descriptions/{job_id}")
        assert get_res.status_code == 200
        assert get_res.json()["id"] == job_id

        # 3. Update Job
        update_payload = {"title": "Lead Python Architect"}
        update_res = await ac.put(f"/job-descriptions/{job_id}", json=update_payload)
        assert update_res.status_code == 200
        assert update_res.json()["title"] == "Lead Python Architect"

        # 4. Delete Job
        delete_res = await ac.delete(f"/job-descriptions/{job_id}")
        assert delete_res.status_code == 200

        # Verify 404
        assert (await ac.get(f"/job-descriptions/{job_id}")).status_code == 404


@pytest.mark.asyncio
async def test_end_to_end_matching_shortlisting_interview_flow():
    """Verify full end-to-end recruiter workflow."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Seed demo job and candidate
        seed_res = await ac.post("/job-descriptions/seed-demo")
        assert seed_res.status_code == 201
        seed_data = seed_res.json()
        job_id = seed_data["job"]["id"]
        cand_id = seed_data["candidate"]["id"]

        # 2. Run AI matching
        match_res = await ac.post(f"/matching/match-job/{job_id}")
        assert match_res.status_code == 200
        matches = match_res.json()
        assert matches["total_matches"] >= 1
        top_match = matches["results"][0]
        assert 0.0 <= top_match["total_score"] <= 100.0
        assert len(top_match["matched_skills"]) > 0

        # 3. Generate Shortlist
        shortlist_res = await ac.post(f"/shortlisting/{job_id}")
        assert shortlist_res.status_code == 201
        shortlist_entries = shortlist_res.json()
        assert len(shortlist_entries) >= 1
        assert shortlist_entries[0]["status"] in ["SHORTLISTED", "REVIEW"]

        # 4. Generate Interview Invitation
        invitation_payload = {
            "candidate_id": cand_id,
            "job_description_id": job_id,
            "interview_type": "technical",
            "custom_notes": "Focus on high-concurrency FastAPI applications."
        }
        interview_res = await ac.post("/interviews/generate", json=invitation_payload)
        assert interview_res.status_code == 201
        interview = interview_res.json()
        assert interview["id"] is not None
        assert interview["status"] == "DRAFT"
        assert "Technical Interview Invitation" in interview["subject"]

        # 5. Check Dashboard Stats
        stats_res = await ac.get("/dashboard/stats")
        assert stats_res.status_code == 200
        stats = stats_res.json()
        assert stats["total_jobs"] >= 1
        assert stats["total_candidates"] >= 1
        assert stats["total_matches"] >= 1
