import React, { useState, useEffect } from 'react';
import { User, Save } from 'lucide-react';
import * as api from '../../api';

export default function CandidateProfilePage({ profile, onSaved, showToast }) {
  const [form, setForm] = useState({
    full_name: '',
    headline: '',
    phone: '',
    location: '',
    preferred_role: '',
    preferred_location: '',
    total_experience_years: 0,
    experience_level: 'FRESHER',
    summary: '',
    skillsText: '',
    educationText: '',
    experienceText: '',
    projectsText: '',
    certificationsText: '',
    linkedin_url: '',
    github_url: '',
    portfolio_url: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!profile) return;
    setForm({
      full_name: profile.full_name || '',
      headline: profile.headline || '',
      phone: profile.phone || '',
      location: profile.location || '',
      preferred_role: profile.preferred_role || '',
      preferred_location: profile.preferred_location || '',
      total_experience_years: profile.total_experience_years || 0,
      experience_level: profile.experience_level || 'FRESHER',
      summary: profile.summary || '',
      skillsText: (profile.skills || []).join(', '),
      educationText: (profile.education || []).map((e) => `${e.degree || ''} | ${e.institution || ''} | ${e.year || ''}`).join('\n'),
      experienceText: (profile.work_experience || []).map((w) => `${w.title || w.job_title || ''} | ${w.company || ''} | ${w.years || 0}`).join('\n'),
      projectsText: (profile.projects || []).map((p) => `${p.title || ''}: ${p.description || ''}`).join('\n'),
      certificationsText: (profile.certifications || []).map((c) => `${c.name || ''} | ${c.year || ''}`).join('\n'),
      linkedin_url: profile.linkedin_url || '',
      github_url: profile.github_url || '',
      portfolio_url: profile.portfolio_url || '',
    });
  }, [profile]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const skills = form.skillsText.split(',').map((s) => s.trim()).filter(Boolean);
      const education = form.educationText.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
        const [degree, institution, year] = l.split('|').map((x) => x.trim());
        return { degree: degree || l, institution: institution || '', year: year || '' };
      });
      const work_experience = form.experienceText.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
        const [title, company, yrs] = l.split('|').map((x) => x.trim());
        return { title: title || l, company: company || '', years: parseFloat(yrs) || 0 };
      });
      const projects = form.projectsText.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
        const [title, description] = l.split(':').map((x) => x.trim());
        return { title: title || l, description: description || l };
      });
      const certifications = form.certificationsText.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
        const [name, year] = l.split('|').map((x) => x.trim());
        return { name: name || l, year: year || '' };
      });

      const updated = await api.updateCandidateProfile({
        full_name: form.full_name,
        headline: form.headline || null,
        phone: form.phone || null,
        location: form.location || null,
        preferred_role: form.preferred_role || null,
        preferred_location: form.preferred_location || null,
        total_experience_years: parseFloat(form.total_experience_years) || 0,
        experience_level: form.experience_level,
        summary: form.summary || null,
        skills,
        education,
        work_experience,
        projects,
        certifications,
        linkedin_url: form.linkedin_url || null,
        github_url: form.github_url || null,
        portfolio_url: form.portfolio_url || null,
      });
      showToast('Candidate profile updated!', 'success');
      if (onSaved) onSaved(updated);
    } catch (err) {
      showToast(err.message || 'Failed to update profile.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: '880px' }}>
      <div className="card-header">
        <div>
          <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <User size={18} color="var(--primary)" /> My Career Profile
          </h2>
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Used by RecruitIQ's AI engine to match and recommend relevant jobs
          </div>
        </div>
        <span className="badge badge-primary">Completion: {profile?.profile_completion ?? 0}%</span>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '14px' }}>
          <div className="form-group">
            <label className="form-label">Full Name *</label>
            <input className="form-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Professional Headline</label>
            <input className="form-input" placeholder="e.g. Full Stack Python & React Developer" value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Phone Number</label>
            <input className="form-input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Current Location</label>
            <input className="form-input" placeholder="e.g. Hyderabad, IN" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Preferred Job Role</label>
            <input className="form-input" placeholder="e.g. Backend Engineer" value={form.preferred_role} onChange={(e) => setForm({ ...form, preferred_role: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Preferred Job Location</label>
            <input className="form-input" placeholder="e.g. Remote / Bangalore" value={form.preferred_location} onChange={(e) => setForm({ ...form, preferred_location: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Total Experience (Years)</label>
            <input type="number" step="0.5" className="form-input" value={form.total_experience_years} onChange={(e) => setForm({ ...form, total_experience_years: e.target.value })} />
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
        </div>

        <div className="form-group">
          <label className="form-label">Technical & Soft Skills (comma-separated)</label>
          <input className="form-input" placeholder="Python, FastAPI, React, SQL, Docker" value={form.skillsText} onChange={(e) => setForm({ ...form, skillsText: e.target.value })} />
        </div>

        <div className="form-group">
          <label className="form-label">Professional Summary</label>
          <textarea className="form-textarea" style={{ minHeight: '85px' }} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
          <div className="form-group">
            <label className="form-label">Work Experience (Role | Company | Years)</label>
            <textarea className="form-textarea" style={{ minHeight: '90px' }} value={form.experienceText} onChange={(e) => setForm({ ...form, experienceText: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Education (Degree | Institution | Year)</label>
            <textarea className="form-textarea" style={{ minHeight: '90px' }} value={form.educationText} onChange={(e) => setForm({ ...form, educationText: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Projects (Title: Description)</label>
            <textarea className="form-textarea" style={{ minHeight: '90px' }} value={form.projectsText} onChange={(e) => setForm({ ...form, projectsText: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Certifications (Name | Year)</label>
            <textarea className="form-textarea" style={{ minHeight: '90px' }} value={form.certificationsText} onChange={(e) => setForm({ ...form, certificationsText: e.target.value })} />
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">LinkedIn URL</label>
            <input className="form-input" value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">GitHub URL</label>
            <input className="form-input" value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Portfolio URL</label>
            <input className="form-input" value={form.portfolio_url} onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })} />
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          <Save size={15} />
          <span>{saving ? 'Saving Profile...' : 'Save Career Profile'}</span>
        </button>
      </form>
    </div>
  );
}
