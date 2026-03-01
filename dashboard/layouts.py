"""
Ferrari Race Intelligence Platform — Dashboard Layouts
======================================================

Defines the HTML/Dash component layouts for all four pages:
1. Race Overview
2. Telemetry Analysis
3. Strategy Simulator
4. Season Analysis

Each function returns a ``dash.html.Div`` that is rendered into
the ``page-content`` container by the URL callback.
"""

from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import html, dcc

from config import (
    FERRARI_COLORS,
    DEFAULT_SEASON,
    DEFAULT_RACE,
    FERRARI_DRIVERS,
    SEASON_2023_RACES,
)

# ──────────────────────────────────────────────────────────────────────────────
# Shared Style Constants
# ──────────────────────────────────────────────────────────────────────────────
CARD_STYLE = {
    "backgroundColor": FERRARI_COLORS["card_bg"],
    "borderRadius": "12px",
    "border": f"1px solid {FERRARI_COLORS['primary_red']}33",
    "padding": "20px",
    "marginBottom": "20px",
    "boxShadow": f"0 4px 20px rgba(220, 0, 0, 0.08)",
}

HEADER_STYLE = {
    "color": FERRARI_COLORS["primary_red"],
    "fontWeight": "700",
    "letterSpacing": "1px",
    "marginBottom": "15px",
    "borderBottom": f"2px solid {FERRARI_COLORS['primary_red']}",
    "paddingBottom": "8px",
}

DROPDOWN_STYLE = {
    "backgroundColor": FERRARI_COLORS["card_bg"],
    "color": "#fff",
    "border": f"1px solid {FERRARI_COLORS['primary_red']}55",
    "borderRadius": "8px",
}

GRAPH_CONFIG = {
    "displayModeBar": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    "displaylogo": False,
}


def _section_title(text: str) -> html.H4:
    return html.H4(text, style=HEADER_STYLE)


def _kpi_card(title: str, value_id: str, color: str = FERRARI_COLORS["primary_red"]) -> dbc.Card:
    """Reusable KPI stat card."""
    return dbc.Card(
        dbc.CardBody(
            [
                html.P(title, style={"fontSize": "0.8rem", "color": FERRARI_COLORS["light_gray"],
                                      "marginBottom": "4px", "textTransform": "uppercase",
                                      "letterSpacing": "1px"}),
                html.H3(id=value_id, style={"color": color, "fontWeight": "700", "margin": "0"}),
            ],
        ),
        style={
            **CARD_STYLE,
            "textAlign": "center",
            "borderLeft": f"4px solid {color}",
        },
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Race Overview
# ══════════════════════════════════════════════════════════════════════════════

def race_overview_layout() -> html.Div:
    """Race Overview page: selectors + position trace + lap times."""
    return html.Div(
        [
            _section_title("RACE OVERVIEW"),

            # ── Selectors ────────────────────────────────────────────
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Season", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="race-year-dropdown",
                                options=[{"label": str(y), "value": y} for y in range(2018, 2025)],
                                value=DEFAULT_SEASON,
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Grand Prix", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="race-name-dropdown",
                                options=[{"label": r, "value": r} for r in SEASON_2023_RACES],
                                value=DEFAULT_RACE,
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label("Drivers", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="driver-select-dropdown",
                                options=[{"label": d, "value": d} for d in FERRARI_DRIVERS],
                                value=FERRARI_DRIVERS,
                                multi=True,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label(" ", style={"display": "block"}),
                            dbc.Button(
                                "Load Race Data",
                                id="load-race-btn",
                                color="danger",
                                className="w-100",
                                style={"fontWeight": "700", "letterSpacing": "1px"},
                            ),
                        ],
                        md=2,
                    ),
                ],
                className="mb-4",
            ),

            # Loading indicator
            dcc.Loading(
                id="race-loading",
                type="circle",
                color=FERRARI_COLORS["primary_red"],
                children=[
                    # ── KPI Row ──────────────────────────────────────
                    dbc.Row(
                        [
                            dbc.Col(_kpi_card("Fastest Lap", "kpi-fastest-lap"), md=3),
                            dbc.Col(_kpi_card("Winner", "kpi-winner", FERRARI_COLORS["accent_yellow"]), md=3),
                            dbc.Col(_kpi_card("LEC Finish", "kpi-lec-pos", FERRARI_COLORS["primary_red"]), md=3),
                            dbc.Col(_kpi_card("SAI Finish", "kpi-sai-pos", FERRARI_COLORS["accent_yellow"]), md=3),
                        ],
                        className="mb-4",
                    ),

                    # ── Position Trace ───────────────────────────────
                    html.Div(
                        [
                            _section_title("POSITION TRACE"),
                            dcc.Graph(id="position-trace-graph", config=GRAPH_CONFIG,
                                      style={"height": "400px"}),
                        ],
                        style=CARD_STYLE,
                    ),

                    # ── Lap Time Scatter ─────────────────────────────
                    html.Div(
                        [
                            _section_title("LAP TIMES BY COMPOUND"),
                            dcc.Graph(id="lap-time-scatter-graph", config=GRAPH_CONFIG,
                                      style={"height": "420px"}),
                        ],
                        style=CARD_STYLE,
                    ),

                    # ── Stint Summary Table ──────────────────────────
                    html.Div(
                        [
                            _section_title("STINT SUMMARY"),
                            html.Div(id="stint-summary-table"),
                        ],
                        style=CARD_STYLE,
                    ),
                ],
            ),

            # Data stores
            dcc.Store(id="race-data-store"),
        ],
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Telemetry Analysis
# ══════════════════════════════════════════════════════════════════════════════

