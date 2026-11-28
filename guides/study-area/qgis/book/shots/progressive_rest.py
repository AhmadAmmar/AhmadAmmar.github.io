# Chapters 4 to 7 (and the accessibility chapter, now after chapter 7) on the reader's own project, quetta_book.qgz.
# Every layer is made from files in data/raw by the tools the chapters teach. Copy to book/shots/ before use.
# Run inside QGIS (MCP execute_code):  PART = "prep"  (build layers, print numbers), then PART = "all" (shots).
import logging
logging.raiseExceptions = False                     # QuickOSM logs to a closed stream inside QGIS; keep it quiet
SH = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book/shots/"
_pl = open(SH + "plan.py", encoding="utf-8").read()
exec(_pl[:_pl.index("BOOK =")])                     # plan.py imports
exec(open(SH + "progressive.py", encoding="utf-8").read().replace('print(go(globals().get("PART", "ch00_ch02")))', ""))
exec(_pl[_pl.index("def only("):_pl.index("PLAN = {")])   # plan.py helpers (view, sat, style_dem, label_layers ...)
import glob
from qgis.PyQt.QtCore import QMetaType
from osgeo import gdal

TEH = "Quetta district tehsils, bilingual"
S2s, S2w = "Sentinel-2 summer (27 Sep 2025)", "Sentinel-2 winter (19 Feb 2026)"
S2m = "Sentinel-2 summer, 20 m bands"
POP = "Population 2020 (WorldPop)"
UR = {"Panjpai": "پنجپائی", "Quetta City": "کوئٹہ شہر", "Quetta Saddar": "کوئٹہ صدر"}
CREDIT = ("Boundaries: OCHA COD-AB via HDX (2022-24). Roads: OpenStreetMap contributors (ODbL), QuickOSM. "
          "Projection: WGS 84 / UTM zone 42N.")


def gp(alg, params, out, name, group, raster=False):
    params = dict(params); params["OUTPUT"] = WORK + out
    res = processing.run(alg, params)["OUTPUT"]
    lyr = QgsRasterLayer(res, name) if raster else QgsVectorLayer(res, name, "ogr")
    lyr.setName(name); return add(lyr, group)


def have(name):
    return bool(P.mapLayersByName(name))


def district_ext(k=1.0):
    l = L(TEH); e = QgsCoordinateTransform(l.crs(), P.crs(), P).transformBoundingBox(l.extent()); e.scale(k); return e


def hide(*names):
    for n in names:
        if have(n):
            root.findLayer(L(n).id()).setItemVisibilityChecked(False)


# ---------------- chapter 4 -------------------------------------------------------------------------------------------
def prep_ch04():
    if have("Tehsil names in Urdu (Nastaliq)"):
        return
    t = L(TEH) if have(TEH) else L("Quetta tehsils (HDX)"); t.setName(TEH)
    if t.fields().indexOf("name_ur") < 0:          # Field Calculator: new text field name_ur
        t.startEditing(); t.addAttribute(QgsField("name_ur", QMetaType.Type.QString)); t.updateFields()
        i = t.fields().indexOf("name_ur")
        for f in t.getFeatures():
            t.changeAttributeValue(f.id(), i, UR.get(f["adm3_name"]))
        t.commitChanges()
    RQ.label(t, "adm3_name", size=12)
    u = add(QgsVectorLayer(t.source(), "Tehsil names in Urdu (Nastaliq)", "ogr"))
    RQ.single(u, fill=None, stroke="#00000000", width=0.0); RQ.label(u, "name_ur", size=15)
    r = QgsVectorLayer(L("Roads (OSM), lines").source(), "Main roads (OSM)", "ogr")
    r.setSubsetString("\"highway\" IN ('motorway','trunk','primary','secondary')"); add(r)
    RQ.single(r, stroke="#d9822b", width=0.6)
    label_layers("Jameel Noori Nastaleeq", True)
    only(TEH, "Tehsil names in Urdu (Nastaliq)", "Main roads (OSM)"); zoom_utm(district_ext(), 1.05)
    RQ.layout(P, "Quetta district map", [L(TEH), L("Main roads (OSM)")], "Quetta district: tehsils and main roads",
              district_ext(1.05), WORK + "quetta_district_map.png", CREDIT)
    P.write(PROJECT)


