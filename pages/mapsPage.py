"""Maps page: interactive area selection and region statistics."""

import math

import pandas as pd
import pydeck as pdk
import streamlit as st

from utils.areaSelect import clickedArea, setSelectedRegion
from utils.dataLoaders import (
    WEATHER_PROPERTIES,
    load_area_geometries,
    load_magazine_data_api,
    load_mongoDB_weather_data,
    weatherByArea,
)
from utils.MapHelper import deckMaker, legendHtml
from utils.plotTheme import AXIS

MODES = ["Price areas", "Water areas", "Weather property"]

PROPERTY_LABELS = {
    "temperature_2m": "temperature",
    "precipitation": "precipitation",
    "wind_speed_10m": "wind speed",
}

# Dark Carto basemap so the Maps page shows neighbouring countries and sea.
MAP_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"


class MapsPage:
    """One map for area selection, with statistics for the selected area."""

    def __init__(self) -> None:
        self.magasin = load_magazine_data_api()
        el, no, vass = load_area_geometries()
        self.geometries = {"EL": el, "NO": no, "VASS": vass}

    @staticmethod
    def weatherMonths() -> list[str]:
        """Months that exist in the weather archive (fallback: last 12)."""
        try:
            weather = load_mongoDB_weather_data(
                region="NO1", startDate="2000-01-01", endDate="2100-01-01"
            )
        except Exception:
            weather = pd.DataFrame()

        if weather.empty:
            return [
                period.strftime("%Y-%m")
                for period in pd.period_range(
                    end=pd.Timestamp.today(), periods=12, freq="M"
                )
            ]
        return sorted(weather["time"].dt.strftime("%Y-%m").unique())

    @staticmethod
    def defaultPeriod(months: list[str]) -> tuple[str, str]:
        """Start from the shared period when it is inside the archive."""
        period = st.session_state.get("selectedPeriod")
        if period:
            start = pd.Timestamp(period["start"]).strftime("%Y-%m")
            end = pd.Timestamp(period["end"]).strftime("%Y-%m")
            if start in months and end in months:
                return start, end
        return months[0], months[-1]

    def renderControls(self):
        """Colour mode plus the weather property / period controls."""
        mode = st.pills(
            "Show",
            MODES,
            default="Price areas",
            selection_mode="single",
            key="mapsMode",
        )
        if mode is None:
            st.stop()

        property = "temperature_2m"
        start = end = None

        if mode == "Weather property":
            property = st.pills(
                "Weather property",
                list(WEATHER_PROPERTIES),
                default="temperature_2m",
                selection_mode="single",
                key="mapsProperty",
                format_func=lambda name: PROPERTY_LABELS[name],
            )
            if property is None:
                st.stop()

            months = self.weatherMonths()
            if len(months) > 1:
                selected = st.select_slider(
                    "Aggregation period",
                    options=months,
                    value=self.defaultPeriod(months),
                    key="mapsPeriod",
                )
            else:
                selected = (months[0], months[0])
                st.caption(f"Only {months[0]} is available")

            start = pd.Period(selected[0], freq="M").start_time
            end = pd.Period(selected[1], freq="M").end_time
            st.session_state["selectedPeriod"] = {"start": start, "end": end}

        return mode, property, start, end

    def renderMap(self, mode, property, start, end) -> None:
        """Categorical price/water map or weather choropleth."""
        selected = st.session_state.get("selectedRegion", {"omrType": "EL", "omrnr": 1})
        legend = None
        note = None

        if mode == "Water areas":
            frame = self.geometries["VASS"]
            index = self.highlightIndex(frame, selected)
            deck, _ = deckMaker(
                frame,
                multiColor=True,
                highlightIndex=index,
                mapStyle=MAP_STYLE,
            )
            legend = legendHtml(frame, labelColumn="name", highlightIndex=index)
        elif mode == "Price areas":
            frame = self.geometries["EL"]
            index = self.highlightIndex(frame, selected)
            deck, _ = deckMaker(
                frame,
                multiColor=True,
                highlightIndex=index,
                mapStyle=MAP_STYLE,
            )
            legend = legendHtml(frame, labelColumn="name", highlightIndex=index)
        else:
            frame = self.geometries["EL"].copy()
            values = weatherByArea(
                "EL",
                property,
                start.strftime("%Y-%m-%d"),
                end.strftime("%Y-%m-%d"),
            )
            unit, how = WEATHER_PROPERTIES[property]
            column = f"{property} ({unit})"
            frame = frame.merge(values, on=["omrType", "omrnr"], how="left")

            try:
                deck, legend = deckMaker(
                    frame,
                    transparency=True,
                    transparencyColumn=column,
                    highlightIndex=self.highlightIndex(frame, selected),
                    mapStyle=MAP_STYLE,
                )
            except ValueError as error:
                st.info(str(error))
                return
            note = (
                f"{how.capitalize()} {PROPERTY_LABELS[property]} per area, "
                f"{start:%Y-%m} → {end:%Y-%m}"
            )

        st.pydeck_chart(
            deck,
            key="mapsMap",
            on_select="rerun",
            selection_mode="single-object",
            height=520,
            width="stretch",
        )

        # Legend below the map so both map columns start at the same height.
        if legend is not None:
            st.markdown(legend, unsafe_allow_html=True)
        if note is not None:
            st.caption(note)

    @staticmethod
    def highlightIndex(frame: pd.DataFrame, selected: dict) -> int | None:
        """Row position of the shared selection, if it is on this map."""
        matches = frame.index[
            (frame["omrType"] == selected.get("omrType"))
            & (frame["omrnr"] == selected.get("omrnr"))
        ].tolist()
        return int(matches[0]) if matches else None

    @staticmethod
    def viewState(frame: pd.DataFrame) -> pdk.ViewState:
        """Camera that fits one polygon reasonably well."""
        minx, miny, maxx, maxy = frame.total_bounds
        spanX = max(maxx - minx, 0.01)
        spanY = max(maxy - miny, 0.01)
        # rough Web-Mercator fit for a ~500 x 300 px map
        zoomX = math.log2(520 * 360 / (512 * spanX))
        zoomY = math.log2(300 * 180 / (512 * spanY))
        zoom = max(3.0, min(7.5, min(zoomX, zoomY) - 0.2))
        return pdk.ViewState(
            latitude=(miny + maxy) / 2,
            longitude=(minx + maxx) / 2,
            zoom=zoom,
        )

    def renderStats(self, mode, property, start, end) -> None:
        """Filling and weather statistics for the selected area."""
        selected = st.session_state.get("selectedRegion", {"omrType": "EL", "omrnr": 1})
        areaType = selected.get("omrType", "EL")
        areaNr = int(selected.get("omrnr", 1))

        label = "Norway total" if areaType == "NO" else f"{areaType} area {areaNr}"
        st.markdown(f"**{label}**")

        rows = self.magasin[
            (self.magasin["omrType"] == areaType) & (self.magasin["omrnr"] == areaNr)
        ].sort_values("date (y-m-d)")

        if rows.empty:
            st.info("No reservoir data for this area.")
            return

        latest = rows.iloc[-1]
        previous = rows.iloc[-2] if len(rows) > 1 else latest
        change = (latest["filled degree"] - previous["filled degree"]) * 100
        st.metric(
            "Latest filling",
            f"{latest['filled degree'] * 100:.1f} %",
            f"{change:+.1f} pp",
        )
        st.metric("Capacity", f"{latest['capacity_Twh']:.1f} TWh")
        st.metric("Filled volume", f"{latest['fill_Twh']:.1f} TWh")
        st.caption(f"Week of {latest['date (y-m-d)']:%Y-%m-%d}")

        if mode == "Weather property" and start is not None:
            unit, how = WEATHER_PROPERTIES[property]
            column = f"{property} ({unit})"
            values = weatherByArea(
                areaType,
                property,
                start.strftime("%Y-%m-%d"),
                end.strftime("%Y-%m-%d"),
            )
            value = values.loc[values["omrnr"] == areaNr, column]
            if not value.empty and pd.notna(value.iloc[0]):
                st.metric(
                    PROPERTY_LABELS[property].capitalize(),
                    f"{value.iloc[0]:.1f} {unit}",
                )
            st.caption(
                f"{how.capitalize()} {PROPERTY_LABELS[property]} over "
                f"{start:%Y-%m} → {end:%Y-%m}"
            )

    def renderSelectedMap(self) -> None:
        """Close-up map of the currently selected polygon."""
        selected = st.session_state.get("selectedRegion", {"omrType": "EL", "omrnr": 1})
        areaType = selected.get("omrType", "EL")
        areaNr = int(selected.get("omrnr", 1))

        frame = self.geometries.get(areaType)
        if frame is None:
            st.info("No geometry for this area.")
            return
        single = frame[(frame["omrType"] == areaType) & (frame["omrnr"] == areaNr)]
        if single.empty:
            st.info("No geometry for this area.")
            return

        deck, _ = deckMaker(
            single,
            multiColor=True,
            highlightIndex=0,
            viewState=self.viewState(single),
        )
        st.pydeck_chart(
            deck,
            key="selectedAreaMap",
            height=520,
            width="stretch",
        )

    def renderPage(self) -> None:
        """Render the map, selected-area close-up and statistics."""
        st.set_page_config(page_title="Maps", page_icon=":material/map:", layout="wide")

        clicked = clickedArea("mapsMap")
        if clicked:
            setSelectedRegion(*clicked)

        st.title("Maps")
        st.caption(
            "Get a general sense for the geometries we are considering with the webpage. Choose you partition type, region and see it in context and with numbers."
        )

        mode, property, start, end = self.renderControls()

        selected = st.session_state.get("selectedRegion", {"omrType": "EL", "omrnr": 1})
        areaType = selected.get("omrType", "EL")
        areaNr = int(selected.get("omrnr", 1))
        areaLabel = "Norway total" if areaType == "NO" else f"{areaType} area {areaNr}"
        context = f":orange-badge[{mode}] :blue-badge[{areaLabel}]"
        if mode == "Weather property" and start is not None:
            context += (
                f" :green-badge[{PROPERTY_LABELS[property]} {start:%Y-%m}–{end:%Y-%m}]"
            )
        st.markdown(context)

        st.markdown(
            f"""
            <style>
            .st-key-mapsLayout
                [data-testid="stColumn"]:nth-child(2) {{
                border-left: 1px solid {AXIS};
                padding-left: 1.2rem;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

        with st.container(key="mapsLayout"):
            colMap, colSelected, colInfo = st.columns([2, 1.5, 0.8], gap="large")

            with colMap:
                st.markdown("##### Norway overview")
                st.caption("Click a polygon to select it")
                self.renderMap(mode, property, start, end)

            with colSelected:
                st.markdown("##### Selected area")
                st.caption("Close-up of the shared selection")
                self.renderSelectedMap()

            with colInfo:
                st.markdown("##### Statistics")
                st.caption("Latest published values")
                self.renderStats(mode, property, start, end)

        with st.expander("How this page works"):
            st.markdown(
                """
- **Show** chooses what the colour means: Price areas, Water areas or
  a weather property.
- **Weather property** adds a property selector and a month range; the
  colour is the mean temperature, total precipitation or mean wind over
  that period.
- **Clicking a polygon** selects the area, thickens its outline and stores
  the choice for the rest of the app.
- The **period** you pick here is also written to the shared state, so the
  forecast page can link its training window to it.
"""
            )

    def run(self) -> None:
        """Run the page."""
        self.renderPage()


if __name__ == "__main__":
    try:
        MapsPage().run()
    except Exception as error:
        st.error(error)
