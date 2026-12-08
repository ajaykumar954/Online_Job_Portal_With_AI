import React, { useState, useEffect } from 'react';
import { CalendarCheck, Plus, Send, CheckCircle, XCircle, Trash2, Eye, X } from 'lucide-react';
import * as api from '../../api';

export default function RecruiterInterviewsPage({
  interviews,
  applicants,
  preselectedApplication,
  onClearPreselected,
  onRefresh,
  showToast,
}) {
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedInterview, setSelectedInterview] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    application_id: '',
    interview_type: 'technical',
    scheduled_at: '',
    custom_notes: '',
    send_immediately: false,
  });

  useEffect(() => {
    if (preselectedApplication) {
      setForm({
        application_id: String(preselectedApplication.id),
        interview_type: 'technical',
        scheduled_at: '',
        custom_notes: '',
        send_immediately: false,
      });
      setModalOpen(true);
    }
  }, [preselectedApplication]);

  const handleSchedule = async (e) => {
    e.preventDefault();
    if (!form.application_id) return;
    setSubmitting(true);
    try {
      await api.scheduleApplicantInterview({
        application_id: Number(form.application_id),
        interview_type: form.interview_type,
        scheduled_at: form.scheduled_at ? new Date(form.scheduled_at).toISOString() : null,
        custom_notes: form.custom_notes || null,
        send_immediately: form.send_immediately,
      });
      showToast('Interview scheduled and candidate notified!', 'success');
      setModalOpen(false);
      if (onClearPreselected) onClearPreselected();
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to schedule interview.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSend = async (inv) => {
    try {
      const res = await api.sendRecruiterInterview(inv.id);
      showToast(res.sent ? `Email sent to ${res.email}` : res.message, res.sent ? 'success' : 'info');
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to send invitation.', 'error');
    }
  };

  const handleUpdateStatus = async (inv, status) => {
    try {
      await api.updateRecruiterInterview(inv.id, { status });
      showToast(`Interview marked ${status}.`, 'info');
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to update interview.', 'error');
    }
  };

  const handleDelete = async (inv) => {
    if (!window.confirm('Delete this interview record?')) return;
    try {
      await api.deleteRecruiterInterview(inv.id);
      showToast('Interview deleted.', 'info');
      onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to delete interview.', 'error');
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', flexWrap: 'wrap', gap: '12px' }}>
        <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', margin: 0 }}>
          Schedule interviews directly with applicants and track their responses.
        </p>
        <button
          className="btn btn-primary"
          onClick={() => {
            setForm({
              application_id: (applicants && applicants[0]?.id) ? String(applicants[0].id) : '',
              interview_type: 'technical',
              scheduled_at: '',
              custom_notes: '',
              send_immediately: false,
            });
            setModalOpen(true);
          }}
        >
          <Plus size={16} /> Schedule Interview
        </button>
      </div>

      {(interviews || []).length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><CalendarCheck size={38} /></div>
          <div className="empty-title">No interviews scheduled yet</div>
          <div className="empty-desc">Schedule an interview from Applicants, Shortlisted Candidates, or using the button above.</div>
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Candidate</th>
                <th>Job Position</th>
                <th>Round</th>
                <th>Scheduled Time</th>
                <th>Email Status</th>
                <th>Candidate RSVP</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {interviews.map((inv) => (
                <tr key={inv.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{inv.candidate_name}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{inv.email}</div>
                  </td>
                  <td>{inv.job_title}</td>
                  <td><span className="badge badge-neutral">{inv.interview_type}</span></td>
                  <td style={{ fontSize: '0.84rem' }}>{inv.scheduled_at ? new Date(inv.scheduled_at).toLocaleString() : 'TBD'}</td>
                  <td><span className={`badge ${inv.status === 'SENT' || inv.status === 'COMPLETED' ? 'badge-success' : 'badge-warning'}`}>{inv.status}</span></td>
                  <td>
                    <span className={`badge ${inv.candidate_response === 'ACCEPTED' ? 'badge-success' : inv.candidate_response === 'DECLINED' ? 'badge-danger' : 'badge-neutral'}`}>
                      {inv.candidate_response || 'PENDING'}
                    </span>
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: '6px' }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => setSelectedInterview(inv)} title="View Email">
                        <Eye size={13} />
                      </button>
                      {inv.status === 'DRAFT' && (
                        <button className="btn btn-primary btn-sm" onClick={() => handleSend(inv)} title="Send Email">
                          <Send size={13} />
                        </button>
                      )}
                      {inv.status !== 'COMPLETED' && (
                        <button className="btn btn-secondary btn-sm" onClick={() => handleUpdateStatus(inv, 'COMPLETED')} style={{ color: 'var(--success)' }}>
                          <CheckCircle size={13} />
                        </button>
                      )}
                      {inv.status !== 'CANCELLED' && (
                        <button className="btn btn-secondary btn-sm" onClick={() => handleUpdateStatus(inv, 'CANCELLED')} style={{ color: 'var(--danger)' }}>
                          <XCircle size={13} />
                        </button>
                      )}
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(inv)}>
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

      {modalOpen && (
        <div className="modal-overlay" onClick={() => setModalOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>Schedule Applicant Interview</h2>
              <button onClick={() => setModalOpen(false)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <form onSubmit={handleSchedule}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Applicant *</label>
                  <select className="form-select" value={form.application_id} onChange={(e) => setForm({ ...form, application_id: e.target.value })} required>
                    <option value="">-- Select Applicant --</option>
                    {(applicants || []).map((a) => (
                      <option key={a.id} value={a.id}>{a.candidate_name} — {a.job_title} ({a.ai_match_score}% match)</option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Interview Round</label>
                  <select className="form-select" value={form.interview_type} onChange={(e) => setForm({ ...form, interview_type: e.target.value })}>
                    <option value="technical">Technical Round</option>
                    <option value="behavioral">Behavioral Round</option>
                    <option value="final">Final Leadership Round</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Scheduled Date & Time</label>
                  <input type="datetime-local" className="form-input" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
                </div>
                <div className="form-group">
                  <label className="form-label">Notes / Meeting Details</label>
                  <textarea className="form-textarea" style={{ minHeight: '80px' }} value={form.custom_notes} onChange={(e) => setForm({ ...form, custom_notes: e.target.value })} />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? 'Scheduling...' : 'Schedule & Notify Candidate'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {selectedInterview && (
        <div className="modal-overlay" onClick={() => setSelectedInterview(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>{selectedInterview.subject}</h2>
              <button onClick={() => setSelectedInterview(null)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <div className="modal-body">
              <div style={{ whiteSpace: 'pre-wrap', background: '#f8fafc', padding: '14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', fontSize: '0.88rem' }}>
                {selectedInterview.body}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
