import React, { useState, useEffect } from 'react';
import { Shield, Save } from 'lucide-react';
import * as api from '../api';

export default function AccountSettings({ user, onUserUpdated, showToast }) {
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setFullName(user?.full_name || '');
  }, [user?.full_name]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (newPassword && !currentPassword) {
      showToast('Please enter your current password to set a new password.', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = { full_name: fullName };
      if (newPassword) {
        payload.current_password = currentPassword;
        payload.new_password = newPassword;
      }
      const res = await api.updateAccountSettings(payload);
      onUserUpdated(res.user);
      setCurrentPassword('');
      setNewPassword('');
      showToast('Account settings saved.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to update settings.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: '640px' }}>
      <div className="card-header">
        <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Shield size={18} color="var(--primary)" /> Account & Security Settings
        </h2>
        <span className="badge badge-primary">{user?.role}</span>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Email Address</label>
          <input type="email" className="form-input" value={user?.email || ''} disabled style={{ background: '#f8fafc' }} />
        </div>

        <div className="form-group">
          <label className="form-label">Full Name</label>
          <input type="text" className="form-input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
        </div>

        <hr style={{ border: 'none', borderTop: '1px solid var(--border)', margin: '20px 0' }} />

        <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '12px' }}>Change Password (Optional)</h3>

        <div className="form-group">
          <label className="form-label">Current Password</label>
          <input
            type="password"
            className="form-input"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Required only when changing password"
          />
        </div>

        <div className="form-group">
          <label className="form-label">New Password</label>
          <input
            type="password"
            className="form-input"
            minLength={6}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="Minimum 6 characters"
          />
        </div>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          <Save size={15} />
          <span>{saving ? 'Saving...' : 'Save Settings'}</span>
        </button>
      </form>
    </div>
  );
}
