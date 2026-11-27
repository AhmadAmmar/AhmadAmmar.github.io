# Progressive shot plan: the book's QGIS state is built from an EMPTY project, one reader action at a time.
# No layer, file or result appears in a picture before the book has shown how to download, load or make it.
# Run inside QGIS (MCP execute_code):  PART = "ch00_ch02"; exec(open(r".../shots/progressive.py").read())
# Data come only from data/raw/, filled by the browser steps (web_boundaries.py, Firefox bursts for HDX).
import builtins
import os
import sys
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
exec(open(r"C:/Users/Owner/dev/research-helpers/src/research_helpers/qgis_tutor.py", encoding="utf-8").read())
import processing
import research_helpers.qgis as RQ
from qgis.core import *  # noqa
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import QApplication, QLineEdit, QMenu, QToolBar, QTreeView

BOOK = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book"
Q = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/"
RAW, WORK = Q + "data/raw/", Q + "data/work/"
os.makedirs(WORK, exist_ok=True)
PROJECT = Q + "project/quetta_book.qgz"
mw = iface.mainWindow(); c = iface.mapCanvas(); P = QgsProject.instance(); root = P.layerTreeRoot()
QUETTA_UTM = QgsRectangle(287789, 3320078, 331709, 3354078)


def L(name):
    return P.mapLayersByName(name)[0]


def settle(n=30):
    import time
    for _ in range(n):
        QApplication.processEvents(); time.sleep(0.1)


def zoom_utm(rect, k=1.0):
    r = QgsRectangle(rect); r.scale(k); c.setExtent(r); c.refresh()


def add(layer, group=None):
    P.addMapLayer(layer, False)
    (root.findGroup(group) or root.insertGroup(0, group)).insertLayer(0, layer) if group else root.insertLayer(0, layer)
    return layer


def run_and_add(alg, params, name, group=None):
    """Run a Processing tool exactly as the dialog would, and add the output under a reader-friendly name."""
    out = processing.run(alg, params)["OUTPUT"]
    lyr = QgsVectorLayer(out, name, "ogr") if isinstance(out, str) else out
    lyr.setName(name); return add(lyr, group)


def browser_dock():
    br = T.dock("Browser"); br.show(); br.raise_(); return br


# ---------------- reader actions --------------------------------------------------------------------------------
def browser_model():
    tv = next(v for v in browser_dock().findChildren(QTreeView) if v.isVisible())
    m = tv.model()
    while hasattr(m, "sourceModel") and not hasattr(m, "addFavoriteDirectory"):
        m = m.sourceModel()
    return m


def remove_favourites():
    """A new reader has no Browser favourites; remove the ones left from earlier work."""
    m = browser_model(); fav = m.index(0, 0)
    for r in reversed(range(m.rowCount(fav))):
        try:
            m.removeFavorite(m.index(r, 0, fav))
        except Exception:  # noqa: BLE001
            pass


def add_raw_favourite():
    """Reader action in chapter 2: Browser > right-click data/raw > Add as a Favorite."""
    browser_model().addFavoriteDirectory(Q + "data/raw")


def collapse_browser():
    tv = next(v for v in browser_dock().findChildren(QTreeView) if v.isVisible())
    tv.collapseAll(); tv.scrollToTop()


def tall_browser(on=True):
    """For Browser lessons: give the Browser most of the left column (drag the divider down)."""
    br, ly = T.dock("Browser"), T.dock("Layers")
    mw.resizeDocks([br, ly], [620, 260] if on else [300, 580], Qt.Orientation.Vertical); settle(5)


def new_empty_project():
    remove_favourites()
    iface.newProject(False); collapse_browser(); tall_browser(False); P.setCrs(QgsCoordinateReferenceSystem("EPSG:4326")); T.maximise(); browser_dock()


def add_osm_basemap():
    lyr = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "OpenStreetMap", "wms")
    P.addMapLayer(lyr, False); root.addLayer(lyr)   # basemap at the bottom of the list
    c.setExtent(QgsRectangle(-180, -85, 180, 85)); c.refresh()


def set_crs_utm():
    P.setCrs(QgsCoordinateReferenceSystem("EPSG:32642")); zoom_utm(QUETTA_UTM, 1.6)


def crs_dialog_filter():
    d = T.top("Project Properties")
    f = next((w for w in d.findChildren(QLineEdit) if w.isVisible() and w.placeholderText().lower().startswith("filter")), None) if d else None
    if f is None and d:
        f = next((w for w in d.findChildren(QLineEdit) if w.isVisible() and w.width() > 300), None)
    if f:
        f.setText("32642")
    settle(10); return d


HDX_GDB = "/vsizip/" + RAW + "hdx_cod_ab_pak/pak_admin_boundaries.gdb.zip"


