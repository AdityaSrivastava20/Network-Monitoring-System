import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Play, ShieldAlert, Stethoscope } from 'lucide-react';
import { api } from '../api/client';

const DIAG_PRESETS = [
  {
    label: 'Check Local Services (8005, 5175)',
    target: '127.0.0.1',
    dns: 'google.com',
    ports: '22, 80, 443, 5432, 8005, 5175',
  },
  {
    label: 'Simulate DNS Failure',
    target: '127.0.0.1',
    dns: 'broken-domain.invalid',
    ports: '8005',
  },
  {
    label: 'Simulate Closed Service Ports',
    target: '127.0.0.1',
    dns: 'google.com',
    ports: '21, 23, 9999',
  },
  {
    label: 'Simulate Unreachable Host',
    target: '192.0.2.1',
    dns: 'google.com',
    ports: '22, 80, 443',
  },
];

export default function DiagnosticsTab({ devices, diagnostics, prefillTarget, onRefresh, onNotify }) {
  const [targetHost, setTargetHost] = useState(prefillTarget?.ip || '127.0.0.1');
  const [deviceId, setDeviceId] = useState(prefillTarget?.deviceId || '');
  const [dnsDomain, setDnsDomain] = useState('google.com');
  const [portsText, setPortsText] = useState('22, 53, 80, 443, 5432, 8005, 5175');
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const [latestResult, setLatestResult] = useState(null);

  useEffect(() => {
    if (prefillTarget?.ip) {
      setTargetHost(prefillTarget.ip);
      setDeviceId(prefillTarget.deviceId ? String(prefillTarget.deviceId) : '');
    }
  }, [prefillTarget]);

  const runWithParams = async (target, dns, portsStr, devId) => {
    setError('');
    setRunning(true);
    try {
      const ports = portsStr
        .split(',')
        .map((p) => parseInt(p.trim(), 10))
        .filter((n) => !Number.isNaN(n));
      const res = await api.runDiagnostic({
        device_id: devId ? Number(devId) : null,
        target_host: target.trim(),
        dns_domain: dns.trim() || null,
        ports,
      });
      setLatestResult(res);
      await onRefresh();
      onNotify?.(`Diagnostic complete for ${res.target_host}: ${res.failure_category.replaceAll('_', ' ')}.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleRun = async (e) => {
    e.preventDefault();
    await runWithParams(targetHost, dnsDomain, portsText, deviceId);
  };

  const handlePresetClick = async (preset) => {
    setDeviceId('');
    setTargetHost(preset.target);
    setDnsDomain(preset.dns);
    setPortsText(preset.ports);
    await runWithParams(preset.target, preset.dns, preset.ports, '');
  };

  const activeResult = latestResult || diagnostics[0] || null;

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title"><Stethoscope size={17} color="#38bdf8" /> Automated Network Troubleshooter</h2>
            <p className="helper-text">Runs ICMP ping, DNS resolution, and TCP port checks together to pinpoint the exact issue.</p>
          </div>
        </div>

        <div className="preset-row">
          <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>1-Click Sample Tests:</span>
          {DIAG_PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              className="preset-chip"
              disabled={running}
              onClick={() => handlePresetClick(p)}
            >
              {p.label}
            </button>
          ))}
        </div>

        {error && <div className="error-banner" style={{ marginBottom: '0.9rem' }}>{error}</div>}
        <form onSubmit={handleRun}>
          <div className="form-grid">
            <div className="field">
              <label>Pick Existing Device</label>
              <select
                value={deviceId}
                onChange={(e) => {
                  const id = e.target.value;
                  setDeviceId(id);
                  const found = devices.find((d) => String(d.id) === id);
                  if (found) setTargetHost(found.ip_address);
                }}
              >
                <option value="">Custom Target</option>
                {devices.map((d) => (
                  <option key={d.id} value={d.id}>{d.name} ({d.ip_address})</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Target IP or Hostname *</label>
              <input required value={targetHost} onChange={(e) => setTargetHost(e.target.value)} />
            </div>
            <div className="field">
              <label>DNS Domain to Test</label>
              <input value={dnsDomain} onChange={(e) => setDnsDomain(e.target.value)} placeholder="google.com" />
            </div>
            <div className="field">
              <label>TCP Ports (comma-separated)</label>
              <input value={portsText} onChange={(e) => setPortsText(e.target.value)} />
            </div>
          </div>
          <div style={{ marginTop: '0.95rem' }}>
            <button type="submit" className="btn btn-primary" disabled={running}>
              <Play size={14} /> {running ? 'Running Checks...' : 'Run Diagnostic Suite'}
            </button>
          </div>
        </form>
      </div>

      {activeResult && (
        <div className="card">
          <div className="card-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
              {activeResult.severity === 'info' ? (
                <CheckCircle2 size={22} color="#34d399" />
              ) : activeResult.severity === 'warning' ? (
                <AlertTriangle size={22} color="#fbbf24" />
              ) : (
                <ShieldAlert size={22} color="#fb7185" />
              )}
              <div>
                <h3 className="card-title">
                  Diagnosis for <span className="mono">{activeResult.target_host}</span>
                </h3>
                <p className="helper-text">{activeResult.summary}</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <span className={`badge badge-${activeResult.severity}`}>{activeResult.severity}</span>
              <span className="badge badge-unknown">{activeResult.failure_category.replaceAll('_', ' ')}</span>
            </div>
          </div>

          <div className="kpi-grid" style={{ marginBottom: '1rem' }}>
            <div className="card" style={{ background: '#0b1220' }}>
              <div className="kpi-label">1. Ping Reachability</div>
              <div style={{ marginTop: 6, fontWeight: 700, fontSize: '1.05rem', color: activeResult.ping_reachable ? '#34d399' : '#fb7185' }}>
                {activeResult.ping_reachable ? 'Reachable' : 'Unreachable'}
              </div>
              <div className="kpi-sub">
                Latency: {activeResult.latency_ms !== null ? `${activeResult.latency_ms} ms` : 'N/A'} · Loss: {activeResult.packet_loss_pct}%
              </div>
            </div>

            <div className="card" style={{ background: '#0b1220' }}>
              <div className="kpi-label">2. DNS Lookup ({activeResult.dns_domain || 'skipped'})</div>
              <div style={{ marginTop: 6 }}>
                <span className={`badge badge-${activeResult.dns_status}`}>{activeResult.dns_status}</span>
              </div>
              <div className="kpi-sub" style={{ marginTop: 6 }}>
                {activeResult.dns_resolved_ips?.length
                  ? `${activeResult.dns_resolved_ips.join(', ')} (${activeResult.dns_latency_ms} ms)`
                  : 'Could not resolve domain to an IP address'}
              </div>
            </div>

            <div className="card" style={{ background: '#0b1220' }}>
              <div className="kpi-label">3. TCP Port Status</div>
              <div style={{ marginTop: 6 }}>
                {activeResult.open_ports?.length ? (
                  activeResult.open_ports.map((p) => (
                    <span key={`open-${p}`} className="port-pill open">{p} OPEN</span>
                  ))
                ) : (
                  <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>No open ports found</span>
                )}
              </div>
              {activeResult.closed_ports?.length > 0 && (
                <div style={{ marginTop: 6 }}>
                  {activeResult.closed_ports.map((p) => (
                    <span key={`closed-${p}`} className="port-pill closed">{p} closed</span>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div style={{ background: '#0b1220', padding: '1rem 1.15rem', borderRadius: 12, border: '1px solid #1e293b' }}>
            <strong style={{ fontSize: '0.88rem', color: '#38bdf8' }}>Recommended Next Steps</strong>
            <ol className="rec-list">
              {(activeResult.recommendations || []).map((rec, idx) => (
                <li key={idx}>{rec}</li>
              ))}
            </ol>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Past Diagnostic Runs</h3>
            <p className="helper-text">Click any row to inspect its full troubleshooting details above.</p>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Target</th>
                <th>Diagnosis</th>
                <th>Ping</th>
                <th>DNS</th>
                <th>Open Ports</th>
              </tr>
            </thead>
            <tbody>
              {diagnostics.map((d) => (
                <tr key={d.id} style={{ cursor: 'pointer' }} onClick={() => setLatestResult(d)}>
                  <td>{new Date(d.created_at).toLocaleString()}</td>
                  <td className="mono">{d.target_host}</td>
                  <td><span className={`badge badge-${d.severity}`}>{d.failure_category.replaceAll('_', ' ')}</span></td>
                  <td>{d.ping_reachable ? `${d.latency_ms ?? 0} ms` : 'Unreachable'}</td>
                  <td><span className={`badge badge-${d.dns_status}`}>{d.dns_status}</span></td>
                  <td className="mono">{d.open_ports?.join(', ') || '—'}</td>
                </tr>
              ))}
              {diagnostics.length === 0 && (
                <tr><td colSpan={6} style={{ color: '#94a3b8' }}>No diagnostics run yet. Try one of the 1-Click Sample Tests above!</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
