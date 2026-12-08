import React, { useState } from 'react';
import { Bell, CheckCheck, CheckCircle2, Info, AlertTriangle } from 'lucide-react';

export default function NotificationsPage({ notificationsData, onMarkRead, onMarkAllRead, onRefresh }) {
  const [filter, setFilter] = useState('ALL');
  const notifications = notificationsData?.notifications || [];
  const unreadCount = notificationsData?.unread_count || 0;

  const filtered = filter === 'UNREAD' ? notifications.filter((n) => !n.is_read) : notifications;

  const getIcon = (type) => {
    if (type === 'success') return <CheckCircle2 size={18} color="var(--success)" />;
    if (type === 'warning') return <AlertTriangle size={18} color="var(--warning)" />;
    return <Info size={18} color="var(--primary)" />;
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            className={`btn btn-sm ${filter === 'ALL' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setFilter('ALL')}
          >
            All ({notifications.length})
          </button>
          <button
            className={`btn btn-sm ${filter === 'UNREAD' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setFilter('UNREAD')}
          >
            Unread ({unreadCount})
          </button>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button className="btn btn-secondary btn-sm" onClick={onRefresh}>
            Refresh
          </button>
          {unreadCount > 0 && (
            <button className="btn btn-primary btn-sm" onClick={onMarkAllRead}>
              <CheckCheck size={15} />
              <span>Mark All as Read</span>
            </button>
          )}
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Bell size={38} /></div>
          <div className="empty-title">No notifications {filter === 'UNREAD' ? 'unread' : 'yet'}</div>
          <div className="empty-desc">
            Activity updates for applications, shortlists, and interviews will appear here automatically.
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {filtered.map((n) => (
            <div
              key={n.id}
              className="card"
              style={{
                padding: '16px 20px',
                borderLeft: n.is_read ? '1px solid var(--border)' : '4px solid var(--primary)',
                background: n.is_read ? '#ffffff' : '#f8faff',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '16px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
                <div style={{ marginTop: '2px' }}>{getIcon(n.type)}</div>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.95rem', color: 'var(--text-main)' }}>
                    {n.title}
                    {!n.is_read && <span className="badge badge-primary" style={{ marginLeft: '8px', fontSize: '0.68rem' }}>New</span>}
                  </div>
                  <div style={{ fontSize: '0.88rem', color: '#475569', marginTop: '3px' }}>{n.message}</div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '6px' }}>
                    {new Date(n.created_at).toLocaleString()}
                  </div>
                </div>
              </div>

              {!n.is_read && (
                <button className="btn btn-secondary btn-sm" onClick={() => onMarkRead(n.id)}>
                  Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