def add_hdx_tehsils():
    lyr = QgsVectorLayer(HDX_GDB + "|layername=pak_admin3", "Tehsils of Pakistan (HDX)", "ogr")
    RQ.single(lyr, fill="#f2efe9", stroke="#5a5a5a", width=0.2, opacity=0.6); add(lyr)
    iface.setActiveLayer(lyr); c.setExtent(QgsCoordinateTransform(lyr.crs(), P.crs(), P).transformBoundingBox(lyr.extent())); c.refresh()


def extract_quetta():
    lyr = run_and_add("native:extractbyattribute", {"INPUT": L("Tehsils of Pakistan (HDX)").id(), "FIELD": "adm2_name", "OPERATOR": 0,
                      "VALUE": "Quetta", "OUTPUT": WORK + "quetta_tehsils_hdx.gpkg"}, "Quetta tehsils (HDX)")
    RQ.cat(lyr, "adm3_name", [("Panjpai", "Panjpai", "#cfe1f2"), ("Quetta City", "Quetta City", "#fdd9a8"),
                              ("Quetta Saddar", "Quetta Saddar", "#d9ead3")], opacity=0.75)
    RQ.label(lyr, "adm3_name", size=10)
    root.findLayer(L("Tehsils of Pakistan (HDX)").id()).setItemVisibilityChecked(False)
    iface.setActiveLayer(lyr); zoom_utm(QgsCoordinateTransform(lyr.crs(), P.crs(), P).transformBoundingBox(lyr.extent()), 1.05)


def quickosm_download():
    """The two QuickOSM downloads of chapter 2, run for real on the public Overpass server."""
    qt = L("Quetta tehsils (HDX)")
    ext = QgsCoordinateTransform(qt.crs(), QgsCoordinateReferenceSystem("EPSG:4326"), P).transformBoundingBox(qt.extent())
    e = f"{ext.xMinimum()},{ext.xMaximum()},{ext.yMinimum()},{ext.yMaximum()} [EPSG:4326]"
    builtins._osm = {}
    for key, value, nm in (("amenity", "hospital", "Hospitals (OSM)"), ("highway", "", "Roads (OSM)")):
        res = None
        for attempt in range(4):        # the public Overpass server sometimes answers 502/504: wait and try again
            try:
                res = processing.run("quickosm:downloadosmdataextentquery", {"KEY": key, "VALUE": value, "EXTENT": e,
                                     "TIMEOUT": 180, "FILE": WORK + f"osm_{key}.gpkg"})
                break
            except Exception:  # noqa: BLE001
                settle(300)              # 30 s
        if res is None:
            raise RuntimeError("Overpass unavailable after 4 attempts")
        builtins._osm[key] = res
        for k, v in res.items():
            if isinstance(v, QgsVectorLayer) and v.featureCount():
                gt = {0: "points", 1: "lines", 2: "areas"}[int(v.geometryType())]
                add(v, None); v.setName(f"{nm}, {gt}")
                if key == "amenity":
                    RQ.single(v, fill="#d7191c", stroke="#7f0000", width=0.4, size=3.0, shape="cross")
                else:
                    RQ.single(v, stroke="#7a3b2e", width=0.35)
    zoom_utm(QgsCoordinateTransform(qt.crs(), P.crs(), P).transformBoundingBox(qt.extent()), 0.55)


def save_project():
    P.write(PROJECT)


GB = RAW + "geoboundaries_pak_adm2/geoBoundaries-PAK-ADM2.geojson"
AL = RAW + "hdx_alhasan_uc_2017/Adminbdy Shapefile/"


def extract(src, layer_name, expr, out, name, group="Boundaries compared"):
    """Load a downloaded layer and keep the features of the expression, as Extract by expression does."""
    lyr = QgsVectorLayer(src, layer_name, "ogr")
    return run_and_add("native:extractbyexpression", {"INPUT": lyr, "EXPRESSION": expr, "OUTPUT": WORK + out}, name, group)


def boundaries_compare():
    div = extract(HDX_GDB + "|layername=pak_admin2", "pak_admin2",
                  "\"adm2_name\" IN ('Quetta', 'Pishin', 'Killa Abdullah', 'Chaman')", "quetta_division_hdx.gpkg",
                  "Quetta Division (HDX)")
    RQ.single(div, fill="#ececec", stroke="#8c8c8c", width=0.4); RQ.label(div, "adm2_name", size=10)
    hdx = extract(HDX_GDB + "|layername=pak_admin2", "pak_admin2", "\"adm2_name\" = 'Quetta'", "quetta_district_hdx.gpkg",
                  "Quetta district, HDX")
    RQ.single(hdx, fill=None, stroke="#0b4f8a", width=1.0)
    gb = extract(GB, "geoBoundaries ADM2", "\"shapeName\" = 'Quetta'", "quetta_district_geoboundaries.gpkg",
                 "Quetta district, geoBoundaries")
    RQ.single(gb, fill=None, stroke="#e66101", width=0.9); RQ.dashed(gb)
    al = extract(AL + "District_Boundary.shp", "District_Boundary", "upper(\"DISTRICT\") = 'QUETTA'",
                 "quetta_district_alhasan.gpkg", "Quetta district, ALHASAN 2017")
    RQ.single(al, fill=None, stroke="#5e3c99", width=1.0)
    for n in ("Quetta tehsils (HDX)",):
        root.findLayer(L(n).id()).setItemVisibilityChecked(False)
    for l in P.mapLayers().values():
        if l.name().startswith(("Hospitals (OSM)", "Roads (OSM)")):
            root.findLayer(l.id()).setItemVisibilityChecked(False)
    zoom_utm(QgsCoordinateTransform(div.crs(), P.crs(), P).transformBoundingBox(div.extent()), 1.05)