def urdu_layout():
    if not P.layoutManager().layoutByName("Quetta tehsils, Urdu"):
        RQ.layout(P, "Quetta tehsils, Urdu", [L(TEH), L("Tehsil names in Urdu (Nastaliq)"), L("Main roads (OSM)")],
                  "ضلع کوئٹہ کی تحصیلیں", district_ext(1.05), WORK + "quetta_tehsils_urdu.png", CREDIT)


# ---------------- chapter 5 -------------------------------------------------------------------------------------------
def prep_ch05():
    if have("ESA WorldCover 2021"):
        return
    g = "Satellite and terrain"
    add(QgsRasterLayer(WORK + "s2_20250927_10m_quetta.tif", S2s), g)
    subs20 = [gdal.Open(x).GetMetadata("SUBDATASETS")["SUBDATASET_2_NAME"] for x in sorted(glob.glob(RAW + "sentinel2_2025-09-27/*.SAFE/MTD_MSIL2A.xml"))]
    processing.run("gdal:buildvirtualraster", {"INPUT": subs20, "RESOLUTION": 0, "SEPARATE": False, "OUTPUT": WORK + "s2_20250927_20m_mosaic.vrt"})
    win = "287788.8,331708.8,3320078.5,3354078.5 [EPSG:32642]"
    gp("gdal:cliprasterbyextent", {"INPUT": WORK + "s2_20250927_20m_mosaic.vrt", "PROJWIN": win, "DATA_TYPE": 0},
       "s2_20250927_20m_quetta.tif", S2m, g, raster=True)
    add(QgsRasterLayer(RAW + "stac_earthsearch_s2_2026-02-19/s2_winter.tif", S2w), g)
    add(QgsRasterLayer(RAW + "stac_planetary_s1_2025-08-31/s1_rtc_summer.tif", "Sentinel-1 radar (31 Aug 2025)"), g)
    dwin = "66.55,67.45,29.85,30.65 [EPSG:4326]"
    for pat, vrt, out, name in (("copernicus_dem/*.tif", "dem_mosaic.vrt", "dem_glo30_quetta.tif", "Copernicus DEM 30 m"),
                                ("worldcover_2021/*.tif", "worldcover_mosaic.vrt", "worldcover_2021_quetta.tif", "ESA WorldCover 2021")):
        processing.run("gdal:buildvirtualraster", {"INPUT": sorted(glob.glob(RAW + pat)), "RESOLUTION": 0, "SEPARATE": False, "OUTPUT": WORK + vrt})
        gp("gdal:cliprasterbyextent", {"INPUT": WORK + vrt, "PROJWIN": dwin, "DATA_TYPE": 0}, out, name, g, raster=True)
    rgb(S2s, (1, 2, 3)); P.write(PROJECT)


# ---------------- chapter 7 -------------------------------------------------------------------------------------------
def zsum(layer):
    r = processing.run("native:zonalstatisticsfb", {"INPUT": layer, "INPUT_RASTER": L(POP), "STATISTICS": [1],
                       "COLUMN_PREFIX": "pop_", "OUTPUT": "memory:"})["OUTPUT"]
    return round(sum(f["pop_sum"] or 0 for f in r.getFeatures()))


def area_km2(layer):
    da = QgsDistanceArea(); da.setSourceCrs(layer.crs(), P.transformContext()); da.setEllipsoid("WGS84")
    return round(sum(da.measureArea(f.geometry()) for f in layer.getFeatures()) / 1e6, 1)


