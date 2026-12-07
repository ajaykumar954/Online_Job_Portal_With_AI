import React, { useState } from 'react';
import {
  Users,
  Search,
  UploadCloud,
  Eye,
  Trash2,
  FileText,
  Mail,
  Calendar,
} from 'lucide-react';

export default function CandidateList({
  candidates,
  loading,
  onOpenUpload,
  onSelectCandidate,
  onDeleteCandidate,
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');

  const toSkillList = (raw) => {
    if (Array.isArray(raw)) return raw;
    if (raw && typeof raw === 'object') {
      return [...(raw.technical || []), ...(raw.tools || []), ...(raw.languages || []), ...(raw.domain || []), ...(raw.soft || [])];
    }
    return [];
  };

  const filtered = (candidates || []).filter((c) => {
    const term = searchTerm.toLowerCase();
    const skills = toSkillList(c.structured_data?.skills).map((s) => String(s).toLowerCase());
    const matchesSearch =
      (c.name && c.name.toLowerCase().includes(term)) ||
      (c.email && c.email.toLowerCase().includes(term)) ||
      skills.some((s) => s.includes(term));

    const matchesStatus =
      statusFilter === 'ALL' || c.processing_status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const handleDelete = (e, cand) => {
    e.stopPropagation();
    if (!cand?.id) {
      alert('Error: Invalid candidate ID');
      return;
    }
    if (window.confirm(`Delete candidate "${cand.name || cand.file_name}"?`)) {
      onDeleteCandidate(cand.id);
    }
  };

  return (
    <div>
      {/* Controls Bar */}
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
        <div style={{ display: 'flex', gap: '12px', flex: 1, minWidth: '280px', maxWidth: '540px' }}>
          <div style={{ position: 'relative', flex: 1 }}>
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
              placeholder="Search by name, email, or skill..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <select
            className="form-select"
            style={{ width: '150px' }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="ALL">All Status</option>
            <option value="COMPLETED">Completed</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
          </select>
        </div>

        <button className="btn btn-primary" onClick={onOpenUpload}>
          <UploadCloud size={16} />
          <span>Upload CVs</span>
        </button>
      </div>

      {loading && (!candidates || candidates.length === 0) ? (
        <div className="empty-state">
          <div className="empty-title">Loading talent pool...</div>
        </div>
      ) : filtered.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">
            <Users size={40} />
          </div>
          <div className="empty-title">
            {searchTerm ? 'No matching candidates found' : 'Talent pool is currently empty'}
          </div>
          <div className="empty-desc">
            {searchTerm
              ? 'Try modifying your search or clear filters.'
              : 'Upload candidate CVs in PDF, Word (.docx), or Text (.txt) formats to start analysis.'}
          </div>
          {!searchTerm && (
            <button className="btn btn-primary btn-sm" onClick={onOpenUpload} style={{ marginTop: '12px' }}>
              <UploadCloud size={14} /> Upload First CV
            </button>
          )}
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Candidate</th>
                <th>Experience</th>
                <th>Skills Profile</th>
                <th>Status</th>
                <th>Uploaded</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => {
                const data = c.structured_data || {};
                const skills = toSkillList(data.skills);
                const expYears = data.total_experience_years || 0;
                const expLevel = data.experience_level || 'FRESHER';

                return (
                  <tr
                    key={c.id}
                    onClick={() => onSelectCandidate(c)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      <div style={{ fontWeight: 600, color: 'var(--text-main)' }}>
                        {c.name || 'Unnamed Candidate'}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        {c.email || c.file_name}
                      </div>
                    </td>

                    <td>
                      <div style={{ fontWeight: 500 }}>{expYears} yrs</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{expLevel}</div>
                    </td>

                    <td style={{ maxWidth: '300px' }}>
                      {skills.slice(0, 4).map((s, idx) => (
                        <span key={idx} className="skill-tag">
                          {s}
                        </span>
                      ))}
                      {skills.length > 4 && (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          +{skills.length - 4}
                        </span>
                      )}
                      {skills.length === 0 && (
                        <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>None extracted</span>
                      )}
                    </td>

                    <td>
                      <span
                        className={`badge ${
                          c.processing_status === 'COMPLETED'
                            ? 'badge-success'
                            : c.processing_status === 'FAILED'
                            ? 'badge-danger'
                            : 'badge-warning'
                        }`}
                      >
                        {c.processing_status}
                      </span>
                    </td>

                    <td style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>

                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'inline-flex', gap: '6px' }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectCandidate(c);
                          }}
                          title="View Extracted Profile"
                        >
                          <Eye size={13} />
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={(e) => handleDelete(e, c)}
                          title="Delete Candidate"
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
