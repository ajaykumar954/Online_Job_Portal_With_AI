import React, { useState, useEffect } from 'react';
import {
  CalendarCheck,
  Send,
  CheckCircle,
  XCircle,
  Clock,
  Eye,
  Trash2,
  Mail,
  Plus,
  X,
} from 'lucide-react';

export default function InterviewManager({
  interviews,
  candidates,
  jobs,
  loading,
  onGenerateInterview,
  onSendInterview,
  onUpdateInterview,
  onDeleteInterview,
  modalState,
  onCloseModal,
  isSubmitting,
}) {
  const [selectedInterview, setSelectedInterview] = useState(null);
  const [activeForm, setActiveForm] = useState({
    candidate_id: modalState?.candidateId || '',
    job_description_id: modalState?.jobId || '',
    interview_type: 'technical',
    scheduled_at: '',
    custom_notes: '',
  });

  useEffect(() => {
    if (modalState?.isOpen) {
      setActiveForm((prev) => ({
        ...prev,
        candidate_id: modalState.candidateId || prev.candidate_id || (candidates && candidates[0]?.id) || '',
        job_description_id: modalState.jobId || prev.job_description_id || (jobs && jobs[0]?.id) || '',
      }));
    }
  }, [modalState?.isOpen, modalState?.candidateId, modalState?.jobId, candidates, jobs]);

  const getStatusBadge = (status) => {
    switch (status) {
      case 'SENT':
        return <span className="badge badge-success">Sent</span>;
      case 'DRAFT':
        return <span className="badge badge-warning">Draft</span>;
      case 'COMPLETED':
        return <span className="badge badge-primary">Completed</span>;
      case 'CANCELLED':
        return <span className="badge badge-danger">Cancelled</span>;
      default:
        return <span className="badge badge-neutral">{status}</span>;
    }
  };

  const handleCreateSubmit = (e) => {
    e.preventDefault();
    if (!activeForm.candidate_id || !activeForm.job_description_id) {
      alert('Candidate and Job opening must both be selected.');
      return;
    }

    onGenerateInterview({
      candidate_id: Number(activeForm.candidate_id),
      job_description_id: Number(activeForm.job_description_id),
      interview_type: activeForm.interview_type,
      scheduled_at: activeForm.scheduled_at ? new Date(activeForm.scheduled_at).toISOString() : null,
      custom_notes: activeForm.custom_notes || null,
    });
  };

  const handleSend = async (interview) => {
    if (!interview?.id) return;
    onSendInterview(interview.id);
  };

  const handleStatus = async (interview, newStatus) => {
    if (!interview?.id) return;
    onUpdateInterview(interview.id, { status: newStatus });
  };

  const handleDelete = async (interview) => {
    if (!interview?.id) return;
    if (window.confirm('Are you sure you want to delete this interview record?')) {
      onDeleteInterview(interview.id);
    }
  };

  return (
    <div>
      {/* Action Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '24px',
          gap: '16px',
        }}
      >
        <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', margin: 0 }}>
          Manage structured candidate interview stages (Technical, Behavioral, Final) and dispatch email invitations.
        </p>
        <button
          className="btn btn-primary"
          onClick={() => {
            setActiveForm({
              candidate_id: (candidates && candidates[0]?.id) || '',
              job_description_id: (jobs && jobs[0]?.id) || '',
              interview_type: 'technical',
              scheduled_at: '',
              custom_notes: '',
            });
            onCloseModal(false); // open fresh modal
          }}
        >
          <Plus size={16} />
          <span>New Invitation</span>
        </button>
      </div>

      {/* Interviews Table */}
      {loading && (!interviews || interviews.length === 0) ? (
        <div className="empty-state">
          <div className="empty-title">Loading interviews...</div>
        </div>
      ) : !interviews || interviews.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">
            <CalendarCheck size={40} />
          </div>
          <div className="empty-title">No interviews scheduled yet</div>
          <div className="empty-desc">
            Generate an AI interview invitation from candidate matching, the shortlist, or click the button below.
          </div>
          <button
            className="btn btn-primary btn-sm"
            onClick={() => {
              setActiveForm({
                candidate_id: (candidates && candidates[0]?.id) || '',
                job_description_id: (jobs && jobs[0]?.id) || '',
                interview_type: 'technical',
                scheduled_at: '',
                custom_notes: '',
              });
              onCloseModal(false);
            }}
            style={{ marginTop: '12px' }}
          >
            <Plus size={14} /> Schedule Interview
          </button>
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Candidate</th>
                <th>Job Position</th>
                <th>Interview Round</th>
                <th>Scheduled Date</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {interviews.map((inv) => (
                <tr key={inv.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{inv.candidate_name || `Candidate #${inv.candidate_id}`}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{inv.email}</div>
                  </td>

                  <td style={{ fontWeight: 500 }}>
                    {inv.job_title || `Job #${inv.job_description_id}`}
                  </td>

                  <td>
                    <span className="badge badge-neutral" style={{ textTransform: 'capitalize' }}>
                      {inv.interview_type}
                    </span>
                  </td>

                  <td style={{ fontSize: '0.85rem' }}>
                    {inv.scheduled_at ? (
                      new Date(inv.scheduled_at).toLocaleString([], {
                        dateStyle: 'medium',
                        timeStyle: 'short',
                      })
                    ) : (
                      <span style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>TBD</span>
                    )}
                  </td>

                  <td>{getStatusBadge(inv.status)}</td>

                  <td style={{ textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: '6px', alignItems: 'center' }}>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => setSelectedInterview(inv)}
                        title="View Invitation Email"
                      >
                        <Eye size={13} />
                      </button>

                      {inv.status === 'DRAFT' && (
                        <button
                          className="btn btn-primary btn-sm"
                          onClick={() => handleSend(inv)}
                          title="Dispatch Invitation Email"
                        >
                          <Send size={13} />
                        </button>
                      )}

                      {inv.status !== 'COMPLETED' && inv.status !== 'CANCELLED' && (
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleStatus(inv, 'COMPLETED')}
                          title="Mark Round Completed"
                          style={{ color: 'var(--success)' }}
                        >
                          <CheckCircle size={13} />
                        </button>
                      )}

                      {inv.status !== 'CANCELLED' && (
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleStatus(inv, 'CANCELLED')}
                          title="Cancel Interview"
                          style={{ color: 'var(--danger)' }}
                        >
                          <XCircle size={13} />
                        </button>
                      )}

                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDelete(inv)}
                        title="Delete Record"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal: Generate New Interview */}
      {modalState?.isOpen && (
        <div className="modal-overlay" onClick={() => onCloseModal(true)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ fontSize: '1.2rem', fontWeight: 600 }}>Generate Interview Invitation</h2>
              <button
                onClick={() => onCloseModal(true)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreateSubmit}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Candidate *</label>
                  <select
                    className="form-select"
                    value={activeForm.candidate_id}
                    onChange={(e) => setActiveForm({ ...activeForm, candidate_id: e.target.value })}
                    required
                  >
                    <option value="">-- Choose Candidate --</option>
                    {(candidates || []).map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name || `Candidate #${c.id}`} ({c.email || c.file_name})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Job Opening *</label>
                  <select
                    className="form-select"
                    value={activeForm.job_description_id}
                    onChange={(e) => setActiveForm({ ...activeForm, job_description_id: e.target.value })}
                    required
                  >
                    <option value="">-- Choose Job --</option>
                    {(jobs || []).map((j) => (
                      <option key={j.id} value={j.id}>
                        #{j.id} - {j.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Interview Type / Round *</label>
                  <select
                    className="form-select"
                    value={activeForm.interview_type}
                    onChange={(e) => setActiveForm({ ...activeForm, interview_type: e.target.value })}
                  >
                    <option value="technical">Technical Round</option>
                    <option value="behavioral">Behavioral / Culture Round</option>
                    <option value="final">Final Leadership Review</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Scheduled Date & Time (Optional)</label>
                  <input
                    type="datetime-local"
                    className="form-input"
                    value={activeForm.scheduled_at}
                    onChange={(e) => setActiveForm({ ...activeForm, scheduled_at: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Custom Notes / Focus Areas</label>
                  <textarea
                    className="form-textarea"
                    style={{ minHeight: '80px' }}
                    placeholder="e.g. Focus on microservice architecture and async SQL query optimization..."
                    value={activeForm.custom_notes}
                    onChange={(e) => setActiveForm({ ...activeForm, custom_notes: e.target.value })}
                  />
                </div>
              </div>

              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => onCloseModal(true)} disabled={isSubmitting}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
                  {isSubmitting ? 'Generating AI Invitation...' : 'Generate Invitation Draft'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: View Email Invitation Body */}
      {selectedInterview && (
        <div className="modal-overlay" onClick={() => setSelectedInterview(null)}>
          <div className="modal-content" style={{ maxWidth: '680px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <span className="badge badge-primary" style={{ marginBottom: '4px' }}>
                  {selectedInterview.interview_type} Interview
                </span>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 600 }}>{selectedInterview.subject}</h2>
              </div>
              <button
                onClick={() => setSelectedInterview(null)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              >
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '16px' }}>
                Recipient: <strong style={{ color: 'var(--text-main)' }}>{selectedInterview.email}</strong> • Status:{' '}
                {getStatusBadge(selectedInterview.status)}
              </div>

              <div
                style={{
                  background: '#f8fafc',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '16px',
                  whiteSpace: 'pre-wrap',
                  fontFamily: 'inherit',
                  fontSize: '0.9rem',
                  lineHeight: '1.6',
                  color: '#334155',
                }}
              >
                {selectedInterview.body}
              </div>
            </div>

            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setSelectedInterview(null)}>
                Close
              </button>
              {selectedInterview.status === 'DRAFT' && (
                <button
                  className="btn btn-primary"
                  onClick={() => {
                    handleSend(selectedInterview);
                    setSelectedInterview(null);
                  }}
                >
                  <Send size={14} />
                  <span>Send Invitation Email</span>
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
