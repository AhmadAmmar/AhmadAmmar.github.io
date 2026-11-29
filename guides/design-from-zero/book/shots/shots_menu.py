# One open menu per Blender session (a popup stays open until the session ends).
# Run: blender --factory-startup --window-geometry 0 0 1600 900 start.blend --python shots_menu.py -- <shot> <menu> <state>
# The menu opens at the pointer position, so its place in the picture depends on where the pointer rests.
import bpy, os, sys
NO_TICK = True
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_blender.py")
exec(compile(open(_SB, encoding="utf-8").read(), _SB, "exec"))
SHOT, MENU, STATE = sys.argv[sys.argv.index("--") + 1:][:3]


def s_state():
    light_theme(); C.preferences.view.show_tooltips = False
    if STATE == "themes":
        a = area("VIEW_3D"); a.ui_type = "PREFERENCES"; C.preferences.active_section = "THEMES"
    elif STATE == "mm":
        clear(); mm()


def s_open():
    a = max(WIN.screen.areas, key=lambda a: a.width * a.height)
    with C.temp_override(window=WIN, screen=WIN.screen, area=a, region=reg(a)):
        bpy.ops.wm.call_menu(name=MENU)


def k_menu():
    return []


run([("_warmup", lambda: None, lambda: []), ("_state", s_state, lambda: []), (SHOT, s_open, k_menu)], SHOT)