def telemetry_layout() -> html.Div:
    """Telemetry page: speed, throttle/brake, DRS, delta comparison."""
    return html.Div(
        [
            _section_title("TELEMETRY ANALYSIS"),

            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Season", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="telem-year-dropdown",
                                options=[{"label": str(y), "value": y} for y in range(2018, 2025)],
                                value=DEFAULT_SEASON,
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Grand Prix", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="telem-race-dropdown",
                                options=[{"label": r, "value": r} for r in SEASON_2023_RACES],
                                value=DEFAULT_RACE,
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Driver 1", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="telem-driver1",
                                options=[{"label": d, "value": d} for d in FERRARI_DRIVERS],
                                value="LEC",
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Driver 2", style={"fontWeight": "600"}),
                            dcc.Dropdown(
                                id="telem-driver2",
                                options=[{"label": d, "value": d} for d in FERRARI_DRIVERS],
                                value="SAI",
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Lap Number", style={"fontWeight": "600"}),
                            dcc.Input(
                                id="telem-lap-number",
                                type="number",
                                value=1,
                                min=1, max=80,
                                style={
                                    "backgroundColor": FERRARI_COLORS["card_bg"],
                                    "color": "#fff",
                                    "border": f"1px solid {FERRARI_COLORS['primary_red']}55",
                                    "borderRadius": "8px",
                                    "width": "100%",
                                    "padding": "8px",
                                },
                            ),
                        ],
                        md=1,
                    ),
                    dbc.Col(
                        [
                            html.Label(" ", style={"display": "block"}),
                            dbc.Button(
                                "Load Telemetry",
                                id="load-telem-btn",
                                color="danger",
                                className="w-100",
                                style={"fontWeight": "700"},
                            ),
                        ],
                        md=2,
                    ),
                ],
                className="mb-4",
            ),

            dcc.Loading(
                id="telem-loading",
                type="circle",
                color=FERRARI_COLORS["primary_red"],
                children=[
                    # Speed profile
                    html.Div(
                        [
                            _section_title("SPEED PROFILE (km/h vs Distance)"),
                            dcc.Graph(id="speed-profile-graph", config=GRAPH_CONFIG,
                                      style={"height": "350px"}),
                        ],
                        style=CARD_STYLE,
                    ),

                    # Throttle & Brake overlay
                    html.Div(
                        [
                            _section_title("THROTTLE & BRAKE"),
                            dcc.Graph(id="throttle-brake-graph", config=GRAPH_CONFIG,
                                      style={"height": "300px"}),
                        ],
                        style=CARD_STYLE,
                    ),

                    # DRS activation
                    html.Div(
                        [
                            _section_title("DRS ACTIVATION"),
                            dcc.Graph(id="drs-graph", config=GRAPH_CONFIG,
                                      style={"height": "250px"}),
                        ],
                        style=CARD_STYLE,
                    ),

                    # Delta graph (Driver 1 - Driver 2)
                    html.Div(
                        [
                            _section_title("LAP DELTA (Driver 1 − Driver 2)"),
                            dcc.Graph(id="delta-graph", config=GRAPH_CONFIG,
                                      style={"height": "300px"}),
                        ],
                        style=CARD_STYLE,
                    ),
                ],
            ),

            dcc.Store(id="telem-data-store"),
        ],
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Strategy Simulator
# ══════════════════════════════════════════════════════════════════════════════

