"""
Loads various data, is called elsewhere to be made use of
"""

import io
from pathlib import Path

import csv
import geopandas as gpd
import pandas as pd
import requests
import streamlit as st
from pymongo import MongoClient

# API column names -> names used by the rest of the app
MAGASIN_RENAME = {
    "dato_Id": "date (y-m-d)",
    "iso_aar": "year",
    "iso_uke": "week",
    "fyllingsgrad": "filled degree",
    "kapasitet_TWh": "capacity_Twh",
    "fylling_TWh": "fill_Twh",
    "neste_Publiseringsdato": "next_PublicizingDate",
    "fyllingsgrad_forrige_uke": "filled degree last week",
    "endring_fyllingsgrad": "change in filled degree",
}

# NVE precipitation regions -> Magasinstatistikk water areas (VASS 1-3)
VASS_AREA_MAP = {"RS": 1, "RØ": 1, "RV": 2, "RM": 3, "RN": 3}


@st.cache_data
def load_area_geometries() -> list[gpd.GeoDataFrame]:
    """Load the NVE area polygons as a [EL, NO, VASS] list of GeoDataFrames.

    Each frame gets standard ``omrType``, ``omrnr`` and ``name`` columns so
    it uses the same area codes as Magasinstatistikk. The water areas are
    built from the NVE precipitation regions: RS+RØ -> VASS1, RV -> VASS2,
    RM+RN -> VASS3.
    """
    ROOT = Path(__file__).resolve().parent.parent
    REGION_DIR = ROOT / "data" / "regions"

    el = gpd.read_file(REGION_DIR / "electricity_areas.geojson")
    el["omrnr"] = el["budomr"].str.extract(r"(\d)").astype(int)
    el["omrType"] = "EL"
    el["name"] = el["budomr"]

    precip = gpd.read_file(REGION_DIR / "precipitation_areas.geojson")
    precip["omrnr"] = precip["REGION"].map(VASS_AREA_MAP)
    vass = precip.dissolve(by="omrnr").reset_index()
    vass["omrType"] = "VASS"
    vass["name"] = "VASS" + vass["omrnr"].astype(str)

    no = el[["geometry"]].dissolve().reset_index(drop=True)
    no["omrType"] = "NO"
    no["omrnr"] = 0
    no["name"] = "Norway total"

    # Simplify slightly for smaller deck payloads at national zoom.
    frames = [el, no, vass]
    for frame in frames:
        frame["geometry"] = frame.geometry.simplify(
            0.005, preserve_topology=True
        )
    return frames


# Weather regions -> Magasinstatistikk area codes
WEATHER_AREAS = {
    "EL": [(1, "NO1"), (2, "NO2"), (3, "NO3"), (4, "NO4"), (5, "NO5")],
    "VASS": [(1, "VASS1"), (2, "VASS2"), (3, "VASS3")],
    "NO": [(0, "NO")],
}

# property -> (unit, aggregation)
WEATHER_PROPERTIES = {
    "temperature_2m": ("°C", "mean"),
    "precipitation": ("mm", "sum"),
    "wind_speed_10m": ("m/s", "mean"),
}


@st.cache_data(show_spinner="Aggregating weather for the map…")
def weatherByArea(
    areaType: str,
    property: str,
    start: str,
    end: str,
) -> pd.DataFrame:
    """Aggregate one weather property per Magasinstatistikk area.

    Returns columns ``omrType``, ``omrnr`` and ``"<property> (<unit>)"``,
    ready to merge onto the geometry from ``load_area_geometries``.
    """
    unit, how = WEATHER_PROPERTIES[property]
    column = f"{property} ({unit})"

    rows = []
    for areaNr, region in WEATHER_AREAS[areaType]:
        data = load_mongoDB_weather_data(
            region=region, startDate=start, endDate=end
        )
        if data.empty:
            value = float("nan")
        elif how == "sum":
            value = float(data[property].sum())
        else:
            value = float(data[property].mean())
        rows.append({"omrType": areaType, "omrnr": areaNr, column: value})

    return pd.DataFrame(rows)


# loading the reservoirs data
@st.cache_data
def load_Reservoirs_cvs():
    """WARN: legacy, use no longer"""
    ROOT = Path(__file__).resolve().parent.parent
    RESERVOIRS_FILE = ROOT / "data" / "reservoirs.csv"
    return pd.read_csv(RESERVOIRS_FILE)


