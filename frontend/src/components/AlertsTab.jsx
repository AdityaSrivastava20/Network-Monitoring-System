import React, { useState } from 'react';
import { Bell, Check, CheckCheck, Search } from 'lucide-react';
import { api } from '../api/client';

export default function AlertsTab({ alerts, onRefresh, onNotify }) {
  const [statusFilter, setStatusFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [search, setSearch] = useState('');
  const [busyId, setBusyId] = useState(null);

  const activeCount = alerts.filter((a) => a.status === 'active').length;
  const ackCount = alerts.filter((a) => a.status === 'acknowledged').length;
  const resolvedCount = alerts.filter((a) => a.status === 'resolved').length;

  const filtered = alerts.filter((a) => {
    if (statusFilter && a.status !== statusFilter) return false;
    if (severityFilter && a.severity !== severityFilter) return false;
    const q = search.trim().toLowerCase();
    if (q && !a.title.toLowerCase().includes(q) && !a.message.toLowerCase().includes(q)) {
      return false;
    }
    return true;
  });

  const handleAck = async (alert) => {
    setBusyId(alert.id);
    try {
      await api.acknowledgeAlert(alert.id);
      await onRefresh();
      onNotify?.(`Marked alert "${alert.title}" as acknowledged.`);
    } finally {
      setBusyId(null);
    }
  };

  const handleResolve = async (alert) => {
    setBusyId(alert.id);
    try {
      await api.resolveAlert(alert.id);
      await onRefresh();
      onNotify?.(`Resolved alert "${alert.title}".`);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <>
      <div className="kpi-grid">
        <div className="card">
          <div className="kpi-label">Active Alerts</div>
          <div className="kpi-value" style={{ color: activeCount ? '#fb7185' : '#34d399' }}>{activeCount}</div>
          <div className="kpi-sub">Needs attention or investigation</div>
        </div>
        <div className="card">
          <div className="kpi-label">Acknowledged</div>
          <div className="kpi-value" style={{ color: '#fbbf24' }}>{ackCount}</div>
          <div className="kpi-sub">Seen by operator</div>
        </div>
        <div className="card">
          <div className="kpi-label">Resolved</div>
          <div className="kpi-value" style={{ color: '#34d399' }}>{resolvedCount}</div>
          <div className="kpi-sub">Fixed or auto-recovered</div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title"><Bell size={17} color="#fbbf24" /> Alert & Notification History ({filtered.length})</h2>
            <p className="helper-text">Alerts are created automatically for offline devices, high latency, packet loss, and DNS errors.</p>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <div className="search-box">
              <Search size={15} />
              <input placeholder="Search alerts..." value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="active">Active</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="resolved">Resolved</option>
            </select>
            <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
              <option value="">All Severities</option>
              <option value="critical">Critical</option>
              <option value="warning">Warning</option>
              <option value="info">Info</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Severity</th>
                <th>Category</th>
                <th>Details</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((a) => (
                <tr key={a.id}>
                  <td>{new Date(a.created_at).toLocaleString()}</td>
                  <td><span className={`badge badge-${a.severity}`}>{a.severity}</span></td>
                  <td className="mono">{a.alert_type.replaceAll('_', ' ')}</td>
                  <td style={{ whiteSpace: 'normal', minWidth: 260 }}>
                    <div style={{ fontWeight: 600 }}>{a.title}</div>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{a.message}</div>
                  </td>
                  <td><span className={`badge badge-${a.status}`}>{a.status}</span></td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.35rem' }}>
                      {a.status === 'active' && (
                        <button className="btn btn-sm" disabled={busyId === a.id} onClick={() => handleAck(a)}>
                          <Check size={13} /> Mark Seen
                        </button>
                      )}
                      {a.status !== 'resolved' && (
                        <button className="btn btn-sm" disabled={busyId === a.id} onClick={() => handleResolve(a)}>
                          <CheckCheck size={13} /> Resolve
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr><td colSpan={6} style={{ color: '#94a3b8' }}>No alerts match your filters.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
