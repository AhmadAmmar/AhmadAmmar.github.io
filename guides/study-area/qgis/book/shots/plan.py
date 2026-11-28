# Shot list for the whole book, in the house style (whole QGIS window, dialogs centred on top).
# Pass 1 of 3: this file plans every click. Pass 2: run it inside QGIS (QGIS MCP execute_code):
#     CH = "ch05_sat"   # or "all"
#     exec(open(r".../book/shots/plan.py", encoding="utf-8").read())
# then check the contact sheet (shots/contact.py). Pass 3: write the text around verified pictures.
# Each step only sets up the view, opens a dialog pre-filled and names the controls to mark; nothing is run here
# except the styling the figure shows.
import builtins
import sys
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
exec(open(r"C:/Users/Owner/dev/research-helpers/src/research_helpers/qgis_tutor.py", encoding="utf-8").read())
import research_helpers.qgis as RQ
from qgis.core import *  # noqa
from qgis.gui import QgsExpressionSelectionDialog, QgsPreviewEffect
from qgis.PyQt.QtGui import QColor, QPainter
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QApplication, QLineEdit, QMenu, QTextEdit, QPlainTextEdit, QToolBar

BOOK = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book"
WORK = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/work/"
DATA = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/notebooks/data/"
P = QgsProject.instance(); root = P.layerTreeRoot(); mw = iface.mainWindow(); c = iface.mapCanvas()


def L(name):
    return P.mapLayersByName(name)[0]


def only(*names, basemap=True):
    """Tick exactly these layers (and their groups), untick the rest."""
    keep = {L(n).id() for n in names} | ({L("OpenStreetMap").id()} if basemap else set())
    for node in root.findLayers():
        on = node.layerId() in keep
        node.setItemVisibilityChecked(on)
        if on:
            p = node.parent()
            while p is not None and p is not root:
                p.setItemVisibilityChecked(True); p = p.parent()
    for g in root.findGroups(True):
        used = any(x.layerId() in keep for x in g.findLayers())
        g.setItemVisibilityChecked(used); g.setExpanded(used)
    for node in root.findLayers():                  # legends open only for the layers in the picture
        node.setExpanded(node.layerId() in keep and node.layerId() != L("OpenStreetMap").id())
    first = next((n for n in root.findLayers() if n.layerId() in keep), None)
    if first is not None:                           # scroll the Layers panel to the layers in use
        v = iface.layerTreeView(); ix = v.layerTreeModel().node2index(first); v.scrollTo(v.proxyModel().mapFromSource(ix) if hasattr(v, "proxyModel") else ix)


def zoom(name, k=1.06):
    l = L(name); e = QgsCoordinateTransform(l.crs(), P.crs(), P).transformBoundingBox(l.extent()); e.scale(k)
    c.setExtent(e); c.refresh()


def view(*names, frame=None, basemap=True, active=None):
    """A setup: tick layers, zoom to frame (default: first layer), make one layer active (selected in Layers)."""
    def f():
        only(*names, basemap=basemap); zoom(frame or names[0]); iface.setActiveLayer(L(active or names[0]))
    return f


def rgb(name, bands, pct=(2, 98)):
    l = L(name); dp = l.dataProvider(); r = QgsMultiBandColorRenderer(dp, *bands)
    for setb, b in zip((r.setRedContrastEnhancement, r.setGreenContrastEnhancement, r.setBlueContrastEnhancement), bands):
        lo, hi = dp.cumulativeCut(b, pct[0] / 100, pct[1] / 100, l.extent(), 250000)
        ce = QgsContrastEnhancement(dp.dataType(b)); ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.ContrastEnhancementAlgorithm.StretchToMinimumMaximum)
        ce.setMinimumValue(lo); ce.setMaximumValue(hi); setb(ce)
    l.setRenderer(r); l.triggerRepaint()


def ensure_raster(path, name, group="Satellite"):
    if not P.mapLayersByName(name):
        lyr = QgsRasterLayer(path, name); P.addMapLayer(lyr, False)
        (root.findGroup(group) or root.insertGroup(0, group)).addLayer(lyr)
    return L(name)


def ensure_vec(path, name, group):
    if not P.mapLayersByName(name):
        lyr = QgsVectorLayer(path, name, "ogr"); P.addMapLayer(lyr, False)
        (root.findGroup(group) or root.insertGroup(0, group)).addLayer(lyr)
    return L(name)


