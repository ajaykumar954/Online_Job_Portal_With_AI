import io
import uuid
import docx
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.api.app import app
from src.database.database import close_database, init_database


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_portal_db():
    await init_database()
    yield
    await close_database()


def _make_docx_bytes(text: str) -> bytes:
    document = docx.Document()
    for line in text.split("\n"):
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_two_sided_portal_end_to_end_workflow():
    """
    End-to-end verification of Candidate & Recruiter registration, login,
    role separation, resume snapshot immutability, AI matching, application
    tracking, recruiter ownership isolation, shortlisting, interviews, and notifications.
    """
    suffix = uuid.uuid4().hex[:8]
    cand_email = f"seeker_{suffix}@example.com"
    rec1_email = f"recruiter1_{suffix}@techcorp.com"
    rec2_email = f"recruiter2_{suffix}@othercorp.com"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Register Job Seeker & Recruiters
        r_cand = await ac.post(
            "/auth/candidate/register",
            json={
                "full_name": "Priya Sharma",
                "email": cand_email,
                "password": "Password123!",
                "location": "Bangalore",
                "preferred_role": "Python Backend Developer",
            },
        )
        assert r_cand.status_code == 201, r_cand.text
        cand_token = r_cand.json()["access_token"]
        cand_headers = {"Authorization": f"Bearer {cand_token}"}

        r_rec1 = await ac.post(
            "/auth/recruiter/register",
            json={
                "full_name": "Arjun Mehta",
                "email": rec1_email,
                "password": "Password123!",
                "company_name": f"CloudScale {suffix}",
                "company_industry": "Cloud SaaS",
                "company_website": "https://cloudscale.example.com",
                "company_location": "Bangalore",
            },
        )
        assert r_rec1.status_code == 201, r_rec1.text
        rec1_headers = {"Authorization": f"Bearer {r_rec1.json()['access_token']}"}

        r_rec2 = await ac.post(
            "/auth/recruiter/register",
            json={
                "full_name": "Neha Kapoor",
                "email": rec2_email,
                "password": "Password123!",
                "company_name": f"OtherFirm {suffix}",
            },
        )
        assert r_rec2.status_code == 201
        rec2_headers = {"Authorization": f"Bearer {r_rec2.json()['access_token']}"}

        # 2. Verify cross-role login and route guards
        wrong_login = await ac.post(
            "/auth/recruiter/login",
            json={"email": cand_email, "password": "Password123!"},
        )
        assert wrong_login.status_code == 403

        wrong_route = await ac.get("/recruiter/dashboard", headers=cand_headers)
        assert wrong_route.status_code == 403

        wrong_route_2 = await ac.get("/candidate/dashboard", headers=rec1_headers)
        assert wrong_route_2.status_code == 403

        # 3. Recruiter 1 & Recruiter 2 create job postings
        j1_res = await ac.post(
            "/recruiter/jobs",
            headers=rec1_headers,
            json={
                "title": f"Python FastAPI Engineer {suffix}",
                "description": "Looking for a Python developer skilled in FastAPI, SQL, Docker, and AWS. 2+ years experience.",
                "location": "Bangalore",
                "salary_range": "$90,000 - $120,000",
                "employment_type": "Full-time",
                "work_mode": "Remote",
                "experience_level": "MID",
            },
        )
        assert j1_res.status_code == 201, j1_res.text
        job1_id = j1_res.json()["id"]

        j2_res = await ac.post(
            "/recruiter/jobs",
            headers=rec2_headers,
            json={
                "title": f"Rust Systems Lead {suffix}",
                "description": "Senior Rust and C++ systems programmer with Kubernetes.",
                "location": "Pune",
                "work_mode": "On-site",
                "experience_level": "SENIOR",
            },
        )
        assert j2_res.status_code == 201
        job2_id = j2_res.json()["id"]

        # 4. Candidate uploads a DOCX resume + edits extracted info + completes profile
        bad_file = await ac.post(
            "/candidate/resumes",
            headers=cand_headers,
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        assert bad_file.status_code == 400

        docx_bytes = _make_docx_bytes(
            "Priya Sharma\n"
            f"Email: {cand_email}\n"
            "Phone: +91 9876543210\n\n"
            "Skills:\nPython, FastAPI, SQL, React, Docker\n\n"
            "Work Experience:\n"
            "Backend Developer at FinTech Co (2022 - 2025)\n\n"
            "Projects:\n"
            "AI Resume Matcher: Built FastAPI microservice using scikit-learn\n\n"
            "Education:\n"
            "B.Tech Computer Science, NIT (2022)\n"
        )
        up_res = await ac.post(
            "/candidate/resumes",
            headers=cand_headers,
            files={
                "file": (
                    "priya_resume.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert up_res.status_code == 201, up_res.text
        resume_data = up_res.json()
        resume_id = resume_data["id"]
        assert resume_data["is_primary"] is True
        assert "Python" in resume_data["parsed_data"]["skills"]
        assert len(resume_data["parsed_data"]["projects"]) >= 1

        # Edit profile
        prof_res = await ac.put(
            "/candidate/profile",
            headers=cand_headers,
            json={
                "headline": "Python & FastAPI Engineer",
                "summary": "Experienced in Python, FastAPI, SQL, and Docker.",
                "skills": ["Python", "FastAPI", "SQL", "React", "Docker"],
                "total_experience_years": 3.0,
            },
        )
        assert prof_res.status_code == 200
        assert prof_res.json()["profile_completion"] >= 70

        # 5. Candidate discovers jobs & checks AI recommendations
        disc = await ac.get(f"/jobs/discover?q={suffix}&work_mode=Remote", headers=cand_headers)
        assert disc.status_code == 200
        assert disc.json()["total"] == 1
        assert disc.json()["jobs"][0]["id"] == job1_id
        assert disc.json()["jobs"][0]["match"]["match_percentage"] > 0

        recs = await ac.get("/candidate/recommendations", headers=cand_headers)
        assert recs.status_code == 200
        assert len(recs.json()["recommendations"]) >= 2

        # Save & unsave job
        assert (await ac.post(f"/candidate/saved-jobs/{job1_id}", headers=cand_headers)).status_code == 201
        saved = await ac.get("/candidate/saved-jobs", headers=cand_headers)
        assert any(j["id"] == job1_id for j in saved.json())

        # 6. Candidate applies to Recruiter 1's job
        app_res = await ac.post(
            "/candidate/applications",
            headers=cand_headers,
            json={
                "job_id": job1_id,
                "resume_id": resume_id,
                "cover_letter": "Excited to contribute to your Python backend team.",
            },
        )
        assert app_res.status_code == 201, app_res.text
        app_id = app_res.json()["application_id"]
        assert app_res.json()["ai_match_score"] > 0

        # Duplicate application prevented
        dup_res = await ac.post(
            "/candidate/applications",
            headers=cand_headers,
            json={"job_id": job1_id, "resume_id": resume_id},
        )
        assert dup_res.status_code == 409

        # 7. Immutable resume snapshot check: candidate edits resume after applying
        edit_res = await ac.put(
            f"/candidate/resumes/{resume_id}",
            headers=cand_headers,
            json={"skills": ["COBOL"], "sync_to_profile": False},
        )
        assert edit_res.status_code == 200
        my_app = (await ac.get(f"/candidate/applications/{app_id}", headers=cand_headers)).json()
        assert "Python" in my_app["resume_snapshot"]["parsed_data"]["skills"]

        # 8. Recruiter ownership isolation: Recruiter 2 CANNOT access Recruiter 1's applicant or resume
        rec2_list = await ac.get("/recruiter/applicants", headers=rec2_headers)
        assert rec2_list.status_code == 200
        assert all(a["id"] != app_id for a in rec2_list.json())

        rec2_detail = await ac.get(f"/recruiter/applications/{app_id}", headers=rec2_headers)
        assert rec2_detail.status_code == 404

        rec2_resume_dl = await ac.get(f"/recruiter/applications/{app_id}/resume/download", headers=rec2_headers)
        assert rec2_resume_dl.status_code == 404

        # 9. Recruiter 1 views applicant, previews & downloads resume, adds note, bulk shortlists, schedules interview
        rec1_apps = await ac.get(f"/recruiter/jobs/{job1_id}/applicants", headers=rec1_headers)
        assert rec1_apps.status_code == 200
        assert len(rec1_apps.json()) == 1
        assert rec1_apps.json()[0]["id"] == app_id

        dl_res = await ac.get(f"/recruiter/applications/{app_id}/resume/download", headers=rec1_headers)
        assert dl_res.status_code == 200
        assert len(dl_res.content) > 100

        prev_txt = await ac.get(f"/recruiter/applications/{app_id}/resume/preview-text", headers=rec1_headers)
        assert prev_txt.status_code == 200
        assert "Priya Sharma" in prev_txt.json()["text"]

        note_res = await ac.post(
            f"/recruiter/applications/{app_id}/notes",
            headers=rec1_headers,
            json={"note": "Strong FastAPI and Docker experience."},
        )
        assert note_res.status_code == 201

        # Candidate application view must NOT expose private recruiter notes
        cand_app_check = (await ac.get(f"/candidate/applications/{app_id}", headers=cand_headers)).json()
        assert "notes" not in cand_app_check

        bulk_res = await ac.post(
            "/recruiter/applications/bulk-shortlist",
            headers=rec1_headers,
            json={"application_ids": [app_id], "status": "SHORTLISTED", "recruiter_feedback": "Great match!"},
        )
        assert bulk_res.status_code == 200
        assert bulk_res.json()["updated_count"] == 1

        # Schedule interview
        int_res = await ac.post(
            "/recruiter/interviews",
            headers=rec1_headers,
            json={"application_id": app_id, "interview_type": "technical", "custom_notes": "System design round"},
        )
        assert int_res.status_code == 201
        interview_id = int_res.json()["id"]

        # Candidate receives notifications & accepts interview
        cand_notifs = (await ac.get("/notifications/", headers=cand_headers)).json()
        assert cand_notifs["unread_count"] >= 2

        resp_int = await ac.post(
            f"/candidate/interviews/{interview_id}/respond",
            headers=cand_headers,
            json={"response": "ACCEPTED", "note": "Looking forward to it!"},
        )
        assert resp_int.status_code == 200

        rec1_notifs = (await ac.get("/notifications/", headers=rec1_headers)).json()
        assert any("ACCEPTED" in n["title"] for n in rec1_notifs["notifications"])

        # 10. Withdraw rules: candidate applies to job2 and withdraws; cannot withdraw finalized app
        app2_res = await ac.post(
            "/candidate/applications",
            headers=cand_headers,
            json={"job_id": job2_id, "resume_id": resume_id},
        )
        assert app2_res.status_code == 201
        app2_id = app2_res.json()["application_id"]
        assert (await ac.post(f"/candidate/applications/{app2_id}/withdraw", headers=cand_headers)).status_code == 200

        # Finalize app1 as SELECTED -> candidate cannot withdraw
        assert (
            await ac.patch(
                f"/recruiter/applications/{app_id}/status",
                headers=rec1_headers,
                json={"status": "SELECTED"},
            )
        ).status_code == 200
        assert (await ac.post(f"/candidate/applications/{app_id}/withdraw", headers=cand_headers)).status_code == 400

        # 11. Forgot/reset password & logout token revocation
        fp_res = await ac.post("/auth/forgot-password", json={"email": cand_email})
        assert fp_res.status_code == 200
        reset_code = fp_res.json()["reset_token"]
        rp_res = await ac.post(
            "/auth/reset-password",
            json={"email": cand_email, "reset_token": reset_code, "new_password": "NewPassword456!"},
        )
        assert rp_res.status_code == 200

        assert (await ac.post("/auth/logout", headers=cand_headers)).status_code == 200
        assert (await ac.get("/candidate/dashboard", headers=cand_headers)).status_code == 401


@pytest.mark.asyncio
async def test_portal_login_resume_authz_job_status_and_notifications():
    """Verify login flows, resume ownership isolation, closed-job guard, and notification read endpoints."""
    suffix = uuid.uuid4().hex[:8]
    cand1_email = f"cand1_{suffix}@example.com"
    cand2_email = f"cand2_{suffix}@example.com"
    rec_email = f"rec_{suffix}@example.com"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Unauthenticated request rejected
        assert (await ac.get("/candidate/resumes")).status_code == 401
        assert (await ac.get("/notifications/")).status_code == 401

        # Register accounts
        r1 = await ac.post(
            "/auth/candidate/register",
            json={"full_name": "Candidate One", "email": cand1_email, "password": "Password123!"},
        )
        assert r1.status_code == 201
        r2 = await ac.post(
            "/auth/candidate/register",
            json={"full_name": "Candidate Two", "email": cand2_email, "password": "Password123!"},
        )
        assert r2.status_code == 201
        rr = await ac.post(
            "/auth/recruiter/register",
            json={
                "full_name": "Recruiter One",
                "email": rec_email,
                "password": "Password123!",
                "company_name": f"Acme {suffix}",
            },
        )
        assert rr.status_code == 201

        # Wrong password rejected
        bad_login = await ac.post(
            "/auth/candidate/login",
            json={"email": cand1_email, "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401

        # Valid candidate & recruiter logins
        c1_login = await ac.post(
            "/auth/candidate/login",
            json={"email": cand1_email, "password": "Password123!"},
        )
        assert c1_login.status_code == 200
        c1_headers = {"Authorization": f"Bearer {c1_login.json()['access_token']}"}

        c2_headers = {"Authorization": f"Bearer {r2.json()['access_token']}"}

        rec_login = await ac.post(
            "/auth/recruiter/login",
            json={"email": rec_email, "password": "Password123!"},
        )
        assert rec_login.status_code == 200
        rec_headers = {"Authorization": f"Bearer {rec_login.json()['access_token']}"}

        # Candidate 1 uploads resume and previews/downloads it
        docx_bytes = _make_docx_bytes("Candidate One\nSkills: Python, SQL, FastAPI\n")
        up_res = await ac.post(
            "/candidate/resumes",
            headers=c1_headers,
            files={
                "file": (
                    "cand1_cv.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert up_res.status_code == 201
        resume_id = up_res.json()["id"]

        assert (await ac.get(f"/candidate/resumes/{resume_id}/preview-text", headers=c1_headers)).status_code == 200
        assert (await ac.get(f"/candidate/resumes/{resume_id}/download", headers=c1_headers)).status_code == 200

        # Candidate 2 cannot access Candidate 1's resume
        assert (await ac.get(f"/candidate/resumes/{resume_id}/download", headers=c2_headers)).status_code == 404
        assert (await ac.get(f"/candidate/resumes/{resume_id}/preview-text", headers=c2_headers)).status_code == 404

        # Recruiter creates job, closes it, candidate cannot apply to CLOSED job, then reopens
        job_res = await ac.post(
            "/recruiter/jobs",
            headers=rec_headers,
            json={
                "title": f"Backend Engineer {suffix}",
                "description": "Python, FastAPI, PostgreSQL backend role with 2+ years experience.",
            },
        )
        assert job_res.status_code == 201
        job_id = job_res.json()["id"]

        close_res = await ac.patch(f"/recruiter/jobs/{job_id}/status?status=CLOSED", headers=rec_headers)
        assert close_res.status_code == 200
        assert close_res.json()["status"] == "CLOSED"

        closed_apply = await ac.post(
            "/candidate/applications",
            headers=c1_headers,
            json={"job_id": job_id, "resume_id": resume_id},
        )
        assert closed_apply.status_code == 400

        reopen_res = await ac.patch(f"/recruiter/jobs/{job_id}/status?status=ACTIVE", headers=rec_headers)
        assert reopen_res.status_code == 200
        assert reopen_res.json()["status"] == "ACTIVE"

        # Apply successfully and verify notification read/read-all
        ok_apply = await ac.post(
            "/candidate/applications",
            headers=c1_headers,
            json={"job_id": job_id, "resume_id": resume_id},
        )
        assert ok_apply.status_code == 201

        notifs = (await ac.get("/notifications/", headers=c1_headers)).json()
        assert notifs["unread_count"] >= 1
        notif_id = notifs["notifications"][0]["id"]
        mark_one = await ac.post(f"/notifications/{notif_id}/read", headers=c1_headers)
        assert mark_one.status_code == 200
        assert mark_one.json()["is_read"] is True

        mark_all = await ac.post("/notifications/read-all", headers=rec_headers)
        assert mark_all.status_code == 200
        rec_notifs_after = (await ac.get("/notifications/", headers=rec_headers)).json()
        assert rec_notifs_after["unread_count"] == 0
