import React from 'react';
import { Bookmark, MapPin, Trash2 } from 'lucide-react';

export default function SavedJobs({ savedJobs, onOpenJobDetail, onOpenApply, onToggleSave }) {
  const jobs = savedJobs || [];

  return (
    <div>
      {jobs.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Bookmark size={38} /></div>
          <div className="empty-title">No saved jobs yet</div>
          <div className="empty-desc">Bookmark interesting positions from Find Jobs or Recommended Jobs to review them here.</div>
        </div>
      ) : (
        <div className="portal-job-grid">
          {jobs.map((job) => (
            <div key={job.id} className="job-card">
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px', marginBottom: '10px' }}>
                  <div>
                    <h3 style={{ fontSize: '1.05rem', fontWeight: 600, cursor: 'pointer' }} onClick={() => onOpenJobDetail(job)}>
                      {job.title}
                    </h3>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                      {job.company_name} • <MapPin size={12} style={{ display: 'inline' }} /> {job.location}
                    </div>
                  </div>
                  <button className="btn btn-danger btn-sm" onClick={() => onToggleSave(job)} title="Remove bookmark">
                    <Trash2 size={14} />
                  </button>
                </div>
                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginBottom: '10px' }}>
                  <span className="badge badge-neutral">{job.work_mode}</span>
                  <span className="badge badge-neutral">{job.employment_type}</span>
                  {job.salary_range && <span className="badge badge-success">{job.salary_range}</span>}
                </div>
                <div>
                  {(job.required_skills || []).slice(0, 4).map((s, i) => <span key={i} className="skill-tag">{s}</span>)}
                </div>
              </div>

              <div style={{ paddingTop: '12px', borderTop: '1px solid var(--border-light)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <button className="btn btn-secondary btn-sm" onClick={() => onOpenJobDetail(job)}>Details</button>
                {job.has_applied && !job.reapplication_allowed ? (
                  <span className="badge badge-success">{job.application_status}</span>
                ) : (
                  <button className="btn btn-primary btn-sm" onClick={() => onOpenApply(job)}>Apply Now</button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
