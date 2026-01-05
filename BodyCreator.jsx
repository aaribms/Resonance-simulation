import React, { useState } from 'react';

const COLORS = [
  '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7',
  '#ff7675', '#74b9ff', '#a29bfe', '#fd79a8', '#00b894'
];

const BodyCreator = ({ centralMass, onAddBody, onClear, onClose }) => {
  const [formData, setFormData] = useState({
    name: '',
    mass: 0.0001,
    distance: 1.0,
    velocityMode: 'circular', // 'circular' or 'manual'
    manualVx: 0,
    manualVy: 1,
    color: COLORS[0],
    radius: 0.03
  });

  const calculateCircularVelocity = (distance) => {
    return Math.sqrt(centralMass / distance);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    
    let velocity;
    if (formData.velocityMode === 'circular') {
      const v = calculateCircularVelocity(formData.distance);
      velocity = [0, v];
    } else {
      velocity = [parseFloat(formData.manualVx), parseFloat(formData.manualVy)];
    }
    
    const bodyData = {
      name: formData.name || `Planet_${Date.now()}`,
      mass: parseFloat(formData.mass),
      position: [parseFloat(formData.distance), 0],
      velocity: velocity,
      color: formData.color,
      radius: parseFloat(formData.radius)
    };
    
    onAddBody(bodyData);
    
    // Reset form with next color
    const currentColorIndex = COLORS.indexOf(formData.color);
    setFormData(prev => ({
      ...prev,
      name: '',
      distance: prev.distance + 0.3,
      color: COLORS[(currentColorIndex + 1) % COLORS.length]
    }));
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const circularVel = calculateCircularVelocity(formData.distance);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal body-creator" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Add Celestial Body</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Name</label>
            <input
              type="text"
              name="name"
              value={formData.name}
              onChange={handleChange}
              placeholder="Planet name"
            />
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Mass <span className="unit-hint">(M☉)</span></label>
              <div className="input-with-unit">
                <input
                  type="number"
                  name="mass"
                  value={formData.mass}
                  onChange={handleChange}
                  step="0.0001"
                  min="0.00001"
                />
                <span className="unit-label">M☉</span>
              </div>
              <span className="field-hint">Earth ≈ 3×10⁻⁶ M☉, Jupiter ≈ 10⁻³ M☉</span>
            </div>
            
            <div className="form-group">
              <label>Orbital Distance <span className="unit-hint">(AU)</span></label>
              <div className="input-with-unit">
                <input
                  type="number"
                  name="distance"
                  value={formData.distance}
                  onChange={handleChange}
                  step="0.1"
                  min="0.1"
                />
                <span className="unit-label">AU</span>
              </div>
              <span className="field-hint">1 AU = Earth-Sun distance</span>
            </div>
          </div>
          
          <div className="form-group">
            <label>Velocity Mode</label>
            <div className="radio-group">
              <label>
                <input
                  type="radio"
                  name="velocityMode"
                  value="circular"
                  checked={formData.velocityMode === 'circular'}
                  onChange={handleChange}
                />
                Circular Orbit (v = {circularVel.toFixed(4)} AU/yr)
              </label>
              <label>
                <input
                  type="radio"
                  name="velocityMode"
                  value="manual"
                  checked={formData.velocityMode === 'manual'}
                  onChange={handleChange}
                />
                Manual Velocity
              </label>
            </div>
          </div>
          
          {formData.velocityMode === 'manual' && (
            <div className="form-row">
              <div className="form-group">
                <label>Velocity X <span className="unit-hint">(AU/yr)</span></label>
                <div className="input-with-unit">
                  <input
                    type="number"
                    name="manualVx"
                    value={formData.manualVx}
                    onChange={handleChange}
                    step="0.1"
                  />
                  <span className="unit-label">AU/yr</span>
                </div>
              </div>
              <div className="form-group">
                <label>Velocity Y <span className="unit-hint">(AU/yr)</span></label>
                <div className="input-with-unit">
                  <input
                    type="number"
                    name="manualVy"
                    value={formData.manualVy}
                    onChange={handleChange}
                    step="0.1"
                  />
                  <span className="unit-label">AU/yr</span>
                </div>
              </div>
            </div>
          )}
          
          <div className="form-row">
            <div className="form-group">
              <label>Color</label>
              <div className="color-picker">
                {COLORS.map(color => (
                  <button
                    key={color}
                    type="button"
                    className={`color-option ${formData.color === color ? 'selected' : ''}`}
                    style={{ backgroundColor: color }}
                    onClick={() => setFormData(prev => ({ ...prev, color }))}
                  />
                ))}
              </div>
            </div>
            
            <div className="form-group">
              <label>Display Size</label>
              <div className="input-with-unit">
                <input
                  type="number"
                  name="radius"
                  value={formData.radius}
                  onChange={handleChange}
                  step="0.01"
                  min="0.01"
                  max="0.2"
                />
                <span className="unit-label">rel</span>
              </div>
              <span className="field-hint">Visual size only</span>
            </div>
          </div>
          
          <div className="form-actions">
            <button type="submit" className="btn btn-primary">
              Add Body
            </button>
            <button type="button" className="btn btn-danger" onClick={onClear}>
              Clear All
            </button>
          </div>
        </form>
        
        <div className="helper-text">
          <p>💡 <strong>Circular orbit:</strong> v = √(GM/r) for stable orbit</p>
          <p>💡 <strong>Resonance distances:</strong> 1.0, 1.587 (2:1), 2.08 (3:1) AU</p>
          <p>💡 <strong>Unit note:</strong> 1 AU/yr ≈ 4.74 km/s</p>
        </div>
      </div>
    </div>
  );
};

export default BodyCreator;
