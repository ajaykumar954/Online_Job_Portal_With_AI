import React from 'react';
import {
  Briefcase,
  Sparkles,
  ClipboardList,
  CheckCircle2,
  XCircle,
  CalendarCheck,
  ArrowRight,
  FileText,
  User,
  MapPin,
} from 'lucide-react';

export default function CandidateDashboard({
  dashboard,
  loading,
  onNavigate,
  onOpenJobDetail,
  onOpenApply,
}) {
  if (loading && !dashboard) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div className="card"><div className="skeleton-line" style={{ width: '40%', height: '24px' }} /></div>
        <div className="stats-grid">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="stat-card"><div className="skeleton-line" style={{ width: '100%' }} /></div>
          ))}
        </div>
      </div>
    );
  }

  const d = dashboard || {};
  const completion = d.profile_completion ?? 0;
  const breakdown = d.status_breakdown || {};
  const totalApps = Math.max(1, d.applied_jobs_count || 0);

  const statCards = [
    { label: 'Available Jobs', value: d.total_jobs_available ?? 0, icon: Briefcase, color: '#4f46e5', bg: '#eef2ff', tab: 'find-jobs' },
    { label: 'Recommended', value: d.recommended_jobs_count ?? 0, icon: Sparkles, color: '#7c3aed', bg: '#f5f3ff', tab: 'recommended' },
    { label: 'Applied Jobs', value: d.applied_jobs_count ?? 0, icon: ClipboardList, color: '#0891b2', bg: '#ecfeff', tab: 'applications' },
    { label: 'Shortlisted', value: d.shortlisted_count ?? 0, icon: CheckCircle2, color: '#059669', bg: '#ecfdf5', tab: 'applications' },
    { label: 'Interviews', value: d.interview_scheduled_count ?? 0, icon: CalendarCheck, color: '#d97706', bg: '#fffbeb', tab: 'applications' },
    { label: 'Rejected', value: d.rejected_count ?? 0, icon: XCircle, color: '#dc2626', bg: '#fef2f2', tab: 'applications' },
  ];

  const statusRows = [
    { label: 'Applied', key: 'APPLIED', color: '#6366f1' },
    { label: 'Under Review', key: 'UNDER_REVIEW', color: '#0891b2' },
    { label: 'Shortlisted', key: 'SHORTLISTED', color: '#10b981' },
    { label: 'Interview Scheduled', key: 'INTERVIEW_SCHEDULED', color: '#f59e0b' },
    { label: 'Selected', key: 'SELECTED', color: '#059669' },
    { label: 'Rejected', key: 'REJECTED', color: '#ef4444' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Welcome & Profile Completion Banner */}
      <div
        className="card"
        style={{
          background: 'linear-gradient(120deg, #312e81 0%, #4f46e5 100%)',
          color: '#ffffff',
          border: 'none',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '20px',
        }}
      >
        <div>
          <div style={{ fontSize: '0.82rem', color: '#c7d2fe', fontWeight: 600, marginBottom: '4px' }}>
            JOB SEEKER DASHBOARD
          </div>
          <h2 style={{ fontSize: '1.6rem', fontWeight: 700, marginBottom: '6px' }}>
            Welcome back, {d.candidate_name || 'Candidate'}
          </h2>
          <p style={{ fontSize: '0.9rem', color: '#e0e7ff', maxWidth: '560px' }}>
            {d.resumes_count > 0
              ? 'Your AI profile is active. Explore tailored recommendations and track your live applications.'
              : 'Upload your resume to unlock AI job recommendations and 1-click applications.'}
          </p>
          <div style={{ display: 'flex', gap: '10px', marginTop: '16px', flexWrap: 'wrap' }}>
            <button className="btn" style={{ background: '#ffffff', color: '#312e81', fontWeight: 600 }} onClick={() => onNavigate('find-jobs')}>
              Browse {d.total_jobs_available ?? 0} Jobs
            </button>
            <button
              className="btn"
              style={{ background: 'rgba(255,255,255,0.16)', color: '#ffffff', borderColor: 'rgba(255,255,255,0.28)' }}
              onClick={() => onNavigate('resume')}
            >
              <FileText size={15} />
              <span>{d.resumes_count > 0 ? 'Manage Resumes' : 'Upload Resume'}</span>
            </button>
          </div>
        </div>

        {/* Profile Completion Widget */}
        <div
          style={{
            background: 'rgba(15, 23, 42, 0.3)',
            padding: '18px 22px',
            borderRadius: '12px',
            minWidth: '250px',
            border: '1px solid rgba(255,255,255,0.16)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#e0e7ff' }}>Profile Completion</span>
            <span style={{ fontSize: '1.15rem', fontWeight: 700 }}>{completion}%</span>
          </div>
          <div className="score-bar-track" style={{ background: 'rgba(255,255,255,0.2)', height: '9px' }}>
            <div className="score-bar-fill" style={{ width: `${completion}%`, background: '#34d399' }} />
          </div>
          <button
            type="button"
            onClick={() => onNavigate('profile')}
            style={{
              marginTop: '10px',
              background: 'none',
              border: 'none',
              color: '#a5f3fc',
              fontSize: '0.8rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
            }}
          >
            <User size={13} />
            <span>{completion < 100 ? 'Complete your profile' : 'View profile'}</span>
            <ArrowRight size={13} />
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="stats-grid" style={{ marginBottom: 0 }}>
        {statCards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <div key={idx} className="stat-card" onClick={() => onNavigate(card.tab)} style={{ cursor: 'pointer' }}>
              <div className="stat-icon" style={{ backgroundColor: card.bg, color: card.color }}>
                <Icon size={22} />
              </div>
              <div className="stat-content">
                <span className="stat-label">{card.label}</span>
                <span className="stat-value">{card.value}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Status Overview Chart & Top Recommendations */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px' }}>
        {/* Application Status Overview */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Application Status Overview</h3>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('applications')}>
              View All
            </button>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {statusRows.map((row) => {
              const count = breakdown[row.key] || 0;
              const pct = d.applied_jobs_count > 0 ? Math.round((count / totalApps) * 100) : 0;
              return (
                <div key={row.key}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', marginBottom: '4px' }}>
                    <span style={{ fontWeight: 500, color: 'var(--text-main)' }}>{row.label}</span>
                    <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{count}</span>
                  </div>
                  <div className="score-bar-track">
                    <div className="score-bar-fill" style={{ width: `${pct}%`, background: row.color }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* AI Recommended Jobs Preview */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sparkles size={18} color="var(--primary)" /> Top AI Job Matches
            </h3>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('recommended')}>
              See All
            </button>
          </div>
          {!d.recommended_jobs || d.recommended_jobs.length === 0 ? (
            <div className="empty-state" style={{ padding: '28px 16px' }}>
              <div className="empty-title">No recommendations yet</div>
              <div className="empty-desc">Add skills or upload your resume to compute AI job match scores.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {d.recommended_jobs.slice(0, 4).map((job) => {
                const pct = job.match?.match_percentage ?? 0;
                return (
                  <div
                    key={job.id}
                    onClick={() => onOpenJobDetail(job)}
                    style={{
                      padding: '12px 14px',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      cursor: 'pointer',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: '12px',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{job.title}</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        {job.company_name} • {job.location}
                      </div>
                    </div>
                    <span className={`match-pill ${pct >= 75 ? 'match-pill-high' : pct >= 55 ? 'match-pill-mid' : 'match-pill-low'}`}>
                      {pct}% Match
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Recently Posted Jobs */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Recently Posted Jobs</h3>
          <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('find-jobs')}>
            Browse All <ArrowRight size={14} />
          </button>
        </div>
        {!d.recent_jobs || d.recent_jobs.length === 0 ? (
          <div className="empty-state">
            <div className="empty-title">No active job postings yet</div>
          </div>
        ) : (
          <div className="portal-job-grid">
            {d.recent_jobs.slice(0, 3).map((job) => (
              <div key={job.id} className="job-card" style={{ padding: '16px' }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                    <h4 style={{ fontWeight: 600, fontSize: '1rem' }}>{job.title}</h4>
                    <span className="badge badge-neutral">{job.work_mode}</span>
                  </div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span>{job.company_name}</span> • <MapPin size={12} /> <span>{job.location}</span>
                  </div>
                  <div style={{ marginTop: '10px' }}>
                    {(job.required_skills || []).slice(0, 4).map((s, i) => (
                      <span key={i} className="skill-tag">{s}</span>
                    ))}
                  </div>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '10px', borderTop: '1px solid var(--border-light)' }}>
                  <button className="btn btn-secondary btn-sm" onClick={() => onOpenJobDetail(job)}>
                    Details
                  </button>
                  {job.has_applied && !job.reapplication_allowed ? (
                    <span className="badge badge-success">Applied ({job.application_status})</span>
                  ) : (
                    <button className="btn btn-primary btn-sm" onClick={() => onOpenApply(job)}>
                      Apply Now
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
