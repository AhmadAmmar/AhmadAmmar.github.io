# %% [markdown]
# # Air, air quality and smog, from the ground and from space
#
# This notebook explains what air is, what pollutes it, how the air quality index is calculated, why smog builds
# up in winter, and how to look at it with open data: satellites (Sentinel-5P, MODIS), a weather reanalysis (ERA5),
# fire detections (FIRMS) and ground monitors (OpenAQ). Every figure is followed by a short section on **how to read
# it**, because reading a scientific map or chart is a skill of its own.
#
# The examples use South Asia, where the winter smog of the Indo-Gangetic Plain is one of the largest air pollution
# events on Earth, but every cell works for any place: change the coordinates.
#
# **You need:** a free Google Earth Engine account and a Cloud project (https://earthengine.google.com), and for the
# ground-monitor section a free OpenAQ API key (https://explore.openaq.org/register). Libraries: `earthengine-api`
# talks to Earth Engine; `numpy` and `pandas` hold numbers and tables; `matplotlib` and `cartopy` draw charts and
# maps; `requests` calls web APIs.

# %%
import importlib.util, subprocess, sys
for pkg in ("earthengine-api", "cartopy"):
    if importlib.util.find_spec(pkg.replace("earthengine-api", "ee")) is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], check=True)
import os
import datetime as dt
import numpy as np
import pandas as pd
import requests
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import ee

PROJECT = os.environ.get("EE_PROJECT", "your-cloud-project")      # put your own Earth Engine project here
try:
    ee.Initialize(project=PROJECT)
except Exception:
    ee.Authenticate(); ee.Initialize(project=PROJECT)
plt.rcParams.update({"figure.dpi": 100, "font.size": 9})
TODAY = dt.date.today()
print("Earth Engine ready; today is", TODAY)

# %% [markdown]
# # 1. What air is
#
# Dry air is 78 % nitrogen, 21 % oxygen and 0.9 % argon by volume. Everything else is a **trace gas**: carbon
# dioxide about 0.042 %, and the pollutants below in parts per billion. Air also carries **aerosol**: tiny solid or
# liquid particles (dust, smoke, sea salt, soot, and droplets formed from gases).
#
# Weather happens in the **troposphere**, the lowest 10 to 16 km. Its lowest part, a few hundred metres to a few
# kilometres deep, is the **boundary layer**: the air stirred by the ground's heating and friction. What is emitted at
# the surface is mixed through the boundary layer. The deeper it is, the more the pollution is diluted.
#
# | Pollutant | What it is | Main sources | Why it matters |
# |---|---|---|---|
# | PM2.5 | Particles under 2.5 µm (a hair is about 70 µm) | Burning of all kinds, traffic, industry, dust, and gases that condense | Reaches deep into the lungs and blood; the main driver of the health burden |
# | PM10 | Particles under 10 µm | Dust, construction, roads, plus PM2.5 | Airways |
# | NO₂ | Nitrogen dioxide | Hot combustion: engines, power plants | Lungs; forms ozone and nitrate particles |
# | SO₂ | Sulphur dioxide | Coal and oil with sulphur, smelters, brick kilns | Lungs; forms sulphate particles |
# | CO | Carbon monoxide | Incomplete burning: crop fires, stoves, old engines | Blocks oxygen in blood |
# | O₃ | Ozone near the ground | Made in sunlight from NOx and organic gases | Lungs; crops |
#
# **Primary** pollutants are emitted directly (soot, NO₂ from an exhaust). **Secondary** pollutants form in the air
# (ozone; ammonium nitrate and sulphate particles). In winter smog a large part of PM2.5 is secondary.

# %% [markdown]
# # 2. The air quality index is a scale, not a measurement
#
# An **air quality index (AQI)** turns a concentration into a number and a colour that people can act on. Each
# country has its own. The US EPA index is a piecewise straight line between **breakpoints**: within a band, the index
# rises linearly with concentration. The overall AQI is the highest of the pollutants' sub-indices, so on smoggy days
# it is almost always PM2.5. The PM2.5 breakpoints below are those revised by the EPA in 2024.

# %%
PM25_BREAKS = [  # (C_low, C_high, I_low, I_high, name, colour), PM2.5 24-hour mean in ug m-3
    (0.0, 9.0, 0, 50, "Good", "#00e400"), (9.1, 35.4, 51, 100, "Moderate", "#ffff00"),
    (35.5, 55.4, 101, 150, "Unhealthy for sensitive groups", "#ff7e00"), (55.5, 125.4, 151, 200, "Unhealthy", "#ff0000"),
    (125.5, 225.4, 201, 300, "Very unhealthy", "#8f3f97"), (225.5, 500.0, 301, 500, "Hazardous", "#7e0023")]


