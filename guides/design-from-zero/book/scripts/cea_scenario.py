"""Zone and surroundings for a City Energy Analyst scenario around Carmel Street, Belfast, from an OpenStreetMap file.

Run:  python cea_scenario.py <street.osm> <dem_utm29.tif> <scenario folder> <const_type>
Buildings with a centroid within 90 m of the centre form the zone (2 storeys, 6 m, built before 1920, multi-residential
use); buildings from 90 m to 250 m are the surroundings. Heights use building:levels where OSM has it.
"""
import os, shutil, sys
import xml.etree.ElementTree as ET
import geopandas as gpd
from shapely.geometry import Polygon, Point

osm, dem, scen, const = sys.argv[1:5]
R = float(sys.argv[5]) if len(sys.argv) > 5 else 90.0          # zone radius (m)
r = ET.parse(osm).getroot()
nodes = {n.get("id"): (float(n.get("lon")), float(n.get("lat"))) for n in r.findall("node")}
rows = []
for w in r.findall("way"):
    tags = {t.get("k"): t.get("v") for t in w.findall("tag")}
    refs = [nd.get("ref") for nd in w.findall("nd")]
    if "building" not in tags or len(refs) < 4 or refs[0] != refs[-1]:
        continue
    lv = tags.get("building:levels", "")
    rows.append({"osm_id": w.get("id"), "levels": int(float(lv)) if lv.replace(".", "").isdigit() else 2,
                 "geometry": Polygon([nodes[i] for i in refs])})
g = gpd.GeoDataFrame(rows, crs="EPSG:4326").to_crs("EPSG:32629")
centre = gpd.GeoSeries([Point(-5.9300, 54.5822)], crs="EPSG:4326").to_crs("EPSG:32629").iloc[0]
d = g.centroid.distance(centre)
zone = g[d <= R].copy().reset_index(drop=True)
sur = g[(d > R) & (d <= 250)].copy().reset_index(drop=True)
zone["name"] = ["B%03d" % i for i in range(len(zone))]
zone["floors_ag"] = zone["levels"]; zone["floors_bg"] = 0; zone["void_deck"] = 0; zone["height_vd"] = 0.0
zone["height_ag"] = 3.0 * zone["levels"]; zone["height_bg"] = 0.0; zone["year"] = 1900
zone["const_type"] = const; zone["use_type1"] = "MULTI_RES"; zone["use_type1r"] = 1.0
zone["use_type2"] = "NONE"; zone["use_type2r"] = 0.0; zone["use_type3"] = "NONE"; zone["use_type3r"] = 0.0
zone["reference"] = "OSM way " + zone["osm_id"]
sur["name"] = ["S%03d" % i for i in range(len(sur))]
sur["floors_ag"] = sur["levels"]; sur["height_ag"] = 3.0 * sur["levels"]; sur["reference"] = "OSM way " + sur["osm_id"]
geo = os.path.join(scen, "inputs", "building-geometry"); os.makedirs(geo, exist_ok=True)
cols = ["name", "floors_ag", "floors_bg", "void_deck", "height_vd", "height_ag", "height_bg", "year", "const_type",
        "use_type1", "use_type1r", "use_type2", "use_type2r", "use_type3", "use_type3r", "reference", "geometry"]
zone[cols].to_file(os.path.join(geo, "zone.shp"))
sur[["name", "floors_ag", "height_ag", "reference", "geometry"]].to_file(os.path.join(geo, "surroundings.shp"))
topo = os.path.join(scen, "inputs", "topography"); os.makedirs(topo, exist_ok=True)
shutil.copy(dem, os.path.join(topo, "terrain.tif"))
print("zone", len(zone), "surroundings", len(sur), "footprint m2", round(zone.area.sum()))
