import React, { useState } from 'react';
import {
  Briefcase,
  UserCheck,
  Sparkles,
  Lock,
  Mail,
  Building2,
  ArrowRight,
  KeyRound,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';
import * as api from '../api';

export default function AuthPortal({ onAuthSuccess, showToast }) {
  const [role, setRole] = useState('candidate'); // 'candidate' | 'recruiter'
  const [mode, setMode] = useState('login'); // 'login' | 'register' | 'forgot' | 'reset'
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [infoMsg, setInfoMsg] = useState('');

  // Form fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [location, setLocation] = useState('');
  const [preferredRole, setPreferredRole] = useState('');

  // Recruiter company fields
  const [companyName, setCompanyName] = useState('');
  const [companyWebsite, setCompanyWebsite] = useState('');
  const [companyIndustry, setCompanyIndustry] = useState('');
  const [companyLocation, setCompanyLocation] = useState('');
  const [companyDescription, setCompanyDescription] = useState('');
  const [jobTitle, setJobTitle] = useState('Talent Acquisition Lead');

  // Password reset fields
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const switchRole = (nextRole) => {
    setRole(nextRole);
    setError('');
    setInfoMsg('');
  };

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setError('');
    setInfoMsg('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setInfoMsg('');
    setLoading(true);

    try {
      if (mode === 'login') {
        const res =
          role === 'candidate'
            ? await api.loginCandidate({ email, password })
            : await api.loginRecruiter({ email, password });
        api.setAuthToken(res.access_token);
        showToast(`Welcome back, ${res.user.full_name}!`, 'success');
        onAuthSuccess(res);
      } else if (mode === 'register') {
        if (role === 'candidate') {
          const res = await api.registerCandidate({
            full_name: fullName,
            email,
            password,
            phone: phone || null,
            location: location || null,
            preferred_role: preferredRole || null,
            preferred_location: location || null,
          });
          api.setAuthToken(res.access_token);
          showToast('Job Seeker account created!', 'success');
          onAuthSuccess(res);
        } else {
          const res = await api.registerRecruiter({
            full_name: fullName,
            email,
            password,
            company_name: companyName,
            company_website: companyWebsite || null,
            company_industry: companyIndustry || null,
            company_location: companyLocation || null,
            company_description: companyDescription || null,
            job_title: jobTitle || 'Recruiter',
            phone: phone || null,
          });
          api.setAuthToken(res.access_token);
          showToast('Recruiter & Company profile created!', 'success');
          onAuthSuccess(res);
        }
      } else if (mode === 'forgot') {
        const res = await api.forgotPassword(email);
        if (res.reset_token) {
          setResetToken(res.reset_token);
          setInfoMsg(`Reset code generated: ${res.reset_token}. Enter your new password below.`);
          setMode('reset');
        } else {
          setInfoMsg(res.message);
        }
      } else if (mode === 'reset') {
        const res = await api.resetPassword({
          email,
          reset_token: resetToken,
          new_password: newPassword,
        });
        setInfoMsg(res.message);
        setPassword('');
        setMode('login');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-container">
        {/* Left Branding Hero */}
        <div className="auth-hero">
          <div>
            <div className="logo-container" style={{ marginBottom: '28px' }}>
              <div className="logo-icon">IQ</div>
              <div>
                <div className="brand-title" style={{ fontSize: '1.4rem' }}>RecruitIQ</div>
                <div className="brand-tagline">AI-Powered Two-Sided Job Portal</div>
              </div>
            </div>

            <h2 style={{ fontSize: '1.75rem', fontWeight: 700, lineHeight: 1.25, marginBottom: '14px', color: '#ffffff' }}>
              {role === 'candidate'
                ? 'Discover Roles Tailored to Your Skills by AI'
                : 'Hire Top Talent Faster with Explainable AI'}
            </h2>
            <p style={{ color: '#cbd5e1', fontSize: '0.94rem', lineHeight: 1.65, marginBottom: '28px' }}>
              {role === 'candidate'
                ? 'Upload your resume, review AI-extracted skills and projects, explore personalized job matches, and track every application in real time.'
                : 'Post job openings, receive candidate applications with exact submitted resume snapshots, preview PDF/DOCX resumes, and shortlist the best fit.'}
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', fontSize: '0.88rem', color: '#e2e8f0' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Sparkles size={17} color="#818cf8" />
                <span>Real AI skill extraction, match scoring & skill gap explanations</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <CheckCircle2 size={17} color="#34d399" />
                <span>Immutable resume snapshots preserved on every application</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Lock size={17} color="#fbbf24" />
                <span>Strict role separation & recruiter ownership protection</span>
              </div>
            </div>
          </div>

          <div style={{ paddingTop: '24px', borderTop: '1px solid rgba(255,255,255,0.12)', fontSize: '0.8rem', color: '#94a3b8' }}>
            RecruitIQ Platform • Job Seeker & Recruiter Portals
          </div>
        </div>

        {/* Right Form Pane */}
        <div className="auth-form-pane">
          {/* Role Switcher */}
          <div className="role-switcher">
            <button
              type="button"
              className={`role-tab ${role === 'candidate' ? 'active' : ''}`}
              onClick={() => switchRole('candidate')}
            >
              <UserCheck size={17} />
              <span>Job Seeker Portal</span>
            </button>
            <button
              type="button"
              className={`role-tab ${role === 'recruiter' ? 'active' : ''}`}
              onClick={() => switchRole('recruiter')}
            >
              <Briefcase size={17} />
              <span>Recruiter Portal</span>
            </button>
          </div>

          {/* Header */}
          <div style={{ marginBottom: '20px' }}>
            <h3 style={{ fontSize: '1.3rem', fontWeight: 700, color: 'var(--text-main)' }}>
              {mode === 'login' && (role === 'candidate' ? 'Job Seeker Sign In' : 'Recruiter Sign In')}
              {mode === 'register' && (role === 'candidate' ? 'Create Job Seeker Account' : 'Create Recruiter & Company Account')}
              {mode === 'forgot' && 'Forgot Password'}
              {mode === 'reset' && 'Reset Your Password'}
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              {mode === 'login' && `Access your ${role === 'candidate' ? 'job discovery, resume, and application tracker' : 'job postings, applicants, and hiring pipeline'}.`}
              {mode === 'register' && 'Get started in under a minute.'}
              {mode === 'forgot' && 'Enter your registered email to generate a reset code.'}
              {mode === 'reset' && 'Enter the reset code and choose a new password.'}
            </p>
          </div>

          {error && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 14px',
                backgroundColor: 'var(--danger-light)',
                color: 'var(--danger-text)',
                borderRadius: 'var(--radius-sm)',
                marginBottom: '16px',
                fontSize: '0.85rem',
              }}
            >
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {infoMsg && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 14px',
                backgroundColor: 'var(--success-light)',
                color: 'var(--success-text)',
                borderRadius: 'var(--radius-sm)',
                marginBottom: '16px',
                fontSize: '0.85rem',
              }}
            >
              <CheckCircle2 size={16} />
              <span>{infoMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            {mode === 'register' && (
              <div className="form-group">
                <label className="form-label">Full Name *</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder={role === 'candidate' ? 'e.g. Ajay Kumar' : 'e.g. Sarah Jenkins'}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Email Address *</label>
              <div style={{ position: 'relative' }}>
                <Mail size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                <input
                  type="email"
                  className="form-input"
                  style={{ paddingLeft: '36px' }}
                  placeholder="name@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
            </div>

            {(mode === 'login' || mode === 'register') && (
              <div className="form-group">
                <label className="form-label">Password *</label>
                <div style={{ position: 'relative' }}>
                  <Lock size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input
                    type="password"
                    className="form-input"
                    style={{ paddingLeft: '36px' }}
                    placeholder={mode === 'register' ? 'Minimum 6 characters' : 'Enter password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    minLength={mode === 'register' ? 6 : 1}
                    required
                  />
                </div>
              </div>
            )}

            {mode === 'register' && role === 'candidate' && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div className="form-group">
                  <label className="form-label">Preferred Role</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="e.g. Python Developer"
                    value={preferredRole}
                    onChange={(e) => setPreferredRole(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Location</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="e.g. Bangalore / Remote"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                  />
                </div>
              </div>
            )}

            {mode === 'register' && role === 'recruiter' && (
              <>
                <div className="form-group">
                  <label className="form-label">Company Name *</label>
                  <div style={{ position: 'relative' }}>
                    <Building2 size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                    <input
                      type="text"
                      className="form-input"
                      style={{ paddingLeft: '36px' }}
                      placeholder="e.g. TechCore Solutions"
                      value={companyName}
                      onChange={(e) => setCompanyName(e.target.value)}
                      required
                    />
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div className="form-group">
                    <label className="form-label">Industry</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="e.g. Software / FinTech"
                      value={companyIndustry}
                      onChange={(e) => setCompanyIndustry(e.target.value)}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Company Website</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="https://company.com"
                      value={companyWebsite}
                      onChange={(e) => setCompanyWebsite(e.target.value)}
                    />
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div className="form-group">
                    <label className="form-label">Your Title</label>
                    <input
                      type="text"
                      className="form-input"
                      value={jobTitle}
                      onChange={(e) => setJobTitle(e.target.value)}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Company Location</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="e.g. Hyderabad, IN"
                      value={companyLocation}
                      onChange={(e) => setCompanyLocation(e.target.value)}
                    />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">Company Description</label>
                  <textarea
                    className="form-textarea"
                    style={{ minHeight: '72px' }}
                    placeholder="Brief overview of your company and mission..."
                    value={companyDescription}
                    onChange={(e) => setCompanyDescription(e.target.value)}
                  />
                </div>
              </>
            )}

            {mode === 'reset' && (
              <>
                <div className="form-group">
                  <label className="form-label">Reset Code *</label>
                  <div style={{ position: 'relative' }}>
                    <KeyRound size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                    <input
                      type="text"
                      className="form-input"
                      style={{ paddingLeft: '36px' }}
                      value={resetToken}
                      onChange={(e) => setResetToken(e.target.value)}
                      required
                    />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">New Password *</label>
                  <input
                    type="password"
                    className="form-input"
                    minLength={6}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              className="btn btn-primary"
              style={{ width: '100%', padding: '11px 16px', fontSize: '0.95rem', marginTop: '4px' }}
              disabled={loading}
            >
              <span>
                {loading
                  ? 'Please wait...'
                  : mode === 'login'
                    ? `Sign In as ${role === 'candidate' ? 'Job Seeker' : 'Recruiter'}`
                    : mode === 'register'
                      ? `Create ${role === 'candidate' ? 'Job Seeker' : 'Recruiter'} Account`
                      : mode === 'forgot'
                        ? 'Send Reset Code'
                        : 'Update Password'}
              </span>
              <ArrowRight size={16} />
            </button>
          </form>

          {/* Footer Links */}
          <div style={{ marginTop: '18px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', fontSize: '0.85rem' }}>
            {mode === 'login' ? (
              <>
                <button
                  type="button"
                  onClick={() => switchMode('register')}
                  style={{ background: 'none', border: 'none', color: 'var(--primary)', fontWeight: 600, cursor: 'pointer' }}
                >
                  New {role === 'candidate' ? 'Job Seeker' : 'Recruiter'}? Create an account
                </button>
                <button
                  type="button"
                  onClick={() => switchMode('forgot')}
                  style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}
                >
                  Forgot password?
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => switchMode('login')}
                style={{ background: 'none', border: 'none', color: 'var(--primary)', fontWeight: 600, cursor: 'pointer' }}
              >
                Already have an account? Sign in
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
