import React, { useState, useEffect } from 'react';
import {
  ListOrdered,
  CheckCircle2,
  XCircle,
  Clock,
  Eye,
  CalendarCheck,
  RefreshCw,
  Sparkles,
} from 'lucide-react';

export default function Shortlist({
  jobs,
  selectedJobId,
  onSelectJobId,
  shortlistData,
  onLoadShortlist,
  onCreateShortlist,
  onUpdateStatus,
  onOpenCandidate,
  onOpenInterview,
  isLoading,
}) {
  const [minScore, setMinScore] = useState(60);

  useEffect(() => {
    if (selectedJobId) {
      onLoadShortlist(selectedJobId);
    }
  }, [selectedJobId]);

  const handleGenerate = () => {
    if (!selectedJobId) {
      alert('Please select a job position first.');
      return;
    }
    onCreateShortlist(selectedJobId, { min_score: minScore });
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'SHORTLISTED':
        return <span className="badge badge-success">Shortlisted</span>;
      case 'REJECTED':
        return <span className="badge badge-danger">Rejected</span>;
      case 'REVIEW':
        return <span className="badge badge-warning">In Review</span>;
      default:
        return <span className="badge badge-neutral">{status}</span>;
    }
  };

  return (
    <div>
      {/* Top Filter Bar */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flex: 1, minWidth: '280px' }}>
            <label className="form-label" style={{ margin: 0, whiteSpace: 'nowrap' }}>
              Target Job:
            </label>
            <select
              className="form-select"
              value={selectedJobId || ''}
              onChange={(e) => onSelectJobId(Number(e.target.value))}
              disabled={isLoading}
              style={{ maxWidth: '380px' }}
            >
              <option value="">-- Select a Job Position --</option>
              {(jobs || []).map((j) => (
                <option key={j.id} value={j.id}>
                  #{j.id} - {j.title}
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <label style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                Min Score ({minScore}%):
              </label>
              <input
                type="range"
                min="40"
                max="90"
                step="5"
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value))}
                style={{ width: '100px', accentColor: 'var(--primary)' }}
              />
            </div>

            <button
              className="btn btn-primary"
              onClick={handleGenerate}
              disabled={!selectedJobId || isLoading}
            >
              <Sparkles size={16} />
              <span>{isLoading ? 'Ranking...' : 'Auto-Generate Shortlist'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Shortlist Table */}
      {!selectedJobId ? (
        <div className="empty-state">
          <div className="empty-icon">
            <ListOrdered size={40} />
          </div>
          <div className="empty-title">Select a Job Position</div>
          <div className="empty-desc">
            Choose a job position above to view its ranked candidate shortlist or click "Auto-Generate Shortlist" to rank matches.
          </div>
        </div>
      ) : isLoading ? (
        <div className="empty-state">
          <div className="empty-title">Loading Shortlist...</div>
        </div>
      ) : !shortlistData || shortlistData.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">
            <ListOrdered size={40} />
          </div>
          <div className="empty-title">No shortlist generated for this job yet</div>
          <div className="empty-desc">
            Click "Auto-Generate Shortlist" above. Ensure you have run AI Matching on candidates first.
          </div>
          <button
            className="btn btn-primary btn-sm"
            onClick={handleGenerate}
            style={{ marginTop: '12px' }}
          >
            <Sparkles size={14} /> Generate Shortlist Now
          </button>
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th style={{ width: '60px' }}>Rank</th>
                <th>Candidate</th>
                <th>Match Score</th>
                <th>Experience</th>
                <th>Matched Skills</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {shortlistData.map((entry) => {
                const skills = entry.candidate_skills || [];
                return (
                  <tr key={entry.id}>
                    <td>
                      <div
                        style={{
                          width: '28px',
                          height: '28px',
                          borderRadius: '50%',
                          background: entry.rank === 1 ? '#fef3c7' : '#f1f5f9',
                          color: entry.rank === 1 ? '#b45309' : '#334155',
                          fontWeight: 700,
                          fontSize: '0.85rem',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                        }}
                      >
                        #{entry.rank}
                      </div>
                    </td>

                    <td>
                      <div style={{ fontWeight: 600 }}>{entry.candidate_name}</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        {entry.candidate_email}
                      </div>
                    </td>

                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div className="score-bar-track" style={{ width: '60px' }}>
                          <div
                            className={`score-bar-fill ${
                              entry.score >= 75 ? 'score-high' : entry.score >= 60 ? 'score-mid' : 'score-low'
                            }`}
                            style={{ width: `${entry.score}%` }}
                          ></div>
                        </div>
                        <span style={{ fontWeight: 600, fontSize: '0.88rem' }}>{entry.score}%</span>
                      </div>
                    </td>

                    <td>
                      <span>{entry.candidate_experience_years || 0} yrs</span>
                    </td>

                    <td style={{ maxWidth: '240px' }}>
                      {skills.slice(0, 3).map((s, idx) => (
                        <span key={idx} className="skill-tag skill-tag-matched">
                          {s}
                        </span>
                      ))}
                      {skills.length > 3 && (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          +{skills.length - 3}
                        </span>
                      )}
                    </td>

                    <td>{getStatusBadge(entry.status)}</td>

                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'inline-flex', gap: '6px', alignItems: 'center' }}>
                        {entry.status !== 'SHORTLISTED' && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => onUpdateStatus(entry.id, 'SHORTLISTED')}
                            title="Shortlist Candidate"
                            style={{ color: 'var(--success)' }}
                          >
                            <CheckCircle2 size={14} />
                          </button>
                        )}

                        {entry.status !== 'REJECTED' && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => onUpdateStatus(entry.id, 'REJECTED')}
                            title="Reject Candidate"
                            style={{ color: 'var(--danger)' }}
                          >
                            <XCircle size={14} />
                          </button>
                        )}

                        <button
                          className="btn btn-primary btn-sm"
                          onClick={() => onOpenInterview(entry.candidate_id, entry.job_description_id)}
                          title="Invite to Interview"
                        >
                          <CalendarCheck size={14} />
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
