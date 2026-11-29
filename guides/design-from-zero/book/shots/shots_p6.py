# Part 6 shots: a procedural terrace with Geometry Nodes.
# Run: blender --factory-startup --window-geometry 0 0 1600 900 start.blend --python shots_p6.py
import bpy, os
NO_TICK = True
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_blender.py")
exec(compile(open(_SB, encoding="utf-8").read(), _SB, "exec"))


def house_shell():
    """Massing of the Part 3 house: 5.0 m x 9.0 m, eaves at 5.2 m, 35 degree gable roof with the ridge along X."""
    X, Y, E = 5.0, 9.0, 5.2; R = E + 4.5 * 0.7002
    v = [(0, 0, 0), (X, 0, 0), (X, Y, 0), (0, Y, 0), (0, 0, E), (X, 0, E), (X, Y, E), (0, Y, E), (0, Y / 2, R), (X, Y / 2, R)]
    f = [(0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7), (4, 5, 9, 8), (6, 7, 8, 9)]
    me = bpy.data.meshes.new("House shell"); me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new("House shell", me); coll("House").objects.link(ob); return ob


def terrace_tree(house):
    ng = bpy.data.node_groups.new("Terrace", "GeometryNodeTree")
    it = ng.interface
    it.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    s = it.new_socket("Houses", in_out="INPUT", socket_type="NodeSocketInt"); s.default_value = 8; s.min_value = 1
    s = it.new_socket("Plot width", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 5.0
    s = it.new_socket("Height variation", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 0.1
    s = it.new_socket("Seed", in_out="INPUT", socket_type="NodeSocketInt"); s.default_value = 0
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); gi.location = (-900, 0)
    go = N.new("NodeGroupOutput"); go.location = (500, 0)
    xyz = N.new("ShaderNodeCombineXYZ"); xyz.location = (-650, 120)
    line = N.new("GeometryNodeMeshLine"); line.location = (-420, 200)
    info = N.new("GeometryNodeObjectInfo"); info.location = (-420, -60); info.inputs["Object"].default_value = house
    add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.location = (-650, -260); add.inputs[0].default_value = 1.0
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "FLOAT"; rnd.location = (-420, -300)
    sc = N.new("ShaderNodeCombineXYZ"); sc.location = (-200, -300); sc.inputs[0].default_value = 1; sc.inputs[1].default_value = 1
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.location = (0, 100)
    real = N.new("GeometryNodeRealizeInstances"); real.location = (250, 100)
    L.new(gi.outputs["Houses"], line.inputs["Count"]); L.new(gi.outputs["Plot width"], xyz.inputs[0])
    L.new(xyz.outputs[0], line.inputs["Offset"])
    L.new(gi.outputs["Height variation"], add.inputs[1])
    fin = lambda n: next(x for x in rnd.inputs if x.name == n and x.type == "VALUE")
    fin("Min").default_value = 1.0; L.new(add.outputs[0], fin("Max"))                 # Min 1.0, Max 1 + variation
    L.new(gi.outputs["Seed"], rnd.inputs["Seed"])
    L.new(next(x for x in rnd.outputs if x.type == "VALUE"), sc.inputs[2])
    L.new(line.outputs["Mesh"], inst.inputs["Points"]); L.new(info.outputs["Geometry"], inst.inputs["Instance"])
    L.new(sc.outputs[0], inst.inputs["Scale"])
    L.new(inst.outputs["Instances"], real.inputs[0]); L.new(real.outputs[0], go.inputs[0])
    return ng


def s_setup():
    light_theme(); C.preferences.view.show_tooltips = False
    ne = C.preferences.themes[0].node_editor                 # light node editor background, as in the other shots
    for attr, col in (("grid", (0.80, 0.80, 0.80)),):
        try:
            setattr(ne, attr, col)
        except (AttributeError, TypeError):
            pass
    try:
        ne.space.back = (0.86, 0.86, 0.86)
    except (AttributeError, TypeError):
        pass
    clear(); m()
    h = house_shell(); h.hide_set(True)
    me = bpy.data.meshes.new("Terrace"); ob = bpy.data.objects.new("Terrace", me); coll("Street").objects.link(ob)
    mod = ob.modifiers.new("Terrace", "NODES"); mod.node_group = terrace_tree(h)
    select(ob)
    WIN.workspace = bpy.data.workspaces["Geometry Nodes"]


def s_nodes():
    for a in WIN.screen.areas:
        if a.type == "NODE_EDITOR":
            with C.temp_override(window=WIN, screen=WIN.screen, area=a, region=reg(a)):
                bpy.ops.node.view_all()
        if a.type == "VIEW_3D":
            r3 = a.spaces.active.region_3d; r3.view_rotation = Euler(PERSP).to_quaternion()
            r3.view_distance = 55; r3.view_location = (20, 4.5, 3)


def k_nodes():
    a = next(a for a in WIN.screen.areas if a.type == "NODE_EDITOR")
    v = next(a for a in WIN.screen.areas if a.type == "VIEW_3D")
    return [box(reg(a)), box(reg(v))]


def s_params():
    mod = bpy.data.objects["Terrace"].modifiers["Terrace"]
    ids = {s.name: s.identifier for s in mod.node_group.interface.items_tree if getattr(s, "in_out", "") == "INPUT"}
    for k, v in (("Houses", 12), ("Height variation", 0.2), ("Seed", 3)):
        x = getattr(mod.properties.inputs, ids[k])        # Blender 5: an input socket of the modifier
        if hasattr(x, "value"):
            x.value = v
        else:
            setattr(mod.properties.inputs, ids[k], v)
    print("INPUTS", [(k, getattr(mod.properties.inputs, ids[k])) for k in ids])
    bpy.data.objects["Terrace"].data.update()
    WIN.workspace = bpy.data.workspaces["Layout"]


def k_params():
    return [box(reg(area("PROPERTIES")), 0, 0, None, 330), box(reg(area("VIEW_3D")))]


def s_params2():
    area("PROPERTIES").spaces.active.context = "MODIFIER"
    set_view(PERSP, 75, (30, 4.5, 3), ortho=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "part6_terrace.blend"))


run([("_warmup", lambda: None, lambda: []), ("_setup", s_setup, lambda: []), ("p6_nodes", s_nodes, k_nodes),
     ("_params", s_params, lambda: []), ("p6_params", s_params2, k_params)], "p6")
