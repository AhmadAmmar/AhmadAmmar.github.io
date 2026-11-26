"""Draw numbered markers on the QGIS screenshots for the guide, at the points that were clicked or filled in.

    python annotate.py      (reads shots/, writes figs/)

Each marker is a red ring with a number; the guide text refers to the same numbers. Screen coordinates are in
physical pixels of the 1920 x 1080 captures.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
SHOTS, FIGS = H / "shots", H / "figs"
FIGS.mkdir(exist_ok=True)
MARKS = {
    "q00_empty": [(1835, 365, 1), (42, 93, 2)],
    "q02_datasource": [(226, 742, 1)],
    "q04_xyz_url": [(1130, 289, 1), (1500, 953, 2)],
    "q06_boundary_on_osm": [(170, 723, 1), (165, 750, 2), (1800, 986, 3)],
    "q07_attribute_table": [(875, 265, 1), (1337, 305, 2), (790, 219, 3)],
    "q09_expression_typed": [(540, 200, 1), (1345, 878, 2)],
    "q10_hospitals_selected": [(500, 985, 1), (1000, 219, 2)],
    "q11_reproject_dialog": [(715, 350, 1), (578, 398, 2), (770, 474, 3), (1141, 720, 4)],
    "q13_buffer_dialog": [(715, 350, 1), (655, 477, 2), (888, 477, 3), (1141, 720, 4)],
    "q14_difference_dialog": [(710, 350, 1), (710, 474, 2)],
    "q15_zonal_dialog": [(710, 350, 1), (710, 474, 2), (710, 558, 3)],
    "q17_count_points_dialog": [(710, 350, 1), (710, 474, 2), (710, 560, 3)],
    "q18_field_calculator": [(710, 350, 1), (710, 474, 2), (710, 552, 3)],
    "q19_symbology_dialog": [(1060, 61, 1), (1090, 106, 2), (720, 803, 3), (1515, 803, 4), (600, 850, 5), (1130, 985, 6)],
    "q21_merge_dialog": [(780, 350, 1), (760, 428, 2), (580, 471, 3)],
    "q22_join_location_dialog": [(710, 350, 1), (500, 472, 2)],
    "q23_raster_calculator": [(420, 152, 1), (940, 790, 2), (1310, 904, 3)],
}


def main():
    try:
        font = ImageFont.truetype("arialbd.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    for name in sorted(p.stem for p in SHOTS.glob("q*.png")):
        im = Image.open(SHOTS / f"{name}.png").convert("RGB")
        d = ImageDraw.Draw(im)
        for x, y, n in MARKS.get(name, []):
            x, y = max(24, min(im.width - 24, x)), max(24, min(im.height - 24, y))
            d.ellipse((x - 24, y - 24, x + 24, y + 24), outline="#e8202a", width=5)
            d.ellipse((x + 14, y - 44, x + 50, y - 8), fill="#e8202a")
            d.text((x + 32, y - 26), str(n), fill="white", font=font, anchor="mm")
        im.save(FIGS / f"{name}.png", optimize=True)
    print("annotated", len(list(FIGS.glob('*.png'))))


if __name__ == "__main__":
    main()