def prep_q1():
    if have("More than 2 km from a hospital"):
        return
    g = "Question 1: hospital access"
    add(QgsRasterLayer(RAW + "worldpop_2020/pak_ppp_2020_constrained.tif", POP), g)
    qc = gp("native:extractbyattribute", {"INPUT": L(TEH), "FIELD": "adm3_name", "OPERATOR": 0, "VALUE": "Quetta City"},
            "q1_quetta_city.gpkg", "Quetta City tehsil", g)
    ce = gp("native:centroids", {"INPUT": L("Hospitals (OSM), areas")}, "q1_hospital_area_points.gpkg", "Hospital areas as points", g)
    h = gp("native:mergevectorlayers", {"LAYERS": [L("Hospitals (OSM), points").id(), ce.id()], "CRS": "EPSG:32642"},
           "q1_hospitals_utm.gpkg", "Hospitals (UTM 42N)", g)
    b = gp("native:buffer", {"INPUT": h, "DISTANCE": 2000, "DISSOLVE": True}, "q1_buffer.gpkg", "2 km around hospitals", g)
    gp("native:clip", {"INPUT": qc, "OVERLAY": b}, "q1_near.gpkg", "Within 2 km of a hospital", g)
    gp("native:difference", {"INPUT": qc, "OVERLAY": b}, "q1_far.gpkg", "More than 2 km from a hospital", g)
    hide("2 km around hospitals", "Hospital areas as points")
    RQ.single(h, fill="#000000", stroke="#ffffff", size=3.0)
    builtins._q1 = {"hospitals": h.featureCount(),
                    "far": (area_km2(L("More than 2 km from a hospital")), zsum(L("More than 2 km from a hospital"))),
                    "near": (area_km2(L("Within 2 km of a hospital")), zsum(L("Within 2 km of a hospital"))),
                    "qc": (area_km2(qc), zsum(qc))}
    access_colours(False)
    e = QgsCoordinateTransform(qc.crs(), P.crs(), P).transformBoundingBox(qc.extent())
    RQ.layout(P, "Q1 hospital access", [L("Within 2 km of a hospital"), L("More than 2 km from a hospital"), h],
              "Quetta City tehsil: residents more than 2 km from a mapped hospital", e, WORK + "q1_map.png",
              "Hospitals: OpenStreetMap (QuickOSM). Population: WorldPop 2020 constrained. Boundary: OCHA COD-AB via HDX. "
              "Straight-line distance.")
    P.write(PROJECT)


def prep_q2():
    if have("Districts: extraction and conflict"):
        return
    g = "Question 2: extraction and conflict"
    a2 = QgsVectorLayer(HDX_GDB + "|layername=pak_admin2", "pak_admin2", "ogr")
    d = gp("native:extractbyattribute", {"INPUT": a2, "FIELD": "adm1_name", "OPERATOR": 0, "VALUE": "Balochistan"},
           "q2_districts.gpkg", "Balochistan districts", g)
    d = gp("native:fieldcalculator", {"INPUT": d, "FIELD_NAME": "area_sqkm", "FIELD_TYPE": 0, "FORMULA": "$area / 1e6"},
           "q2_districts_area.gpkg", "Balochistan districts (area)", g)
    csv = add(QgsVectorLayer("file:///" + RAW + "hdx_cod_ps_pak/pak_admpop_adm2_v2.csv?delimiter=,&detectTypes=yes",
                             "Population 2017 (HDX COD-PS)", "delimitedtext"), g)
    d = gp("native:joinattributestable", {"INPUT": d, "FIELD": "adm2_name", "INPUT_2": csv, "FIELD_2": "admin2Name_en",
           "FIELDS_TO_COPY": ["T_TL"], "METHOD": 1, "PREFIX": ""}, "q2_districts_pop.gpkg", "Balochistan districts (population)", g)
    qp = add(QgsVectorLayer(WORK + "osm_bal_quarry.gpkg|layername=osm_bal_quarry_points", "Quarries (OSM), points", "ogr"), g)
    qa = add(QgsVectorLayer(WORK + "osm_bal_quarry.gpkg|layername=osm_bal_quarry_multipolygons", "Quarries (OSM), areas", "ogr"), g)
    qc = gp("native:centroids", {"INPUT": qa}, "q2_quarry_area_points.gpkg", "Quarry areas as points", g)
    ex = gp("native:mergevectorlayers", {"LAYERS": [qp.id(), qc.id()], "CRS": "EPSG:4326"}, "q2_extraction.gpkg", "Extraction sites (OSM)", g)
    u = QgsVectorLayer("file:///" + glob.glob(RAW + "ucdp_ged/*.csv")[0].replace("\\", "/") +
                       "?delimiter=,&xField=longitude&yField=latitude&crs=EPSG:4326&detectTypes=yes",
                       "Conflict events (UCDP GED 25.1)", "delimitedtext")
    u.setSubsetString("\"country\" = 'Pakistan'"); add(u, g)
    d = gp("native:countpointsinpolygon", {"POLYGONS": d, "POINTS": ex, "FIELD": "n_extract"}, "q2_count1.gpkg", "Districts with site counts", g)
    d = gp("native:countpointsinpolygon", {"POLYGONS": d, "POINTS": u, "FIELD": "n_events"}, "q2_count2.gpkg", "Districts: extraction and conflict", g)
    d.startEditing()
    for nm, ex_ in (("extract_per_1000km2", "\"n_extract\" / (\"area_sqkm\" / 1000)"), ("events_per_100k", "\"n_events\" / (\"T_TL\" / 100000)")):
        d.addAttribute(QgsField(nm, QMetaType.Type.Double)); d.updateFields(); i = d.fields().indexOf(nm)
        e = QgsExpression(ex_); cx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(d))
        for f in d.getFeatures():
            cx.setFeature(f); d.changeAttributeValue(f.id(), i, e.evaluate(cx))
    d.commitChanges()
    rnd = QgsGraduatedSymbolRenderer("extract_per_1000km2"); rnd.setClassificationMethod(QgsClassificationJenks())
    rnd.updateClasses(d, 5); rnd.updateColorRamp(QgsStyle.defaultStyle().colorRamp("Reds")); d.setRenderer(rnd)
    RQ.single(ex, fill="#3a3a3a", stroke="#ffffff", size=1.8)
    hide("Balochistan districts", "Balochistan districts (area)", "Balochistan districts (population)", "Districts with site counts",
         "Quarries (OSM), points", "Quarries (OSM), areas", "Quarry areas as points", "Conflict events (UCDP GED 25.1)",
         "Population 2017 (HDX COD-PS)")   # event points stay hidden: districts are shown only as totals
    rows = sorted(((f["adm2_name"], f["n_extract"], f["extract_per_1000km2"], f["n_events"], f["events_per_100k"], f["T_TL"])
                   for f in d.getFeatures()), key=lambda r: -(r[2] or 0))
    builtins._q2 = {"rows": rows[:8], "events": sum(r[3] for r in rows), "sites": sum(r[1] for r in rows),
                    "nopop": [r[0] for r in rows if not r[5]], "pak_events": u.featureCount()}
    P.write(PROJECT)


