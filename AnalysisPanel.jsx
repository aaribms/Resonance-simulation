import React, { useState } from 'react';

const API_URL = 'http://localhost:8000/api';

function AnalysisPanel({ analysis, onClose }) {
  const [activeTab, setActiveTab] = useState('summary');
  const [exportStatus, setExportStatus] = useState('');

  const handleExportData = async () => {
    try {
      setExportStatus('Downloading...');
      const response = await fetch(`${API_URL}/export/data`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'simulation_data.csv';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      setExportStatus('Downloaded!');
      setTimeout(() => setExportStatus(''), 2000);
    } catch (err) {
      setExportStatus('Export failed');
      console.error('Export error:', err);
    }
  };

  const handleExportAnalysis = async () => {
    try {
      setExportStatus('Downloading...');
      const response = await fetch(`${API_URL}/export/analysis`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'resonance_analysis.csv';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      setExportStatus('Downloaded!');
      setTimeout(() => setExportStatus(''), 2000);
    } catch (err) {
      setExportStatus('Export failed');
      console.error('Export error:', err);
    }
  };

  const handleCopySpreadsheet = async () => {
    try {
      setExportStatus('Copying...');
      const response = await fetch(`${API_URL}/export/spreadsheet-clipboard`);
      const data = await response.json();
      await navigator.clipboard.writeText(data.text);
      setExportStatus('Copied to clipboard! Paste into Excel/Sheets');
      setTimeout(() => setExportStatus(''), 3000);
    } catch (err) {
      setExportStatus('Copy failed - try Download instead');
      console.error('Copy error:', err);
    }
  };

  const handleDownloadSpreadsheet = async () => {
    try {
      setExportStatus('Downloading...');
      const response = await fetch(`${API_URL}/export/spreadsheet`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'resonance_data.txt';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      setExportStatus('Downloaded!');
      setTimeout(() => setExportStatus(''), 2000);
    } catch (err) {
      setExportStatus('Export failed');
      console.error('Export error:', err);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'LOCKED': return '#4ade80';
      case 'TRANSITIONAL': return '#facc15';
      case 'NOT LOCKED': return '#f87171';
      case 'MEASURING': return '#60a5fa';
      default: return '#9ca3af';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'LOCKED': return '🔒';
      case 'TRANSITIONAL': return '⚠️';
      case 'NOT LOCKED': return '🔓';
      case 'MEASURING': return '📏';
      default: return '❓';
    }
  };

  if (!analysis) {
    return (
      <div className="analysis-panel">
        <div className="panel-header">
          <h3>Resonance Analysis</h3>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>
        <div className="panel-content">
          <p className="no-data">No analysis data available. Start the simulation to begin collecting data.</p>
        </div>
      </div>
    );
  }

  const expSummary = analysis.experiment_summary || {};
  const initialConds = expSummary.initial_conditions || {};
  const lockTracking = expSummary.lock_tracking || {};

  return (
    <div className="analysis-panel">
      <div className="panel-header">
        <h3>🔬 Resonance Analysis</h3>
        <button className="close-btn" onClick={onClose}>×</button>
      </div>

      {/* QUICK EXPORT BAR */}
      <div className="quick-export-bar">
        <span className="export-label">📊 Export Data:</span>
        <button className="quick-export-btn csv" onClick={handleExportData}>
          CSV Raw Data
        </button>
        <button className="quick-export-btn analysis" onClick={handleExportAnalysis}>
          CSV Analysis
        </button>
        <button className="quick-export-btn clipboard" onClick={handleCopySpreadsheet}>
          📋 Copy for Spreadsheet
        </button>
        {exportStatus && <span className="quick-status">{exportStatus}</span>}
      </div>

      <div className="analysis-tabs">
        <button 
          className={`tab ${activeTab === 'summary' ? 'active' : ''}`}
          onClick={() => setActiveTab('summary')}
        >
          Experiment Summary
        </button>
        <button 
          className={`tab ${activeTab === 'orbital' ? 'active' : ''}`}
          onClick={() => setActiveTab('orbital')}
        >
          Orbital Data
        </button>
        <button 
          className={`tab ${activeTab === 'resonance' ? 'active' : ''}`}
          onClick={() => setActiveTab('resonance')}
        >
          Resonance Status
        </button>
        <button 
          className={`tab ${activeTab === 'conjunctions' ? 'active' : ''}`}
          onClick={() => setActiveTab('conjunctions')}
        >
          Conjunctions
        </button>
        <button 
          className={`tab ${activeTab === 'export' ? 'active' : ''}`}
          onClick={() => setActiveTab('export')}
        >
          Export Options
        </button>
      </div>

      <div className="panel-content">
        {/* EXPERIMENT SUMMARY TAB */}
        {activeTab === 'summary' && (
          <div className="summary-tab">
            <h4>Experiment Overview</h4>
            
            {/* Initial Conditions */}
            <div className="summary-section initial-conditions">
              <h5>📋 Initial Conditions (At Start)</h5>
              <div className="summary-grid">
                <div className="summary-item highlight">
                  <span className="label">Target Resonance:</span>
                  <span className="value">{expSummary.target_resonance || 'Not Set'}</span>
                </div>
                {initialConds.central_body && (
                  <div className="summary-item">
                    <span className="label">Central Body:</span>
                    <span className="value">{initialConds.central_body.name} ({initialConds.central_body.mass?.toFixed(4)} M☉)</span>
                  </div>
                )}
              </div>
              
              {initialConds.orbiting_bodies?.length > 0 && (
                <table className="initial-table">
                  <thead>
                    <tr>
                      <th>Planet</th>
                      <th>Mass (M☉)</th>
                      <th>Distance (AU)</th>
                      <th>Velocity (AU/yr)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {initialConds.orbiting_bodies.map((body, idx) => (
                      <tr key={idx}>
                        <td>{body.name}</td>
                        <td>{body.mass?.toExponential(2)}</td>
                        <td>{body.distance?.toFixed(4)}</td>
                        <td>{body.velocity_magnitude?.toFixed(4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              {(!initialConds.orbiting_bodies || initialConds.orbiting_bodies.length === 0) && (
                <p className="no-data">Load a preset to record initial conditions.</p>
              )}
            </div>

            {/* Results */}
            <div className="summary-section results">
              <h5>📊 Experiment Results (Current)</h5>
              <div className="summary-grid">
                <div className={`summary-item highlight ${expSummary.did_lock ? 'success' : 'warning'}`}>
                  <span className="label">Did It Lock?</span>
                  <span className="value big">{expSummary.did_lock ? 'YES ✓' : 'NO ✗'}</span>
                </div>
                <div className="summary-item">
                  <span className="label">Final State:</span>
                  <span className={`value state-${(expSummary.final_state || 'running').toLowerCase()}`}>
                    {expSummary.final_state || 'RUNNING'}
                  </span>
                </div>
              </div>

              {Object.keys(lockTracking).length > 0 && (
                <table className="lock-table">
                  <thead>
                    <tr>
                      <th>Body Pair</th>
                      <th>First Lock Time</th>
                      <th>Time Locked</th>
                      <th>Current Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(lockTracking).map(([pair, data], idx) => (
                      <tr key={idx}>
                        <td>{pair}</td>
                        <td>{data.first_lock_time ? `${data.first_lock_time.toFixed(3)} yr` : 'Never'}</td>
                        <td>{data.total_locked_time?.toFixed(3)} yr</td>
                        <td className={`status-${(data.current_status || '').toLowerCase().replace(' ', '-')}`}>
                          {data.current_status || 'Unknown'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              {Object.keys(lockTracking).length === 0 && (
                <p className="no-data">Run simulation longer to track lock timing.</p>
              )}
            </div>

            <div className="summary-actions">
              <button className="export-summary-btn" onClick={handleCopySpreadsheet}>
                📋 Copy Complete Report to Clipboard
              </button>
              <button className="export-summary-btn secondary" onClick={handleExportAnalysis}>
                💾 Download CSV
              </button>
            </div>
          </div>
        )}

        {/* ORBITAL DATA TAB */}
        {activeTab === 'orbital' && (
          <div className="orbital-tab">
            <h4>Orbital Period Measurements</h4>
            
            {analysis.orbital_data?.length === 0 ? (
              <p className="no-data">Waiting for bodies to complete orbits...</p>
            ) : (
              <div className="orbital-table">
                <table>
                  <thead>
                    <tr>
                      <th>Body</th>
                      <th>Orbits</th>
                      <th>Avg Period</th>
                      <th>Std Dev</th>
                      <th>Stability</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.orbital_data?.map((data, idx) => {
                      const stability = data.period_std > 0 && data.average_period > 0 
                        ? ((1 - data.period_std / data.average_period) * 100).toFixed(1)
                        : '---';
                      return (
                        <tr key={idx}>
                          <td className="body-name">{data.body_name}</td>
                          <td>{data.completed_orbits}</td>
                          <td>{data.average_period > 0 ? data.average_period.toFixed(4) : '---'} <span className="unit">yr</span></td>
                          <td>{data.period_std > 0 ? data.period_std.toFixed(6) : '---'}</td>
                          <td>
                            {stability !== '---' && (
                              <span className={`stability ${parseFloat(stability) > 98 ? 'high' : parseFloat(stability) > 95 ? 'medium' : 'low'}`}>
                                {stability}%
                              </span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            <h4 style={{marginTop: '20px'}}>Period Ratios</h4>
            {analysis.period_ratios?.length === 0 ? (
              <p className="no-data">Need at least 2 bodies with completed orbits...</p>
            ) : (
              <div className="ratio-cards">
                {analysis.period_ratios?.map((ratio, idx) => (
                  <div key={idx} className="ratio-card">
                    <div className="ratio-bodies">
                      <span>{ratio.body1}</span>
                      <span className="ratio-separator">:</span>
                      <span>{ratio.body2}</span>
                    </div>
                    <div className="ratio-value">{ratio.ratio.toFixed(4)}</div>
                    <div className="ratio-periods">
                      <span>T₁ = {ratio.period1?.toFixed(4)} yr</span>
                      <span>T₂ = {ratio.period2?.toFixed(4)} yr</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* RESONANCE STATUS TAB */}
        {activeTab === 'resonance' && (
          <div className="resonance-tab">
            <h4>Resonance Lock Analysis</h4>
            
            <div className="status-legend">
              <span className="legend-item">
                <span className="dot" style={{background: '#4ade80'}}></span> LOCKED
              </span>
              <span className="legend-item">
                <span className="dot" style={{background: '#facc15'}}></span> TRANSITIONAL
              </span>
              <span className="legend-item">
                <span className="dot" style={{background: '#f87171'}}></span> NOT LOCKED
              </span>
              <span className="legend-item">
                <span className="dot" style={{background: '#60a5fa'}}></span> MEASURING
              </span>
            </div>

            {analysis.resonance_status?.length === 0 ? (
              <p className="no-data">Waiting for orbital data to analyze resonances...</p>
            ) : (
              <div className="resonance-cards">
                {analysis.resonance_status?.map((status, idx) => (
                  <div key={idx} className={`resonance-card ${status.status.toLowerCase().replace(' ', '-')}`}>
                    <div className="resonance-header">
                      <span className="status-icon">{getStatusIcon(status.status)}</span>
                      <span className="status-label" style={{color: getStatusColor(status.status)}}>
                        {status.status}
                      </span>
                    </div>
                    <div className="resonance-bodies">
                      {status.body1} ↔ {status.body2}
                    </div>
                    <div className="resonance-details">
                      <div className="detail-row">
                        <span className="label">Measured Ratio:</span>
                        <span className="value">{status.ratio?.toFixed(4)}</span>
                      </div>
                      <div className="detail-row">
                        <span className="label">Nearest Resonance:</span>
                        <span className="value resonance-highlight">{status.nearest}</span>
                      </div>
                      <div className="detail-row">
                        <span className="label">Deviation:</span>
                        <span className="value">{(status.deviation * 100)?.toFixed(3)}%</span>
                      </div>
                      <div className="detail-row">
                        <span className="label">Confidence:</span>
                        <span className="value">
                          <div className="confidence-bar">
                            <div 
                              className="confidence-fill"
                              style={{
                                width: `${(status.confidence || 0) * 100}%`,
                                background: getStatusColor(status.status)
                              }}
                            ></div>
                          </div>
                          {((status.confidence || 0) * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="detail-row">
                        <span className="label">Drift Rate:</span>
                        <span className="value">{(status.drift_rate * 100)?.toFixed(4)}%/orbit</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="criteria-info">
              <h5>Lock Criteria</h5>
              <ul>
                <li><strong>LOCKED:</strong> Deviation &lt; 2%, drift &lt; 3%, min 3 orbits</li>
                <li><strong>TRANSITIONAL:</strong> Deviation &lt; 5%, drift &lt; 5%</li>
                <li><strong>NOT LOCKED:</strong> Outside transitional bounds</li>
                <li><strong>MEASURING:</strong> Insufficient orbital data</li>
              </ul>
            </div>
          </div>
        )}

        {/* CONJUNCTIONS TAB */}
        {activeTab === 'conjunctions' && (
          <div className="conjunctions-tab">
            <h4>Conjunction Events</h4>
            <p className="info-text">
              Conjunctions occur when two orbiting bodies align with the central body.
              Regular conjunction patterns indicate resonance.
            </p>

            {analysis.conjunctions?.length === 0 ? (
              <p className="no-data">No conjunctions detected yet. Continue simulation...</p>
            ) : (
              <>
                <div className="conjunction-list">
                  <table>
                    <thead>
                      <tr>
                        <th>Time</th>
                        <th>Bodies</th>
                        <th>Angle</th>
                        <th>Separation</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analysis.conjunctions?.slice(-15).reverse().map((conj, idx) => (
                        <tr key={idx}>
                          <td>{conj.time?.toFixed(3)} <span className="unit">yr</span></td>
                          <td>{conj.body1} & {conj.body2}</td>
                          <td>{conj.angle_deg?.toFixed(1)}°</td>
                          <td>{conj.separation_deg?.toFixed(3)}°</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <h4 style={{marginTop: '20px'}}>Conjunction Patterns</h4>
                {analysis.conjunction_patterns?.patterns?.length === 0 ? (
                  <p className="no-data">Need more conjunctions to detect patterns...</p>
                ) : (
                  <div className="pattern-cards">
                    {analysis.conjunction_patterns?.patterns?.map((pattern, idx) => (
                      <div key={idx} className="pattern-card">
                        <div className="pattern-header">
                          {pattern.body1} & {pattern.body2}
                        </div>
                        <div className="pattern-details">
                          <div className="detail-row">
                            <span>Total Conjunctions:</span>
                            <span>{pattern.conjunction_count}</span>
                          </div>
                          <div className="detail-row">
                            <span>Avg Interval:</span>
                            <span>{pattern.average_interval?.toFixed(4)} yr</span>
                          </div>
                          <div className="detail-row">
                            <span>Last Angle:</span>
                            <span>{pattern.last_angle_deg?.toFixed(1)}°</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* EXPORT TAB */}
        {activeTab === 'export' && (
          <div className="export-tab">
            <h4>Data Export System</h4>
            <p className="info-text">
              Export simulation data and analysis results for further analysis.
            </p>

            <div className="export-section">
              <div className="export-card spreadsheet-card">
                <h5>📋 Spreadsheet (Copy & Paste)</h5>
                <p>Tab-separated format optimized for pasting directly into Excel, Google Sheets, or Numbers.</p>
                <div className="export-stats">
                  <span>Format: Tab-separated</span>
                </div>
                <div className="export-btn-group">
                  <button 
                    className="export-btn primary"
                    onClick={handleCopySpreadsheet}
                  >
                    📋 Copy to Clipboard
                  </button>
                  <button 
                    className="export-btn secondary"
                    onClick={handleDownloadSpreadsheet}
                  >
                    ⬇️ Download .txt
                  </button>
                </div>
              </div>

              <div className="export-card">
                <h5>📊 Simulation Data (CSV)</h5>
                <p>Raw time-series data including positions, velocities, and orbital elements for all bodies.</p>
                <div className="export-stats">
                  <span>Data Points: {analysis.data_points_collected || 0}</span>
                </div>
                <button 
                  className="export-btn"
                  onClick={handleExportData}
                  disabled={!analysis.data_points_collected}
                >
                  Download CSV
                </button>
              </div>

              <div className="export-card">
                <h5>🔬 Analysis Results (CSV)</h5>
                <p>Orbital periods, resonance ratios, lock status, and conjunction events.</p>
                <div className="export-stats">
                  <span>Bodies: {analysis.orbital_data?.length || 0}</span>
                  <span>Conjunctions: {analysis.conjunctions?.length || 0}</span>
                </div>
                <button 
                  className="export-btn"
                  onClick={handleExportAnalysis}
                >
                  Download CSV
                </button>
              </div>
            </div>

            {exportStatus && (
              <div className={`export-status ${exportStatus.includes('failed') ? 'error' : exportStatus.includes('Copied') ? 'success clipboard' : 'success'}`}>
                {exportStatus}
              </div>
            )}

            <div className="csv-format-info">
              <h5>Export Format Details</h5>
              <div className="format-section">
                <h6>📋 Spreadsheet Format (Tab-Separated):</h6>
                <p>Includes all analysis data in sections: Orbital Periods, Period Ratios, Resonance Lock Status, Conjunctions, and Patterns. Just paste directly into any spreadsheet!</p>
              </div>
              <div className="format-section">
                <h6>📊 CSV Format:</h6>
                <ul>
                  <li><strong>Simulation Data:</strong> time, positions, velocities, orbital elements</li>
                  <li><strong>Analysis:</strong> periods, ratios, lock status, conjunctions</li>
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default AnalysisPanel;

