# -*- coding: utf-8 -*-
"""Fetch ERA5 hourly weather for Guangzhou 2016-08-01..2016-09-30 (Open-Meteo).

Provenance:
  - Open-Meteo Historical Weather API (archive-api.open-meteo.com), ERA5 reanalysis.
  - Requested point: latitude 23.1291, longitude 113.2644 (Guangzhou city centre).
    API returns the nearest ERA5 grid cell (23.163443 N, 113.27749 E, elev 17 m).
  - timezone=Asia/Shanghai (utc_offset_seconds=28800): hourly timestamps are LOCAL.
  - Variables (hourly_units): temperature_2m (deg C), precipitation (mm,
    accumulated over the PRECEDING hour), wind_speed_10m (km/h), cloud_cover (%).

Idempotent: skips the request if the JSON already exists. Usage: python fetch_weather.py [--force]
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WDIR = ROOT / "01_数据" / "weather"
OUT = WDIR / "guangzhou_era5_2016-08-01_2016-09-30.json"

PARAMS = {
    "latitude": "23.1291",
    "longitude": "113.2644",
    "start_date": "2016-08-01",
    "end_date": "2016-09-30",
    "hourly": "temperature_2m,precipitation,wind_speed_10m,cloud_cover",
    "timezone": "Asia/Shanghai",
}
URL = "https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(PARAMS)

def main(force: bool = False) -> int:
    WDIR.mkdir(parents=True, exist_ok=True)
    if force or not OUT.exists():
        print("GET", URL)
        req = urllib.request.Request(URL, headers={"User-Agent": "cie6006-group16/1.0"})
        with urllib.request.urlopen(req, timeout=280) as r:
            payload = r.read()
        OUT.write_bytes(payload)
        print("saved ->", OUT, len(payload), "bytes")
    d = json.loads(OUT.read_text(encoding="utf-8"))
    meta = {k: v for k, v in d.items() if k != "hourly"}
    print(json.dumps(meta, indent=2))
    h = d["hourly"]
    print("hours:", len(h["time"]), h["time"][0], "..", h["time"][-1])
    for k in ("temperature_2m", "precipitation", "wind_speed_10m", "cloud_cover"):
        print(f"  {k}: nulls={sum(v is None for v in h[k])}")
    return 0

if __name__ == "__main__":
    sys.exit(main("--force" in sys.argv))
