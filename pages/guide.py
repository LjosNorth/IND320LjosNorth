"""Guide to the controls and variables used across the app."""

import streamlit as st


class GuidePage:
    """Plain-language reference for every control on the site."""

    def renderShared(self) -> None:
        st.markdown(
            """
**Area type** chooses the geography: `EL` = the five Norwegian price areas
(NO1–NO5), `NO` = the whole country, `VASS` = the three catchment areas.

**Area number** picks one area within that type (1–5 for EL, 1–3 for VASS).
The pair is stored as the *selected region* and is shared by every page.

**Time period** is the month range used by a page’s plots, tables or maps.
Pages that offer it write the shared period, so the forecast can train on the
same window.

**Clicking a map polygon** selects that area, thickens its outline and stores
it. That is why the area selector on another page may already be filled in.

The app keeps two shared values: `selectedRegion` (`omrType`, `omrnr`) and
`selectedPeriod` (`start`, `end`). Changing one here updates the pages that
read it.

A map click is applied **once**. After it sets the area you can still change
the area type or number with the radios on the same page; a rerun does not
restore the old click.
"""
        )

    def renderExplore(self) -> None:
        with st.expander("Home"):
            st.markdown(
                """
**Area type pills (Electricity / ALL NORWAY / Water Areas)** switch the
overview map between the price areas, the single Norway outline and the water
areas. Colours are categorical identities, not values.

The map is a simple overview: click a polygon to set the shared region. The
**Data sources** expander explains what is fetched live and what is served
from MongoDB.
"""
            )

        with st.expander("Maps"):
            st.markdown(
                """
**Show** decides what the map colour means:

- **Price areas** — five categorical colours, one per EL area.
- **Water areas** — three categorical colours, one per VASS area.
- **Weather property** — a numeric choropleth: each EL area is shaded by an
  aggregated weather value.

**Weather property** is the variable being aggregated: temperature (weekly
mean, °C), precipitation (weekly total, mm) or wind speed (weekly mean, m/s).

**Aggregation period** is the month range over which that property is
averaged/summed. Changing it recolours the map and updates the shared period.

The **close-up** shows only the selected polygon, auto-zoomed. The
**statistics** column shows the latest filling, capacity, filled volume and,
in weather mode, the selected area’s aggregate for the same period.
"""
            )

        with st.expander("Reservoir Figures"):
            st.markdown(
                """
**Area type / area number** choose the reservoir area for the plot, table and
map.

**Choose range of time** is the month interval used by all three views.

**Select what columns to display** picks one series or *All Columns*. Columns
are rescaled to 0–1 before plotting so they can share an axis; use the table
for the original units.

The right-hand **map** shows the mean filled degree over the selected months.
The monotone rose scale runs from low (dark) to high (light); the selected area
is outlined. The **Plot / Table** tabs switch between the time series and the
LineChartColumn overview.
"""
            )

        with st.expander("Transmission"):
            st.markdown(
                """
**Pick a connection** chooses one interconnector (towards and away from
Norway). **Pick a year** selects a completed hydrological year, October to
September; the current incomplete year is hidden.

**Choose which months to display** controls the line plot only. The pie chart
always uses the whole selected year.

The **pie** compares yearly import and export totals in MWh (15-minute MW
samples × 0.25 h). The **line plot** shows daily mean flow in MW, split into
the two directions.
"""
            )

    def renderAnalysis(self) -> None:
        with st.expander("Reservoir Analysis"):
            st.markdown(
                """
**Seasonal smoother** (odd, default 13) sets how many weeks the STL seasonal
component is smoothed over. Larger values give a smoother, slower-changing
seasonal curve.

**Trend smoother** (odd, default 53, must exceed the season length) smooths the
long-term component. Larger values reveal only slower trends.

**Robust** down-weights outliers when fitting STL, useful when the filling
series has abrupt events.

**Window length** (default 52 weeks) is the segment length used by the
spectrogram. Longer windows resolve frequency better but time worse.

**Overlap** (default 0.5) is the fraction shared by neighbouring windows.
More overlap gives a smoother time axis at the same frequency resolution.
"""
            )

        with st.expander("Weather Analysis"):
            st.markdown(
                """
Both tabs start with a **property** selector: temperature (default),
precipitation or wind. Plot titles, axes and metric units follow it.

**σ** is the width of the SPC band in robust standard deviations. Larger σ
flags fewer outliers.

**Cutoff days** is the DCT high-pass cutoff. Cycles longer than this are
removed before estimating the SPC band; 30 days keeps the seasonal cycle out
of the outlier test.

**Contamination** is the expected share of anomalies given to LOF. Larger
values flag more days.

**n neighbours** is the LOF neighbourhood size. Smaller values make the
anomaly decision more local and more sensitive to noise.

The **weather map** uses the same property and a month range; it aggregates
that property per area using a mean (temperature, wind) or sum
(precipitation). This page is intentionally limited to the **2024** weather
archive, so the analyses and the map describe one complete year rather than
mixing seasons from 2015–2025.
"""
            )

        with st.expander("Correlation"):
            st.markdown(
                """
**Weather property** is one of temperature, precipitation or wind.

**Reservoir variable** is either the **filled degree** level (dominated by the
seasonal cycle) or the **weekly change** in filled degree (better for
short-term weather effects).

**Weather lead** shifts the weather series ahead by 0–12 weeks. A positive
lead asks whether weather *earlier* is associated with filling *now*; 0 compares
the same week.

**Window length** is the rolling window used for each Pearson correlation.
Short windows react quickly but are noisy; long windows are smooth and mostly
capture seasonality.

**r** runs from −1 to +1: negative means the two move oppositely, zero means no
linear relationship, positive means they move together. Read the rolling line
and its variability, not just the last value.
"""
            )

    def renderForecast(self) -> None:
        st.markdown(
            """
**Resolution** chooses weekly or monthly training and forecasting. Weekly is
the default: more forecast points and, on average, better scores.

**Use shared time frame** trains on the month range selected on Maps or
Reservoir Figures. It is disabled until a period exists; the fit end is the
last observed week/month at or before the map end.

**Training history** is the number of periods the model learns from. More
history can help but makes training slower.

**Forecast horizon** is how many periods ahead are predicted.

**Animate forecast rollout** is off by default. When on, the chart starts at
week 1 and the Play button/slider reveal the remaining weeks; the band is
revealed with it.
"""
        )

        st.markdown(
            """
#### Advanced model settings

**Extra regressors** add optional external inputs: weather (weekly
temperature, precipitation and wind from MongoDB) and currency (EUR/NOK and
USD/NOK from Norges Bank). They are lagged one week so only past information is
used, and the last known value is held constant over the horizon. They are off
by default; backtests were worse with them.

**Backtest from a past origin** trains only up to an older week so the forecast
can be compared with observed values; this is what enables MAE/RMSE.

**Forecast origin** is the last week/month the model is allowed to see.

**p (AR)** — number of past filling values used directly. Higher captures
persistence but risks overfitting.

**d (I)** — differencing order. `1` models week-to-week changes instead of the
level; needed for a trending/seasonal series.

**q (MA)** — number of past forecast errors used.

**sp / sd / sq** — the same ideas for the seasonal part: seasonal
autoregression, seasonal differencing and seasonal moving average. `m` is 52
weeks or 12 months.

**10–90% quantile band** fits two extra quantile-loss models and shades the
10th–90th percentile range. It is conservative rather than a strict calibrated
confidence interval; mean width is roughly 15–18 pp.
"""
        )

    def renderGlossary(self) -> None:
        st.markdown(
            """
**Filled degree (%)** — how full the reservoirs are relative to capacity.

**Weekly change (pp)** — difference in filled degree from the previous week,
in percentage points.

**Capacity / filled volume (TWh)** — total energy capacity and the energy
currently stored.

**Temperature (°C), precipitation (mm), wind speed (m/s)** — the three weather
properties; weekly values are means except precipitation, which is a sum.

**Pearson r** — linear correlation between two series in a window (−1 to +1).

**Lag / lead (weeks)** — how far the weather series is shifted relative to
filling; positive means weather leads.

**MAE / RMSE (pp)** — average absolute error and root-mean-square error in
percentage points. Lower is better; RMSE penalises large misses more.

**STL** — Seasonal-Trend decomposition using LOESS: observed = trend +
seasonal + residual.

**Spectrogram** — power by frequency over time; bright bands are recurring
cycles.

**DCT/SPC** — a high-pass DCT removes long cycles; robust SPC bounds flag
outliers.

**LOF** — Local Outlier Factor: flags points that are isolated relative to
their neighbours.

**SNARIMAX orders** — `p,d,q` for the regular part and `sp,sd,sq` for the
seasonal part; see the forecast section above.

**Live vs curated data** — filling and currency are fetched live; weather and
transmission are curated snapshots in MongoDB; area geometry is local GeoJSON.
"""
        )

    def renderPage(self) -> None:
        st.set_page_config(
            page_title="Guide",
            page_icon=":material/help:",
            layout="wide",
        )

        st.title("Guide")
        st.caption(
            "What every control and variable on the site means, and how to read "
            "the outputs."
        )

        shared, explore, analysis, forecast, glossary = st.tabs(
            ["Shared selectors", "Explore", "Analysis", "Forecast", "Glossary"]
        )
        with shared:
            self.renderShared()
        with explore:
            self.renderExplore()
        with analysis:
            self.renderAnalysis()
        with forecast:
            self.renderForecast()
        with glossary:
            self.renderGlossary()

    def run(self) -> None:
        self.renderPage()


if __name__ == "__main__":
    try:
        GuidePage().run()
    except Exception as error:
        st.error(error)
