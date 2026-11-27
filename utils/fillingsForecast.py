"""Weekly water-magazine filling forecasts with River's SNARIMAX.

Shared by the Oblig 4 notebook and the Streamlit app. The target is the
Magasinstatistikk ``fyllingsgrad`` for one region. Weather (MongoDB) and
currency (Norges Bank) can be added as weekly exogenous regressors.

The function is deliberately small and stateless: it downloads the data it
needs, trains on the requested history and returns a tidy forecast table.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd
from river import linear_model, optim, preprocessing, time_series

from utils.dataLoaders import load_NorgesBank_Data, load_magazine_data_api
from utils.meteo import load_weather

# Magasinstatistikk region -> (omrType, omrnr) and matching weather region.
REGIONS = {
    **{f"EL{i}": ("EL", i) for i in range(1, 6)},
    **{f"VASS{i}": ("VASS", i) for i in range(1, 4)},
    "NO": ("NO", 0),
}
WEATHER_REGION = {
    **{f"EL{i}": f"NO{i}" for i in range(1, 6)},
    **{f"VASS{i}": f"VASS{i}" for i in range(1, 4)},
    "NO": "NO",
}

# Best settings found by the notebook tests (see Oblig 4).
DEFAULT_REGION = "EL3"
DEFAULT_HISTORY = 312  # periods (6 years weekly)
DEFAULT_HORIZON = 26  # about six months
DEFAULT_ORDER = (1, 1, 0)  # p, d, q
DEFAULT_SEASONAL_ORDER = (2, 1, 0)  # sp, sd, sq
DEFAULT_SOURCES = ("magasin",)


def load_magasin(region: str = DEFAULT_REGION) -> pd.Series:
    """Return the weekly filling fraction (0-1) for one region."""
    if region not in REGIONS:
        raise ValueError(f"Unknown region {region!r}; use {sorted(REGIONS)}")
    omr_type, omr_nr = REGIONS[region]

    frame = load_magazine_data_api()
    frame = frame[(frame["omrType"] == omr_type) & (frame["omrnr"] == omr_nr)]
    series = (
        frame.set_index("date (y-m-d)")["filled degree"]
        .sort_index()
        .loc[lambda s: ~s.index.duplicated(keep="last")]
        .dropna()
        .astype(float)  # already a fraction of capacity
    )
    return series.rename(region)


def load_exogenous(
    region: str,
    sources: Iterable[str],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    """Return weekly regressors aligned to the Sunday ``start``/``end`` index.

    ``"weather"`` uses the daily MongoDB weather and ``"currency"`` uses the
    Norges Bank EUR/USD rates. ``"magasin"`` is ignored: it is the target.
    """
    if isinstance(sources, str):
        sources = (sources,)
    sources = set(sources) - {"magasin"}
    if not sources:
        return pd.DataFrame(index=pd.date_range(start, end, freq="W-SUN"))

    parts = []

    if "weather" in sources:
        # One extra week of history is needed for the lag/shift below.
        weather = load_weather(
            WEATHER_REGION[region],
            start=(start - pd.Timedelta(weeks=1)).date(),
            end=end.date(),
        )
        if not weather.empty:
            weather = (
                weather.set_index(pd.to_datetime(weather["time"]))
                .resample("W-SUN")
                .agg(
                    temperature_2m=("temperature_2m", "mean"),
                    precipitation=("precipitation", "sum"),
                    wind_speed_10m=("wind_speed_10m", "mean"),
                )
                .rename(
                    columns={
                        "temperature_2m": "temp_C",
                        "precipitation": "precip_mm",
                        "wind_speed_10m": "wind_ms",
                    }
                )
            )
            parts.append(weather)

    if "currency" in sources:
        rates = load_NorgesBank_Data(start=(start - pd.Timedelta(weeks=1)).date())
        rates = rates.resample("W-SUN").mean().rename(
            columns={"EUR": "EUR_NOK", "USD": "USD_NOK"}
        )
        parts.append(rates)

    if not parts:
        return pd.DataFrame(index=pd.date_range(start, end, freq="W-SUN"))

    exog = pd.concat(parts, axis=1).reindex(pd.date_range(start, end, freq="W-SUN"))
    return exog.ffill()


def forecast_fillings(
    region: str = DEFAULT_REGION,
    *,
    history: int = DEFAULT_HISTORY,
    horizon: int = DEFAULT_HORIZON,
    order: tuple[int, int, int] = DEFAULT_ORDER,
    seasonal_order: tuple[int, int, int] = DEFAULT_SEASONAL_ORDER,
    season_length: int | None = None,
    resolution: str = "weekly",
    sources: Iterable[str] = DEFAULT_SOURCES,
    origin: str | pd.Timestamp | None = None,
    intervals: tuple[float, float] | None = None,
) -> pd.DataFrame:
    """Forecast filling for one region.

    Parameters
    ----------
    region : str
        ``EL1``-``EL5``, ``VASS1``-``VASS3`` or ``NO``.
    history, horizon : int
        Number of periods used for training and forecasting.
    order, seasonal_order : tuple
        Non-seasonal ``(p, d, q)`` and seasonal ``(sp, sd, sq)`` orders.
    season_length : int, optional
        Defaults to 52 for weekly and 12 for monthly data.
    resolution : {"weekly", "monthly"}
        Time resolution of the target and regressors.
    sources : iterable of str
        ``"magasin"`` (target) plus optional ``"weather"`` and ``"currency"``.
    origin : str or Timestamp, optional
        Last observed date for a backtest. ``None`` uses the latest week.
    intervals : (float, float), optional
        Quantiles for a prediction band, e.g. ``(0.1, 0.9)``. Adds
        ``lower`` and ``upper`` columns computed with River's
        ``optim.losses.Quantile``.

    Returns
    -------
    pandas.DataFrame
        Columns ``date``, ``prediction``, ``actual`` and, when requested,
        ``lower`` and ``upper``.
    """
    if resolution not in {"weekly", "monthly"}:
        raise ValueError("resolution must be 'weekly' or 'monthly'")
    if isinstance(sources, str):
        sources = (sources,)

    target = load_magasin(region)
    last_observed = target.index.max()
    if origin is not None:
        target = target.loc[:pd.Timestamp(origin)]
    if target.empty:
        raise ValueError(f"No {region} data before origin {origin}")

    if resolution == "monthly":
        target = target.resample("ME").last()
        freq = "ME"
        season_length = season_length or 12
    else:
        freq = "W-SUN"
        season_length = season_length or 52

    train = target.tail(history)
    if len(train) <= season_length:
        raise ValueError("Need more than season_length training periods")

    # Regressors are lagged one period so only past information is used.
    raw_exog = load_exogenous(region, sources, train.index[0], train.index[-1])
    if resolution == "monthly":
        if raw_exog.empty:
            raw_exog = raw_exog.resample("ME").mean()
        else:
            # precipitation is a total, temperature/wind are averages
            aggregation = {
                column: "sum" if "precip" in column.lower() else "mean"
                for column in raw_exog.columns
            }
            raw_exog = raw_exog.resample("ME").agg(aggregation)
    raw_exog = raw_exog.reindex(train.index).ffill()
    exog = raw_exog.shift(1).dropna(axis=1, how="all").fillna(0.0)

    # The forecast may use the regressor value observed at the origin.
    future_x = None
    if not exog.empty:
        latest = raw_exog[exog.columns].iloc[-1].fillna(0.0).to_dict()
        future_x = [latest] * horizon

    dates = pd.date_range(train.index[-1], periods=horizon + 1, freq=freq)[1:]

    def fitForecast(loss=None) -> pd.Series:
        """Train one SNARIMAX variant and return its forecast.

        Quantile (band) models are fitted on levels without differencing and
        with a few extra passes, which keeps the band inside 0-100 % and
        stable; the central forecast keeps the user's chosen orders.
        """
        quantile = loss is not None
        d = 0 if quantile else order[1]
        sd = 0 if quantile else seasonal_order[1]
        regressor = preprocessing.StandardScaler() | linear_model.LinearRegression(
            loss=loss,
            intercept_lr=0.05 if quantile else 0.01,
        )
        model = time_series.SNARIMAX(
            p=order[0],
            d=d,
            q=order[2],
            m=season_length,
            sp=seasonal_order[0],
            sd=sd,
            sq=seasonal_order[2],
            regressor=regressor,
        )

        for _ in range(3 if quantile else 1):
            if exog.empty:
                for value in train:
                    model.learn_one(value)
            else:
                for date, value in train.items():
                    model.learn_one(value, x=exog.loc[date].to_dict())

        forecast = pd.Series(
            model.forecast(horizon, future_x), dtype=float
        ).clip(0.0, 1.0)
        forecast.index = dates
        return forecast

    predictions = fitForecast()

    lower = upper = None
    if intervals is not None:
        try:
            lowQuantile, highQuantile = intervals
            lower = fitForecast(optim.losses.Quantile(lowQuantile))
            upper = fitForecast(optim.losses.Quantile(highQuantile))
            # The quantile models are fitted on levels; make sure the band
            # brackets the point forecast.
            lower = lower.combine(predictions, min)
            upper = upper.combine(predictions, max)
        except Exception:
            # A failed quantile fit should not take the point forecast down.
            lower = upper = None

    # Actual values where they are already known (used for backtesting).
    actual = load_magasin(region).resample(freq).last()
    actual[actual.index > last_observed] = float("nan")

    data = {
        "date": dates,
        "prediction": predictions.to_numpy(),
        "actual": actual.reindex(dates).to_numpy(),
    }
    if lower is not None and upper is not None:
        data["lower"] = lower.to_numpy()
        data["upper"] = upper.to_numpy()

    return pd.DataFrame(data)


def backtest_fillings(
    region: str,
    origin: str | pd.Timestamp,
    **kwargs,
) -> dict[str, float]:
    """Score one past origin with MAE/RMSE in percentage points."""
    result = forecast_fillings(region, origin=origin, **kwargs)
    known = result.dropna(subset=["actual"])
    error = known["prediction"] - known["actual"]
    return {
        "MAE_pp": float(error.abs().mean() * 100),
        "RMSE_pp": float((error**2).mean() ** 0.5 * 100),
        "weeks": float(len(known)),
    }
