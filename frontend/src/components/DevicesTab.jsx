import React, { useState } from 'react';
import { Activity, History, Plus, Search, Stethoscope, Trash2 } from 'lucide-react';
import { api } from '../api/client';

const QUICK_PRESETS = [
  { label: '+ Home Router (192.168.1.1)', name: 'Home Gateway Router', ip_address: '192.168.1.1', hostname: 'router.local', device_type: 'router', location: 'Local LAN' },
  { label: '+ Quad9 DNS (9.9.9.9)', name: 'Quad9 DNS', ip_address: '9.9.9.9', hostname: 'dns.quad9.net', device_type: 'dns_resolver', location: 'External Edge' },
  { label: '+ Test Offline Server (192.0.2.1)', name: 'Test Offline Host', ip_address: '192.0.2.1', hostname: 'offline.test', device_type: 'server', location: 'Lab Simulation' },
];

export default function DevicesTab({ devices, onRefresh, onNotify, onRunDiagnosticForDevice }) {
  const [form, setForm] = useState({
    name: '',
    ip_address: '',
    hostname: '',
    device_type: 'server',
    location: '',
    description: '',
  });
  const [search, setSearch] = useState('');
  const [busyId, setBusyId] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [selectedLogs, setSelectedLogs] = useState(null);

  const filteredDevices = devices.filter((d) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      d.name.toLowerCase().includes(q) ||
      d.ip_address.toLowerCase().includes(q) ||
      d.status.toLowerCase().includes(q) ||
      (d.device_type || '').toLowerCase().includes(q)
    );
  });

  const handleAdd = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const created = await api.createDevice(form);
      setForm({ name: '', ip_address: '', hostname: '', device_type: 'server', location: '', description: '' });
      await onRefresh();
      onNotify?.(`Added "${created.name}" (${created.ip_address}). Click Ping to check status.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const applyPreset = (preset) => {
    setError('');
    setForm({
      name: preset.name,
      ip_address: preset.ip_address,
      hostname: preset.hostname,
      device_type: preset.device_type,
      location: preset.location,
      description: '',
    });
  };

  const handleProbe = async (device) => {
    setBusyId(device.id);
    setError('');
    try {
      const log = await api.probeDevice(device.id);
      await onRefresh();
      onNotify?.(
        `${device.name} is ${log.status.toUpperCase()}${log.latency_ms !== null ? ` (${log.latency_ms} ms)` : ''}.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (device) => {
    if (!window.confirm(`Remove "${device.name}" (${device.ip_address}) from monitoring?`)) {
      return;
    }
    setBusyId(device.id);
    setError('');
    try {
      await api.deleteDevice(device.id);
      await onRefresh();
      onNotify?.(`Removed "${device.name}" from inventory.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleViewLogs = async (device) => {
    try {
      const logs = await api.getDeviceLogs(device.id, 25);
      setSelectedLogs({ device, logs });
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title"><Plus size={17} color="#38bdf8" /> Add a Network Device</h2>
            <p className="helper-text">Enter a valid IPv4/IPv6 address or click a quick preset to test.</p>
          </div>
        </div>

        <div className="preset-row">
          <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Quick Fill:</span>
          {QUICK_PRESETS.map((p) => (
            <button key={p.ip_address} type="button" className="preset-chip" onClick={() => applyPreset(p)}>
              {p.label}
            </button>
          ))}
        </div>

        {error && <div className="error-banner" style={{ marginBottom: '0.9rem' }}>{error}</div>}
        <form onSubmit={handleAdd}>
          <div className="form-grid">
            <div className="field">
              <label>Device Name *</label>
              <input
                required
                placeholder="e.g. Office Router"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </div>
            <div className="field">
              <label>IP Address *</label>
              <input
                required
                placeholder="e.g. 192.168.1.1"
                value={form.ip_address}
                onChange={(e) => setForm({ ...form, ip_address: e.target.value })}
              />
            </div>
            <div className="field">
              <label>Hostname (optional)</label>
              <input
                placeholder="e.g. router.local"
                value={form.hostname}
                onChange={(e) => setForm({ ...form, hostname: e.target.value })}
              />
            </div>
            <div className="field">
              <label>Device Type</label>
              <select value={form.device_type} onChange={(e) => setForm({ ...form, device_type: e.target.value })}>
                <option value="server">Server</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="firewall">Firewall</option>
                <option value="dns_resolver">DNS Resolver</option>
                <option value="workstation">Workstation</option>
              </select>
            </div>
            <div className="field">
              <label>Location (optional)</label>
              <input
                placeholder="e.g. Main Office"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
              />
            </div>
          </div>
          <div style={{ marginTop: '0.95rem' }}>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              <Plus size={15} /> {submitting ? 'Adding...' : 'Register Device'}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Monitored Devices ({filteredDevices.length})</h2>
            <p className="helper-text">Use Ping for a quick check or Diagnose for full DNS + Port troubleshooting.</p>
          </div>
          <div className="search-box">
            <Search size={15} />
            <input
              placeholder="Search name, IP, or status..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Device</th>
                <th>IP Address</th>
                <th>Type</th>
                <th>Status</th>
                <th>Response Time</th>
                <th>Packet Loss</th>
                <th>Uptime</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredDevices.map((d) => (
                <tr key={d.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{d.name}</div>
                    {d.location && <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{d.location}</div>}
                  </td>
                  <td className="mono">{d.ip_address}</td>
                  <td>{d.device_type.replace('_', ' ')}</td>
                  <td><span className={`badge badge-${d.status}`}>{d.status}</span></td>
                  <td>{d.last_latency_ms !== null ? `${d.last_latency_ms} ms` : '—'}</td>
                  <td>{d.last_packet_loss !== null ? `${d.last_packet_loss}%` : '—'}</td>
                  <td>{d.uptime_pct}% ({d.uptime_checks_passed}/{d.uptime_checks_total})</td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.4rem' }}>
                      <button className="btn btn-sm" onClick={() => handleProbe(d)} disabled={busyId === d.id}>
                        <Activity size={13} /> {busyId === d.id ? '...' : 'Ping'}
                      </button>
                      <button className="btn btn-sm" onClick={() => onRunDiagnosticForDevice(d)}>
                        <Stethoscope size={13} /> Diagnose
                      </button>
                      <button className="btn btn-sm" onClick={() => handleViewLogs(d)}>
                        <History size={13} /> Logs
                      </button>
                      <button
                        className="btn btn-sm btn-danger"
                        onClick={() => handleDelete(d)}
                        disabled={busyId === d.id}
                        title="Remove device"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {filteredDevices.length === 0 && (
                <tr><td colSpan={8} style={{ color: '#94a3b8' }}>No matching devices found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {selectedLogs && (
        <div className="modal-backdrop" onClick={() => setSelectedLogs(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <h3 className="card-title">
                Check History — {selectedLogs.device.name} ({selectedLogs.device.ip_address})
              </h3>
              <button className="btn btn-sm" onClick={() => setSelectedLogs(null)}>Close</button>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Checked At</th>
                    <th>Status</th>
                    <th>Latency</th>
                    <th>Jitter</th>
                    <th>Loss</th>
                    <th>Method</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedLogs.logs.map((l) => (
                    <tr key={l.id}>
                      <td>{new Date(l.checked_at).toLocaleString()}</td>
                      <td><span className={`badge badge-${l.status}`}>{l.status}</span></td>
                      <td>{l.latency_ms !== null ? `${l.latency_ms} ms` : '—'}</td>
                      <td>{l.jitter_ms !== null ? `${l.jitter_ms} ms` : '—'}</td>
                      <td>{l.packet_loss_pct}%</td>
                      <td className="mono">{l.check_method}</td>
                    </tr>
                  ))}
                  {selectedLogs.logs.length === 0 && (
                    <tr><td colSpan={6} style={{ color: '#94a3b8' }}>No checks recorded for this device yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