def style_dem():
    d = L("Copernicus DEM 30 m"); s = d.dataProvider().bandStatistics(1, QgsRasterBandStats.Stats.All)
    ramp = QgsStyle.defaultStyle().colorRamp("Viridis")
    sh = QgsRasterShader(); fn = QgsColorRampShader(s.minimumValue, s.maximumValue, ramp); fn.classifyColorRamp(9)
    sh.setRasterShaderFunction(fn); r = QgsSingleBandPseudoColorRenderer(d.dataProvider(), 1, sh); d.setRenderer(r); d.triggerRepaint()
    h = ensure_raster(d.source(), "Hillshade (from the DEM)")
    hr = QgsHillshadeRenderer(h.dataProvider(), 1, 315, 45); h.setRenderer(hr); h.setBlendMode(QPainter.CompositionMode.CompositionMode_Multiply)
    h.setOpacity(0.55); h.triggerRepaint()
    hn = root.findLayer(h.id()); clone = hn.clone(); dn = root.findLayer(d.id()); dp = dn.parent()
    if hn.parent() is not dp or dp.children().index(hn) != dp.children().index(dn) - 1:
        dp.insertChildNode(dp.children().index(dn), clone); hn.parent().removeChildNode(hn)   # hillshade above the colours


ESA = {10: ("Tree cover", "#006400"), 20: ("Shrubland", "#ffbb22"), 30: ("Grassland", "#ffff4c"), 40: ("Cropland", "#f096ff"),
       50: ("Built-up", "#fa0000"), 60: ("Bare / sparse vegetation", "#b4b4b4"), 70: ("Snow and ice", "#f0f0f0"),
       80: ("Permanent water", "#0064c8"), 90: ("Herbaceous wetland", "#0096a0")}


def style_wc():
    w = L("ESA WorldCover 2021")
    cls = [QgsPalettedRasterRenderer.Class(v, QColor(col), lab) for v, (lab, col) in ESA.items()]
    w.setRenderer(QgsPalettedRasterRenderer(w.dataProvider(), 1, cls)); w.triggerRepaint()


def access_colours(fixed):
    near, far = L("Within 2 km of a hospital"), L("More than 2 km from a hospital")
    if fixed:
        RQ.single(near, fill="#2c7bb6", stroke="#1a4f7a", width=0.4, opacity=0.75)
        s = QgsFillSymbol.createSimple({"color": "#fdae61", "outline_color": "#b35806", "outline_width": "0.4"})
        lp = QgsLinePatternFillSymbolLayer(); lp.setLineAngle(45); lp.setDistance(2.2); lp.setColor(QColor("#b35806")); s.appendSymbolLayer(lp)
        s.setOpacity(0.75); far.setRenderer(QgsSingleSymbolRenderer(s))
    else:
        RQ.single(near, fill="#1a9850", stroke="#1a9850", width=0.3, opacity=0.7)
        RQ.single(far, fill="#d73027", stroke="#d73027", width=0.3, opacity=0.7)
    near.triggerRepaint(); far.triggerRepaint()


def preview(mode):
    builtins.T_PREVIEW = mode                       # what the picture simulates (see qgis_tutor._preview)
    c.setPreviewModeEnabled(mode is not None)
    if mode is not None:
        c.setPreviewMode(mode)
    c.refresh()


def label_layers(urdu_font, overlap):
    for name, field, fam, size, dy in (("Quetta district tehsils, bilingual", '"adm3_name"', "Arial", 12, -4.0),
                                       ("Tehsil names in Urdu (Nastaliq)", '"name_ur"', urdu_font, 18 if "Nastaleeq" in urdu_font else 15, 5.0)):
        lyr = L(name); s = lyr.labeling().settings() if lyr.labeling() else QgsPalLayerSettings()
        f = s.format(); fnt = f.font(); fnt.setFamily(fam); f.setFont(fnt); f.setSize(size); s.setFormat(f)
        s.fieldName = field; s.isExpression = True; s.yOffset = dy
        ps = s.placementSettings()
        ps.setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired if overlap else Qgis.LabelOverlapHandling.PreventOverlap)
        s.setPlacementSettings(ps); lyr.setLabeling(QgsVectorLayerSimpleLabeling(s)); lyr.setLabelsEnabled(True); lyr.triggerRepaint()


def submenu(menu_name, item):
    m = T.menu(menu_name)
    a = next(a for a in m.actions() if a.text().replace("&", "").startswith(item))
    sub = a.menu(); sub.popup(m.mapToGlobal(m.actionGeometry(a).topRight())); QApplication.processEvents()
    builtins._menus = (m, sub); return sub


def close_menus():
    for x in getattr(builtins, "_menus", ()):
        x.close()


def modal(title):
    return lambda: T.top(title)


def reject(title):
    return lambda: (T.top(title) or mw).close() if T.top(title) else None


def tool(alg, params):
    return dict(setup=lambda: T.tool(alg, params), target=lambda: builtins._dlg, teardown=lambda: builtins._dlg.window().close(), wait=1500)


def toolbar_of(window, tip):
    from qgis.PyQt.QtWidgets import QToolButton
    return next((b for b in window.findChildren(QToolButton) if b.isVisible() and tip.lower() in (b.toolTip() or b.text()).lower()), None)


def attr_table(name):
    def f():
        builtins._at = iface.showAttributeTable(L(name))
    return f


