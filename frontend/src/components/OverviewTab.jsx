import React from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowDownUp,
  CheckCircle2,
  Clock,
  FileText,
  Plus,
  Server,
  ShieldAlert,
  Stethoscope,
} from 'lucide-react';
import { BandwidthTrendChart, LatencyTrendChart } from './SvgCharts';

function formatKbps(kbps) {
  const val = Number(kbps || 0);
  if (val >= 1000) return `${(val / 1000).toFixed(2)} Mbps`;
  return `${val.toFixed(1)} Kbps`;
}

function getLatencyColor(ms) {
  if (ms === null || ms === undefined) return '#94a3b8';
  if (ms < 50) return '#34d399';
  if (ms < 150) return '#fbbf24';
  return '#fb7185';
}

export default function OverviewTab({ summary, devices, alerts, trends, onProbeAll, probing, onNavigate }) {
  const activeAlerts = (alerts || []).filter((a) => a.status === 'active');
  const offlineCount = summary?.offline_devices ?? 0;
  const criticalCount = summary?.critical_alerts ?? 0;

  let bannerState = 'healthy';
  let bannerTitle = 'All Systems Operating Normally';
  let bannerDesc = 'Monitored devices are reachable and within normal latency & packet-loss thresholds.';

  if (criticalCount > 0 || offlineCount > 0) {
    bannerState = 'critical';
    bannerTitle = `Attention Needed: ${offlineCount} Offline Device(s), ${activeAlerts.length} Active Alert(s)`;
    bannerDesc = 'Run automated troubleshooting on affected targets or review active alerts below.';
  } else if (activeAlerts.length > 0 || (summary?.degraded_devices ?? 0) > 0) {
    bannerState = 'warning';
    bannerTitle = `${activeAlerts.length} Warning Alert(s) Detected`;
    bannerDesc = 'Some targets show elevated latency or packet loss. Check Diagnostics or Alerts for details.';
  }

  return (
    <>
      <div className={`hero-banner ${bannerState}`}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          {bannerState === 'healthy' ? (
            <CheckCircle2 size={28} color="#34d399" />
          ) : bannerState === 'warning' ? (
            <AlertTriangle size={28} color="#fbbf24" />
          ) : (
            <ShieldAlert size={28} color="#fb7185" />
          )}
          <div>
            <div style={{ fontWeight: 700, fontSize: '1rem' }}>{bannerTitle}</div>
            <div style={{ fontSize: '0.83rem', color: '#cbd5e1' }}>{bannerDesc}</div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button className="btn btn-sm" onClick={() => onNavigate('devices')}>
            <Plus size={14} /> Add Device
          </button>
          <button className="btn btn-sm" onClick={() => onNavigate('diagnostics')}>
            <Stethoscope size={14} /> Troubleshoot
          </button>
          <button className="btn btn-sm" onClick={() => onNavigate('reports')}>
            <FileText size={14} /> Export Report
          </button>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="card">
          <div className="kpi-label">
            <span>Monitored Devices</span>
            <Server size={16} color="#38bdf8" />
          </div>
          <div className="kpi-value">{summary?.total_devices ?? 0}</div>
          <div className="kpi-sub">
            <span style={{ color: '#34d399' }}>{summary?.online_devices ?? 0} online</span>
            {' · '}
            <span style={{ color: '#fbbf24' }}>{summary?.degraded_devices ?? 0} slow</span>
            {' · '}
            <span style={{ color: '#fb7185' }}>{summary?.offline_devices ?? 0} offline</span>
          </div>
        </div>

        <div className="card">
          <div className="kpi-label">
            <span>Active Alerts</span>
            <AlertTriangle size={16} color={summary?.active_alerts ? '#fb7185' : '#34d399'} />
          </div>
          <div className="kpi-value" style={{ color: summary?.active_alerts ? '#fb7185' : '#34d399' }}>
            {summary?.active_alerts ?? 0}
          </div>
          <div className="kpi-sub">{summary?.critical_alerts ?? 0} critical · click Alerts tab to resolve</div>
        </div>

        <div className="card">
          <div className="kpi-label">
            <span>Average Response</span>
            <Clock size={16} color="#fbbf24" />
          </div>
          <div className="kpi-value" style={{ color: getLatencyColor(summary?.avg_latency_ms) }}>
            {summary?.avg_latency_ms !== null && summary?.avg_latency_ms !== undefined
              ? `${summary.avg_latency_ms} ms`
              : 'N/A'}
          </div>
          <div className="kpi-sub">Avg packet loss: {summary?.avg_packet_loss_pct ?? 0}%</div>
        </div>

        <div className="card">
          <div className="kpi-label">
            <span>Fleet Uptime</span>
            <CheckCircle2 size={16} color="#34d399" />
          </div>
          <div className="kpi-value">{summary?.avg_uptime_pct ?? 100}%</div>
          <div className="kpi-sub">
            Auto-monitor: {summary?.scheduler_running ? 'Running' : 'Paused'} · {summary?.database_dialect ?? 'sqlite'}
          </div>
        </div>

        <div className="card">
          <div className="kpi-label">
            <span>Live Traffic</span>
            <ArrowDownUp size={16} color="#818cf8" />
          </div>
          <div className="kpi-value" style={{ fontSize: '1.3rem' }}>
            ↓ {formatKbps(summary?.total_download_kbps)}
          </div>
          <div className="kpi-sub">↑ Upload: {formatKbps(summary?.total_upload_kbps)}</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <Activity size={17} color="#38bdf8" /> Response Time (Latency)
              </h2>
              <p className="helper-text">Lower ms means faster network response</p>
            </div>
            <button className="btn btn-sm" onClick={onProbeAll} disabled={probing}>
              {probing ? 'Checking...' : 'Check Now'}
            </button>
          </div>
          <LatencyTrendChart logs={trends?.latency_logs} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <ArrowDownUp size={17} color="#34d399" /> Network Bandwidth Trend
              </h2>
              <p className="helper-text">Download and upload throughput across active adapters</p>
            </div>
            <button className="btn btn-sm" onClick={() => onNavigate('bandwidth')}>
              View Adapters
            </button>
          </div>
          <BandwidthTrendChart series={trends?.bandwidth_series} />
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Device Health Snapshot</h2>
            <button className="btn btn-sm" onClick={() => onNavigate('devices')}>
              Manage Devices
            </button>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Device</th>
                  <th>IP</th>
                  <th>Status</th>
                  <th>Response</th>
                  <th>Uptime</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((d) => (
                  <tr key={d.id}>
                    <td style={{ fontWeight: 600 }}>{d.name}</td>
                    <td className="mono">{d.ip_address}</td>
                    <td><span className={`badge badge-${d.status}`}>{d.status}</span></td>
                    <td style={{ color: getLatencyColor(d.last_latency_ms), fontWeight: 600 }}>
                      {d.last_latency_ms !== null ? `${d.last_latency_ms} ms` : '—'}
                    </td>
                    <td>{d.uptime_pct}%</td>
                  </tr>
                ))}
                {devices.length === 0 && (
                  <tr><td colSpan={5} style={{ color: '#94a3b8' }}>No devices configured yet. Click "Add Device" above.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Active Alerts ({activeAlerts.length})</h2>
            <button className="btn btn-sm" onClick={() => onNavigate('alerts')}>
              Open Alert Center
            </button>
          </div>
          {activeAlerts.length === 0 ? (
            <div style={{ color: '#34d399', padding: '1.2rem 0.5rem', fontSize: '0.9rem' }}>
              No active issues right now. Try adding a test target or running Diagnostics to explore troubleshooting.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              {activeAlerts.slice(0, 5).map((a) => (
                <div
                  key={a.id}
                  style={{
                    padding: '0.75rem 0.9rem',
                    borderRadius: 10,
                    background: 'rgba(255,255,255,0.025)',
                    border: '1px solid #1e293b',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                    <strong style={{ fontSize: '0.88rem' }}>{a.title}</strong>
                    <span className={`badge badge-${a.severity}`}>{a.severity}</span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: 4 }}>{a.message}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
