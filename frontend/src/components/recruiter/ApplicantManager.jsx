import React, { useState, useEffect, useCallback } from 'react';
import {
  Users,
  Search,
  Eye,
  Download,
  CheckCircle2,
  XCircle,
  CalendarCheck,
  FileText,
  MessageSquarePlus,
  X,
} from 'lucide-react';
import * as api from '../../api';
import { getAuthFileUrl } from '../../api';
import ResumePreviewModal from '../ResumePreviewModal';

const STATUS_TABS = [
  { key: 'ALL', label: 'All Applicants' },
  { key: 'APPLIED', label: 'New' },
  { key: 'UNDER_REVIEW', label: 'Under Review' },
  { key: 'SHORTLISTED', label: 'Shortlisted' },
  { key: 'INTERVIEW_SCHEDULED', label: 'Interview Scheduled' },
  { key: 'REJECTED', label: 'Rejected' },
];

export default function ApplicantManager({
  jobs,
  initialJobId = null,
  onOpenScheduleInterview,
  onRefreshGlobal,
  showToast,
}) {
  const [selectedJobId, setSelectedJobId] = useState(initialJobId ? String(initialJobId) : '');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [searchTerm, setSearchTerm] = useState('');
  const [applicants, setApplicants] = useState([]);
  const [loading, setLoading] = useState(false);

  const [selectedIds, setSelectedIds] = useState([]);
  const [inspectingApp, setInspectingApp] = useState(null);
  const [previewApp, setPreviewApp] = useState(null);
  const [feedbackText, setFeedbackText] = useState('');
  const [allowReapply, setAllowReapply] = useState(false);
  const [noteInput, setNoteInput] = useState('');

  useEffect(() => {
    if (initialJobId) setSelectedJobId(String(initialJobId));
  }, [initialJobId]);

  const loadApplicants = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getRecruiterApplicants({
        job_id: selectedJobId || undefined,
        status_filter: statusFilter,
        q: searchTerm || undefined,
      });
      setApplicants(res);
      setSelectedIds([]);
    } catch (err) {
      showToast(err.message || 'Failed to load applicants.', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedJobId, statusFilter, searchTerm, showToast]);

  useEffect(() => {
    loadApplicants();
  }, [loadApplicants]);

  const openApplicantDetail = async (app) => {
    try {
      const detail = await api.getRecruiterApplicantDetail(app.id, app.status === 'APPLIED');
      setInspectingApp(detail);
      setFeedbackText(detail.recruiter_feedback || '');
      setAllowReapply(Boolean(detail.reapplication_allowed));
      setNoteInput('');
      if (app.status === 'APPLIED') {
        loadApplicants();
        if (onRefreshGlobal) onRefreshGlobal();
      }
    } catch (err) {
      showToast(err.message || 'Unable to load applicant details.', 'error');
    }
  };

  const handleStatusChange = async (appId, newStatus, customFeedback = undefined, customReapply = undefined) => {
    try {
      await api.updateApplicationStatus(appId, {
        status: newStatus,
        recruiter_feedback: customFeedback !== undefined ? customFeedback : undefined,
        reapplication_allowed: customReapply !== undefined ? customReapply : undefined,
      });
      showToast(`Candidate moved to ${newStatus}.`, 'success');
      await loadApplicants();
      if (onRefreshGlobal) onRefreshGlobal();
      if (inspectingApp?.id === appId) {
        const updated = await api.getRecruiterApplicantDetail(appId, false);
        setInspectingApp(updated);
      }
    } catch (err) {
      showToast(err.message || 'Status update failed.', 'error');
    }
  };

  const handleBulkShortlist = async () => {
    if (selectedIds.length === 0) return;
    try {
      const res = await api.bulkShortlistApplicants({
        application_ids: selectedIds,
        status: 'SHORTLISTED',
      });
      showToast(`Shortlisted ${res.updated_count} applicant(s)!`, 'success');
      await loadApplicants();
      if (onRefreshGlobal) onRefreshGlobal();
    } catch (err) {
      showToast(err.message || 'Bulk shortlist failed.', 'error');
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!noteInput.trim() || !inspectingApp) return;
    try {
      await api.addApplicationNote(inspectingApp.id, noteInput.trim());
      setNoteInput('');
      showToast('Private note saved.', 'success');
      const updated = await api.getRecruiterApplicantDetail(inspectingApp.id, false);
      setInspectingApp(updated);
    } catch (err) {
      showToast(err.message || 'Failed to add note.', 'error');
    }
  };

  const toggleSelect = (id) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const getStatusBadge = (st) => {
    if (st === 'SHORTLISTED' || st === 'SELECTED') return 'badge-success';
    if (st === 'REJECTED') return 'badge-danger';
    if (st === 'INTERVIEW_SCHEDULED' || st === 'UNDER_REVIEW') return 'badge-primary';
    return 'badge-warning';
  };

  return (
    <div>
      {/* Filter & Search Bar */}
      <div className="filter-panel">
        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
          <select
            className="form-select"
            style={{ maxWidth: '300px' }}
            value={selectedJobId}
            onChange={(e) => setSelectedJobId(e.target.value)}
          >
            <option value="">All My Job Postings</option>
            {(jobs || []).map((j) => (
              <option key={j.id} value={j.id}>#{j.id} - {j.title}</option>
            ))}
          </select>

          <div style={{ position: 'relative', flex: 1, minWidth: '220px' }}>
            <Search size={17} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              className="form-input"
              style={{ paddingLeft: '36px' }}
              placeholder="Search applicants by name, email, or skills..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          {selectedIds.length > 0 && (
            <button className="btn btn-success btn-sm" onClick={handleBulkShortlist}>
              <CheckCircle2 size={14} /> Shortlist Selected ({selectedIds.length})
            </button>
          )}
        </div>

        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '12px' }}>
          {STATUS_TABS.map((t) => (
            <button
              key={t.key}
              className={`btn btn-sm ${statusFilter === t.key ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setStatusFilter(t.key)}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Applicants List */}
      {loading ? (
        <div className="card"><div className="skeleton-line" style={{ width: '60%' }} /></div>
      ) : applicants.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Users size={38} /></div>
          <div className="empty-title">No applicants match the current filter</div>
          <div className="empty-desc">Only candidates who apply to your own job postings appear here.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {applicants.map((app) => (
            <div
              key={app.id}
              className="card"
              style={{
                padding: '20px',
                borderLeft: `4px solid ${app.ai_match_score >= 75 ? 'var(--success)' : app.ai_match_score >= 55 ? 'var(--warning)' : 'var(--danger)'}`,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '10px' }}>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(app.id)}
                    onChange={() => toggleSelect(app.id)}
                    style={{ marginTop: '5px', width: '16px', height: '16px', cursor: 'pointer' }}
                  />
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                      <h3 style={{ fontSize: '1.08rem', fontWeight: 700, cursor: 'pointer' }} onClick={() => openApplicantDetail(app)}>
                        {app.candidate_name}
                      </h3>
                      <span className={`badge ${getStatusBadge(app.status)}`}>{app.status}</span>
                    </div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                      {app.candidate_email} {app.candidate_phone ? `• ${app.candidate_phone}` : ''} • Applied for <strong>{app.job_title}</strong> on {new Date(app.applied_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>

                <span className={`match-pill ${app.ai_match_score >= 75 ? 'match-pill-high' : app.ai_match_score >= 55 ? 'match-pill-mid' : 'match-pill-low'}`}>
                  AI Match: {app.ai_match_score}%
                </span>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', fontSize: '0.84rem', color: '#475569', marginBottom: '10px' }}>
                <span><strong>Experience:</strong> {app.total_experience_years} yrs ({app.experience_level})</span>
                <span><strong>Education:</strong> {(app.education || [])[0]?.degree || 'Not specified'}</span>
                <span><strong>Resume:</strong> {app.resume_file_name}</span>
              </div>

              <div style={{ marginBottom: '12px' }}>
                {(app.skills || []).slice(0, 8).map((s, i) => <span key={i} className="skill-tag">{s}</span>)}
                {(app.skills || []).length > 8 && <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>+{app.skills.length - 8}</span>}
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', paddingTop: '10px', borderTop: '1px solid var(--border-light)' }}>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <button className="btn btn-secondary btn-sm" onClick={() => openApplicantDetail(app)}>
                    <Eye size={14} /> View Profile & Notes
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={() => setPreviewApp(app)}>
                    <FileText size={14} /> Preview Resume
                  </button>
                  <a
                    href={getAuthFileUrl(`/recruiter/applications/${app.id}/resume/download`)}
                    className="btn btn-secondary btn-sm"
                    download={app.resume_file_name}
                    style={{ textDecoration: 'none' }}
                  >
                    <Download size={14} /> Download Resume
                  </a>
                </div>

                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  {app.status !== 'SHORTLISTED' && (
                    <button className="btn btn-success btn-sm" onClick={() => handleStatusChange(app.id, 'SHORTLISTED')}>
                      <CheckCircle2 size={14} /> Shortlist
                    </button>
                  )}
                  {app.status !== 'REJECTED' && (
                    <button className="btn btn-danger btn-sm" onClick={() => handleStatusChange(app.id, 'REJECTED')}>
                      <XCircle size={14} /> Reject
                    </button>
                  )}
                  <button className="btn btn-primary btn-sm" onClick={() => onOpenScheduleInterview(app)}>
                    <CalendarCheck size={14} /> Schedule Interview
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Full Applicant Profile, Evaluation & Notes Modal */}
      {inspectingApp && (
        <div className="modal-overlay" onClick={() => setInspectingApp(null)}>
          <div className="modal-content" style={{ maxWidth: '840px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>{inspectingApp.candidate_name}</h2>
                <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                  Applied for <strong>{inspectingApp.job_title}</strong> • {inspectingApp.candidate_email}
                </div>
              </div>
              <button onClick={() => setInspectingApp(null)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            <div className="modal-body" style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
              <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
                <span className={`badge ${getStatusBadge(inspectingApp.status)}`}>{inspectingApp.status}</span>
                <span className="badge badge-primary">AI Match: {inspectingApp.ai_match_score}%</span>
                <button className="btn btn-secondary btn-sm" onClick={() => setPreviewApp(inspectingApp)}>
                  <Eye size={14} /> Preview Resume ({inspectingApp.resume_file_name})
                </button>
                <a
                  href={getAuthFileUrl(`/recruiter/applications/${inspectingApp.id}/resume/download`)}
                  className="btn btn-secondary btn-sm"
                  download={inspectingApp.resume_file_name}
                  style={{ textDecoration: 'none' }}
                >
                  <Download size={14} /> Download Resume
                </a>
              </div>

              {inspectingApp.ai_match_details?.explanation && (
                <div style={{ background: '#f8fafc', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', fontSize: '0.86rem' }}>
                  <strong>AI Evaluation:</strong> {inspectingApp.ai_match_details.explanation}
                </div>
              )}

              {inspectingApp.cover_letter && (
                <div>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Cover Letter</h3>
                  <div style={{ background: '#f8fafc', padding: '12px', borderRadius: 'var(--radius-sm)', fontSize: '0.85rem', whiteSpace: 'pre-wrap' }}>
                    {inspectingApp.cover_letter}
                  </div>
                </div>
              )}

              <div>
                <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Skills</h3>
                <div>{(inspectingApp.skills || []).map((s, i) => <span key={i} className="skill-tag">{s}</span>)}</div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Work Experience</h3>
                  {(inspectingApp.work_experience || []).length > 0 ? inspectingApp.work_experience.map((w, i) => (
                    <div key={i} style={{ fontSize: '0.84rem', marginBottom: '6px', paddingLeft: '8px', borderLeft: '2px solid var(--primary)' }}>
                      <strong>{w.title || w.job_title}</strong> {w.company ? `• ${w.company}` : ''}
                    </div>
                  )) : <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{inspectingApp.total_experience_years} yrs</span>}
                </div>
                <div>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Education & Projects</h3>
                  {(inspectingApp.education || []).map((e, i) => (
                    <div key={i} style={{ fontSize: '0.84rem', marginBottom: '4px' }}><strong>{e.degree}</strong> {e.institution}</div>
                  ))}
                  {(inspectingApp.projects || []).map((p, i) => (
                    <div key={i} style={{ fontSize: '0.82rem', color: '#475569', marginTop: '4px' }}>• <strong>{p.title}:</strong> {p.description}</div>
                  ))}
                </div>
              </div>

              {/* Status & Candidate Feedback Update */}
              <div style={{ padding: '14px', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px' }}>Update Application Status & Feedback</h3>
                <textarea
                  className="form-textarea"
                  style={{ minHeight: '70px', marginBottom: '10px' }}
                  placeholder="Optional recruiter feedback shared with candidate..."
                  value={feedbackText}
                  onChange={(e) => setFeedbackText(e.target.value)}
                />
                <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem', marginBottom: '10px', cursor: 'pointer' }}>
                  <input type="checkbox" checked={allowReapply} onChange={(e) => setAllowReapply(e.target.checked)} />
                  <span>Allow candidate to reapply if reopened/rejected</span>
                </label>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  {['UNDER_REVIEW', 'SHORTLISTED', 'SELECTED', 'REJECTED'].map((st) => (
                    <button
                      key={st}
                      className={`btn btn-sm ${st === 'SHORTLISTED' || st === 'SELECTED' ? 'btn-success' : st === 'REJECTED' ? 'btn-danger' : 'btn-primary'}`}
                      onClick={() => handleStatusChange(inspectingApp.id, st, feedbackText, allowReapply)}
                    >
                      Set {st}
                    </button>
                  ))}
                </div>
              </div>

              {/* Private Recruiter Notes */}
              <div style={{ padding: '14px', background: '#fffbeb', borderRadius: 'var(--radius-sm)', border: '1px solid #fde68a' }}>
                <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px', color: '#92400e' }}>
                  Private Recruiter Notes (Hidden from Candidate)
                </h3>
                <form onSubmit={handleAddNote} style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}>
                  <input
                    className="form-input"
                    placeholder="Add internal evaluation note..."
                    value={noteInput}
                    onChange={(e) => setNoteInput(e.target.value)}
                  />
                  <button type="submit" className="btn btn-primary btn-sm">
                    <MessageSquarePlus size={14} /> Add Note
                  </button>
                </form>
                {(inspectingApp.notes || []).length === 0 ? (
                  <div style={{ fontSize: '0.82rem', color: '#92400e' }}>No private notes yet.</div>
                ) : (
                  inspectingApp.notes.map((n) => (
                    <div key={n.id} style={{ background: '#ffffff', padding: '8px 10px', borderRadius: '6px', fontSize: '0.84rem', marginBottom: '6px' }}>
                      <div>{n.note}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{new Date(n.created_at).toLocaleString()}</div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Resume Preview Modal */}
      <ResumePreviewModal
        isOpen={!!previewApp}
        onClose={() => setPreviewApp(null)}
        fileName={previewApp?.resume_file_name || ''}
        previewEndpoint={previewApp ? `/recruiter/applications/${previewApp.id}/resume/preview` : ''}
        downloadEndpoint={previewApp ? `/recruiter/applications/${previewApp.id}/resume/download` : ''}
        fetchPreviewText={previewApp ? () => api.getRecruiterApplicantResumePreviewText(previewApp.id) : null}
      />
    </div>
  );
}
