# Captures every screenshot of Parts 0-2 in one Blender session.
# Run: blender --factory-startup --window-geometry 0 0 1600 900 start.blend --python shots_blender.py
# Each shot saves the whole Blender window to shots/raw/<name>.png and the marker boxes to shots/raw/marks.json;
# mark_shots.py then draws the numbered red markers.
import bpy, json, os
from math import radians, pi
from mathutils import Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw"); os.makedirs(RAW, exist_ok=True)
WORK = r"C:\Users\Owner\AppData\Local\design_tutorial"
MARKS = {}
C = bpy.context
WIN = C.window_manager.windows[0]
S = C.preferences.system.dpi / 72


def light_theme():
    for p in bpy.utils.preset_paths("interface_theme"):
        f = os.path.join(p, "Blender_Light.xml")
        if os.path.exists(f):
            bpy.ops.script.execute_preset(filepath=f, menu_idname="USERPREF_MT_interface_theme_presets")
            return


def area(t):
    return next(a for a in WIN.screen.areas if a.type == t)


def reg(a, t="WINDOW"):
    return next(r for r in a.regions if r.type == t)


def box(r, l=0, t=0, w=None, h=None, right=False, bottom=False):
    """Box inside region r in window pixels, origin top-left. Offsets in UI units scaled by S."""
    top = WIN.height - (r.y + r.height)
    x0 = r.x + (r.width - l * S - (w or 0) * S if right else l * S)
    y0 = top + (r.height - t * S - (h or 0) * S if bottom else t * S)
    x1 = x0 + (w * S if w else r.width - l * S)
    y1 = y0 + (h * S if h else r.height - t * S)
    return [round(x0), round(y0), round(x1), round(y1)]


class _R: pass


def TOPBAR():
    """The global top bar is not in screen.areas: it is the strip above the highest area."""
    r = _R(); r.x = 0; r.width = WIN.width
    r.y = max(a.y + a.height for a in WIN.screen.areas); r.height = WIN.height - r.y
    return r


def view():
    a = area("VIEW_3D"); return a, a.spaces.active, a.spaces.active.region_3d


def ov(a=None, r=None):
    a = a or area("VIEW_3D")
    return C.temp_override(window=WIN, screen=WIN.screen, area=a, region=r or reg(a))


def set_view(rot, dist, loc=(0, 0, 0), ortho=True):
    _, sp, r3 = view()
    r3.view_rotation = Euler(rot).to_quaternion()
    r3.view_distance = dist; r3.view_location = loc
    r3.view_perspective = "ORTHO" if ortho else "PERSP"


TOP, FRONT, RIGHT = (0, 0, 0), (pi / 2, 0, 0), (pi / 2, 0, pi / 2)
ISO = (radians(54.7356), 0, radians(45))
PERSP = (radians(63), 0, radians(46))


def clear():
    with ov():
        if C.object and C.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def prism(name, prof, depth, coll=None, loc=(0, 0, 0)):
    """Profile in the XZ plane (metres), extruded along +Y by depth."""
    n = len(prof)
    v = [(x, 0, z) for x, z in prof] + [(x, depth, z) for x, z in prof]
    f = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = loc
    (coll or C.scene.collection).objects.link(ob)
    return ob


def block(name, sx, sy, sz, loc=(0, 0, 0), coll=None):
    """Box with its lowest corner at loc and its origin at its centre, as Add > Mesh > Cube gives."""
    ob = prism(name, [(-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)], sy, coll)
    ob.data.transform(__import__("mathutils").Matrix.Translation((0, -sy / 2, 0)))
    ob.location = (loc[0] + sx / 2, loc[1] + sy / 2, loc[2] + sz / 2)
    return ob


def select(*obs):
    vl = WIN.view_layer; vl.update()
    for o in vl.objects:
        o.select_set(o in obs)
    if obs:
        vl.objects.active = obs[0]


def coll(name):
    c = bpy.data.collections.new(name); C.scene.collection.children.link(c); return c


def quad(on):
    a, sp, _ = view()
    if (len(sp.region_quadviews) > 0) != on:
        with ov(a):
            bpy.ops.screen.region_quadview()


def edit(on):
    with ov():
        bpy.ops.object.mode_set(mode="EDIT" if on else "OBJECT")
        if on:
            bpy.ops.mesh.select_all(action="SELECT")


def mm():
    u = C.scene.unit_settings; u.system = "METRIC"; u.scale_length = 1.0; u.length_unit = "MILLIMETERS"


def m():
    u = C.scene.unit_settings; u.system = "METRIC"; u.scale_length = 1.0; u.length_unit = "METERS"


