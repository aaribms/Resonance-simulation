"""
FastAPI Server for Orbital Resonance Simulation
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncio
import json

from simulation import (
    SimulationEngine, 
    SimulationHistory,
    PRESETS, 
    calculate_circular_velocity,
    G
)

app = FastAPI(title="Orbital Resonance Simulation API")

# Global history instance
history = SimulationHistory()

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global simulation instance
simulation = SimulationEngine()

# WebSocket connections
active_connections: List[WebSocket] = []


# Pydantic models
class BodyCreate(BaseModel):
    id: Optional[str] = None
    name: str
    mass: float
    position: List[float]
    velocity: List[float]
    color: Optional[str] = '#FFFFFF'
    radius: Optional[float] = 0.03


class SimulationControl(BaseModel):
    action: str  # 'start', 'stop', 'pause', 'reset'


class SpeedControl(BaseModel):
    dt: float


class SaveSimulation(BaseModel):
    name: str
    description: Optional[str] = ""


class RenameSimulation(BaseModel):
    name: str
    description: Optional[str] = None


# REST API Endpoints
@app.get("/")
def root():
    return {"message": "Orbital Resonance Simulation API", "status": "running"}


@app.get("/api/state")
def get_state():
    """Get current simulation state."""
    return simulation.get_state()


# Mapping from preset ID to target resonance for experiment tracking
PRESET_RESONANCES = {
    'custom': 'Custom',
    'jupiter_moons': '1:2:4',
    'solar_system': 'Mixed',
    'resonant_pair': '2:1',
    'resonance_3_2': '3:2',
    'resonance_4_3': '4:3',
    'trappist': 'Chain (8:5, 5:3, 3:2, etc.)',
    'crossing_orbits': 'None (Unstable)',
    'resonance_drift': 'Near 2:1 (Drifting)',
    'chaotic_3body': 'None (Chaotic)',
    'collision_course': 'None (Collision)',
    'unstable_packed': 'None (Packed)',
    'retrograde_intruder': 'None (Retrograde)',
}


@app.get("/api/presets")
def get_presets():
    """Get list of available preset systems, categorized."""
    return {
        "resonance_presets": [
            {"id": "custom", "name": "✨ Custom (Blank Star)"},
            {"id": "jupiter_moons", "name": "Jupiter's Moons (1:2:4)"},
            {"id": "solar_system", "name": "Inner Solar System"},
            {"id": "resonant_pair", "name": "2:1 Resonant Pair"},
            {"id": "resonance_3_2", "name": "3:2 Resonant Pair"},
            {"id": "resonance_4_3", "name": "4:3 Resonant Pair"},
            {"id": "trappist", "name": "TRAPPIST-1 System"},
        ],
        "collision_presets": [
            {"id": "crossing_orbits", "name": "Crossing Orbits"},
            {"id": "resonance_drift", "name": "Resonance Drift (Near 2:1)"},
            {"id": "chaotic_3body", "name": "Chaotic Three-Body"},
            {"id": "collision_course", "name": "Collision Course"},
            {"id": "unstable_packed", "name": "Unstable Packed System"},
            {"id": "retrograde_intruder", "name": "Retrograde Intruder"},
        ]
    }


@app.post("/api/preset/{preset_id}")
def load_preset(preset_id: str):
    """Load a preset system."""
    if preset_id not in PRESETS:
        return {"error": f"Unknown preset: {preset_id}"}
    
    simulation.clear_bodies()
    bodies_data = PRESETS[preset_id]()
    
    for body_data in bodies_data:
        simulation.add_body(body_data)
    
    target_resonance = PRESET_RESONANCES.get(preset_id, "Unknown")
    simulation.store_initial_conditions(target_resonance)
    return simulation.get_state()


@app.post("/api/bodies")
def add_body(body: BodyCreate):
    """Add a body to the simulation."""
    body_data = body.dict()
    new_body = simulation.add_body(body_data)
    return new_body.to_dict()


@app.delete("/api/bodies")
def clear_bodies():
    """Clear all bodies from simulation."""
    simulation.clear_bodies()
    return {"status": "cleared"}


@app.delete("/api/bodies/{body_id}")
def delete_body(body_id: str):
    """Delete a specific body from the simulation."""
    for i, body in enumerate(simulation.bodies):
        if body.id == body_id:
            simulation.bodies.pop(i)
            if i < len(simulation.accelerations):
                simulation.accelerations.pop(i)
            # Also remove from analyzer
            if body_id in simulation.analyzer.orbit_data:
                del simulation.analyzer.orbit_data[body_id]
            return {"status": "deleted", "body_id": body_id}
    return {"error": f"Body not found: {body_id}"}


class BodyUpdate(BaseModel):
    name: Optional[str] = None
    mass: Optional[float] = None
    position: Optional[List[float]] = None
    velocity: Optional[List[float]] = None
    color: Optional[str] = None
    radius: Optional[float] = None


@app.put("/api/bodies/{body_id}")
def update_body(body_id: str, update: BodyUpdate):
    """Update a specific body's properties."""
    for body in simulation.bodies:
        if body.id == body_id:
            if update.name is not None:
                body.name = update.name
            if update.mass is not None:
                body.mass = update.mass
            if update.position is not None:
                body.position = list(update.position)
            if update.velocity is not None:
                body.velocity = list(update.velocity)
            if update.color is not None:
                body.color = update.color
            if update.radius is not None:
                body.radius = update.radius
            # Recompute accelerations after update
            simulation._compute_accelerations()
            return {"status": "updated", "body": body.to_dict()}
    return {"error": f"Body not found: {body_id}"}


