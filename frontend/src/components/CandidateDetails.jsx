import React from 'react';
import { X, Mail, Phone, Calendar, Award, GraduationCap, Briefcase } from 'lucide-react';

export default function CandidateDetails({ isOpen, onClose, candidate }) {
  if (!isOpen || !candidate) return null;

  const data = candidate.structured_data || {};
  const contact = data.contact_info || {};
  const rawSkills = data.skills;
  const skills = Array.isArray(rawSkills)
    ? rawSkills
    : rawSkills && typeof rawSkills === 'object'
      ? [...(rawSkills.technical || []), ...(rawSkills.tools || []), ...(rawSkills.languages || []), ...(rawSkills.domain || []), ...(rawSkills.soft || [])]
      : [];
  const expYears = data.total_experience_years || 0;
  const expLevel = data.experience_level || 'FRESHER';
  const workExps = data.work_experience || [];
  const educations = data.education || [];
  const certs = data.certifications || [];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" style={{ maxWidth: '800px' }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span className="badge badge-primary">Candidate #{candidate.id}</span>
              <span
                className={`badge ${
                  candidate.processing_status === 'COMPLETED' ? 'badge-success' : 'badge-warning'
                }`}
              >
                {candidate.processing_status}
              </span>
            </div>
            <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>
              {candidate.name || 'Candidate Profile'}
            </h2>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          {/* Contact Details */}
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: '16px',
              padding: '12px 16px',
              backgroundColor: '#f8fafc',
              borderRadius: 'var(--radius-md)',
              marginBottom: '20px',
              fontSize: '0.88rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Mail size={15} color="var(--primary)" />
              <span>{candidate.email || contact.email || 'No email provided'}</span>
            </div>
            {candidate.phone && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Phone size={15} color="var(--primary)" />
                <span>{candidate.phone}</span>
              </div>
            )}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Calendar size={15} color="var(--primary)" />
              <span>
                {expYears} Years Exp ({expLevel})
              </span>
            </div>
          </div>

          {/* Professional Summary */}
          {data.summary && (
            <div style={{ marginBottom: '20px' }}>
              <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-main)' }}>
                Professional Summary
              </h3>
              <p style={{ fontSize: '0.88rem', color: '#475569', lineHeight: '1.6' }}>{data.summary}</p>
            </div>
          )}

          {/* Skills */}
          <div style={{ marginBottom: '20px' }}>
            <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px', color: 'var(--text-main)' }}>
              Identified Skills ({skills.length})
            </h3>
            <div>
              {skills.map((s, idx) => (
                <span key={idx} className="skill-tag" style={{ background: '#eef2ff', color: '#3730a3', fontWeight: 500 }}>
                  {s}
                </span>
              ))}
              {skills.length === 0 && (
                <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No skills extracted</span>
              )}
            </div>
          </div>

          {/* Work Experience */}
          <div style={{ marginBottom: '20px' }}>
            <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px', color: 'var(--text-main)' }}>
              Work History & Experience
            </h3>
            {workExps.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {workExps.map((w, idx) => (
                  <div
                    key={idx}
                    style={{
                      padding: '10px 14px',
                      borderLeft: '3px solid var(--primary)',
                      background: '#f8fafc',
                      borderRadius: '0 var(--radius-sm) var(--radius-sm) 0',
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{w.title || w.job_title || 'Role'}</div>
                    {w.company && (
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        {w.company} {w.duration ? `• ${w.duration}` : w.duration_months ? `• ${w.duration_months} mos` : ''}
                      </div>
                    )}
                    {w.description && (
                      <div style={{ fontSize: '0.82rem', color: '#475569', marginTop: '4px' }}>
                        {w.description}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                {expYears > 0 ? `${expYears} years indicated in CV text` : 'No explicit work history parsed'}
              </span>
            )}
          </div>

          {/* Education & Certifications */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div>
              <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Education</h3>
              {educations.length > 0 ? (
                educations.map((e, idx) => (
                  <div key={idx} style={{ fontSize: '0.85rem', marginBottom: '4px' }}>
                    <strong>{e.degree}</strong>
                    {e.institution && <div style={{ color: 'var(--text-muted)' }}>{e.institution}</div>}
                  </div>
                ))
              ) : (
                <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Not listed</span>
              )}
            </div>

            <div>
              <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Certifications</h3>
              {certs.length > 0 ? (
                certs.map((c, idx) => (
                  <div key={idx} style={{ fontSize: '0.85rem', marginBottom: '4px' }}>
                    <Award size={13} style={{ display: 'inline', marginRight: '4px' }} />
                    {c.name} {c.year ? `(${c.year})` : ''}
                  </div>
                ))
              ) : (
                <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>None extracted</span>
              )}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