def aqi_pm25(c):
    """US EPA AQI for a 24-hour PM2.5 mean (ug m-3), truncated to 0.1 as the EPA does."""
    c = np.floor(c * 10) / 10
    for lo, hi, ilo, ihi, name, col in PM25_BREAKS:
        if lo <= c <= hi:
            return round((ihi - ilo) / (hi - lo) * (c - lo) + ilo)
    return 500 if c > 500 else np.nan


conc = np.linspace(0, 400, 801)
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.plot(conc, [aqi_pm25(c) for c in conc], color="k")
for lo, hi, ilo, ihi, name, col in PM25_BREAKS:
    ax.axhspan(ilo, ihi, color=col, alpha=0.35, lw=0)
    ax.text(395, (ilo + ihi) / 2, name, ha="right", va="center", fontsize=7)
ax.axvline(15, ls=":", color="b"); ax.text(17, 20, "WHO 24-hour guideline (15)", color="b", fontsize=7)
ax.set_xlabel("PM2.5, 24-hour mean (µg m⁻³)"); ax.set_ylabel("US AQI"); ax.set_xlim(0, 400); ax.set_ylim(0, 500)
ax.set_title("From PM2.5 concentration to the US air quality index")
plt.show()
print({c: aqi_pm25(c) for c in (8, 30, 60, 150, 300)})

# %% [markdown]
# **Reading the figure.** The x-axis is what an instrument measures (micrograms of particles per cubic metre of
# air, averaged over 24 hours); the y-axis is the index. The line is steep at low concentrations and flatter at high
# ones: going from 0 to 9 µg m⁻³ uses 50 index points, while going from 225 to 500 µg m⁻³ uses 200. So the AQI is not
# proportional to pollution: an AQI of 300 is not "twice" an AQI of 150 in particles (about 225 against 56 µg m⁻³,
# four times). Note also that the WHO guideline (15 µg m⁻³) already sits in the "Moderate" band: "Moderate" is not
# healthy. When you compare cities, compare concentrations, not index values, and check which country's index is used.

# %% [markdown]
# # 3. Why smog builds up in winter: the boundary layer
#
# On a clear winter night the ground cools fast and the air touching it becomes colder than the air above: a
# **temperature inversion**. Cold air under warm air is stable, so it does not rise and mix. The boundary layer may
# shrink to 100 to 300 m, and the same emissions are packed into a much smaller volume. Wind is usually weak. The ERA5
# reanalysis (ECMWF) gives the **boundary layer height** every hour on a 0.25° grid; we read it for Lahore.

# %%
LAHORE = ee.Geometry.Point([74.34, 31.55])


def blh_hourly(start, end, pt=LAHORE):
    c = ee.ImageCollection("ECMWF/ERA5/HOURLY").filterDate(start, end).select(["boundary_layer_height", "temperature_2m", "u_component_of_wind_10m", "v_component_of_wind_10m"])
    f = c.map(lambda i: ee.Feature(None, i.reduceRegion(ee.Reducer.first(), pt, 27830)).set("t", i.date().millis()))
    d = pd.DataFrame(ee.FeatureCollection(f).getInfo()["features"]).properties.apply(pd.Series)
    d["time"] = pd.to_datetime(d.t, unit="ms") + pd.Timedelta(hours=5)           # Pakistan time, UTC+5
    d["wind"] = np.hypot(d.u_component_of_wind_10m, d.v_component_of_wind_10m)
    return d


winter, summer = blh_hourly("2024-12-10", "2024-12-14"), blh_hourly("2024-06-10", "2024-06-14")
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.plot(winter.time.dt.hour + 24 * (winter.time.dt.day - 10), winter.boundary_layer_height, label="10–13 December 2024")
ax.plot(summer.time.dt.hour + 24 * (summer.time.dt.day - 10), summer.boundary_layer_height, label="10–13 June 2024")
ax.set_xlabel("Hours from midnight on the 10th (Pakistan time)"); ax.set_ylabel("Boundary layer height (m)")
ax.set_xticks(range(0, 97, 12)); ax.legend(frameon=False); ax.set_title("Lahore: the mixing layer by day and night, winter against summer (ERA5)")
plt.show()
print("median height, winter %.0f m, summer %.0f m" % (winter.boundary_layer_height.median(), summer.boundary_layer_height.median()))