def strategy_layout() -> html.Div:
    """Strategy Simulator page: parameter sliders + optimizer output."""
    return html.Div(
        [
            _section_title("STRATEGY SIMULATOR"),

            dbc.Row(
                [
                    # Parameter panel
                    dbc.Col(
                        html.Div(
                            [
                                html.H5("Simulation Parameters", style={"color": FERRARI_COLORS["accent_yellow"],
                                                                         "marginBottom": "15px"}),
                                html.Label("Total Race Laps"),
                                dcc.Slider(
                                    id="sim-total-laps",
                                    min=30, max=78, step=1, value=57,
                                    marks={30: "30", 44: "44", 57: "57", 70: "70", 78: "78"},
                                    tooltip={"placement": "top", "always_visible": True},
                                ),
                                html.Br(),
                                html.Label("Starting Compound"),
                                dcc.Dropdown(
                                    id="sim-start-compound",
                                    options=[
                                        {"label": "🔴 SOFT", "value": "SOFT"},
                                        {"label": "🟡 MEDIUM", "value": "MEDIUM"},
                                        {"label": "⚪ HARD", "value": "HARD"},
                                    ],
                                    value="SOFT",
                                    clearable=False,
                                    style=DROPDOWN_STYLE,
                                ),
                                html.Br(),
                                html.Label("Pit Stop Time Loss (sec)"),
                                dcc.Slider(
                                    id="sim-pit-loss",
                                    min=18, max=30, step=0.5, value=22,
                                    marks={18: "18s", 22: "22s", 26: "26s", 30: "30s"},
                                    tooltip={"placement": "top", "always_visible": True},
                                ),
                                html.Br(),
                                html.Label("Max Pit Stops"),
                                dcc.RadioItems(
                                    id="sim-max-stops",
                                    options=[
                                        {"label": " 1-Stop", "value": 1},
                                        {"label": " 2-Stop", "value": 2},
                                        {"label": " 3-Stop", "value": 3},
                                    ],
                                    value=2,
                                    inline=True,
                                    style={"marginTop": "5px"},
                                    inputStyle={"marginRight": "5px"},
                                    labelStyle={"marginRight": "20px"},
                                ),
                                html.Br(),
                                dbc.Button(
                                    "🏁 SIMULATE",
                                    id="sim-run-btn",
                                    color="danger",
                                    size="lg",
                                    className="w-100 mt-2",
                                    style={"fontWeight": "800", "letterSpacing": "2px",
                                           "fontSize": "1.1rem"},
                                ),
                            ],
                            style=CARD_STYLE,
                        ),
                        md=4,
                    ),

                    # Results panel
                    dbc.Col(
                        dcc.Loading(
                            id="sim-loading",
                            type="circle",
                            color=FERRARI_COLORS["primary_red"],
                            children=[
                                html.Div(
                                    [
                                        html.H5("OPTIMAL STRATEGY", style={
                                            "color": FERRARI_COLORS["success_green"],
                                            "fontWeight": "700",
                                        }),
                                        html.Div(id="sim-optimal-result"),
                                    ],
                                    style=CARD_STYLE,
                                ),
                                html.Div(
                                    [
                                        _section_title("ALL STRATEGIES RANKED"),
                                        html.Div(id="sim-all-strategies-table"),
                                    ],
                                    style=CARD_STYLE,
                                ),
                                html.Div(
                                    [
                                        _section_title("STRATEGY COMPARISON"),
                                        dcc.Graph(id="sim-comparison-graph", config=GRAPH_CONFIG,
                                                  style={"height": "350px"}),
                                    ],
                                    style=CARD_STYLE,
                                ),
                            ],
                        ),
                        md=8,
                    ),
                ],
            ),

            # Counterfactual section
            html.Div(
                [
                    _section_title("🔍 WHAT SHOULD FERRARI HAVE DONE?"),
                    html.P(
                        "Counterfactual analysis comparing actual race strategy "
                        "against optimal alternatives.",
                        style={"color": FERRARI_COLORS["light_gray"], "fontStyle": "italic"},
                    ),
                    html.Div(id="counterfactual-results"),
                ],
                style={**CARD_STYLE, "marginTop": "20px"},
            ),
        ],
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — Season Analysis
# ══════════════════════════════════════════════════════════════════════════════

def season_analysis_layout() -> html.Div:
    """Season Analysis page: Ferrari 2023 performance summary."""
    return html.Div(
        [
            _section_title("2023 SEASON ANALYSIS — SCUDERIA FERRARI"),

            # KPI row
            dbc.Row(
                [
                    dbc.Col(_kpi_card("Wins", "season-wins"), md=2),
                    dbc.Col(_kpi_card("Podiums", "season-podiums", FERRARI_COLORS["accent_yellow"]), md=2),
                    dbc.Col(_kpi_card("DNFs", "season-dnfs", FERRARI_COLORS["warning_orange"]), md=2),
                    dbc.Col(_kpi_card("Avg Pit (s)", "season-avg-pit", FERRARI_COLORS["primary_red"]), md=2),
                    dbc.Col(_kpi_card("Lost Points", "season-lost-pts", FERRARI_COLORS["warning_orange"]), md=2),
                    dbc.Col(_kpi_card("Constructor Pts", "season-total-pts", FERRARI_COLORS["success_green"]), md=2),
                ],
                className="mb-4",
            ),

            # Performance chart
            html.Div(
                [
                    _section_title("RACE-BY-RACE PERFORMANCE"),
                    dcc.Graph(id="season-performance-graph", config=GRAPH_CONFIG,
                              style={"height": "400px"}),
                ],
                style=CARD_STYLE,
            ),

            # Pit stop comparison
            html.Div(
                [
                    _section_title("PIT STOP COMPARISON vs RED BULL"),
                    dcc.Graph(id="season-pit-comparison-graph", config=GRAPH_CONFIG,
                              style={"height": "350px"}),
                ],
                style=CARD_STYLE,
            ),

            # Points loss analysis
            html.Div(
                [
                    _section_title("LOST POINTS ANALYSIS"),
                    html.P(
                        "Points that could have been scored with better strategy, "
                        "no mechanical DNFs, or correct tyre choices.",
                        style={"color": FERRARI_COLORS["light_gray"], "fontStyle": "italic"},
                    ),
                    dcc.Graph(id="season-lost-points-graph", config=GRAPH_CONFIG,
                              style={"height": "350px"}),
                ],
                style=CARD_STYLE,
            ),

            dbc.Button(
                "Load Season Data",
                id="load-season-btn",
                color="danger",
                className="mt-3",
                style={"fontWeight": "700"},
            ),
        ],
    )
