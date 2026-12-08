import React, { useState, useEffect, useCallback } from 'react';
import { CheckCircle2, AlertCircle, Info } from 'lucide-react';
import * as api from './api';
import AuthPortal from './components/AuthPortal';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import NotificationsPage from './components/NotificationsPage';
import AccountSettings from './components/AccountSettings';

// Job Seeker Pages
import CandidateDashboard from './components/seeker/CandidateDashboard';
import JobSearch, { JobDetailAndApplyModals } from './components/seeker/JobSearch';
import RecommendedJobs from './components/seeker/RecommendedJobs';
import SavedJobs from './components/seeker/SavedJobs';
import MyApplications from './components/seeker/MyApplications';
import ResumeManager from './components/seeker/ResumeManager';
import CandidateProfilePage from './components/seeker/CandidateProfilePage';

// Recruiter Pages
import RecruiterDashboard from './components/recruiter/RecruiterDashboard';
import RecruiterJobsPage from './components/recruiter/RecruiterJobsPage';
import ApplicantManager from './components/recruiter/ApplicantManager';
import RecruiterShortlistPage from './components/recruiter/RecruiterShortlistPage';
import RecruiterInterviewsPage from './components/recruiter/RecruiterInterviewsPage';
import CompanyProfilePage from './components/recruiter/CompanyProfilePage';