# %% [markdown]
# **Reading the figure.** Each line rises in the late morning, when the sun heats the ground and turbulence lifts the
# mixing layer, and collapses at sunset. Compare the two seasons at the same hour: in June the afternoon peak reaches a
# few kilometres; in December it may barely reach several hundred metres, and at night the layer is a few tens to a
# couple of hundred metres deep. With the same emissions, a layer ten times shallower holds roughly ten times the
# concentration. This is why winter smog is a weather event as much as an emissions event, and why the worst hours are
# at night and early morning. ERA5 is a model constrained by observations, at 25 km: it gives the regional picture, not
# what happens in one street.

# %% [markdown]
# # 4. Seeing pollution from space: what a satellite actually measures
#
# **Sentinel-5P** carries **TROPOMI**, a spectrometer that measures sunlight scattered back from the Earth in
# ultraviolet to shortwave infrared, once a day around 13:30 local time, in pixels of about 5.5 × 3.5 km. Each gas
# absorbs light at its own wavelengths, so from the depth of those absorption lines a retrieval estimates how many
# molecules are in the **column** of air between the satellite and the ground. Units: mol m⁻² (moles per square metre
# of ground). Multiply by Avogadro's number, 6.022 × 10²³, and divide by 10⁴ for molecules cm⁻², the unit common in
# papers.
#
# A column is **not** a surface concentration. A column of NO₂ counts molecules at all heights; most NO₂ is near the
# ground because it lives only hours, so the column follows surface NO₂ reasonably well. Particles are different (next
# section). Clouds hide the ground, so cloudy days have no value: averages are over clear days only.
#
# Below: mean tropospheric NO₂ for one month of the smog season and one monsoon month, on a 0.1° grid.

# %%
REGION = [60, 5, 98, 37]                       # west, south, east, north
GRID = {"dimensions": {"width": 380, "height": 320}, "crsCode": "EPSG:4326",
        "affineTransform": {"scaleX": 0.1, "shearX": 0, "translateX": 60, "shearY": 0, "scaleY": -0.1, "translateY": 37}}


def grid(img):
    """Download an Earth Engine image as a numpy array on the 0.1 degree grid; masked cells become NaN."""
    a = ee.data.computePixels({"expression": img.toFloat(), "fileFormat": "NUMPY_NDARRAY", "grid": GRID})
    a = a[a.dtype.names[0]].astype(float)
    a[~np.isfinite(a)] = np.nan
    return a


def no2(month_start):
    s = ee.Date(month_start)
    return (ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_NO2").filterDate(s, s.advance(1, "month"))
            .select("tropospheric_NO2_column_number_density").mean().multiply(1e6))    # umol m-2


def show(ax, a, title, cmap="magma_r", vmin=None, vmax=None, label=""):
    ax.set_extent([60, 98, 5, 37], ccrs.PlateCarree())
    im = ax.imshow(a, extent=[60, 98, 5, 37], origin="upper", transform=ccrs.PlateCarree(), cmap=cmap,
                   vmin=vmin if vmin is not None else np.nanpercentile(a, 2), vmax=vmax if vmax is not None else np.nanpercentile(a, 98))
    ax.add_feature(cfeature.COASTLINE, lw=0.4); ax.add_feature(cfeature.BORDERS, lw=0.3)
    ax.set_title(title, fontsize=9); plt.colorbar(im, ax=ax, shrink=0.7, label=label)


last = TODAY.year - 1 if TODAY.month < 12 else TODAY.year
win, mon = grid(no2(f"{last}-11-01")), grid(no2(f"{last}-07-01"))
fig, axs = plt.subplots(1, 2, figsize=(12, 4.5), subplot_kw={"projection": ccrs.PlateCarree()})
show(axs[0], win, f"Tropospheric NO₂, November {last}", vmin=0, vmax=60, label="µmol m⁻²")
show(axs[1], mon, f"Tropospheric NO₂, July {last}", vmin=0, vmax=60, label="µmol m⁻²")
plt.show()

# %% [markdown]
# **Reading the figure.** Both maps use the **same colour scale** (0 to 60 µmol m⁻²); always check this before
# comparing two maps, because software sets each map's scale separately unless told otherwise. Dark means more NO₂.
# Look for three things. First, **points**: compact dark dots are cities and large power plants, because NO₂ lives only
# hours and stays near its source. Second, **a band**: in November the plain from Pakistani Punjab to Bangladesh is dark
# as a whole. Third, **the season**: July is lighter almost everywhere. Two causes act together: in summer the deep
# mixing layer and strong sunlight destroy NO₂ faster (its lifetime is shorter), and the monsoon's clouds leave fewer
# clear days. A lighter map does not by itself mean lower emissions. White areas have no valid retrievals (cloud, or
# outside the swath).

