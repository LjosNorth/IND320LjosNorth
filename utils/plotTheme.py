"""Shared Plotly theme for the Streamlit site.

The site is themed in ``.streamlit/config.toml`` as a "groovy dark retro 70s"
palette: very dark brown paper, burnt orange accents and warm cream text.
Importing this module registers a matching Plotly template and makes it the
default, so every figure blends with the site instead of standing out as a
white Plotly canvas.
"""

import plotly.graph_objects as go
import plotly.io as pio

# Core colours from .streamlit/config.toml
BACKGROUND = "#1a1410"  # page background
PAPER = "#2a2117"       # cards / figure background
TEXT = "#f5e6d3"        # warm cream text
MUTED = "#c9b49b"       # axis ticks, secondary labels
AXIS = "#b8860b"        # dark goldenrod borders
GRID = "rgba(184, 134, 11, 0.18)"  # faint golden grid lines

# 70s accent colours
ORANGE = "#d4752f"  # primary
GOLD = "#e8a040"    # links / highlight
RUST = "#b5502a"
AVOCADO = "#9aa86a"
TEAL = "#5e8b7e"
MAUVE = "#c07a94"

COLORWAY = [ORANGE, GOLD, AVOCADO, TEAL, MAUVE, RUST, TEXT]

# Dark brown -> burnt orange -> gold -> cream, for heatmaps
COLORSCALE = [
    [0.0, "#14100c"],
    [0.15, PAPER],
    [0.35, "#5c3a20"],
    [0.55, RUST],
    [0.75, ORANGE],
    [0.9, GOLD],
    [1.0, TEXT],
]

# Same scale, flipped, for negative/diverging quantities
COLORSCALE_MINUS = [[1.0 - pos, color] for pos, color in reversed(COLORSCALE)]

THEME = "groovy"


def _axis() -> dict:
    """Axis settings shared by every figure."""
    return dict(
        gridcolor=GRID,
        zerolinecolor=GRID,
        linecolor=AXIS,
        tickfont=dict(color=MUTED),
        title=dict(font=dict(color=TEXT)),
    )


def _theme_layout() -> go.Layout:
    """Layout shared by every figure on the site."""
    return go.Layout(
        colorway=COLORWAY,
        paper_bgcolor=PAPER,
        plot_bgcolor=BACKGROUND,
        font=dict(family="JetBrainsMono Nerd Font, monospace", color=TEXT),
        title=dict(font=dict(color=TEXT, size=18)),
        xaxis=_axis(),
        yaxis=_axis(),
        annotationdefaults=dict(font=dict(color=TEXT)),
        hoverlabel=dict(
            bgcolor=PAPER,
            bordercolor=AXIS,
            font=dict(family="JetBrainsMono Nerd Font, monospace", color=TEXT),
        ),
        legend=dict(
            bgcolor="rgba(42, 33, 23, 0.65)",
            bordercolor=AXIS,
            borderwidth=1,
            font=dict(color=TEXT),
        ),
        modebar=dict(
            bgcolor="rgba(0, 0, 0, 0)",
            color=MUTED,
            activecolor=ORANGE,
        ),
        colorscale=dict(
            sequential=COLORSCALE,
            sequentialminus=COLORSCALE_MINUS,
        ),
    )


def register_theme() -> None:
    """Register the template and make it the Plotly default."""
    pio.templates[THEME] = go.layout.Template(layout=_theme_layout())
    pio.templates.default = THEME


def apply_theme(fig: go.Figure) -> go.Figure:
    """Apply the site theme to one figure and return it."""
    fig.update_layout(template=THEME)
    return fig


register_theme()
