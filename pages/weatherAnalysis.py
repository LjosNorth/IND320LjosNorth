"""This Page is to Display Weather information"""

# import
import pandas as pd
import streamlit as st

from utils.Analysis import dct_spc_outliers, lof_anomalies
from utils.areaSelect import areaSelector, clickedArea, setSelectedRegion
from utils.dataLoaders import (
    WEATHER_PROPERTIES,
    load_area_geometries,
    load_magazine_data_api,
    load_mongoDB_weather_data,
    weatherByArea,
)
from utils.MapHelper import deckMaker

PROPERTY_NAMES = {
    "temperature_2m": "Temperature",
    "precipitation": "Precipitation",
    "wind_speed_10m": "Wind speed",
}


class WeatherAnalysis:
    def __init__(self) -> None:
        self.weather = pd.DataFrame()
        self.region: str = ""
        self.areaType: str = "EL"
        self.areaNr: int = 1

    def rendertab1(self) -> None:

        property = st.pills(
            "Property",
            list(WEATHER_PROPERTIES),
            default="temperature_2m",
            selection_mode="single",
            key="weatherDctProperty",
            format_func=lambda name: PROPERTY_NAMES[name],
        )
        if property is None:
            st.stop()
        variable = PROPERTY_NAMES[property]
        unit = WEATHER_PROPERTIES[property][0]

        option1, option2 = st.columns(2)
        sigma = option1.slider("Pick nr σ", 1, 5, value=3)
        cuttoff = option2.slider("pick cutoff_days", 7, 120, value=30)
        option2.caption("season balancer, normally 30")

        outlierAnalysis = dct_spc_outliers(
            self.weather[property],
            cutoff_days=cuttoff,
            n_sigma=sigma,
            variable=variable,
            unit=unit,
        )
        st.plotly_chart(outlierAnalysis.fig, theme=None)
        metric1, metric2, metric3 = st.columns(3)

        metric1.metric("Outliers:", outlierAnalysis.stats["count"])
        metric2.metric("Share", f"{outlierAnalysis.stats['percent']:.2f} %")
        strongest = outlierAnalysis.stats["strongest_value"]
        metric3.metric(
            "Strongest",
            "—" if strongest is None else f"{strongest:.1f} {unit}",
        )
        st.caption(
            f"Cutoff {outlierAnalysis.stats['cutoff_days']} days · "
            f"robust σ {outlierAnalysis.stats['robust_sigma']:.2f} {unit} · "
            f"{outlierAnalysis.stats['n_sigma']}σ band"
        )

        with st.expander("Full DataFrame"):
            st.dataframe(outlierAnalysis.summary)

    def rendertab2(self) -> None:

        property = st.pills(
            "Property",
            list(WEATHER_PROPERTIES),
            default="temperature_2m",
            selection_mode="single",
            key="weatherLofProperty",
            format_func=lambda name: PROPERTY_NAMES[name],
        )
        if property is None:
            st.stop()
        variable = PROPERTY_NAMES[property]
        unit = WEATHER_PROPERTIES[property][0]

        option1, option2 = st.columns(2)
        contamination = option1.slider(
            "pick contamination", 0.001, 0.5, value=0.01, step=0.001
        )
        option1.caption("how many anomalies")
        neighbors = option2.slider("pick n neighbors", 5, 50, value=20)

        anomalyAnalysis = lof_anomalies(
            self.weather[property],
            contamination=contamination,
            n_neighbors=neighbors,
            variable=variable,
            unit=unit,
        )
        st.plotly_chart(anomalyAnalysis.fig, theme=None)

        metric1, metric2, metric3, metric4 = st.columns(4)
        metric1.metric("Anomalies", anomalyAnalysis.stats["count"])
        metric2.metric("Share", f"{anomalyAnalysis.stats['percent']:.1f} %")
        highest = anomalyAnalysis.stats["highest_value"]
        lowest = anomalyAnalysis.stats["lowest_value"]

        metric3.metric(
            "Highest",
            "—" if highest is None else f"{highest:.1f} {unit}",
        )
        metric4.metric(
            "Lowest",
            "—" if lowest is None else f"{lowest:.1f} {unit}",
        )
        expected = anomalyAnalysis.stats["contamination"] * len(self.weather)
        st.caption(
            f"contamination {anomalyAnalysis.stats['contamination']:.1%} · "
            f"n_neighbors {anomalyAnalysis.stats['n_neighbors']} · "
            f"{len(self.weather)} days · expected ≈ {expected:.1f} anomalies"
        )

        with st.expander("Full DataFrame"):
            st.dataframe(anomalyAnalysis.summary)

    def rendermap(self) -> None:
        """Choropleth of an aggregated weather property for all areas."""
        if self.weather.empty:
            st.info("No weather data to map for this area.")
            return

        labels = {
            "temperature_2m": "temperature",
            "precipitation": "precipitation",
            "wind_speed_10m": "wind speed",
        }
        property = st.pills(
            "Weather property",
            list(WEATHER_PROPERTIES),
            default="temperature_2m",
            selection_mode="single",
            format_func=lambda name: labels[name],
        )
        if property is None:
            return

        unit, how = WEATHER_PROPERTIES[property]
        months = [
            period.strftime("%Y-%m")
            for period in pd.period_range(
                start=self.weather.index.min(),
                end=self.weather.index.max(),
                freq="M",
            )
        ]

        if len(months) > 1:
            selected = st.select_slider(
                "Aggregation period",
                options=months,
                value=(months[0], months[-1]),
            )
        else:
            selected = (months[0], months[0])
            st.caption(f"Only {months[0]} is available")

        start = pd.Period(selected[0], freq="M").start_time.strftime("%Y-%m-%d")
        end = pd.Period(selected[1], freq="M").end_time.strftime("%Y-%m-%d")
        st.caption(
            f"{how.capitalize()} {labels[property]} per area, "
            f"{selected[0]} → {selected[1]}"
        )

        values = weatherByArea(self.areaType, property, start, end)
        el, no, vass = load_area_geometries()
        frame = {"EL": el, "NO": no, "VASS": vass}[self.areaType].copy()
        frame = frame.merge(values, on=["omrType", "omrnr"], how="left")

        matches = frame.index[frame["omrnr"] == self.areaNr].tolist()
        highlightIndex = int(matches[0]) if matches else None

        column = f"{property} ({unit})"
        try:
            deck, legend = deckMaker(
                frame,
                transparency=True,
                transparencyColumn=column,
                highlightIndex=highlightIndex,
            )
        except ValueError as error:
            st.info(str(error))
            return

        st.markdown(legend, unsafe_allow_html=True)
        st.pydeck_chart(
            deck,
            key="weatherMap",
            on_select="rerun",
            height=460,
            width="stretch",
        )

    def renderCol1(self, magasin: pd.DataFrame):
        areaType, areaNr = areaSelector(magasin, "weather")
        self.areaType = areaType
        self.areaNr = areaNr
        if areaType == "NO":
            self.region = "NO"
        elif areaType == "EL":
            self.region = f"NO{areaNr}"
        else:
            self.region = f"VASS{areaNr}"

        label = "Norway total" if areaType == "NO" else f"{areaType} area {areaNr}"
        st.caption(f"Showing {label}")

    def renderCol2(self):
        self.weather = (
            load_mongoDB_weather_data(
                region=self.region,
                startDate="2015-01-01",
                endDate="2025-12-31",
            )
            .set_index("time")
            .sort_index()
        )

        if self.weather.empty:
            st.info(f"No weather data for {self.region}.")
            return

        tab1, tab2 = st.tabs(["Outlier Analysis", "Anomaly Analysis"])
        with tab1:
            self.rendertab1()

        with tab2:
            self.rendertab2()

    def renderPage(self) -> None:
        """render page"""

        magasin = load_magazine_data_api()

        clicked = clickedArea("weatherMap")
        if clicked:
            setSelectedRegion(*clicked)

        col1, col2, col3 = st.columns([0.3, 2, 1.2])
        with col1:
            self.renderCol1(magasin)

        with col2:
            self.renderCol2()

        with col3:
            self.rendermap()

    def run(self) -> None:
        """renders the page"""
        st.set_page_config(
            page_title="Weather Analysis",
            page_icon=":material/partly_cloudy_day:",
            layout="wide",
        )

        self.renderPage()


# ---
if __name__ == "__main__":
    try:
        WeatherAnalysis().run()
    except Exception as e:
        st.error(e)
