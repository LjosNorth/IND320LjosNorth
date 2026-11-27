"""
plot page, show plots for data about water magazines throughout Norway
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.areaSelect import (
    areaSelector,
    clickedArea,
    filterArea,
    setSelectedRegion,
)
from utils.dataLoaders import load_area_geometries, load_magazine_data_api
from utils.MapHelper import deckMaker, legendHtml
from utils.plotTheme import COLORWAY, apply_theme
from utils.reservoirsSelect import reservoirsSelect

# AREA GEOMETRIES
EL_GEOJSON, NO_GEOJSON, VASS_GEOJSON = load_area_geometries()

# columns that are scaled to 0-1 so they can share one axis
COLUMNS_TO_SCALE = [
    "filled degree",
    "capacity_Twh",
    "fill_Twh",
    "filled degree last week",
    "change in filled degree",
]

# columns shown in the overview table below the plot
TABLE_COLUMNS = [
    "filled degree",
    "capacity_Twh",
    "fill_Twh",
    "filled degree last week",
    "change in filled degree",
]

# columns stored as 0-1 but easier to read as percent in the table
PERCENT_COLUMNS = [
    "filled degree",
    "filled degree last week",
    "change in filled degree",
]

# monotone rose shade scale (base #8d5c5c) for the value-coloured map
MAP_CMAP = [
    "#2b1b1b",
    "#4a2e2e",
    "#6b4545",
    "#8d5c5c",
    "#ad7d7d",
    "#cba7a7",
    "#e7d2d2",
]


class PlotData:
    """class for the plotdata page"""

    def __init__(self):
        # Full dataset is downloaded once and cached in dataLoaders
        self.fullReservoirs = load_magazine_data_api()
        self.fullReservoirs["date (y-m-d)"] = pd.to_datetime(
            self.fullReservoirs["date (y-m-d)"]
        )

        # Columns
        self.fullColumns = [
            "filled degree",
            "capacity_Twh",
            "fill_Twh",
            "filled degree last week",
            "change in filled degree",
            "All Columns",
        ]

        # Date range for the date/month slider options
        min_date = self.fullReservoirs["date (y-m-d)"].min()
        max_date = self.fullReservoirs["date (y-m-d)"].max()
        self.month_options = [
            period.strftime("%Y-%m")
            for period in pd.period_range(start=min_date, end=max_date, freq="M")
        ]

        # Scaled copy used for plotting (same behaviour as part 1)
        self.scaledReservoirs = self.processData(self.fullReservoirs)

        # Filled in by renderCol1
        self.regionToPlot = None
        self.regionTable = None
        self.areaType = None
        self.areaNr = None

        # Filled in by renderCol2, reused by the map in renderCol3
        self.start = None
        self.end = None

    def processData(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Scale the numeric columns to 0-1 so they can share an axis."""
        dataframe = dataframe.copy()
        dataframe["date (y-m-d)"] = pd.to_datetime(dataframe["date (y-m-d)"])
        dataframe = dataframe.sort_values("date (y-m-d)", ascending=False)

        for column in COLUMNS_TO_SCALE:
            min_val = dataframe[column].min()
            max_val = dataframe[column].max()
            if max_val != min_val:
                dataframe[column] = (dataframe[column] - min_val) / (max_val - min_val)

        return dataframe

    def plotData(self, region: pd.DataFrame, column: str, start, end):
        """plotting based on selectbox | columns"""
        if column == "":
            return

        if column == "All Columns":
            self.plotAllColumns(region, start, end)
            return

        reservoirs = reservoirsSelect(
            region, ["date (y-m-d)", column], start=start, end=end
        )
        fig = px.line(
            reservoirs,
            x="date (y-m-d)",
            y=column,
            title="Reservoir Filled Degree Over Time",
            labels={
                "date (y-m-d)": "Date",
                "filled degree": "Filled Degree (%)",
            },
        )
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True, theme=None)

    def plotAllColumns(self, dataframe: pd.DataFrame, start, end):
        """plotting all the columns"""
        columns = [
            "filled degree",
            "fill_Twh",
            "filled degree last week",
            "change in filled degree",
            "capacity_Twh",
        ]
        reservoirs = reservoirsSelect(
            dataframe, ["date (y-m-d)", *columns], start=start, end=end
        )

        colors = COLORWAY[: len(columns)]

        fig = go.Figure()
        for column, color in zip(columns, colors):
            tempFig = px.line(
                reservoirs,
                x="date (y-m-d)",
                y=column,
                color_discrete_sequence=[color],
            )
            for trace in tempFig.data:
                fig.add_trace(trace)

        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True, theme=None)

    def tabularData(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Transpose the data so each column becomes a row."""
        return pd.DataFrame(
            {
                "column": list(dataframe.columns),
                "values": [dataframe[column].tolist() for column in dataframe.columns],
            }
        )

    def showTable(self, start, end):
        """LineChartColumn overview of every column below the plot."""
        if self.regionTable is None or self.regionTable.empty:
            st.info("No data for this area and interval.")
            return

        reservoirs = reservoirsSelect(
            self.regionTable, TABLE_COLUMNS, start=start, end=end
        )
        if reservoirs.empty:
            st.info("No data for this area and interval.")
            return

        # 0-1 -> 0-100 so all sparklines share the 0-100 scale
        for column in PERCENT_COLUMNS:
            if column in reservoirs.columns:
                reservoirs[column] = reservoirs[column] * 100

        st.dataframe(
            self.tabularData(reservoirs),
            column_config={
                "column": st.column_config.TextColumn("Reservoirs"),
                "values": st.column_config.LineChartColumn(
                    "values",
                    width="medium",
                    y_min=0,
                    y_max=100,
                    help="Data for each column in the selected interval",
                ),
            },
        )

    def renderCol1(self):
        """Area type/number radio for both the plot and the table."""
        # empty1, empty2, content = st.columns([1, 1, 1])

        # with content:
        areaType, areaNr = areaSelector(self.fullReservoirs, "plots")
        self.areaType = areaType
        self.areaNr = areaNr
        self.regionToPlot = filterArea(self.scaledReservoirs, areaType, areaNr)
        self.regionTable = filterArea(self.fullReservoirs, areaType, areaNr)

        if areaType == "NO":
            st.caption("Showing Norway total")
        else:
            st.caption(f"Showing {areaType} area {areaNr}")

    def renderCol2(self):
        """Interval slider + column selectbox + plot."""
        st.space()

        # The slider is read BEFORE plotting so the new interval is used
        # immediately instead of on the next rerun.
        selected_range = st.select_slider(
            "Choose range of time",
            options=self.month_options,
            value=(self.month_options[0], self.month_options[-1]),
        )
        start = pd.Period(selected_range[0], freq="M").start_time
        end = pd.Period(selected_range[1], freq="M").end_time
        self.start = start
        self.end = end
        st.session_state["selectedPeriod"] = {"start": start, "end": end}

        tabPlot, tabTable = st.tabs(["Plot", "Table"])

        with tabPlot:
            optionsColumns = st.selectbox(
                "Select what columns to display", self.fullColumns
            )
            self.plotData(self.regionToPlot, optionsColumns, start, end)
        with tabTable:
            self.showTable(start, end)

    def renderCol3(self):
        """Map of the selected area type, shaded by mean filled degree."""
        st.space("medium")

        if self.areaType is None or self.start is None:
            return

        frame = {"EL": EL_GEOJSON, "NO": NO_GEOJSON, "VASS": VASS_GEOJSON}[
            self.areaType
        ].copy()

        areaDF = self.fullReservoirs[
            (self.fullReservoirs["omrType"] == self.areaType)
            & (self.fullReservoirs["date (y-m-d)"] >= self.start)
            & (self.fullReservoirs["date (y-m-d)"] <= self.end)
        ]
        values = (
            areaDF.groupby("omrnr")["filled degree"]
            .mean()
            .mul(100)
            .rename("filled degree (%)")
            .reset_index()
        )
        frame = frame.merge(values, on="omrnr", how="left")

        matches = frame.index[frame["omrnr"] == self.areaNr].tolist()
        highlightIndex = int(matches[0]) if matches else None

        try:
            deck, legend = deckMaker(
                frame,
                transparency=True,
                transparencyColumn="filled degree (%)",
                highlightIndex=highlightIndex,
                cmap=MAP_CMAP,
            )
        except ValueError as error:
            st.info(str(error))
            return

        st.markdown(legend, unsafe_allow_html=True)
        st.caption("Mean filled degree in the selected period")
        st.pydeck_chart(
            deck,
            key="resPlotMap",
            on_select="rerun",
            height=840,
            width="stretch",
        )

    def renderPage(self):
        """reder the structure of the page"""
        st.set_page_config(
            page_title="Reservoir plots",
            page_icon=":material/water_drop:",
            layout="wide",
        )

        clicked = clickedArea("resPlotMap")
        if clicked:
            setSelectedRegion(*clicked)

        col1, col2, col3 = st.columns([0.35, 2, 1.5])

        with col1:
            self.renderCol1()

        with col2:
            self.renderCol2()

        with col3:
            self.renderCol3()

    def run(self):
        """run the page"""
        self.renderPage()


if __name__ == "__main__":
    try:
        PlotData().run()
    except Exception as e:
        st.error(e)
