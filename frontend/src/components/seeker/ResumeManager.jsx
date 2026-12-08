import React, { useState, useRef } from 'react';
import {
  UploadCloud,
  FileText,
  Star,
  Eye,
  Download,
  Trash2,
  RefreshCw,
  Edit3,
  Save,
  X,
} from 'lucide-react';
import * as api from '../../api';
import { getAuthFileUrl } from '../../api';
import ResumePreviewModal from '../ResumePreviewModal';

export default function ResumeManager({ resumes, onRefresh, showToast }) {
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [previewResume, setPreviewResume] = useState(null);
  const [editingResume, setEditingResume] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [savingEdit, setSavingEdit] = useState(false);

  const fileInputRef = useRef(null);
  const replaceInputRef = useRef(null);
  const [replacingId, setReplacingId] = useState(null);

  const validateAndUpload = async (file) => {
    if (!file) return;
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!['.pdf', '.docx'].includes(ext)) {
      showToast('Only PDF (.pdf) and Word (.docx) resumes are supported.', 'error');
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      showToast('File size must be under 15MB.', 'error');
      return;
    }
    setUploading(true);
    try {
      await api.uploadResume(file);
      showToast(`Uploaded and parsed "${file.name}" successfully!`, 'success');
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Resume upload failed.', 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) validateAndUpload(file);
  };

  const handleSetPrimary = async (id) => {
    try {
      await api.setPrimaryResume(id);
      showToast('Primary resume updated.', 'success');
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to update primary resume.', 'error');
    }
  };

  const handleDelete = async (resume) => {
    if (!window.confirm(`Delete "${resume.file_name}"? Past application snapshots remain intact.`)) return;
    try {
      await api.deleteResume(resume.id);
      showToast('Resume removed.', 'info');
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to delete resume.', 'error');
    }
  };

  const handleReplaceFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !replacingId) return;
    try {
      setUploading(true);
      await api.replaceResumeFile(replacingId, file);
      showToast('Resume file replaced and re-parsed.', 'success');
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to replace resume.', 'error');
    } finally {
      setUploading(false);
      setReplacingId(null);
      e.target.value = '';
    }
  };

  const openEditor = (resume) => {
    const p = resume.parsed_data || {};
    const c = p.contact_info || {};
    const rawSkills = Array.isArray(p.skills) ? p.skills : [];
    setEditingResume(resume);
    setEditForm({
      name: p.name || c.name || '',
      email: c.email || '',
      phone: c.phone || '',
      total_experience_years: p.total_experience_years || 0,
      summary: p.summary || '',
      skillsText: rawSkills.join(', '),
      educationText: (p.education || []).map((e) => `${e.degree || ''} | ${e.institution || ''} | ${e.year || ''}`).join('\n'),
      experienceText: (p.work_experience || []).map((w) => `${w.title || w.job_title || ''} | ${w.company || ''} | ${w.years || 0}`).join('\n'),
      projectsText: (p.projects || []).map((pr) => `${pr.title || ''}: ${pr.description || ''}`).join('\n'),
      certificationsText: (p.certifications || []).map((ct) => `${ct.name || ''} | ${ct.year || ''}`).join('\n'),
      sync_to_profile: true,
    });
  };

  const handleSaveParsed = async (e) => {
    e.preventDefault();
    setSavingEdit(true);
    try {
      const skills = editForm.skillsText.split(',').map((s) => s.trim()).filter(Boolean);
      const education = editForm.educationText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => {
          const [degree, institution, year] = l.split('|').map((x) => x.trim());
          return { degree: degree || l, institution: institution || '', year: year || '' };
        });
      const work_experience = editForm.experienceText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => {
          const [title, company, yrs] = l.split('|').map((x) => x.trim());
          return { title: title || l, company: company || '', years: parseFloat(yrs) || 0 };
        });
      const projects = editForm.projectsText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => {
          const [title, description] = l.split(':').map((x) => x.trim());
          return { title: title || l, description: description || l };
        });
      const certifications = editForm.certificationsText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => {
          const [name, year] = l.split('|').map((x) => x.trim());
          return { name: name || l, year: year || '' };
        });

      await api.updateResumeParsed(editingResume.id, {
        name: editForm.name,
        email: editForm.email,
        phone: editForm.phone,
        total_experience_years: parseFloat(editForm.total_experience_years) || 0,
        summary: editForm.summary,
        skills,
        education,
        work_experience,
        projects,
        certifications,
        sync_to_profile: editForm.sync_to_profile,
      });
      showToast('Extracted resume details updated and synced!', 'success');
      setEditingResume(null);
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to save corrections.', 'error');
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Hidden input for replacing file */}
      <input ref={replaceInputRef} type="file" accept=".pdf,.docx" style={{ display: 'none' }} onChange={handleReplaceFile} />

      {/* Drag & Drop Upload Box */}
      <div className="card">
        <div
          className={`dropzone ${dragActive ? 'active' : ''}`}
          onDragEnter={(e) => { e.preventDefault(); setDragActive(true); }}
          onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
          onDragLeave={(e) => { e.preventDefault(); setDragActive(false); }}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx"
            style={{ display: 'none' }}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = '';
              validateAndUpload(file);
            }}
          />
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '10px', color: 'var(--primary)' }}>
            <UploadCloud size={44} />
          </div>
          <div style={{ fontWeight: 700, fontSize: '1rem', marginBottom: '4px' }}>
            {uploading ? 'Uploading & Extracting AI Resume Data...' : 'Drag & drop your resume here, or click to upload'}
          </div>
          <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
            Supports PDF (.pdf) and Word (.docx) up to 15MB. AI automatically extracts skills, experience, education, projects, and certifications.
          </div>
        </div>
      </div>

      {/* Uploaded Resumes List */}
      {(resumes || []).length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><FileText size={38} /></div>
          <div className="empty-title">No resumes uploaded yet</div>
          <div className="empty-desc">Upload your PDF or DOCX resume above to get AI recommendations and apply to jobs.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {resumes.map((r) => {
            const p = r.parsed_data || {};
            const skills = Array.isArray(p.skills) ? p.skills : [];
            const projects = p.projects || [];
            const edu = p.education || [];
            const exp = p.work_experience || [];

            return (
              <div key={r.id} className="card" style={{ borderLeft: r.is_primary ? '4px solid var(--primary)' : '1px solid var(--border)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <FileText size={24} color="var(--primary)" />
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                        <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>{r.file_name}</h3>
                        {r.is_primary && <span className="badge badge-primary">Primary Resume</span>}
                        <span className={`badge ${r.processing_status === 'COMPLETED' ? 'badge-success' : 'badge-warning'}`}>
                          {r.processing_status}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        {Math.round((r.file_size || 0) / 1024)} KB • Uploaded {new Date(r.created_at).toLocaleDateString()} • Exp: {p.total_experience_years || 0} yrs
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    {!r.is_primary && (
                      <button className="btn btn-secondary btn-sm" onClick={() => handleSetPrimary(r.id)}>
                        <Star size={14} /> Set Primary
                      </button>
                    )}
                    <button className="btn btn-secondary btn-sm" onClick={() => openEditor(r)}>
                      <Edit3 size={14} /> Review / Edit AI Data
                    </button>
                    <button className="btn btn-secondary btn-sm" onClick={() => setPreviewResume(r)}>
                      <Eye size={14} /> Preview
                    </button>
                    <a
                      href={getAuthFileUrl(`/candidate/resumes/${r.id}/download`)}
                      className="btn btn-secondary btn-sm"
                      download={r.file_name}
                      style={{ textDecoration: 'none' }}
                    >
                      <Download size={14} /> Download
                    </a>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => { setReplacingId(r.id); replaceInputRef.current?.click(); }}
                    >
                      <RefreshCw size={14} /> Replace
                    </button>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r)}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>

                {/* Extracted Summary */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px', padding: '12px', background: '#f8fafc', borderRadius: 'var(--radius-sm)' }}>
                  <div>
                    <div style={{ fontSize: '0.76rem', fontWeight: 600, color: 'var(--text-muted)' }}>EXTRACTED CONTACT</div>
                    <div style={{ fontSize: '0.86rem', fontWeight: 600 }}>{p.name || 'Not detected'}</div>
                    <div style={{ fontSize: '0.8rem', color: '#475569' }}>{p.contact_info?.email || 'No email'} • {p.contact_info?.phone || 'No phone'}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.76rem', fontWeight: 600, color: 'var(--text-muted)' }}>EXPERIENCE / EDUCATION / PROJECTS</div>
                    <div style={{ fontSize: '0.84rem', color: '#334155' }}>
                      {exp.length} work roles • {edu.length} education • {projects.length} projects • {(p.certifications || []).length} certs
                    </div>
                  </div>
                </div>

                <div style={{ marginTop: '10px' }}>
                  {skills.slice(0, 12).map((s, idx) => <span key={idx} className="skill-tag">{s}</span>)}
                  {skills.length > 12 && <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>+{skills.length - 12} more</span>}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Review & Edit AI-Extracted Information Modal */}
      {editingResume && (
        <div className="modal-overlay" onClick={() => setEditingResume(null)}>
          <div className="modal-content" style={{ maxWidth: '760px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>Review & Correct AI-Extracted Resume Info</h2>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{editingResume.file_name}</div>
              </div>
              <button onClick={() => setEditingResume(null)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <form onSubmit={handleSaveParsed}>
              <div className="modal-body">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div className="form-group">
                    <label className="form-label">Candidate Name</label>
                    <input className="form-input" value={editForm.name} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Total Experience (Years)</label>
                    <input type="number" step="0.5" className="form-input" value={editForm.total_experience_years} onChange={(e) => setEditForm({ ...editForm, total_experience_years: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Email</label>
                    <input className="form-input" value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Phone</label>
                    <input className="form-input" value={editForm.phone} onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })} />
                  </div>
                </div>

                <div className="form-group">
                  <label className="form-label">Technical Skills (comma-separated)</label>
                  <input className="form-input" value={editForm.skillsText} onChange={(e) => setEditForm({ ...editForm, skillsText: e.target.value })} />
                </div>

                <div className="form-group">
                  <label className="form-label">Summary</label>
                  <textarea className="form-textarea" style={{ minHeight: '72px' }} value={editForm.summary} onChange={(e) => setEditForm({ ...editForm, summary: e.target.value })} />
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div className="form-group">
                    <label className="form-label">Work Experience (one per line: Role | Company | Years)</label>
                    <textarea className="form-textarea" style={{ minHeight: '85px' }} value={editForm.experienceText} onChange={(e) => setEditForm({ ...editForm, experienceText: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Education (one per line: Degree | Institution | Year)</label>
                    <textarea className="form-textarea" style={{ minHeight: '85px' }} value={editForm.educationText} onChange={(e) => setEditForm({ ...editForm, educationText: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Projects (one per line: Title: Description)</label>
                    <textarea className="form-textarea" style={{ minHeight: '85px' }} value={editForm.projectsText} onChange={(e) => setEditForm({ ...editForm, projectsText: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Certifications (one per line: Name | Year)</label>
                    <textarea className="form-textarea" style={{ minHeight: '85px' }} value={editForm.certificationsText} onChange={(e) => setEditForm({ ...editForm, certificationsText: e.target.value })} />
                  </div>
                </div>

                <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.86rem', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={editForm.sync_to_profile}
                    onChange={(e) => setEditForm({ ...editForm, sync_to_profile: e.target.checked })}
                  />
                  <span>Also update my Job Seeker Profile with these corrected details</span>
                </label>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setEditingResume(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={savingEdit}>
                  <Save size={15} />
                  <span>{savingEdit ? 'Saving...' : 'Save Corrections'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Resume Preview Modal */}
      <ResumePreviewModal
        isOpen={!!previewResume}
        onClose={() => setPreviewResume(null)}
        fileName={previewResume?.file_name || ''}
        previewEndpoint={previewResume ? `/candidate/resumes/${previewResume.id}/preview` : ''}
        downloadEndpoint={previewResume ? `/candidate/resumes/${previewResume.id}/download` : ''}
        fetchPreviewText={previewResume ? () => api.getResumePreviewText(previewResume.id) : null}
      />
    </div>
  );
}
