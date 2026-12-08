import React, { useState, useEffect } from 'react';
import {
  ClipboardList,
  Download,
  Eye,
  RefreshCw,
  CalendarCheck,
  XCircle,
  CheckCircle2,
  X,
} from 'lucide-react';
import * as api from '../../api';
import { getAuthFileUrl } from '../../api';
import ResumePreviewModal from '../ResumePreviewModal';

const PROGRESS_STEPS = ['APPLIED', 'UNDER_REVIEW', 'SHORTLISTED', 'INTERVIEW_SCHEDULED', 'SELECTED'];

const STATUS_LABELS = {
  APPLIED: 'Applied',
  UNDER_REVIEW: 'Under Review',
  SHORTLISTED: 'Shortlisted',
  INTERVIEW_SCHEDULED: 'Interview Scheduled',
  SELECTED: 'Selected',
  REJECTED: 'Rejected',
  WITHDRAWN: 'Withdrawn',
};

export default function MyApplications({ applications, onRefresh, showToast }) {
  const [selectedApp, setSelectedApp] = useState(null);
  const [previewApp, setPreviewApp] = useState(null);
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Auto-refresh application statuses every 25 seconds while viewing My Applications
  useEffect(() => {
    const id = setInterval(() => {
      onRefresh(true);
    }, 25000);
    return () => clearInterval(id);
  }, [onRefresh]);

  const list = (applications || []).filter((a) => statusFilter === 'ALL' || a.status === statusFilter);

  const getBadgeClass = (status) => {
    if (status === 'SHORTLISTED' || status === 'SELECTED') return 'badge-success';
    if (status === 'REJECTED') return 'badge-danger';
    if (status === 'INTERVIEW_SCHEDULED' || status === 'UNDER_REVIEW') return 'badge-primary';
    if (status === 'WITHDRAWN') return 'badge-neutral';
    return 'badge-warning';
  };

  const handleWithdraw = async (app) => {
    if (!window.confirm(`Withdraw your application for "${app.job_title}"?`)) return;
    try {
      await api.withdrawApplication(app.id);
      showToast('Application withdrawn.', 'info');
      setSelectedApp(null);
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Unable to withdraw application.', 'error');
    }
  };

  const handleRespondInterview = async (interviewId, response) => {
    try {
      await api.respondToInterview(interviewId, { response });
      showToast(`Interview response '${response}' sent to recruiter.`, 'success');
      onRefresh();
      if (selectedApp) {
        const updated = await api.getMyApplicationDetail(selectedApp.id);
        setSelectedApp(updated);
      }
    } catch (err) {
      showToast(err.message || 'Failed to submit interview response.', 'error');
    }
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {['ALL', 'APPLIED', 'UNDER_REVIEW', 'SHORTLISTED', 'INTERVIEW_SCHEDULED', 'SELECTED', 'REJECTED'].map((st) => (
            <button
              key={st}
              className={`btn btn-sm ${statusFilter === st ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setStatusFilter(st)}
            >
              {st === 'ALL' ? 'All' : STATUS_LABELS[st]}
            </button>
          ))}
        </div>

        <button className="btn btn-secondary btn-sm" onClick={() => onRefresh()}>
          <RefreshCw size={14} /> Refresh Status
        </button>
      </div>

      {list.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><ClipboardList size={38} /></div>
          <div className="empty-title">No applications found</div>
          <div className="empty-desc">Apply to jobs in Find Jobs or Recommended Jobs to track your application progress here.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {list.map((app) => {
            const currentIdx = PROGRESS_STEPS.indexOf(app.status);
            const isFinalized = app.status === 'SELECTED' || app.status === 'REJECTED' || app.status === 'WITHDRAWN';
            const latestInterview = (app.interviews || [])[0];

            return (
              <div key={app.id} className="card" style={{ padding: '20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '12px' }}>
                  <div>
                    <h3 style={{ fontSize: '1.08rem', fontWeight: 700 }}>{app.job_title}</h3>
                    <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                      {app.company_name} • {app.location} • Applied {new Date(app.applied_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span className="badge badge-neutral">AI Match: {app.ai_match_score}%</span>
                    <span className={`badge ${getBadgeClass(app.status)}`}>{STATUS_LABELS[app.status] || app.status}</span>
                  </div>
                </div>

                {/* Progress Stepper */}
                {app.status !== 'WITHDRAWN' && (
                  <div className="status-stepper" style={{ marginBottom: '12px' }}>
                    {PROGRESS_STEPS.map((step, idx) => {
                      const stepClass =
                        app.status === 'REJECTED' && idx === 0
                          ? 'done'
                          : currentIdx >= idx
                            ? currentIdx === idx
                              ? 'current'
                              : 'done'
                            : '';
                      return (
                        <span key={step} className={`status-step ${stepClass}`}>
                          {STATUS_LABELS[step]}
                        </span>
                      );
                    })}
                    {app.status === 'REJECTED' && <span className="status-step rejected">Rejected</span>}
                  </div>
                )}

                <div style={{ fontSize: '0.84rem', color: '#475569', marginBottom: '10px' }}>
                  <strong>Submitted Resume Snapshot:</strong> {app.resume_file_name}
                </div>

                {app.recruiter_feedback && (
                  <div style={{ background: '#f8fafc', padding: '10px 12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', fontSize: '0.84rem', marginBottom: '10px' }}>
                    <strong>Recruiter Feedback:</strong> {app.recruiter_feedback}
                  </div>
                )}

                {latestInterview && (
                  <div style={{ background: '#eef2ff', padding: '10px 14px', borderRadius: 'var(--radius-sm)', border: '1px solid #c7d2fe', fontSize: '0.84rem', marginBottom: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                    <div>
                      <strong style={{ color: '#3730a3' }}>
                        <CalendarCheck size={14} style={{ display: 'inline', marginRight: '4px' }} />
                        Interview ({latestInterview.interview_type}):
                      </strong>{' '}
                      {latestInterview.scheduled_at ? new Date(latestInterview.scheduled_at).toLocaleString() : 'Time TBD'} •{' '}
                      Response: <strong>{latestInterview.candidate_response || 'PENDING'}</strong>
                    </div>
                    {(!latestInterview.candidate_response || latestInterview.candidate_response === 'PENDING') && (
                      <div style={{ display: 'flex', gap: '6px' }}>
                        <button className="btn btn-success btn-sm" onClick={() => handleRespondInterview(latestInterview.id, 'ACCEPTED')}>
                          Accept
                        </button>
                        <button className="btn btn-secondary btn-sm" onClick={() => handleRespondInterview(latestInterview.id, 'RESCHEDULE_REQUESTED')}>
                          Reschedule
                        </button>
                        <button className="btn btn-danger btn-sm" onClick={() => handleRespondInterview(latestInterview.id, 'DECLINED')}>
                          Decline
                        </button>
                      </div>
                    )}
                  </div>
                )}

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', flexWrap: 'wrap' }}>
                  <button className="btn btn-secondary btn-sm" onClick={() => setPreviewApp(app)}>
                    <Eye size={14} /> Preview Submitted Resume
                  </button>
                  <a
                    href={getAuthFileUrl(`/candidate/applications/${app.id}/resume/download`)}
                    className="btn btn-secondary btn-sm"
                    download={app.resume_file_name}
                    style={{ textDecoration: 'none' }}
                  >
                    <Download size={14} /> Download Resume
                  </a>
                  <button className="btn btn-secondary btn-sm" onClick={() => setSelectedApp(app)}>
                    Application Details
                  </button>
                  {!isFinalized && (
                    <button className="btn btn-danger btn-sm" onClick={() => handleWithdraw(app)}>
                      <XCircle size={14} /> Withdraw
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Application Detail Modal */}
      {selectedApp && (
        <div className="modal-overlay" onClick={() => setSelectedApp(null)}>
          <div className="modal-content" style={{ maxWidth: '720px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 700 }}>{selectedApp.job_title}</h2>
                <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                  {selectedApp.company_name} • Applied {new Date(selectedApp.applied_at).toLocaleString()}
                </div>
              </div>
              <button onClick={() => setSelectedApp(null)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <div className="modal-body">
              <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginBottom: '16px' }}>
                <span className={`badge ${getBadgeClass(selectedApp.status)}`}>{STATUS_LABELS[selectedApp.status] || selectedApp.status}</span>
                <span className="badge badge-primary">AI Match Score: {selectedApp.ai_match_score}%</span>
              </div>

              {selectedApp.cover_letter && (
                <div style={{ marginBottom: '16px' }}>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>Your Cover Letter</h3>
                  <div style={{ background: '#f8fafc', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', fontSize: '0.86rem', whiteSpace: 'pre-wrap' }}>
                    {selectedApp.cover_letter}
                  </div>
                </div>
              )}

              {selectedApp.ai_match_details?.explanation && (
                <div style={{ marginBottom: '16px' }}>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>AI Evaluation Snapshot</h3>
                  <p style={{ fontSize: '0.86rem', color: '#334155' }}>{selectedApp.ai_match_details.explanation}</p>
                </div>
              )}

              {(selectedApp.interviews || []).length > 0 && (
                <div>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px' }}>Interview Invitations</h3>
                  {selectedApp.interviews.map((inv) => (
                    <div key={inv.id} style={{ padding: '12px', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', marginBottom: '8px', background: '#f8fafc' }}>
                      <div style={{ fontWeight: 600 }}>{inv.subject}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
                        Scheduled: {inv.scheduled_at ? new Date(inv.scheduled_at).toLocaleString() : 'TBD'} • Response: {inv.candidate_response}
                      </div>
                      <div style={{ fontSize: '0.84rem', whiteSpace: 'pre-wrap', color: '#334155' }}>{inv.body}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setSelectedApp(null)}>Close</button>
            </div>
          </div>
        </div>
      )}

      {/* Submitted Resume Preview Modal */}
      <ResumePreviewModal
        isOpen={!!previewApp}
        onClose={() => setPreviewApp(null)}
        fileName={previewApp?.resume_file_name || ''}
        previewEndpoint={previewApp ? `/candidate/applications/${previewApp.id}/resume/preview` : ''}
        downloadEndpoint={previewApp ? `/candidate/applications/${previewApp.id}/resume/download` : ''}
        fetchPreviewText={previewApp ? () => api.getApplicationResumePreviewText(previewApp.id) : null}
      />
    </div>
  );
}
