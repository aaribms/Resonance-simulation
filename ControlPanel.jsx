import React from 'react';

const ControlPanel = ({
  isRunning,
  isPaused,
  dt,
  resonancePresets,
  collisionPresets,
  onStart,
  onStop,
  onPause,
  onReset,
  onSpeedChange,
  onLoadPreset,
  onToggleEquations,
  onToggleBodyCreator,
  onToggleHistory,
  onToggleAnalysis,
  onToggleTidal,
  onClear,
  showEquations,
  showAnalysis,
  tidalEnabled,
  historyCount
}) => {
  const handleSpeedDecrease = () => {
    onSpeedChange(Math.max(0.0005, dt * 0.5));
  };
  
  const handleSpeedIncrease = () => {
    onSpeedChange(Math.min(0.02, dt * 2));
  };

  return (
    <div className="control-panel">
      <div className="control-group main-controls">
        {!isRunning ? (
          <button className="btn btn-start" onClick={onStart}>
            ▶ START
          </button>
        ) : (
          <button className="btn btn-stop" onClick={onStop}>
            ◼ STOP
          </button>
        )}
        
        <button 
          className={`btn btn-pause ${isPaused ? 'active' : ''}`} 
          onClick={onPause}
          disabled={!isRunning}
        >
          {isPaused ? '▶ Resume' : '⏸ Pause'}
        </button>
        
        <button className="btn btn-reset" onClick={onReset}>
          ↺ Reset
        </button>

        <button className="btn btn-clear" onClick={onClear} title="Clear all bodies">
          🗑 Clear
        </button>
      </div>
      
      <div className="control-group speed-controls">
        <button className="btn btn-small" onClick={handleSpeedDecrease}>
          ≪ Slower
        </button>
        <span className="speed-display">
          Δt: {(dt * 365.25).toFixed(2)} days/step
        </span>
        <button className="btn btn-small" onClick={handleSpeedIncrease}>
          Faster ≫
        </button>
      </div>
      
      <div className="control-group preset-controls">
        <select 
          className="preset-select resonance-preset"
          onChange={(e) => e.target.value && onLoadPreset(e.target.value)}
          defaultValue=""
        >
          <option value="" disabled>🪐 Resonance Simulations</option>
          {resonancePresets?.map(preset => (
            <option key={preset.id} value={preset.id}>
              {preset.name}
            </option>
          ))}
        </select>
        
        <select 
          className="preset-select collision-preset"
          onChange={(e) => e.target.value && onLoadPreset(e.target.value)}
          defaultValue=""
        >
          <option value="" disabled>⚠️ Collision/Unstable</option>
          {collisionPresets?.map(preset => (
            <option key={preset.id} value={preset.id}>
              {preset.name}
            </option>
          ))}
        </select>
      </div>
      
      <div className="control-group extra-controls">
        <button 
          className={`btn btn-toggle ${showEquations ? 'active' : ''}`}
          onClick={onToggleEquations}
        >
          📐 Equations
        </button>
        
        <button 
          className={`btn btn-toggle btn-analysis ${showAnalysis ? 'active' : ''}`}
          onClick={onToggleAnalysis}
        >
          🔬 Analysis
        </button>
        
        <button 
          className={`btn btn-toggle btn-tidal ${tidalEnabled ? 'active' : ''}`}
          onClick={onToggleTidal}
          title={tidalEnabled ? 'Tidal forces ON - click to disable' : 'Tidal forces OFF - click to enable'}
        >
          Tidal {tidalEnabled ? 'ON' : 'OFF'}
        </button>
        
        <button 
          className="btn btn-toggle"
          onClick={onToggleBodyCreator}
        >
          ➕ Add Body
        </button>

        <button 
          className="btn btn-toggle btn-history"
          onClick={onToggleHistory}
        >
          📁 History {historyCount > 0 && <span className="history-badge">{historyCount}</span>}
        </button>
      </div>
    </div>
  );
};

export default ControlPanel;
