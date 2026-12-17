import React from 'react';

const PALETTE = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#fb7185'];

export function LatencyTrendChart({ logs }) {
  const validLogs = (logs || []).filter((l) => l.latency_ms !== null && l.latency_ms !== undefined);
  if (validLogs.length === 0) {
    return (
      <div style={{ padding: '2.5rem 1rem', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
        No latency samples recorded yet. Click "Probe All Devices" to collect measurements.
      </div>
    );
  }

  const byDevice = {};
  for (const l of validLogs) {
    if (!byDevice[l.device_name]) byDevice[l.device_name] = [];
    byDevice[l.device_name].push(l);
  }
  const seriesEntries = Object.entries(byDevice).slice(0, 5);
  const allValues = validLogs.map((l) => l.latency_ms);
  const maxVal = Math.max(10, ...allValues) * 1.15;

  const width = 620;
  const height = 210;
  const pad = { top: 18, right: 16, bottom: 26, left: 46 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  return (
    <div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: 'auto', display: 'block' }}>
        {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
          const y = pad.top + plotH - frac * plotH;
          const label = Math.round(frac * maxVal);
          return (
            <g key={frac}>
              <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#1e293b" strokeDasharray="3 3" />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fill="#64748b" fontSize="10">
                {label}ms
              </text>
            </g>
          );
        })}

        {seriesEntries.map(([name, pts], sIdx) => {
          const color = PALETTE[sIdx % PALETTE.length];
          const recent = pts.slice(-24);
          const coords = recent.map((p, idx) => {
            const x =
              recent.length === 1
                ? pad.left + plotW / 2
                : pad.left + (idx / (recent.length - 1)) * plotW;
            const y = pad.top + plotH - Math.min(1, p.latency_ms / maxVal) * plotH;
            return { x, y, val: p.latency_ms };
          });
          const pathD = coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(' ');
          return (
            <g key={name}>
              {coords.length > 1 && (
                <path d={pathD} fill="none" stroke={color} strokeWidth="2.2" strokeLinejoin="round" />
              )}
              {coords.map((c, idx) => (
                <circle key={idx} cx={c.x} cy={c.y} r="3" fill={color}>
                  <title>{`${name}: ${c.val} ms`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.85rem', marginTop: '0.4rem', fontSize: '0.78rem' }}>
        {seriesEntries.map(([name], idx) => (
          <span key={name} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem', color: '#cbd5e1' }}>
            <span style={{ width: 10, height: 10, borderRadius: 2, background: PALETTE[idx % PALETTE.length] }} />
            {name}
          </span>
        ))}
      </div>
    </div>
  );
}

export function BandwidthTrendChart({ series }) {
  const pts = (series || []).slice(-30);
  if (pts.length === 0) {
    return (
      <div style={{ padding: '2.5rem 1rem', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
        No bandwidth history recorded yet. Sample network interfaces to build trend data.
      </div>
    );
  }

  const maxVal = Math.max(
    10,
    ...pts.map((p) => Math.max(p.upload_kbps || 0, p.download_kbps || 0))
  ) * 1.15;

  const width = 620;
  const height = 210;
  const pad = { top: 18, right: 16, bottom: 26, left: 54 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const makeCoords = (key) =>
    pts.map((p, idx) => {
      const x = pts.length === 1 ? pad.left + plotW / 2 : pad.left + (idx / (pts.length - 1)) * plotW;
      const y = pad.top + plotH - Math.min(1, (p[key] || 0) / maxVal) * plotH;
      return { x, y, val: p[key] || 0 };
    });

  const downCoords = makeCoords('download_kbps');
  const upCoords = makeCoords('upload_kbps');

  const linePath = (coords) =>
    coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(' ');

  return (
    <div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: 'auto', display: 'block' }}>
        {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
          const y = pad.top + plotH - frac * plotH;
          const label = Math.round(frac * maxVal);
          return (
            <g key={frac}>
              <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#1e293b" strokeDasharray="3 3" />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fill="#64748b" fontSize="10">
                {label}
              </text>
            </g>
          );
        })}

        {downCoords.length > 1 && (
          <path d={linePath(downCoords)} fill="none" stroke="#38bdf8" strokeWidth="2.3" />
        )}
        {upCoords.length > 1 && (
          <path d={linePath(upCoords)} fill="none" stroke="#34d399" strokeWidth="2.3" />
        )}

        {downCoords.map((c, idx) => (
          <circle key={`d-${idx}`} cx={c.x} cy={c.y} r="2.8" fill="#38bdf8">
            <title>{`Download: ${c.val} Kbps`}</title>
          </circle>
        ))}
        {upCoords.map((c, idx) => (
          <circle key={`u-${idx}`} cx={c.x} cy={c.y} r="2.8" fill="#34d399">
            <title>{`Upload: ${c.val} Kbps`}</title>
          </circle>
        ))}
      </svg>
      <div style={{ display: 'flex', gap: '1rem', marginTop: '0.4rem', fontSize: '0.78rem', color: '#cbd5e1' }}>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
          <span style={{ width: 10, height: 10, borderRadius: 2, background: '#38bdf8' }} />
          Download (Kbps)
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
          <span style={{ width: 10, height: 10, borderRadius: 2, background: '#34d399' }} />
          Upload (Kbps)
        </span>
      </div>
    </div>
  );
}
