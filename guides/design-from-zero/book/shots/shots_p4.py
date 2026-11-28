# Part 4 shots: the IFC house (scripts/house_ifc.py) opened in Bonsai.
# Run with the user's preferences (Bonsai enabled), not --factory-startup. Preferences are not saved.
import bpy, os
NO_TICK = True
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_blender.py")
exec(compile(open(_SB, encoding="utf-8").read(), _SB, "exec"))
C.preferences.use_preferences_save = False
IFC = os.path.join(WORK, "ifc", "house.ifc")


def s_load():
    light_theme(); C.preferences.view.show_tooltips = False
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with ov():
        bpy.ops.bim.load_project(filepath=IFC)


def s_view():
    set_view(PERSP, 26, (2.5, 4.5, 3), ortho=False)


def k_load():
    return [box(reg(area("OUTLINER"))), box(reg(area("VIEW_3D")), 300, 100, 600, 560)]


def pick(name):
    ob = next(o for o in bpy.data.objects if o.name.endswith(name)); select(ob); return ob


def props(ctx):
    try:
        area("PROPERTIES").spaces.active.context = ctx
    except TypeError as e:  # the tab appears only after a redraw with the new active object: retry
        raise RuntimeError(e)


def s_wall():
    pick("G front wall"); props("OBJECT")


def k_wall():
    return [box(reg(area("PROPERTIES"))), box(reg(area("OUTLINER")))]


def s_material():
    area("PROPERTIES").spaces.active.context = "MATERIAL"


def k_material():
    return [box(reg(area("PROPERTIES")))]


def s_window():
    pick("Living room window"); props("OBJECT")
    set_view((radians(80), 0, 0), 9, (2.5, 0, 1.6), ortho=False)


def k_window():
    return [box(reg(area("PROPERTIES"))), box(reg(area("VIEW_3D")), 250, 150, 700, 500)]


def s_roof():
    pick("Roof front slope"); set_view((radians(75), 0, radians(30)), 26, (2.5, 4.5, 4), ortho=False)


run([("_warmup", lambda: None, lambda: []), ("_load", s_load, lambda: []), ("p4_load", s_view, k_load), ("p4_wall", s_wall, k_wall),
("p4_window", s_window, k_window),
     ("p4_roof", s_roof, lambda: [box(reg(area("OUTLINER")))])], "p4")
