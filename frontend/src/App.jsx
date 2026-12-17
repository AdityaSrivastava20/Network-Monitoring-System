import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  ArrowDownUp,
  Bell,
  FileText,
  KeyRound,
  LayoutDashboard,
  RefreshCw,
  Server,
  Stethoscope,
  X,
} from 'lucide-react';
import { api, getStoredApiKey, setStoredApiKey } from './api/client';
import OverviewTab from './components/OverviewTab';
import DevicesTab from './components/DevicesTab';
import DiagnosticsTab from './components/DiagnosticsTab';
import BandwidthTab from './components/BandwidthTab';
import AlertsTab from './components/AlertsTab';
import ReportsTab from './components/ReportsTab';

const TABS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'devices', label: 'Devices', icon: Server },
  { id: 'diagnostics', label: 'Troubleshoot', icon: Stethoscope },
  { id: 'bandwidth', label: 'Bandwidth', icon: ArrowDownUp },
  { id: 'alerts', label: 'Alerts', icon: Bell },
  { id: 'reports', label: 'Reports', icon: FileText },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState(null);
  const [devices, setDevices] = useState([]);
  const [diagnostics, setDiagnostics] = useState([]);
  const [interfaces, setInterfaces] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [probing, setProbing] = useState(false);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');
  const [lastUpdated, setLastUpdated] = useState(null);
  const [prefillDiag, setPrefillDiag] = useState(null);
  const [showKeyPrompt, setShowKeyPrompt] = useState(false);
  const [apiKeyInput, setApiKeyInput] = useState(getStoredApiKey());

  const notify = useCallback((msg) => {
    setToast(msg);
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const t = setTimeout(() => setToast(''), 4500);
    return () => clearTimeout(t);
  }, [toast]);

  const loadAll = useCallback(async () => {
    try {
      setError('');
      const [sum, tr, devs, diags, nics, alts, reps] = await Promise.all([
        api.getSummary(),
        api.getTrends(6),
        api.listDevices(),
        api.listDiagnostics(25),
        api.getInterfaces(),
        api.listAlerts(),
        api.listReports(),
      ]);
      setSummary(sum);
      setTrends(tr);
      setDevices(devs);
      setDiagnostics(diags);
      setInterfaces(nics);
      setAlerts(alts);
      setReports(reps);
      setLastUpdated(new Date());
    } catch (err) {
      setError(`Cannot reach backend API (port 8005): ${err.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    const timer = setInterval(loadAll, 20000);
    return () => clearInterval(timer);
  }, [loadAll]);

  const handleProbeAll = async () => {
    setProbing(true);
    try {
      const results = await api.probeAllDevices();
      await loadAll();
      notify(`Checked ${results.length} device(s) — status and graphs updated.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setProbing(false);
    }
  };

  const handleDiagnoseDevice = (device) => {
    setPrefillDiag({ deviceId: device.id, ip: device.ip_address });
    setActiveTab('diagnostics');
  };

  const saveApiKey = (e) => {
    e.preventDefault();
    setStoredApiKey(apiKeyInput.trim());
    setShowKeyPrompt(false);
    notify(apiKeyInput.trim() ? 'Admin API key saved.' : 'Admin API key cleared.');
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Activity size={21} />
          </div>
          <div>
            <h1>NetPulse Monitor</h1>
            <p>Network Health, Live Traffic & Auto-Troubleshooting</p>
          </div>
        </div>

        <div className="topbar-actions">
          <span className="live-pill" title="Auto-refreshes every 20 seconds">
            <span className={`live-dot ${error ? 'offline' : ''}`} />
            {error
              ? 'Disconnected'
              : lastUpdated
              ? `Live · ${lastUpdated.toLocaleTimeString()}`
              : 'Connecting...'}
          </span>
          <button className="btn btn-sm" onClick={() => setShowKeyPrompt((v) => !v)} title="Configure optional Admin API Key">
            <KeyRound size={14} /> {getStoredApiKey() ? 'Key Active' : 'Admin Key'}
          </button>
          <button className="btn btn-sm" onClick={loadAll} disabled={loading}>
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="btn btn-primary btn-sm" onClick={handleProbeAll} disabled={probing}>
            <Activity size={14} /> {probing ? 'Checking All...' : 'Check All Devices'}
          </button>
        </div>
      </header>

      <nav className="nav-tabs">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const activeCount = tab.id === 'alerts' ? summary?.active_alerts || 0 : 0;
          const deviceCount = tab.id === 'devices' ? devices.length : 0;
          return (
            <button
              key={tab.id}
              className={`nav-tab ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <Icon size={16} />
              <span>{tab.label}</span>
              {deviceCount > 0 && (
                <span style={{ fontSize: '0.72rem', opacity: 0.7 }}>({deviceCount})</span>
              )}
              {activeCount > 0 && (
                <span className="badge badge-critical" style={{ padding: '0.05rem 0.42rem', fontSize: '0.7rem' }}>
                  {activeCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <main className="main-content">
        {showKeyPrompt && (
          <form className="card" onSubmit={saveApiKey} style={{ display: 'flex', gap: '0.6rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <strong style={{ fontSize: '0.86rem' }}>Optional Admin X-API-Key:</strong>
            <input
              type="password"
              placeholder="Leave empty unless ADMIN_API_KEY is enabled in .env"
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
              style={{ flex: 1, minWidth: 240 }}
            />
            <button type="submit" className="btn btn-primary btn-sm">Save</button>
            <button type="button" className="btn btn-sm" onClick={() => setShowKeyPrompt(false)}>Cancel</button>
          </form>
        )}

        {toast && (
          <div className="toast-banner">
            <span>{toast}</span>
            <button className="btn btn-sm" onClick={() => setToast('')} style={{ padding: '0.2rem 0.4rem' }}>
              <X size={13} />
            </button>
          </div>
        )}

        {error && <div className="error-banner">{error}</div>}

        {activeTab === 'overview' && (
          <OverviewTab
            summary={summary}
            devices={devices}
            alerts={alerts}
            trends={trends}
            probing={probing}
            onProbeAll={handleProbeAll}
            onNavigate={setActiveTab}
          />
        )}
        {activeTab === 'devices' && (
          <DevicesTab
            devices={devices}
            onRefresh={loadAll}
            onNotify={notify}
            onRunDiagnosticForDevice={handleDiagnoseDevice}
          />
        )}
        {activeTab === 'diagnostics' && (
          <DiagnosticsTab
            devices={devices}
            diagnostics={diagnostics}
            prefillTarget={prefillDiag}
            onRefresh={loadAll}
            onNotify={notify}
          />
        )}
        {activeTab === 'bandwidth' && (
          <BandwidthTab interfaces={interfaces} trends={trends} onRefresh={loadAll} onNotify={notify} />
        )}
        {activeTab === 'alerts' && <AlertsTab alerts={alerts} onRefresh={loadAll} onNotify={notify} />}
        {activeTab === 'reports' && <ReportsTab reports={reports} summary={summary} onRefresh={loadAll} onNotify={notify} />}
      </main>
    </div>
  );
}