def raster_calc():
    T.action("Raster Calculator").trigger()


def fill_raster_calc():
    d = T.top("Raster Calculator")
    if d:
        ed = next((w for w in d.findChildren((QTextEdit, QPlainTextEdit)) if w.isVisible()), None)
        if ed:
            ed.setPlainText('"Population (people per pixel)@1" / 0.00742')


def processing_history():
    m = next(a.menu() for a in mw.menuBar().actions() if a.text().replace("&", "") == "Processing")
    next(a for a in m.actions() if a.text().replace("&", "").startswith("History")).trigger()


def model_designer():
    m = next(a.menu() for a in mw.menuBar().actions() if a.text().replace("&", "") == "Processing")
    next(a for a in m.actions() if "Model Designer" in a.text().replace("&", "") or "Graphical Modeler" in a.text().replace("&", "")).trigger()
    QApplication.processEvents(); w = T.top("Model Designer")
    if w:
        w.showMaximized()


def label_subpage(page):
    """Layer Properties > Labels: select a sub-page (Text, Formatting, Buffer, Placement ...) of the label settings."""
    from qgis.PyQt.QtWidgets import QListWidget
    d = T.top("Layer Properties")
    for lw in (d.findChildren(QListWidget) if d else []):
        hit = lw.findItems(page, Qt.MatchFlag.MatchExactly)
        if hit and lw.isVisible():
            lw.setCurrentItem(hit[0])
    QApplication.processEvents(); return d


def field_calc_urdu():
    """Field Calculator on the tehsils, filled as in the chapter: new text field name_ur with the CASE expression."""
    from qgis.PyQt.QtWidgets import QComboBox
    d = T.top(TEH) or T.top("Field Calculator")
    if d is None:
        return None
    nm = next((w for w in d.findChildren(QLineEdit) if w.objectName() == "mOutputFieldNameLineEdit"), None)
    if nm:
        nm.setText("name_ur")
    ty = next((w for w in d.findChildren(QComboBox) if w.objectName() == "mOutputFieldTypeComboBox"), None)
    if ty:
        k = next((i for i in range(ty.count()) if "Text" in ty.itemText(i)), 0); ty.setCurrentIndex(k)
    expr = ("CASE WHEN \"adm3_name\" = 'Panjpai' THEN 'پنجپائی' WHEN \"adm3_name\" = 'Quetta City' THEN 'کوئٹہ شہر' "
            "WHEN \"adm3_name\" = 'Quetta Saddar' THEN 'کوئٹہ صدر' END")
    from qgis.gui import QgsExpressionBuilderWidget
    b = T.cast(d, "builder", QgsExpressionBuilderWidget)
    if b:
        b.setExpressionText(expr)
    QApplication.processEvents(); return d


def field_calc():
    iface.setActiveLayer(L("Districts: extraction and conflict")); T.action("Open Field Calculator").trigger()


def fill_field_calc():
    from qgis.gui import QgsExpressionBuilderWidget
    d = T.top("Districts") or T.top("Field Calculator")
    b = T.cast(d, "builder", QgsExpressionBuilderWidget)
    if b:
        b.setExpressionText('"n_extract" / ("area_sqkm" / 1000)')
    if d:
        name = next((w for w in d.findChildren(QLineEdit) if w.isVisible() and w.objectName() == "mOutputFieldNameLineEdit"), None)
        if name:
            name.setText("extract_per_1000km2")


def plugin_search():
    """Plugin Manager: type QuickOSM in its search box and select the plugin, as a reader would."""
    from qgis.PyQt.QtWidgets import QListView
    import time
    d = T.top("Plugins")
    if d is None:
        return None
    s = next(w for w in d.findChildren(QLineEdit) if w.isVisible() and "search" in (w.placeholderText() or "").lower())
    builtins._pm_search = s; s.setText("QuickOSM")
    for _ in range(10):
        QApplication.processEvents(); time.sleep(0.1)
    v = next((w for w in d.findChildren(QListView) if w.isVisible() and w.model() and w.model().rowCount() and w.width() > 200), None)
    if v:
        v.setCurrentIndex(v.model().index(0, 0)); v.clicked.emit(v.model().index(0, 0))
    for _ in range(15):
        QApplication.processEvents(); time.sleep(0.1)
    return d


def options(page):
    def f():
        T.action("Options").trigger()
    return f


def options_page(page):
    from qgis.PyQt.QtWidgets import QListView
    d = T.top("Options")
    for v in (d.findChildren(QListView) if d else []):
        m = v.model()
        for r in range(m.rowCount()):
            if m.index(r, 0).data() == page:
                v.setCurrentIndex(m.index(r, 0))
    return d


def crs_filter():
    d = T.top("Project Properties")
    f = next((w for w in d.findChildren(QLineEdit) if w.isVisible() and "filter" in (w.placeholderText() or w.objectName()).lower()), None) if d else None
    if f:
        f.setText("32642")


