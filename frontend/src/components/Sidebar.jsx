import React from 'react';
import {
  LayoutDashboard,
  Briefcase,
  Users,
  Sparkles,
  ListOrdered,
  CalendarCheck,
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab, stats }) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'jobs', label: 'Job Openings', icon: Briefcase, count: stats?.total_jobs },
    { id: 'candidates', label: 'Candidates', icon: Users, count: stats?.total_candidates },
    { id: 'matching', label: 'AI Matching', icon: Sparkles, count: stats?.total_matches },
    { id: 'shortlist', label: 'Shortlist', icon: ListOrdered, count: stats?.shortlisted_candidates },
    { id: 'interviews', label: 'Interviews', icon: CalendarCheck, count: stats?.scheduled_interviews },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <div className="logo-icon">IQ</div>
          <div>
            <div className="brand-title">RecruitIQ</div>
            <div className="brand-tagline">Smarter Hiring. Better Talent.</div>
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
                    padding: '2px 6px',
                    borderRadius: '10px',
                    background: isActive ? 'rgba(255,255,255,0.25)' : '#1e293b',
                    color: isActive ? '#ffffff' : '#94a3b8',
                  }}
                >
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div className="status-indicator">
          <span className="status-dot"></span>
          <span>System Online</span>
        </div>
        <span style={{ fontSize: '0.7rem' }}>v1.0.0</span>
      </div>
    </aside>
  );
}
