import React, { useState } from 'react';
import { ArrowDownUp, RefreshCw } from 'lucide-react';
import { api } from '../api/client';
import { BandwidthTrendChart } from './SvgCharts';

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let idx = 0;
  let val = bytes;
  while (val >= 1024 && idx < units.length - 1) {
    val /= 1024;
    idx += 1;
  }
  return `${val.toFixed(2)} ${units[idx]}`;
}

function formatRate(kbps) {
  if (!kbps) return '0 Kbps';
  if (kbps >= 1000) return `${(kbps / 1000).toFixed(2)} Mbps`;
  return `${kbps.toFixed(1)} Kbps`;
}

export default function BandwidthTab({ interfaces, trends, onRefresh, onNotify }) {
  const [sampling, setSampling] = useState(false);
  const [onlyUp, setOnlyUp] = useState(false);

  const visibleInterfaces = interfaces
    .filter((nic) => (onlyUp ? nic.is_up : true))
    .sort((a, b) => Number(b.is_up) - Number(a.is_up) || (b.download_kbps + b.upload_kbps) - (a.download_kbps + a.upload_kbps));

  const handleSample = async () => {
    setSampling(true);
    try {
      await api.sampleBandwidth();
      await onRefresh();
      onNotify?.('Updated live network interface throughput.');
    } finally {
      setSampling(false);
    }
  };

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title"><ArrowDownUp size={17} color="#34d399" /> Live Interface Traffic & Bandwidth</h2>
            <p className="helper-text">Samples your Wi-Fi, Ethernet, and virtual network adapters every 15 seconds via psutil.</p>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <button className="btn btn-sm" onClick={() => setOnlyUp((v) => !v)}>
              {onlyUp ? 'Show All Adapters' : 'Only Active (UP)'}
            </button>
            <button className="btn btn-primary btn-sm" onClick={handleSample} disabled={sampling}>
              <RefreshCw size={14} /> {sampling ? 'Sampling...' : 'Sample Now'}
            </button>
          </div>
        </div>
        <BandwidthTrendChart series={trends?.bandwidth_series} />
      </div>

      <div className="nic-grid">
        {visibleInterfaces.map((nic) => (
          <div className="card" key={nic.id}>
            <div className="card-header" style={{ marginBottom: '0.7rem' }}>
              <div>
                <div style={{ fontWeight: 700, fontSize: '0.96rem' }}>{nic.interface_name}</div>
                <div className="mono" style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                  {nic.ip_address || 'No IPv4'} · {nic.speed_mbps ? `${nic.speed_mbps} Mbps link` : 'Link speed N/A'}
                </div>
              </div>
              <span className={`badge ${nic.is_up ? 'badge-online' : 'badge-offline'}`}>
                {nic.is_up ? 'UP' : 'DOWN'}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem', marginBottom: '0.55rem' }}>
              <span>↓ Download: <strong style={{ color: '#38bdf8' }}>{formatRate(nic.download_kbps)}</strong></span>
              <span>↑ Upload: <strong style={{ color: '#34d399' }}>{formatRate(nic.upload_kbps)}</strong></span>
            </div>

            <div className="progress-track" title={`Utilization: ${nic.utilization_pct}%`}>
              <div className="progress-fill" style={{ width: `${Math.min(100, Math.max(2, nic.utilization_pct))}%` }} />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem', color: '#94a3b8', marginTop: '0.5rem' }}>
              <span>Total Sent: {formatBytes(nic.bytes_sent)}</span>
              <span>Total Recv: {formatBytes(nic.bytes_recv)}</span>
              <span>Errors: {nic.errin + nic.errout}</span>
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
