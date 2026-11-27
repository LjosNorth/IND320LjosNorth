"""Prototype sliding-window correlation between weather and reservoir filling.

Weather (daily, MongoDB) is aggregated to weeks and correlated with a
Magasinstatistikk variable using a rolling window and a selectable lag.
This is a first version: the weather archive currently covers 2024 only, so
the rolling correlations are illustrative until more years are uploaded.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.areaSelect import areaSelector
from utils.dataLoaders import (
    WEATHER_PROPERTIES,
    load_magazine_data_api,
    load_mongoDB_weather_data,
)
from utils.plotTheme import MAUVE, MUTED, THEME, apply_theme

PROPERTY_LABELS = {
    "temperature_2m": "Temperature",
    "precipitation": "Precipitation",
    "wind_speed_10m": "Wind speed",
}

FILLING_VARIABLES = {
    "filled degree": "Filled degree",
    "change in filled degree": "Weekly change",
}

# archive range being backfilled into MongoDB at 1 degree resolution
WEATHER_START = "2015-01-01"
WEATHER_END = "2025-12-31"


class CorrelationPage:
    """Rolling correlation of a weather property against filling."""

    def __init__(self) -> None:
        self.magasin = load_magazine_data_api()

    def renderControls(self):
        """Weather property, reservoir variable, lag and window length."""
        option1, option2 = st.columns(2)
        property = option1.pills(
            "Weather property",
            list(WEATHER_PROPERTIES),
            default="temperature_2m",
            selection_mode="single",
            key="corrProperty",
            format_func=lambda name: PROPERTY_LABELS[name],
        )
        variable = option2.pills(
            "Reservoir variable",
            list(FILLING_VARIABLES),
            default="filled degree",
            selection_mode="single",
            key="corrVariable",
            format_func=lambda name: FILLING_VARIABLES[name],
        )
        if property is None or variable is None:
            st.stop()

        option3, option4 = st.columns(2)
        lag = option3.slider(
            "Weather lead (weeks)",
            0,
            12,
            value=0,
            help="Weather is shifted this many weeks ahead of filling.",
        )
        window = option4.slider(
            "Window length (weeks)",
            8,
            52,
            value=13,
            help="Number of weeks used for each correlation value.",
        )
        return property, variable, int(lag), int(window)

    def weeklyFrame(self, areaType, areaNr, property, variable):
        """Weekly weather and filling series for one area."""
        rows = self.magasin[
            (self.magasin["omrType"] == areaType)
            & (self.magasin["omrnr"] == areaNr)
        ]
        filling = (
            rows.set_index("date (y-m-d)")[variable]
            .sort_index()
            .astype(float)
            * 100
        )

        if areaType == "NO":
            region = "NO"
        elif areaType == "EL":
            region = f"NO{areaNr}"
        else:
            region = f"VASS{areaNr}"

        weather = load_mongoDB_weather_data(
            region=region,
            startDate=WEATHER_START,
            endDate=WEATHER_END,
        )
        if weather.empty:
            return region, None, None

        _, how = WEATHER_PROPERTIES[property]
        weather = weather.set_index("time").sort_index()
        weekly = weather[property].resample("W-SUN").agg(how)

        frame = pd.concat(
            [weekly.rename("weather"), filling.rename("filling")],
            axis=1,
            join="inner",
        ).dropna()
        return region, frame, filling

    def renderChart(self, areaType, areaNr, property, variable, lag, window):
        region, frame, _ = self.weeklyFrame(
            areaType, areaNr, property, variable
        )

        if frame is None:
            st.info(f"No weather data for {region}.")
            return

        if len(frame) <= window:
            st.info(
                f"Only {len(frame)} overlapping weeks — choose a shorter "
                "window or add more weather history to MongoDB."
            )
            return

        frame["weather"] = frame["weather"].shift(lag)
        frame = frame.dropna()
        if len(frame) <= window:
            st.info("Not enough overlapping weeks after applying the lag.")
            return

        correlation = frame["weather"].rolling(window).corr(frame["filling"])
        correlation = correlation.dropna()

        title = (
            f"{PROPERTY_LABELS[property]} vs "
            f"{FILLING_VARIABLES[variable].lower()} — "
            f"{lag}w lead, {window}w window"
        )

        fig = go.Figure(
            go.Scatter(
                x=correlation.index,
                y=correlation,
                mode="lines",
                line=dict(color=MAUVE, width=2),
                name="Correlation",
            )
        )
        fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dot"))
        fig.update_layout(
            title=dict(text=title, y=0.98, yanchor="top"),
            template=THEME,
            height=430,
            showlegend=False,
            hovermode="x unified",
            margin=dict(l=50, r=20, t=100, b=45),
        )
        fig.update_xaxes(title_text="Date")
        fig.update_yaxes(title_text="Pearson r", range=[-1.05, 1.05])
        apply_theme(fig)
        st.plotly_chart(fig, width="stretch", theme=None)

        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Latest r", f"{correlation.iloc[-1]:.2f}")
        metric2.metric("Mean r", f"{correlation.mean():.2f}")
        metric3.metric("Weeks compared", f"{len(frame)}")

        st.caption(
            f"{region} · weekly overlap "
            f"{frame.index.min():%Y-%m-%d} → {frame.index.max():%Y-%m-%d} · "
            f"lag {lag} weeks · window {window} weeks"
        )

        if len(frame) < 2 * window:
            st.info(
                "Short overlap: the MongoDB weather archive currently covers "
                "2024 only. Add more years to stabilise the rolling "
                "correlation."
            )

        with st.expander("Aligned weekly data"):
            st.dataframe(
                frame.rename(
                    columns={
                        "weather": PROPERTY_LABELS[property],
                        "filling": FILLING_VARIABLES[variable],
                    }
                ),
                width="stretch",
            )

    def renderPage(self) -> None:
        """Render the correlation prototype."""
        st.set_page_config(
            page_title="Weather correlation",
            page_icon=":material/query_stats:",
            layout="wide",
        )

        col1, col2 = st.columns([0.3, 3])
        with col1:
            areaType, areaNr = areaSelector(self.magasin, "correlation")
            label = (
                "Norway total" if areaType == "NO" else f"{areaType} area {areaNr}"
            )
            st.caption(f"Showing {label}")

        with col2:
            property, variable, lag, window = self.renderControls()
            self.renderChart(areaType, areaNr, property, variable, lag, window)

            with st.expander("How to read this"):
                st.markdown(
                    """
- **r** is the Pearson correlation over each rolling window. It runs
  from −1 (opposite movements) through 0 (no linear relationship) to +1
  (same movements). The sign matters more than small differences.
- **Window length** controls smoothing. Short windows (8–13 weeks) react
  quickly but are noisy and show large swings. Long windows (26–52 weeks)
  are smoother and mainly capture the seasonal pattern.
- **Weather lead** shifts the weather series forward. `0` compares the
  same week; `4` asks whether weather four weeks earlier is associated
  with filling today. A positive lag means weather leads.
- **Filled degree vs weekly change**: the level is dominated by the
  seasonal cycle, so it tends to correlate strongly with temperature.
  The weekly change removes most of that seasonality and is better for
  seeing short-term weather effects.
- Data cover 2015–2025. Correlation is not causation: both variables can
  follow the season, and relationships can change between wet and dry
  years. Read the whole rolling line, not just the latest value.
"""
                )

    def run(self) -> None:
        """Run the page."""
        self.renderPage()


if __name__ == "__main__":
    try:
        CorrelationPage().run()
    except Exception as error:
        st.error(error)
