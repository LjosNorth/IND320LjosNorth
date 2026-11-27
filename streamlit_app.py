"""
Main streamlit loader. Handles init, sidebar and other logic
"""

import streamlit as st

# Pages
pageHome = st.Page("pages/home.py", title="Home", icon=":material/home:")
pageMaps = st.Page("pages/mapsPage.py", title="Maps", icon=":material/map:")
pageCorrelation = st.Page(
    "pages/correlation.py", title="Correlation", icon=":material/query_stats:"
)
pagePlots = st.Page(
    "pages/plotData.py", title="Reservoir Figures", icon=":material/water_drop:"
)
pageTransmission = st.Page(
    "pages/transmissionsPlot.py",
    title="Transmission plots",
    icon=":material/electric_bolt:",
)
pageAnalysisReservoir = st.Page(
    "pages/reservoirAnalysis.py", title="Reservoir Analysis", icon=":material/science:"
)
pageAnalysisWeather = st.Page(
    "pages/weatherAnalysis.py",
    title="Weather Analysis",
    icon=":material/partly_cloudy_day:",
)

pageReservoirPred = st.Page(
    "pages/reservoirPred.py",
    title="Reservoir prediction",
    icon=":material/online_prediction:",
)

pageGuide = st.Page(
    "pages/guide.py",
    title="Guide",
    icon=":material/help:",
)


pages = {
    "": [pageHome, pageMaps, pageGuide, pageTransmission],
    "Weather": [pageAnalysisWeather, pageCorrelation],
    "MagasinStatestikk": [
        pagePlots,
        pageAnalysisReservoir,
        pageReservoirPred,
    ],
}

# make and run sidebar
sidebar = st.navigation(pages, position="sidebar")
sidebar.run()
