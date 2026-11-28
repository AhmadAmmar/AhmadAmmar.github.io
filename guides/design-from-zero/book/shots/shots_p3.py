# Part 3 shots: studio and two-bedroom terraced house, plans, dimensions and a title block.
# Run: blender --factory-startup --window-geometry 0 0 1600 900 start.blend --python shots_p3.py
import bpy, os
NO_TICK = True
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_blender.py")
exec(compile(open(_SB, encoding="utf-8").read(), _SB, "exec"))

T, H = 0.3, 2.6          # studio external wall thickness and storey height (m)
D, W = 2.1, (0.9, 2.1)   # door head (m); window sill and head (m)


def studio(c):
    b = []
    b += wall("x", -T, 6 + T, -T, 0, 0, H, [(0.5, 1.4, 0, D), (3.0, 4.2) + W])        # front: door, window
    b += wall("x", -T, 6 + T, 4.5, 4.5 + T, 0, H, [(2.0, 3.2) + W])                   # back: window
    b += wall("y", 0, 4.5, -T, 0, 0, H) + wall("y", 0, 4.5, 6, 6 + T, 0, H)          # side walls
    b += wall("y", 2.7, 4.5, 4.0, 4.1, 0, H) + wall("x", 4.1, 6, 2.7, 2.8, 0, H, [(4.3, 5.0, 0, D)])  # shower room
    return boxes_mesh("Studio walls", b, c)


# Two-bedroom terraced house: 5.0 m x 9.0 m external, 230 mm solid brick, ground 2.6 m, first floor at 2.7 m.
E, X1, Y1, Z1 = 0.23, 5.0, 9.0, 2.7


def house(cg, cf):
    g = []
    g += wall("x", 0, X1, 0, E, 0, H, [(0.4, 1.3, 0, D), (2.2, 3.8) + W])               # front: door, bay window
    g += wall("x", 0, X1, Y1 - E, Y1, 0, H, [(2.0, 3.2) + W, (3.6, 4.5, 0, D)])         # back: window, door
    g += wall("y", E, Y1 - E, 0, E, 0, H) + wall("y", E, Y1 - E, X1 - E, X1, 0, H)    # party walls
    g += wall("x", E, X1 - E, 4.2, 4.3, 0, H, [(2.0, 2.8, 0, D)])                     # living / kitchen
    stair = [(E, 4.3 + i * 0.25, i * 0.2, 1.13, 4.55 + i * 0.25, (i + 1) * 0.2) for i in range(13)]
    f = []
    f += wall("x", 0, X1, 0, E, Z1, 2.5, [(1.6, 3.4) + W])
    f += wall("x", 0, X1, Y1 - E, Y1, Z1, 2.5, [(2.4, 3.4) + W, (1.5, 2.1, 1.2, 2.1)])
    f += wall("y", E, Y1 - E, 0, E, Z1, 2.5) + wall("y", E, Y1 - E, X1 - E, X1, Z1, 2.5)
    f += wall("x", E, X1 - E, 4.2, 4.3, Z1, 2.5, [(0.3, 1.05, 0, D)])                 # bedroom 1 / landing
    f += wall("y", 4.3, Y1 - E, 1.13, 1.23, Z1, 2.5, [(4.6, 5.4, 0, D), (7.5, 8.2, 0, D)])  # landing / rooms
    f += wall("x", 1.23, X1 - E, 7.0, 7.1, Z1, 2.5)                                    # bedroom 2 / bathroom
    floor = [(E, E, Z1 - 0.1, X1 - E, Y1 - E, Z1)]
    a = boxes_mesh("Ground floor walls", g, cg); boxes_mesh("Stair", stair, cg)
    b = boxes_mesh("First floor walls", f, cf); boxes_mesh("First floor", floor, cf)
    return a, b


def s_studio():
    light_theme(); C.preferences.view.show_tooltips = False
    clear(); m(); c = coll("Studio"); select(studio(c))
    set_view(PERSP, 14, (3, 2.2, 1), ortho=False)


def k_studio():
    return [box(reg(area("OUTLINER"))), box(reg(area("VIEW_3D")), 250, 120, 700, 520)]


def s_studio_plan():
    plan_camera("Plan camera", 3, 2.0, 10); drawing_look()
    select(bpy.data.objects["Plan camera"])
    area("PROPERTIES").spaces.active.context = "DATA"
    view()[2].view_perspective = "CAMERA"


def k_studio_plan():
    a = area("PROPERTIES")
    return [box(reg(a), 0, 0, None, 260), box(reg(area("VIEW_3D")), 200, 60, 900, 640)]


def s_house():
    clear(); model_look(); C.scene.camera = None
    cg, cf = coll("Ground floor"), coll("First floor"); house(cg, cf)
    set_view(PERSP, 22, (2.5, 4.5, 2.5), ortho=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "part3_house.blend"))


def k_house():
    return [box(reg(area("OUTLINER")))]


def s_ground_plan():
    bpy.data.collections["First floor"].hide_viewport = True
    dc = coll("Dimensions")
    dim((0, 0), (X1, 0), -0.6, 1.0, dc); dim((0, 0), (0, Y1), -0.6, 1.0, dc)
    dim((E, 4.3), (E, Y1 - E), 1.4, 1.0, dc); dim((E, E), (X1 - E, E), 0.6, 1.0, dc)
    plan_camera("Plan camera", 2.6, 3.4, 14.85); drawing_look()
    view()[2].view_perspective = "CAMERA"


def k_ground_plan():
    return [box(reg(area("OUTLINER")))]


def s_title():
    tc = coll("Title block")
    x0, x1, y0, y1 = -2.45, 7.65, -3.6, -1.3            # frame inside the A4 sheet at 1:50
    w = 0.02
    boxes_mesh("Title frame", [(x0, y0, 1, x1, y0 + w, 1), (x0, y1 - w, 1, x1, y1, 1), (x0, y0, 1, x0 + w, y1, 1),
                               (x1 - w, y0, 1, x1, y1, 1), (3.0, y0, 1, 3.0 + w, y1, 1)], tc)
    text("Two-bedroom terraced house, Belfast", (x0 + 0.2, y1 - 0.5, 1), 0.3, tc, "Title")
    text("Ground floor plan", (x0 + 0.2, y1 - 1.0, 1), 0.25, tc, "Drawing")
    text("Scale 1:50 at A4    Dimensions in mm", (x0 + 0.2, y1 - 1.5, 1), 0.2, tc, "Scale")
    text("Drawing no. DFZ-03-01   Rev. A", (3.2, y1 - 0.5, 1), 0.2, tc, "Number")
    text("Drawn: course reader   Date: 2026-11-28", (3.2, y1 - 1.0, 1), 0.2, tc, "Drawn")
    text("N", (6.9, 8.3, 1), 0.5, tc, "North")
    boxes_mesh("North arrow", [(7.03, 7.0, 1, 7.07, 8.2, 1)], tc)
    C.scene.render.filepath = os.path.join(HERE, "..", "figs", "p3_drawing.png")
    bpy.ops.render.render(write_still=True)
    area("PROPERTIES").spaces.active.context = "OUTPUT"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "part3_house.blend"))


def k_title():
    return [box(reg(area("PROPERTIES")), 0, 0, None, 200), box(reg(area("VIEW_3D")), 0, 0, None, None)]


run([("_warmup", lambda: None, lambda: []), ("p3_studio", s_studio, k_studio),
     ("p3_studio_plan", s_studio_plan, k_studio_plan), ("p3_house", s_house, k_house),
     ("p3_ground_plan", s_ground_plan, k_ground_plan), ("p3_title", s_title, k_title)], "p3")
