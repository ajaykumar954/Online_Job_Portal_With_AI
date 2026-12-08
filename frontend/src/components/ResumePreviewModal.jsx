import React, { useState, useEffect } from 'react';
import { X, Download, FileText } from 'lucide-react';
import { getAuthFileUrl } from '../api';

export default function ResumePreviewModal({
  isOpen,
  onClose,
  fileName,
  previewEndpoint,
  downloadEndpoint,
  fetchPreviewText,
}) {
  const [viewMode, setViewMode] = useState('auto'); // 'pdf' | 'text'
  const [extractedText, setExtractedText] = useState('');
  const [loadingText, setLoadingText] = useState(false);

  const isPdf = (fileName || '').toLowerCase().endsWith('.pdf');

  useEffect(() => {
    if (!isOpen) return;
    setViewMode(isPdf ? 'pdf' : 'text');
    setExtractedText('');

    if (fetchPreviewText) {
      setLoadingText(true);
      fetchPreviewText()
        .then((res) => setExtractedText(res?.text || 'No readable text extracted from document.'))
        .catch(() => setExtractedText('Unable to load text preview. Use Download to inspect the original file.'))
        .finally(() => setLoadingText(false));
    }
  }, [isOpen, fileName, isPdf, previewEndpoint]);

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" style={{ maxWidth: '860px' }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <FileText size={20} color="var(--primary)" />
            <div>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 600 }}>Resume Preview</h2>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{fileName}</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {isPdf && (
              <>
                <button
                  type="button"
                  className={`btn btn-sm ${viewMode === 'pdf' ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => setViewMode('pdf')}
                >
                  PDF View
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${viewMode === 'text' ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => setViewMode('text')}
                >
                  Extracted Text
                </button>
              </>
            )}
            <a
              href={getAuthFileUrl(downloadEndpoint)}
              className="btn btn-secondary btn-sm"
              download={fileName}
              style={{ textDecoration: 'none' }}
            >
              <Download size={14} />
              <span>Download</span>
            </a>
            <button
              onClick={onClose}
              style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', marginLeft: '6px' }}
            >
              <X size={20} />
            </button>
          </div>
        </div>

        <div className="modal-body">
          {viewMode === 'pdf' && isPdf ? (
            <iframe
              title="Resume PDF Preview"
              src={getAuthFileUrl(previewEndpoint)}
              className="resume-preview-frame"
            />
          ) : loadingText ? (
            <div style={{ padding: '24px' }}>
              <div className="skeleton-line" style={{ width: '60%', marginBottom: '12px' }} />
              <div className="skeleton-line" style={{ width: '90%', marginBottom: '10px' }} />
              <div className="skeleton-line" style={{ width: '80%' }} />
            </div>
          ) : (
            <div className="resume-preview-text">{extractedText}</div>
          )}
        </div>
      </div>
    </div>
  );
}
