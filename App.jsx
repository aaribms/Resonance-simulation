import React, { useState, useEffect, useRef, useCallback } from 'react';
import SimulationCanvas from './components/SimulationCanvas';
import ControlPanel from './components/ControlPanel';
import EquationsPanel from './components/EquationsPanel';
import InfoPanel from './components/InfoPanel';
import BodyCreator from './components/BodyCreator';
import HistoryPanel from './components/HistoryPanel';
import AnalysisPanel from './components/AnalysisPanel';
import './styles/App.css';

const WS_URL = 'ws://localhost:8000/ws';
const API_URL = 'http://localhost:8000/api';

function App() {
  const [simulationState, setSimulationState] = useState({
    time: 0,
    dt: 0.002,
    is_running: false,
    is_paused: false,
    total_energy: 0,
    bodies: [],
    resonances: [],
    history: []
  });
  
  const [showEquations, setShowEquations] = useState(false);
  const [showBodyCreator, setShowBodyCreator] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [showAnalysis, setShowAnalysis] = useState(false);
  const [connected, setConnected] = useState(false);
  const [resonancePresets, setResonancePresets] = useState([]);
  const [collisionPresets, setCollisionPresets] = useState([]);
  const [scale, setScale] = useState(2.5);
  const [editingBody, setEditingBody] = useState(null);
  
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  // WebSocket connection
  const connectWebSocket = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    
    const ws = new WebSocket(WS_URL);
    
    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnected(true);
    };
    
    ws.onmessage = (event) => {
      try {
        const state = JSON.parse(event.data);
        setSimulationState(state);
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e);
      }
    };
    
    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnected(false);
      // Attempt reconnect after 2 seconds
      reconnectTimeoutRef.current = setTimeout(connectWebSocket, 2000);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    wsRef.current = ws;
  }, []);

  // Send message to server
  const sendMessage = useCallback((message) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  }, []);

  // Fetch presets on mount
  useEffect(() => {
    fetch(`${API_URL}/presets`)
      .then(res => res.json())
      .then(data => {
        setResonancePresets(data.resonance_presets || []);
        setCollisionPresets(data.collision_presets || []);
      })
      .catch(err => console.error('Failed to fetch presets:', err));
    
    connectWebSocket();
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connectWebSocket]);

  // Control handlers
  const handleStart = () => sendMessage({ action: 'start' });
  const handleStop = () => sendMessage({ action: 'stop' });
  const handlePause = () => sendMessage({ action: 'pause' });
  const handleReset = () => sendMessage({ action: 'reset' });
  
  const handleSpeedChange = (newDt) => {
    sendMessage({ action: 'speed', dt: newDt });
  };
  
  const handleLoadPreset = (presetId) => {
    sendMessage({ action: 'load_preset', preset_id: presetId });
  };
  
  const handleClearBodies = () => {
    sendMessage({ action: 'clear' });
  };
  
  const handleAddBody = (bodyData) => {
    sendMessage({ action: 'add_body', body: bodyData });
  };

  const handleScaleChange = (newScale) => {
    setScale(Math.max(0.5, Math.min(10, newScale)));
  };

  // History handlers
  const handleSaveSimulation = (name, description) => {
    sendMessage({ action: 'save', name, description });
  };

  const handleLoadFromHistory = (simId) => {
    sendMessage({ action: 'load_history', sim_id: simId });
    setShowHistory(false);
  };

  const handleDeleteFromHistory = (simId) => {
    sendMessage({ action: 'delete_history', sim_id: simId });
  };

  const handleClearHistory = () => {
    fetch(`${API_URL}/history`, { method: 'DELETE' })
      .catch(err => console.error('Failed to clear history:', err));
  };

  // Body management handlers
  const handleDeleteBody = (bodyId) => {
    sendMessage({ action: 'delete_body', body_id: bodyId });
  };

  const handleUpdateBody = (bodyId, updates) => {
    sendMessage({ action: 'update_body', body_id: bodyId, updates });
    setEditingBody(null);
  };

  // Tidal force handler
  const handleToggleTidal = () => {
    sendMessage({ action: 'toggle_tidal' });
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Orbital Resonance Simulation</h1>
        <div className="connection-status">
          <span className={`status-dot ${connected ? 'connected' : 'disconnected'}`}></span>
          {connected ? 'Connected' : 'Disconnected'}
        </div>
      </header>
      
      <main className="app-main">
        <div className="simulation-container">
          <SimulationCanvas 
            bodies={simulationState.bodies} 
            scale={scale}
          />
          
          <div className="scale-controls">
            <button onClick={() => handleScaleChange(scale * 1.2)}>−</button>
            <span>Zoom: {scale.toFixed(1)}x</span>
            <button onClick={() => handleScaleChange(scale / 1.2)}>+</button>
          </div>
        </div>
        
        <aside className="sidebar">
          <InfoPanel 
            state={simulationState}
            onDeleteBody={handleDeleteBody}
            onEditBody={setEditingBody}
            editingBody={editingBody}
            onUpdateBody={handleUpdateBody}
            onCancelEdit={() => setEditingBody(null)}
          />
          
          {showEquations && <EquationsPanel />}
        </aside>
      </main>
      
      <footer className="app-footer">
        <ControlPanel
          isRunning={simulationState.is_running}
          isPaused={simulationState.is_paused}
          dt={simulationState.dt}
          resonancePresets={resonancePresets}
          collisionPresets={collisionPresets}
          onStart={handleStart}
          onStop={handleStop}
          onPause={handlePause}
          onReset={handleReset}
          onSpeedChange={handleSpeedChange}
          onLoadPreset={handleLoadPreset}
          onToggleEquations={() => setShowEquations(!showEquations)}
          onToggleBodyCreator={() => setShowBodyCreator(!showBodyCreator)}
          onToggleHistory={() => setShowHistory(!showHistory)}
          onToggleAnalysis={() => setShowAnalysis(!showAnalysis)}
          onToggleTidal={handleToggleTidal}
          onClear={handleClearBodies}
          showEquations={showEquations}
          showAnalysis={showAnalysis}
          tidalEnabled={simulationState.tidal?.enabled ?? true}
          historyCount={simulationState.history?.length || 0}
        />
      </footer>
      
      {showBodyCreator && (
        <BodyCreator
          centralMass={simulationState.bodies[0]?.mass || 1.0}
          onAddBody={handleAddBody}
          onClear={handleClearBodies}
          onClose={() => setShowBodyCreator(false)}
        />
      )}

      {showHistory && (
        <HistoryPanel
          history={simulationState.history || []}
          onSave={handleSaveSimulation}
          onLoad={handleLoadFromHistory}
          onDelete={handleDeleteFromHistory}
          onClearAll={handleClearHistory}
          onClose={() => setShowHistory(false)}
        />
      )}

      {showAnalysis && (
        <AnalysisPanel
          analysis={simulationState.analysis}
          onClose={() => setShowAnalysis(false)}
        />
      )}
    </div>
  );
}

export default App;
