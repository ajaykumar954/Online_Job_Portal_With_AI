import React, { useState, useEffect } from 'react';
import {
  Briefcase,
  Plus,
  Edit2,
  Trash2,
  Users,
  Lock,
  Unlock,
  MapPin,
  X,
  Sparkles,
} from 'lucide-react';
import * as api from '../../api';

export default function RecruiterJobsPage({
  jobs,
  onRefresh,
  onViewApplicants,
  showToast,
  externalCreateTrigger,
}) {
  const [modalOpen, setModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState(null);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    title: '',
    description: '',
    location: '',
    salary_range: '',
    employment_type: 'Full-time',
    work_mode: 'On-site',
    experience_level: 'MID',
    status: 'ACTIVE',
  });

  useEffect(() => {
    if (externalCreateTrigger > 0) {
      openCreateModal();
    }
  }, [externalCreateTrigger]);

  const openCreateModal = () => {
    setEditingJob(null);
    setForm({
      title: '',
      description: '',
      location: '',
      salary_range: '',
      employment_type: 'Full-time',
      work_mode: 'On-site',
      experience_level: 'MID',
      status: 'ACTIVE',
    });
    setModalOpen(true);
  };

  const openEditModal = (job) => {
    setEditingJob(job);
    setForm({
      title: job.title || '',
      description: job.description || '',
      location: job.location || '',
      salary_range: job.salary_range || '',
      employment_type: job.employment_type || 'Full-time',
      work_mode: job.work_mode || 'On-site',
      experience_level: job.experience_level || 'MID',
      status: job.status || 'ACTIVE',
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingJob) {
        await api.updateRecruiterJob(editingJob.id, form);
        showToast(`Updated "${form.title}".`, 'success');
      } else {
        await api.createRecruiterJob(form);
        showToast(`Posted "${form.title}"! Candidates can now discover and apply.`, 'success');
      }
      setModalOpen(false);
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to save job posting.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleStatus = async (job) => {
    const next = job.status === 'ACTIVE' ? 'CLOSED' : 'ACTIVE';
    try {
      await api.toggleRecruiterJobStatus(job.id, next);
      showToast(`Job "${job.title}" marked ${next}.`, 'info');
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to update job status.', 'error');
    }
  };

  const handleDelete = async (job) => {
    if (!window.confirm(`Delete job "${job.title}" and its applications?`)) return;
    try {
      await api.deleteRecruiterJob(job.id);
      showToast('Job posting deleted.', 'info');
      await onRefresh();
    } catch (err) {
      showToast(err.message || 'Failed to delete job.', 'error');
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', flexWrap: 'wrap', gap: '12px' }}>
        <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', margin: 0 }}>
          Create, edit, close, or inspect applicants for your company's job postings.
        </p>
        <button className="btn btn-primary" onClick={openCreateModal}>
          <Plus size={16} /> Create New Job Posting
        </button>
      </div>

      {(jobs || []).length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Briefcase size={38} /></div>
          <div className="empty-title">No job postings created yet</div>
          <div className="empty-desc">Post your first opening so job seekers can discover it and submit their resumes.</div>
          <button className="btn btn-primary btn-sm" onClick={openCreateModal}>
            <Plus size={14} /> Post First Job
          </button>
        </div>
      ) : (
        <div className="portal-job-grid">
          {jobs.map((job) => (
            <div key={job.id} className="job-card">
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                  <span className={`badge ${job.status === 'ACTIVE' ? 'badge-success' : 'badge-neutral'}`}>{job.status}</span>
                  <span style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                    {new Date(job.created_at).toLocaleDateString()}
                  </span>
                </div>

                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '6px' }}>{job.title}</h3>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                  <MapPin size={12} /> <span>{job.location}</span> • <span>{job.work_mode}</span> • <span>{job.employment_type}</span>
                </div>
                {job.salary_range && <div style={{ marginBottom: '10px' }}><span className="badge badge-primary">{job.salary_range}</span></div>}

                <div>
                  {(job.required_skills || []).slice(0, 5).map((s, idx) => (
                    <span key={idx} className="skill-tag">{s}</span>
                  ))}
                </div>
              </div>

              <div style={{ paddingTop: '12px', borderTop: '1px solid var(--border-light)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <button className="btn btn-primary btn-sm" onClick={() => onViewApplicants(job.id)}>
                  <Users size={14} /> Applicants ({job.applicants_count || 0})
                </button>
                <div style={{ display: 'flex', gap: '6px' }}>
                  <button className="btn btn-secondary btn-sm" onClick={() => openEditModal(job)} title="Edit">
                    <Edit2 size={13} />
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={() => handleToggleStatus(job)} title={job.status === 'ACTIVE' ? 'Close Job' : 'Reopen Job'}>
                    {job.status === 'ACTIVE' ? <Lock size={13} /> : <Unlock size={13} />}
                  </button>
                  <button className="btn btn-danger btn-sm" onClick={() => handleDelete(job)} title="Delete">
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create / Edit Job Modal */}
      {modalOpen && (
        <div className="modal-overlay" onClick={() => setModalOpen(false)}>
          <div className="modal-content" style={{ maxWidth: '720px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>
                {editingJob ? 'Edit Job Posting' : 'Post a New Job'}
              </h2>
              <button onClick={() => setModalOpen(false)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Job Title *</label>
                  <input className="form-input" placeholder="e.g. Senior Python Developer" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px' }}>
                  <div className="form-group">
                    <label className="form-label">Location</label>
                    <input className="form-input" placeholder="e.g. Bangalore, IN" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Salary Range</label>
                    <input className="form-input" placeholder="e.g. $90,000 - $120,000" value={form.salary_range} onChange={(e) => setForm({ ...form, salary_range: e.target.value })} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Work Mode</label>
                    <select className="form-select" value={form.work_mode} onChange={(e) => setForm({ ...form, work_mode: e.target.value })}>
                      <option value="On-site">On-site</option>
                      <option value="Remote">Remote</option>
                      <option value="Hybrid">Hybrid</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Employment Type</label>
                    <select className="form-select" value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
                      <option value="Full-time">Full-time</option>
                      <option value="Part-time">Part-time</option>
                      <option value="Contract">Contract</option>
                      <option value="Internship">Internship</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Experience Level</label>
                    <select className="form-select" value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })}>
                      <option value="FRESHER">Fresher</option>
                      <option value="JUNIOR">Junior</option>
                      <option value="MID">Mid-Level</option>
                      <option value="SENIOR">Senior</option>
                      <option value="LEAD">Lead</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Status</label>
                    <select className="form-select" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                      <option value="ACTIVE">Active (Visible to Candidates)</option>
                      <option value="CLOSED">Closed</option>
                    </select>
                  </div>
                </div>

                <div className="form-group">
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                    <label className="form-label" style={{ margin: 0 }}>Full Job Description & Requirements *</label>
                    <span style={{ fontSize: '0.75rem', color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Sparkles size={12} /> Auto-parsed by AI
                    </span>
                  </div>
                  <textarea
                    className="form-textarea"
                    style={{ minHeight: '170px' }}
                    placeholder="Responsibilities, required technical skills (e.g., Python, Django, SQL, AWS), experience, education..."
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    minLength={10}
                    required
                  />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Saving & Extracting Skills...' : editingJob ? 'Save Changes' : 'Publish Job'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
