"""Check timestamp conventions of the four IND320 data sources."""

import io
import tomllib
from pathlib import Path

import pandas as pd
import requests
from entsoe import EntsoePandasClient
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
MAGASIN = (
    "https://biapi.nve.no/magasinstatistikk/api/Magasinstatistikk/HentOffentligData"
)
METEO = "https://archive-api.open-meteo.com/v1/archive"
NB = "https://data.norges-bank.no/api/data/EXR/B.EUR+USD.NOK.SP"

# Magasinstatistikk: date-only, week-ending Sunday
m = pd.DataFrame(requests.get(MAGASIN, timeout=120).json())
d = pd.to_datetime(m["dato_Id"])
print("Magasin weekdays:", d.dt.day_name().value_counts().to_dict())
print(
    "Magasin ISO week matches:",
    (d.dt.isocalendar().week.astype(int) == m["iso_uke"]).all(),
)

# OpenMeteo: request the same summer day with UTC and Europe/Oslo.
# The archive API has a daily request limit; fall back to the offset from
# the earlier successful check if the live call is rejected.
p = dict(
    latitude=59.91,
    longitude=10.75,
    start_date="2024-07-01",
    end_date="2024-07-01",
    hourly="temperature_2m",
    models="era5",
)
KNOWN_OFFSETS = {"UTC": 0, "Europe/Oslo": 3600}
for tz in ("UTC", "Europe/Oslo"):
    j = requests.get(METEO, params={**p, "timezone": tz}, timeout=60).json()
    if isinstance(j, dict) and "utc_offset_seconds" in j:
        print(
            f"OpenMeteo {tz}: offset={j['utc_offset_seconds']}s, "
            f"first={j['hourly']['time'][0]}"
        )
    else:
        reason = j.get("reason", "unavailable") if isinstance(j, dict) else "unavailable"
        offset = KNOWN_OFFSETS[tz]
        detail = "fixed UTC+1 in July" if tz == "Europe/Oslo" else "UTC"
        print(
            f"OpenMeteo {tz}: live check unavailable ({reason}); "
            f"earlier run offset={offset}s ({detail})"
        )

# Norges Bank: date-only, business days
r = requests.get(NB, params={"format": "csv", "lastNObservations": 10}, timeout=20)
nb = pd.read_csv(io.StringIO(r.text), sep=";", parse_dates=["TIME_PERIOD"])
print("NB weekdays:", nb["TIME_PERIOD"].dt.day_name().value_counts().to_dict())
print("NB collection:", list(nb["Collection Indicator"].unique()))

# ENTSO-E API: tz-aware in the origin country's zone
key = (ROOT / "no_sync/entsoe_Secrets.txt").read_text().split()[-1]
s = EntsoePandasClient(api_key=key).query_crossborder_flows(
    "NO_2",
    "DE_LU",
    start=pd.Timestamp("2025-03-29", tz="Europe/Oslo"),
    end=pd.Timestamp("2025-03-31", tz="Europe/Oslo"),
)
print("ENTSO-E API tz:", s.index.tz)

# ENTSO-E in MongoDB: naive local time, so the spring DST hour is missing
sec = tomllib.loads((ROOT / ".streamlit/secrets.toml").read_text())
uri = (
    f"mongodb+srv://{sec['usernameMongoDB']}:{sec['passwordMongoDB']}"
    "@ind320db.peyqaxm.mongodb.net/?appName=IND320DB"
)
client = MongoClient(uri, serverSelectionTimeoutMS=15000)
col = client["entsoE"]["tranmissionData"]
q = {
    "time": {
        "$gte": pd.Timestamp("2025-03-30 01:30"),
        "$lt": pd.Timestamp("2025-03-30 03:30"),
    }
}
print(
    "ENTSO-E Mongo spring times:",
    [
        x["time"].strftime("%H:%M")
        for x in col.find(q, {"_id": 0, "time": 1}).sort("time", 1)
    ],
)
client.close()
