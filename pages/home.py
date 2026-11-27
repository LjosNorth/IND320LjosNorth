"""
Home page
landing page with the area map and a short welcome
"""

import streamlit as st

from utils.areaSelect import clickedArea, setSelectedRegion
from utils.dataLoaders import load_area_geometries
from utils.MapHelper import deckMaker, legendHtml

ASCII_MAZE = """
        ──┬───────────────┬───┬───────────────┬───────────┐
        S │               │   │               │           │
        │ └─┐ ┌───┐ ──────┘ │ │ ──┐ ┌───────┐ └───────┐ │ │
        │   │ │   │         │     │ │       │         │ │ │
        ├── ├─┘ │ │ ────────┼─┬───┘ ├───┐ ──┼─────┬── │ │ │
        │   │   │ │         │ │     │   │   │     │   │ │ │
        │ ──┘ ┌─┤ ├──────── │ │ ────┘ │ └─┐ │ ──┐ │ ┌─┴─┤ │
        │     │ │ │           │       │   │ │   │   │   │ │
        ├─────┘ │ └─┐ ──────┬─┴───────┴─┐ │ ├── ├───┘ │ │ │
        │       │   │       │           │ │ │   │     │ │ │
        │ ┌───┐ ├─┐ ├────── │ ────────┐ │ │ │ ──┤ │ ┌─┘ │ │
        │ │   │ │ │ │       │         │   │ │   │ │ │     │
        │ │ ──┤ │ │ │ ┌───┐ └─┬────── ├───┘ ├── │ │ └─┬── │
        │ │   │   │ │ │   │   │       │     │   │ │   │   │
        │ │ │ │ ┌─┘ │ │ │ ├───┤ ────┬─┴───┐ │ ┌─┘ ├─┐ └───┤
        │ │ │   │   │ │ │ │   │     │     │ │ │   │ │     │
        │ ├─┴───┘ ┌─┴─┤ │ │ │ │ ┌── │ ──┐ │ │ └─┐ │ ├──── │
        │ │       │   │ │   │ │ │   │   │   │   │   │     │
        │ │ ──────┘ │ │ ├───┘ └─┘ ┌─┘ │ └───┴── └───┘ ┌── │
        │           │   │         │   │               │   E
        └───────────┴───┴─────────┴───┴───────────────┴────
                                                    E = END
                                                  S = START"""


EL_GEOJSON, NO_GEOJSON, VASS_GEOJSON = load_area_geometries()


class HomePage:
    def renderMap(self):
        with st.container(horizontal_alignment="center"):
            areaType = st.pills(
                "Area type",
                ["Electricity Areas", "ALL NORWAY", "Water Areas"],
                default="Electricity Areas",
                selection_mode="single",
                key="homeAreaType",
                label_visibility="collapsed",
                required=True,
            )
        if areaType == "ALL NORWAY":
            geojson = NO_GEOJSON
        elif areaType == "Electricity Areas":
            geojson = EL_GEOJSON
        else:
            geojson = VASS_GEOJSON

        frameType = {
            "Electricity Areas": "EL",
            "ALL NORWAY": "NO",
            "Water Areas": "VASS",
        }[areaType]

        selected = st.session_state.get("selectedRegion", {})
        highlightIndex = None
        if selected.get("omrType") == frameType:
            matches = geojson.index[
                geojson["omrnr"] == selected.get("omrnr")
            ].tolist()
            highlightIndex = int(matches[0]) if matches else None

        deck, _ = deckMaker(
            df=geojson, multiColor=True, highlightIndex=highlightIndex
        )
        st.markdown(
            legendHtml(geojson, labelColumn="name", highlightIndex=highlightIndex),
            unsafe_allow_html=True,
        )
        st.pydeck_chart(
            deck,
            key="homeMap",
            on_select="rerun",
            selection_mode="single-object",
            height=460,
            width="stretch",
        )

    def renderPage(self):
        st.set_page_config(page_title="Home", page_icon=":material/home:", layout="centered")

        clicked = clickedArea("homeMap")
        if clicked:
            setSelectedRegion(*clicked)

        st.title("IND320 project webpage", text_alignment="center")
        st.markdown(
            ":orange-badge[NMBU] :green-badge[Data 2 Decision] :blue-badge[IND320]",
            text_alignment="center",
        )
        st.caption(
            "Reservoir filling, weather, transmission and forecasts for Norway.",
            text_alignment="center",
        )

        self.renderMap()

        st.markdown(
            """
Welcome! This site gathers reservoir, weather and transmission data for
Norway, made for the **IND320 – Data 2 Decision** course at NMBU.

Use the sidebar to explore the site's various visualisations of statistics and analysis.
"""
        )

        # LAST ELEMENT:
        with st.expander("Solve this maze!"):
            st.text(ASCII_MAZE, text_alignment="center", width="stretch")

    def run(self):
        self.renderPage()


if __name__ == "__main__":
    HomePage().run()