def prep_q3():
    if have("500 m grid: buildings"):
        return
    g = "Question 3: mapped buildings"
    bl = add(QgsVectorLayer(WORK + "osm_qc_building.gpkg|layername=osm_qc_building_multipolygons", "Buildings (OSM)", "ogr"), g)
    qc = L("Quetta City tehsil")
    e = QgsCoordinateTransform(qc.crs(), QgsCoordinateReferenceSystem("EPSG:32642"), P).transformBoundingBox(qc.extent())
    gr = gp("native:creategrid", {"TYPE": 2, "EXTENT": f"{e.xMinimum()},{e.xMaximum()},{e.yMinimum()},{e.yMaximum()} [EPSG:32642]",
            "HSPACING": 500, "VSPACING": 500, "CRS": "EPSG:32642"}, "q3_grid_full.gpkg", "500 m grid (rectangle)", g)
    gr = gp("native:extractbylocation", {"INPUT": gr, "PREDICATE": [0], "INTERSECT": qc}, "q3_grid.gpkg", "500 m grid", g)
    j = gp("native:joinbylocationsummary", {"INPUT": gr, "JOIN": bl, "PREDICATE": [0], "SUMMARIES": [0], "JOIN_FIELDS": ["osm_id"]},
           "q3_grid_buildings.gpkg", "500 m grid: buildings", g)
    fld = next(f.name() for f in j.fields() if f.name().endswith("_count"))
    builtins._q3 = {"squares": j.featureCount(), "with": sum(1 for f in j.getFeatures() if (f[fld] or 0) > 0), "buildings": bl.featureCount()}
    hide("500 m grid (rectangle)", "500 m grid")
    P.write(PROJECT)


def fill_raster_calc():
    d = T.top("Raster Calculator")
    ed = next((w for w in d.findChildren((QTextEdit, QPlainTextEdit)) if w.isVisible()), None) if d else None
    if ed:
        ed.setPlainText(f'"{POP}@1" / 0.00742')


def fill_field_calc():
    from qgis.gui import QgsExpressionBuilderWidget
    d = T.top("Districts") or T.top("Field Calculator")
    b = T.cast(d, "builder", QgsExpressionBuilderWidget)
    if b:
        b.setExpressionText('"n_extract" / ("area_sqkm" / 1000)')
    nm = next((w for w in d.findChildren(QLineEdit) if w.isVisible() and w.objectName() == "mOutputFieldNameLineEdit"), None) if d else None
    if nm:
        nm.setText("extract_per_1000km2")


