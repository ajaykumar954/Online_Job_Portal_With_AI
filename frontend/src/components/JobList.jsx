import React, { useState } from 'react';
import {
  Briefcase,
  Search,
  Plus,
  Eye,
  Edit2,
  Trash2,
  Sparkles,
  MapPin,
  Calendar,
} from 'lucide-react';

export default function JobList({
  jobs,
  loading,
  onOpenCreate,
  onSelectJob,
  onEditJob,
  onDeleteJob,
  onRunMatching,
}) {
  const [searchTerm, setSearchTerm] = useState('');

  const filteredJobs = (jobs || []).filter((j) => {
    const term = searchTerm.toLowerCase();
    return (
      j.title.toLowerCase().includes(term) ||
      (j.description && j.description.toLowerCase().includes(term))
    );
  });

  const handleDelete = (e, job) => {
    e.stopPropagation();
    if (!job?.id) {
      alert('Error: Invalid job ID');
      return;
    }
    if (window.confirm(`Are you sure you want to delete job: "${job.title}"?`)) {
      onDeleteJob(job.id);
    }
  };

  const handleEdit = (e, job) => {
    e.stopPropagation();
    if (!job?.id) {
      alert('Error: Invalid job ID');
      return;
    }
    onEditJob(job);
  };

  const handleMatch = (e, job) => {
    e.stopPropagation();
    if (!job?.id) {
      alert('Error: Invalid job ID');
      return;
    }
    onRunMatching(job.id);
  };

  return (
    <div>
      {/* Action and Search Bar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '24px',
          gap: '16px',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ position: 'relative', flex: 1, minWidth: '280px', maxWidth: '460px' }}>
          <Search
            size={18}
            style={{
              position: 'absolute',
              left: '12px',
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--text-muted)',
            }}
          />
          <input
            type="text"
            className="form-input"
            style={{ paddingLeft: '38px' }}
            placeholder="Search job titles or requirements..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <button className="btn btn-primary" onClick={onOpenCreate}>
          <Plus size={16} />
          <span>New Job Opening</span>
        </button>
      </div>

      {loading && (!jobs || jobs.length === 0) ? (
        <div className="empty-state">
          <div className="empty-title">Loading job postings...</div>
        </div>
      ) : filteredJobs.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">
            <Briefcase size={40} />
          </div>
          <div className="empty-title">
            {searchTerm ? 'No matching job postings found' : 'No job descriptions created yet'}
          </div>
          <div className="empty-desc">
            {searchTerm
              ? 'Try modifying your search criteria.'
              : 'Create a job description or seed demo data to get started with recruitment matching.'}
          </div>
          {!searchTerm && (
            <button className="btn btn-primary btn-sm" onClick={onOpenCreate} style={{ marginTop: '12px' }}>
              <Plus size={14} /> Create Job Description
            </button>
          )}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {filteredJobs.map((job) => {
            const reqs = job.structured_data?.requirements || {};
            const rawSkills = reqs.required_skills;
            const skills = Array.isArray(rawSkills)
              ? rawSkills
              : rawSkills && typeof rawSkills === 'object'
                ? [...(rawSkills.technical || []), ...(rawSkills.tools || []), ...(rawSkills.languages || [])]
                : [];
            const minExp = reqs.min_experience_years || 0;
            const expLevel = reqs.experience_level || 'MID';

            return (
              <div
                key={job.id}
                className="card"
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  cursor: 'pointer',
                  transition: 'transform 0.15s ease, box-shadow 0.15s ease',
                }}
                onClick={() => onSelectJob(job)}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                    <span className="badge badge-primary">ID #{job.id}</span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      {new Date(job.created_at).toLocaleDateString()}
                    </span>
                  </div>

                  <h3 style={{ fontSize: '1.15rem', fontWeight: 600, color: 'var(--text-main)', marginBottom: '8px' }}>
                    {job.title}
                  </h3>

                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '14px' }}>
                    <span className="badge badge-neutral">
                      {expLevel} ({minExp}+ yrs)
                    </span>
                    {reqs.education_required && (
                      <span className="badge badge-neutral">{reqs.education_required}</span>
                    )}
                    <span className="badge badge-neutral">{reqs.remote_work || 'On-site'}</span>
                  </div>

                  {/* Skills preview */}
                  <div style={{ marginBottom: '16px' }}>
                    <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '6px' }}>
                      Key Skills:
                    </div>
                    <div>
                      {skills.slice(0, 5).map((s, idx) => (
                        <span key={idx} className="skill-tag">
                          {s}
                        </span>
                      ))}
                      {skills.length > 5 && (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          +{skills.length - 5} more
                        </span>
                      )}
                      {skills.length === 0 && (
                        <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>General role</span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Footer Buttons */}
                <div
                  style={{
                    paddingTop: '16px',
                    borderTop: '1px solid var(--border-light)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={(e) => handleMatch(e, job)}
                    title="Run AI Matching"
                  >
                    <Sparkles size={14} />
                    <span>Match Candidates</span>
                  </button>

                  <div style={{ display: 'flex', gap: '6px' }}>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelectJob(job);
                      }}
                      title="View Details"
                    >
                      <Eye size={14} />
                    </button>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={(e) => handleEdit(e, job)}
                      title="Edit Job"
                    >
                      <Edit2 size={14} />
                    </button>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={(e) => handleDelete(e, job)}
                      title="Delete Job"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
