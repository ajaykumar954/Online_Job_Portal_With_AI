import React from 'react';
import {
  Briefcase,
  CheckCircle2,
  Users,
  Inbox,
  XCircle,
  CalendarCheck,
  Plus,
  ArrowRight,
  Sparkles,
} from 'lucide-react';

export default function RecruiterDashboard({
  dashboard,
  loading,
  onNavigate,
  onOpenNewJob,
  onOpenApplicantsForJob,
}) {
  if (loading && !dashboard) {
    return (
      <div className="stats-grid">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="stat-card"><div className="skeleton-line" style={{ width: '100%' }} /></div>
        ))}
      </div>
    );
  }

  const d = dashboard || {};
  const statCards = [
    { label: 'Total Jobs Posted', value: d.total_jobs_posted ?? 0, icon: Briefcase, color: '#4f46e5', bg: '#eef2ff', tab: 'jobs' },
    { label: 'Active Jobs', value: d.active_jobs ?? 0, icon: Sparkles, color: '#0891b2', bg: '#ecfeff', tab: 'jobs' },
    { label: 'Total Applications', value: d.total_applications ?? 0, icon: Users, color: '#7c3aed', bg: '#f5f3ff', tab: 'applicants' },
    { label: 'New Applications', value: d.new_applications ?? 0, icon: Inbox, color: '#2563eb', bg: '#eff6ff', tab: 'applicants' },
    { label: 'Shortlisted', value: d.shortlisted_count ?? 0, icon: CheckCircle2, color: '#059669', bg: '#ecfdf5', tab: 'shortlist' },
    { label: 'Interviews', value: d.interview_scheduled_count ?? 0, icon: CalendarCheck, color: '#d97706', bg: '#fffbeb', tab: 'interviews' },
    { label: 'Rejected', value: d.rejected_count ?? 0, icon: XCircle, color: '#dc2626', bg: '#fef2f2', tab: 'applicants' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase' }}>
            {d.company_name || 'Recruiter Workspace'}
          </div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700 }}>Welcome back, {d.recruiter_name || 'Recruiter'}</h2>
          <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
            Manage job openings, review incoming candidate resumes, and shortlist top matches.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
          <button className="btn btn-primary" onClick={onOpenNewJob}>
            <Plus size={16} /> Post New Job
          </button>
          <button className="btn btn-secondary" onClick={() => onNavigate('applicants')}>
            <Users size={16} /> Review Applicants
          </button>
        </div>
      </div>

      <div className="stats-grid" style={{ marginBottom: 0 }}>
        {statCards.map((c, idx) => {
          const Icon = c.icon;
          return (
            <div key={idx} className="stat-card" onClick={() => onNavigate(c.tab)} style={{ cursor: 'pointer' }}>
              <div className="stat-icon" style={{ backgroundColor: c.bg, color: c.color }}>
                <Icon size={22} />
              </div>
              <div className="stat-content">
                <span className="stat-label">{c.label}</span>
                <span className="stat-value">{c.value}</span>
              </div>
            </div>
          );
        })}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: '20px' }}>
        {/* Recent Applications */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Applications</h3>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('applicants')}>
              All Applicants <ArrowRight size={14} />
            </button>
          </div>
          {!d.recent_applications || d.recent_applications.length === 0 ? (
            <div className="empty-state" style={{ padding: '28px 16px' }}>
              <div className="empty-title">No applications received yet</div>
              <div className="empty-desc">Candidates applying to your active job postings will appear here immediately.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {d.recent_applications.map((app) => (
                <div
                  key={app.id}
                  onClick={() => onNavigate('applicants')}
                  style={{
                    padding: '12px 14px',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    cursor: 'pointer',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{app.candidate_name}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                      {app.job_title} • {app.resume_file_name}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--primary)' }}>{app.ai_match_score}% Match</div>
                    <span className="badge badge-neutral" style={{ fontSize: '0.68rem' }}>{app.status}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* My Active Jobs */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Job Postings</h3>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('jobs')}>
              Manage Jobs <ArrowRight size={14} />
            </button>
          </div>
          {!d.recent_jobs || d.recent_jobs.length === 0 ? (
            <div className="empty-state" style={{ padding: '28px 16px' }}>
              <div className="empty-title">No jobs posted yet</div>
              <button className="btn btn-primary btn-sm" onClick={onOpenNewJob}>
                <Plus size={14} /> Create First Job
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {d.recent_jobs.map((job) => (
                <div
                  key={job.id}
                  style={{
                    padding: '12px 14px',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: '10px',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{job.title}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                      {job.location} • {job.work_mode} • {job.status}
                    </div>
                  </div>
                  <button className="btn btn-secondary btn-sm" onClick={() => onOpenApplicantsForJob(job.id)}>
                    {job.applicants_count || 0} Applicants
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
