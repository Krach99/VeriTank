"""
app.py
======
CIP Monitoring Dashboard
========================
Fully-interactive Streamlit prototype for a Cleaning-in-Place (CIP) process
with UV laser scanning.

Run:
    streamlit run app.py
"""

import time
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go

from mock_data import (
    STEPS, STEP_INDEX,
    WATER_PER_RINSE, ELECTRICITY_PER_RINSE, CLEANER_PER_RINSE,
    STEP_SIMULATED_SECONDS,
    generate_residue_spots,
    estimate_remaining_seconds, fmt_duration,
    initial_state,
    generate_historical_runs_data,
)
from plots import (
    fig_tank_idle,
    fig_tank_rinse,
    fig_tank_scan,
    fig_tank_spots,
    fig_resources,
)

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="VERITANK Monitoring Dashboard",
    page_icon="⚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# SESSION STATE INITIALISATION
# ============================================================

if "cip" not in st.session_state:
    st.session_state.cip = initial_state()

if "auto_run" not in st.session_state:
    st.session_state.auto_run = False

cip = st.session_state.cip

# ============================================================
# CUSTOM CSS  –  dark industrial theme
# ============================================================

st.markdown("""
<style>
/* ─── Global ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"]  {
    font-family: 'Inter', sans-serif !important;
    background-color: #000000 !important;
    color: #E6EDF3 !important;
}

/* Force all Streamlit containers black */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
.main .block-container {
    background-color: #000000 !important;
}

/* ─── Hide Streamlit chrome ──────────────────────────────── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.2rem !important; max-width: 1400px !important; }

/* ─── Dashboard header ───────────────────────────────────── */
.cip-header {
    background: linear-gradient(135deg, #161B22 0%, #0D1117 100%);
    border: 1px solid #21262D;
    border-radius: 12px;
    padding: 18px 28px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.cip-header h1 {
    font-size: 1.55rem;
    font-weight: 700;
    background: linear-gradient(90deg, #00C2FF, #39FF14);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}
.cip-header .subtitle {
    font-size: 0.78rem;
    color: #8B949E;
    margin-top: 2px;
}
.live-badge {
    background: #FF3B3B22;
    border: 1px solid #FF3B3B55;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 0.72rem;
    color: #FF3B3B;
    font-weight: 600;
    letter-spacing: 0.08em;
    margin-left: auto;
    animation: pulse-red 2s infinite;
}
@keyframes pulse-red {
    0%, 100% { opacity: 1; }
    50%       { opacity: 0.55; }
}

/* ─── Section labels ─────────────────────────────────────── */
.section-label {
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #8B949E;
    margin-bottom: 8px;
}

/* ─── Panel cards ────────────────────────────────────────── */
.panel {
    background: #161B22;
    border: 1px solid #21262D;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 14px;
}

/* ─── Process Stepper ────────────────────────────────────── */
.stepper-wrap { display: flex; flex-direction: column; gap: 0; height: 100%; justify-content: space-between; }
.step-item {
    display: flex;
    align-items: stretch;
    position: relative;
    flex: 1;
}
.step-line-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 46px;
    min-width: 46px;
}
.step-dot {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    border: 2px solid #21262D;
    background: #161B22;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.95rem;
    z-index: 1;
    transition: all 0.3s ease;
    flex-shrink: 0;
}
.step-dot.active {
    background: linear-gradient(135deg, #00C2FF22, #00C2FF44);
    border-color: #00C2FF;
    box-shadow: 0 0 12px #00C2FF88;
}
.step-dot.done {
    background: linear-gradient(135deg, #39FF1422, #39FF1444);
    border-color: #39FF14;
    box-shadow: 0 0 8px #39FF1466;
}
.step-dot.pending { opacity: 0.4; }
.step-connector {
    width: 2px;
    flex: 1;
    min-height: 16px;
    background: #21262D;
    margin: 2px 0;
}
.step-connector.done { background: linear-gradient(to bottom, #39FF14, #21262D); }
.step-text-col { padding: 4px 0 0 14px; }
.step-label {
    font-size: 1.05rem;
    font-weight: 600;
    color: #8B949E;
    line-height: 38px;
    transition: color 0.3s;
}
.step-label.active { color: #00C2FF; }
.step-label.done   { color: #39FF14; }
.step-sublabel {
    font-size: 0.82rem;
    color: #484F58;
    line-height: 1.3;
    margin-top: -14px;
}

/* ─── Status Cards ───────────────────────────────────────── */
.status-card-v5 {
    flex: 1;
    border-radius: 10px;
    padding: 14px 10px;
    text-align: center;
    border: 1px solid #21262D;
    background: #161B22;
    transition: all 0.35s ease;
}
.status-card-v5.active-dirty {
    border-color: #FF3B3B55;
    background: linear-gradient(135deg, #FF3B3B08, #FF3B3B15);
}
.status-card-v5.active-progress {
    border-color: #FFD70055;
    background: linear-gradient(135deg, #FFD70008, #FFD70015);
}
.status-card-v5.active-clean {
    border-color: #39FF1455;
    background: linear-gradient(135deg, #39FF1408, #39FF1415);
}
.status-card-v5 .sc-icon { font-size: 1.5rem; }
.status-card-v5 .sc-label {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 6px;
    color: #6E7681;
}
.status-card-v5.active-dirty    .sc-label { color: #FF3B3B; }
.status-card-v5.active-progress .sc-label { color: #FFD700; }
.status-card-v5.active-clean    .sc-label { color: #39FF14; }

/* ─── Meta Info Cards ────────────────────────────────────── */
.meta-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px; }
.meta-card {
    background: #0D1117;
    border: 1px solid #21262D;
    border-radius: 8px;
    padding: 12px 14px;
}
.meta-card .mc-label {
    font-size: 0.65rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #484F58;
    margin-bottom: 4px;
}
.meta-card .mc-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.25rem;
    font-weight: 500;
    color: #E6EDF3;
}

/* ─── Counter cards ──────────────────────────────────────── */
.counter-row { display: flex; gap: 10px; margin-bottom: 12px; }
.counter-card {
    flex: 1;
    background: #0D1117;
    border: 1px solid #21262D;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: center;
}
.counter-card .cc-label {
    font-size: 0.62rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #6E7681;
    margin-bottom: 4px;
}
.counter-card .cc-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.6rem;
    font-weight: 700;
    color: #00C2FF;
}

/* ─── Sidebar (Navbar) ───────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: #0D1117 !important;
    border-right: 1px solid #21262D !important;
    min-width: 190px !important;
    max-width: 220px !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.6rem;
    padding-left: 14px;
    padding-right: 14px;
}
.nav-logo {
    font-size: 0.95rem;
    font-weight: 700;
    background: linear-gradient(90deg, #00C2FF, #39FF14);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 4px;
    letter-spacing: 0.04em;
}
.nav-sub {
    font-size: 0.62rem;
    color: #484F58;
    margin-bottom: 20px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
.nav-divider {
    border: none;
    border-top: 1px solid #21262D;
    margin: 14px 0;
}

/* ─── Sidebar buttons ────────────────────────────────────── */
section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #00C2FF22, #00C2FF44);
    border: 1px solid #00C2FF88;
    color: #00C2FF;
    border-radius: 8px;
    font-family: 'Inter', sans-serif;
    font-weight: 600;
    font-size: 0.85rem;
    padding: 9px 0;
    width: 100%;
    transition: all 0.25s ease;
    letter-spacing: 0.04em;
    margin-bottom: 6px;
}
section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
    background: linear-gradient(135deg, #00C2FF44, #00C2FF66);
    box-shadow: 0 0 14px #00C2FF44;
    transform: translateY(-1px);
}
/* Restart – second sidebar button */
section[data-testid="stSidebar"] div[data-testid="stButton"] + div[data-testid="stButton"] > button {
    border-color: #39FF1488;
    color: #39FF14;
    background: linear-gradient(135deg, #39FF1411, #39FF1422);
}
section[data-testid="stSidebar"] div[data-testid="stButton"] + div[data-testid="stButton"] > button:hover {
    background: linear-gradient(135deg, #39FF1433, #39FF1444);
    box-shadow: 0 0 14px #39FF1433;
}
/* Auto-Run – third sidebar button */
section[data-testid="stSidebar"] div[data-testid="stButton"] + div[data-testid="stButton"] + div[data-testid="stButton"] > button {
    border-color: #FF8C0088;
    color: #FF8C00;
    background: linear-gradient(135deg, #FF8C0011, #FF8C0022);
}
section[data-testid="stSidebar"] div[data-testid="stButton"] + div[data-testid="stButton"] + div[data-testid="stButton"] > button:hover {
    background: linear-gradient(135deg, #FF8C0033, #FF8C0044);
    box-shadow: 0 0 14px #FF8C0033;
    transform: translateY(-1px);
}
div[data-testid="stButton"] > button:active { transform: translateY(0); }

/* ─── Plotly chart containers ────────────────────────────── */
div[data-testid="stPlotlyChart"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #21262D;
}

hr { border-color: #21262D !important; }

/* ─── Loop box for Process Steps ───────────────────── */
.loop-box {
    border-left: 2px solid #00C2FF;
    margin: 6px 0 6px 18px;
    padding: 8px 0 8px 16px;
    position: relative;
}
.loop-label {
    position: absolute;
    top: -9px;
    left: 10px;
    background: #161B22;
    padding: 0 6px;
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #00C2FF;
}
.loop-done {
    font-size: 0.78rem;
    color: #39FF14;
    padding: 2px 0 2px 8px;
    opacity: 0.7;
}

/* ─── Tooltip ─────────────────────────────────────── */
.info-tip {
    display: inline-block;
    margin-left: 6px;
    cursor: help;
    width: 16px;
    height: 16px;
    line-height: 16px;
    text-align: center;
    border-radius: 50%;
    border: 1px solid #6E7681;
    font-size: 0.55rem;
    color: #6E7681;
    font-weight: 700;
    vertical-align: middle;
    position: relative;
}
.info-tip:hover::after {
    content: attr(data-tip);
    position: absolute;
    bottom: 120%;
    left: 50%;
    transform: translateX(-50%);
    background: #1C2128;
    border: 1px solid #21262D;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 0.7rem;
    font-weight: 400;
    color: #E6EDF3;
    white-space: nowrap;
    z-index: 100;
    box-shadow: 0 4px 12px rgba(0,0,0,0.5);
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# STATE MACHINE – advance_step()
# ============================================================

STEP_SUBTITLES = {
    "start":       "Pre-rinse with water",
    "reinigung":   "Rinse phase – removing residues",
    "scan":        "UV Scan – scanning surface",
    "flecken":     "Scan results – residue map",
    "leer_sauber": "Surface disinfected & released",
}

def advance_step():
    current = cip["step"]
    
    cip["elapsed_seconds"] += STEP_SIMULATED_SECONDS.get(current, 0)

    if current == "start":
        cip["water_total_l"] += WATER_PER_RINSE
        cip["electricity_kwh"] += ELECTRICITY_PER_RINSE * 0.5
        cip["step"] = "reinigung"

    elif current == "reinigung":
        cip["water_total_l"]   += WATER_PER_RINSE
        cip["electricity_kwh"] += ELECTRICITY_PER_RINSE
        cip["cleaner_l"]       += CLEANER_PER_RINSE
        cip["rinse_count"]     += 1
        cip["step"] = "scan"

    elif current == "scan":
        cip["electricity_kwh"] += ELECTRICITY_PER_RINSE * 0.8
        cip["residue_spots"] = generate_residue_spots(loop=cip["loop"])
        cip["step"] = "flecken"

    elif current == "flecken":
        if len(cip["residue_spots"]) == 0:
            cip["step"] = "leer_sauber"
            cip["run_complete"] = True
        else:
            cip["loop"] += 1
            cip["step"] = "reinigung"

def reset_process():
    st.session_state.cip = initial_state()
    st.session_state.auto_run = False

# ============================================================
# DERIVED STATE
# ============================================================

step_id    = cip["step"]
step_idx   = STEP_INDEX[step_id]
spots      = cip["residue_spots"]
n_spots    = len(spots)
elapsed    = cip["elapsed_seconds"]
remaining  = estimate_remaining_seconds(step_id, cip["loop"], n_spots)

is_dirty    = step_id in ("flecken",) and n_spots > 0
is_progress = step_id in ("start", "reinigung", "scan", "flecken")
is_clean    = step_id == "leer_sauber"

# ============================================================
# SIDEBAR NAVBAR
# ============================================================

with st.sidebar:
    st.markdown(
        '<div class="nav-logo">⚗ VERITANK</div>'
        '<div class="nav-sub">CIP · UV Scan</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Controls</div>', unsafe_allow_html=True)

    if step_id != "leer_sauber":
        if st.button("▶  Next Step", key="next_step", use_container_width=True):
            advance_step()
            st.rerun()
    else:
        st.button("▶  Next Step", key="next_step_disabled", disabled=True, use_container_width=True)

    if st.button("↺  Restart", key="restart", use_container_width=True):
        reset_process()
        st.rerun()

    auto_running = st.session_state.auto_run
    auto_label   = "⏹  Stop Auto-Run" if auto_running else "▶▶  Auto-Run"
    if st.button(auto_label, key="auto_run_toggle", use_container_width=True,
                 disabled=(step_id == "leer_sauber" and not auto_running)):
        st.session_state.auto_run = not auto_running
        st.rerun()

# ============================================================
# HEADER
# ============================================================

st.markdown("""
<div class="cip-header">
  <div>
    <h1>⚗ VERITANK Monitoring Dashboard</h1>
    <div class="subtitle">Cleaning-in-Place · UV Scan</div>
  </div>
  <div class="live-badge">● LIVE</div>
</div>
""", unsafe_allow_html=True)

# ============================================================
# MAIN LAYOUT
# ============================================================

st.markdown(
    '<p style="font-size:0.68rem;font-weight:600;letter-spacing:0.12em;'
    'text-transform:uppercase;color:#8B949E;margin:0 0 8px 0">Live View — Tank Interior</p>',
    unsafe_allow_html=True)

if step_id == "start":
    fig = fig_tank_idle("Start – Pre-rinse")
elif step_id == "reinigung":
    fig = fig_tank_rinse(cip["loop"])
elif step_id == "scan":
    fig = fig_tank_scan()
elif step_id == "flecken":
    fig = fig_tank_spots(spots)
else:
    fig = fig_tank_spots([])

if step_id in ("reinigung", "scan"):
    _fj = fig.to_json().replace("</script>", r"<\/script>")
    components.html(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<script src='https://cdn.plot.ly/plotly-latest.min.js'></script>"
        "<style>*{box-sizing:border-box;margin:0;padding:0}"
        "body{background:#000000;overflow:hidden}"
        "#plt{width:100%;height:100%}</style>"
        "</head><body><div id='plt'></div><script>"
        "(function(){"
        "var fig=" + _fj + ";"
        "var gd;"
        "var layout=Object.assign({},fig.layout,{updatemenus:[]});"
        "Plotly.newPlot('plt',fig.data,layout,{displayModeBar:false})"
        ".then(function(g){gd=g;return Plotly.addFrames(g,fig.frames||[]);})"
        ".then(function(){"
        "(function loop(){"
        "Plotly.animate(gd,null,{frame:{duration:80,redraw:true},"
        "transition:{duration:0},mode:'immediate',fromcurrent:false});"
        "setTimeout(loop,1600);})()"
        "});"
        "})();</script></body></html>",
        height=375,
    )
else:
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

# ── Process Steps with Loop visualization ─────────────────────────────
loop_steps = ["reinigung", "scan", "flecken"]
v5_stepper = ""

start_step = STEPS[0]
start_cls = "done" if step_idx > 0 else ("active" if step_id == "start" else "pending")
start_dot = "✓" if start_cls == "done" else start_step["icon"]
v5_stepper += (
    f'<div class="step-item"><div class="step-line-col">'
    f'<div class="step-dot {start_cls}">{start_dot}</div>'
    f'<div class="step-connector {"done" if step_idx > 0 else ""}"></div>'
    f'</div><div class="step-text-col">'
    f'<div class="step-label {start_cls}">{start_step["label"]}</div>'
    f'<div class="step-sublabel">{STEP_SUBTITLES.get("start", "")}</div>'
    f'</div></div>'
)

for past_loop in range(cip["loop"]):
    v5_stepper += f'<div class="loop-done">✓ Loop {past_loop + 1} complete</div>'

current_loop_num = cip["loop"] + 1
if step_id in loop_steps or (step_id == "start" and cip["loop"] == 0):
    v5_stepper += f'<div class="loop-box"><div class="loop-label">Loop {current_loop_num}</div>'
    for ls_id in loop_steps:
        ls = next(s for s in STEPS if s["id"] == ls_id)
        ls_idx = STEP_INDEX[ls_id]
        if ls_id == step_id:
            ls_cls = "active"
            ls_dot = ls["icon"]
        elif ls_idx < step_idx:
            ls_cls = "done"
            ls_dot = "✓"
        else:
            ls_cls = "pending"
            ls_dot = ls["icon"]
        ls_subtitle = STEP_SUBTITLES.get(ls_id, "")
        v5_stepper += (
            f'<div class="step-item" style="flex:none;margin:4px 0;">'
            f'<div class="step-line-col">'
            f'<div class="step-dot {ls_cls}" style="width:32px;height:32px;font-size:0.85rem;">{ls_dot}</div>'
            f'</div><div class="step-text-col" style="padding-top:2px;">'
            f'<div class="step-label {ls_cls}" style="line-height:32px;font-size:0.95rem;">{ls["label"]}</div>'
            f'<div class="step-sublabel">{ls_subtitle}</div>'
            f'</div></div>'
        )
    v5_stepper += '</div>'

clean_step = STEPS[-1]
clean_cls = "active" if step_id == "leer_sauber" else "pending"
clean_dot = clean_step["icon"]
v5_stepper += (
    f'<div class="step-item"><div class="step-line-col">'
    f'<div class="step-dot {clean_cls}">{clean_dot}</div>'
    f'</div><div class="step-text-col">'
    f'<div class="step-label {clean_cls}">{clean_step["label"]}</div>'
    f'<div class="step-sublabel">{STEP_SUBTITLES.get("leer_sauber", "")}</div>'
    f'</div></div>'
)

dirty_cls    = "active-dirty"    if is_dirty    else ""
progress_cls = "active-progress" if is_progress else ""

st.markdown(f"""
<div style="display:flex; gap:20px; align-items:stretch; margin-bottom:14px;">
  <div style="flex:1.05; min-width:0; display:flex; flex-direction:column;">
    <div class="section-label">Process Steps <span class="info-tip" data-tip="Shows the current CIP process phase. Cleaning, UV Scan, and Residues repeat in loops until the tank is clean.">i</span></div>
    <div class="panel" style="flex:1; box-sizing:border-box;">
      <div class="stepper-wrap">{v5_stepper}</div>
    </div>
  </div>
  <div style="flex:0.95; min-width:0; display:flex; flex-direction:column;">
    <div class="section-label">Status <span class="info-tip" data-tip="Traffic-light overview of the tank state. Only one card is active at a time.">i</span></div>
    <div class="panel" style="flex:1; box-sizing:border-box;">
      <div class="status-row">
        <div class="status-card-v5 {dirty_cls}">
          <div class="sc-icon" style="color:#FF3B3B;">&#9888;</div>
          <div class="sc-label">Contaminated</div>
        </div>
        <div class="status-card-v5 {progress_cls}">
          <div class="sc-icon" style="color:#FFD700;">&#9881;</div>
          <div class="sc-label">In Operation</div>
        </div>
        <div class="status-card-v5 {clean_cls}">
          <div class="sc-icon" style="color:#39FF14;">&#10003;</div>
          <div class="sc-label">Clean</div>
        </div>
      </div>
      <div class="meta-grid">
        <div class="meta-card">
          <div class="mc-label">Elapsed Time</div>
          <div class="mc-value">{fmt_duration(elapsed)}</div>
        </div>
        <div class="meta-card">
          <div class="mc-label">Est. Remaining</div>
          <div class="mc-value">{fmt_duration(remaining)}</div>
        </div>
        <div class="meta-card">
          <div class="mc-label">Current Loop</div>
          <div class="mc-value">{cip['loop'] + 1 if step_id != 'leer_sauber' else cip['loop']}</div>
        </div>
        <div class="meta-card">
          <div class="mc-label">Cleaning Passes <span class="info-tip" data-tip="Total number of rinse cycles completed across all loops.">i</span></div>
          <div class="mc-value">{cip['rinse_count']}</div>
        </div>
      </div>
      <div class="counter-row">
        <div class="counter-card">
          <div class="cc-label">Residue Spots</div>
          <div class="cc-value" style="color:{'#FF3B3B' if n_spots > 0 else '#39FF14'}">{n_spots}</div>
        </div>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Charts – Consumption | Residue History ────────────────────────────
left_col, right_col = st.columns(2, gap="medium")

with left_col:
    st.markdown('<div class="section-label">Consumption <span class="info-tip" data-tip="Total resource usage across all cleaning passes.">i</span></div>', unsafe_allow_html=True)
    st.plotly_chart(
        fig_resources(cip["water_total_l"], cip["electricity_kwh"], cip["cleaner_l"]),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with right_col:
    st.markdown('<div class="section-label">Residue History <span class="info-tip" data-tip="Number of residue spots found after each cleaning loop. Decreasing trend means cleaning is working.">i</span></div>', unsafe_allow_html=True)
    history_len = cip["loop"]
    if step_id in ["flecken", "leer_sauber"]:
        history_len += 1
        
    history = [len(generate_residue_spots(i)) for i in range(history_len)]
    
    sparkfig = go.Figure(go.Scatter(
        x=list(range(1, len(history) + 1)),
        y=history,
        mode="lines+markers",
        fill="tozeroy",
        line=dict(color="#FF3B3B", width=2),
        fillcolor="rgba(255,59,59,0.12)",
        marker=dict(size=7, color="#FF3B3B"),
        hovertemplate="Loop %{x}: %{y} Residue Spots<extra></extra>",
    ))
    sparkfig.update_layout(
        paper_bgcolor="#000000", plot_bgcolor="#161B22",
        font=dict(color="#8B949E", family="Inter", size=10),
        height=180, margin=dict(l=10, r=10, t=10, b=35),
        xaxis=dict(showgrid=True, gridcolor="#21262D", zeroline=False,
                   title=dict(text="Cleaning Loop", font=dict(size=9)),
                   color="#8B949E", dtick=1, tick0=1),
        yaxis=dict(showgrid=True, gridcolor="#21262D", zeroline=True,
                   zerolinecolor="rgba(57,255,20,0.2)",
                   title=dict(text="Residue Spots", font=dict(size=9)),
                   color="#8B949E", dtick=5),
        showlegend=False,
    )
    st.plotly_chart(sparkfig, use_container_width=True, config={"displayModeBar": False})

# ── Residue detail table ───────────────────
if step_id == "flecken" and spots:
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander(f"◎ Residue Details ({n_spots} Spots)", expanded=False):
        df = pd.DataFrame(spots)[["id", "x", "angle", "intensity"]]
        df.columns = ["ID", "Position (m)", "Angle (°)", "Intensity"]
        df = df.sort_values("Intensity", ascending=False).reset_index(drop=True)
        st.dataframe(
            df.style.background_gradient(subset=["Intensity"], cmap="Reds", vmin=0, vmax=1),
            use_container_width=True,
            height=220,
        )

# ── Historical Analytics ────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
with st.expander("📊 Historical Analytics (Past Runs)", expanded=False):
    if "historical_data" not in st.session_state:
        data = generate_historical_runs_data(50)
        data.reverse()
        st.session_state.historical_data = pd.DataFrame(data)
        
    st.markdown("<p style='font-size:0.9rem; color:#8B949E; margin-bottom:10px;'>"
                "This table shows the initial contamination levels, required cleaning loops, "
                "and total resource consumption for 50 past CIP runs.</p>", 
                unsafe_allow_html=True)
                
    st.dataframe(
        st.session_state.historical_data,
        use_container_width=True,
        hide_index=True,
        height=300
    )

# ============================================================
# AUTO-RUN LOGIC
# ============================================================

if st.session_state.auto_run and step_id != "leer_sauber":
    time.sleep(2)
    advance_step()
    if cip["step"] == "leer_sauber":
        st.session_state.auto_run = False
    st.rerun()

st.markdown("---")
st.markdown(
    "<div style='text-align:center; font-size:0.7rem; color:#6E7681; padding:4px 0 8px'>"
    "VERITANK Monitoring Dashboard · UV Scan Technology"
    "</div>",
    unsafe_allow_html=True,
)