def quickosm(tab):
    import qgis.utils
    q = qgis.utils.plugins["QuickOSM"]; q.openMainWindow(); QApplication.processEvents()
    d = T.top("QuickOSM")
    if d:
        d.setModal(False)
    builtins._q = d
    return d


def qosm_fill(key, value, place=None, extent=None):
    def f():
        from qgis.PyQt.QtWidgets import QComboBox
        d = builtins._q
        if d is None:
            return
        boxes = [w for w in d.findChildren(QComboBox) if w.isVisible() and w.isEditable()]
        for w, v in zip(boxes, (key, value)):
            w.setEditText(v)
        if place:
            pl = next((w for w in d.findChildren(QComboBox) if w.isVisible() and "place" in w.objectName().lower()), None)
            if pl:
                pl.setEditText(place)
    return f


def setup_boundaries():
    B = WORK + "bounds/"
    for f, nm in (("division_hdx2022", "Quetta Division, HDX 2022 (four districts)"), ("quetta_hdx2022", "Quetta district, HDX 2022"),
                  ("quetta_geoboundaries2019", "Quetta district, geoBoundaries 2019"), ("quetta_older_set", "Quetta district, older set (2010s)"),
                  ("quetta_pb_constituencies_old", "Provincial assembly seats PB-1 to PB-6 (pre-2018)"),
                  ("quetta_union_councils_old", "Union councils (older set, incomplete)")):
        ensure_vec(B + f + ".gpkg", nm, "Boundaries compared")
    RQ.single(L("Quetta Division, HDX 2022 (four districts)"), fill="#ececec", stroke="#8c8c8c", width=0.4)
    RQ.label(L("Quetta Division, HDX 2022 (four districts)"), "adm2_name", size=10)
    RQ.single(L("Quetta district, HDX 2022"), fill=None, stroke="#0b4f8a", width=1.0)
    RQ.single(L("Quetta district, geoBoundaries 2019"), fill=None, stroke="#e66101", width=0.9); RQ.dashed(L("Quetta district, geoBoundaries 2019")) if hasattr(RQ, "dashed") else None
    RQ.single(L("Quetta district, older set (2010s)"), fill=None, stroke="#5e3c99", width=1.0)
    pb = L("Provincial assembly seats PB-1 to PB-6 (pre-2018)"); cols = ["#a6cee3", "#fdbf6f", "#b2df8a", "#cab2d6", "#fb9a99", "#ffff99"]
    RQ.cat(pb, "PA", [(v, v, cols[i]) for i, v in enumerate(sorted(f["PA"] for f in pb.getFeatures()))], opacity=0.75)
    RQ.label(pb, "PA", size=11)
    RQ.single(L("Union councils (older set, incomplete)"), fill=None, stroke="#7a7a7a", width=0.25)


S2s, S2w = "Sentinel-2 summer (27 Sep 2025)", "Sentinel-2 winter (19 Feb 2026)"
TEH = "Quetta district tehsils, bilingual"


def sat(name, bands=None, also=()):
    def f():
        if bands:
            rgb(name, bands)
        only(name, *also, basemap=False); zoom(S2s, 1.0); iface.setActiveLayer(L(name))
    return f


RAWS2 = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/data/raw/sentinel2_2025-09-27/"
WORKD = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/data/work/"


def s2_subs():
    import glob
    from osgeo import gdal
    return [gdal.Open(x).GetMetadata("SUBDATASETS")["SUBDATASET_1_NAME"] for x in sorted(glob.glob(RAWS2 + "*.SAFE/MTD_MSIL2A.xml"))]