def political_map():
    pb = extract(AL + "Provincial_Constituency.shp", "Provincial_Constituency", "upper(\"DISTRICT\") = 'QUETTA'",
                 "quetta_pb_alhasan.gpkg", "Provincial constituencies (ALHASAN 2017)")
    cols = ["#a6cee3", "#fdbf6f", "#b2df8a", "#cab2d6", "#fb9a99", "#ffff99"]
    vals = sorted({f["PA"] for f in pb.getFeatures()})
    RQ.cat(pb, "PA", [(v, v, cols[i % 6]) for i, v in enumerate(vals)], opacity=0.75); RQ.label(pb, "PA", size=11)
    uc = extract(AL + "Union_Council.shp", "Union_Council", "upper(\"DISTRICT\") = 'QUETTA'",
                 "quetta_uc_alhasan.gpkg", "Union councils (ALHASAN 2017)")
    RQ.single(uc, fill=None, stroke="#7a7a7a", width=0.25)
    for n in ("Quetta Division (HDX)", "Quetta district, HDX", "Quetta district, geoBoundaries"):
        root.findLayer(L(n).id()).setItemVisibilityChecked(False)
    al = L("Quetta district, ALHASAN 2017")
    zoom_utm(QgsCoordinateTransform(al.crs(), P.crs(), P).transformBoundingBox(al.extent()), 1.08)


def boundary_areas():
    """The areas the chapter reports, measured on the reader's downloads (ellipsoidal, km2)."""
    da = QgsDistanceArea(); da.setSourceCrs(QgsCoordinateReferenceSystem("EPSG:4326"), P.transformContext()); da.setEllipsoid("WGS84")
    out = {}
    for n in ("Quetta Division (HDX)", "Quetta district, HDX", "Quetta district, geoBoundaries", "Quetta district, ALHASAN 2017",
              "Union councils (ALHASAN 2017)", "Provincial constituencies (ALHASAN 2017)"):
        l = L(n); tr = QgsCoordinateTransform(l.crs(), QgsCoordinateReferenceSystem("EPSG:4326"), P)
        tot = 0
        for f in l.getFeatures():
            g = QgsGeometry(f.geometry()); g.transform(tr); tot += da.measureArea(g)
        out[n] = (round(tot / 1e6), l.featureCount())
    builtins._areas = out
    return out


def options_page(page):
    from qgis.PyQt.QtWidgets import QListView
    d = T.top("Options")
    for v in (d.findChildren(QListView) if d else []):
        m = v.model()
        for r in range(m.rowCount()):
            if m.index(r, 0).data() == page:
                v.setCurrentIndex(m.index(r, 0))
    return d


def submenu(menu_name, item):
    m = T.menu(menu_name)
    a = next(a for a in m.actions() if a.text().replace("&", "").startswith(item))
    sub = a.menu(); sub.popup(m.mapToGlobal(m.actionGeometry(a).topRight())); QApplication.processEvents()
    builtins._menus = (m, sub); return sub


def close_menus():
    for x in getattr(builtins, "_menus", ()):
        x.close()


def plugin_search():
    from qgis.PyQt.QtWidgets import QListView
    d = T.top("Plugins")
    if d is None:
        return None
    s = next(w for w in d.findChildren(QLineEdit) if w.isVisible() and "search" in (w.placeholderText() or "").lower())
    builtins._pm_search = s; s.setText("QuickOSM"); settle(10)
    return d


def hide_mcp_menu():
    """The automation plugin is not part of the reader's QGIS; keep it out of the Plugins menu."""
    for a in T.menu("Plugins").actions():
        if "MCP" in a.text():
            a.setVisible(False)
    builtins._menus = (T.menu("Plugins"),)


