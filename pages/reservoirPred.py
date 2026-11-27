"""Reservoir filling prediction page.

Trains River's SNARIMAX model on recent Magasinstatistikk history for one
region and forecasts the coming weeks or months. The same page can re-run a
past origin as a backtest, so the forecast can be compared with what was
actually published afterwards.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.areaSelect import areaSelector
from utils.dataLoaders import load_magazine_data_api
from utils.fillingsForecast import (
    DEFAULT_HORIZON,
    DEFAULT_HISTORY,
    DEFAULT_ORDER,
    DEFAULT_SEASONAL_ORDER,
    forecast_fillings,
    load_magasin,
)
from utils.plotTheme import AXIS, GOLD, MAUVE, TEXT, THEME, apply_theme


@st.cache_data(show_spinner="Training the SNARIMAX model…")
def cached_forecast(
    region: str,
    history: int,
    horizon: int,
    resolution: str,
    sources: tuple[str, ...],
    origin: str | None,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int],
    intervals: bool,
) -> pd.DataFrame:
    """Cache the trained forecast so widget changes do not retrain."""
    return forecast_fillings(
        region,
        history=history,
        horizon=horizon,
        resolution=resolution,
        sources=sources,
        origin=origin,
        order=order,
        seasonal_order=seasonal_order,
        intervals=(0.1, 0.9) if intervals else None,
    )


class ReservoirPrediction:
    """Forecast the filling degree for a reservoir region."""

    def renderControls(
        self,
    ) -> tuple[
        str,
        int,
        int,
        str,
        tuple[str, ...],
        str | None,
        tuple[int, int, int],
        tuple[int, int, int],
        bool,
        bool,
    ]:
        """Render all inputs and return the forecast arguments."""
        magasin = load_magazine_data_api()

        col1, col2 = st.columns([1, 3])
        with col1:
            areaType, areaNr = areaSelector(magasin, "prediction")
            region = "NO" if areaType == "NO" else f"{areaType}{areaNr}"
            label = (
                "Norway total" if areaType == "NO" else f"{areaType} area {areaNr}"
            )
            st.caption(f"Forecasting {label}")

        with col2:
            resolution = st.pills(
                "Resolution",
                ["weekly", "monthly"],
                default="weekly",
                selection_mode="single",
                key="predResolution",
            )
            if resolution is None:
                st.stop()

            isWeekly = resolution == "weekly"
            minHistory, maxHistory, stepHistory = (
                (104, 520, 52) if isWeekly else (36, 300, 12)
            )
            maxHorizon, stepHorizon = (52, 2) if isWeekly else (24, 3)

            period = st.session_state.get("selectedPeriod")
            # If a shared period appears for the first time, default the
            # link on. The marker lets a later manual "off" stick.
            linkKey = "predLinkPeriod"
            if period is not None and "predLinkInitialised" not in st.session_state:
                st.session_state[linkKey] = True
                st.session_state["predLinkInitialised"] = True

            toggleArgs = dict(
                disabled=period is None,
                key=linkKey,
                help=(
                    "Train on the months selected on the Maps page or the "
                    "Reservoir Figures time slider."
                ),
            )
            if linkKey not in st.session_state:
                toggleArgs["value"] = period is not None
            linked = st.toggle("Use shared time frame", **toggleArgs)
            if period is None:
                linked = False
                st.caption(
                    "No shared period yet — set a month range on Maps or "
                    "Reservoir Figures to enable this."
                )

            origin = None
            if linked:
                start = pd.Timestamp(period["start"])
                end = pd.Timestamp(period["end"])
                if isWeekly:
                    span = max(1, (end - start).days // 7 + 1)
                    # the model needs more than one season (52 weeks)
                    minLinked, maxLinked = 53, 520
                else:
                    span = (
                        (end.year - start.year) * 12
                        + end.month
                        - start.month
                        + 1
                    )
                    minLinked, maxLinked = 13, 300
                history = min(max(span, minLinked), maxLinked)

                # Use the last observed period at or before the map end,
                # rather than the calendar month end.
                series = load_magasin(region)
                if not isWeekly:
                    series = series.resample("ME").last()
                trainingEnd = series.loc[:end].index.max()
                origin = (
                    pd.Timestamp(trainingEnd).strftime("%Y-%m-%d")
                    if pd.notna(trainingEnd)
                    else end.strftime("%Y-%m-%d")
                )

                unit = "weeks" if isWeekly else "months"
                if span < minLinked:
                    historyNote = f", extended to {history} {unit}"
                elif span > maxLinked:
                    historyNote = f", truncated to {history} {unit}"
                else:
                    historyNote = f" ({history} {unit})"
                st.caption(
                    f"Training window linked to shared period: "
                    f"{start:%Y-%m} → {end:%Y-%m}{historyNote}"
                )
                horizon = st.slider(
                    "Forecast horizon (periods)",
                    min(stepHorizon, DEFAULT_HORIZON),
                    maxHorizon,
                    value=min(DEFAULT_HORIZON, maxHorizon),
                    step=stepHorizon,
                )
            else:
                option1, option2 = st.columns(2)
                history = option1.slider(
                    "Training history (periods)",
                    minHistory,
                    maxHistory,
                    value=min(DEFAULT_HISTORY, maxHistory),
                    step=stepHistory,
                )
                horizon = option2.slider(
                    "Forecast horizon (periods)",
                    min(stepHorizon, DEFAULT_HORIZON),
                    maxHorizon,
                    value=min(DEFAULT_HORIZON, maxHorizon),
                    step=stepHorizon,
                )

            animate = st.toggle(
                "Animate forecast rollout",
                value=False,
                help=(
                    "Start at the first forecast week and reveal the rest "
                    "with Play."
                ),
            )

            with st.expander("Advanced model settings"):
                sources = st.multiselect(
                    "Extra regressors",
                    ["weather", "currency"],
                    default=[],
                    help=(
                        "Weather needs the MongoDB weather collection, currency "
                        "needs the Norges Bank API. Leave empty to use filling "
                        "history only."
                    ),
                )

                backtest = False
                if not linked:
                    backtest = st.toggle(
                        "Backtest from a past origin",
                        value=False,
                        help=(
                            "Train up to an earlier week and compare the "
                            "forecast with reality."
                        ),
                    )
                    if backtest:
                        series = load_magasin(region)
                        options = [
                            date.strftime("%Y-%m-%d")
                            for date in series.index[-24:]
                        ][::-1]
                        # Pick an origin far enough back that actuals exist
                        # for scoring, instead of the latest week.
                        origin = st.selectbox(
                            "Forecast origin (last observed period)",
                            options,
                            index=min(horizon, len(options) - 1),
                            help="The model only sees data up to this date.",
                        )

                st.caption(
                    "Defaults from the notebook: (p, d, q) = (1, 1, 0) and "
                    "seasonal (sp, sd, sq) = (2, 1, 0)."
                )
                nonSeasonal = st.columns(3)
                p = nonSeasonal[0].selectbox(
                    "p (AR)", [0, 1, 2], index=DEFAULT_ORDER[0]
                )
                d = nonSeasonal[1].selectbox(
                    "d (I)", [0, 1], index=DEFAULT_ORDER[1]
                )
                q = nonSeasonal[2].selectbox(
                    "q (MA)", [0, 1, 2], index=DEFAULT_ORDER[2]
                )

                seasonal = st.columns(3)
                sp = seasonal[0].selectbox(
                    "sp (seasonal AR)",
                    [0, 1, 2],
                    index=DEFAULT_SEASONAL_ORDER[0],
                )
                sd = seasonal[1].selectbox(
                    "sd (seasonal I)",
                    [0, 1],
                    index=DEFAULT_SEASONAL_ORDER[1],
                )
                sq = seasonal[2].selectbox(
                    "sq (seasonal MA)",
                    [0, 1, 2],
                    index=DEFAULT_SEASONAL_ORDER[2],
                )

                showIntervals = st.toggle(
                    "10–90% quantile band",
                    value=True,
                    help=(
                        "Lower/upper bands from River's quantile loss "
                        "(10th-90th percentile)."
                    ),
                )

            order = (p, d, q)
            seasonalOrder = (sp, sd, sq)
            if p == 0 and q == 0 and sp == 0 and sq == 0:
                st.error(
                    "Choose at least one AR or MA term "
                    "(p, q, sp or sq)."
                )
                st.stop()

        return (
            region,
            int(history),
            int(horizon),
            resolution,
            tuple(sources),
            origin,
            order,
            seasonalOrder,
            showIntervals,
            animate,
        )

    @staticmethod
    def historyFrame(
        region: str, history: int, resolution: str, origin: str | None
    ) -> pd.Series:
        """Training data cut at the origin, in the chosen resolution."""
        series = load_magasin(region)
        if resolution == "monthly":
            series = series.resample("ME").last()

        end = pd.Timestamp(origin) if origin is not None else series.index.max()
        return series.loc[:end].tail(history)

    @staticmethod
    def forecastFigure(
        region: str,
        result: pd.DataFrame,
        shown: pd.Series,
        horizon: int,
        resolution: str,
        origin: str | None,
        animate: bool = False,
    ) -> go.Figure:
        """Observed history, prediction and (for a backtest) the actuals."""
        unit = "weeks" if resolution == "weekly" else "months"
        plotEnd = 1 if animate else len(result)

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=shown.index,
                y=shown * 100,
                mode="lines",
                name="Observed",
                line=dict(color=GOLD, width=1.6),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=result["date"].iloc[:plotEnd],
                y=result["prediction"].iloc[:plotEnd] * 100,
                mode="lines",
                name="Forecast",
                line=dict(color=MAUVE, width=2.4),
            )
        )

        hasBand = {"lower", "upper"}.issubset(result.columns)
        if hasBand:
            bandX = list(result["date"].iloc[:plotEnd])
            bandUpper = list(result["upper"].iloc[:plotEnd] * 100)
            bandLower = list(result["lower"].iloc[:plotEnd] * 100)
            fig.add_trace(
                go.Scatter(
                    x=bandX + bandX[::-1],
                    y=bandUpper + bandLower[::-1],
                    fill="toself",
                    fillcolor="rgba(192, 122, 148, 0.18)",
                    line=dict(width=0),
                    hoverinfo="skip",
                    name="10–90% band",
                )
            )

        # Shade the forecast span so the prediction is easy to spot.
        fig.add_vrect(
            x0=result["date"].iloc[0],
            x1=result["date"].iloc[-1],
            fillcolor=MAUVE,
            opacity=0.07,
            line_width=0,
            layer="below",
        )

        known = result.dropna(subset=["actual"])
        if not known.empty:
            fig.add_trace(
                go.Scatter(
                    x=known["date"],
                    y=known["actual"] * 100,
                    mode="lines+markers",
                    name="Actual (backtest)",
                    line=dict(color=TEXT, width=1.6, dash="dot"),
                    marker=dict(color=TEXT, size=5),
                )
            )

        if origin is not None:
            fig.add_vline(
                x=pd.Timestamp(origin),
                line=dict(color=AXIS, width=1, dash="dot"),
            )

        # One frame per forecast week so Play reveals the prediction.
        frames = []
        if animate:
            for step in range(1, len(result) + 1):
                frameData = [
                    go.Scatter(
                        x=result["date"].iloc[:step],
                        y=result["prediction"].iloc[:step] * 100,
                        mode="lines",
                        name="Forecast",
                        line=dict(color=MAUVE, width=2.4),
                    )
                ]
                frameTraces = [1]

                if hasBand:
                    frameX = list(result["date"].iloc[:step])
                    frameUpper = list(result["upper"].iloc[:step] * 100)
                    frameLower = list(result["lower"].iloc[:step] * 100)
                    frameData.append(
                        go.Scatter(
                            x=frameX + frameX[::-1],
                            y=frameUpper + frameLower[::-1],
                            fill="toself",
                            fillcolor="rgba(192, 122, 148, 0.18)",
                            line=dict(width=0),
                            hoverinfo="skip",
                            name="10–90% band",
                        )
                    )
                    frameTraces.append(2)

                frames.append(
                    go.Frame(
                        name=str(step),
                        data=frameData,
                        traces=frameTraces,
                    )
                )
            fig.frames = frames

        title = f"{region} filling forecast — {horizon} {unit} ahead"
        if origin is not None:
            title = f"{region} filling forecast from {origin} — {horizon} {unit} ahead"

        updatemenus = []
        sliders = []
        if animate:
            updatemenus = [
                dict(
                    type="buttons",
                    direction="left",
                    x=0.0,
                    y=-0.18,
                    xanchor="left",
                    yanchor="top",
                    showactive=False,
                    buttons=[
                        dict(
                            label="▶ Play",
                            method="animate",
                            args=[
                                None,
                                dict(
                                    frame=dict(duration=140, redraw=True),
                                    fromcurrent=True,
                                    transition=dict(duration=0),
                                ),
                            ],
                        ),
                        dict(
                            label="❚❚ Pause",
                            method="animate",
                            args=[
                                [None],
                                dict(
                                    frame=dict(duration=0, redraw=False),
                                    mode="immediate",
                                    transition=dict(duration=0),
                                ),
                            ],
                        ),
                    ],
                )
            ]
            sliders = [
                dict(
                    active=0,
                    currentvalue=dict(prefix=f"Forecast {unit}: "),
                    pad=dict(t=25),
                    len=0.85,
                    x=0.15,
                    steps=[
                        dict(
                            label=str(step),
                            method="animate",
                            args=[
                                [str(step)],
                                dict(
                                    mode="immediate",
                                    frame=dict(duration=0, redraw=True),
                                    transition=dict(duration=0),
                                ),
                            ],
                        )
                        for step in range(1, len(frames) + 1)
                    ],
                )
            ]

        fig.update_layout(
            title=dict(text=title, y=0.98, yanchor="top"),
            template=THEME,
            height=560 if animate else 520,
            hovermode="x unified",
            margin=dict(l=50, r=20, t=100, b=110 if animate else 45),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
            ),
            updatemenus=updatemenus,
            sliders=sliders,
        )
        fig.update_xaxes(title_text="Date")
        fig.update_yaxes(title_text="Filled degree (%)")
        apply_theme(fig)

        return fig

    def renderForecast(self) -> None:
        """Controls, cached forecast, chart, metrics and tables."""
        (
            region,
            history,
            horizon,
            resolution,
            sources,
            origin,
            order,
            seasonalOrder,
            showIntervals,
            animate,
        ) = self.renderControls()

        try:
            result = cached_forecast(
                region,
                history,
                horizon,
                resolution,
                sources,
                origin,
                order,
                seasonalOrder,
                showIntervals,
            )
        except Exception as error:
            st.error(f"Could not train the forecast model: {error}")
            if sources:
                st.info("Try again without the extra regressors.")
            return

        shown = self.historyFrame(region, history, resolution, origin)
        unit = "weeks" if resolution == "weekly" else "months"

        if showIntervals and not {"lower", "upper"}.issubset(result.columns):
            st.info(
                "The quantile band could not be fitted for this setting; "
                "showing the point forecast only."
            )

        st.plotly_chart(
            self.forecastFigure(
                region,
                result,
                shown,
                horizon,
                resolution,
                origin,
                animate=animate,
            ),
            width="stretch",
            theme=None,
        )
        if animate:
            st.caption(
                "Press ▶ Play or drag the slider to reveal the forecast "
                "week by week."
            )

        known = result.dropna(subset=["actual"])
        errors = (known["prediction"] - known["actual"]) * 100

        lastObserved = shown.iloc[-1] * 100
        endPrediction = result["prediction"].iloc[-1] * 100

        metricColumns = st.columns(2 if errors.empty else 4)
        metricColumns[0].metric("Last observed", f"{lastObserved:.1f} %")
        metricColumns[1].metric(
            f"In {horizon} {unit}",
            f"{endPrediction:.1f} %",
            f"{endPrediction - lastObserved:+.1f} pp",
        )
        if errors.empty:
            st.caption(
                "MAE and RMSE appear once the forecast overlaps observed data: "
                "turn on **Backtest from a past origin** above."
            )
        else:
            metricColumns[2].metric("MAE", f"{errors.abs().mean():.1f} pp")
            metricColumns[3].metric(
                "RMSE", f"{(errors**2).mean() ** 0.5:.1f} pp"
            )

        start = shown.index[0].strftime("%Y-%m-%d")
        end = shown.index[-1].strftime("%Y-%m-%d")
        caption = f"{region} · trained on {len(shown)} {unit} ({start} → {end})"
        if not errors.empty:
            caption += f" · {len(known)} forecast {unit} compared"
        st.caption(caption)
        st.caption(
            f"Model orders: p={order[0]}, d={order[1]}, q={order[2]} · "
            f"seasonal sp={seasonalOrder[0]}, sd={seasonalOrder[1]}, "
            f"sq={seasonalOrder[2]}"
        )

        if {"lower", "upper"}.issubset(result.columns):
            bandWidth = (result["upper"] - result["lower"]).mean() * 100
            st.caption(
                f"10–90% quantile band · mean width {bandWidth:.1f} pp"
            )

        with st.expander("How to read MAE and RMSE"):
            st.markdown(
                """
                **MAE** (mean absolute error) is the average miss in
                percentage points of filling degree. An MAE of 6 pp means
                the prediction is typically 6 percentage points away from
                the published value.

                **RMSE** (root mean squared error) penalises large misses
                more because the errors are squared before averaging. It is
                never lower than MAE; a large gap between the two means the
                model is usually close but occasionally misses badly.

                Quick guide for weekly filling degree:

                - **< 5 pp** — strong, close to normal seasonal variation
                - **5–10 pp** — fair, useful as a trend estimate
                - **10–20 pp** — rough, direction only
                - **> 20 pp** — unreliable, treat as a weak hint

                These scores only say how well the model reproduced the
                past. Compare them with a naive forecast (repeating the last
                observed value) to judge whether the model actually adds
                value.
                """
            )

        tableData = {
            "date": result["date"].dt.strftime("%Y-%m-%d"),
            "prediction (%)": (result["prediction"] * 100).round(1),
        }
        if {"lower", "upper"}.issubset(result.columns):
            tableData["lower (%)"] = (result["lower"] * 100).round(1)
            tableData["upper (%)"] = (result["upper"] * 100).round(1)
        tableData["actual (%)"] = (result["actual"] * 100).round(1)
        table = pd.DataFrame(tableData)
        with st.expander("Forecast data"):
            st.dataframe(table, hide_index=True, width="stretch")

        with st.expander("About the model"):
            st.markdown(
                "Predictions use River's `SNARIMAX`. The ARIMA and seasonal "
                "orders are chosen under **Model orders** (defaults p=1, d=1, "
                "q=0 and sp=2, sd=1, sq=0, with m=52 for weekly data or m=12 "
                "for monthly data). The target is the Magasinstatistikk "
                "filling degree from NVE. Optional weather and currency "
                "regressors are lagged one period so only past information "
                "is used. The 10–90% quantile band comes from River's "
                "`optim.losses.Quantile` (10th/90th percentile models), "
                "centred on the point forecast."
            )
            if sources:
                st.caption(f"Active extra regressors: {', '.join(sources)}")

    def renderPage(self) -> None:
        """Render the page structure."""
        st.set_page_config(
            page_title="Reservoir prediction",
            page_icon=":material/online_prediction:",
            layout="wide",
        )
        st.title("Reservoir filling forecast")
        self.renderForecast()

    def run(self) -> None:
        """Run the page."""
        self.renderPage()


if __name__ == "__main__":
    try:
        ReservoirPrediction().run()
    except Exception as error:
        st.error(error)
