import React, { useState, useEffect, useCallback } from 'react';
import { ListOrdered, Eye, Download, CalendarCheck, CheckCircle2 } from 'lucide-react';
import * as api from '../../api';
import { getAuthFileUrl } from '../../api';
import ResumePreviewModal from '../ResumePreviewModal';

export default function RecruiterShortlistPage({ jobs, onOpenScheduleInterview, onRefreshGlobal, showToast }) {
  const [selectedJobId, setSelectedJobId] = useState('');
  const [shortlisted, setShortlisted] = useState([]);
  const [loading, setLoading] = useState(false);
  const [previewApp, setPreviewApp] = useState(null);

  const loadShortlisted = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getRecruiterApplicants({
        job_id: selectedJobId || undefined,
        status_filter: 'SHORTLISTED',
      });
      setShortlisted(res);
    } catch (err) {
      showToast(err.message || 'Failed to load shortlisted candidates.', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedJobId, showToast]);

  useEffect(() => {
    loadShortlisted();
  }, [loadShortlisted]);

  const handleMarkSelected = async (appId) => {
    try {
      await api.updateApplicationStatus(appId, { status: 'SELECTED' });
      showToast('Candidate marked as SELECTED!', 'success');
      loadShortlisted();
      if (onRefreshGlobal) onRefreshGlobal();
    } catch (err) {
      showToast(err.message || 'Failed to update status.', 'error');
    }
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <label className="form-label" style={{ margin: 0 }}>Filter by Job:</label>
          <select className="form-select" style={{ maxWidth: '340px' }} value={selectedJobId} onChange={(e) => setSelectedJobId(e.target.value)}>
            <option value="">All My Job Postings</option>
            {(jobs || []).map((j) => (
              <option key={j.id} value={j.id}>#{j.id} - {j.title}</option>
            ))}
          </select>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={loadShortlisted}>Refresh</button>
      </div>

      {loading ? (
        <div className="card"><div className="skeleton-line" style={{ width: '50%' }} /></div>
      ) : shortlisted.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><ListOrdered size={38} /></div>
          <div className="empty-title">No shortlisted candidates yet</div>
          <div className="empty-desc">Shortlist top applicants from the Applicants tab to manage them here.</div>
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Candidate</th>
                <th>Applied Job</th>
                <th>AI Match</th>
                <th>Experience</th>
                <th>Resume</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {shortlisted.map((app) => (
                <tr key={app.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{app.candidate_name}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{app.candidate_email}</div>
                  </td>
                  <td>{app.job_title}</td>
                  <td><span className="badge badge-success">{app.ai_match_score}%</span></td>
                  <td>{app.total_experience_years} yrs</td>
                  <td>{app.resume_file_name}</td>
                  <td style={{ textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: '6px' }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => setPreviewApp(app)} title="Preview Resume">
                        <Eye size={14} />
                      </button>
                      <a
                        href={getAuthFileUrl(`/recruiter/applications/${app.id}/resume/download`)}
                        className="btn btn-secondary btn-sm"
                        download={app.resume_file_name}
                        style={{ textDecoration: 'none' }}
                        title="Download Resume"
                      >
                        <Download size={14} />
                      </a>
                      <button className="btn btn-primary btn-sm" onClick={() => onOpenScheduleInterview(app)}>
                        <CalendarCheck size={14} /> Schedule
                      </button>
                      <button className="btn btn-success btn-sm" onClick={() => handleMarkSelected(app.id)}>
                        <CheckCircle2 size={14} /> Select
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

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
