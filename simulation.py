"""
N-Body Gravitational Simulation Engine
Adapted for web API use with FastAPI
With comprehensive resonance analysis features
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional
import math
from collections import deque
import csv
import io
from datetime import datetime

# Physical constants (normalized units)
G = 1.0


@dataclass
class OrbitData:
    """Tracks orbital data for a body."""
    body_id: str
    body_name: str
    completed_orbits: int = 0
    orbit_times: List[float] = field(default_factory=list)  # Times when orbits completed
    periods: List[float] = field(default_factory=list)  # Individual orbital periods
    last_angle: float = 0.0  # Previous angle from central body
    crossed_reference: bool = False  # Has crossed the reference line this orbit
    average_period: float = 0.0
    period_std: float = 0.0  # Standard deviation of periods


@dataclass 
class ConjunctionEvent:
    """Records a conjunction event between two bodies."""
    time: float
    body1_id: str
    body1_name: str
    body2_id: str
    body2_name: str
    angle: float  # Angle at conjunction
    angular_separation: float  # How close they were


@dataclass
class ResonanceStatus:
    """Detailed resonance status between two bodies."""
    body1_id: str
    body1_name: str
    body2_id: str
    body2_name: str
    period_ratio: float
    nearest_resonance: str  # e.g., "2:1"
    resonance_deviation: float  # How far from exact resonance
    is_locked: bool
    confidence: float  # 0-1 confidence in lock status
    drift_rate: float  # Rate of drift from resonance
    status: str  # "LOCKED", "TRANSITIONAL", "NOT LOCKED"


@dataclass
class CelestialBody:
    """Represents a celestial body in the simulation."""
    id: str
    name: str
    mass: float
    position: List[float]
    velocity: List[float]
    color: str = '#FFFFFF'
    radius: float = 0.03
    trail: List[List[float]] = field(default_factory=list)
    trail_max_length: int = 300
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'mass': self.mass,
            'position': self.position,
            'velocity': self.velocity,
            'color': self.color,
            'radius': self.radius,
            'trail': self.trail[-100:]  # Send last 100 points to reduce payload
        }
    
    def add_trail_point(self):
        self.trail.append(self.position.copy())
        if len(self.trail) > self.trail_max_length:
            self.trail.pop(0)


class ResonanceAnalyzer:
    """
    Comprehensive resonance analysis system.
    Handles orbital period measurement, conjunction detection, and resonance lock analysis.
    """
    
    # Common resonance ratios to check
    COMMON_RESONANCES = [
        (1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2),
        (1, 4), (4, 1), (3, 4), (4, 3), (1, 5), (5, 1),
        (2, 5), (5, 2), (3, 5), (5, 3), (4, 5), (5, 4),
        (1, 6), (6, 1), (5, 6), (6, 5), (7, 8), (8, 7)
    ]
    
    def __init__(self):
        self.orbit_data: Dict[str, OrbitData] = {}
        self.conjunctions: List[ConjunctionEvent] = []
        self.resonance_history: List[Dict] = []  # Track ratio over time
        self.data_records: List[Dict] = []  # For CSV export
        self.conjunction_threshold: float = 0.05  # radians (~3 degrees)
        self.max_conjunctions: int = 100
        self.max_data_records: int = 10000
        
    def reset(self):
        """Reset all analysis data."""
        self.orbit_data = {}
        self.conjunctions = []
        self.resonance_history = []
        self.data_records = []
    
    def initialize_body(self, body_id: str, body_name: str):
        """Initialize tracking for a new body."""
        if body_id not in self.orbit_data:
            self.orbit_data[body_id] = OrbitData(body_id=body_id, body_name=body_name)
    
    def update(self, time: float, bodies: List['CelestialBody'], central_body: 'CelestialBody'):
        """
        Update analysis with current simulation state.
        Should be called each simulation step.
        """
        # Initialize tracking for new bodies
        for body in bodies:
            if body.id != central_body.id:
                self.initialize_body(body.id, body.name)
        
        # Track orbital periods
        self._track_orbits(time, bodies, central_body)
        
        # Detect conjunctions
        self._detect_conjunctions(time, bodies, central_body)
        
        # Record data point (every 10 time units to avoid too much data)
        if len(self.data_records) == 0 or time - self.data_records[-1].get('time', 0) > 0.1:
            self._record_data_point(time, bodies, central_body)
    
    def _get_angle(self, body: 'CelestialBody', central: 'CelestialBody') -> float:
        """Get angle of body relative to central body (0 = positive x-axis)."""
        dx = body.position[0] - central.position[0]
        dy = body.position[1] - central.position[1]
        return math.atan2(dy, dx)
    
    def _get_distance(self, body: 'CelestialBody', central: 'CelestialBody') -> float:
        """Get distance from central body."""
        dx = body.position[0] - central.position[0]
        dy = body.position[1] - central.position[1]
        return math.sqrt(dx*dx + dy*dy)
    
    def _track_orbits(self, time: float, bodies: List['CelestialBody'], central: 'CelestialBody'):
        """
        Detect when a body completes an orbit by crossing the positive x-axis.
        """
        for body in bodies:
            if body.id == central.id:
                continue
                
            data = self.orbit_data.get(body.id)
            if not data:
                continue
            
            angle = self._get_angle(body, central)
            
            # Detect crossing from negative to positive (crossing x-axis going counterclockwise)
            # We use a reference line at angle 0 (positive x-axis)
            crossed_up = data.last_angle < 0 and angle >= 0
            crossed_down = data.last_angle > 0 and angle <= 0 and not (data.last_angle > 2.5)
            
            if crossed_up and data.crossed_reference:
                # Completed an orbit
                data.completed_orbits += 1
                data.orbit_times.append(time)
                
                # Calculate period from last two orbit completions
                if len(data.orbit_times) >= 2:
                    period = data.orbit_times[-1] - data.orbit_times[-2]
                    data.periods.append(period)
                    
                    # Keep only last 20 periods for averaging
                    if len(data.periods) > 20:
                        data.periods = data.periods[-20:]
                    
                    # Update statistics
                    if len(data.periods) > 0:
                        data.average_period = sum(data.periods) / len(data.periods)
                        if len(data.periods) > 1:
                            variance = sum((p - data.average_period)**2 for p in data.periods) / len(data.periods)
                            data.period_std = math.sqrt(variance)
                
                data.crossed_reference = False
            
            # Track if we've moved past the reference line (going away from it)
            if angle < -0.5:  # Body has moved past the reference
                data.crossed_reference = True
            
            data.last_angle = angle
    
    def _detect_conjunctions(self, time: float, bodies: List['CelestialBody'], central: 'CelestialBody'):
        """
        Detect when two orbiting bodies align (conjunction).
        """
        orbiting = [b for b in bodies if b.id != central.id]
        
        for i, body1 in enumerate(orbiting):
            for body2 in orbiting[i+1:]:
                angle1 = self._get_angle(body1, central)
                angle2 = self._get_angle(body2, central)
                
                # Angular separation
                separation = abs(angle1 - angle2)
                if separation > math.pi:
                    separation = 2 * math.pi - separation
                
                # Check if conjunction (bodies aligned within threshold)
                if separation < self.conjunction_threshold:
                    # Avoid duplicate conjunctions
                    if self.conjunctions:
                        last = self.conjunctions[-1]
                        if (last.body1_id == body1.id and last.body2_id == body2.id and 
                            time - last.time < 0.1):
                            continue
                    
                    event = ConjunctionEvent(
                        time=time,
                        body1_id=body1.id,
                        body1_name=body1.name,
                        body2_id=body2.id,
                        body2_name=body2.name,
                        angle=(angle1 + angle2) / 2,
                        angular_separation=separation
                    )
                    self.conjunctions.append(event)
                    
                    # Limit stored conjunctions
                    if len(self.conjunctions) > self.max_conjunctions:
                        self.conjunctions = self.conjunctions[-self.max_conjunctions:]
    
    def _record_data_point(self, time: float, bodies: List['CelestialBody'], central: 'CelestialBody'):
        """Record a data point for CSV export."""
        record = {'time': time}
        
        for body in bodies:
            if body.id == central.id:
                continue
            
            prefix = body.name.replace(' ', '_')
            record[f'{prefix}_x'] = body.position[0]
            record[f'{prefix}_y'] = body.position[1]
            record[f'{prefix}_vx'] = body.velocity[0]
            record[f'{prefix}_vy'] = body.velocity[1]
            record[f'{prefix}_r'] = self._get_distance(body, central)
            record[f'{prefix}_angle'] = self._get_angle(body, central)
            
            data = self.orbit_data.get(body.id)
            if data:
                record[f'{prefix}_orbits'] = data.completed_orbits
                record[f'{prefix}_avg_period'] = data.average_period
        
        self.data_records.append(record)
        
        # Limit stored records
        if len(self.data_records) > self.max_data_records:
            self.data_records = self.data_records[-self.max_data_records:]
    
    def get_period_ratios(self) -> List[Dict]:
        """Calculate period ratios between all pairs of bodies."""
        ratios = []
        body_ids = list(self.orbit_data.keys())
        
        for i, id1 in enumerate(body_ids):
            for id2 in body_ids[i+1:]:
                data1 = self.orbit_data[id1]
                data2 = self.orbit_data[id2]
                
                if data1.average_period > 0 and data2.average_period > 0:
                    # Always put longer period first for consistent ratios
                    if data1.average_period > data2.average_period:
                        ratio = data1.average_period / data2.average_period
                        name1, name2 = data1.body_name, data2.body_name
                    else:
                        ratio = data2.average_period / data1.average_period
                        name1, name2 = data2.body_name, data1.body_name
                    
                    ratios.append({
                        'body1': name1,
                        'body2': name2,
                        'ratio': ratio,
                        'period1': data1.average_period if data1.average_period > data2.average_period else data2.average_period,
                        'period2': data2.average_period if data1.average_period > data2.average_period else data1.average_period
                    })
        
        return ratios
    
    def find_nearest_resonance(self, ratio: float) -> Tuple[str, float]:
        """Find the nearest integer resonance to a given ratio."""
        best_resonance = "1:1"
        best_deviation = abs(ratio - 1.0)
        
        for n, m in self.COMMON_RESONANCES:
            target = n / m
            deviation = abs(ratio - target)
            if deviation < best_deviation:
                best_deviation = deviation
                best_resonance = f"{n}:{m}"
        
        return best_resonance, best_deviation
    
    def analyze_resonance_lock(self) -> List[ResonanceStatus]:
        """
        Analyze whether bodies are in resonance lock.
        Uses statistical measures to determine lock status.
        """
        statuses = []
        body_ids = list(self.orbit_data.keys())
        
        for i, id1 in enumerate(body_ids):
            for id2 in body_ids[i+1:]:
                data1 = self.orbit_data[id1]
                data2 = self.orbit_data[id2]
                
                if data1.average_period <= 0 or data2.average_period <= 0:
                    continue
                
                # Calculate ratio (longer period / shorter)
                if data1.average_period > data2.average_period:
                    ratio = data1.average_period / data2.average_period
                    outer, inner = data1, data2
                else:
                    ratio = data2.average_period / data1.average_period
                    outer, inner = data2, data1
                
                # Find nearest resonance
                nearest, deviation = self.find_nearest_resonance(ratio)
                
                # Calculate drift rate from period standard deviations
                combined_std = math.sqrt(outer.period_std**2 + inner.period_std**2) if (outer.period_std and inner.period_std) else 0
                drift_rate = combined_std / max(outer.average_period, 0.001)
                
                # Determine lock status
                # Criteria for "LOCKED":
                # - Deviation from integer ratio < 2%
                # - Period standard deviation < 3% of period
                # - At least 3 orbits completed by both bodies
                
                min_orbits = min(outer.completed_orbits, inner.completed_orbits)
                relative_deviation = deviation / ratio if ratio > 0 else 1
                
                if min_orbits >= 3:
                    if relative_deviation < 0.02 and drift_rate < 0.03:
                        status = "LOCKED"
                        confidence = 1.0 - (relative_deviation / 0.02)
                        is_locked = True
                    elif relative_deviation < 0.05 and drift_rate < 0.05:
                        status = "TRANSITIONAL"
                        confidence = 0.5 - (relative_deviation / 0.1)
                        is_locked = False
                    else:
                        status = "NOT LOCKED"
                        confidence = 0.0
                        is_locked = False
                else:
                    status = "MEASURING"
                    confidence = 0.0
                    is_locked = False
                
                statuses.append(ResonanceStatus(
                    body1_id=outer.body_id,
                    body1_name=outer.body_name,
                    body2_id=inner.body_id,
                    body2_name=inner.body_name,
                    period_ratio=ratio,
                    nearest_resonance=nearest,
                    resonance_deviation=deviation,
                    is_locked=is_locked,
                    confidence=max(0, min(1, confidence)),
                    drift_rate=drift_rate,
                    status=status
                ))
        
        return statuses
    
    def get_conjunction_patterns(self) -> Dict:
        """Analyze conjunction patterns to identify resonance."""
        if len(self.conjunctions) < 3:
            return {"patterns": [], "message": "Need more conjunctions for pattern analysis"}
        
        patterns = []
        
        # Group conjunctions by body pairs
        pairs = {}
        for conj in self.conjunctions:
            key = (conj.body1_id, conj.body2_id)
            if key not in pairs:
                pairs[key] = []
            pairs[key].append(conj)
        
        for (b1, b2), conj_list in pairs.items():
            if len(conj_list) >= 2:
                # Calculate intervals between conjunctions
                intervals = []
                angles = []
                for i in range(1, len(conj_list)):
                    intervals.append(conj_list[i].time - conj_list[i-1].time)
                    angles.append(conj_list[i].angle)
                
                if intervals:
                    avg_interval = sum(intervals) / len(intervals)
                    patterns.append({
                        'body1': conj_list[0].body1_name,
                        'body2': conj_list[0].body2_name,
                        'conjunction_count': len(conj_list),
                        'average_interval': avg_interval,
                        'last_conjunction_time': conj_list[-1].time,
                        'last_angle_deg': math.degrees(conj_list[-1].angle)
                    })
        
        return {"patterns": patterns}
    
    def export_csv(self) -> str:
        """Export collected data as CSV string."""
        if not self.data_records:
            return "No data collected yet"
        
        output = io.StringIO()
        
        # Get all field names
        all_fields = set()
        for record in self.data_records:
            all_fields.update(record.keys())
        
        fields = ['time'] + sorted([f for f in all_fields if f != 'time'])
        
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(self.data_records)
        
        return output.getvalue()
    
    def export_analysis_csv(self) -> str:
        """Export resonance analysis as CSV."""
        output = io.StringIO()
        
        # Orbital data section
        output.write("# ORBITAL PERIOD DATA\n")
        output.write("Body,Completed Orbits,Average Period,Period Std Dev\n")
        for data in self.orbit_data.values():
            output.write(f"{data.body_name},{data.completed_orbits},{data.average_period:.6f},{data.period_std:.6f}\n")
        
        output.write("\n# PERIOD RATIOS\n")
        output.write("Body 1,Body 2,Ratio,Period 1,Period 2\n")
        for ratio in self.get_period_ratios():
            output.write(f"{ratio['body1']},{ratio['body2']},{ratio['ratio']:.6f},{ratio['period1']:.6f},{ratio['period2']:.6f}\n")
        
        output.write("\n# RESONANCE STATUS\n")
        output.write("Body 1,Body 2,Ratio,Nearest Resonance,Deviation,Status,Confidence,Drift Rate\n")
        for status in self.analyze_resonance_lock():
            output.write(f"{status.body1_name},{status.body2_name},{status.period_ratio:.6f},{status.nearest_resonance},{status.resonance_deviation:.6f},{status.status},{status.confidence:.3f},{status.drift_rate:.6f}\n")
        
        output.write("\n# CONJUNCTIONS\n")
        output.write("Time,Body 1,Body 2,Angle (deg),Separation (deg)\n")
        for conj in self.conjunctions:
            output.write(f"{conj.time:.4f},{conj.body1_name},{conj.body2_name},{math.degrees(conj.angle):.2f},{math.degrees(conj.angular_separation):.4f}\n")
        
        return output.getvalue()
    
    def export_spreadsheet_text(self) -> str:
        """
        Export data as tab-separated text optimized for pasting into spreadsheets.
        Uses tabs as delimiters for easy paste into Excel, Google Sheets, etc.
        """
        output = io.StringIO()
        tab = "\t"
        
        # Header with simulation info
        output.write(f"ORBITAL RESONANCE ANALYSIS{tab}Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        output.write("\n")
        
        # Section 1: Orbital Period Data
        output.write("=== ORBITAL PERIOD DATA ===\n")
        output.write(f"Body{tab}Completed Orbits{tab}Avg Period (yr){tab}Std Dev{tab}Last 3 Periods\n")
        for data in self.orbit_data.values():
            last_periods = tab.join([f"{p:.4f}" for p in data.periods[-3:]]) if data.periods else "N/A"
            output.write(f"{data.body_name}{tab}{data.completed_orbits}{tab}{data.average_period:.6f}{tab}{data.period_std:.6f}{tab}{last_periods}\n")
        output.write("\n")
        
        # Section 2: Period Ratios
        output.write("=== PERIOD RATIOS ===\n")
        output.write(f"Body 1{tab}Body 2{tab}Ratio{tab}Period 1 (yr){tab}Period 2 (yr){tab}Nearest Integer Ratio\n")
        for ratio in self.get_period_ratios():
            # Find nearest simple ratio
            r = ratio['ratio']
            simple_ratios = [(1,2), (2,1), (1,3), (3,1), (2,3), (3,2), (1,4), (4,1), (3,4), (4,3)]
            nearest = min(simple_ratios, key=lambda x: abs(r - x[0]/x[1]))
            output.write(f"{ratio['body1']}{tab}{ratio['body2']}{tab}{ratio['ratio']:.6f}{tab}{ratio['period1']:.6f}{tab}{ratio['period2']:.6f}{tab}{nearest[0]}:{nearest[1]}\n")
        output.write("\n")
        
        # Section 3: Resonance Lock Status
        output.write("=== RESONANCE LOCK STATUS ===\n")
        output.write(f"Body 1{tab}Body 2{tab}Period Ratio{tab}Target Resonance{tab}Deviation %{tab}Status{tab}Confidence %{tab}Drift Rate{tab}Locked?\n")
        for status in self.analyze_resonance_lock():
            locked_text = "YES" if status.is_locked else "NO"
            output.write(f"{status.body1_name}{tab}{status.body2_name}{tab}{status.period_ratio:.6f}{tab}{status.nearest_resonance}{tab}{status.resonance_deviation*100:.2f}%{tab}{status.status}{tab}{status.confidence*100:.1f}%{tab}{status.drift_rate:.6f}{tab}{locked_text}\n")
        output.write("\n")
        
        # Section 4: Recent Conjunctions
        output.write("=== RECENT CONJUNCTIONS ===\n")
        output.write(f"Time (yr){tab}Body 1{tab}Body 2{tab}Angle (deg){tab}Separation (deg)\n")
        for conj in self.conjunctions[-30:]:  # Last 30 conjunctions
            output.write(f"{conj.time:.4f}{tab}{conj.body1_name}{tab}{conj.body2_name}{tab}{math.degrees(conj.angle):.2f}{tab}{math.degrees(conj.angular_separation):.4f}\n")
        output.write("\n")
        
        # Section 5: Conjunction Patterns
        patterns = self.get_conjunction_patterns()
        if patterns:
            output.write("=== CONJUNCTION PATTERNS ===\n")
            output.write(f"Body Pair{tab}Avg Interval (yr){tab}Regularity %{tab}Count\n")
            for pair, data in patterns.items():
                output.write(f"{pair}{tab}{data['average_interval']:.4f}{tab}{data['regularity']*100:.1f}%{tab}{data['count']}\n")
        
        return output.getvalue()
    
    def get_analysis_summary(self) -> Dict:
        """Get complete analysis summary for API response."""
        return {
            'orbital_data': [
                {
                    'body_id': data.body_id,
                    'body_name': data.body_name,
                    'completed_orbits': data.completed_orbits,
                    'average_period': data.average_period,
                    'period_std': data.period_std,
                    'periods': data.periods[-5:]  # Last 5 periods
                }
                for data in self.orbit_data.values()
            ],
            'period_ratios': self.get_period_ratios(),
            'resonance_status': [
                {
                    'body1': s.body1_name,
                    'body2': s.body2_name,
                    'ratio': s.period_ratio,
                    'nearest': s.nearest_resonance,
                    'deviation': s.resonance_deviation,
                    'status': s.status,
                    'confidence': s.confidence,
                    'drift_rate': s.drift_rate,
                    'is_locked': s.is_locked
                }
                for s in self.analyze_resonance_lock()
            ],
            'conjunctions': [
                {
                    'time': c.time,
                    'body1': c.body1_name,
                    'body2': c.body2_name,
                    'angle_deg': math.degrees(c.angle),
                    'separation_deg': math.degrees(c.angular_separation)
                }
                for c in self.conjunctions[-20:]  # Last 20 conjunctions
            ],
            'conjunction_patterns': self.get_conjunction_patterns(),
            'data_points_collected': len(self.data_records)
        }


class SimulationEngine:
    """
    N-body gravitational simulation using Velocity Verlet integration.
    """
    
    def __init__(self):
        self.bodies: List[CelestialBody] = []
        self.time: float = 0.0
        self.dt: float = 0.002
        self.is_running: bool = False
        self.is_paused: bool = False
        self.accelerations: List[List[float]] = []
        self.initial_conditions: List[Dict] = []
        self.total_energy: float = 0.0
        self.analyzer: ResonanceAnalyzer = ResonanceAnalyzer()
    
    def add_body(self, body_data: Dict[str, Any]) -> CelestialBody:
        """Add a body to the simulation."""
        body = CelestialBody(
            id=body_data.get('id', f'body_{len(self.bodies)}'),
            name=body_data.get('name', f'Body {len(self.bodies)}'),
            mass=body_data.get('mass', 0.0001),
            position=list(body_data.get('position', [0.0, 0.0])),
            velocity=list(body_data.get('velocity', [0.0, 0.0])),
            color=body_data.get('color', '#FFFFFF'),
            radius=body_data.get('radius', 0.03)
        )
        self.bodies.append(body)
        self.accelerations.append([0.0, 0.0])
        self._compute_accelerations()
        return body
    
    def clear_bodies(self):
        """Clear all bodies from the simulation."""
        self.bodies = []
        self.accelerations = []
        self.time = 0.0
        self.is_running = False
        self.is_paused = False
        self.initial_conditions = []
        self.analyzer.reset()
    
    def store_initial_conditions(self):
        """Store initial conditions for reset."""
        self.initial_conditions = [
            {
                'position': body.position.copy(),
                'velocity': body.velocity.copy()
            }
            for body in self.bodies
        ]
    
    def reset(self):
        """Reset simulation to initial conditions."""
        self.time = 0.0
        self.is_running = False
        self.is_paused = False
        
        for i, body in enumerate(self.bodies):
            if i < len(self.initial_conditions):
                body.position = self.initial_conditions[i]['position'].copy()
                body.velocity = self.initial_conditions[i]['velocity'].copy()
            body.trail = []
        
        self._compute_accelerations()
        self.analyzer.reset()
        
        # Re-initialize tracking for all bodies
        for body in self.bodies:
            self.analyzer.initialize_body(body.id, body.name)
    
    def start(self):
        """Start the simulation."""
        if not self.initial_conditions:
            self.store_initial_conditions()
        self.is_running = True
        self.is_paused = False
    
    def stop(self):
        """Stop the simulation."""
        self.is_running = False
        self.is_paused = False
    
    def pause(self):
        """Toggle pause state."""
        if self.is_running:
            self.is_paused = not self.is_paused
    
    def set_speed(self, dt: float):
        """Set simulation time step."""
        self.dt = max(0.0001, min(0.02, dt))
    
    def _compute_accelerations(self):
        """Compute gravitational accelerations for all bodies."""
        n = len(self.bodies)
        new_accelerations = [[0.0, 0.0] for _ in range(n)]
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    # Vector from body i to body j
                    dx = self.bodies[j].position[0] - self.bodies[i].position[0]
                    dy = self.bodies[j].position[1] - self.bodies[i].position[1]
                    r_mag = math.sqrt(dx*dx + dy*dy)
                    
                    # Softening to prevent singularities
                    softening = 0.001
                    r_soft = math.sqrt(r_mag*r_mag + softening*softening)
                    
                    # Gravitational acceleration
                    a_mag = G * self.bodies[j].mass / (r_soft * r_soft)
                    new_accelerations[i][0] += a_mag * dx / r_mag
                    new_accelerations[i][1] += a_mag * dy / r_mag
        
        self.accelerations = new_accelerations
    
    def step(self, num_steps: int = 1):
        """Advance simulation by specified number of steps."""
        if not self.is_running or self.is_paused:
            return
        
        for _ in range(num_steps):
            old_accelerations = [a.copy() for a in self.accelerations]
            
            # Update positions: x(t+dt) = x(t) + v(t)*dt + 0.5*a(t)*dt²
            for i, body in enumerate(self.bodies):
                body.position[0] += body.velocity[0] * self.dt + 0.5 * old_accelerations[i][0] * self.dt * self.dt
                body.position[1] += body.velocity[1] * self.dt + 0.5 * old_accelerations[i][1] * self.dt * self.dt
                body.add_trail_point()
            
            # Compute new accelerations
            self._compute_accelerations()
            
            # Update velocities: v(t+dt) = v(t) + 0.5*(a(t) + a(t+dt))*dt
            for i, body in enumerate(self.bodies):
                body.velocity[0] += 0.5 * (old_accelerations[i][0] + self.accelerations[i][0]) * self.dt
                body.velocity[1] += 0.5 * (old_accelerations[i][1] + self.accelerations[i][1]) * self.dt
            
            self.time += self.dt
        
        self._compute_total_energy()
        
        # Update resonance analysis (assume first body is central)
        if len(self.bodies) > 1:
            self.analyzer.update(self.time, self.bodies, self.bodies[0])
    
    def _compute_total_energy(self):
        """Compute total mechanical energy."""
        kinetic = 0.0
        potential = 0.0
        
        for i, body in enumerate(self.bodies):
            # Kinetic energy
            v_sq = body.velocity[0]**2 + body.velocity[1]**2
            kinetic += 0.5 * body.mass * v_sq
            
            # Potential energy
            for j in range(i + 1, len(self.bodies)):
                dx = body.position[0] - self.bodies[j].position[0]
                dy = body.position[1] - self.bodies[j].position[1]
                r = math.sqrt(dx*dx + dy*dy)
                if r > 0.001:
                    potential -= G * body.mass * self.bodies[j].mass / r
        
        self.total_energy = kinetic + potential
    
    def detect_resonances(self) -> List[Dict]:
        """Detect orbital resonances between bodies using measured periods."""
        # Use analyzer's measured data if available
        analysis = self.analyzer.analyze_resonance_lock()
        
        resonances = []
        for status in analysis:
            if status.status in ["LOCKED", "TRANSITIONAL"]:
                resonances.append({
                    'body1': status.body1_name,
                    'body2': status.body2_name,
                    'ratio': status.nearest_resonance,
                    'measured_ratio': round(status.period_ratio, 4),
                    'status': status.status,
                    'confidence': round(status.confidence, 2)
                })
        
        # Fallback to Kepler-based detection if no measured data yet
        if not resonances and len(self.bodies) >= 2:
            central = self.bodies[0]
            orbiting = self.bodies[1:]
            
            periods = []
            for body in orbiting:
                dx = body.position[0] - central.position[0]
                dy = body.position[1] - central.position[1]
                r = math.sqrt(dx*dx + dy*dy)
                if r > 0 and central.mass > 0:
                    period = 2 * math.pi * math.sqrt(r**3 / (G * central.mass))
                    periods.append((body.name, period))
            
            test_ratios = [(1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2), (1, 4), (4, 1)]
            
            for i in range(len(periods)):
                for j in range(i + 1, len(periods)):
                    if periods[i][1] > 0 and periods[j][1] > 0:
                        ratio = periods[i][1] / periods[j][1]
                        for n, m in test_ratios:
                            target = n / m
                            if abs(ratio - target) < 0.1:
                                resonances.append({
                                    'body1': periods[i][0],
                                    'body2': periods[j][0],
                                    'ratio': f"{n}:{m}",
                                    'status': 'THEORETICAL'
                                })
                                break
        
        return resonances
    
    def get_analysis(self) -> Dict[str, Any]:
        """Get comprehensive resonance analysis."""
        return self.analyzer.get_analysis_summary()
    
    def export_data_csv(self) -> str:
        """Export simulation data as CSV."""
        return self.analyzer.export_csv()
    
    def export_analysis_csv(self) -> str:
        """Export analysis results as CSV."""
        return self.analyzer.export_analysis_csv()
    
    def export_spreadsheet_text(self) -> str:
        """Export data as tab-separated text for spreadsheet pasting."""
        return self.analyzer.export_spreadsheet_text()
    
    def get_state(self) -> Dict[str, Any]:
        """Get current simulation state for API response."""
        analysis_summary = self.analyzer.get_analysis_summary()
        
        return {
            'time': self.time,
            'dt': self.dt,
            'is_running': self.is_running,
            'is_paused': self.is_paused,
            'total_energy': self.total_energy,
            'bodies': [body.to_dict() for body in self.bodies],
            'resonances': self.detect_resonances(),
            'analysis': analysis_summary
        }


# Preset systems
def create_jupiter_moons() -> List[Dict]:
    """Create Jupiter's Galilean moons in 1:2:4 resonance."""
    jupiter_mass = 1.0
    
    io_dist = 0.6
    io_vel = math.sqrt(G * jupiter_mass / io_dist)
    
    europa_dist = io_dist * (2.0)**(2/3)
    europa_vel = math.sqrt(G * jupiter_mass / europa_dist)
    
    ganymede_dist = europa_dist * (2.0)**(2/3)
    ganymede_vel = math.sqrt(G * jupiter_mass / ganymede_dist)
    
    return [
        {'id': 'jupiter', 'name': 'Jupiter', 'mass': 1.0, 'position': [0, 0], 'velocity': [0, 0], 'color': '#ff9944', 'radius': 0.12},
        {'id': 'io', 'name': 'Io', 'mass': 0.00001, 'position': [io_dist, 0], 'velocity': [0, io_vel], 'color': '#ffff44', 'radius': 0.03},
        {'id': 'europa', 'name': 'Europa', 'mass': 0.00001, 'position': [europa_dist, 0], 'velocity': [0, europa_vel], 'color': '#aaddff', 'radius': 0.025},
        {'id': 'ganymede', 'name': 'Ganymede', 'mass': 0.00001, 'position': [ganymede_dist, 0], 'velocity': [0, ganymede_vel], 'color': '#888888', 'radius': 0.035},
    ]


