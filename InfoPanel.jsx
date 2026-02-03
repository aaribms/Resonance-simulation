import React, { useState, useEffect } from 'react';

const InfoPanel = ({ 
  state, 
  onDeleteBody, 
  onEditBody, 
  editingBody, 
  onUpdateBody, 
  onCancelEdit 
}) => {
  const { time, dt, is_running, is_paused, total_energy, bodies, resonances, failures } = state;
  
  // Edit form state
  const [editForm, setEditForm] = useState({
    name: '',
    mass: '',
    posX: '',
    posY: '',
    velX: '',
    velY: '',
    color: '#ffffff'
  });

  // Colors for picker
  const colorOptions = [
    '#ff4444', '#ff8844', '#ffcc44', '#88ff44', '#44ffcc',
    '#44aaff', '#8844ff', '#ff44aa', '#ffffff', '#aaaaaa'
  ];

  // Populate edit form when editingBody changes
  useEffect(() => {
    if (editingBody) {
      const body = bodies.find(b => b.id === editingBody);
      if (body) {
        setEditForm({
          name: body.name,
          mass: body.mass.toString(),
          posX: body.position[0].toString(),
          posY: body.position[1].toString(),
          velX: body.velocity[0].toString(),
          velY: body.velocity[1].toString(),
          color: body.color
        });
      }
    }
  }, [editingBody, bodies]);

  const handleEditSubmit = (e) => {
    e.preventDefault();
    onUpdateBody(editingBody, {
      name: editForm.name,
      mass: parseFloat(editForm.mass),
      position: [parseFloat(editForm.posX), parseFloat(editForm.posY)],
      velocity: [parseFloat(editForm.velX), parseFloat(editForm.velY)],
      color: editForm.color
    });
  };
  
  const getStatusText = () => {
    if (!is_running) return 'STOPPED';
    if (is_paused) return 'PAUSED';
    return 'RUNNING';
  };
  
  const getStatusClass = () => {
    if (!is_running) return 'status-stopped';
    if (is_paused) return 'status-paused';
    return 'status-running';
  };

  // Format time with appropriate units
  const formatTime = (t) => {
    if (t < 1) {
      return `${(t * 365.25).toFixed(1)} days`;
    } else if (t < 100) {
      return `${t.toFixed(2)} yrs`;
    } else {
      return `${t.toFixed(1)} yrs`;
    }
  };

  // Format time step
  const formatTimeStep = (step) => {
    const days = step * 365.25;
    if (days < 1) {
      return `${(days * 24).toFixed(2)} hrs`;
    }
    return `${days.toFixed(2)} days`;
  };

  // Format energy (normalized units, dimensionless)
  const formatEnergy = (e) => {
    if (Math.abs(e) < 0.0001) {
      return `${(e * 1e6).toFixed(2)} ×10⁻⁶ E₀`;
    } else if (Math.abs(e) < 0.01) {
      return `${(e * 1000).toFixed(3)} ×10⁻³ E₀`;
    }
    return `${e.toFixed(4)} E₀`;
  };

  // Calculate velocity magnitude
  const getVelocityMag = (vel) => {
    return Math.sqrt(vel[0]**2 + vel[1]**2);
  };

  // Format distance from center (for orbital radius)
  const getDistance = (pos) => {
    return Math.sqrt(pos[0]**2 + pos[1]**2);
  };

  return (
    <div className="info-panel">
      <div className="info-section">
        <h3>Simulation Status</h3>
        <div className="info-grid">
          <span className="info-label">State:</span>
          <span className={`info-value ${getStatusClass()}`}>{getStatusText()}</span>
          
          <span className="info-label">Time:</span>
          <span className="info-value">{formatTime(time)}</span>
          
          <span className="info-label">Step:</span>
          <span className="info-value">{formatTimeStep(dt)}</span>
          
          <span className="info-label">Energy:</span>
          <span className="info-value">{formatEnergy(total_energy)}</span>
        </div>
      </div>
      
      {bodies.length > 0 && (
        <div className="info-section">
          <h3>Bodies ({bodies.length})</h3>
          
          {/* Central body */}
          {bodies[0] && (
            <div className={`body-info central-body ${editingBody === bodies[0].id ? 'editing' : ''}`}>
              <div className="body-header">
                <div className="body-name">
                  <span 
                    className="body-color-dot" 
                    style={{ backgroundColor: bodies[0].color }}
                  />
                  {bodies[0].name} <span className="body-type">(Central)</span>
                </div>
                <div className="body-actions">
                  <button 
                    className="btn-icon btn-edit" 
                    onClick={() => onEditBody(bodies[0].id)}
                    title="Edit body"
                  >
                    ✏️
                  </button>
                </div>
              </div>
              <div className="body-details">
                <span>M: {bodies[0].mass.toFixed(4)} M☉</span>
              </div>
              
              {/* Inline edit form for central body */}
              {editingBody === bodies[0].id && (
                <form className="edit-form" onSubmit={handleEditSubmit}>
                  <div className="edit-row">
                    <label>Name</label>
                    <input
                      type="text"
                      value={editForm.name}
                      onChange={(e) => setEditForm({...editForm, name: e.target.value})}
                    />
                  </div>
                  <div className="edit-row">
                    <label>Mass (M☉)</label>
                    <input
                      type="number"
                      step="0.0001"
                      value={editForm.mass}
                      onChange={(e) => setEditForm({...editForm, mass: e.target.value})}
                    />
                  </div>
                  <div className="edit-row">
                    <label>Color</label>
                    <div className="color-picker-mini">
                      {colorOptions.map(color => (
                        <button
                          key={color}
                          type="button"
                          className={`color-dot ${editForm.color === color ? 'selected' : ''}`}
                          style={{ backgroundColor: color }}
                          onClick={() => setEditForm({...editForm, color})}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="edit-actions">
                    <button type="submit" className="btn-save">Save</button>
                    <button type="button" className="btn-cancel" onClick={onCancelEdit}>Cancel</button>
                  </div>
                </form>
              )}
            </div>
          )}

          {/* Orbiting bodies */}
          {bodies.slice(1).map((body, index) => (
            <div key={body.id || index} className={`body-info ${editingBody === body.id ? 'editing' : ''}`}>
              <div className="body-header">
                <div className="body-name">
                  <span 
                    className="body-color-dot" 
                    style={{ backgroundColor: body.color }}
                  />
                  {body.name}
                </div>
                <div className="body-actions">
                  <button 
                    className="btn-icon btn-edit" 
                    onClick={() => onEditBody(body.id)}
                    title="Edit body"
                  >
                    ✏️
                  </button>
                  <button 
                    className="btn-icon btn-delete" 
                    onClick={() => onDeleteBody(body.id)}
                    title="Delete body"
                  >
                    🗑️
                  </button>
                </div>
              </div>
              <div className="body-details">
                <span title="Orbital Radius">r: {getDistance(body.position).toFixed(3)} AU</span>
                <span title="Velocity">v: {getVelocityMag(body.velocity).toFixed(3)} AU/yr</span>
              </div>
              <div className="body-details secondary">
                <span title="Mass">m: {(body.mass * 1e6).toFixed(2)} ×10⁻⁶ M☉</span>
              </div>
              
              {/* Inline edit form */}
              {editingBody === body.id && (
                <form className="edit-form" onSubmit={handleEditSubmit}>
                  <div className="edit-row">
                    <label>Name</label>
                    <input
                      type="text"
                      value={editForm.name}
                      onChange={(e) => setEditForm({...editForm, name: e.target.value})}
                    />
                  </div>
                  <div className="edit-row">
                    <label>Mass (M☉)</label>
                    <input
                      type="number"
                      step="0.00001"
                      value={editForm.mass}
                      onChange={(e) => setEditForm({...editForm, mass: e.target.value})}
                    />
                  </div>
                  <div className="edit-row-double">
                    <div className="edit-row">
                      <label>Pos X (AU)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={editForm.posX}
                        onChange={(e) => setEditForm({...editForm, posX: e.target.value})}
                      />
                    </div>
                    <div className="edit-row">
                      <label>Pos Y (AU)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={editForm.posY}
                        onChange={(e) => setEditForm({...editForm, posY: e.target.value})}
                      />
                    </div>
                  </div>
                  <div className="edit-row-double">
                    <div className="edit-row">
                      <label>Vel X (AU/yr)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={editForm.velX}
                        onChange={(e) => setEditForm({...editForm, velX: e.target.value})}
                      />
                    </div>
                    <div className="edit-row">
                      <label>Vel Y (AU/yr)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={editForm.velY}
                        onChange={(e) => setEditForm({...editForm, velY: e.target.value})}
                      />
                    </div>
                  </div>
                  <div className="edit-row">
                    <label>Color</label>
                    <div className="color-picker-mini">
                      {colorOptions.map(color => (
                        <button
                          key={color}
                          type="button"
                          className={`color-dot ${editForm.color === color ? 'selected' : ''}`}
                          style={{ backgroundColor: color }}
                          onClick={() => setEditForm({...editForm, color})}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="edit-actions">
                    <button type="submit" className="btn-save">Save</button>
                    <button type="button" className="btn-cancel" onClick={onCancelEdit}>Cancel</button>
                  </div>
                </form>
              )}
            </div>
          ))}
        </div>
      )}
      
      {resonances && resonances.length > 0 && (
        <div className="info-section resonances">
          <h3>🔄 Resonances Detected</h3>
          {resonances.map((res, index) => (
            <div key={index} className="resonance-item">
              {res.body1} — {res.body2}: <strong>{res.ratio}</strong>
            </div>
          ))}
        </div>
      )}

      {failures && failures.events && failures.events.length > 0 && (
        <div className="info-section failures">
          <h3>⚠️ Failure Events</h3>
          <div className="failure-summary">
            {failures.total_collisions > 0 && (
              <span className="failure-count collision">💥 {failures.total_collisions} collision{failures.total_collisions !== 1 ? 's' : ''}</span>
            )}
            {failures.total_escapes > 0 && (
              <span className="failure-count escape">🚀 {failures.total_escapes} escape{failures.total_escapes !== 1 ? 's' : ''}</span>
            )}
            {failures.total_ejections > 0 && (
              <span className="failure-count ejection">💨 {failures.total_ejections} ejection{failures.total_ejections !== 1 ? 's' : ''}</span>
            )}
          </div>
          <div className="failure-events">
            {failures.events.slice(-5).reverse().map((event, index) => (
              <div key={index} className={`failure-event ${event.type.toLowerCase()}`}>
                <span className="failure-type">
                  {event.type === 'COLLISION' && '💥'}
                  {event.type === 'ESCAPE' && '🚀'}
                  {event.type === 'EJECTION' && '💨'}
                  {event.type}
                </span>
                <span className="failure-body">{event.body1}{event.body2 && ` ↔ ${event.body2}`}</span>
                <span className="failure-time">t={event.time.toFixed(2)} yr</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="info-section units-legend">
        <h3>Units Reference</h3>
        <div className="units-list">
          <span><strong>AU</strong> = Astronomical Unit (Earth-Sun dist.)</span>
          <span><strong>M☉</strong> = Solar Mass (1.989×10³⁰ kg)</span>
          <span><strong>E₀</strong> = GM☉²/AU (normalized energy)</span>
          <span><strong>yr</strong> = Earth Year</span>
        </div>
      </div>
    </div>
  );
};

export default InfoPanel;