def prep_all():
    P.read(PROJECT); T.maximise(); prep_ch04(); prep_ch05(); prep_q1(); prep_q2(); prep_q3()


# ---------------- shot list (built after prep_all, because some dialogs are pre-filled with layer ids) -----------------
def steps():
    def tl(name, alg, prm, marks):
        return dict(name=name, setup=lambda: T.tool(alg, prm), target=lambda: builtins._dlg,
                    teardown=lambda: builtins._dlg.window().close(), wait=1600, marks=marks)
    S = {
     "ch04": [
      dict(name="ch04_fc", setup=lambda: (iface.setActiveLayer(L(TEH)), T.action("Open Field Calculator").trigger()), wait=2200,
           target=field_calc_urdu, marks=lambda: ["Output field name", "Output field type", "Expression"], teardown=reject(TEH)),
      dict(name="ch04_designer", setup=lambda: setattr(builtins, "_lw", T.designer("Quetta district map")), wait=2500, target=lambda: builtins._lw,
           marks=lambda: [toolbar_of(builtins._lw, "Add Map"), toolbar_of(builtins._lw, "Add Legend"), toolbar_of(builtins._lw, "Add Scale Bar"),
                          toolbar_of(builtins._lw, "Add Label"), "Items", "Item Properties"], teardown=lambda: builtins._lw.close()),
      dict(name="ch04_final", setup=lambda: setattr(builtins, "_lw", T.designer("Quetta district map")), wait=2500, target=lambda: builtins._lw,
           marks=lambda: [], teardown=lambda: builtins._lw.close()),
      dict(name="ch04b_textpage", setup=lambda: T.layer_props(L("Tehsil names in Urdu (Nastaliq)"), "Labels"), wait=2200,
           target=lambda: label_subpage("Text"), marks=lambda: ["Value", "Font"], teardown=reject("Layer Properties")),
      dict(name="ch04b_naskh", setup=lambda: (label_layers("Noto Naskh Arabic", False), view(TEH, "Tehsil names in Urdu (Nastaliq)", "Main roads (OSM)", frame=TEH)()),
           wait=2500, marks=lambda: []),
      dict(name="ch04b_nastaliq", setup=lambda: label_layers("Jameel Noori Nastaleeq", True), wait=2500, marks=lambda: []),
      dict(name="ch04b_layout_export", setup=lambda: (urdu_layout(), setattr(builtins, "_lw", T.designer("Quetta tehsils, Urdu"))), wait=2500,
           target=lambda: builtins._lw, marks=lambda: [], teardown=lambda: builtins._lw.close()),
     ],
     "ch05": [
      dict(name="ch05a_favourite", setup=lambda: (browser_dock(), T.browser_open("Favorites", "raw", "sentinel2_2025-09-27")),
           wait=4000, marks=lambda: ["item:Favorites", "item:sentinel2_2025-09-27"]),
      dict(name="ch05a_addraster", setup=lambda: setattr(builtins, "_dsm", add_raster_dialog()), wait=2500, target=lambda: builtins._dsm,
           marks=lambda: ["item:Raster", "Source", "Add"], teardown=lambda: builtins._dsm.close()),
      tl("ch05a_vrt", "gdal:buildvirtualraster", {"INPUT": s2_subs(), "RESOLUTION": 0, "SEPARATE": False, "OUTPUT": WORK + "s2_20250927_10m_mosaic.vrt"},
         lambda: ["Input layers", "Resolution", "Place each input file", "Virtual"]),
      tl("ch05a_clip", "gdal:cliprasterbyextent", {"INPUT": WORK + "s2_20250927_10m_mosaic.vrt", "PROJWIN": "287788.8,331708.8,3320078.5,3354078.5 [EPSG:32642]",
         "DATA_TYPE": 0, "EXTRA": "-b 1 -b 2 -b 3 -b 4", "OUTPUT": WORK + "s2_20250927_10m_quetta.tif"}, lambda: ["Input layer", "Clipping extent", "Clipped (extent)"]),
      dict(name="ch05a_result", setup=sat(S2s, (1, 2, 3)), wait=5000, marks=lambda: [T.dock("Layers"), c]),
      dict(name="ch05_sym", setup=lambda: T.layer_props(L(S2s), "Symbology"), wait=2200, target=modal("Layer Properties"),
           marks=lambda: ["Render type", "Red band", "Green band", "Blue band", "Min / Max"], teardown=reject("Layer Properties")),
      dict(name="ch05_true", setup=sat(S2s, (1, 2, 3)), marks=lambda: []),
      dict(name="ch05_cir", setup=sat(S2s, (4, 1, 2)), marks=lambda: []),
      dict(name="ch05_swir", setup=sat(S2m, (6, 5, 4)), marks=lambda: []),
      dict(name="ch05_snow", setup=sat(S2w, (5, 4, 3)), marks=lambda: []),
      dict(name="ch05_radar", setup=sat("Sentinel-1 radar (31 Aug 2025)", (1, 2, 1)), marks=lambda: []),
      dict(name="ch05_dem", setup=lambda: (style_dem(), only("Hillshade (from the DEM)", "Copernicus DEM 30 m", basemap=False), zoom_utm(district_ext(), 1.02)),
           wait=3500, marks=lambda: []),
      dict(name="ch05_wc", setup=lambda: (style_wc(), only("ESA WorldCover 2021", basemap=False), zoom_utm(district_ext(), 1.02)), wait=3500, marks=lambda: []),
      dict(name="ch05a_browser_stac", setup=lambda: (collapse_browser(), tall_browser(True), T.browser_open("STAC", "Earth Search")), wait=5000,
           marks=lambda: ["item:STAC", "item:Earth Search"], teardown=lambda: tall_browser(False)),
     ],
     "ch06": [
      dict(name="ch06_history", setup=processing_history, wait=2500, target=lambda: T.top("Processing History"), marks=lambda: [],
           teardown=reject("Processing History")),
      dict(name="ch06_model", setup=model_designer, wait=3000, target=lambda: T.top("Model Designer"), marks=lambda: ["Inputs"],
           teardown=reject("Model Designer")),
      dict(name="ch06b_relative", setup=lambda: T.project_props("General"), wait=2400, target=modal("Project Properties"),
           marks=lambda: ["Project home", "Save paths", "Relative"], teardown=reject("Project Properties")),
      tl("ch06b_package", "native:package", {"LAYERS": [L(TEH).id(), L("Main roads (OSM)").id(), L("Quetta City tehsil").id()],
         "OUTPUT": Q + "project/quetta_layers.gpkg", "OVERWRITE": True, "SAVE_STYLES": True, "SAVE_METADATA": True},
         lambda: ["Input layers", "Destination GeoPackage", "Overwrite", "Save layer styles"]),
      dict(name="ch06b_browser_gpkg", setup=lambda: (processing.run("native:package", {"LAYERS": [L(TEH), L("Main roads (OSM)"), L("Quetta City tehsil")],
           "OUTPUT": Q + "project/quetta_layers.gpkg", "OVERWRITE": True, "SAVE_STYLES": True}), collapse_browser(), tall_browser(True), T.browser_open("Favorites", "project"), settle(40), T.browser_open("Favorites", "project", "quetta_layers.gpkg")),
           wait=4000, marks=lambda: ["item:quetta_layers.gpkg"], teardown=lambda: tall_browser(False)),
     ],
     "ch07": [
      dict(name="q07_attribute_table", setup=attr_table("Hospitals (OSM), points"), wait=2500, target=lambda: builtins._at,
           marks=lambda: [toolbar_of(builtins._at.window(), "expression"), "amenity"], teardown=lambda: builtins._at.window().close()),
      tl("q21_merge_dialog", "native:mergevectorlayers", {"LAYERS": [L("Hospitals (OSM), points").id(), L("Hospital areas as points").id()], "CRS": "EPSG:32642"},
         lambda: ["Input layers", "Destination CRS"]),
      tl("q13_buffer_dialog", "native:buffer", {"INPUT": L("Hospitals (UTM 42N)").id(), "DISTANCE": 2000, "DISSOLVE": True},
         lambda: ["Input layer", "Distance", "Dissolve result"]),
      tl("q14_difference_dialog", "native:difference", {"INPUT": L("Quetta City tehsil").id(), "OVERLAY": L("2 km around hospitals").id()},
         lambda: ["Input layer", "Overlay layer"]),
      tl("q15_zonal_dialog", "native:zonalstatisticsfb", {"INPUT": L("More than 2 km from a hospital").id(), "INPUT_RASTER": L(POP).id(), "STATISTICS": [1]},
         lambda: ["Input layer", "Raster layer", "Statistics to calculate"]),
      dict(name="q16_answer_map", setup=lambda: (access_colours(False), view("Within 2 km of a hospital", "More than 2 km from a hospital", "Hospitals (UTM 42N)",
           frame="More than 2 km from a hospital")()), marks=lambda: [T.dock("Layers")]),
      dict(name="q24_layout_q1", setup=lambda: setattr(builtins, "_lw", T.designer("Q1 hospital access")), wait=2500, target=lambda: builtins._lw,
           marks=lambda: [], teardown=lambda: builtins._lw.close()),
      tl("q17_count_points_dialog", "native:countpointsinpolygon", {"POLYGONS": L("Balochistan districts (population)").id(),
         "POINTS": L("Extraction sites (OSM)").id(), "FIELD": "n_extract"}, lambda: ["Polygons", "Points", "Count field name"]),
      dict(name="q18_field_calculator", setup=lambda: (iface.setActiveLayer(L("Districts: extraction and conflict")), T.action("Open Field Calculator").trigger()),
           wait=2200, target=lambda: (fill_field_calc(), T.top("Districts") or T.top("Field Calculator"))[1],
           marks=lambda: ["Output field name", "Output field type", "Expression"], teardown=reject("Districts")),
      dict(name="q19_symbology_dialog", setup=lambda: T.layer_props(L("Districts: extraction and conflict"), "Symbology"), wait=2200,
           target=modal("Layer Properties"), marks=lambda: ["Graduated", "Value", "Mode", "Classes", "Classify", "OK"], teardown=reject("Layer Properties")),
      dict(name="q20_extraction_map", setup=view("Districts: extraction and conflict", "Extraction sites (OSM)"), marks=lambda: [T.dock("Layers")]),
      tl("q22_join_location_dialog", "native:joinbylocationsummary", {"INPUT": L("500 m grid").id(), "JOIN": L("Buildings (OSM)").id(), "PREDICATE": [0]},
         lambda: ["Join to features in", "Where the features"]),
      dict(name="q23_raster_calculator", setup=raster_calc, wait=2500, target=lambda: (fill_raster_calc(), T.top("Raster Calculator"))[1],
           marks=lambda: ["item:Population", "Raster Calculator Expression", "OK"], teardown=reject("Raster Calculator")),
     ],
     "ch03": [
      dict(name="ch03_font", setup=lambda: T.action("Options").trigger(), wait=2000, target=lambda: options_page("General"),
           marks=lambda: ["Icon size", "Font", "Size"], teardown=lambda: T.top("Options").reject()),
      dict(name="ch03_preview_menu", setup=lambda: submenu("View", "Preview Mode"), wait=900, target=lambda: builtins._menus[1],
           marks=lambda: ["Deuteranopia", "Protanopia", "Achromatopsia"], teardown=close_menus),
      dict(name="ch03_rg_normal", setup=lambda: (access_colours(False), preview(None), view("Within 2 km of a hospital", "More than 2 km from a hospital",
           "Hospitals (UTM 42N)", frame="More than 2 km from a hospital")()), marks=lambda: []),
      dict(name="ch03_rg_deut", setup=lambda: preview(QgsPreviewEffect.PreviewMode.PreviewDeuteranope), wait=2500, marks=lambda: []),
      dict(name="ch03_fix_normal", setup=lambda: (access_colours(True), preview(None)), wait=2500, marks=lambda: []),
      dict(name="ch03_fix_deut", setup=lambda: preview(QgsPreviewEffect.PreviewMode.PreviewDeuteranope), wait=2500, marks=lambda: [],
           teardown=lambda: (preview(None), P.write(PROJECT))),
      dict(name="ch03_labels", setup=lambda: T.layer_props(L(TEH), "Labels"), wait=2200, target=modal("Layer Properties"),
           marks=lambda: ["Single Labels", "Value", "item:Buffer"], teardown=reject("Layer Properties")),
     ],
    }
    S["all"] = S["ch04"] + S["ch05"] + S["ch06"] + S["ch07"] + S["ch03"]
    return S


if globals().get("PART"):
    if PART == "prep":
        prep_all(); print(getattr(builtins, "_q1", None)); print(getattr(builtins, "_q2", None)); print(getattr(builtins, "_q3", None))
    else:
        P.read(PROJECT); T.maximise(); STEPS.update(steps()); print(go(PART))
