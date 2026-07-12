"""
plots.py
========
All Plotly figure factories for the CIP Monitoring Dashboard.
Each function returns a go.Figure that can be embedded with st.plotly_chart().
"""

import math
import numpy as np
import plotly.graph_objects as go

from mock_data import TANK_LENGTH_M

# ---------------------------------------------------------------------------
# Colour palette (matching the dark dashboard theme)
# ---------------------------------------------------------------------------

CLR_BG          = "#0D1117"
CLR_PANEL       = "#161B22"
CLR_ACCENT      = "#00C2FF"
CLR_GREEN       = "#39FF14"
CLR_YELLOW      = "#FFD700"
CLR_RED         = "#FF3B3B"
CLR_GRID        = "#21262D"
CLR_TEXT        = "#E6EDF3"
CLR_SUBTEXT     = "#8B949E"

# ---------------------------------------------------------------------------
# Helper: layout defaults for all figures
# ---------------------------------------------------------------------------

def _base_layout(**kwargs) -> dict:
    base = dict(
        paper_bgcolor = "#000000",
        plot_bgcolor  = CLR_PANEL,
        font          = dict(color=CLR_TEXT, family="Inter, sans-serif", size=12),
        margin        = dict(l=20, r=20, t=40, b=20),
        showlegend    = False,
    )
    base.update(kwargs)
    return base


# ---------------------------------------------------------------------------
# 1.  Tank outline (static SVG-style shapes via Plotly)
# ---------------------------------------------------------------------------

def _tank_shapes() -> list[dict]:
    """Return Plotly layout shapes for a horizontal cylindrical tank."""
    fill_colour   = "rgba(0,194,255,0.12)"
    barrel_colour = "rgba(0,194,255,0.06)"

    L  = TANK_LENGTH_M   # 4.0 m  →  we'll plot in normalised 0-1 space scaled to px
    # We'll use data-coordinates where x in [0, L], y in [-1, 1].

    shapes = []

    # ── Main barrel (rectangle body) ────────────────────────────────────────
    shapes.append(dict(
        type="rect",
        x0=0.15, x1=L - 0.15,
        y0=-1.0, y1=1.0,
        line=dict(color=CLR_ACCENT, width=2),
        fillcolor=barrel_colour,
        layer="below",
    ))

    # ── Left dome (semi-ellipse approximated by a circle-ish shape) ─────────
    shapes.append(dict(
        type="path",
        path=(
            f"M 0.15,1.0 "
            f"Q -0.25,0.0 0.15,-1.0"
        ),
        line=dict(color=CLR_ACCENT, width=2),
        fillcolor=fill_colour,
        layer="below",
    ))
    # close left cap
    shapes.append(dict(
        type="path",
        path="M 0.15,-1.0 L 0.15,1.0",
        line=dict(color=CLR_ACCENT, width=1.5),
    ))

    # ── Right dome ───────────────────────────────────────────────────────────
    shapes.append(dict(
        type="path",
        path=(
            f"M {L-0.15},1.0 "
            f"Q {L+0.25},0.0 {L-0.15},-1.0"
        ),
        line=dict(color=CLR_ACCENT, width=2),
        fillcolor=fill_colour,
        layer="below",
    ))
    shapes.append(dict(
        type="path",
        path=f"M {L-0.15},-1.0 L {L-0.15},1.0",
        line=dict(color=CLR_ACCENT, width=1.5),
    ))

    # ── Top inlet dome (Stutzen) ─────────────────────────────────────────────
    mx = L / 2
    shapes.append(dict(
        type="circle",
        x0=mx - 0.35, x1=mx + 0.35,
        y0=0.85,       y1=1.55,
        line=dict(color=CLR_ACCENT, width=2),
        fillcolor="rgba(0,194,255,0.10)",
        layer="above",
    ))

    # ── Support legs (two rectangles below tank) ────────────────────────────
    for lx in [0.8, L - 0.8]:
        shapes.append(dict(
            type="rect",
            x0=lx - 0.08, x1=lx + 0.08,
            y0=-1.4,       y1=-1.0,
            line=dict(color=CLR_ACCENT, width=1.5),
            fillcolor="rgba(0,194,255,0.08)",
        ))
        # Foot plate
        shapes.append(dict(
            type="rect",
            x0=lx - 0.18, x1=lx + 0.18,
            y0=-1.45,      y1=-1.40,
            line=dict(color=CLR_ACCENT, width=1.5),
            fillcolor="rgba(0,194,255,0.12)",
        ))

    return shapes


