"""Annual space-heating demand of the Part 3 terraced house in Belfast, for three fabric cases.

Run in the conda env with honeybee-energy:  python house_energy.py <epw file> <output folder>
Builds the house as two stacked zones (5.0 m x 9.0 m, 2.6 m storeys), party walls adiabatic, windows on the front
and back walls, ideal-loads heating to 21 C, and runs OpenStudio and EnergyPlus once per case. Writes results.csv.
"""
import csv, os, sys
from ladybug_geometry.geometry3d import Point3D
from honeybee.model import Model
from honeybee.room import Room
from honeybee.boundarycondition import boundary_conditions as bcs
from honeybee_energy.material.opaque import EnergyMaterial
from honeybee_energy.material.glazing import EnergyWindowMaterialSimpleGlazSys
from honeybee_energy.construction.opaque import OpaqueConstruction
from honeybee_energy.construction.window import WindowConstruction
from honeybee_energy.constructionset import ConstructionSet
from honeybee_energy.programtype import ProgramType
from honeybee_energy.schedule.ruleset import ScheduleRuleset
from honeybee_energy.lib.scheduletypelimits import temperature
from honeybee_energy.load.people import People
from honeybee_energy.load.lighting import Lighting
from honeybee_energy.load.equipment import ElectricEquipment
from honeybee_energy.load.setpoint import Setpoint
from honeybee_energy.load.infiltration import Infiltration
from honeybee_energy.lib.schedules import schedule_by_identifier
from honeybee_energy.simulation.parameter import SimulationParameter
from honeybee_energy.run import run_idf, to_openstudio_sim_folder, run_osw
from honeybee_energy.config import folders

epw, out = sys.argv[1], sys.argv[2]
ROUTE = sys.argv[3] if len(sys.argv) > 3 else "energyplus"   # or "openstudio": OpenStudio 3.11 and its EnergyPlus
X, Y, H = 5.0, 9.0, 2.6

def mat(name, t, k, rho, c):
    return EnergyMaterial(name, t, k, rho, c)

plaster = mat("Gypsum plaster 15", 0.015, 0.40, 900, 1000)
brick = mat("Solid brick 215", 0.215, 0.77, 1700, 800)
pir = mat("PIR board 80", 0.08, 0.022, 32, 1400)
board = mat("Plasterboard 12.5", 0.0125, 0.21, 700, 1000)
slab = mat("Concrete floor 150", 0.15, 1.13, 2000, 1000)
screed = mat("Screed 50", 0.05, 1.15, 2000, 1000)
wool100 = mat("Mineral wool 100", 0.10, 0.044, 25, 1030)
wool300 = mat("Mineral wool 300", 0.30, 0.044, 25, 1030)
timber = mat("Floor boards 20", 0.02, 0.13, 500, 1600)

wall_base = OpaqueConstruction("Solid brick wall", [brick, plaster])
wall_iwi = OpaqueConstruction("Solid brick wall + 80 mm PIR", [brick, pir, board])
roof100 = OpaqueConstruction("Ceiling with 100 mm loft insulation", [wool100, board])
roof300 = OpaqueConstruction("Ceiling with 300 mm loft insulation", [wool300, board])
floor = OpaqueConstruction("Solid ground floor", [slab, screed])
inter = OpaqueConstruction("Timber intermediate floor", [timber])
window = WindowConstruction("Double glazing", [EnergyWindowMaterialSimpleGlazSys("DG U2.8", 2.8, 0.7)])

CASES = [("Base: solid brick, 100 mm loft", wall_base, roof100),
         ("Internal wall insulation 80 mm PIR", wall_iwi, roof100),
         ("Wall insulation + 300 mm loft", wall_iwi, roof300)]


