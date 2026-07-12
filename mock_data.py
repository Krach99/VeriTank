"""
mock_data.py
============
Provides all simulated / mock data for the CIP Monitoring Dashboard.

Data structures use plain Python dicts / lists so they can be serialised
to JSON at any point.  The module is intentionally free of Streamlit /
Plotly imports so it can be tested in isolation.
"""

import random
import math
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Process Step Definitions
# ---------------------------------------------------------------------------

STEPS = [
    {"id": "start",       "label": "Start",          "icon": "▷"},
    {"id": "reinigung",   "label": "Cleaning",        "icon": "↻"},
    {"id": "scan",        "label": "UV Scan",         "icon": "◎"},
    {"id": "flecken",     "label": "Residues",        "icon": "◈"},
    {"id": "leer_sauber", "label": "Empty / Clean",   "icon": "✓"},
]

STEP_IDS   = [s["id"] for s in STEPS]
STEP_INDEX = {s["id"]: i for i, s in enumerate(STEPS)}

# ---------------------------------------------------------------------------
# Tank geometry constants
# ---------------------------------------------------------------------------

TANK_LENGTH_M   = 4.0   # metres along the horizontal axis
TANK_RADIUS_M   = 0.8   # metres (determines perimeter circumference)
ANGLE_MIN       = 0     # degrees
ANGLE_MAX       = 360   # degrees

# ---------------------------------------------------------------------------
# Resource consumption per action (litres)
# ---------------------------------------------------------------------------

WATER_PER_RINSE        = 120   # pre-rinse or cleaning rinse (litres)
ELECTRICITY_PER_RINSE  = 2.4   # kWh per rinse/scan cycle
CLEANER_PER_RINSE      = 0.8   # litres of cleaning agent per rinse

# ---------------------------------------------------------------------------
# Residue generation helpers
# ---------------------------------------------------------------------------

def _initial_residue_count(loop: int) -> int:
    """
    Number of residue spots present at the start of a cleaning loop.
    Decreases exponentially with each loop to simulate progressive cleaning.

    loop 0  → ~35 spots
    loop 1  → ~20 spots
    loop 2  → ~10 spots
    loop 3  → ~4  spots
    loop 4  → 0   spots  (tank is clean)
    """
    base = 35
    return max(0, int(base * math.exp(-0.5 * loop)))


def generate_residue_spots(loop: int, seed: Optional[int] = None) -> List[Dict]:
    """
    Return a list of residue spot dicts for the given cleaning loop index.

    Each spot dict:
        x        – position along tank length (0 … TANK_LENGTH_M)
        angle    – perimeter angle in degrees  (0 … 360)
        intensity – normalised contamination level (0.0 … 1.0)
        id       – unique string identifier
    """
    rng = random.Random(seed if seed is not None else loop * 42)
    count = _initial_residue_count(loop)
    spots = []
    for i in range(count):
        # Bias spots slightly towards the bottom of the tank (angles 150–210°)
        # and towards end-caps to simulate realistic dairy-tank soiling
        if rng.random() < 0.4:
            angle = rng.gauss(180, 30) % 360          # bottom bias
        else:
            angle = rng.uniform(ANGLE_MIN, ANGLE_MAX)

        if rng.random() < 0.3:
            x = rng.gauss(0, 0.3)                     # left end-cap bias
            x = max(0.05, min(TANK_LENGTH_M - 0.05, x))
        elif rng.random() < 0.5:
            x = rng.gauss(TANK_LENGTH_M, 0.3)         # right end-cap bias
            x = max(0.05, min(TANK_LENGTH_M - 0.05, x))
        else:
            x = rng.uniform(0.1, TANK_LENGTH_M - 0.1)

        intensity = rng.uniform(0.2, 1.0)

        spots.append({
            "id":        f"S{loop:02d}-{i:03d}",
            "x":         round(x, 3),
            "angle":     round(angle % 360, 1),
            "intensity": round(intensity, 3),
        })
    return spots


