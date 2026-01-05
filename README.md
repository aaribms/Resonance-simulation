# Orbital Resonance Simulation

A web-based N-body gravitational simulation demonstrating orbital resonance phenomena, built with **React** frontend and **Python FastAPI** backend.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### 1. Start the Python Backend Server

```bash
# Navigate to server directory
cd server

# Install Python dependencies
pip install -r requirements.txt

# Start the server
python main.py
```

The server will start at `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- WebSocket: `ws://localhost:8000/ws`

### 2. Start the React Frontend

Open a **new terminal** and run:

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start the development server
npm start
```

The frontend will open at `http://localhost:3000`

## 🎮 Features

### Simulation Controls
- **START/STOP** - Begin or halt the simulation
- **Pause/Resume** - Temporarily pause while running
- **Reset** - Return to initial positions
- **Speed controls** - Adjust simulation speed

### Preset Systems
1. **Jupiter's Moons** - Io, Europa, Ganymede in 1:2:4 Laplace resonance
2. **Inner Solar System** - Mercury through Mars
3. **2:1 Resonant Pair** - Simple demonstration
4. **TRAPPIST-1** - Multi-planet resonant chain

### Custom Bodies
Click **"➕ Add Body"** to create custom celestial bodies with:
- Custom name, mass, position
- Automatic circular orbit velocity calculation
- Manual velocity for elliptical orbits
- Custom colors

### Physics Equations Panel
Click **"📐 Equations"** to view the physics formulas used:
- Newton's Gravitation
- Kepler's Third Law
- Velocity Verlet integration
- And more...

## 📁 Project Structure

```
Resonance Testing Program/
├── server/
│   ├── main.py           # FastAPI server
│   ├── simulation.py     # Physics engine
│   └── requirements.txt  # Python dependencies
├── frontend/
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.jsx
│   │   ├── index.js
│   │   ├── components/
│   │   │   ├── SimulationCanvas.jsx
│   │   │   ├── ControlPanel.jsx
│   │   │   ├── InfoPanel.jsx
│   │   │   ├── EquationsPanel.jsx
│   │   │   └── BodyCreator.jsx
│   │   └── styles/
│   │       └── App.css
│   └── package.json
├── orbital_resonance_sim.py  # Original matplotlib version
└── README.md
```

## 🔬 Physics

The simulation uses:
- **Velocity Verlet integration** for accurate orbital mechanics
- **N-body gravitational interactions** between all bodies
- **Real-time resonance detection** based on orbital periods

### Key Equations
- Gravitational Force: `F = G·m₁·m₂/r²`
- Circular Orbit Velocity: `v = √(G·M/r)`
- Kepler's Third Law: `T² = (4π²/GM)·a³`
- Resonance Condition: `T₁/T₂ = n/m` (where n,m are integers)

## 🌐 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/state` | GET | Get current simulation state |
| `/api/presets` | GET | List available presets |
| `/api/preset/{id}` | POST | Load a preset system |
| `/api/bodies` | POST | Add a new body |
| `/api/bodies` | DELETE | Clear all bodies |
| `/api/control` | POST | Control simulation (start/stop/pause/reset) |
| `/api/speed` | POST | Set simulation speed |
| `/ws` | WebSocket | Real-time updates |

## 📜 Based On

- ECE (Einstein Cartan Evans) Theory - Paper 61
- "Space-time resonance in the Coulomb Law" by M.W. Evans & H. Eckardt

