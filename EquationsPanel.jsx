import React from 'react';

const equations = [
  { name: "Newton's Gravitation", formula: "F = G·m₁·m₂/r²" },
  { name: "Gravitational Acceleration", formula: "a = G·M/r²" },
  { name: "Orbital Velocity", formula: "v = √(G·M/r)" },
  { name: "Kepler's Third Law", formula: "T² = (4π²/GM)·a³" },
  { name: "Resonance Condition", formula: "T₁/T₂ = n/m  (n,m ∈ ℤ)" },
  { name: "Semi-major Axis", formula: "a = -G·M·m/(2E)" },
  { name: "Eccentricity", formula: "e = √(1 + 2EL²/(G²M²m³))" },
  { name: "Velocity Verlet (Position)", formula: "x(t+dt) = x + v·dt + ½a·dt²" },
  { name: "Velocity Verlet (Velocity)", formula: "v(t+dt) = v + ½(a + a')·dt" },
  { name: "Tidal Acceleration", formula: "a_tidal ≈ 2GM·R/r³" },
  { name: "Roche Limit", formula: "d = R·(2M/m)^(1/3)" },
  { name: "Tidal Dissipation", formula: "Q = ω·E_stored/Ė_dissipated" },
];

const EquationsPanel = () => {
  return (
    <div className="equations-panel">
      <h3>📐 Physics Equations</h3>
      <div className="equations-list">
        {equations.map((eq, index) => (
          <div key={index} className="equation-item">
            <span className="equation-name">{eq.name}</span>
            <span className="equation-formula">{eq.formula}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default EquationsPanel;