def build(name, wall_c, roof_c):
    cs = ConstructionSet(name.replace(" ", "_").replace(",", "").replace(":", "").replace("+", "and"))
    cs.wall_set.exterior_construction = wall_c
    cs.roof_ceiling_set.exterior_construction = roof_c
    cs.floor_set.ground_construction = floor
    cs.floor_set.interior_construction = inter; cs.roof_ceiling_set.interior_construction = inter
    cs.aperture_set.window_construction = window
    always = schedule_by_identifier("Always On")
    prog = ProgramType("Belfast terrace")                     # two occupants, constant small gains
    prog.people = People("Occupants", 2 / (2 * X * Y), always)
    prog.lighting = Lighting("Lights", 2.0, always)          # W/m2
    prog.electric_equipment = ElectricEquipment("Appliances", 3.0, always)
    prog.setpoint = Setpoint("Heat 21 C", ScheduleRuleset.from_constant_value("Heat 21", 21, temperature),
                             ScheduleRuleset.from_constant_value("No cooling", 50, temperature))
    prog.infiltration = Infiltration("Leaky older house", 0.0006, always)  # m3/s per m2 of exposed facade
    rooms = []
    for i, z in enumerate((0, H)):
        r = Room.from_box("Floor_%d" % i, X, Y, H, origin=Point3D(0, 0, z))
        r.properties.energy.construction_set = cs; r.properties.energy.program_type = prog
        r.properties.energy.add_default_ideal_air()
        for f in r.faces:
            n = f.normal
            if abs(n.x) > 0.9:                          # party walls with heated neighbours
                f.boundary_condition = bcs.adiabatic
            elif abs(n.y) > 0.9:                        # front and back walls: windows from the IFC model
                f.apertures_by_ratio(0.16 if i == 0 else 0.14)
        rooms.append(r)
    Room.solve_adjacency(rooms)
    return Model("Belfast_terrace", rooms)


rows = []
for name, wc, rc in CASES:
    folder = os.path.join(out, name.split(":")[0].split(" ")[0] + "_" + str(len(rows)))
    model = build(name, wc, rc)
    sp = SimulationParameter(); sp.output.add_zone_energy_use(); sp.output.reporting_frequency = "Monthly"
    sp.sizing_parameter.add_from_ddy(epw[:-4] + ".ddy")
    if ROUTE == "openstudio":
        folder += "_os"
        res = to_openstudio_sim_folder(model, folder, epw_file=epw, sim_par=sp, enforce_rooms=True)
        osm = next(p for p in res if isinstance(p, str) and p.endswith(".osm"))
        osw = os.path.join(folder, "workflow.osw")                # seed model + weather; OpenStudio runs EnergyPlus
        import json, subprocess
        json.dump({"seed_file": osm, "weather_file": epw}, open(osw, "w"))
        subprocess.run([r"C:\Program Files\openstudio-3.11.0\bin\openstudio.exe", "run", "-w", osw], check=True,
                       capture_output=True)
        sql = os.path.join(folder, "run", "eplusout.sql")
    else:
        folders.energyplus_path = r"C:\EnergyPlusV26-2-0"
        os.makedirs(folder, exist_ok=True); idf = os.path.join(folder, "in.idf")
        open(idf, "w").write("Version, 26.2;\n" + sp.to_idf() + "\n" + model.to.idf(model))
        sql = run_idf(idf, epw, silent=True)[0]
    import sqlite3
    heat = sqlite3.connect(sql).execute(
        "select sum(d.Value) from ReportData d join ReportDataDictionary k on "
        "d.ReportDataDictionaryIndex = k.ReportDataDictionaryIndex "
        "where k.Name = 'Zone Ideal Loads Supply Air Total Heating Energy'").fetchone()[0]   # J, both zones
    kwh = heat / 3.6e6; area = 2 * X * Y
    u = lambda c: round(c.u_factor, 2)
    rows.append({"case": name, "wall_U": u(wc), "roof_U": u(rc), "heating_kWh": round(kwh),
                 "heating_kWh_per_m2": round(kwh / area, 1)})
    print(rows[-1])
with open(os.path.join(out, "results_%s.csv" % ROUTE), "w", newline="") as fh:
    w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