def create_inner_solar_system() -> List[Dict]:
    """Create inner solar system."""
    sun_mass = 1.0
    
    bodies = [
        {'id': 'sun', 'name': 'Sun', 'mass': 1.0, 'position': [0, 0], 'velocity': [0, 0], 'color': '#ffdd44', 'radius': 0.1},
    ]
    
    planets = [
        ('mercury', 'Mercury', 0.39, '#aaaaaa', 0.02),
        ('venus', 'Venus', 0.72, '#ffcc88', 0.025),
        ('earth', 'Earth', 1.0, '#4488ff', 0.025),
        ('mars', 'Mars', 1.52, '#ff6644', 0.02),
    ]
    
    for pid, name, dist, color, radius in planets:
        vel = math.sqrt(G * sun_mass / dist)
        bodies.append({
            'id': pid, 'name': name, 'mass': 0.00001,
            'position': [dist, 0], 'velocity': [0, vel],
            'color': color, 'radius': radius
        })
    
    return bodies


def create_resonant_pair() -> List[Dict]:
    """Create simple 2:1 resonant pair."""
    star_mass = 1.0
    
    inner_dist = 0.8
    inner_vel = math.sqrt(G * star_mass / inner_dist)
    
    outer_dist = inner_dist * (2.0)**(2/3)
    outer_vel = math.sqrt(G * star_mass / outer_dist)
    
    return [
        {'id': 'star', 'name': 'Star', 'mass': 1.0, 'position': [0, 0], 'velocity': [0, 0], 'color': '#ffdd44', 'radius': 0.1},
        {'id': 'inner', 'name': 'Inner', 'mass': 0.0001, 'position': [inner_dist, 0], 'velocity': [0, inner_vel], 'color': '#44ffaa', 'radius': 0.04},
        {'id': 'outer', 'name': 'Outer', 'mass': 0.0001, 'position': [outer_dist, 0], 'velocity': [0, outer_vel], 'color': '#ff44aa', 'radius': 0.04},
    ]


