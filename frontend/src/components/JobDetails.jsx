import React from 'react';
import { X, Briefcase, Calendar, MapPin, Sparkles, CheckCircle2 } from 'lucide-react';

export default function JobDetails({ isOpen, onClose, job, onRunMatching }) {
  if (!isOpen || !job) return null;

  const toList = (val) => {
    if (Array.isArray(val)) return val;
    if (val && typeof val === 'object') {
      return [...(val.technical || []), ...(val.tools || []), ...(val.languages || []), ...(val.domain || []), ...(val.soft || [])];
    }
    return [];
  };
  const reqs = job.structured_data?.requirements || {};
  const requiredSkills = toList(reqs.required_skills);
  const preferredSkills = toList(reqs.preferred_skills);
  const responsibilities = Array.isArray(reqs.responsibilities) ? reqs.responsibilities : [];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" style={{ maxWidth: '780px' }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <span className="badge badge-primary" style={{ marginBottom: '6px' }}>
              Job ID #{job.id}
            </span>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-main)' }}>{job.title}</h2>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          {/* Metadata Badges */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginBottom: '20px' }}>
            <span className="badge badge-neutral">
              Level: {reqs.experience_level || 'MID'}
            </span>
            <span className="badge badge-neutral">
              Min Exp: {reqs.min_experience_years ? `${reqs.min_experience_years}+ Years` : 'Any'}
            </span>
            <span className="badge badge-neutral">
              Degree: {reqs.education_required || 'Not Specified'}
            </span>
            <span className="badge badge-neutral">
              Work: {reqs.remote_work || 'On-site'}
            </span>
            <span className="badge badge-neutral">
              Type: {reqs.employment_type || 'Full-time'}
            </span>
          </div>

          {/* Required Skills */}
          <div style={{ marginBottom: '20px' }}>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>
              Required Technical Skills ({requiredSkills.length})
            </h3>
            {requiredSkills.length > 0 ? (
              <div>
                {requiredSkills.map((s, idx) => (
                  <span key={idx} className="skill-tag" style={{ background: '#e0e7ff', color: '#3730a3', fontWeight: 600 }}>
                    {s}
                  </span>
                ))}
              </div>
            ) : (
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>None extracted</span>
            )}
          </div>

          {/* Preferred Skills */}
          {preferredSkills.length > 0 && (
            <div style={{ marginBottom: '20px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>
                Preferred / Nice-to-Have Skills ({preferredSkills.length})
              </h3>
              <div>
                {preferredSkills.map((s, idx) => (
                  <span key={idx} className="skill-tag">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Key Responsibilities */}
          {responsibilities.length > 0 && (
            <div style={{ marginBottom: '20px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>
                Extracted Responsibilities
              </h3>
              <ul style={{ paddingLeft: '20px', fontSize: '0.88rem', color: '#334155' }}>
                {responsibilities.map((r, idx) => (
                  <li key={idx} style={{ marginBottom: '4px' }}>
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Raw Description Preview */}
          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>
              Original Description
            </h3>
            <div
              style={{
                backgroundColor: '#f8fafc',
                padding: '12px 16px',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--border)',
                fontSize: '0.85rem',
                whiteSpace: 'pre-wrap',
                maxHeight: '200px',
                overflowY: 'auto',
                color: '#475569',
              }}
            >
              {job.description}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
          <button
            className="btn btn-primary"
            onClick={() => {
              onClose();
              if (job?.id) onRunMatching(job.id);
            }}
          >
            <Sparkles size={15} />
            <span>Run AI Matching for This Job</span>
          </button>
        </div>
      </div>
    </div>
  );
}