# ---------------------------------------------------------------------------
# 2.  Idle / Start tank figure
# ---------------------------------------------------------------------------

def fig_tank_idle(step_label: str = "Start") -> go.Figure:
    """Plain tank outline with no data overlay."""
    fig = go.Figure()

    # Invisible scatter to force axis ranges
    fig.add_trace(go.Scatter(
        x=[0, TANK_LENGTH_M],
        y=[-1.6, 1.6],
        mode="markers",
        marker=dict(opacity=0),
        hoverinfo="skip",
    ))

    fig.update_layout(
        **_base_layout(
            title=dict(text=f"<b>Tank Live View</b>  –  {step_label}",
                       font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(
                showgrid=False, zeroline=False, showticklabels=True,
                title=dict(text="Tank Length (m)", font=dict(size=11)),
                color=CLR_SUBTEXT, range=[-0.5, TANK_LENGTH_M + 0.5],
                gridcolor=CLR_GRID,
            ),
            yaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                range=[-1.7, 1.7],
            ),
        ),
        shapes=_tank_shapes(),
    )
    return fig


# ---------------------------------------------------------------------------
# 3.  Flecken – UV scan residue spots
# ---------------------------------------------------------------------------

def fig_tank_spots(spots: list[dict]) -> go.Figure:
    """
    Scatter plot mapping residue spots onto the horizontal-tank coordinate
    system.  X = tank length (m), Y converted from perimeter angle to a
    vertical position: y = cos(angle_rad) so 0° / 360° → top, 180° → bottom.
    """
    L = TANK_LENGTH_M

    if not spots:
        # Show "all clear" overlay
        fig = fig_tank_idle("Residues – None Found ✅")
        fig.add_annotation(
            text="✅  Surface clean – 0 residues",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16, color=CLR_GREEN),
            bgcolor="rgba(0,0,0,0.5)",
        )
        return fig

    xs      = [s["x"]         for s in spots]
    angles  = [s["angle"]     for s in spots]
    intens  = [s["intensity"] for s in spots]
    ids     = [s["id"]        for s in spots]

    # Map angle to y-coordinate: y = cos(angle_rad), ×0.9 to stay inside barrel
    ys = [0.9 * math.cos(math.radians(a)) for a in angles]

    # Clamp spots to stay inside the tank outline
    barrel_x_min, barrel_x_max = 0.18, L - 0.18
    barrel_y_min, barrel_y_max = -0.88, 0.88
    xs = [max(barrel_x_min, min(barrel_x_max, x)) for x in xs]
    ys = [max(barrel_y_min, min(barrel_y_max, y)) for y in ys]

    # Marker size scales with intensity
    sizes = [8 + i * 22 for i in intens]

    fig = go.Figure()

    # Background scatter (glow effect: larger, more transparent)
    fig.add_trace(go.Scatter(
        x=xs, y=ys,
        mode="markers",
        marker=dict(
            size=[s * 1.8 for s in sizes],
            color=intens,
            colorscale=[[0, "#FF6600"], [0.5, "#FF2200"], [1, "#FF0044"]],
            opacity=0.18,
            showscale=False,
        ),
        hoverinfo="skip",
    ))

    # Main residue scatter
    fig.add_trace(go.Scatter(
        x=xs, y=ys,
        mode="markers+text",
        marker=dict(
            size=sizes,
            color=intens,
            colorscale=[[0, "#FF8800"], [0.4, "#FF3300"], [1, "#CC0033"]],
            cmin=0, cmax=1,
            opacity=0.85,
            line=dict(color="rgba(255,255,255,0.3)", width=0.8),
            showscale=True,
            colorbar=dict(
                title=dict(text="Intensity [0–1]", side="right"),
                thickness=10,
                len=0.5,
                tick0=0,
                dtick=0.25,
                tickfont=dict(size=10, color=CLR_SUBTEXT),
            ),
        ),
        customdata=list(zip(ids, angles, [round(i, 3) for i in intens])),
        hovertemplate=(
            "<b>Residue %{customdata[0]}</b><br>"
            "Position: %{x:.2f} m<br>"
            "Angle: %{customdata[1]}°<br>"
            "Intensity: %{customdata[2]}<extra></extra>"
        ),
    ))

    # Direction labels (simplified, no degree notation)
    for y_pos, text in [
        (0.95, "▲ Top"),
        (-0.98, "▼ Bottom"),
    ]:
        fig.add_annotation(
            x=L / 2, y=y_pos, text=text, showarrow=False,
            font=dict(size=9, color=CLR_SUBTEXT),
        )

    fig.update_layout(
        **_base_layout(
            title=dict(
                text=f"<b>Tank Live View</b>  –  UV Scan: <b>{len(spots)}</b> Residues",
                font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(
                showgrid=True, zeroline=False, showticklabels=True,
                title=dict(text="Tank Length (m)", font=dict(size=11)),
                color=CLR_SUBTEXT, range=[-0.5, L + 0.5],
                gridcolor=CLR_GRID,
            ),
            yaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                range=[-1.7, 1.7],
            ),
        ),
        shapes=_tank_shapes(),
    )
    return fig


