import React from 'react';
import { Bell, Plus, Search, UploadCloud } from 'lucide-react';

export default function Header({
  user,
  activeTab,
  unreadNotifications = 0,
  onNavigate,
  onOpenNewJob,
}) {
  const seekerTitles = {
    dashboard: { title: 'Job Seeker Dashboard', subtitle: 'Overview of your job matches, profile progress, and applications.' },
    'find-jobs': { title: 'Find Jobs', subtitle: 'Search, filter, and apply to active openings tailored to your skills.' },
    recommended: { title: 'AI Recommended Jobs', subtitle: 'Explainable AI matches ranked from your resume and career preferences.' },
    'saved-jobs': { title: 'Saved Jobs', subtitle: 'Bookmarked roles you want to revisit and apply for.' },
    applications: { title: 'My Applications', subtitle: 'Track application progress, recruiter feedback, and interview invites.' },
    resume: { title: 'My Resume Manager', subtitle: 'Upload PDF/DOCX resumes, set your primary resume, and review AI extraction.' },
    profile: { title: 'My Career Profile', subtitle: 'Keep your skills, experience, projects, and preferences up to date.' },
    notifications: { title: 'Notifications', subtitle: 'Real-time updates on your applications and interview invitations.' },
    settings: { title: 'Account Settings', subtitle: 'Manage your account details and password security.' },
  };

  const recruiterTitles = {
    dashboard: { title: 'Recruiter Dashboard', subtitle: 'Live overview of your job postings, incoming applications, and hiring pipeline.' },
    jobs: { title: 'My Job Postings', subtitle: 'Create, edit, close, and inspect applicants for your job openings.' },
    applicants: { title: 'Applicant Management', subtitle: 'Review submitted resumes, AI match scores, notes, and shortlist decisions.' },
    shortlist: { title: 'Shortlisted Candidates', subtitle: 'Manage top-ranked candidates ready for interviews and offers.' },
    interviews: { title: 'Interview Scheduling', subtitle: 'Generate invitations, send emails, and track candidate responses.' },
    notifications: { title: 'Notifications', subtitle: 'Alerts for new candidate applications and interview RSVPs.' },
    'company-profile': { title: 'Company & Recruiter Profile', subtitle: 'Manage your company branding shown to job seekers.' },
    settings: { title: 'Account Settings', subtitle: 'Manage your recruiter account details and password.' },
  };

  const map = user?.role === 'recruiter' ? recruiterTitles : seekerTitles;
  const current = map[activeTab] || { title: 'RecruitIQ', subtitle: 'AI-Powered Job Portal' };

  return (
    <header className="top-header">
      <div className="header-title-wrap">
        <h1>{current.title}</h1>
        <div className="header-subtitle">{current.subtitle}</div>
      </div>

      <div className="header-actions">
        <button
          className="btn btn-secondary btn-sm"
          onClick={() => onNavigate('notifications')}
          style={{ position: 'relative' }}
          title="Notifications"
        >
          <Bell size={15} />
          <span>Alerts</span>
          {unreadNotifications > 0 && (
            <span
              style={{
                background: '#ef4444',
                color: '#ffffff',
                borderRadius: '999px',
                fontSize: '0.7rem',
                fontWeight: 700,
                padding: '1px 6px',
              }}
            >
              {unreadNotifications}
            </span>
          )}
        </button>

        {user?.role === 'recruiter' ? (
          <button className="btn btn-primary btn-sm" onClick={onOpenNewJob}>
            <Plus size={15} />
            <span>Post Job</span>
          </button>
        ) : (
          <>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('resume')}>
              <UploadCloud size={15} />
              <span>My Resume</span>
            </button>
            <button className="btn btn-primary btn-sm" onClick={() => onNavigate('find-jobs')}>
              <Search size={15} />
              <span>Find Jobs</span>
            </button>
          </>
        )}
      </div>
    </header>
  );
}
