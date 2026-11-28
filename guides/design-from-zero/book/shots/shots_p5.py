# Part 5 shots: Belfast terrain and OpenStreetMap buildings with BlenderGIS, and the house placed on a plot.
# Run with the user's preferences (BlenderGIS enabled); preferences are not saved.
import bpy, os
NO_TICK = True
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_blender.py")
exec(compile(open(_SB, encoding="utf-8").read(), _SB, "exec"))
C.preferences.use_preferences_save = False
GIS = os.path.join(WORK, "gis")


def s_crs():
    light_theme(); C.preferences.view.show_tooltips = False
    clear(); m()
    view()[1].show_region_ui = True


def k_crs():
    return [box(reg(area("VIEW_3D"), "UI")), box(reg(area("VIEW_3D"), "HEADER"))]


def s_dem():
    with ov():
        bpy.ops.importgis.georaster(filepath=os.path.join(GIS, "dem_3857.tif"), importMode="DEM_RAW",
                                    rastCRS="EPSG:3857", reprojection=False, fillNodata=True)
    dem = C.view_layer.objects.active; dem.name = "Terrain (Copernicus GLO-30)"
    set_view((radians(55), 0, radians(20)), 2600, dem.location, ortho=False)


def k_dem():
    return [box(reg(area("OUTLINER"))), box(reg(area("VIEW_3D")), 200, 80, 900, 600)]


def s_osm():
    dem = next(o for o in bpy.data.objects if o.name.startswith("Terrain"))
    with ov():
        bpy.ops.importgis.osm_file(filepath=os.path.join(GIS, "street_buildings.osm"), featureType={"way"},
                                   separate=True, buildingsExtrusion=True, defaultHeight=6.0, levelHeight=3.0,
                                   useElevObj=True, objElevLst="0")  # first mesh in the list: the terrain
    from mathutils import Vector
    bl = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Terrain")]
    pts = [o.matrix_world @ Vector(c) for o in bl for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    globals()["CENTRE"] = (lo + hi) / 2; select(); view()[1].show_region_ui = False
    print("OSM objects", len(bl), "extent", lo, hi)
    set_view((radians(50), 0, radians(25)), 650, CENTRE, ortho=False)


def k_osm():
    return [box(reg(area("OUTLINER"))), box(reg(area("VIEW_3D")))]


def s_house():
    from mathutils import Vector
    with bpy.data.libraries.load(os.path.join(WORK, "part3_house.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Ground floor walls", "First floor walls", "First floor", "Stair")]
    c = coll("Our house")
    for o in dst.objects:
        c.objects.link(o); o.location = (CENTRE[0], CENTRE[1], CENTRE[2])
    select(*dst.objects)
    view()[1].show_region_ui = True
    set_view((radians(60), 0, radians(30)), 45, CENTRE + Vector((2.5, 4.5, 3)), ortho=False)


def k_house():
    return [box(reg(area("VIEW_3D"), "UI")), box(reg(area("OUTLINER")))]


run([("_warmup", lambda: None, lambda: []), ("_crs", s_crs, k_crs), ("p5_dem", s_dem, k_dem),
     ("p5_osm", s_osm, k_osm), ("p5_house", s_house, k_house)], "p5")