# ---------------------------------------------------------------------------
# 5.  Reinigung – rinse animation overlay
# ---------------------------------------------------------------------------

def fig_tank_rinse(loop: int) -> go.Figure:
    """
    Animated CIP rinse: blue water droplets travel down parabolic arcs.
    Animated rinse with blue water droplets; loop seeds slight angle variation.
    Trace layout:
      0 – invisible range-setter
      1 – static dim arc lines (blue)
      2 – animated droplets (blue)  ← only trace updated per frame
    """
    L          = TANK_LENGTH_M
    N_FRAMES   = 20
    FRAME_MS   = 80
    N_DROPS    = 5
    sx, sy     = L / 2, 0.90

    # ── Trace 0: invisible anchor to fix axis range ───────────────────────────
    bg_trace = go.Scatter(
        x=[0, L], y=[-1.6, 1.6],
        mode="markers", marker=dict(opacity=0),
        hoverinfo="skip",
    )

    # ── Stream paths (slight per-loop angle variation) ────────────────────────
    rng    = np.random.default_rng(loop)
    jitter = rng.uniform(-4, 4, 8)

    def _stream(deg: float, n: int = 32):
        a    = math.radians(deg)
        t    = np.linspace(0, 1, n)
        xs   = sx + math.sin(a) * 1.9 * t
        ys   = sy - 0.05 * t - 2.3 * t ** 2
        mask = (ys > -0.92) & (xs > 0.13) & (xs < L - 0.13)
        return xs[mask], ys[mask]

    streams = [_stream(d + jitter[i]) for i, d in enumerate(np.linspace(-68, 68, 8))]

    # ── Trace 1: static dim arc lines (blue) ─────────────────────────────────
    arc_x: list = []
    arc_y: list = []
    for xs, ys in streams:
        arc_x += list(xs) + [None]
        arc_y += list(ys) + [None]
    arcs_trace = go.Scatter(
        x=arc_x, y=arc_y, mode="lines",
        line=dict(color="rgba(0, 194, 255, 0.10)", width=1.5),
        hoverinfo="skip",
    )

    # ── Trace 2: animated droplets (blue) ────────────────────────────────────
    def _droplets(f: int) -> go.Scatter:
        phase = f / N_FRAMES
        dx, dy, sz = [], [], []
        for xs, ys in streams:
            n = len(xs)
            if n < 4:
                continue
            pos = np.array([(k / N_DROPS + phase) % 1.0 for k in range(N_DROPS)])
            idx = np.clip((pos * n).astype(int), 0, n - 1)
            dx += list(xs[idx])
            dy += list(ys[idx])
            sz += list((5 + pos * 7).astype(int))
        return go.Scatter(
            x=dx, y=dy, mode="markers",
            marker=dict(
                size=sz,
                color="rgba(120, 215, 255, 0.92)",
                line=dict(color="rgba(0, 194, 255, 0.55)", width=1),
            ),
            hoverinfo="skip",
        )

    frames = [
        go.Frame(data=[_droplets(f)], traces=[2], name=str(f))
        for f in range(N_FRAMES)
    ]

    fig = go.Figure(data=[bg_trace, arcs_trace, _droplets(0)], frames=frames)

    fig.add_annotation(
        text="◦ Rinse water active",
        xref="paper", yref="paper",
        x=0.5, y=0.95, showarrow=False,
        font=dict(size=12, color=CLR_ACCENT),
        bgcolor="rgba(0,0,0,0.4)",
    )

    fig.update_layout(
        **_base_layout(
            title=dict(text=f"<b>Tank Live View</b>  –  Cleaning  ↻  (Pass {loop+1})",
                       font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=True,
                       title=dict(text="Tank Length (m)", font=dict(size=11)),
                       color=CLR_SUBTEXT, range=[-0.5, L + 0.5]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       range=[-1.7, 1.7]),
            updatemenus=[dict(
                type="buttons", showactive=False,
                x=0.5, y=-0.15, xanchor="center",
                buttons=[dict(
                    label="▶",
                    method="animate",
                    args=[None, dict(
                        frame=dict(duration=FRAME_MS, redraw=True),
                        fromcurrent=False,
                        transition=dict(duration=0),
                        mode="immediate",
                    )],
                )],
            )],
        ),
        shapes=_tank_shapes(),
    )
    return fig


