import React, { useState } from 'react';

const HistoryPanel = ({ 
  history, 
  onLoad, 
  onDelete, 
  onSave, 
  onClearAll,
  onClose 
}) => {
  const [saveName, setSaveName] = useState('');
  const [saveDescription, setSaveDescription] = useState('');
  const [showSaveForm, setShowSaveForm] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    if (saveName.trim()) {
      onSave(saveName.trim(), saveDescription.trim());
      setSaveName('');
      setSaveDescription('');
      setShowSaveForm(false);
    }
  };

  const formatDate = (isoString) => {
    const date = new Date(isoString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal history-panel" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2>📁 Simulation History</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>
        
        <div className="history-content">
          {/* Save current simulation */}
          <div className="history-section">
            {!showSaveForm ? (
              <button 
                className="btn btn-primary save-btn"
                onClick={() => setShowSaveForm(true)}
              >
                💾 Save Current Simulation
              </button>
            ) : (
              <form onSubmit={handleSave} className="save-form">
                <input
                  type="text"
                  placeholder="Simulation name..."
                  value={saveName}
                  onChange={(e) => setSaveName(e.target.value)}
                  autoFocus
                  required
                />
                <input
                  type="text"
                  placeholder="Description (optional)..."
                  value={saveDescription}
                  onChange={(e) => setSaveDescription(e.target.value)}
                />
                <div className="save-form-actions">
                  <button type="submit" className="btn btn-primary">Save</button>
                  <button 
                    type="button" 
                    className="btn" 
                    onClick={() => setShowSaveForm(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </div>
          
          {/* History list */}
          <div className="history-section">
            <h3>Saved Simulations</h3>
            
            {history && history.length > 0 ? (
              <div className="history-list">
                {history.map((sim) => (
                  <div key={sim.id} className="history-item">
                    <div className="history-item-info">
                      <span className="history-name">{sim.name}</span>
                      {sim.description && (
                        <span className="history-description">{sim.description}</span>
                      )}
                      <span className="history-meta">
                        {sim.body_count} bodies • {formatDate(sim.created_at)}
                      </span>
                    </div>
                    <div className="history-item-actions">
                      <button 
                        className="btn btn-small btn-load"
                        onClick={() => onLoad(sim.id)}
                        title="Load this simulation"
                      >
                        ▶
                      </button>
                      <button 
                        className="btn btn-small btn-delete"
                        onClick={() => onDelete(sim.id)}
                        title="Delete"
                      >
                        ×
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="no-history">No saved simulations yet.</p>
            )}
          </div>
          
          {/* Clear all */}
          {history && history.length > 0 && (
            <div className="history-section clear-section">
              {!confirmClear ? (
                <button 
                  className="btn btn-danger"
                  onClick={() => setConfirmClear(true)}
                >
                  🗑 Clear All History
                </button>
              ) : (
                <div className="confirm-clear">
                  <span>Delete all saved simulations?</span>
                  <button 
                    className="btn btn-danger"
                    onClick={() => {
                      onClearAll();
                      setConfirmClear(false);
                    }}
                  >
                    Yes, Delete All
                  </button>
                  <button 
                    className="btn"
                    onClick={() => setConfirmClear(false)}
                  >
                    Cancel
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default HistoryPanel;