# %% [markdown]
# # 5. Particles from space: aerosol optical depth
#
# **Aerosol optical depth (AOD)** measures how much the particles in the whole column dim sunlight at one wavelength
# (here 550 nm, green). AOD 0.1 is clean air; above 1 the sun is visibly dimmed. The MODIS **MAIAC** algorithm gives AOD
# at 1 km from the Terra and Aqua satellites. AOD counts **all** particles in the column, whatever their height and
# however much water they have absorbed. So the same AOD can mean very different PM2.5 at nose height: particles packed
# into a 200 m winter layer give far more PM2.5 than the same amount spread over 3 km, and humid air swells particles so
# they dim more light per microgram. Converting AOD to PM2.5 needs the boundary layer height, humidity and ground
# monitors to calibrate.
#
# The **UV aerosol index** from TROPOMI is different again: it is positive only for particles that **absorb** ultraviolet
# light (smoke, desert dust) and near zero or negative for scattering particles (sulphate, sea salt, cloud).

# %%
def monthly(coll, band, scale, month_start):
    s = ee.Date(month_start)
    return ee.ImageCollection(coll).filterDate(s, s.advance(1, "month")).select(band).mean().multiply(scale)


aod = grid(monthly("MODIS/061/MCD19A2_GRANULES", "Optical_Depth_055", 0.001, f"{last}-11-01"))
uvai = grid(monthly("COPERNICUS/S5P/OFFL/L3_AER_AI", "absorbing_aerosol_index", 1, f"{last}-11-01"))
fig, axs = plt.subplots(1, 2, figsize=(12, 4.5), subplot_kw={"projection": ccrs.PlateCarree()})
show(axs[0], aod, f"Aerosol optical depth 550 nm (MAIAC), November {last}", cmap="YlOrBr", vmin=0, vmax=1.2, label="AOD")
show(axs[1], uvai, f"UV absorbing aerosol index (TROPOMI), November {last}", cmap="PuOr_r", vmin=-2, vmax=2, label="index")
plt.show()

# %% [markdown]
# **Reading the figure.** Left: the haze lies along the Indo-Gangetic Plain and is boxed in by the Himalaya to the
# north, which acts as a wall. Right: a **diverging** colour scale (purple negative, white zero, brown positive) is used
# because zero means something here: brown marks absorbing particles (smoke, dust), purple marks scattering or
# cloud-affected pixels. Where the two maps agree (high AOD and positive index) the haze contains smoke or dust; where
# AOD is high but the index is near zero, the particles are mostly scattering ones such as sulphate and nitrate,
# typical of secondary winter smog. The white rectangle over the Arabian Sea in some months is missing MAIAC data, not
# clean air. Always ask of a blank area: no pollution, or no data?

# %% [markdown]
# # 6. Fires: counting hot spots
#
# Satellites detect fires as pixels much hotter than their surroundings in the middle-infrared. **FIRMS** (NASA) gives
# MODIS detections at 1 km. Each detection is a fire burning **at the overpass time** (MODIS Terra about 10:30 and
# Aqua about 13:30 local): a fire lit at 16:00 and out by night is missed. So counts are an index of burning, not a
# total.

# %%
PUNJAB = ee.Geometry.Rectangle([73, 29, 77.5, 32.5])


def fire_count(year):
    c = ee.ImageCollection("FIRMS").filterDate(f"{year}-10-01", f"{year}-12-01").select("confidence")
    n = c.map(lambda i: i.gte(50).selfMask().rename("n").unmask(0)).sum()
    return n.reduceRegion(ee.Reducer.sum(), PUNJAB, 1000, maxPixels=1e9).get("n")


years = list(range(2019, TODAY.year + 1))
counts = ee.List([fire_count(y) for y in years]).getInfo()
fig, ax = plt.subplots(figsize=(6, 3))
ax.bar(years, counts, color="#d7301f")
ax.set_ylabel("fire pixel-days, Oct–Nov"); ax.set_title("FIRMS fire detections over Punjab (both sides of the border)")
if TODAY.month < 12:
    ax.text(years[-1], counts[-1], " so far", fontsize=7, va="bottom")
plt.show()

# %% [markdown]
# **Reading the figure.** Each bar sums the daily detections of October and November, the rice-residue burning season.
# A bar chart suits counts per year; the y-axis starts at zero, as bar charts must, so bar lengths compare honestly.
# The last bar may be incomplete if the season is not over (labelled "so far"). Before reading a fall in detections as
# less burning, ask what else changed: cloud cover, smoke thick enough to hide fires, or burning shifted to hours when
# no satellite passes over.