# ---------------------------------------------------------------------------
# 6.  UV Laser Scan animation
# ---------------------------------------------------------------------------

def fig_tank_scan() -> go.Figure:
    """
    Animated UV laser scan: fixed source at the centre inlet dome sweeps a
    lilac beam from left (−68°) to right (+68°), like a radar sweep.
    Trace layout:
      0 – invisible range-setter
      1 – faint ghost arcs (full sweep range)
      2 – animated active beam + trailing beams  ← updated per frame
    """
    L         = TANK_LENGTH_M
    N_FRAMES  = 36
    FRAME_MS  = 70
    N_DROPS   = 4
    CLR_LASER = "#C850FF"
    DEG_MIN, DEG_MAX = -68, 68
    TRAIL_BEAMS = 4     # number of trailing beam angles to show
    TRAIL_SEP   = 5.0   # degrees between each trail step

    sx, sy = L / 2, 0.90   # fixed centre – same origin as the rinse spray

    def _beam(deg: float, n: int = 32):
        """Same parabolic path formula as fig_tank_rinse."""
        a    = math.radians(deg)
        t    = np.linspace(0, 1, n)
        xs   = sx + math.sin(a) * 1.9 * t
        ys   = sy - 0.05 * t - 2.3 * t ** 2
        mask = (ys > -0.92) & (xs > 0.13) & (xs < L - 0.13)
        return xs[mask], ys[mask]

    # ── Trace 0: invisible anchor ─────────────────────────────────────────────
    bg_trace = go.Scatter(
        x=[0, L], y=[-1.6, 1.6],
        mode="markers", marker=dict(opacity=0),
        hoverinfo="skip",
    )

    # ── Trace 1: ghost arcs showing the full sweep range ─────────────────────
    arc_x: list = []
    arc_y: list = []
    for deg in np.linspace(DEG_MIN, DEG_MAX, 14):
        xs, ys = _beam(deg)
        arc_x += list(xs) + [None]
        arc_y += list(ys) + [None]
    arcs_trace = go.Scatter(
        x=arc_x, y=arc_y, mode="lines",
        line=dict(color="rgba(180, 50, 255, 0.07)", width=1),
        hoverinfo="skip",
    )

    # ── Trace 2: animated sweep ───────────────────────────────────────────────
    def _frame(f: int) -> go.Scatter:
        phase_scan = f / N_FRAMES
        phase_drop = (f / N_FRAMES * 4.0) % 1.0
        current_deg = DEG_MIN + (DEG_MAX - DEG_MIN) * phase_scan

        dx: list = []
        dy: list = []
        sz: list = []

        # Active beam + fading trail beams (sweeping left→right means trail is to the left)
        for step in range(TRAIL_BEAMS + 1):
            deg  = current_deg - step * TRAIL_SEP
            if deg < DEG_MIN:
                continue
            fade = 1.0 - step / (TRAIL_BEAMS + 1)

            xs, ys = _beam(deg)
            n = len(xs)
            if n < 3:
                continue

            for k in range(N_DROPS):
                pos = (k / N_DROPS + phase_drop) % 1.0
                idx = min(int(pos * n), n - 1)
                dx.append(xs[idx])
                dy.append(ys[idx])
                sz.append(max(2, int((10 if k == 0 else 5) * fade)))

        return go.Scatter(
            x=dx, y=dy, mode="markers",
            marker=dict(
                size=sz,
                color=CLR_LASER,
                opacity=0.92,
                line=dict(color="rgba(230, 150, 255, 0.50)", width=1),
            ),
            hoverinfo="skip",
        )

    frames = [
        go.Frame(data=[_frame(f)], traces=[2], name=str(f))
        for f in range(N_FRAMES)
    ]

    fig = go.Figure(data=[bg_trace, arcs_trace, _frame(0)], frames=frames)

    fig.add_annotation(
        text="◎ UV Scan active",
        xref="paper", yref="paper",
        x=0.5, y=0.95, showarrow=False,
        font=dict(size=12, color=CLR_LASER),
        bgcolor="rgba(0,0,0,0.4)",
    )

    fig.update_layout(
        **_base_layout(
            title=dict(text="<b>Tank Live View</b>  –  UV Scan  ◎",
                       font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=True,
                       title=dict(text="Tank Length (m)", font=dict(size=11)),
                       color=CLR_SUBTEXT, range=[-0.5, L + 0.5]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       range=[-1.7, 1.7]),
            updatemenus=[dict(
                type="buttons", showactive=False,
                x=0.5, y=-0.15, xanchor="center",
                buttons=[dict(
                    label="▶",
                    method="animate",
                    args=[None, dict(
                        frame=dict(duration=FRAME_MS, redraw=True),
                        fromcurrent=False,
                        transition=dict(duration=0),
                        mode="immediate",
                    )],
                )],
            )],
        ),
        shapes=_tank_shapes(),
    )
    return fig


