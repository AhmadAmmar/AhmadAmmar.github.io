"""Two-bedroom Belfast terraced house as an IFC4 model, with a schedule and a validation report.

Run in the conda env with ifcopenshell:  python house_ifc.py <output folder>
Writes house.ifc, schedule.csv and validation.txt. Dimensions match Part 3 (5.0 m x 9.0 m, 230 mm solid brick).
"""
import csv, sys, os, logging, io
import numpy as np
import ifcopenshell, ifcopenshell.api as api, ifcopenshell.geom, ifcopenshell.util.shape as ushape
import ifcopenshell.validate, ifcopenshell.util.element as uel

out = sys.argv[1] if len(sys.argv) > 1 else "."
f = api.run("project.create_file", version="IFC4")
proj = api.run("root.create_entity", f, ifc_class="IfcProject", name="Design from zero")
api.run("unit.assign_unit", f)                                   # metres, square metres, cubic metres
model = api.run("context.add_context", f, context_type="Model")
body = api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW",
               parent=model)
site = api.run("root.create_entity", f, ifc_class="IfcSite", name="Belfast plot")
bldg = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Terraced house")
api.run("aggregate.assign_object", f, relating_object=proj, products=[site])
api.run("aggregate.assign_object", f, relating_object=site, products=[bldg])
storeys = {}
for name, z in (("Ground floor", 0.0), ("First floor", 2.7), ("Roof", 5.2)):
    s = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=name)
    api.run("aggregate.assign_object", f, relating_object=bldg, products=[s]); s.Elevation = z
    api.run("geometry.edit_object_placement", f, product=s, matrix=np.array(
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1.0]]))
    storeys[name] = s

def material(name, category):
    return api.run("material.add_material", f, name=name, category=category)

brick, plaster = material("Clay brick", "brick"), material("Gypsum plaster", "plaster")
timber, concrete = material("Timber", "wood"), material("Concrete", "concrete")
slate = material("Slate", "stone")

def wall_type(name, layers):
    t = api.run("root.create_entity", f, ifc_class="IfcWallType", name=name)
    ls = api.run("material.add_material_set", f, name=name, set_type="IfcMaterialLayerSet")
    for m, th in layers:
        l = api.run("material.add_layer", f, layer_set=ls, material=m); l.LayerThickness = th
    api.run("material.assign_material", f, products=[t], type="IfcMaterialLayerSet", material=ls)
    return t

EXT = wall_type("Solid brick 230 + plaster", [(brick, 0.215), (plaster, 0.015)])
INT = wall_type("Stud partition 100", [(plaster, 0.0125), (timber, 0.075), (plaster, 0.0125)])

def place(el, x, y, z, rot=0.0):
    c, s = np.cos(rot), np.sin(rot)
    api.run("geometry.edit_object_placement", f, product=el,
            matrix=np.array([[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1.0]]))

def wall(name, typ, x, y, length, rot, storey, thickness, height):
    w = api.run("root.create_entity", f, ifc_class="IfcWall", name=name)
    api.run("type.assign_type", f, related_objects=[w], relating_type=typ)
    rep = api.run("geometry.add_wall_representation", f, context=body, length=length, height=height,
                  thickness=thickness)
    api.run("geometry.assign_representation", f, product=w, representation=rep)
    place(w, x, y, storeys[storey].Elevation, rot)
    api.run("spatial.assign_container", f, relating_structure=storeys[storey], products=[w])
    return w

def opening(w, cls, name, along, sill, width, height, thickness):
    """Void in wall w at distance `along` from its start, filled by a door or window."""
    o = api.run("root.create_entity", f, ifc_class="IfcOpeningElement", name=name + " opening")
    rep = api.run("geometry.add_wall_representation", f, context=body, length=width, height=height,
                  thickness=thickness + 0.02)
    api.run("geometry.assign_representation", f, product=o, representation=rep)
    m = ifcopenshell.util.placement.get_local_placement(w.ObjectPlacement).copy()
    m[:3, 3] *= ifcopenshell.util.unit.calculate_unit_scale(f)          # project unit (mm) to metres
    p = m @ np.array([along, -0.01, sill, 1.0])
    rot = np.arctan2(m[1, 0], m[0, 0]); place(o, p[0], p[1], p[2], rot)
    api.run("feature.add_feature", f, feature=o, element=w)
    el = api.run("root.create_entity", f, ifc_class=cls, name=name)
    el.OverallWidth, el.OverallHeight = width, height
    rep = api.run("geometry.add_wall_representation", f, context=body, length=width, height=height, thickness=0.06)
    api.run("geometry.assign_representation", f, product=el, representation=rep)
    place(el, p[0], p[1] + 0.08 * np.cos(rot), p[2], rot)
    api.run("feature.add_filling", f, opening=o, element=el)
    api.run("spatial.assign_container", f, relating_structure=storeys["Ground floor"] if p[2] < 2.6 else
            storeys["First floor"], products=[el])