@st.cache_data
def _fetch_magazine_data():
    """Download the full Magasinstatistikk dataset once and cache it.

    The NVE endpoint has no date parameters (they are ignored), so the
    download interval is applied in load_magazine_data_api() below.
    """
    API = (
        "https://biapi.nve.no/magasinstatistikk/api/Magasinstatistikk/HentOffentligData"
    )
    data = requests.get(API, timeout=120).json()
    magasinDF = pd.DataFrame(data).rename(columns=MAGASIN_RENAME)
    magasinDF["date (y-m-d)"] = pd.to_datetime(magasinDF["date (y-m-d)"])
    return magasinDF


def load_magazine_data_api(start=None, end=None):
    """Return Magasinstatistikk data, optionally trimmed to [start, end].

    Parameters:
        start: first date to keep (inclusive), e.g. "2020-01-01"
        end:   last date to keep (inclusive), e.g. "2020-12-31"
    """
    magasinDF = _fetch_magazine_data().copy()

    if start is not None:
        magasinDF = magasinDF[magasinDF["date (y-m-d)"] >= pd.Timestamp(start)]
    if end is not None:
        magasinDF = magasinDF[magasinDF["date (y-m-d)"] <= pd.Timestamp(end)]
    return magasinDF.sort_values("date (y-m-d)").reset_index(drop=True)


@st.cache_data
def load_mongoDB_transmission_data():
    """loads ENTSO_E data from MongoDB"""
    USR = st.secrets["usernameMongoDB"]
    PWD = st.secrets["passwordMongoDB"]
    uri = f"mongodb+srv://{USR}:{PWD}@ind320db.peyqaxm.mongodb.net/?appName=IND320DB"
    client = MongoClient(uri)

    database = client["entsoE"]
    collection = database["tranmissionData"]

    data = pd.DataFrame(list(collection.find()))
    client.close()

    # Mongo adds an ObjectId column that pandas/plotly cannot use
    data = data.drop(columns=["_id"], errors="ignore")
    if "time" in data.columns:
        data["time"] = pd.to_datetime(data["time"])
        data = data.sort_values("time").reset_index(drop=True)

    return data


@st.cache_data
def load_mongoDB_weather_data(
    region: str | None, startDate: str = "2024-01-01", endDate: str = "2024-12-31"
) -> pd.DataFrame:
    """loads Open-Meteo weather data for specified region"""

    if region is None:
        return pd.DataFrame()

    USR = st.secrets["usernameMongoDB"]
    PWD = st.secrets["passwordMongoDB"]
    uri = f"mongodb+srv://{USR}:{PWD}@ind320db.peyqaxm.mongodb.net/?appName=IND320DB"
    client = MongoClient(uri)

    database = client["entsoE"]
    collection = database["weather"]

    query = {
        "region_id": region,
        "time": {
            "$gte": pd.Timestamp(startDate).to_pydatetime(),
            "$lt": (pd.Timestamp(endDate) + pd.Timedelta(days=1)).to_pydatetime(),
        },
    }

    try:
        data = pd.DataFrame(list(collection.find(query, {"_id": 0})))
    finally:  # new toy hype
        client.close()

    if data.empty:
        return data

    if "time" in data.columns:
        data["time"] = pd.to_datetime(data["time"])
        data = data.sort_values("time").reset_index(drop=True)

    return data


@st.cache_data
def load_NorgesBank_Data(
    last: int = 5, start: str | None = None
) -> pd.DataFrame:
    """Download EUR/USD rates against NOK from Norges Bank.

    Parameters:
        last:  number of latest observations per currency (default 5)
        start: first date to download, e.g. "2019-01-01". Overrides ``last``.
    """
    url = "https://data.norges-bank.no/api/data/EXR/B.EUR+USD.NOK.SP"
    params = {"format": "csv"}
    params["startPeriod" if start else "lastNObservations"] = start or last
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), sep=";", parse_dates=["TIME_PERIOD"])
    return df.pivot(index="TIME_PERIOD", columns="BASE_CUR", values="OBS_VALUE")


if __name__ == "__main__":
    df = load_NorgesBank_Data()
    print(df)
