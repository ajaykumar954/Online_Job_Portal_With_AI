import React, { useState, useEffect } from 'react';
import { X, Sparkles } from 'lucide-react';

export default function JobForm({ isOpen, onClose, onSubmit, initialData = null, isSaving }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [validationError, setValidationError] = useState('');

  useEffect(() => {
    if (initialData) {
      setTitle(initialData.title || '');
      setDescription(initialData.description || '');
    } else {
      setTitle('');
      setDescription('');
    }
    setValidationError('');
  }, [initialData, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!title.trim()) {
      setValidationError('Job title is required.');
      return;
    }
    if (!description.trim()) {
      setValidationError('Job description text is required.');
      return;
    }
    setValidationError('');
    onSubmit({ title: title.trim(), description: description.trim() });
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 style={{ fontSize: '1.15rem', fontWeight: 600 }}>
            {initialData ? 'Edit Job Description' : 'Create New Job Opening'}
          </h2>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            {validationError && (
              <div
                style={{
                  padding: '10px 14px',
                  backgroundColor: 'var(--danger-light)',
                  color: 'var(--danger)',
                  borderRadius: 'var(--radius-sm)',
                  marginBottom: '16px',
                  fontSize: '0.85rem',
                }}
              >
                {validationError}
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Job Title *</label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. Senior Python Backend Developer"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                disabled={isSaving}
                autoFocus
              />
            </div>

            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                <label className="form-label" style={{ margin: 0 }}>
                  Job Description & Requirements *
                </label>
                <span style={{ fontSize: '0.75rem', color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <Sparkles size={12} /> Auto-structured by NLP
                </span>
              </div>
              <textarea
                className="form-textarea"
                style={{ minHeight: '180px' }}
                placeholder="Paste the full job description here, including responsibilities, required technical skills, minimum years of experience, and educational qualifications..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                disabled={isSaving}
              />
            </div>
          </div>

          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={isSaving}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={isSaving}>
              {isSaving ? 'Processing NLP...' : initialData ? 'Save Changes' : 'Create & Parse Job'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