# ---------------- shot list: (name, setup, marks) ----------------
def s_tour():
    light_theme()
    C.preferences.view.show_tooltips = False  # a resting pointer would otherwise leave tooltips in the shots
    p = area("PROPERTIES")  # widen the right-hand column so panels are legible
    try:  # refused while the pointer rests over the window; the default width is then kept
        with C.temp_override(window=WIN, screen=WIN.screen, area=p, region=reg(p)):
            bpy.ops.screen.area_move(x=p.x, y=p.y + p.height // 2, delta=-int(260 * S))
    except RuntimeError:
        print("area_move refused")


def k_tour():
    v = area("VIEW_3D")
    return [box(TOPBAR()), box(reg(v, "TOOLS")), box(reg(v, "HEADER")), box(reg(v)),
            box(reg(area("OUTLINER"))), box(reg(area("PROPERTIES"))), box(reg(min(WIN.screen.areas, key=lambda a: a.y)))]


def s_theme():
    a = area("VIEW_3D"); a.ui_type = "PREFERENCES"; C.preferences.active_section = "THEMES"


def k_theme():
    a = max(WIN.screen.areas, key=lambda a: a.width * a.height)
    print("THEME REGIONS", a.type, [r.type for r in a.regions])
    r = reg(a)
    return [box(r, 0, 0, 160, None), box(r, 160, 0, None, 60)]


def s_nav():
    max(WIN.screen.areas, key=lambda a: a.width * a.height).ui_type = "VIEW_3D"
    set_view(PERSP, 12, ortho=False)


def k_nav():
    r = reg(area("VIEW_3D"))
    return [box(r, 10, 40, 100, 100, right=True), box(r, 10, 145, 40, 135, right=True)]


def s_front():
    set_view(FRONT, 8)


def k_front():
    r = reg(area("VIEW_3D"))
    return [box(r, 50, 50, 260, 40), box(r, 10, 40, 100, 100, right=True)]


def s_units():
    m()
    p = area("PROPERTIES").spaces.active; p.context = "SCENE"


def k_units():
    a = area("PROPERTIES")
    return [box(reg(a, "NAVIGATION_BAR")), box(reg(a), 0, 0, None, 330)]


def s_save():
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "part0_interface.blend"))


def k_save():
    return [box(TOPBAR(), 25, 0, 40, 30), box(TOPBAR(), 0, 0, None, 30)]


def s_block():
    clear(); mm()
    ob = block("Block", 0.10, 0.06, 0.04); select(ob)
    view()[1].show_region_ui = True
    set_view(PERSP, 0.35, (0.05, 0.03, 0.02), ortho=False)


def k_block():
    a = area("VIEW_3D")
    return [box(reg(a, "UI")), box(reg(a), 0, 0, None, None)]


def s_quad_block():
    view()[1].show_region_ui = False
    quad(True)
    for r in view()[1].region_quadviews:
        r.view_distance = 0.16; r.view_location = (0.05, 0.03, 0.02)
    view()[2].view_distance = 0.35; view()[2].view_location = (0.05, 0.03, 0.02)


def k_quad():
    rs = [r for r in area("VIEW_3D").regions if r.type == "WINDOW"]
    rs.sort(key=lambda r: (-r.y, r.x))
    return [box(r) for r in rs]


def s_quad_step():
    clear(); mm()
    select(prism("Stepped block", [(0, 0), (.1, 0), (.1, .02), (.05, .02), (.05, .04), (0, .04)], .06))


def s_quad_bracket():
    clear(); mm()
    select(prism("L-bracket", [(0, 0), (.08, 0), (.08, .01), (.01, .01), (.01, .06), (0, .06)], .04))


def s_dims():
    quad(False)
    edit(True)
    _, sp, _ = view(); sp.overlay.show_extra_edge_length = True
    set_view(FRONT, 0.2, (0.04, 0, 0.03))


def k_dims():
    r = reg(area("VIEW_3D"))
    return [box(reg(area("VIEW_3D"), "HEADER"), 0, 0, 140, None), box(r, r.width / S / 2 - 260, r.height / S / 2 - 220, 520, 440)]


def s_section():
    edit(False)
    ob = bpy.data.objects["L-bracket"]
    cut = block("Section cutter", 0.12, 0.04, 0.1, (-0.02, -0.02, -0.02)); cut.display_type = "WIRE"
    mod = ob.modifiers.new("Section", "BOOLEAN"); mod.object = cut; mod.operation = "DIFFERENCE"
    cut.hide_set(True); select(ob)
    area("PROPERTIES").spaces.active.context = "MODIFIER"
    set_view(PERSP, 0.3, (0.04, 0.02, 0.03), ortho=False)


def k_section():
    a = area("PROPERTIES")
    return [box(reg(a, "NAVIGATION_BAR")), box(reg(a), 0, 0, None, 260), box(reg(area("VIEW_3D")), 200, 120, 500, 420)]