CH00_MORE = [
  dict(name="ch00_options", setup=lambda: T.action("Options").trigger(), wait=2200, target=lambda: options_page("General"),
       marks=lambda: ["item:General", "UI theme", "Style"], teardown=lambda: T.top("Options").reject()),
  dict(name="ch00_panels", setup=lambda: submenu("View", "Panels"), wait=900, target=lambda: builtins._menus[1],
       marks=lambda: ["Browser", "Layers"], teardown=close_menus),
  dict(name="ch00_layers_tall", setup=lambda: T.dock("Browser").hide(), marks=lambda: [T.dock("Layers")],
       teardown=lambda: browser_dock()),
  dict(name="ch00_pluginmenu", setup=hide_mcp_menu, wait=900,
       target=lambda: builtins._menus[0], marks=lambda: ["Manage and Install"], teardown=close_menus),
  dict(name="ch00_pm", setup=lambda: T.action("Manage and Install Plugins").trigger(), wait=3500, target=plugin_search,
       marks=lambda: ["item:All", builtins._pm_search, "item:QuickOSM", "Reinstall Plugin"],
       teardown=lambda: T.top("Plugins").reject()),
]

# ---------------- shot list ----------------------------------------------------------------------------------------
STEPS = {
 "ch00_ch02": [
  dict(name="ch00_tour", setup=new_empty_project, wait=2500,
       marks=lambda: [mw.menuBar(), next(t for t in mw.findChildren(QToolBar) if t.isVisible()), T.dock("Browser"), T.dock("Layers"), c, "EPSG:"]),
  dict(name="ch01_xyz", setup=lambda: T.browser_open("XYZ Tiles", "OpenStreetMap"), wait=2500, marks=lambda: ["item:XYZ Tiles", "item:OpenStreetMap"]),
  dict(name="ch01_osm_world", setup=add_osm_basemap, wait=6000, marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch01_projcrs", setup=lambda: T.project_props("CRS"), wait=2600, target=crs_dialog_filter,
       marks=lambda: ["Filter", "item:WGS 84 / UTM zone 42N"], teardown=lambda: (T.top("Project Properties").accept(), set_crs_utm())),
  dict(name="ch01_status", wait=6000, marks=lambda: ["Coordinate", "EPSG:"]),
  dict(name="ch02_browser_raw", teardown=lambda: tall_browser(False), setup=lambda: (add_raw_favourite(), collapse_browser(), tall_browser(True), T.browser_open("Favorites", "raw", "hdx_cod_ab_pak", "pak_admin_boundaries.gdb.zip", "pak_admin3")),
       wait=5000, marks=lambda: ["item:pak_admin_boundaries.gdb.zip", "item:pak_admin3"]),
  dict(name="ch02_loaded", setup=add_hdx_tehsils, wait=6000, marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch02_info", setup=lambda: T.layer_props(L("Tehsils of Pakistan (HDX)"), "Information"), wait=2400,
       target=lambda: T.top("Layer Properties"), marks=lambda: ["item:Information"], teardown=lambda: T.top("Layer Properties").reject()),
  dict(name="ch02_extract", setup=lambda: T.tool("native:extractbyattribute", {"INPUT": L("Tehsils of Pakistan (HDX)").id(), "FIELD": "adm2_name",
       "OPERATOR": 0, "VALUE": "Quetta", "OUTPUT": WORK + "quetta_tehsils_hdx.gpkg"}), wait=1600, target=lambda: builtins._dlg,
       marks=lambda: ["Input layer", "Selection attribute", "Operator", "Value"], teardown=lambda: (builtins._dlg.window().close(), extract_quetta())),
  dict(name="ch02_extracted", wait=5000, marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch02_qosm_extent", setup=lambda: T.tool("quickosm:downloadosmdataextentquery", {"KEY": "amenity", "VALUE": "hospital",
       "EXTENT": "66.80,67.25,30.00,30.30 [EPSG:4326]"}), wait=1600, target=lambda: builtins._dlg,
       marks=lambda: ["Key, default", "Value, default", "Extent"], teardown=lambda: (builtins._dlg.window().close(), quickosm_download())),
  dict(name="ch02_osm_result", wait=8000, marks=lambda: [T.dock("Layers"), c], teardown=save_project),
 ],
 "ch02b": [
  dict(name="ch02b_compare", setup=lambda: (P.read(PROJECT), T.maximise(), boundaries_compare()), wait=8000,
       marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch02b_political", setup=political_map, wait=8000, marks=lambda: [T.dock("Layers"), c],
       teardown=lambda: (boundary_areas(), save_project())),
 ],
}


STEPS["ch00_ch02"][1:1] = CH00_MORE       # the rest of chapter 0, over the empty project


def go(part):
    T.begin(BOOK, "_shots")
    T.run(STEPS[part])
    st = T.wait(600)
    p = os.path.join(BOOK, "tex", "_shots.tex")
    if os.path.exists(p):
        os.remove(p)
    return st


print(go(globals().get("PART", "ch00_ch02")))
