import React from 'react';
import {
  Briefcase,
  Users,
  Sparkles,
  ListOrdered,
  CalendarCheck,
  ArrowRight,
  Plus,
  UploadCloud,
} from 'lucide-react';

export default function Dashboard({
  stats,
  loading,
  onNavigate,
  onOpenJobModal,
  onOpenUploadModal,
}) {
  if (loading && !stats) {
    return (
      <div className="empty-state" style={{ minHeight: '300px' }}>
        <div className="empty-title">Loading dashboard analytics...</div>
      </div>
    );
  }

  const statCards = [
    {
      label: 'Total Jobs',
      value: stats?.total_jobs ?? 0,
      icon: Briefcase,
      color: '#4f46e5',
      bg: '#eef2ff',
      target: 'jobs',
    },
    {
      label: 'Candidates',
      value: stats?.total_candidates ?? 0,
      icon: Users,
      color: '#0891b2',
      bg: '#ecfeff',
      target: 'candidates',
    },
    {
      label: 'AI Matches',
      value: stats?.total_matches ?? 0,
      icon: Sparkles,
      color: '#7c3aed',
      bg: '#f5f3ff',
      target: 'matching',
    },
    {
      label: 'Shortlisted',
      value: stats?.shortlisted_candidates ?? 0,
      icon: ListOrdered,
      color: '#059669',
      bg: '#ecfdf5',
      target: 'shortlist',
    },
    {
      label: 'Interviews',
      value: stats?.scheduled_interviews ?? 0,
      icon: CalendarCheck,
      color: '#d97706',
      bg: '#fffbeb',
      target: 'interviews',
    },
  ];

  return (
    <div>
      {/* Metrics Row */}
      <div className="stats-grid">
        {statCards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <div
              key={idx}
              className="stat-card"
              onClick={() => onNavigate(card.target)}
              style={{ cursor: 'pointer' }}
            >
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

      {/* Quick Actions Card */}
      <div className="card" style={{ marginBottom: '28px' }}>
        <div className="card-header">
          <h2 className="card-title">Quick Actions</h2>
        </div>
        <div style={{ display: 'flex', gap: '14px', flexWrap: 'wrap' }}>
          <button className="btn btn-primary" onClick={onOpenJobModal}>
            <Plus size={16} />
            <span>Create New Job</span>
          </button>
          <button className="btn btn-secondary" onClick={onOpenUploadModal}>
            <UploadCloud size={16} />
            <span>Upload Candidate CV</span>
          </button>
          <button className="btn btn-secondary" onClick={() => onNavigate('matching')}>
            <Sparkles size={16} />
            <span>Run AI Matching</span>
          </button>
          <button className="btn btn-secondary" onClick={() => onNavigate('shortlist')}>
            <ListOrdered size={16} />
            <span>View Shortlists</span>
          </button>
        </div>
      </div>

      {/* Two Column Grid: Recent Jobs & Recent Candidates */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '24px' }}>
        {/* Recent Jobs */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Job Openings</h2>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate('jobs')}
              style={{ border: 'none', color: 'var(--primary)' }}
            >
              <span>View all</span>
              <ArrowRight size={14} />
            </button>
          </div>

          {!stats?.recent_jobs || stats.recent_jobs.length === 0 ? (
            <div className="empty-state">
              <div className="empty-title">No job postings yet</div>
              <div className="empty-desc">Create your first job description to begin receiving AI matches.</div>
              <button className="btn btn-primary btn-sm" onClick={onOpenJobModal} style={{ marginTop: '8px' }}>
                <Plus size={14} /> Create Job
              </button>
            </div>
          ) : (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Experience</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_jobs.map((job) => {
                    const reqs = job.structured_data?.requirements;
                    const expLevel = reqs?.experience_level || 'MID';
                    const minExp = reqs?.min_experience_years || 0;
                    return (
                      <tr key={job.id} onClick={() => onNavigate('jobs')} style={{ cursor: 'pointer' }}>
                        <td style={{ fontWeight: 600 }}>{job.title}</td>
                        <td>
                          <span className="badge badge-primary">
                            {expLevel} ({minExp}+ yrs)
                          </span>
                        </td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                          {new Date(job.created_at).toLocaleDateString()}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Recent Candidates */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Candidates</h2>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate('candidates')}
              style={{ border: 'none', color: 'var(--primary)' }}
            >
              <span>View all</span>
              <ArrowRight size={14} />
            </button>
          </div>

          {!stats?.recent_candidates || stats.recent_candidates.length === 0 ? (
            <div className="empty-state">
              <div className="empty-title">No candidates uploaded</div>
              <div className="empty-desc">Upload CVs in PDF, DOCX, or TXT format to populate the talent pool.</div>
              <button className="btn btn-primary btn-sm" onClick={onOpenUploadModal} style={{ marginTop: '8px' }}>
                <UploadCloud size={14} /> Upload CV
              </button>
            </div>
          ) : (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Candidate</th>
                    <th>Status</th>
                    <th>Skills Preview</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_candidates.map((c) => {
                    const rawSkills = c.structured_data?.skills;
                    const skills = Array.isArray(rawSkills)
                      ? rawSkills
                      : rawSkills && typeof rawSkills === 'object'
                        ? [...(rawSkills.technical || []), ...(rawSkills.tools || []), ...(rawSkills.languages || [])]
                        : [];
                    return (
                      <tr key={c.id} onClick={() => onNavigate('candidates')} style={{ cursor: 'pointer' }}>
                        <td>
                          <div style={{ fontWeight: 600 }}>{c.name || 'Unnamed Candidate'}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{c.email || c.file_name}</div>
                        </td>
                        <td>
                          <span
                            className={`badge ${
                              c.processing_status === 'COMPLETED'
                                ? 'badge-success'
                                : c.processing_status === 'FAILED'
                                ? 'badge-danger'
                                : 'badge-warning'
                            }`}
                          >
                            {c.processing_status}
                          </span>
                        </td>
                        <td>
                          {skills.slice(0, 3).map((s, i) => (
                            <span key={i} className="skill-tag">
                              {s}
                            </span>
                          ))}
                          {skills.length > 3 && (
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                              +{skills.length - 3}
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