# ---------------------------------------------------------------------------
# 7.  Resource consumption bar chart
# ---------------------------------------------------------------------------

def fig_resources(water_l: float, electricity_kwh: float = 0.0, cleaner_l: float = 0.0) -> go.Figure:
    """Horizontal bar chart for resource consumption (water, electricity, cleaning agent)."""
    fig = go.Figure()

    resources = [
        ("Cleaning Agent", cleaner_l, "l",  "#39FF14"),
        ("Electricity",    electricity_kwh, "kWh", "#FFD700"),
        ("Water",          water_l,  "l",  CLR_ACCENT),
    ]

    for name, value, unit, color in resources:
        fig.add_trace(go.Bar(
            x=[value],
            y=[name],
            orientation="h",
            marker=dict(
                color=color,
                opacity=0.85,
                line=dict(color="rgba(255,255,255,0.1)", width=1),
            ),
            text=[f"<b>{value:.1f} {unit}</b>"],
            textposition="outside",
            textfont=dict(color=CLR_TEXT, size=11),
            hovertemplate=f"{name}: %{{x:.1f}} {unit}<extra></extra>",
            width=0.55,
        ))

    fig.update_layout(
        **_base_layout(
            height=180,
            barmode="group",
            bargap=0.30,
            xaxis=dict(
                showgrid=True, gridcolor=CLR_GRID,
                zeroline=False, showticklabels=True,
                color=CLR_SUBTEXT, rangemode="nonnegative"
            ),
            yaxis=dict(
                showgrid=False, zeroline=False,
                color=CLR_TEXT, tickfont=dict(size=11),
            ),
            margin=dict(l=10, r=110, t=10, b=25),
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# 8.  Static versions of animations for Version 3 (Static Twin)
# ---------------------------------------------------------------------------

def fig_tank_rinse_static(loop: int) -> go.Figure:
    """Static version of the rinse animation."""
    L = TANK_LENGTH_M
    sx, sy = L / 2, 0.90

    # Trace 0: invisible anchor
    bg_trace = go.Scatter(
        x=[0, L], y=[-1.6, 1.6],
        mode="markers", marker=dict(opacity=0),
        hoverinfo="skip",
    )

    rng = np.random.default_rng(loop)
    jitter = rng.uniform(-4, 4, 8)

    def _stream(deg: float, n: int = 32):
        a = math.radians(deg)
        t = np.linspace(0, 1, n)
        xs = sx + math.sin(a) * 1.9 * t
        ys = sy - 0.05 * t - 2.3 * t ** 2
        mask = (ys > -0.92) & (xs > 0.13) & (xs < L - 0.13)
        return xs[mask], ys[mask]

    streams = [_stream(d + jitter[i]) for i, d in enumerate(np.linspace(-68, 68, 8))]

    arc_x: list = []
    arc_y: list = []
    for xs, ys in streams:
        arc_x += list(xs) + [None]
        arc_y += list(ys) + [None]
    arcs_trace = go.Scatter(
        x=arc_x, y=arc_y, mode="lines",
        line=dict(color="rgba(0, 194, 255, 0.50)", width=2),
        hoverinfo="skip",
    )

    fig = go.Figure(data=[bg_trace, arcs_trace])

    fig.add_annotation(
        text="◦ Rinse water active (Static)",
        xref="paper", yref="paper",
        x=0.5, y=0.95, showarrow=False,
        font=dict(size=12, color=CLR_ACCENT),
        bgcolor="rgba(0,0,0,0.4)",
    )

    fig.update_layout(
        **_base_layout(
            title=dict(text=f"<b>Tank Live View</b>  –  Cleaning  ↻  (Pass {loop+1})",
                       font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=True,
                       title=dict(text="Tank Length (m)", font=dict(size=11)),
                       color=CLR_SUBTEXT, range=[-0.5, L + 0.5]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       range=[-1.7, 1.7]),
        ),
        shapes=_tank_shapes(),
    )
    return fig


def fig_tank_scan_static() -> go.Figure:
    """Static version of the UV laser scan."""
    L = TANK_LENGTH_M
    CLR_LASER = "#C850FF"
    sx, sy = L / 2, 0.90

    def _beam(deg: float, n: int = 32):
        a = math.radians(deg)
        t = np.linspace(0, 1, n)
        xs = sx + math.sin(a) * 1.9 * t
        ys = sy - 0.05 * t - 2.3 * t ** 2
        mask = (ys > -0.92) & (xs > 0.13) & (xs < L - 0.13)
        return xs[mask], ys[mask]

    bg_trace = go.Scatter(
        x=[0, L], y=[-1.6, 1.6],
        mode="markers", marker=dict(opacity=0),
        hoverinfo="skip",
    )

    arc_x: list = []
    arc_y: list = []
    for deg in np.linspace(-68, 68, 14):
        xs, ys = _beam(deg)
        arc_x += list(xs) + [None]
        arc_y += list(ys) + [None]
    arcs_trace = go.Scatter(
        x=arc_x, y=arc_y, mode="lines",
        line=dict(color="rgba(180, 50, 255, 0.3)", width=2),
        hoverinfo="skip",
    )

    fig = go.Figure(data=[bg_trace, arcs_trace])

    fig.add_annotation(
        text="◎ UV Scan active (Static)",
        xref="paper", yref="paper",
        x=0.5, y=0.95, showarrow=False,
        font=dict(size=12, color=CLR_LASER),
        bgcolor="rgba(0,0,0,0.4)",
    )

    fig.update_layout(
        **_base_layout(
            title=dict(text="<b>Tank Live View</b>  –  UV Scan  ◎",
                       font=dict(size=14), x=0.5, xanchor="center"),
            height=340,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=True,
                       title=dict(text="Tank Length (m)", font=dict(size=11)),
                       color=CLR_SUBTEXT, range=[-0.5, L + 0.5]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       range=[-1.7, 1.7]),
        ),
        shapes=_tank_shapes(),
    )
    return fig

