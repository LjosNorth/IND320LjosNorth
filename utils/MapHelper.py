"""to clean up the home page i do the map logic here"""

import html
import json

import geopandas as gpd
import pandas as pd
import pydeck as pdk

from utils.plotTheme import AXIS as AXIS_HEX
from utils.plotTheme import COLORSCALE, COLORWAY
from utils.plotTheme import PAPER as PAPER_HEX
from utils.plotTheme import TEXT as TEXT_HEX


def hexToRgb(hexColor: str) -> list[int]:
    """Convert '#d4752f' to [212, 117, 47]; pydeck wants 0-255 values."""
    hexColor = hexColor.lstrip("#")
    return [int(hexColor[i : i + 2], 16) for i in (0, 2, 4)]


# ColorScheme for the map (same colours as the rest of the site)
PAPER = hexToRgb(PAPER_HEX)
AXIS = hexToRgb(AXIS_HEX)
CREAM = hexToRgb(TEXT_HEX)


def colorLayers(
    gdf: gpd.GeoDataFrame,
    idPrefix: str = "area",
    alpha: int = 190,
    highlightIndex: int | None = None,
    colors: list[list[int]] | None = None,
) -> list[pdk.Layer]:
    """One GeoJsonLayer per row, each with a different site colour.

    Splitting the frame into one layer per polygon is what makes per-area
    colours (and click selection) possible; a single GeoJsonLayer can only
    have one constant fill colour. The palette cycles through
    ``utils.plotTheme.COLORWAY`` so it always matches the site theme.

    Parameters:
        gdf: GeoDataFrame of the polygons to draw.
        idPrefix: prefix for the layer ids, e.g. ``"area-0"``.
        alpha: fill opacity, 0-255.
        highlightIndex: optional row position (0-based) to draw stronger.
        colors: optional explicit RGB colours, one per row (overrides the
            palette; used for value-based colouring).

    Returns:
        A list of ``pdk.Layer`` ready to pass to ``pdk.Deck(layers=...)``.
    """
    palette = [hexToRgb(color) for color in COLORWAY]
    if colors is not None and len(colors) != len(gdf):
        raise ValueError("colors must contain one entry per row of gdf")

    layers = []
    for i in range(len(gdf)):
        color = colors[i] if colors is not None else palette[i % len(palette)]
        highlighted = highlightIndex is not None and i == highlightIndex
        layers.append(
            pdk.Layer(
                type="GeoJsonLayer",
                # one-row GeoDataFrame -> FeatureCollection, keeps the
                # column values available to the tooltip
                data=json.loads(gdf.iloc[[i]].to_json()),
                id=f"{idPrefix}-{i}",
                pickable=True,
                auto_highlight=True,
                highlight_color=CREAM + [80],
                get_fill_color=color + [230 if highlighted else alpha],
                get_line_color=(CREAM if highlighted else AXIS) + [255],
                line_width_min_pixels=3 if highlighted else 1,
            )
        )
    return layers


def legendHtml(
    gdf: gpd.GeoDataFrame,
    labelColumn: str | None = None,
    highlightIndex: int | None = None,
) -> str:
    """Colour legend matching ``colorLayers(gdf)``, as an HTML string.

    Parameters:
        gdf: the same GeoDataFrame that is passed to ``colorLayers``.
        labelColumn: column with the label to show per polygon.
        highlightIndex: row position to outline like a highlighted layer.

    Returns:
        HTML ready for ``st.markdown(html, unsafe_allow_html=True)``.
    """
    items = []
    for i, row in gdf.reset_index(drop=True).iterrows():
        color = COLORWAY[i % len(COLORWAY)]
        label = html.escape(str(row[labelColumn])) if labelColumn else str(i)
        border = TEXT_HEX if i == highlightIndex else AXIS_HEX
        items.append(
            '<span style="display:inline-flex;align-items:center;gap:6px;'
            'margin:0 18px 8px 0;font-size:0.85rem;">'
            f'<span style="width:12px;height:12px;border-radius:2px;'
            f'background:{color};border:1px solid {border};"></span>'
            f"<span>{label}</span></span>"
        )
    return (
        '<div style="display:flex;flex-wrap:wrap;justify-content:center;">'
        + "".join(items)
        + "</div>"
    )