# =============================================================================
# TIDAL FORCES API ENDPOINTS
# =============================================================================

class TidalSettings(BaseModel):
    enabled: Optional[bool] = None
    strength: Optional[float] = None


@app.get("/api/tidal")
def get_tidal_settings():
    """Get current tidal force settings."""
    return {
        "enabled": simulation.tidal_forces_enabled,
        "strength": simulation.tidal_strength,
        "events_count": len(simulation.tidal_events),
        "heating": simulation.tidal_heating
    }


@app.post("/api/tidal")
def update_tidal_settings(settings: TidalSettings):
    """Update tidal force settings."""
    if settings.enabled is not None:
        simulation.tidal_forces_enabled = settings.enabled
    if settings.strength is not None:
        simulation.tidal_strength = max(0.0, min(10.0, settings.strength))
    return {
        "status": "updated",
        "enabled": simulation.tidal_forces_enabled,
        "strength": simulation.tidal_strength
    }


@app.get("/api/tidal/events")
def get_tidal_events():
    """Get all recorded tidal events."""
    return {
        "events": [
            {
                'time': e.time,
                'body1': e.body1_name,
                'body2': e.body2_name,
                'separation': e.separation,
                'roche_limit': e.roche_limit,
                'type': e.event_type
            }
            for e in simulation.tidal_events
        ]
    }


@app.delete("/api/tidal/events")
def clear_tidal_events():
    """Clear tidal event history."""
    simulation.tidal_events = []
    simulation.tidal_heating = {}
    return {"status": "cleared"}


@app.post("/api/control")
def control_simulation(control: SimulationControl):
    """Control simulation (start, stop, pause, reset)."""
    action = control.action.lower()
    
    if action == 'start':
        simulation.start()
    elif action == 'stop':
        simulation.stop()
    elif action == 'pause':
        simulation.pause()
    elif action == 'reset':
        simulation.reset()
    else:
        return {"error": f"Unknown action: {action}"}
    
    return simulation.get_state()


@app.post("/api/speed")
def set_speed(speed: SpeedControl):
    """Set simulation speed (time step)."""
    simulation.set_speed(speed.dt)
    return {"dt": simulation.dt}


@app.get("/api/calculate-velocity")
def calc_velocity(central_mass: float, distance: float):
    """Calculate circular orbit velocity."""
    velocity = calculate_circular_velocity(central_mass, distance)
    return {"velocity": velocity, "central_mass": central_mass, "distance": distance}


@app.get("/api/equations")
def get_equations():
    """Get physics equations reference."""
    return {
        "equations": [
            {"name": "Newton's Gravitation", "formula": "F = G·m₁·m₂/r²"},
            {"name": "Gravitational Acceleration", "formula": "a = G·M/r²"},
            {"name": "Orbital Velocity", "formula": "v = √(G·M/r)"},
            {"name": "Kepler's Third Law", "formula": "T² = (4π²/GM)·a³"},
            {"name": "Resonance Condition", "formula": "T₁/T₂ = n/m (n,m ∈ ℤ)"},
            {"name": "Semi-major Axis", "formula": "a = -G·M·m/(2E)"},
            {"name": "Eccentricity", "formula": "e = √(1 + 2EL²/(G²M²m³))"},
            {"name": "Velocity Verlet (Position)", "formula": "x(t+dt) = x + v·dt + ½a·dt²"},
            {"name": "Velocity Verlet (Velocity)", "formula": "v(t+dt) = v + ½(a + a')·dt"},
        ]
    }


# =============================================================================
# RESONANCE ANALYSIS API ENDPOINTS
# =============================================================================