import ifcopenshell.util.placement, ifcopenshell.util.unit  # noqa: E402
E, X, Y = 0.23, 5.0, 9.0
for st, h in (("Ground floor", 2.6), ("First floor", 2.5)):
    tag = "G" if st == "Ground floor" else "F"
    front = wall(f"{tag} front wall", EXT, 0, 0, X, 0, st, E, h)
    back = wall(f"{tag} back wall", EXT, 0, Y - E, X, 0, st, E, h)
    wall(f"{tag} party wall left", EXT, E, E, Y - 2 * E, np.pi / 2, st, E, h)
    wall(f"{tag} party wall right", EXT, X, E, Y - 2 * E, np.pi / 2, st, E, h)
    wall(f"{tag} partition", INT, E, 4.2, X - 2 * E, 0, st, 0.1, h)
    if tag == "G":
        opening(front, "IfcDoor", "Front door", 0.4, 0.0, 0.9, 2.1, E)
        opening(front, "IfcWindow", "Living room window", 2.2, 0.9, 1.6, 1.2, E)
        opening(back, "IfcWindow", "Kitchen window", 2.0, 0.9, 1.2, 1.2, E)
        opening(back, "IfcDoor", "Back door", 3.6, 0.0, 0.9, 2.1, E)
    else:
        opening(front, "IfcWindow", "Bedroom 1 window", 1.6, 0.9, 1.8, 1.2, E)
        opening(back, "IfcWindow", "Bedroom 2 window", 2.4, 0.9, 1.0, 1.2, E)
        opening(back, "IfcWindow", "Bathroom window", 1.5, 1.2, 0.6, 0.9, E)

def slab(name, z, depth, storey, cls="IfcSlab", poly=None, tilt=0.0, x=0.0, y=0.0, turn=0.0):
    """Extruded slab; tilt rotates it about its local X axis (roof pitch), turn about the vertical axis."""
    s = api.run("root.create_entity", f, ifc_class=cls, name=name)
    rep = api.run("geometry.add_slab_representation", f, context=body, depth=depth,
                  polyline=[(float(a), float(b)) for a, b in (poly or [(0, 0), (X, 0), (X, Y), (0, Y)])],
                  )
    api.run("geometry.assign_representation", f, product=s, representation=rep)
    cz, sz, ct, st_ = np.cos(turn), np.sin(turn), np.cos(tilt), np.sin(tilt)
    m = np.array([[cz, -sz, 0, x], [sz, cz, 0, y], [0, 0, 1, z], [0, 0, 0, 1.0]]) @ np.array(
        [[1, 0, 0, 0], [0, ct, -st_, 0], [0, st_, ct, 0], [0, 0, 0, 1.0]])
    api.run("geometry.edit_object_placement", f, product=s, matrix=m)
    api.run("spatial.assign_container", f, relating_structure=storeys[storey], products=[s])
    m = api.run("material.assign_material", f, products=[s], type="IfcMaterial",
                material=concrete if cls == "IfcSlab" and z < 0.1 else (slate if cls == "IfcRoof" else timber))
    return s

slab("Ground floor slab", -0.15, 0.15, "Ground floor")
slab("First floor", 2.6, 0.1, "First floor")
slab("Ceiling", 5.1, 0.1, "Roof")
pitch = np.radians(35); run = Y / 2
L = run / np.cos(pitch)                                          # slope length from eaves to ridge
slab("Roof front slope", 5.2, 0.05, "Roof", "IfcSlab", [(0, 0), (X, 0), (X, L), (0, L)], pitch)
slab("Roof back slope", 5.2, 0.05, "Roof", "IfcSlab", [(0, 0), (X, 0), (X, L), (0, L)], pitch, x=X, y=Y, turn=np.pi)
for s in f.by_type("IfcSlab"):
    if s.Name.startswith("Roof"):
        s.PredefinedType = "ROOF"
path = os.path.join(out, "house.ifc"); f.write(path)

# schedule: one row per element with its type, storey and geometric quantities from the tessellated shape
st = ifcopenshell.geom.settings()
rows = []
for el in f.by_type("IfcElement"):
    if el.is_a("IfcOpeningElement"):
        continue
    sh = ifcopenshell.geom.create_shape(st, el)
    g = sh.geometry
    t = uel.get_type(el)
    rows.append({"class": el.is_a(), "name": el.Name, "type": t.Name if t else "",
                 "storey": uel.get_container(el).Name, "volume_m3": round(ushape.get_volume(g), 3),
                 "area_m2": round(ushape.get_area(g) / 2, 2)})
with open(os.path.join(out, "schedule.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)

log = io.StringIO(); lg = logging.getLogger("v"); lg.addHandler(logging.StreamHandler(log)); lg.setLevel(logging.ERROR)
jl = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(path, jl, express_rules=False)
open(os.path.join(out, "validation.txt"), "w").write(
    f"schema {f.schema}; entities {len(list(f))}; issues {len(jl.statements)}\n" +
    "\n".join(str(s.get("message", s))[:200] for s in jl.statements))
print("elements", len(rows), "issues", len(jl.statements))