def colorStops(cmap: list[str] | None = None) -> list[list]:
    """Turn a plain list of hex colours into evenly spaced colourscale stops."""
    if cmap is None:
        return COLORSCALE
    if len(cmap) == 1:
        return [[0.0, cmap[0]]]
    return [[i / (len(cmap) - 1), color] for i, color in enumerate(cmap)]


def scaleColor(
    value: float,
    vmin: float,
    vmax: float,
    stops: list[list] = COLORSCALE,
) -> list[int]:
    """Map a numeric value onto a colourscale (``COLORSCALE`` by default)."""
    if vmax <= vmin:
        position = 0.5
    else:
        position = min(1.0, max(0.0, (float(value) - vmin) / (vmax - vmin)))

    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if position <= p1:
            local = (position - p0) / (p1 - p0) if p1 > p0 else 0.0
            start, end = hexToRgb(c0), hexToRgb(c1)
            return [round(a + (b - a) * local) for a, b in zip(start, end)]
    return hexToRgb(stops[-1][1])


def gradientLegendHtml(
    column: str,
    vmin: float,
    vmax: float,
    stops: list[list] = COLORSCALE,
) -> str:
    """HTML gradient legend for a value-coloured map layer."""
    stops = ", ".join(f"{color} {position * 100:.0f}%" for position, color in stops)
    label = html.escape(column.replace("_", " "))
    return (
        '<div style="max-width:520px;margin:0 auto 10px auto;">'
        '<div style="text-align:center;font-size:0.85rem;margin-bottom:4px;">'
        f"{label}</div>"
        '<div style="height:10px;border-radius:4px;'
        f"border:1px solid {AXIS_HEX};"
        f'background:linear-gradient(90deg,{stops});"></div>'
        '<div style="display:flex;justify-content:space-between;'
        'font-size:0.8rem;">'
        f"<span>{vmin:.1f}</span><span>{vmax:.1f}</span></div></div>"
    )


def deckMaker(
    df: gpd.GeoDataFrame,
    multiColor: bool = True,
    transparency: bool = False,
    transparencyColumn: str | None = None,
    highlightIndex: int | None = None,
    cmap: list[str] | None = None,
    viewState: pdk.ViewState | None = None,
    mapStyle: str | None = None,
) -> tuple[pdk.Deck, str | None]:
    """Build the home map.

    Parameters:
        df: GeoDataFrame with the polygons to draw.
        multiColor: give every polygon its own palette colour.
        transparency: colour polygons by a column value instead, using a
            colourscale and a more transparent fill.
        transparencyColumn: column used when ``transparency`` is True.
        highlightIndex: optional row position to outline as selected.
        cmap: optional list of hex colours for the value scale; defaults to
            ``utils.plotTheme.COLORSCALE``.
        viewState: optional initial camera, e.g. to zoom to one polygon.
        mapStyle: optional basemap style URL; defaults to the blank theme
            style in ``static/map_style.json``.

    Returns:
        ``(deck, legend)``. ``legend`` is the HTML gradient legend for
        transparency mode and ``None`` otherwise.
    """
    legend = None
    stops = colorStops(cmap)

    if transparency:
        if not transparencyColumn or transparencyColumn not in df.columns:
            raise ValueError(
                "transparencyColumn must name a column in the GeoDataFrame"
            )

        values = pd.to_numeric(df[transparencyColumn], errors="coerce")
        if values.notna().sum() == 0:
            raise ValueError(f"{transparencyColumn!r} has no numeric values")

        vmin, vmax = float(values.min()), float(values.max())
        colors = [
            scaleColor(value, vmin, vmax, stops) if pd.notna(value) else PAPER
            for value in values
        ]
        layers = colorLayers(
            df, alpha=160, colors=colors, highlightIndex=highlightIndex
        )
        legend = gradientLegendHtml(transparencyColumn, vmin, vmax, stops)
    elif multiColor:
        layers = colorLayers(df, highlightIndex=highlightIndex)
    else:
        layers = [
            pdk.Layer(
                type="GeoJsonLayer",
                data=df,
                id="base",
                pickable=False,
                auto_highlight=True,
                get_fill_color=PAPER + [150],
                get_line_color=AXIS + [220],
                line_width_min_pixels=1,
            )
        ]

    deck = pdk.Deck(
        layers=layers,
        map_style=mapStyle or "/app/static/map_style.json",
        initial_view_state=viewState
        or pdk.ViewState(latitude=65, longitude=15, zoom=3),
    )
    return deck, legend
