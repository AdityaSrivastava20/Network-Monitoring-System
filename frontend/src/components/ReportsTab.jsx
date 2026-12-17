import React, { useState } from 'react';
import { Download, FileSpreadsheet, FileText, RefreshCw } from 'lucide-react';
import { api } from '../api/client';

export default function ReportsTab({ reports, summary, onRefresh, onNotify }) {
  const [title, setTitle] = useState('Network Health & Performance Report');
  const [reportType, setReportType] = useState('pdf');
  const [hours, setHours] = useState(24);
  const [generating, setGenerating] = useState(false);
  const [chartSeed, setChartSeed] = useState(Date.now());
  const [banner, setBanner] = useState('');

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setBanner('');
    try {
      const created = await api.generateReport({
        title: title.trim() || null,
        report_type: reportType,
        time_range_hours: Number(hours),
      });
      const msg = `Generated ${created.report_type.toUpperCase()} report: ${created.file_name}`;
      setBanner(msg);
      onNotify?.(msg);
      setChartSeed(Date.now());
      await onRefresh();
    } finally {
      setGenerating(false);
    }
  };

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title"><FileText size={17} color="#38bdf8" /> Export Network Health Reports</h2>
            <p className="helper-text">
              Includes {summary?.total_devices ?? 0} monitored device(s), active/past alerts, and Matplotlib performance charts.
            </p>
          </div>
        </div>
        {banner && <div className="success-banner" style={{ marginBottom: '0.9rem' }}>{banner}</div>}
        <form onSubmit={handleGenerate}>
          <div className="form-grid">
            <div className="field">
              <label>Report Title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <div className="field">
              <label>Format</label>
              <select value={reportType} onChange={(e) => setReportType(e.target.value)}>
                <option value="pdf">PDF (Summary + Matplotlib Charts)</option>
                <option value="csv">CSV (Excel / Spreadsheet Data)</option>
              </select>
            </div>
            <div className="field">
              <label>Time Window</label>
              <select value={hours} onChange={(e) => setHours(Number(e.target.value))}>
                <option value={1}>Last 1 Hour</option>
                <option value={6}>Last 6 Hours</option>
                <option value={24}>Last 24 Hours</option>
                <option value={72}>Last 3 Days</option>
                <option value={168}>Last 7 Days</option>
              </select>
            </div>
          </div>
          <div style={{ marginTop: '0.95rem', display: 'flex', gap: '0.6rem' }}>
            <button type="submit" className="btn btn-primary" disabled={generating}>
              {reportType === 'csv' ? <FileSpreadsheet size={15} /> : <FileText size={15} />}
              {generating ? 'Generating...' : `Generate ${reportType.toUpperCase()} Report`}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Matplotlib Performance Chart Preview</h3>
            <p className="helper-text">Live server-rendered PNG included inside PDF exports.</p>
          </div>
          <button className="btn btn-sm" onClick={() => setChartSeed(Date.now())}>
            <RefreshCw size={13} /> Refresh Chart
          </button>
        </div>
        <img
          src={api.getChartUrl(hours, chartSeed)}
          alt="Matplotlib Network Performance Chart"
          style={{ width: '100%', maxHeight: 460, objectFit: 'contain', borderRadius: 10, border: '1px solid #1e293b' }}
        />
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Generated Reports ({reports.length})</h3>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Created At</th>
                <th>Title</th>
                <th>Type</th>
                <th>Devices</th>
                <th>Logs</th>
                <th>Alerts</th>
                <th>Download</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <tr key={r.id}>
                  <td>{new Date(r.created_at).toLocaleString()}</td>
                  <td style={{ fontWeight: 500 }}>{r.title}</td>
                  <td><span className="badge badge-info">{r.report_type.toUpperCase()}</span></td>
                  <td>{r.device_count}</td>
                  <td>{r.log_count}</td>
                  <td>{r.alert_count}</td>
                  <td>
                    <a className="btn btn-primary btn-sm" href={api.getReportDownloadUrl(r.id)} target="_blank" rel="noreferrer">
                      <Download size={13} /> Download
                    </a>
                  </td>
                </tr>
              ))}
              {reports.length === 0 && (
                <tr><td colSpan={7} style={{ color: '#94a3b8' }}>No reports exported yet. Click "Generate Report" above!</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
