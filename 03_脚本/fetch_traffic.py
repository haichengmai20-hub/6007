# -*- coding: utf-8 -*-
"""Fetch Guangzhou traffic speed dataset (Zenodo record 1205229, CC-BY-4.0).

Provenance:
  - Dataset: "Urban Traffic Speed Dataset of Guangzhou, China"
    Chen X., Chen Y., He Z. (Sun Yat-Sen University), 2018, Zenodo.
    DOI: 10.5281/zenodo.1205229  License: CC-BY-4.0
  - File: Data.zip (17,562,786 bytes, md5 9ea898ba4b03043ad5f60d9c7b881c44)
    Contains: traffic_speed_data.csv, day_information_table.csv,
              time_information_table.csv, tensor.mat

Idempotent: skips download if the zip already exists with matching checksum.
Usage: python fetch_traffic.py [--force]
"""
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "01_数据" / "raw"
URL = "https://zenodo.org/records/1205229/files/Data.zip"
MD5 = "9ea898ba4b03043ad5f60d9c7b881c44"
SIZE = 17_562_786

def md5_of(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main(force: bool = False) -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    zpath = RAW / "Data.zip"
    if force or not zpath.exists():
        print(f"downloading {URL} ...")
        req = urllib.request.Request(URL, headers={"User-Agent": "cie6006-group16/1.0"})
        with urllib.request.urlopen(req, timeout=600) as r, open(zpath, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
    size = zpath.stat().st_size
    digest = md5_of(zpath)
    print(f"size={size} (expected {SIZE})  md5={digest} (expected {MD5})")
    if size != SIZE or digest != MD5:
        print("CHECKSUM/SIZE MISMATCH — delete the file and retry")
        return 1
    print("CHECKSUM MATCH")
    exdir = RAW / "Data"
    if force or not (exdir / "Data" / "traffic_speed_data.csv").exists():
        with zipfile.ZipFile(zpath) as z:
            z.extractall(exdir)
        print("extracted ->", exdir)
    for p in sorted(exdir.rglob("*")):
        if p.is_file():
            print(" ", p.relative_to(ROOT), p.stat().st_size)
    return 0

if __name__ == "__main__":
    sys.exit(main("--force" in sys.argv))
