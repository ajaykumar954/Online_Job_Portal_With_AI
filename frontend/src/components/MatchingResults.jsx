import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Award,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Eye,
  ListOrdered,
  CalendarCheck,
  X,
} from 'lucide-react';

export default function MatchingResults({
  jobs,
  selectedJobId,
  onSelectJobId,
  matchData,
  onRunMatch,
  onCreateShortlist,
  onOpenInterview,
  isLoading,
}) {
  const [selectedMatch, setSelectedMatch] = useState(null);

  const getScoreRating = (score) => {
    if (score >= 90) return { label: 'Excellent', class: 'badge-success', fillClass: 'score-high' };
    if (score >= 75) return { label: 'Good', class: 'badge-primary', fillClass: 'score-high' };
    if (score >= 60) return { label: 'Moderate', class: 'badge-warning', fillClass: 'score-mid' };
    return { label: 'Low', class: 'badge-danger', fillClass: 'score-low' };
  };

  const handleRunMatch = () => {
    if (!selectedJobId) {
      alert('Please select a job opening first.');
      return;
    }
    onRunMatch(selectedJobId);
  };

  const handleGenerateShortlist = () => {
    if (!selectedJobId) {
      alert('Please select a job opening first.');
      return;
    }
    onCreateShortlist(selectedJobId);
  };

  const results = matchData?.results || [];

  return (
    <div>
      {/* Top Controls: Job Selector and Match Trigger */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flex: 1, minWidth: '280px' }}>
            <label className="form-label" style={{ margin: 0, whiteSpace: 'nowrap' }}>
              Target Job Opening:
            </label>
            <select
              className="form-select"
              value={selectedJobId || ''}
              onChange={(e) => onSelectJobId(Number(e.target.value))}
              disabled={isLoading}
              style={{ maxWidth: '400px' }}
            >
              <option value="">-- Select a Job Position --</option>
              {(jobs || []).map((j) => (
                <option key={j.id} value={j.id}>
                  #{j.id} - {j.title}
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              className="btn btn-primary"
              onClick={handleRunMatch}
              disabled={!selectedJobId || isLoading}
            >
              <Sparkles size={16} />
              <span>{isLoading ? 'Computing Embeddings...' : 'Run AI Matching'}</span>
            </button>

            {results.length > 0 && (
              <button
                className="btn btn-secondary"
                onClick={handleGenerateShortlist}
                disabled={isLoading}
              >
                <ListOrdered size={16} />
                <span>Generate Shortlist</span>
              </button>
            )}
          </div>
        </div>

        {matchData && selectedJobId && (
          <div
            style={{
              marginTop: '16px',
              paddingTop: '16px',
              borderTop: '1px solid var(--border-light)',
              display: 'flex',
              gap: '24px',
              fontSize: '0.88rem',
              color: 'var(--text-muted)',
            }}
          >
            <span>
              Total Candidates Evaluated: <strong style={{ color: 'var(--text-main)' }}>{matchData.total_matches}</strong>
            </span>
            <span>
              Average Candidate Score: <strong style={{ color: 'var(--text-main)' }}>{matchData.average_score}%</strong>
            </span>
          </div>
        )}
      </div>

      {/* Matching Results List */}
      {!selectedJobId ? (
        <div className="empty-state">
          <div className="empty-icon">
            <Sparkles size={40} />
          </div>
          <div className="empty-title">Select a Job Opening</div>
          <div className="empty-desc">
            Choose a job from the dropdown above and click "Run AI Matching" to evaluate all candidate resumes using semantic embeddings and skill analysis.
          </div>
        </div>
      ) : isLoading ? (
        <div className="empty-state">
          <div className="empty-title">Running AI Semantic Matching Engine...</div>
          <div className="empty-desc">
            Calculating sentence embeddings, measuring skill overlaps, and normalizing multi-factor scores.
          </div>
        </div>
      ) : results.length === 0 ? (
        <div className="empty-state">
          <div className="empty-title">No candidates matched for this job yet</div>
          <div className="empty-desc">
            Click "Run AI Matching" above to calculate scores, or upload more candidate CVs into the talent pool.
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {results.map((match, idx) => {
            const rating = getScoreRating(match.total_score);
            const breakdown = match.score_breakdown || {};

            return (
              <div
                key={idx}
                className="card"
                style={{
                  transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
                  borderLeft: `4px solid ${
                    match.total_score >= 75 ? 'var(--success)' : match.total_score >= 60 ? 'var(--warning)' : 'var(--danger)'
                  }`,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '14px' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <h3 style={{ fontSize: '1.15rem', fontWeight: 600 }}>{match.candidate_name || `Candidate #${match.candidate_id}`}</h3>
                      <span className={`badge ${rating.class}`}>{rating.label} Match</span>
                    </div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                      {match.candidate_email} • {match.candidate_experience_years || 0} years experience
                    </div>
                  </div>

                  {/* Total Score Display */}
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '1.7rem', fontWeight: 700, color: 'var(--text-main)', lineHeight: 1 }}>
                      {match.total_score}%
                    </div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                      Overall Score
                    </div>
                  </div>
                </div>

                {/* Score Progress Bars Breakdown */}
                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
                    gap: '12px',
                    padding: '12px 14px',
                    background: '#f8fafc',
                    borderRadius: 'var(--radius-sm)',
                    marginBottom: '14px',
                    fontSize: '0.8rem',
                  }}
                >
                  <div>
                    <div style={{ color: 'var(--text-muted)', marginBottom: '3px' }}>Skills (40%)</div>
                    <div className="score-bar-wrapper">
                      <div className="score-bar-track">
                        <div
                          className="score-bar-fill score-high"
                          style={{ width: `${breakdown.skills_score || 0}%` }}
                        ></div>
                      </div>
                      <span className="score-value-text">{breakdown.skills_score || 0}%</span>
                    </div>
                  </div>

                  <div>
                    <div style={{ color: 'var(--text-muted)', marginBottom: '3px' }}>Experience (30%)</div>
                    <div className="score-bar-wrapper">
                      <div className="score-bar-track">
                        <div
                          className="score-bar-fill score-mid"
                          style={{ width: `${breakdown.experience_score || 0}%` }}
                        ></div>
                      </div>
                      <span className="score-value-text">{breakdown.experience_score || 0}%</span>
                    </div>
                  </div>

                  <div>
                    <div style={{ color: 'var(--text-muted)', marginBottom: '3px' }}>Education (20%)</div>
                    <div className="score-bar-wrapper">
                      <div className="score-bar-track">
                        <div
                          className="score-bar-fill score-high"
                          style={{ width: `${breakdown.education_score || 0}%` }}
                        ></div>
                      </div>
                      <span className="score-value-text">{breakdown.education_score || 0}%</span>
                    </div>
                  </div>

                  <div>
                    <div style={{ color: 'var(--text-muted)', marginBottom: '3px' }}>Semantic Sim (10%)</div>
                    <div className="score-bar-wrapper">
                      <div className="score-bar-track">
                        <div
                          className="score-bar-fill score-high"
                          style={{ width: `${Math.round((breakdown.semantic_similarity || 0) * 100)}%` }}
                        ></div>
                      </div>
                      <span className="score-value-text">
                        {Math.round((breakdown.semantic_similarity || 0) * 100)}%
                      </span>
                    </div>
                  </div>
                </div>

                {/* Skills tags preview */}
                <div style={{ marginBottom: '12px' }}>
                  <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px' }}>
                    Matched Skills ({match.matched_skills.length}):
                  </div>
                  <div>
                    {match.matched_skills.map((s, i) => (
                      <span key={i} className="skill-tag skill-tag-matched">
                        ✓ {s}
                      </span>
                    ))}
                    {match.matched_skills.length === 0 && (
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>None</span>
                    )}
                  </div>
                </div>

                {match.missing_skills.length > 0 && (
                  <div style={{ marginBottom: '12px' }}>
                    <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px' }}>
                      Missing Skills ({match.missing_skills.length}):
                    </div>
                    <div>
                      {match.missing_skills.map((s, i) => (
                        <span key={i} className="skill-tag skill-tag-missing">
                          ✗ {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Explanation Snippet */}
                <div
                  style={{
                    fontSize: '0.85rem',
                    color: '#334155',
                    background: '#ffffff',
                    padding: '8px 12px',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border)',
                    marginBottom: '14px',
                  }}
                >
                  <strong>AI Explanation:</strong> {match.explanation}
                </div>

                {/* Actions */}
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => setSelectedMatch(match)}
                  >
                    <Eye size={14} />
                    <span>View Analysis</span>
                  </button>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => onOpenInterview(match.candidate_id, match.job_description_id)}
                  >
                    <CalendarCheck size={14} />
                    <span>Schedule Interview</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Match Analysis Modal */}
      {selectedMatch && (
        <div className="modal-overlay" onClick={() => setSelectedMatch(null)}>
          <div className="modal-content" style={{ maxWidth: '720px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 600 }}>
                  Detailed Match Analysis: {selectedMatch.candidate_name}
                </h2>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                  Evaluation against Job #{selectedMatch.job_description_id}
                </div>
              </div>
              <button
                onClick={() => setSelectedMatch(null)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              >
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              {/* Overall Score Banner */}
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '16px 20px',
                  backgroundColor: '#f8fafc',
                  borderRadius: 'var(--radius-md)',
                  marginBottom: '20px',
                }}
              >
                <div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                    Calculated Overall Match
                  </div>
                  <div style={{ fontSize: '1.8rem', fontWeight: 700, color: 'var(--primary)' }}>
                    {selectedMatch.total_score}%
                  </div>
                </div>
                <div>
                  <span className={`badge ${getScoreRating(selectedMatch.total_score).class}`} style={{ fontSize: '0.85rem' }}>
                    {getScoreRating(selectedMatch.total_score).label}
                  </span>
                </div>
              </div>

              {/* Explainable Narrative */}
              <div style={{ marginBottom: '20px' }}>
                <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>
                  Recruiter Evaluation Narrative
                </h3>
                <p style={{ fontSize: '0.88rem', color: '#334155', lineHeight: 1.6 }}>
                  {selectedMatch.explanation}
                </p>
              </div>

              {/* Recommendations */}
              {selectedMatch.recommendations && selectedMatch.recommendations.length > 0 && (
                <div style={{ marginBottom: '20px' }}>
                  <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '6px' }}>
                    Actionable Recommendations
                  </h3>
                  <ul style={{ paddingLeft: '20px', fontSize: '0.85rem', color: '#334155' }}>
                    {selectedMatch.recommendations.map((rec, i) => (
                      <li key={i} style={{ marginBottom: '4px' }}>
                        {rec}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Detailed Breakdown Table */}
              <div>
                <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: '8px' }}>
                  Score Weights & Metrics
                </h3>
                <div className="table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>Factor</th>
                        <th>Weight</th>
                        <th>Factor Score</th>
                        <th>Weighted Contribution</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>Skills Overlap</td>
                        <td>40%</td>
                        <td>{selectedMatch.score_breakdown.skills_score}%</td>
                        <td>
                          <strong>{round(selectedMatch.score_breakdown.skills_score * 0.4, 1)} pts</strong>
                        </td>
                      </tr>
                      <tr>
                        <td>Experience Years</td>
                        <td>30%</td>
                        <td>{selectedMatch.score_breakdown.experience_score}%</td>
                        <td>
                          <strong>{round(selectedMatch.score_breakdown.experience_score * 0.3, 1)} pts</strong>
                        </td>
                      </tr>
                      <tr>
                        <td>Education Level</td>
                        <td>20%</td>
                        <td>{selectedMatch.score_breakdown.education_score}%</td>
                        <td>
                          <strong>{round(selectedMatch.score_breakdown.education_score * 0.2, 1)} pts</strong>
                        </td>
                      </tr>
                      <tr>
                        <td>Semantic & Completeness</td>
                        <td>10%</td>
                        <td>{selectedMatch.score_breakdown.additional_score}%</td>
                        <td>
                          <strong>{round(selectedMatch.score_breakdown.additional_score * 0.1, 1)} pts</strong>
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setSelectedMatch(null)}>
                Close
              </button>
              <button
                className="btn btn-primary"
                onClick={() => {
                  const m = selectedMatch;
                  setSelectedMatch(null);
                  onOpenInterview(m.candidate_id, m.job_description_id);
                }}
              >
                Schedule Interview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function round(val, decimals = 1) {
  return Number(Math.round(val + 'e' + decimals) + 'e-' + decimals);
}
