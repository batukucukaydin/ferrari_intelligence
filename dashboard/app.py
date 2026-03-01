"""
Ferrari Race Intelligence Platform — Dash Application Entry Point
=================================================================

Initialises the Dash server with the Ferrari dark theme and
multi-page navigation.

Run directly or import the ``server`` object for WSGI deployment.
"""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import html, dcc

from config import FERRARI_COLORS, DASH_HOST, DASH_PORT, DASH_DEBUG

# ──────────────────────────────────────────────────────────────────────────────
# Custom Stylesheet
# ──────────────────────────────────────────────────────────────────────────────
FERRARI_CSS = {
    "external_stylesheets": [dbc.themes.DARKLY],
}

# ──────────────────────────────────────────────────────────────────────────────
# App Initialisation
# ──────────────────────────────────────────────────────────────────────────────
app = dash.Dash(
    __name__,
    external_stylesheets=FERRARI_CSS["external_stylesheets"],
    suppress_callback_exceptions=True,
    title="Ferrari Race Intelligence Platform",
    update_title="Loading…",
    meta_tags=[
        {"name": "viewport", "content": "width=device-width, initial-scale=1"},
    ],
)
server = app.server  # WSGI entry point

# ──────────────────────────────────────────────────────────────────────────────
# Root Layout (with page navigation)
# ──────────────────────────────────────────────────────────────────────────────

NAVBAR = dbc.Navbar(
    dbc.Container(
        [
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            [
                                html.Span("🏎️", style={"fontSize": "1.5rem", "marginRight": "8px"}),
                                html.Span(
                                    "FERRARI RACE INTELLIGENCE",
                                    style={
                                        "fontWeight": "800",
                                        "fontSize": "1.1rem",
                                        "letterSpacing": "2px",
                                        "color": FERRARI_COLORS["primary_red"],
                                    },
                                ),
                            ],
                            style={"display": "flex", "alignItems": "center"},
                        ),
                        width="auto",
                    ),
                ],
                align="center",
                className="g-0",
            ),
            dbc.Nav(
                [
                    dbc.NavItem(dbc.NavLink("Race Overview", href="/", active="exact",
                                            style={"color": "#fff"})),
                    dbc.NavItem(dbc.NavLink("Telemetry", href="/telemetry", active="exact",
                                            style={"color": "#fff"})),
                    dbc.NavItem(dbc.NavLink("Strategy Simulator", href="/strategy", active="exact",
                                            style={"color": "#fff"})),
                    dbc.NavItem(dbc.NavLink("Season Analysis", href="/season", active="exact",
                                            style={"color": "#fff"})),
                ],
                navbar=True,
                className="ms-auto",
            ),
        ],
        fluid=True,
    ),
    color=FERRARI_COLORS["black"],
    dark=True,
    sticky="top",
    style={
        "borderBottom": f"3px solid {FERRARI_COLORS['primary_red']}",
        "padding": "8px 0",
    },
)

app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),
        NAVBAR,
        dbc.Spinner(
            html.Div(id="page-content", style={"padding": "20px 30px"}),
            color=FERRARI_COLORS["primary_red"],
            type="border",
            fullscreen=False,
            spinner_style={"width": "3rem", "height": "3rem", "marginTop": "20vh"},
        ),
    ],
    style={
        "backgroundColor": FERRARI_COLORS["dark_bg"],
        "minHeight": "100vh",
        "fontFamily": "'Segoe UI', 'Roboto', 'Helvetica Neue', sans-serif",
        "color": FERRARI_COLORS["white"],
    },
)


def run_dashboard() -> None:
    """Launch the Dash development server."""
    # Import callbacks to register them
    import dashboard.callbacks  # noqa: F401
    app.run(host=DASH_HOST, port=DASH_PORT, debug=DASH_DEBUG)


if __name__ == "__main__":
    run_dashboard()