def favourite_raw():
    """Browser: add the download folder as a Favorite (right-click > Add as a Favorite), then open it."""
    from qgis.PyQt.QtWidgets import QTreeView
    tv = next(v for v in T.dock("Browser").findChildren(QTreeView) if v.isVisible())
    m = tv.model()
    while hasattr(m, "sourceModel") and not hasattr(m, "addFavoriteDirectory"):
        m = m.sourceModel()
    fav = m.index(0, 0)
    if not any(str(m.index(r, 0, fav).data()) == "raw" for r in range(m.rowCount(fav))):
        m.addFavoriteDirectory(r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/data/raw")
    return T.browser_open("Favorites", "raw", "sentinel2_2025-09-27", "T42RTU")


def add_raster_dialog():
    """Data Source Manager > Raster, with the scene's metadata file typed into Source."""
    T.action("Data Source Manager").trigger(); QApplication.processEvents()
    d = T.top("Data Source Manager")
    ix = T.find(d, "item:Raster")
    if isinstance(ix, tuple):
        ix[0].setCurrentIndex(ix[1])
    import glob
    path = sorted(glob.glob(RAWS2 + "*T42RTU*.SAFE/MTD_MSIL2A.xml"))[0]
    from qgis.gui import QgsFileWidget
    fw = next((w for w in d.findChildren(QgsFileWidget) if w.isVisible()), None)
    if fw:
        fw.setFilePath(path.replace("/", "\\"))
    return d


def show_clip():
    lyr = (P.mapLayersByName("Sentinel-2 L2A, 27 Sep 2025, Quetta valley (clipped)") or [None])[0]
    if lyr is None:
        lyr = QgsRasterLayer(WORKD + "s2_20250927_10m_quetta.tif", "Sentinel-2 L2A, 27 Sep 2025, Quetta valley (clipped)")
        P.addMapLayer(lyr, False); (root.findGroup("Sentinel-2, 27 Sep 2025 (downloaded)") or root.insertGroup(0, "Sentinel-2, 27 Sep 2025 (downloaded)")).addLayer(lyr)
    rgb(lyr.name(), (1, 2, 3)); only(lyr.name(), basemap=False); zoom(lyr.name(), 1.0); iface.setActiveLayer(lyr)


PLAN = {
 "ch05a_public": [
  dict(name="ch05a_favourite", setup=favourite_raw, wait=4000, marks=lambda: ["item:Favorites", "item:sentinel2_2025-09-27"]),
  dict(name="ch05a_addraster", setup=lambda: setattr(builtins, "_dsm", add_raster_dialog()), wait=2500, target=lambda: builtins._dsm,
       marks=lambda: ["item:Raster", "Source", "Add"], teardown=lambda: builtins._dsm.close()),
  dict(name="ch05a_vrt", **tool("gdal:buildvirtualraster", {"INPUT": s2_subs(), "RESOLUTION": 0, "SEPARATE": False,
       "OUTPUT": WORKD + "s2_20250927_10m_mosaic.vrt"}), marks=lambda: ["Input layers", "Resolution", "Place each input file", "Virtual"]),
  dict(name="ch05a_clip", **tool("gdal:cliprasterbyextent", {"INPUT": WORKD + "s2_20250927_10m_mosaic.vrt",
       "PROJWIN": "287788.8,331708.8,3320078.5,3354078.5 [EPSG:32642]", "DATA_TYPE": 0, "EXTRA": "-b 1 -b 2 -b 3 -b 4",
       "OUTPUT": WORKD + "s2_20250927_10m_quetta.tif"}), marks=lambda: ["Input layer", "Clipping extent", "Clipped (extent)"]),
  dict(name="ch05a_result", setup=show_clip, wait=6000, marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch05a_opentopo", **tool("OTDEMDownloader:OpenTopography DEM Downloader", {"DEMs": 3,
       "Extent": "287788.8,331708.8,3320078.5,3354078.5 [EPSG:32642]", "OT_AUTH_TOKEN": "", "OUTPUT": WORKD + "dem_cop30_quetta.tif"}),
       marks=lambda: ["Select DEM", "Define extent", "access key"]),
 ],
 "ch00_window": [
  dict(name="ch00_tour", setup=view(TEH, "Main roads (OSM)", "Quetta City boundary (OpenStreetMap)"),
       marks=lambda: [mw.menuBar(), next(t for t in mw.findChildren(QToolBar) if t.isVisible()), T.dock("Browser"), T.dock("Layers"), c, "EPSG:"]),
  dict(name="ch00_options", setup=options("General"), wait=2000, target=lambda: options_page("General"),
       marks=lambda: ["item:General", "UI theme", "Style"], teardown=reject("Options")),
  dict(name="ch00_panels", setup=lambda: submenu("View", "Panels"), wait=900, target=lambda: builtins._menus[1],
       marks=lambda: ["Browser", "Layers"], teardown=close_menus),
  dict(name="ch00_layers_tall", setup=lambda: T.dock("Browser").hide(), marks=lambda: [T.dock("Layers")], teardown=lambda: T.dock("Browser").show()),
  dict(name="ch00_pluginmenu", setup=lambda: setattr(builtins, "_menus", (T.menu("Plugins"),)), wait=900, target=lambda: builtins._menus[0],
       marks=lambda: ["Manage and Install"], teardown=close_menus),
  dict(name="ch00_pm", setup=lambda: T.action("Manage and Install Plugins").trigger(), wait=3500,
       target=plugin_search, marks=lambda: ["item:All", builtins._pm_search, "item:QuickOSM", "Reinstall Plugin"],
       teardown=reject("Plugins")),
 ],
 "ch01_crs": [
  dict(name="ch01_status", setup=view(TEH, "Main roads (OSM)"), marks=lambda: ["Coordinate", "EPSG:"]),
  dict(name="ch01_info", setup=lambda: T.layer_props(L("Quetta district tehsils (HDX)"), "Information"), wait=2200,
       target=modal("Layer Properties"), marks=lambda: ["item:Information"], teardown=reject("Layer Properties")),
  dict(name="ch01_projcrs", setup=lambda: T.project_props("CRS"), wait=2400, target=lambda: (crs_filter(), T.top("Project Properties"))[1],
       marks=lambda: ["Filter", "item:WGS 84 / UTM zone 42N"], teardown=reject("Project Properties")),
 ],
 "ch02_data": [
  dict(name="ch02_extract", **tool("native:extractbyattribute", {"INPUT": L("Tehsils of Pakistan (HDX COD-AB)").id(), "FIELD": "adm2_name", "OPERATOR": 0, "VALUE": "Quetta"}),
       marks=lambda: ["Input layer", "Selection attribute", "Operator", "Value"]),
  dict(name="ch02_qosm_name", **tool("quickosm:buildqueryinsidearea", {"KEY": "amenity", "VALUE": "hospital", "AREA": "Quetta"}),
       marks=lambda: ["Key, default", "Value, default", "Inside the area"]),
  dict(name="ch02_qosm_extent", **tool("quickosm:buildqueryextent", {"KEY": "highway", "VALUE": "", "EXTENT": "66.83,67.24,30.01,30.25 [EPSG:4326]"}),
       marks=lambda: ["Key, default", "Value, default", "Extent"]),
  dict(name="ch02_osm_result", setup=view("Hospitals mapped as points (OSM)", "Hospitals mapped as areas (OSM)", "Roads (OSM, QuickOSM)", TEH, frame=TEH, active="Roads (OSM, QuickOSM)"),
       marks=lambda: [T.dock("Layers"), c]),
 ],
 "ch02b_boundaries": [
  dict(name="ch02b_compare", setup=lambda: (setup_boundaries(), view("Quetta Division, HDX 2022 (four districts)", "Quetta district, HDX 2022",
       "Quetta district, geoBoundaries 2019", "Quetta district, older set (2010s)")()), marks=lambda: [T.dock("Layers"), c]),
  dict(name="ch02b_political", setup=view("Provincial assembly seats PB-1 to PB-6 (pre-2018)", "Union councils (older set, incomplete)",
       "Quetta district, older set (2010s)", frame="Quetta district, older set (2010s)"), marks=lambda: [T.dock("Layers"), c]),
 ],
 "ch03_access": [
  dict(name="ch03_font", setup=options("General"), wait=2000, target=lambda: options_page("General"),
       marks=lambda: ["Icon size", "Font", "Size"], teardown=reject("Options")),
  dict(name="ch03_preview_menu", setup=lambda: submenu("View", "Preview Mode"), wait=900, target=lambda: builtins._menus[1],
       marks=lambda: ["Deuteranopia", "Protanopia", "Achromatopsia"], teardown=close_menus),
  dict(name="ch03_rg_normal", setup=lambda: (access_colours(False), preview(None), view("Within 2 km of a hospital", "More than 2 km from a hospital", "Hospitals (UTM 42N)", frame="More than 2 km from a hospital")()), marks=lambda: []),
  dict(name="ch03_rg_deut", setup=lambda: preview(QgsPreviewEffect.PreviewMode.PreviewDeuteranope), wait=2500, marks=lambda: []),
  dict(name="ch03_fix_normal", setup=lambda: (access_colours(True), preview(None)), wait=2500, marks=lambda: []),
  dict(name="ch03_fix_deut", setup=lambda: preview(QgsPreviewEffect.PreviewMode.PreviewDeuteranope), wait=2500, marks=lambda: [], teardown=lambda: preview(None)),
  dict(name="ch03_labels", setup=lambda: T.layer_props(L(TEH), "Labels"), wait=2200, target=modal("Layer Properties"),
       marks=lambda: ["Single Labels", "Value", "item:Buffer"], teardown=reject("Layer Properties")),
 ],
 "ch04_map": [
  dict(name="ch04_fc", setup=lambda: (iface.setActiveLayer(L(TEH)), T.action("Open Field Calculator").trigger()), wait=2200,
       target=field_calc_urdu, marks=lambda: ["Output field name", "Output field type", "Expression"], teardown=reject(TEH)),
  dict(name="ch04_designer", setup=lambda: setattr(builtins, "_lw", T.designer("Quetta district map")), wait=2500, target=lambda: builtins._lw,
       marks=lambda: [toolbar_of(builtins._lw, "Add Map"), toolbar_of(builtins._lw, "Add Legend"), toolbar_of(builtins._lw, "Add Scale Bar"),
                      toolbar_of(builtins._lw, "Add Label"), "Items", "Item Properties"], teardown=lambda: builtins._lw.close()),
  dict(name="ch04_final", setup=lambda: setattr(builtins, "_lw", T.designer("Quetta district map")), wait=2500, target=lambda: builtins._lw,
       marks=lambda: [], teardown=lambda: builtins._lw.close()),
 ],
 "ch04b_urdu": [
  dict(name="ch04b_textpage", setup=lambda: T.layer_props(L("Tehsil names in Urdu (Nastaliq)"), "Labels"), wait=2200, target=lambda: label_subpage("Text"),
       marks=lambda: ["Value", "Font"], teardown=reject("Layer Properties")),
  dict(name="ch04b_naskh", setup=lambda: (label_layers("Noto Naskh Arabic", False), view(TEH, "Tehsil names in Urdu (Nastaliq)", "Main roads (OSM)", frame=TEH)()), wait=2500, marks=lambda: []),
  dict(name="ch04b_nastaliq", setup=lambda: label_layers("Jameel Noori Nastaleeq", True), wait=2500, marks=lambda: []),
  dict(name="ch04b_layout_export", setup=lambda: setattr(builtins, "_lw", T.designer("Quetta tehsils, Urdu")), wait=2500, target=lambda: builtins._lw,
       marks=lambda: [], teardown=lambda: builtins._lw.close()),
 ],
 "ch05_sat": [
  dict(name="ch05_sym", setup=lambda: T.layer_props(L(S2s), "Symbology"), wait=2200, target=modal("Layer Properties"),
       marks=lambda: ["Render type", "Red band", "Green band", "Blue band", "Min / Max"], teardown=reject("Layer Properties")),
  dict(name="ch05_true", setup=sat(S2s, (3, 2, 1)), marks=lambda: []),
  dict(name="ch05_cir", setup=sat(S2s, (4, 3, 2)), marks=lambda: []),
  dict(name="ch05_swir", setup=sat(S2s, (6, 4, 3)), marks=lambda: []),
  dict(name="ch05_snow", setup=sat(S2w, (5, 4, 3)), marks=lambda: []),
  dict(name="ch05_radar", setup=sat("Sentinel-1 radar (31 Aug 2025)", (1, 2, 1)), marks=lambda: []),
  dict(name="ch05_dem", setup=lambda: (style_dem(), only("Hillshade (from the DEM)", "Copernicus DEM 30 m", basemap=False), zoom(S2s, 1.0)), wait=3000, marks=lambda: []),
  dict(name="ch05_wc", setup=lambda: (style_wc(), sat("ESA WorldCover 2021")()), marks=lambda: []),
 ],
 "ch05a_access": [
  dict(name="ch05a_browser_stac", setup=lambda: T.browser_open("STAC", "Earth Search"), wait=4000, marks=lambda: [T.dock("Browser")]),
  dict(name="ch05a_window_s2", setup=sat(S2s, (3, 2, 1)), marks=lambda: [T.dock("Layers"), c, "EPSG:"]),
 ],
 "ch06_record": [
  dict(name="ch06_history", setup=processing_history, wait=2500, target=lambda: T.top("Processing History"), marks=lambda: [], teardown=reject("Processing History")),
  dict(name="ch06_model", setup=model_designer, wait=3000, target=lambda: T.top("Model Designer"),
       marks=lambda: ["Inputs"], teardown=reject("Model Designer")),
 ],
 "ch06b_save": [
  dict(name="ch06b_relative", setup=lambda: T.project_props("General"), wait=2400, target=modal("Project Properties"),
       marks=lambda: ["Project home", "Save paths", "Relative"], teardown=reject("Project Properties")),
  dict(name="ch06b_package", **tool("native:package", {"LAYERS": [l.id() for l in P.mapLayers().values() if isinstance(l, QgsVectorLayer) and l.providerType() == "ogr"][:19],
       "OUTPUT": r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/project/quetta_layers.gpkg", "OVERWRITE": True, "SAVE_STYLES": True, "SAVE_METADATA": True}),
       marks=lambda: ["Input layers", "Destination GeoPackage", "Overwrite", "Save layer styles"]),
  dict(name="ch06b_browser_gpkg", setup=lambda: T.browser_open("Project Home", "quetta_layers.gpkg"), wait=3000, marks=lambda: ["item:Project Home", "item:quetta_layers.gpkg"]),
 ],
 "ch07_questions": [
  dict(name="q07_attribute_table", setup=attr_table("Places (OpenStreetMap)"), wait=2500, target=lambda: builtins._at,
       marks=lambda: [toolbar_of(builtins._at.window(), "expression"), "amenity"], teardown=lambda: builtins._at.window().close()),
  dict(name="q09_expression_typed", setup=lambda: setattr(builtins, "_ex", QgsExpressionSelectionDialog(L("Places (OpenStreetMap)"), "\"amenity\" = 'hospital'", mw)) or builtins._ex.show(),
       wait=2000, target=lambda: builtins._ex, marks=lambda: ["Expression", "Select Features"], teardown=lambda: builtins._ex.close()),
  dict(name="q10_hospitals_selected", setup=lambda: (view("Places (OpenStreetMap)", TEH, frame=TEH)(), L("Places (OpenStreetMap)").selectByExpression("\"amenity\" = 'hospital'"), attr_table("Places (OpenStreetMap)")()),
       wait=2500, target=lambda: T.top("Places (OpenStreetMap)"), marks=lambda: ["selected"], teardown=lambda: (reject("Places (OpenStreetMap)")(), L("Places (OpenStreetMap)").removeSelection())),
  dict(name="q11_reproject_dialog", **tool("native:reprojectlayer", {"INPUT": QgsProcessingFeatureSourceDefinition(L("Places (OpenStreetMap)").id(), selectedFeaturesOnly=True), "TARGET_CRS": "EPSG:32642"}),
       marks=lambda: ["Input layer", "Selected features only", "Target CRS"]),
  dict(name="q13_buffer_dialog", **tool("native:buffer", {"INPUT": L("Hospitals (UTM 42N)").id(), "DISTANCE": 2000, "DISSOLVE": True}),
       marks=lambda: ["Input layer", "Distance", "Dissolve result"]),
  dict(name="q14_difference_dialog", **tool("native:difference", {"INPUT": L(TEH).id(), "OVERLAY": L("Within 2 km of a hospital").id()}),
       marks=lambda: ["Input layer", "Overlay layer"]),
  dict(name="q15_zonal_dialog", **tool("native:zonalstatisticsfb", {"INPUT": L("More than 2 km from a hospital").id(), "INPUT_RASTER": L("Population (people per pixel)").id(), "STATISTICS": [1]}),
       marks=lambda: ["Input layer", "Raster layer", "Statistics to calculate"]),
  dict(name="q16_answer_map", setup=lambda: (access_colours(False), view("Within 2 km of a hospital", "More than 2 km from a hospital", "Hospitals (UTM 42N)", frame="More than 2 km from a hospital")()), marks=lambda: [T.dock("Layers")]),
  dict(name="q17_count_points_dialog", **tool("native:countpointsinpolygon", {"POLYGONS": L("Balochistan districts").id(), "POINTS": L("Extraction sites (OSM)").id(), "FIELD": "n_extract"}),
       marks=lambda: ["Polygons", "Points", "Count field name"]),
  dict(name="q18_field_calculator", setup=field_calc, wait=2200, target=lambda: (fill_field_calc(), T.top("Districts") or T.top("Field Calculator"))[1],
       marks=lambda: ["Output field name", "Output field type", "Expression"], teardown=reject("Districts")),
  dict(name="q19_symbology_dialog", setup=lambda: T.layer_props(L("Districts: extraction and conflict"), "Symbology"), wait=2200, target=modal("Layer Properties"),
       marks=lambda: ["Graduated", "Value", "Mode", "Classes", "Classify", "OK"], teardown=reject("Layer Properties")),
  dict(name="q20_extraction_map", setup=view("Districts: extraction and conflict", "Extraction sites (OSM)"), marks=lambda: [T.dock("Layers")]),
  dict(name="q21_merge_dialog", setup=lambda: (ensure_vec(DATA + "places_overture.gpkg", "Places (Overture Maps)", "Earlier chapters"),
       T.tool("native:mergevectorlayers", {"LAYERS": [L("Places (OpenStreetMap)").id(), L("Places (Overture Maps)").id()], "CRS": "EPSG:32642"})),
       target=lambda: builtins._dlg, teardown=lambda: builtins._dlg.window().close(), wait=1800, marks=lambda: ["Input layers", "Destination CRS"]),
  dict(name="q22_join_location_dialog", **tool("native:joinbylocationsummary", {"INPUT": L("500 m grid: buildings and places").id(), "JOIN": L("Places (OSM + Overture merged)").id(), "PREDICATE": [0]}),
       marks=lambda: ["Join to features in", "Where the features"]),
  dict(name="q23_raster_calculator", setup=raster_calc, wait=2500, target=lambda: (fill_raster_calc(), T.top("Raster Calculator"))[1],
       marks=lambda: ["item:Population", "Raster Calculator Expression", "OK"], teardown=reject("Raster Calculator")),
  dict(name="q24_layout_q1", setup=lambda: setattr(builtins, "_lw", T.designer("Q1 hospital access")), wait=2500, target=lambda: builtins._lw,
       marks=lambda: [], teardown=lambda: builtins._lw.close()),
 ],
}


def go(chapters):
    T.maximise()
    T.begin(BOOK, "_shots")                    # captions stay in the chapter files; this only records the run
    steps = [s for ch in chapters for s in PLAN[ch]]
    T.run(steps)
    st = T.wait(60 + 8 * len(steps))
    import os
    for f in ("_shots.tex", "_shots.json"):
        p = os.path.join(BOOK, "tex", f)
        if os.path.exists(p) and f.endswith(".tex"):
            os.remove(p)
    return st


CH = globals().get("CH", "all")
print(go(list(PLAN) if CH == "all" else [CH]))