def generate_historical_runs_data(num_runs: int = 50) -> List[Dict]:
    """
    Generate mock tabular data for past CIP runs.
    Returns a list of dicts: Run, Initial Spots, Total Loops, Water (L), Electricity (kWh), Cleaner (L)
    """
    rng = random.Random(42)
    history_data = []
    
    for run in range(1, num_runs + 1):
        # Base initial spots between 15 and 80
        initial_spots = rng.randint(15, 80)
        
        # Correlate loops to initial spots (more spots = more loops to clean)
        # 15-30 spots -> 2-3 loops, 31-50 -> 3-4 loops, 51-80 -> 4-6 loops
        if initial_spots <= 30:
            total_loops = rng.randint(2, 3)
        elif initial_spots <= 50:
            total_loops = rng.randint(3, 4)
        else:
            total_loops = rng.randint(4, 6)
            
        # Correlate consumption directly to loops
        # Pre-rinse + (total_loops * 1 rinse)
        total_rinses = 1 + total_loops
        
        water = total_rinses * WATER_PER_RINSE
        electricity = round(total_rinses * ELECTRICITY_PER_RINSE, 1)
        cleaner = round(total_rinses * CLEANER_PER_RINSE, 1)
        
        history_data.append({
            "Run": f"#{run:03d}",
            "Initial Spots": initial_spots,
            "Total Loops": total_loops,
            "Water (L)": water,
            "Electricity (kWh)": electricity,
            "Cleaner (L)": cleaner
        })
            
    return history_data


# ---------------------------------------------------------------------------
# Time estimation helpers
# ---------------------------------------------------------------------------

# Simulated time added to elapsed when a step is completed
STEP_SIMULATED_SECONDS = {
    "start":       0,
    "reinigung":  60,   # 1 minute per cleaning pass
    "scan":       30,   # 30 seconds per UV scan
    "flecken":     0,
    "leer_sauber": 0,
}

def estimate_remaining_seconds(current_step_id: str, loop: int, spots_left: int) -> int:
    """
    Simulated-time estimate: sum costs of upcoming steps + future loops.
    Each future cleaning loop costs reinigung(60) + scan(30) = 90 s.
    """
    # Costs of steps still ahead (not yet completed), excluding current
    base = 0
    found = False
    for s in STEPS:
        if s["id"] == current_step_id:
            found = True
            continue  # current step already in progress, don't double-count
        if found:
            base += STEP_SIMULATED_SECONDS.get(s["id"], 0)

    # Additional loops estimated from remaining spot count
    if spots_left > 0:
        loops_needed = math.ceil(math.log(max(spots_left, 1) / 1.5 + 1, 2))
        base += loops_needed * (STEP_SIMULATED_SECONDS["reinigung"] + STEP_SIMULATED_SECONDS["scan"])

    return max(0, base)


def fmt_duration(seconds: int) -> str:
    """Format seconds as mm:ss."""
    m, s = divmod(int(seconds), 60)
    if m >= 60:
        h, m = divmod(m, 60)
        return f"{h}h {m:02d}m {s:02d}s"
    return f"{m:02d}:{s:02d}"


# ---------------------------------------------------------------------------
# Initial session state factory
# ---------------------------------------------------------------------------

def initial_state() -> dict:
    """Return a fresh session-state dict for a new CIP run."""
    return {
        # Process state machine
        "step":              "start",          # current step id
        "loop":              0,                # cleaning loop counter
        "rinse_count":       0,                # number of rinse passes

        # Residue data
        "residue_spots":     [],               # list of spot dicts (populated in "flecken")

        # Time tracking
        "elapsed_seconds":   0,
        "step_start_offset": 0,

        # Resource usage
        "water_total_l":     0.0,
        "electricity_kwh":   0.0,
        "cleaner_l":         0.0,

        # Convenience flags
        "run_complete":      False,
    }