# %% [markdown]
# # 7. Ground monitors through an API
#
# Satellites see columns; people breathe at the ground. **OpenAQ** gathers ground-monitor data from governments,
# embassies and research networks worldwide and serves it through a web **API** (application programming interface):
# you send a URL with parameters and get back data as JSON. Version 3 needs a free key, sent in a header. Keep keys out
# of notebooks you share: here it is read from an environment variable `OPENAQ_API_KEY`.
#
# Two kinds of instrument appear: **reference monitors** (regulatory instruments, carefully maintained) and **low-cost
# sensors** (cheap optical counters, useful in numbers but biased high in humid air unless corrected). OpenAQ marks
# reference monitors with `isMonitor`.

# %%
KEY = os.environ.get("OPENAQ_API_KEY")
API = "https://api.openaq.org/v3"
if not KEY:
    print("Set OPENAQ_API_KEY to run this section.")
else:
    H = {"X-API-Key": KEY}
    locs = requests.get(f"{API}/locations", params={"coordinates": "31.55,74.34", "radius": 25000, "parameters_id": 2, "limit": 200}, headers=H, timeout=60).json()["results"]
    ref = [l for l in locs if l.get("isMonitor")]
    print(len(locs), "PM2.5 locations within 25 km of Lahore,", len(ref), "reference monitors")
    for l in ref[:5]:
        print(" ", l["name"], "|", (l.get("provider") or {}).get("name"), "|", (l.get("datetimeFirst") or {}).get("utc", "")[:10], "to", (l.get("datetimeLast") or {}).get("utc", "")[:10])

# %%
if KEY and ref:
    sensor = next(s["id"] for s in ref[0]["sensors"] if s["parameter"]["name"] == "pm25")
    start = (TODAY - dt.timedelta(days=365)).isoformat()
    days = requests.get(f"{API}/sensors/{sensor}/days", params={"date_from": start, "date_to": TODAY.isoformat(), "limit": 1000}, headers=H, timeout=60).json()["results"]
    pm = pd.DataFrame({"date": pd.to_datetime([d["period"]["datetimeFrom"]["local"][:10] for d in days]), "pm25": [d["value"] for d in days]})
    fig, ax = plt.subplots(figsize=(9, 3.5))
    for lo, hi, ilo, ihi, name, col in PM25_BREAKS:
        ax.axhspan(lo, hi, color=col, alpha=0.25, lw=0)
    ax.plot(pm.date, pm.pm25, color="k", lw=0.8)
    ax.set_ylim(0, max(300, pm.pm25.quantile(0.99))); ax.set_ylabel("PM2.5, daily mean (µg m⁻³)")
    ax.set_title(f"{ref[0]['name']}: daily PM2.5 over the last 12 months, with US AQI bands")
    plt.show()
    print("days above the WHO guideline: %.0f %%" % (100 * (pm.pm25 > 15).mean()))

# %% [markdown]
# **Reading the figure.** The black line is the measured daily mean; the coloured bands behind it are the AQI
# categories from section 2, so you can read the category of any day directly. Look for the **seasonal shape** (a winter
# hump, a monsoon trough), **spikes** (single days: fireworks, dust storms, fire smoke) and **gaps** (instrument down).
# One monitor describes the air where it stands; a city has many microclimates, and a monitor next to a main road reads
# differently from one in a park. When numbers from different monitors disagree, both can be right.

# %% [markdown]
# # 8. Putting it together, and what to try next
#
# - Pollution seen from space follows **sources** (NO₂ points at cities and power plants), **chemistry** (lifetimes
#   change with season) and **weather** (the winter boundary layer traps it under a lid).
# - A satellite column is a powerful map of where and when, but not a reading of what you breathe; ground monitors
#   are precise but sparse. Science uses both, each checking the other.
# - Indices simplify for the public; analysis uses concentrations.
#
# **Exercises.** (1) Change `LAHORE` to your city and compare its winter and summer boundary layers. (2) Map NO₂ for
# the month of a national holiday or a lockdown and compare it with the same month a year earlier: what changed, and
# what else could explain it? (3) Find the reference monitors near you on OpenAQ and plot a year; read it as in
# section 7. (4) Map SO₂ (`COPERNICUS/S5P/OFFL/L3_SO2`, band `SO2_column_number_density`) and look for isolated dots:
# power plants, refineries, volcanoes.
