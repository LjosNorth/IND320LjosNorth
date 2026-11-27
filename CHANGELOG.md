# Changelog

All notable changes are noted here\
if im a good boy that does what I say I'm going to & remember the changes lol

## [4.0] - 27-11-2026

### Added
- **notebook/oblig4.ipynb**: currency function, timezone investigation, forecast tests and findings, structure sketch, AI-usage note, 411-word LOG draft and Streamlit implementation notes
- **pages/mapsPage.py**: three-column map page with Price/Water/Weather colour modes, month aggregation, selected-area close-up and statistics
- **pages/correlation.py**: sliding-window weather-vs-filling correlation prototype with selectable lag and window length
- **pages/reservoirPred.py**: SNARIMAX forecast interface with selectable orders, exogenous sources, backtest, map-period sync, Plotly rollout animation and an 80% quantile band
- **utils/MapHelper.py** (renamed from `homeMapHelper.py`): deck builder, colour layers, legends, value colouring and optional basemap/view state
- **utils/plotTheme.py**: shared Plotly theme matching the Streamlit colours
- **utils/fillingsForecast.py**: weekly/monthly SNARIMAX forecasts, exogenous weather/currency regressors, backtesting and quantile intervals
- **utils/timezone_check.py**: reproducible checks for the four data sources
- **static/map_style.json**: blank dark map style for the theme
- **pages/guide.py**: plain-language reference for every control and variable, grouped by shared/explore/analysis/forecast/glossary
- shared `st.session_state` for `selectedRegion` and `selectedPeriod`
- weather-property selectors for the DCT/SPC and LOF analyses (temperature default)
- 1° weather backfilled to MongoDB for 2015–2025 (120/131 grid cells; Open-Meteo quota limited the rest)

### Changed
- Transmission year picker now offers only completed October–September years
  (2024–2025 and 2025–2026), hiding the partial current season.
- moved the area selector into a left column on the analysis, weather and prediction pages
- area selectors now seed from and write to the shared selection state
- weather analysis page now has a right-hand weather map
- all page icons switched to Material Symbols
- map click selection stores the region and highlights the clicked polygon
- GeoJSON geometries simplified (0.005°) — EL deck payload ~6.45 MB → ~0.18 MB
- README folder tree and project version updated
- home page introduction and captions rewritten

### Fixed
- map click parsing for pydeck's full GeoJSON feature objects
- stale pydeck selection no longer overwrites the area radios: a click is
  applied once, then the radios can change the region normally
- Weather Analysis is limited to the 2024 archive (analyses and map)
- session-state/widget seeding so selection follows the user across pages
- home page typo
- stale map overview/sidebar icons and the duplicated tables page

### Removed
- `pages/tabularData.py` (merged into Reservoir Figures)
- `pages/settings.py` (unused placeholder)
- `utils/SNARIMAX.py` (unused scratch helper)
- legacy `utils/UserRoles.py`, `utils/decorators.py`, `utils/sessionstatehandler.py`

## [3.0] - 10-11-2026

### Added
- **notebook/Oblig3.ipynb**: weather data, DCT/SPC outliers, LOF anomalies, STL and spectrogram
- **utils/meteo.py**: ERA5 download, grid aggregation and MongoDB upload
- **utils/Analysis.py**: Plotly analysis functions for the weather and reservoir pages
- **reservoir analysis page**: STL and spectrogram tabs
- **weather analysis page**: SPC and LOF tabs
- weather data for all regions in MongoDB

### Changed
- updated Oblig 3 data loading and page structure
- added icons to the analysis pages
- added geopandas for the area shapefiles

### Removed
- placeholder weather page content

## [2.0] - 20-10-2026

### Added
- **notebook/Oblig2.ipynb**: finished
- **uv.lock & pyproject.toml**: now instead of requirements.txt
- **transmission plots page**: with right and left column showing a piechart and line plot
- function to load and cache magasinstatistikk data


### Changed
- dockstrings to start of all py files
- updated plotting to datetime as x axis and split regions to a seperate select
- now pulling data from magasinstatistikk API for tables and plotting, reservoirs.cvs is now no longer in use
- changed the themeing of the streamlit site

### Removed
- **Requirements.txt**: uv.lock has tanken its place
- totally "*removed*" a silly little message from the tables page ;)