export default function App() {
  const [authLoading, setAuthLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [toasts, setToasts] = useState([]);

  // Shared notifications state
  const [notificationsData, setNotificationsData] = useState({ unread_count: 0, notifications: [] });

  // Job Seeker state
  const [candidateDash, setCandidateDash] = useState(null);
  const [candidateProfile, setCandidateProfile] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [savedJobs, setSavedJobs] = useState([]);
  const [myApplications, setMyApplications] = useState([]);
  const [seekerLoading, setSeekerLoading] = useState(false);
  const [inspectingJob, setInspectingJob] = useState(null);
  const [applyingJob, setApplyingJob] = useState(null);
  const [jobSearchRefresh, setJobSearchRefresh] = useState(0);

  // Recruiter state
  const [recruiterDash, setRecruiterDash] = useState(null);
  const [recruiterProfile, setRecruiterProfile] = useState(null);
  const [recruiterJobs, setRecruiterJobs] = useState([]);
  const [recruiterApplicants, setRecruiterApplicants] = useState([]);
  const [recruiterInterviews, setRecruiterInterviews] = useState([]);
  const [recruiterLoading, setRecruiterLoading] = useState(false);
  const [applicantJobFilter, setApplicantJobFilter] = useState(null);
  const [newJobModalTrigger, setNewJobModalTrigger] = useState(0);
  const [preselectedInterviewApp, setPreselectedInterviewApp] = useState(null);

  const showToast = useCallback((message, type = 'info') => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const loadNotifications = useCallback(async () => {
    try {
      const res = await api.getNotifications();
      setNotificationsData(res);
    } catch {
      // Ignore transient polling failures
    }
  }, []);

  const loadSeekerData = useCallback(async (silent = false) => {
    if (!silent) setSeekerLoading(true);
    try {
      const [dash, prof, resList, recList, savedList, appsList] = await Promise.allSettled([
        api.getCandidateDashboard(),
        api.getCandidateProfile(),
        api.getResumes(),
        api.getRecommendedJobs(),
        api.getSavedJobs(),
        api.getMyApplications(),
      ]);
      if (dash.status === 'fulfilled') setCandidateDash(dash.value);
      if (prof.status === 'fulfilled') setCandidateProfile(prof.value);
      if (resList.status === 'fulfilled') setResumes(resList.value);
      if (recList.status === 'fulfilled') setRecommendations(recList.value.recommendations || []);
      if (savedList.status === 'fulfilled') setSavedJobs(savedList.value);
      if (appsList.status === 'fulfilled') setMyApplications(appsList.value);
      setJobSearchRefresh((n) => n + 1);
      await loadNotifications();
    } finally {
      if (!silent) setSeekerLoading(false);
    }
  }, [loadNotifications]);

  const loadRecruiterData = useCallback(async (silent = false) => {
    if (!silent) setRecruiterLoading(true);
    try {
      const [dash, prof, jobsList, appsList, intList] = await Promise.allSettled([
        api.getRecruiterDashboard(),
        api.getRecruiterProfile(),
        api.getRecruiterJobs(),
        api.getRecruiterApplicants(),
        api.getRecruiterInterviews(),
      ]);
      if (dash.status === 'fulfilled') setRecruiterDash(dash.value);
      if (prof.status === 'fulfilled') setRecruiterProfile(prof.value);
      if (jobsList.status === 'fulfilled') setRecruiterJobs(jobsList.value);
      if (appsList.status === 'fulfilled') setRecruiterApplicants(appsList.value);
      if (intList.status === 'fulfilled') setRecruiterInterviews(intList.value);
      await loadNotifications();
    } finally {
      if (!silent) setRecruiterLoading(false);
    }
  }, [loadNotifications]);

  // Restore active session on page load
  useEffect(() => {
    const token = api.getAuthToken();
    if (!token) {
      setAuthLoading(false);
      return;
    }
    api
      .getMe()
      .then((res) => {
        setUser(res.user);
        setActiveTab('dashboard');
      })
      .catch(() => {
        api.clearAuthToken();
        setUser(null);
      })
      .finally(() => setAuthLoading(false));
  }, []);

  // Load role-specific workspace data when logged in
  useEffect(() => {
    if (!user) return;
    if (user.role === 'candidate') {
      loadSeekerData();
    } else if (user.role === 'recruiter') {
      loadRecruiterData();
    }
  }, [user, loadSeekerData, loadRecruiterData]);

  // Periodic notification refresh
  useEffect(() => {
    if (!user) return;
    const timer = setInterval(loadNotifications, 30000);
    return () => clearInterval(timer);
  }, [user, loadNotifications]);

  const handleAuthSuccess = (authRes) => {
    setUser(authRes.user);
    setActiveTab('dashboard');
  };

  const handleLogout = async () => {
    try {
      await api.logoutUser();
    } catch {
      // Proceed even if token already expired
    }
    api.clearAuthToken();
    setUser(null);
    setCandidateDash(null);
    setCandidateProfile(null);
    setResumes([]);
    setRecommendations([]);
    setSavedJobs([]);
    setMyApplications([]);
    setInspectingJob(null);
    setApplyingJob(null);
    setRecruiterDash(null);
    setRecruiterProfile(null);
    setRecruiterJobs([]);
    setRecruiterApplicants([]);
    setRecruiterInterviews([]);
    setApplicantJobFilter(null);
    setPreselectedInterviewApp(null);
    setNotificationsData({ unread_count: 0, notifications: [] });
    setActiveTab('dashboard');
    showToast('Logged out safely.', 'info');
  };

  const handleToggleSaveJob = async (job) => {
    try {
      if (job.is_saved) {
        await api.unsaveJob(job.id);
        showToast(`Removed "${job.title}" from Saved Jobs.`, 'info');
      } else {
        await api.saveJob(job.id);
        showToast(`Saved "${job.title}" to bookmarks.`, 'success');
      }
      await loadSeekerData(true);
    } catch (err) {
      showToast(err.message || 'Unable to update saved jobs.', 'error');
    }
  };

  const handleOpenJobDetail = async (job) => {
    try {
      const full = await api.getJobDetail(job.id);
      setInspectingJob(full);
    } catch {
      setInspectingJob(job);
    }
  };

  const handleMarkNotificationRead = async (id) => {
    try {
      await api.markNotificationRead(id);
      await loadNotifications();
    } catch (err) {
      showToast(err.message || 'Failed to mark notification read.', 'error');
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllNotificationsRead();
      await loadNotifications();
      showToast('All notifications marked as read.', 'info');
    } catch (err) {
      showToast(err.message || 'Failed to update notifications.', 'error');
    }
  };

  if (authLoading) {
    return (
      <div className="auth-shell">
        <div className="card" style={{ padding: '32px 48px', textAlign: 'center' }}>
          <div style={{ fontWeight: 700, fontSize: '1.1rem', marginBottom: '6px' }}>RecruitIQ</div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.88rem' }}>Loading your workspace...</div>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <>
        <div className="toast-container">
          {toasts.map((t) => (
            <div key={t.id} className={`toast toast-${t.type}`}>
              {t.type === 'success' && <CheckCircle2 size={18} />}
              {t.type === 'error' && <AlertCircle size={18} />}
              {t.type === 'info' && <Info size={18} />}
              <span>{t.message}</span>
            </div>
          ))}
        </div>
        <AuthPortal onAuthSuccess={handleAuthSuccess} showToast={showToast} />
      </>
    );
  }

  const sidebarBadges =
    user.role === 'recruiter'
      ? {
          jobs: recruiterJobs.length,
          applicants: recruiterDash?.new_applications ?? recruiterApplicants.length,
          shortlisted: recruiterDash?.shortlisted_count ?? 0,
          interviews: recruiterInterviews.length,
          unreadNotifications: notificationsData.unread_count,
        }
      : {
          totalJobs: candidateDash?.total_jobs_available ?? 0,
          recommended: recommendations.length,
          savedJobs: savedJobs.length,
          applications: candidateDash?.applied_jobs_count ?? myApplications.filter((a) => a.status !== 'WITHDRAWN').length,
          resumes: resumes.length,
          unreadNotifications: notificationsData.unread_count,
        };

  return (
    <div className="app-container">
      {/* Toast Stack */}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`}>
            {t.type === 'success' && <CheckCircle2 size={18} />}
            {t.type === 'error' && <AlertCircle size={18} />}
            {t.type === 'info' && <Info size={18} />}
            <span>{t.message}</span>
          </div>
        ))}
      </div>

      {/* Role-Specific Sidebar */}
      <Sidebar
        role={user.role}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        badges={sidebarBadges}
        onLogout={handleLogout}
      />

      <div className="main-wrapper">
        <Header
          user={user}
          activeTab={activeTab}
          unreadNotifications={notificationsData.unread_count}
          onNavigate={setActiveTab}
          onOpenNewJob={() => {
            setActiveTab('jobs');
            setNewJobModalTrigger((n) => n + 1);
          }}
        />

        <main className="content-body">
          {/* ===================== JOB SEEKER ROUTES ===================== */}
          {user.role === 'candidate' && (
            <>
              {activeTab === 'dashboard' && (
                <CandidateDashboard
                  dashboard={candidateDash}
                  loading={seekerLoading}
                  onNavigate={setActiveTab}
                  onOpenJobDetail={handleOpenJobDetail}
                  onOpenApply={(job) => setApplyingJob(job)}
                />
              )}

              {activeTab === 'find-jobs' && (
                <JobSearch
                  onOpenJobDetail={handleOpenJobDetail}
                  onOpenApply={(job) => setApplyingJob(job)}
                  onToggleSave={handleToggleSaveJob}
                  refreshTrigger={jobSearchRefresh}
                />
              )}

              {activeTab === 'recommended' && (
                <RecommendedJobs
                  recommendations={recommendations}
                  loading={seekerLoading}
                  onOpenJobDetail={handleOpenJobDetail}
                  onOpenApply={(job) => setApplyingJob(job)}
                  onToggleSave={handleToggleSaveJob}
                />
              )}

              {activeTab === 'saved-jobs' && (
                <SavedJobs
                  savedJobs={savedJobs}
                  onOpenJobDetail={handleOpenJobDetail}
                  onOpenApply={(job) => setApplyingJob(job)}
                  onToggleSave={handleToggleSaveJob}
                />
              )}

              {activeTab === 'applications' && (
                <MyApplications
                  applications={myApplications}
                  onRefresh={(silent) => loadSeekerData(silent)}
                  showToast={showToast}
                />
              )}

              {activeTab === 'resume' && (
                <ResumeManager
                  resumes={resumes}
                  onRefresh={() => loadSeekerData(true)}
                  showToast={showToast}
                />
              )}

              {activeTab === 'profile' && (
                <CandidateProfilePage
                  profile={candidateProfile}
                  onSaved={(updated) => {
                    setCandidateProfile(updated);
                    setUser((prev) => ({ ...prev, full_name: updated.full_name }));
                    loadSeekerData(true);
                  }}
                  showToast={showToast}
                />
              )}
            </>
          )}

          {/* ===================== RECRUITER ROUTES ===================== */}
          {user.role === 'recruiter' && (
            <>
              {activeTab === 'dashboard' && (
                <RecruiterDashboard
                  dashboard={recruiterDash}
                  loading={recruiterLoading}
                  onNavigate={setActiveTab}
                  onOpenNewJob={() => {
                    setActiveTab('jobs');
                    setNewJobModalTrigger((n) => n + 1);
                  }}
                  onOpenApplicantsForJob={(jobId) => {
                    setApplicantJobFilter(jobId);
                    setActiveTab('applicants');
                  }}
                />
              )}

              {activeTab === 'jobs' && (
                <RecruiterJobsPage
                  jobs={recruiterJobs}
                  onRefresh={() => loadRecruiterData(true)}
                  onViewApplicants={(jobId) => {
                    setApplicantJobFilter(jobId);
                    setActiveTab('applicants');
                  }}
                  showToast={showToast}
                  externalCreateTrigger={newJobModalTrigger}
                />
              )}

              {activeTab === 'applicants' && (
                <ApplicantManager
                  jobs={recruiterJobs}
                  initialJobId={applicantJobFilter}
                  onOpenScheduleInterview={(app) => {
                    setPreselectedInterviewApp(app);
                    setActiveTab('interviews');
                  }}
                  onRefreshGlobal={() => loadRecruiterData(true)}
                  showToast={showToast}
                />
              )}

              {activeTab === 'shortlist' && (
                <RecruiterShortlistPage
                  jobs={recruiterJobs}
                  onOpenScheduleInterview={(app) => {
                    setPreselectedInterviewApp(app);
                    setActiveTab('interviews');
                  }}
                  onRefreshGlobal={() => loadRecruiterData(true)}
                  showToast={showToast}
                />
              )}

              {activeTab === 'interviews' && (
                <RecruiterInterviewsPage
                  interviews={recruiterInterviews}
                  applicants={recruiterApplicants}
                  preselectedApplication={preselectedInterviewApp}
                  onClearPreselected={() => setPreselectedInterviewApp(null)}
                  onRefresh={() => loadRecruiterData(true)}
                  showToast={showToast}
                />
              )}

              {activeTab === 'company-profile' && (
                <CompanyProfilePage
                  recruiterProfile={recruiterProfile}
                  onSaved={(updated) => {
                    setRecruiterProfile(updated);
                    setUser((prev) => ({ ...prev, full_name: updated.full_name }));
                    loadRecruiterData(true);
                  }}
                  showToast={showToast}
                />
              )}
            </>
          )}

          {/* ===================== SHARED ROUTES ===================== */}
          {activeTab === 'notifications' && (
            <NotificationsPage
              notificationsData={notificationsData}
              onMarkRead={handleMarkNotificationRead}
              onMarkAllRead={handleMarkAllRead}
              onRefresh={loadNotifications}
            />
          )}

          {activeTab === 'settings' && (
            <AccountSettings
              user={user}
              onUserUpdated={(updatedUser) => setUser(updatedUser)}
              showToast={showToast}
            />
          )}
        </main>
      </div>

      {/* Job Seeker Global Modals (Job Details + Apply Flow) */}
      {user.role === 'candidate' && (
        <JobDetailAndApplyModals
          inspectingJob={inspectingJob}
          onCloseInspect={() => setInspectingJob(null)}
          applyingJob={applyingJob}
          onOpenApply={(job) => setApplyingJob(job)}
          onCloseApply={() => setApplyingJob(null)}
          resumes={resumes}
          onResumeUploaded={() => loadSeekerData(true)}
          onApplicationSuccess={() => loadSeekerData(true)}
          showToast={showToast}
        />
      )}
    </div>
  );
}
