"""Satellite layers for the QGIS book's satellite chapter, clipped to Quetta valley, from public STAC catalogues.

    python prep_satellite.py        (eo environment; writes ../work/sat/*.tif and ../work/sat/sources.json)

Sentinel-2 L2A (Earth Search, AWS): least-cloudy summer and winter scenes; bands B02 B03 B04 B08 (10 m) and B11 B12
(20 m, resampled to 10 m). Copernicus DEM GLO-30 (AWS open data). ESA WorldCover 2021 (AWS open data).
Sentinel-1 RTC (Microsoft Planetary Computer, signed): VV and VH, one summer date.
Area: 66.80-67.25 E, 30.00-30.30 N (Quetta City and the surrounding valley and ranges).
"""
import json
from pathlib import Path

import numpy as np
import pystac_client
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds

OUT = Path(__file__).resolve().parent.parent / "work" / "sat"; OUT.mkdir(parents=True, exist_ok=True)
BBOX = (66.80, 30.00, 67.25, 30.30)
DST_CRS, RES = "EPSG:32642", 10
L, B, R, T = transform_bounds("EPSG:4326", DST_CRS, *BBOX)
W, H = int((R - L) / RES), int((T - B) / RES)
DST_T = rasterio.transform.from_origin(L, T, RES, RES)
src_log = {}


def warp(href, res=RES, resampling=Resampling.bilinear, dtype="float32"):
    """Read a remote COG and warp it onto the common 10 m UTM 42N grid (or a coarser one)."""
    w, h = int((R - L) / res), int((T - B) / res); tr = rasterio.transform.from_origin(L, T, res, res)
    out = np.zeros((h, w), dtype)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"), rasterio.open(href) as s:
        reproject(rasterio.band(s, 1), out, dst_transform=tr, dst_crs=DST_CRS, resampling=resampling)
    return out, tr


def save(name, arr, tr, desc, nodata=None):
    if arr.ndim == 2:
        arr = arr[None]
    with rasterio.open(OUT / name, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=arr.shape[0],
                       dtype=arr.dtype, crs=DST_CRS, transform=tr, compress="deflate", tiled=True, nodata=nodata) as f:
        f.write(arr); f.descriptions = tuple(desc)
    print("wrote", name, arr.shape, flush=True)


def s2(season, dates):
    cat = pystac_client.Client.open("https://earth-search.aws.element84.com/v1")
    items = list(cat.search(collections=["sentinel-2-l2a"], bbox=BBOX, datetime=dates, query={"eo:cloud_cover": {"lt": 10}}).items())
    items = [i for i in items if i.properties.get("s2:mgrs_tile", "") or True]
    by_day = {}
    for i in items:
        by_day.setdefault(i.properties["datetime"][:10], []).append(i)
    # the day whose tiles together have the lowest mean cloud, preferring days with more tiles (full coverage)
    day = min(by_day, key=lambda d: (-len(by_day[d]), sum(i.properties["eo:cloud_cover"] for i in by_day[d]) / len(by_day[d])))
    its = by_day[day]; it = its[0]
    bands = {"B02": "blue", "B03": "green", "B04": "red", "B08": "nir", "B11": "swir16", "B12": "swir22"}
    stack = []
    for b, key in bands.items():
        a = None
        for i in its:                                  # mosaic every tile of that day onto the grid
            x, tr = warp(i.assets[key].href)
            a = x if a is None else np.where(x > 0, x, a)
        stack.append(a)
    arr = (np.stack(stack) / 10000.0 - 0.0).astype("float32")   # Earth Search v1 L2A: offset already applied
    save(f"s2_{season}.tif", arr, DST_T, list(bands))
    src_log[f"s2_{season}"] = {"tiles": [i.id for i in its], "valid_share": float((stack[2] > 0).mean()),"id": it.id, "date": it.properties["datetime"], "cloud": it.properties["eo:cloud_cover"]}


def dem():
    tiles = [f"https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E0{e}_00_DEM/Copernicus_DSM_COG_10_N30_00_E0{e}_00_DEM.tif" for e in (66, 67)]
    a = None
    for t in tiles:
        x, tr = warp(t, 30)
        a = x if a is None else np.where(x > 0, x, a)
    save("dem_glo30.tif", a.astype("float32"), tr, ["elevation_m"], nodata=0)
    src_log["dem"] = {"source": "Copernicus DEM GLO-30, AWS open data", "tiles": tiles}


def worldcover():
    t = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N30E066_Map.tif"
    a, tr = warp(t, RES, Resampling.nearest, "uint8")
    save("worldcover_2021.tif", a, tr, ["class"], nodata=0)
    src_log["worldcover"] = {"source": "ESA WorldCover 2021 v200", "tile": t}


def s1():
    import planetary_computer as pc
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = list(cat.search(collections=["sentinel-1-rtc"], bbox=BBOX, datetime="2025-06-01/2025-08-31").items())
    it = items[0]
    vv, tr = warp(it.assets["vv"].href); vh, _ = warp(it.assets["vh"].href)
    save("s1_rtc_summer.tif", np.stack([vv, vh]).astype("float32"), tr, ["VV", "VH"], nodata=0)
    src_log["s1"] = {"id": it.id, "date": it.properties["datetime"], "orbit": it.properties.get("sat:orbit_state")}


for name, fn in (("s2 summer", lambda: s2("summer", "2025-06-01/2025-09-30")), ("s2 winter", lambda: s2("winter", "2025-12-15/2026-02-28")),
                 ("dem", dem), ("worldcover", worldcover), ("s1", s1)):
    try:
        fn()
    except Exception as e:
        print(name, "FAILED", repr(e)[:300], flush=True)
    (OUT / "sources.json").write_text(json.dumps(src_log, indent=1))
print("done", src_log)
