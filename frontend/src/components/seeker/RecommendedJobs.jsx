import React from 'react';
import { Sparkles, MapPin, Bookmark, BookmarkCheck, CheckCircle2, XCircle } from 'lucide-react';

export default function RecommendedJobs({ recommendations, loading, onOpenJobDetail, onOpenApply, onToggleSave }) {
  if (loading) {
    return (
      <div className="card">
        <div className="skeleton-line" style={{ width: '50%', marginBottom: '12px' }} />
        <div className="skeleton-line" style={{ width: '80%' }} />
      </div>
    );
  }

  const list = recommendations || [];

  return (
    <div>
      <div className="card" style={{ marginBottom: '20px', background: '#f8faff' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Sparkles size={20} color="var(--primary)" />
          <div>
            <h2 style={{ fontSize: '1.05rem', fontWeight: 700 }}>AI-Powered Job Recommendations</h2>
            <p style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
              Ranked dynamically from your skills, resume content, education, experience, and preferred role/location.
            </p>
          </div>
        </div>
      </div>

      {list.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Sparkles size={38} /></div>
          <div className="empty-title">No active jobs to recommend right now</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {list.map((job) => {
            const match = job.match || {};
            const pct = match.match_percentage ?? 0;
            const matchedSkills = match.matched_skills || [];
            const missingSkills = match.missing_skills || [];

            return (
              <div
                key={job.id}
                className="card"
                style={{
                  borderLeft: `4px solid ${pct >= 75 ? 'var(--success)' : pct >= 55 ? 'var(--warning)' : 'var(--danger)'}`,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <div className="company-avatar">
                      {(job.company_name || 'IQ').slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, cursor: 'pointer' }} onClick={() => onOpenJobDetail(job)}>
                        {job.title}
                      </h3>
                      <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                        {job.company_name} • <MapPin size={12} style={{ display: 'inline' }} /> {job.location} • {job.work_mode}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <span className={`match-pill ${pct >= 75 ? 'match-pill-high' : pct >= 55 ? 'match-pill-mid' : 'match-pill-low'}`} style={{ fontSize: '0.9rem', padding: '6px 14px' }}>
                      AI Match: {pct}%
                    </span>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => onToggleSave(job)}
                      style={{ color: job.is_saved ? 'var(--primary)' : 'var(--text-muted)' }}
                    >
                      {job.is_saved ? <BookmarkCheck size={15} /> : <Bookmark size={15} />}
                    </button>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '12px', marginBottom: '12px' }}>
                  <div>
                    <div style={{ fontSize: '0.78rem', fontWeight: 600, color: '#065f46', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <CheckCircle2 size={13} /> Matching Skills ({matchedSkills.length})
                    </div>
                    <div>
                      {matchedSkills.length > 0 ? matchedSkills.map((s, i) => <span key={i} className="skill-tag skill-tag-matched">{s}</span>) : <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>None detected</span>}
                    </div>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.78rem', fontWeight: 600, color: '#991b1b', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <XCircle size={13} /> Missing Skills ({missingSkills.length})
                    </div>
                    <div>
                      {missingSkills.length > 0 ? missingSkills.map((s, i) => <span key={i} className="skill-tag skill-tag-missing">{s}</span>) : <span style={{ fontSize: '0.8rem', color: '#059669' }}>All listed skills matched!</span>}
                    </div>
                  </div>
                </div>

                <div style={{ background: '#f8fafc', padding: '10px 14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', fontSize: '0.84rem', color: '#334155', marginBottom: '12px' }}>
                  <strong>Why recommended:</strong> {match.explanation}
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                  <button className="btn btn-secondary btn-sm" onClick={() => onOpenJobDetail(job)}>View Full Job</button>
                  {job.has_applied && !job.reapplication_allowed ? (
                    <span className="badge badge-success">Applied ({job.application_status})</span>
                  ) : (
                    <button className="btn btn-primary btn-sm" onClick={() => onOpenApply(job)}>Apply Now</button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
