import React, { useState, useEffect } from 'react';
import { Building2, Save } from 'lucide-react';
import * as api from '../../api';

export default function CompanyProfilePage({ recruiterProfile, onSaved, showToast }) {
  const [form, setForm] = useState({
    full_name: '',
    job_title: '',
    phone: '',
    department: '',
    company_name: '',
    company_website: '',
    company_industry: '',
    company_location: '',
    company_logo_url: '',
    company_description: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!recruiterProfile) return;
    const c = recruiterProfile.company || {};
    setForm({
      full_name: recruiterProfile.full_name || '',
      job_title: recruiterProfile.job_title || '',
      phone: recruiterProfile.phone || '',
      department: recruiterProfile.department || '',
      company_name: c.name || '',
      company_website: c.website || '',
      company_industry: c.industry || '',
      company_location: c.location || '',
      company_logo_url: c.logo_url || '',
      company_description: c.description || '',
    });
  }, [recruiterProfile]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await api.updateRecruiterProfile(form);
      showToast('Company & Recruiter profile saved!', 'success');
      if (onSaved) onSaved(updated);
    } catch (err) {
      showToast(err.message || 'Failed to update company profile.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: '780px' }}>
      <div className="card-header">
        <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Building2 size={18} color="var(--primary)" /> Company & Recruiter Profile
        </h2>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
          <div className="form-group">
            <label className="form-label">Recruiter Full Name *</label>
            <input className="form-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Your Job Title</label>
            <input className="form-input" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Phone</label>
            <input className="form-input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Department</label>
            <input className="form-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
          </div>
        </div>

        <hr style={{ border: 'none', borderTop: '1px solid var(--border)', margin: '16px 0' }} />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
          <div className="form-group">
            <label className="form-label">Company Name *</label>
            <input className="form-input" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Industry</label>
            <input className="form-input" value={form.company_industry} onChange={(e) => setForm({ ...form, company_industry: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Company Website</label>
            <input className="form-input" value={form.company_website} onChange={(e) => setForm({ ...form, company_website: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Headquarters Location</label>
            <input className="form-input" value={form.company_location} onChange={(e) => setForm({ ...form, company_location: e.target.value })} />
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Company Logo URL (Optional)</label>
          <input className="form-input" placeholder="https://..." value={form.company_logo_url} onChange={(e) => setForm({ ...form, company_logo_url: e.target.value })} />
        </div>

        <div className="form-group">
          <label className="form-label">Company Description</label>
          <textarea className="form-textarea" value={form.company_description} onChange={(e) => setForm({ ...form, company_description: e.target.value })} />
        </div>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          <Save size={15} />
          <span>{saving ? 'Saving...' : 'Save Company Profile'}</span>
        </button>
      </form>
    </div>
  );
}