@app.get("/api/analysis")
def get_analysis():
    """Get comprehensive resonance analysis."""
    return simulation.get_analysis()


@app.get("/api/analysis/orbital-data")
def get_orbital_data():
    """Get orbital period data for all bodies."""
    analysis = simulation.get_analysis()
    return {"orbital_data": analysis.get('orbital_data', [])}


@app.get("/api/analysis/period-ratios")
def get_period_ratios():
    """Get period ratios between all body pairs."""
    analysis = simulation.get_analysis()
    return {"period_ratios": analysis.get('period_ratios', [])}


@app.get("/api/analysis/resonance-status")
def get_resonance_status():
    """Get detailed resonance lock status."""
    analysis = simulation.get_analysis()
    return {"resonance_status": analysis.get('resonance_status', [])}


@app.get("/api/analysis/conjunctions")
def get_conjunctions():
    """Get conjunction events and patterns."""
    analysis = simulation.get_analysis()
    return {
        "conjunctions": analysis.get('conjunctions', []),
        "patterns": analysis.get('conjunction_patterns', {})
    }


# =============================================================================
# DATA EXPORT API ENDPOINTS
# =============================================================================

from fastapi.responses import PlainTextResponse

@app.get("/api/export/data", response_class=PlainTextResponse)
def export_data_csv():
    """Export simulation data as CSV."""
    csv_data = simulation.export_data_csv()
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=simulation_data.csv"}
    )


@app.get("/api/export/analysis", response_class=PlainTextResponse)
def export_analysis_csv():
    """Export resonance analysis as CSV."""
    csv_data = simulation.export_analysis_csv()
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=resonance_analysis.csv"}
    )


@app.get("/api/export/spreadsheet", response_class=PlainTextResponse)
def export_spreadsheet_text():
    """Export data as tab-separated text for spreadsheet pasting."""
    text_data = simulation.export_spreadsheet_text()
    return PlainTextResponse(
        content=text_data,
        media_type="text/plain",
        headers={"Content-Disposition": "attachment; filename=resonance_data.txt"}
    )


@app.get("/api/export/spreadsheet-clipboard")
def get_spreadsheet_clipboard_text():
    """Get tab-separated text data for clipboard copy."""
    text_data = simulation.export_spreadsheet_text()
    return {"text": text_data}


# =============================================================================
# HISTORY API ENDPOINTS
# =============================================================================

@app.get("/api/history")
def get_history():
    """Get list of saved simulations."""
    return {"history": history.get_history()}


@app.post("/api/history/save")
def save_to_history(save_data: SaveSimulation):
    """Save current simulation to history."""
    # Get current bodies data
    bodies_data = [
        {
            'id': body.id,
            'name': body.name,
            'mass': body.mass,
            'position': body.position.copy(),
            'velocity': body.velocity.copy(),
            'color': body.color,
            'radius': body.radius
        }
        for body in simulation.bodies
    ]
    
    if not bodies_data:
        return {"error": "No bodies to save"}
    
    saved = history.save_simulation(
        name=save_data.name,
        description=save_data.description,
        bodies=bodies_data,
        dt=simulation.dt
    )
    
    return {"status": "saved", "simulation": saved.to_dict()}


@app.get("/api/history/{sim_id}")
def get_saved_simulation(sim_id: str):
    """Get a specific saved simulation."""
    saved = history.get_simulation(sim_id)
    if not saved:
        return {"error": f"Simulation not found: {sim_id}"}
    return saved.to_dict()


@app.post("/api/history/{sim_id}/load")
def load_from_history(sim_id: str):
    """Load a saved simulation."""
    saved = history.get_simulation(sim_id)
    if not saved:
        return {"error": f"Simulation not found: {sim_id}"}
    
    # Clear current simulation and load saved one
    simulation.clear_bodies()
    simulation.dt = saved.dt
    
    for body_data in saved.bodies:
        simulation.add_body(body_data)
    
    simulation.store_initial_conditions()
    
    return {"status": "loaded", "state": simulation.get_state()}


@app.put("/api/history/{sim_id}")
def rename_saved_simulation(sim_id: str, rename_data: RenameSimulation):
    """Rename a saved simulation."""
    success = history.rename_simulation(
        sim_id, 
        rename_data.name, 
        rename_data.description
    )
    
    if not success:
        return {"error": f"Simulation not found: {sim_id}"}
    
    return {"status": "renamed"}


@app.delete("/api/history/{sim_id}")
def delete_from_history(sim_id: str):
    """Delete a saved simulation."""
    success = history.delete_simulation(sim_id)
    
    if not success:
        return {"error": f"Simulation not found: {sim_id}"}
    
    return {"status": "deleted"}


