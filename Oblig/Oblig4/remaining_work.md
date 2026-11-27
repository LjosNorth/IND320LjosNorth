# Oblig 4 — status and remaining work

Last reviewed: 2026-11-27, ~18:00.
Reference: `Oblig/Oblig4/task.txt`.

## Snapshot

The Streamlit app is feature-complete and the notebook content is written.
What remains is **reviewing the LOG draft, data completion/verification,
refreshed findings, release steps and the screencast**.

The 1° weather backfill is still running: **20/22 batches** downloaded, the
process has been waiting on Open-Meteo's hourly quota since ~17:09. MongoDB
will stay on the 2024 archive until the job finishes, aggregates and uploads.

## Verified done

- **Theme and plotting** — dark retro theme in `.streamlit/config.toml`;
  every app figure is interactive Plotly using `utils/plotTheme.py`.
- **Navigation** — grouped `st.navigation` with Home, Maps, Correlation,
  Weather and Transmission in the top group, plus a `MagasinStatestikk`
  group (Reservoir Figures, Reservoir Analysis, Reservoir Prediction).
  All page icons are Material Symbols and match the browser tab icons.
- **Shared state** — `st.session_state["selectedRegion"]`
  (`omrType`/`omrnr`) and `["selectedPeriod"]` (`start`/`end`). Area
  selectors on every page seed from it; Home/Maps map clicks and the month
  sliders write it.
- **Maps page** — three columns: overview map, selected-area close-up and
  statistics. Price/Water/Weather colour modes, month aggregation for
  weather, legends, click selection, shared state. Only the overview uses
  the Carto dark basemap; the close-up keeps the blank theme style. The page
  has a title/caption, state badges, column headings and a “How this page
  works” expander.
- **Four map views kept deliberately** — Home (simple overview), Maps
  (control centre), Reservoir Figures (filling context) and Weather Analysis
  (weather context). No consolidation planned.
- **Weather Analysis** — DCT/SPC and LOF tabs with weather-property selectors
  (temperature default; titles, axes and metric units follow the property);
  weather-property map in the right column.
- **Reservoir Figures** — plot + LineChartColumn table (old tables page
  merged) + transparency map of mean filled degree over the selected months;
  writes `selectedPeriod`.
- **Reservoir Analysis** — STL and spectrogram with the area selector in the
  left column.
- **Forecast page** — region/resolution/history/horizon, selectable model
  orders (`p,d,q`, `sp,sd,sq`), exogenous sources, backtest with MAE/RMSE,
  map-timeframe link, Plotly rollout animation (Play/Pause + week slider),
  and an 80% quantile band from `optim.losses.Quantile` with a toggle.
  Cached training with spinner.
- **Correlation prototype** — weather property, reservoir variable,
  lag (0–12 weeks), window (8–52 weeks), rolling Pearson correlation chart
  and summary metrics.
- **Notebook** — currency demo, timezone findings, forecast parameter
  tests/findings, sketch, AI-usage section, links, executed code cells,
  updated sketch text, Streamlit implementation section and a 477-word LOG
  draft for review.
- **Cleanup** — `utils/homeMapHelper.py` → `utils/MapHelper.py`;
  `pages/tabularData.py`, `pages/settings.py` and `utils/SNARIMAX.py`
  removed; home typo fixed; GeoJSON simplified (0.005°) so the EL deck
  payload is ~0.18 MB; README folder tree updated.

## Remaining

### P0 — required for hand-in

1. **Notebook LOG — 477-word draft inserted.**
   Review it, rewrite in your own voice and keep it within 300–500 words;
   the bonus statement is already part of the draft.
2. **State the bonus exercise.** Caching/spinner (“Waiting time”) is
   implemented; the confidence-interval bonus is also implemented. Mention
   both in the log.
3. **After the weather upload: verify and refresh findings.**
   - Verify MongoDB min/max for all regions.
   - Write the **correlation findings** (lag/window behaviour, stability).
   - Re-run the notebook's forecast weather-regressor comparison; current
     numbers depend on the old 2024-only archive.
4. **Release steps.**
   - Commit and push on `Dev`.
   - Add the untracked files:
     `static/`, `pages/{mapsPage,correlation,reservoirPred}.py`,
     `utils/{MapHelper,fillingsForecast,plotTheme,timezone_check}.py`,
     `notebooks/oblig4.ipynb`, `Oblig/Oblig4/`.
   - Commit the deletions and modifications (`pages/settings.py`,
     `pages/tabularData.py`, legacy utils, README, analysis/map pages).
   - Redeploy/boot the Streamlit app and smoke-test it with secrets.
5. **Export the notebook** to PDF/HTML after a full re-run with outputs.
6. **Screencast (10–12 min).** Face cam; 2–4 min page tour, 1–2 min design
   and navigation, 3–5 min code/caching/data transfer, 1–3 min highlights.

### P1 — data and verification

- Finish the weather job (20/22 batches; last two batches + aggregation +
  upload). The desktop watcher will notify.
- Verify per region:
  ```python
  from utils.dataLoaders import load_mongoDB_weather_data
  df = load_mongoDB_weather_data("NO1", startDate="2015-01-01", endDate="2025-12-31")
  print(df["time"].min(), df["time"].max(), len(df))
  ```
- Note that the 1° upload replaces the 0.5° region averages for the years
  present — intentional, but should be stated in the report.
- After upload, confirm the Maps/Weather/Correlation period selectors show
  2015–2025.

### P2 — optional polish

- Hover tooltips on map polygons (area name + value).
- Optional water-area weather view (weather mode currently uses EL areas).
- Quantile-band calibration if time allows (currently conservative).
- Optional: highlight the active navigation group.
- Decide what to do with the root `app.py` scratch file and the generated
  `data/regions/samples/weather/cells_1.csv`.

## Known limitations / risks

- MongoDB weather remains 2024-only until the backfill finishes; the
  correlation page therefore has ~53 weeks of overlap right now.
- Weather Analysis and Correlation now request 2015–2025 and will pick the
  new data up automatically after the upload.
- The quantile band is conservative and not coverage-calibrated (mean width
  around 15–18 pp).
- Home map clicks store the region but do not automatically switch the Home
  `Electricity/Water` pill if the clicked type differs.
- The notebook sketch image is still the planning sketch; the surrounding
  text describes the final structure.
- The weather archive becomes 1° (coarser than the old 0.5°) for the
  downloaded years.
- The Maps overview basemap uses Carto tiles (internet + attribution); the
  other maps use the blank theme style.

## Verification already performed

- All app pages import; full app and individual pages (Home, Maps, Reservoir
  Figures, Weather, Analysis, Prediction, Correlation) run under `AppTest`
  without exceptions.
- Map click → shared selection → other pages tested (EL/VASS/NO), including
  Maps and Weather.
- Maps overview serialises with the Carto basemap; close-up serialises with
  `static/map_style.json`.
- Forecast orders, animation frames, confidence-band on/off and backtest
  mode tested.
- EL deck payload after simplification: ~0.18 MB.
- Notebook JSON valid; markdown edits preserve executed outputs.

## Suggested order

1. Wait for the weather upload, verify MongoDB.
2. Write correlation findings and refresh forecast weather findings.
3. Review/edit the LOG draft (477 words, bonus included) in your own voice.
4. Re-run and export the notebook.
5. Commit/push `Dev`, redeploy, smoke-test.
6. Record the screencast.