def create_trappist_system() -> List[Dict]:
    """Create TRAPPIST-1 inspired system."""
    star_mass = 0.09
    
    bodies = [
        {'id': 'trappist', 'name': 'TRAPPIST-1', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 'color': '#ff6644', 'radius': 0.08},
    ]
    
    colors = ['#ff8866', '#ffaa44', '#88ff44', '#44ffaa', '#44aaff', '#8844ff']
    names = ['b', 'c', 'd', 'e', 'f', 'g']
    base_dist = 0.3
    
    for i, (name, color) in enumerate(zip(names, colors)):
        dist = base_dist * (1.5)**(i * 0.6)
        vel = math.sqrt(G * star_mass / dist)
        bodies.append({
            'id': f'planet_{name}', 'name': name, 'mass': 0.00001,
            'position': [dist, 0], 'velocity': [0, vel],
            'color': color, 'radius': 0.025
        })
    
    return bodies


# =============================================================================
# UNSTABLE / COLLISION PRESETS
# =============================================================================

def create_crossing_orbits() -> List[Dict]:
    """
    Two planets with crossing (intersecting) orbital paths.
    High eccentricity orbits that will eventually lead to close encounters.
    """
    star_mass = 1.0
    
    # Inner planet: circular orbit at 0.8 AU
    inner_dist = 0.8
    inner_vel = math.sqrt(G * star_mass / inner_dist)
    
    # Outer planet: eccentric orbit that crosses inner orbit
    # Start at aphelion (1.2 AU) with reduced velocity for eccentric orbit
    outer_dist = 1.2
    # Velocity reduced by 15% to create eccentric orbit with perihelion inside inner orbit
    outer_vel = math.sqrt(G * star_mass / outer_dist) * 0.85
    
    return [
        {'id': 'star', 'name': 'Star', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
        {'id': 'inner', 'name': 'Inner Planet', 'mass': 0.001, 'position': [inner_dist, 0], 
         'velocity': [0, inner_vel], 'color': '#44ff88', 'radius': 0.04},
        {'id': 'outer', 'name': 'Crossing Planet', 'mass': 0.001, 'position': [outer_dist, 0], 
         'velocity': [0, outer_vel], 'color': '#ff4488', 'radius': 0.04},
    ]


def create_near_resonance_drift() -> List[Dict]:
    """
    System slightly off from 2:1 resonance that will drift over time.
    Demonstrates resonance failure / inability to lock.
    """
    star_mass = 1.0
    
    inner_dist = 0.8
    inner_vel = math.sqrt(G * star_mass / inner_dist)
    
    # For exact 2:1 resonance: outer_dist = inner_dist * 2^(2/3) ≈ 1.27
    # We deliberately set it 8% off to cause drift
    outer_dist = inner_dist * (2.0)**(2/3) * 1.08  # ~1.37 AU instead of 1.27
    outer_vel = math.sqrt(G * star_mass / outer_dist)
    
    return [
        {'id': 'star', 'name': 'Star', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
        {'id': 'inner', 'name': 'Inner', 'mass': 0.0001, 'position': [inner_dist, 0], 
         'velocity': [0, inner_vel], 'color': '#88ff44', 'radius': 0.035},
        {'id': 'outer', 'name': 'Drifter', 'mass': 0.0001, 'position': [outer_dist, 0], 
         'velocity': [0, outer_vel], 'color': '#ff8844', 'radius': 0.035},
    ]


def create_chaotic_three_body() -> List[Dict]:
    """
    Classic chaotic three-body problem setup.
    Three comparable masses in an unstable configuration.
    """
    # Three roughly equal mass bodies - inherently chaotic
    mass = 0.3
    
    # Triangular configuration with slight asymmetry
    return [
        {'id': 'body_a', 'name': 'Alpha', 'mass': mass, 'position': [0, 0], 
         'velocity': [0.1, 0.2], 'color': '#ff6644', 'radius': 0.06},
        {'id': 'body_b', 'name': 'Beta', 'mass': mass * 0.95, 'position': [1.0, 0], 
         'velocity': [-0.2, 0.3], 'color': '#44ff66', 'radius': 0.06},
        {'id': 'body_c', 'name': 'Gamma', 'mass': mass * 1.05, 'position': [0.5, 0.866], 
         'velocity': [0.1, -0.5], 'color': '#4466ff', 'radius': 0.06},
    ]


def create_collision_course() -> List[Dict]:
    """
    Two planets on trajectories that will lead to very close approach.
    One planet has a velocity perturbation causing it to spiral inward.
    """
    star_mass = 1.0
    
    inner_dist = 0.6
    inner_vel = math.sqrt(G * star_mass / inner_dist)
    
    # Outer planet with velocity angled slightly inward
    outer_dist = 1.0
    outer_circular_vel = math.sqrt(G * star_mass / outer_dist)
    # Velocity reduced and angled to cause inward spiral
    outer_vel_x = -0.15  # Inward component
    outer_vel_y = outer_circular_vel * 0.92  # Reduced tangential
    
    return [
        {'id': 'star', 'name': 'Star', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
        {'id': 'stable', 'name': 'Stable', 'mass': 0.0005, 'position': [inner_dist, 0], 
         'velocity': [0, inner_vel], 'color': '#44ddff', 'radius': 0.035},
        {'id': 'inbound', 'name': 'Inbound', 'mass': 0.0005, 'position': [outer_dist, 0], 
         'velocity': [outer_vel_x, outer_vel_y], 'color': '#ff4444', 'radius': 0.035},
    ]


def create_unstable_packed() -> List[Dict]:
    """
    Too many planets packed too closely - gravitational interactions
    will destabilize the system over time.
    """
    star_mass = 1.0
    
    bodies = [
        {'id': 'star', 'name': 'Star', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
    ]
    
    # 5 planets packed between 0.5 and 1.0 AU (too close for stability)
    colors = ['#ff4444', '#ff8844', '#ffcc44', '#88ff44', '#44ffcc']
    names = ['Red', 'Orange', 'Yellow', 'Green', 'Cyan']
    
    for i, (name, color) in enumerate(zip(names, colors)):
        dist = 0.5 + i * 0.12  # Only 0.12 AU spacing (unstable)
        vel = math.sqrt(G * star_mass / dist)
        # Add slight velocity perturbations
        vel_perturb = 1.0 + (i % 2) * 0.02 - 0.01
        bodies.append({
            'id': f'planet_{i}', 'name': name, 'mass': 0.0003,
            'position': [dist, 0], 'velocity': [0, vel * vel_perturb],
            'color': color, 'radius': 0.03
        })
    
    return bodies


def create_retrograde_intruder() -> List[Dict]:
    """
    A stable system invaded by a retrograde (backwards-orbiting) body.
    Will cause significant perturbations and potential ejection.
    """
    star_mass = 1.0
    
    inner_dist = 0.7
    inner_vel = math.sqrt(G * star_mass / inner_dist)
    
    outer_dist = 1.1
    outer_vel = math.sqrt(G * star_mass / outer_dist)
    
    # Retrograde intruder between them
    retro_dist = 0.9
    retro_vel = math.sqrt(G * star_mass / retro_dist)
    
    return [
        {'id': 'star', 'name': 'Star', 'mass': star_mass, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
        {'id': 'inner', 'name': 'Inner', 'mass': 0.0002, 'position': [inner_dist, 0], 
         'velocity': [0, inner_vel], 'color': '#44aaff', 'radius': 0.03},
        {'id': 'retro', 'name': 'Retrograde', 'mass': 0.0005, 'position': [0, retro_dist], 
         'velocity': [retro_vel, 0], 'color': '#ff44ff', 'radius': 0.04},  # Orbiting backwards!
        {'id': 'outer', 'name': 'Outer', 'mass': 0.0002, 'position': [outer_dist, 0], 
         'velocity': [0, outer_vel], 'color': '#44ffaa', 'radius': 0.03},
    ]


def calculate_circular_velocity(central_mass: float, distance: float) -> float:
    """Calculate velocity for circular orbit."""
    return math.sqrt(G * central_mass / distance)


def create_custom_blank() -> List[Dict]:
    """Create a blank canvas with just a central star."""
    return [
        {'id': 'star', 'name': 'Star', 'mass': 1.0, 'position': [0, 0], 'velocity': [0, 0], 
         'color': '#ffdd44', 'radius': 0.1},
    ]


PRESETS = {
    # Custom / blank
    'custom': create_custom_blank,
    # Stable resonance presets
    'jupiter_moons': create_jupiter_moons,
    'solar_system': create_inner_solar_system,
    'resonant_pair': create_resonant_pair,
    'trappist': create_trappist_system,
    # Unstable/collision presets
    'crossing_orbits': create_crossing_orbits,
    'resonance_drift': create_near_resonance_drift,
    'chaotic_3body': create_chaotic_three_body,
    'collision_course': create_collision_course,
    'unstable_packed': create_unstable_packed,
    'retrograde_intruder': create_retrograde_intruder,
}


# =============================================================================
# SIMULATION HISTORY SYSTEM
# =============================================================================

import json
import os
from datetime import datetime
import uuid

HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'simulation_history.json')


@dataclass
class SavedSimulation:
    """Represents a saved simulation state."""
    id: str
    name: str
    description: str
    created_at: str
    bodies: List[Dict[str, Any]]
    dt: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at,
            'bodies': self.bodies,
            'dt': self.dt,
            'body_count': len(self.bodies)
        }


class SimulationHistory:
    """Manages saved simulation history."""
    
    def __init__(self):
        self.history: List[SavedSimulation] = []
        self._load_history()
    
    def _load_history(self):
        """Load history from file."""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, 'r') as f:
                    data = json.load(f)
                    self.history = [
                        SavedSimulation(
                            id=item['id'],
                            name=item['name'],
                            description=item.get('description', ''),
                            created_at=item['created_at'],
                            bodies=item['bodies'],
                            dt=item.get('dt', 0.002)
                        )
                        for item in data
                    ]
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Error loading history: {e}")
                self.history = []
    
    def _save_history(self):
        """Save history to file."""
        try:
            with open(HISTORY_FILE, 'w') as f:
                json.dump([sim.to_dict() for sim in self.history], f, indent=2)
        except IOError as e:
            print(f"Error saving history: {e}")
    
    def save_simulation(self, name: str, description: str, bodies: List[Dict], dt: float) -> SavedSimulation:
        """Save current simulation to history."""
        sim = SavedSimulation(
            id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            created_at=datetime.now().isoformat(),
            bodies=bodies,
            dt=dt
        )
        self.history.insert(0, sim)  # Add to beginning (most recent first)
        
        # Keep only last 50 simulations
        if len(self.history) > 50:
            self.history = self.history[:50]
        
        self._save_history()
        return sim
    
    def get_simulation(self, sim_id: str):
        """Get a saved simulation by ID."""
        for sim in self.history:
            if sim.id == sim_id:
                return sim
        return None
    
    def delete_simulation(self, sim_id: str) -> bool:
        """Delete a saved simulation."""
        for i, sim in enumerate(self.history):
            if sim.id == sim_id:
                self.history.pop(i)
                self._save_history()
                return True
        return False
    
    def rename_simulation(self, sim_id: str, new_name: str, new_description: str = None) -> bool:
        """Rename a saved simulation."""
        for sim in self.history:
            if sim.id == sim_id:
                sim.name = new_name
                if new_description is not None:
                    sim.description = new_description
                self._save_history()
                return True
        return False
    
    def get_history(self) -> List[Dict[str, Any]]:
        """Get all saved simulations (metadata only, no bodies data)."""
        return [
            {
                'id': sim.id,
                'name': sim.name,
                'description': sim.description,
                'created_at': sim.created_at,
                'body_count': len(sim.bodies),
                'dt': sim.dt
            }
            for sim in self.history
        ]
    
    def clear_history(self):
        """Clear all history."""
        self.history = []
        self._save_history()

