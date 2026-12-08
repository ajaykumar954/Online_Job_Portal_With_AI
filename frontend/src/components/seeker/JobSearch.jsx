import React, { useState, useEffect, useCallback } from 'react';
import {
  Search,
  MapPin,
  Briefcase,
  DollarSign,
  Bookmark,
  BookmarkCheck,
  Sparkles,
  CheckCircle2,
  X,
  UploadCloud,
  FileText,
  ExternalLink,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import * as api from '../../api';

export function JobDetailAndApplyModals({
  inspectingJob,
  onCloseInspect,
  applyingJob,
  onOpenApply,
  onCloseApply,
  resumes,
  onResumeUploaded,
  onApplicationSuccess,
  showToast,
}) {
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [coverLetter, setCoverLetter] = useState('');
  const [confirmStep, setConfirmStep] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [uploadingNew, setUploadingNew] = useState(false);

  useEffect(() => {
    if (applyingJob) {
      const primary = (resumes || []).find((r) => r.is_primary) || (resumes || [])[0];
      setSelectedResumeId(primary ? String(primary.id) : '');
      setCoverLetter('');
      setConfirmStep(false);
    }
  }, [applyingJob, resumes]);

  const handleUploadInlineResume = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingNew(true);
    try {
      const uploaded = await api.uploadResume(file);
      showToast(`Resume "${uploaded.file_name}" uploaded and parsed!`, 'success');
      if (onResumeUploaded) await onResumeUploaded();
      setSelectedResumeId(String(uploaded.id));
    } catch (err) {
      showToast(err.message || 'Resume upload failed.', 'error');
    } finally {
      setUploadingNew(false);
    }
  };

  const handleConfirmSubmit = async () => {
    if (!selectedResumeId) {
      showToast('Please select or upload a resume first.', 'error');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.applyToJob({
        job_id: applyingJob.id,
        resume_id: Number(selectedResumeId),
        cover_letter: coverLetter.trim() || null,
      });
      showToast(`Application submitted for "${res.job_title}"!`, 'success');
      onCloseApply();
      if (onApplicationSuccess) onApplicationSuccess();
    } catch (err) {
      showToast(err.message || 'Application submission failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const selectedResumeObj = (resumes || []).find((r) => String(r.id) === String(selectedResumeId));

  return (
    <>
      {/* Job Details Modal */}
      {inspectingJob && (
        <div className="modal-overlay" onClick={onCloseInspect}>
          <div className="modal-content" style={{ maxWidth: '800px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div className="company-avatar">
                  {inspectingJob.company_logo ? (
                    <img src={inspectingJob.company_logo} alt={inspectingJob.company_name} />
                  ) : (
                    (inspectingJob.company_name || 'R').slice(0, 2).toUpperCase()
                  )}
                </div>
                <div>
                  <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>{inspectingJob.title}</h2>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                    {inspectingJob.company_name} • {inspectingJob.location} • {inspectingJob.work_mode}
                  </div>
                </div>
              </div>
              <button onClick={onCloseInspect} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}>
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '18px' }}>
                <span className="badge badge-primary">{inspectingJob.employment_type}</span>
                <span className="badge badge-neutral">{inspectingJob.experience_level} ({inspectingJob.min_experience_years || 0}+ yrs)</span>
                {inspectingJob.salary_range && <span className="badge badge-success">{inspectingJob.salary_range}</span>}
                {inspectingJob.education_required && <span className="badge badge-neutral">Degree: {inspectingJob.education_required}</span>}
                {inspectingJob.match && (
                  <span className={`match-pill ${inspectingJob.match.match_percentage >= 75 ? 'match-pill-high' : inspectingJob.match.match_percentage >= 55 ? 'match-pill-mid' : 'match-pill-low'}`}>
                    <Sparkles size={13} /> {inspectingJob.match.match_percentage}% AI Match
                  </span>
                )}
              </div>

              {inspectingJob.match && (
                <div style={{ padding: '14px', background: '#f8fafc', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', marginBottom: '18px' }}>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '6px' }}>AI Match Breakdown</div>
                  <p style={{ fontSize: '0.84rem', color: '#334155', marginBottom: '8px' }}>{inspectingJob.match.explanation}</p>
                  <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', fontSize: '0.8rem' }}>
                    <div>
                      <strong>Matching Skills: </strong>
                      {(inspectingJob.match.matched_skills || []).length > 0
                        ? inspectingJob.match.matched_skills.map((s, i) => <span key={i} className="skill-tag skill-tag-matched">✓ {s}</span>)
                        : 'None'}
                    </div>
                    {(inspectingJob.match.missing_skills || []).length > 0 && (
                      <div>
                        <strong>Missing Skills: </strong>
                        {inspectingJob.match.missing_skills.map((s, i) => <span key={i} className="skill-tag skill-tag-missing">✗ {s}</span>)}
                      </div>
                    )}
                  </div>
                </div>
              )}

              <div style={{ marginBottom: '18px' }}>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>Required Skills & Qualifications</h3>
                <div>
                  {(inspectingJob.required_skills || []).map((s, idx) => (
                    <span key={idx} className="skill-tag" style={{ background: '#eef2ff', color: '#3730a3' }}>{s}</span>
                  ))}
                </div>
              </div>

              {(inspectingJob.responsibilities || []).length > 0 && (
                <div style={{ marginBottom: '18px' }}>
                  <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>Key Responsibilities</h3>
                  <ul style={{ paddingLeft: '20px', fontSize: '0.88rem', color: '#334155' }}>
                    {inspectingJob.responsibilities.map((r, i) => <li key={i} style={{ marginBottom: '4px' }}>{r}</li>)}
                  </ul>
                </div>
              )}

              <div style={{ marginBottom: '18px' }}>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>Job Description</h3>
                <div style={{ whiteSpace: 'pre-wrap', fontSize: '0.87rem', color: '#475569', background: '#f8fafc', padding: '14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                  {inspectingJob.description}
                </div>
              </div>

              {(inspectingJob.company_description || inspectingJob.company_website || inspectingJob.company_industry) && (
                <div style={{ padding: '14px', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                  <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '6px' }}>About {inspectingJob.company_name}</h3>
                  {inspectingJob.company_industry && (
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '4px' }}>
                      Industry: {inspectingJob.company_industry} {inspectingJob.company_location ? `• ${inspectingJob.company_location}` : ''}
                    </div>
                  )}
                  {inspectingJob.company_description && (
                    <p style={{ fontSize: '0.85rem', color: '#334155', marginBottom: '6px' }}>{inspectingJob.company_description}</p>
                  )}
                  {inspectingJob.company_website && (
                    <a href={inspectingJob.company_website} target="_blank" rel="noreferrer" style={{ fontSize: '0.82rem', color: 'var(--primary)', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                      Visit Website <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={onCloseInspect}>Close</button>
              {inspectingJob.has_applied && !inspectingJob.reapplication_allowed ? (
                <span className="badge badge-success" style={{ padding: '8px 14px' }}>
                  Already Applied ({inspectingJob.application_status})
                </span>
              ) : (
                <button
                  className="btn btn-primary"
                  onClick={() => {
                    const j = inspectingJob;
                    onCloseInspect();
                    onOpenApply(j);
                  }}
                >
                  Apply Now
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Apply Modal with Resume Selection, Inline Upload, Cover Letter, & Confirmation */}
      {applyingJob && (
        <div className="modal-overlay" onClick={onCloseApply}>
          <div className="modal-content" style={{ maxWidth: '620px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>
                  {confirmStep ? 'Confirm Your Application' : `Apply for ${applyingJob.title}`}
                </h2>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                  {applyingJob.company_name} • {applyingJob.location}
                </div>
              </div>
              <button onClick={onCloseApply} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}>
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              {!confirmStep ? (
                <>
                  <div className="form-group">
                    <label className="form-label">Select Resume to Submit *</label>
                    {(resumes || []).length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
                        {resumes.map((r) => (
                          <label
                            key={r.id}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              padding: '10px 14px',
                              border: `1.5px solid ${String(selectedResumeId) === String(r.id) ? 'var(--primary)' : 'var(--border)'}`,
                              background: String(selectedResumeId) === String(r.id) ? '#eef2ff' : '#ffffff',
                              borderRadius: 'var(--radius-sm)',
                              cursor: 'pointer',
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                              <input
                                type="radio"
                                name="selectedResume"
                                value={r.id}
                                checked={String(selectedResumeId) === String(r.id)}
                                onChange={(e) => setSelectedResumeId(e.target.value)}
                              />
                              <FileText size={16} color="var(--primary)" />
                              <div>
                                <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{r.file_name}</div>
                                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                  {(r.parsed_data?.skills || []).length} extracted skills
                                </div>
                              </div>
                            </div>
                            {r.is_primary && <span className="badge badge-primary">Primary</span>}
                          </label>
                        ))}
                      </div>
                    ) : (
                      <div style={{ padding: '12px', background: '#fffbeb', color: '#92400e', borderRadius: 'var(--radius-sm)', fontSize: '0.85rem', marginBottom: '12px' }}>
                        You haven't uploaded a resume yet. Upload a PDF or DOCX resume below to apply.
                      </div>
                    )}

                    <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                      <UploadCloud size={14} />
                      <span>{uploadingNew ? 'Uploading & Parsing...' : 'Upload a New Resume (PDF / DOCX)'}</span>
                      <input type="file" accept=".pdf,.docx" style={{ display: 'none' }} onChange={handleUploadInlineResume} disabled={uploadingNew} />
                    </label>
                  </div>

                  <div className="form-group">
                    <label className="form-label">Cover Letter (Optional)</label>
                    <textarea
                      className="form-textarea"
                      placeholder="Briefly share why you're a great fit for this role..."
                      value={coverLetter}
                      onChange={(e) => setCoverLetter(e.target.value)}
                    />
                  </div>
                </>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  <div style={{ padding: '14px', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Applying Position</div>
                    <div style={{ fontWeight: 700, fontSize: '1rem' }}>{applyingJob.title} at {applyingJob.company_name}</div>
                  </div>
                  <div style={{ padding: '14px', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Submitted Resume Snapshot</div>
                    <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{selectedResumeObj?.file_name}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '4px' }}>
                      Note: An immutable snapshot of this resume version will be preserved for the recruiter even if you edit or replace your resume later.
                    </div>
                  </div>
                  {coverLetter.trim() && (
                    <div style={{ padding: '14px', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Cover Letter</div>
                      <div style={{ fontSize: '0.85rem', color: '#334155', marginTop: '4px', whiteSpace: 'pre-wrap' }}>{coverLetter}</div>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="modal-footer">
              {confirmStep ? (
                <>
                  <button className="btn btn-secondary" onClick={() => setConfirmStep(false)} disabled={submitting}>Back</button>
                  <button className="btn btn-primary" onClick={handleConfirmSubmit} disabled={submitting}>
                    <CheckCircle2 size={15} />
                    <span>{submitting ? 'Submitting...' : 'Confirm & Submit Application'}</span>
                  </button>
                </>
              ) : (
                <>
                  <button className="btn btn-secondary" onClick={onCloseApply}>Cancel</button>
                  <button
                    className="btn btn-primary"
                    disabled={!selectedResumeId || uploadingNew}
                    onClick={() => setConfirmStep(true)}
                  >
                    Review & Submit
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default function JobSearch({
  onOpenJobDetail,
  onOpenApply,
  onToggleSave,
  refreshTrigger,
}) {
  const [filters, setFilters] = useState({
    q: '',
    location: '',
    experience_level: 'ALL',
    salary_min: '',
    employment_type: 'all',
    work_mode: 'all',
    sort_by: 'latest',
    page: 1,
    page_size: 9,
  });
  const [data, setData] = useState({ total: 0, page: 1, total_pages: 1, jobs: [] });
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const loadJobs = useCallback(async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await api.discoverJobs(filters);
      setData(res);
    } catch (err) {
      console.error('Failed to search jobs:', err);
      setErrorMsg(err.message || 'Unable to load job listings right now.');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs, refreshTrigger]);

  const updateFilter = (key, val) => {
    setFilters((prev) => ({ ...prev, [key]: val, page: key === 'page' ? val : 1 }));
  };

  return (
    <div>
      {/* Search & Filter Panel */}
      <div className="filter-panel">
        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: '240px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              className="form-input"
              style={{ paddingLeft: '38px' }}
              placeholder="Search by job title, company, or skills (e.g. Python, React)..."
              value={filters.q}
              onChange={(e) => updateFilter('q', e.target.value)}
            />
          </div>
          <div style={{ position: 'relative', minWidth: '200px' }}>
            <MapPin size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              className="form-input"
              style={{ paddingLeft: '36px' }}
              placeholder="Location..."
              value={filters.location}
              onChange={(e) => updateFilter('location', e.target.value)}
            />
          </div>
        </div>

        <div className="filter-grid">
          <select className="form-select" value={filters.experience_level} onChange={(e) => updateFilter('experience_level', e.target.value)}>
            <option value="ALL">All Experience Levels</option>
            <option value="FRESHER">Fresher / Entry</option>
            <option value="JUNIOR">Junior (1-3 yrs)</option>
            <option value="MID">Mid-Level (3-6 yrs)</option>
            <option value="SENIOR">Senior (6+ yrs)</option>
            <option value="LEAD">Lead</option>
          </select>

          <select className="form-select" value={filters.employment_type} onChange={(e) => updateFilter('employment_type', e.target.value)}>
            <option value="all">All Employment Types</option>
            <option value="Full-time">Full-time</option>
            <option value="Part-time">Part-time</option>
            <option value="Contract">Contract</option>
            <option value="Internship">Internship</option>
          </select>

          <select className="form-select" value={filters.work_mode} onChange={(e) => updateFilter('work_mode', e.target.value)}>
            <option value="all">All Work Modes</option>
            <option value="Remote">Remote</option>
            <option value="Hybrid">Hybrid</option>
            <option value="On-site">On-site</option>
          </select>

          <input
            type="number"
            className="form-input"
            placeholder="Min Salary (e.g. 60000)"
            value={filters.salary_min}
            onChange={(e) => updateFilter('salary_min', e.target.value)}
          />

          <select className="form-select" value={filters.sort_by} onChange={(e) => updateFilter('sort_by', e.target.value)}>
            <option value="latest">Sort: Latest Posted</option>
            <option value="relevance">Sort: Best AI Match</option>
            <option value="salary">Sort: Highest Salary</option>
          </select>
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', fontSize: '0.88rem', color: 'var(--text-muted)' }}>
        <span>Showing <strong>{data.jobs.length}</strong> of <strong>{data.total}</strong> active opportunities</span>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => setFilters({ q: '', location: '', experience_level: 'ALL', salary_min: '', employment_type: 'all', work_mode: 'all', sort_by: 'latest', page: 1, page_size: 9 })}
        >
          Reset Filters
        </button>
      </div>

      {errorMsg ? (
        <div className="empty-state">
          <div className="empty-icon"><Briefcase size={38} /></div>
          <div className="empty-title">Could not load jobs</div>
          <div className="empty-desc">{errorMsg}</div>
          <button type="button" className="btn btn-primary btn-sm" onClick={loadJobs}>Retry</button>
        </div>
      ) : loading ? (
        <div className="portal-job-grid">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card">
              <div className="skeleton-line" style={{ width: '70%', marginBottom: '10px' }} />
              <div className="skeleton-line" style={{ width: '50%', marginBottom: '16px' }} />
              <div className="skeleton-line" style={{ width: '90%' }} />
            </div>
          ))}
        </div>
      ) : data.jobs.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Briefcase size={38} /></div>
          <div className="empty-title">No matching jobs found</div>
          <div className="empty-desc">Try broadening your search keywords or resetting filters.</div>
        </div>
      ) : (
        <>
          <div className="portal-job-grid">
            {data.jobs.map((job) => {
              const pct = job.match?.match_percentage;
              return (
                <div key={job.id} className="job-card">
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px', marginBottom: '12px' }}>
                      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                        <div className="company-avatar">
                          {job.company_logo ? (
                            <img src={job.company_logo} alt={job.company_name} />
                          ) : (
                            (job.company_name || 'IQ').slice(0, 2).toUpperCase()
                          )}
                        </div>
                        <div>
                          <h3 style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--text-main)', cursor: 'pointer' }} onClick={() => onOpenJobDetail(job)}>
                            {job.title}
                          </h3>
                          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{job.company_name}</div>
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => onToggleSave(job)}
                        title={job.is_saved ? 'Remove from Saved' : 'Save Job'}
                        style={{ color: job.is_saved ? 'var(--primary)' : 'var(--text-muted)' }}
                      >
                        {job.is_saved ? <BookmarkCheck size={15} /> : <Bookmark size={15} />}
                      </button>
                    </div>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '12px' }}>
                      <span className="badge badge-neutral"><MapPin size={11} style={{ marginRight: '3px' }} /> {job.location}</span>
                      <span className="badge badge-neutral">{job.work_mode}</span>
                      <span className="badge badge-neutral">{job.employment_type}</span>
                      <span className="badge badge-neutral">{job.experience_level} ({job.min_experience_years || 0}+ yrs)</span>
                      {job.salary_range && <span className="badge badge-success"><DollarSign size={11} /> {job.salary_range}</span>}
                    </div>

                    {pct !== undefined && (
                      <div style={{ marginBottom: '10px' }}>
                        <span className={`match-pill ${pct >= 75 ? 'match-pill-high' : pct >= 55 ? 'match-pill-mid' : 'match-pill-low'}`}>
                          <Sparkles size={12} /> {pct}% AI Match
                        </span>
                      </div>
                    )}

                    <div>
                      {(job.required_skills || []).slice(0, 5).map((s, idx) => (
                        <span key={idx} className="skill-tag">{s}</span>
                      ))}
                      {(job.required_skills || []).length > 5 && (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          +{job.required_skills.length - 5}
                        </span>
                      )}
                    </div>
                  </div>

                  <div style={{ paddingTop: '12px', borderTop: '1px solid var(--border-light)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      Posted {new Date(job.created_at).toLocaleDateString()}
                    </span>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => onOpenJobDetail(job)}>
                        View Details
                      </button>
                      {job.has_applied && !job.reapplication_allowed ? (
                        <span className="badge badge-success">{job.application_status}</span>
                      ) : (
                        <button className="btn btn-primary btn-sm" onClick={() => onOpenApply(job)}>
                          Apply
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {data.total_pages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '12px', marginTop: '24px' }}>
              <button
                className="btn btn-secondary btn-sm"
                disabled={data.page <= 1}
                onClick={() => updateFilter('page', data.page - 1)}
              >
                <ChevronLeft size={15} /> Previous
              </button>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                Page {data.page} of {data.total_pages}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                disabled={data.page >= data.total_pages}
                onClick={() => updateFilter('page', data.page + 1)}
              >
                Next <ChevronRight size={15} />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
