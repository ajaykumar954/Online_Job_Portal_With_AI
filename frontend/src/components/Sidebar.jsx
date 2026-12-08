import React from 'react';
import {
  LayoutDashboard,
  Search,
  Sparkles,
  Bookmark,
  ClipboardList,
  FileText,
  User,
  Bell,
  Settings,
  LogOut,
  Briefcase,
  Users,
  ListOrdered,
  CalendarCheck,
  Building2,
} from 'lucide-react';

export default function Sidebar({ role, activeTab, setActiveTab, badges = {}, onLogout }) {
  const seekerItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'find-jobs', label: 'Find Jobs', icon: Search, count: badges.totalJobs },
    { id: 'recommended', label: 'Recommended Jobs', icon: Sparkles, count: badges.recommended },
    { id: 'saved-jobs', label: 'Saved Jobs', icon: Bookmark, count: badges.savedJobs },
    { id: 'applications', label: 'My Applications', icon: ClipboardList, count: badges.applications },
    { id: 'resume', label: 'My Resume', icon: FileText, count: badges.resumes },
    { id: 'profile', label: 'My Profile', icon: User },
    { id: 'notifications', label: 'Notifications', icon: Bell, count: badges.unreadNotifications },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const recruiterItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'jobs', label: 'My Job Postings', icon: Briefcase, count: badges.jobs },
    { id: 'applicants', label: 'Applicants', icon: Users, count: badges.applicants },
    { id: 'shortlist', label: 'Shortlisted Candidates', icon: ListOrdered, count: badges.shortlisted },
    { id: 'interviews', label: 'Interviews', icon: CalendarCheck, count: badges.interviews },
    { id: 'notifications', label: 'Notifications', icon: Bell, count: badges.unreadNotifications },
    { id: 'company-profile', label: 'Company Profile', icon: Building2 },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const navItems = role === 'recruiter' ? recruiterItems : seekerItems;

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <div className="logo-icon">IQ</div>
          <div>
            <div className="brand-title">RecruitIQ</div>
            <div className="brand-tagline">
              {role === 'recruiter' ? 'Recruiter Workspace' : 'Job Seeker Portal'}
            </div>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => setActiveTab(item.id)}
            >
              <Icon size={18} />
              <span style={{ flex: 1 }}>{item.label}</span>
              {item.count !== undefined && item.count > 0 && (
                <span
                  style={{
                    fontSize: '0.72rem',
                    padding: '2px 7px',
                    borderRadius: '10px',
                    background:
                      item.id === 'notifications' && !isActive
                        ? '#ef4444'
                        : isActive
                          ? 'rgba(255,255,255,0.25)'
                          : '#1e293b',
                    color: '#ffffff',
                    fontWeight: 600,
                  }}
                >
                  {item.count}
                </span>
              )}
            </button>
          );
        })}

        <div style={{ marginTop: 'auto', paddingTop: '12px', borderTop: '1px solid #1e293b' }}>
          <button
            className="nav-item"
            onClick={onLogout}
            style={{ color: '#fda4af' }}
          >
            <LogOut size={18} />
            <span>Logout</span>
          </button>
        </div>
      </nav>

      <div className="sidebar-footer">
        <div className="status-indicator">
          <span className="status-dot"></span>
          <span>{role === 'recruiter' ? 'Recruiter Mode' : 'Candidate Mode'}</span>
        </div>
        <span style={{ fontSize: '0.7rem' }}>v2.0</span>
      </div>
    </aside>
  );
}