@app.delete("/api/history")
def clear_history():
    """Clear all saved simulations."""
    history.clear_history()
    return {"status": "cleared"}


# WebSocket for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        while True:
            # Step simulation if running
            if simulation.is_running and not simulation.is_paused:
                simulation.step(num_steps=5)
            
            # Send state to client (include history list)
            state = simulation.get_state()
            state['history'] = history.get_history()
            await websocket.send_json(state)
            
            # Check for incoming messages
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.016)
                message = json.loads(data)
                
                if message.get('action') == 'start':
                    simulation.start()
                elif message.get('action') == 'stop':
                    simulation.stop()
                elif message.get('action') == 'pause':
                    simulation.pause()
                elif message.get('action') == 'reset':
                    simulation.reset()
                elif message.get('action') == 'speed':
                    simulation.set_speed(message.get('dt', 0.002))
                elif message.get('action') == 'load_preset':
                    preset_id = message.get('preset_id')
                    if preset_id in PRESETS:
                        simulation.clear_bodies()
                        for body_data in PRESETS[preset_id]():
                            simulation.add_body(body_data)
                        target_resonance = PRESET_RESONANCES.get(preset_id, "Unknown")
                        simulation.store_initial_conditions(target_resonance)
                elif message.get('action') == 'add_body':
                    simulation.add_body(message.get('body', {}))
                elif message.get('action') == 'clear':
                    simulation.clear_planets()  # Keep star, clear planets and events
                elif message.get('action') == 'save':
                    name = message.get('name', 'Unnamed')
                    description = message.get('description', '')
                    bodies_data = [
                        {
                            'id': body.id, 'name': body.name, 'mass': body.mass,
                            'position': body.position.copy(), 'velocity': body.velocity.copy(),
                            'color': body.color, 'radius': body.radius
                        }
                        for body in simulation.bodies
                    ]
                    if bodies_data:
                        history.save_simulation(name, description, bodies_data, simulation.dt)
                elif message.get('action') == 'load_history':
                    sim_id = message.get('sim_id')
                    saved = history.get_simulation(sim_id)
                    if saved:
                        simulation.clear_bodies()
                        simulation.dt = saved.dt
                        for body_data in saved.bodies:
                            simulation.add_body(body_data)
                        simulation.store_initial_conditions()
                elif message.get('action') == 'delete_history':
                    sim_id = message.get('sim_id')
                    history.delete_simulation(sim_id)
                elif message.get('action') == 'get_history':
                    # Will be sent with next state update
                    pass
                elif message.get('action') == 'delete_body':
                    body_id = message.get('body_id')
                    for i, body in enumerate(simulation.bodies):
                        if body.id == body_id:
                            simulation.bodies.pop(i)
                            if i < len(simulation.accelerations):
                                simulation.accelerations.pop(i)
                            if body_id in simulation.analyzer.orbit_data:
                                del simulation.analyzer.orbit_data[body_id]
                            break
                elif message.get('action') == 'update_body':
                    body_id = message.get('body_id')
                    updates = message.get('updates', {})
                    for body in simulation.bodies:
                        if body.id == body_id:
                            if 'name' in updates:
                                body.name = updates['name']
                            if 'mass' in updates:
                                body.mass = float(updates['mass'])
                            if 'position' in updates:
                                body.position = list(updates['position'])
                            if 'velocity' in updates:
                                body.velocity = list(updates['velocity'])
                            if 'color' in updates:
                                body.color = updates['color']
                            if 'radius' in updates:
                                body.radius = float(updates['radius'])
                            simulation._compute_accelerations()
                            break
                elif message.get('action') == 'toggle_tidal':
                    simulation.tidal_forces_enabled = not simulation.tidal_forces_enabled
                elif message.get('action') == 'set_tidal':
                    if 'enabled' in message:
                        simulation.tidal_forces_enabled = message['enabled']
                    if 'strength' in message:
                        simulation.tidal_strength = max(0.0, min(10.0, message['strength']))
                    
            except asyncio.TimeoutError:
                pass
            
            await asyncio.sleep(0.016)  # ~60 FPS
            
    except WebSocketDisconnect:
        active_connections.remove(websocket)


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("  ORBITAL RESONANCE SIMULATION - API SERVER")
    print("="*60)
    print("\n  Server starting at: http://localhost:8000")
    print("  API docs at: http://localhost:8000/docs")
    print("  WebSocket at: ws://localhost:8000/ws")
    print("\n  Press Ctrl+C to stop\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)