def s_iso():
    ob = bpy.data.objects["L-bracket"]; ob.modifiers.clear()
    set_view(ISO, 0.25, (0.04, 0.02, 0.03))


def k_iso():
    return [box(reg(area("VIEW_3D")), 50, 50, 260, 40)]


def s_snap():
    clear(); m()
    ts = C.scene.tool_settings; ts.use_snap = True; ts.snap_elements = {"VERTEX"}
    set_view(PERSP, 6, ortho=False)


def k_snap():
    h = reg(area("VIEW_3D"), "HEADER")
    mid = h.width / S / 2
    return [box(h, mid - 10, 0, 140, None)]


def table(c):
    top = block("Table top", 1.2, 0.8, 0.04, (0, 0, 0.71), c)
    legs = [block("Leg %d" % (i + 1), 0.05, 0.05, 0.71, (x, y, 0), c)
            for i, (x, y) in enumerate([(0.05, 0.05), (1.1, 0.05), (1.1, 0.7), (0.05, 0.7)])]
    return top, legs


def s_table():
    c = coll("Table"); top, legs = table(c); select(top)
    view()[1].show_region_ui = True
    set_view(PERSP, 3.2, (0.6, 0.4, 0.4), ortho=False)


def k_table():
    a = area("VIEW_3D")
    return [box(reg(a, "UI")), box(reg(area("OUTLINER")))]


def s_measure():
    view()[1].show_region_ui = False
    edit(True); view()[1].overlay.show_extra_edge_length = True
    set_view(FRONT, 2.0, (0.6, 0, 0.38))


def k_measure():
    return [box(reg(area("VIEW_3D"), "HEADER"), 0, 0, 140, None)]


def s_stair():
    edit(False)
    bpy.data.collections["Table"].hide_viewport = True
    c = coll("Staircase")
    st = block("Step", 0.9, 0.25, 0.18, (2, 0, 0), c)
    a = st.modifiers.new("Flight", "ARRAY"); a.count = 13; a.relative_offset_displace = (0, 1, 1)
    select(st)
    area("PROPERTIES").spaces.active.context = "MODIFIER"
    set_view(RIGHT, 4.5, (2.45, 1.6, 1.2))


def k_stair():
    a = area("PROPERTIES")
    return [box(reg(a), 0, 0, None, 300), box(reg(area("OUTLINER")))]


def s_final():
    bpy.data.collections["Table"].hide_viewport = False
    set_view(PERSP, 7, (1.5, 1.2, 0.8), ortho=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "part2_furniture.blend"))


def k_final():
    return [box(reg(area("OUTLINER"))), box(TOPBAR(), 0, 0, None, 30)]


SHOTS = [("_warmup", lambda: None, lambda: []), ("p0_tour", s_tour, k_tour), ("p0_theme", s_theme, k_theme), ("p0_nav", s_nav, k_nav),
         ("p0_front", s_front, k_front), ("p0_units", s_units, k_units), ("p0_save", s_save, k_save),
         ("p1_block", s_block, k_block), ("p1_quad_block", s_quad_block, k_quad),
         ("p1_quad_step", s_quad_step, k_quad), ("p1_quad_bracket", s_quad_bracket, k_quad),
         ("p1_dims", s_dims, k_dims), ("p1_section", s_section, k_section), ("p1_iso", s_iso, k_iso),
         ("p2_snap", s_snap, k_snap), ("p2_table", s_table, k_table), ("p2_measure", s_measure, k_measure),
         ("p2_stair", s_stair, k_stair), ("p2_final", s_final, k_final)]
state = {"i": 0, "phase": 0}


def tick():
    i = state["i"]
    if i >= len(SHOTS):
        json.dump(MARKS, open(os.path.join(RAW, "marks.json"), "w"), indent=1)
        bpy.ops.wm.quit_blender(); return None
    name, setup, marks = SHOTS[i]
    try:
        if state["phase"] == 0:
            try:
                setup()
            except RuntimeError:  # e.g. area_move refuses while the pointer is over a region: wait and retry
                state["retry"] = state.get("retry", 0) + 1
                if state["retry"] < 60:
                    return 1.0
                raise
            for a in WIN.screen.areas:
                a.tag_redraw()
            state["phase"] = 1; return 2.0
        with C.temp_override(window=WIN, screen=WIN.screen):
            bpy.ops.screen.screenshot(filepath=os.path.join(RAW, name + ".png"))
        MARKS[name] = {"size": [WIN.width, WIN.height], "boxes": marks()}
    except Exception as e:  # keep going; the failure is recorded
        MARKS[name] = {"error": repr(e)}
        print("SHOT FAILED", name, e)
    state["i"] += 1; state["phase"] = 0
    return 0.5


bpy.app.timers.register(tick, first_interval=3.0)
