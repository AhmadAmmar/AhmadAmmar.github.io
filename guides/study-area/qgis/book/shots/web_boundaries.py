"""Chapter 2, from zero: download the boundary data the reader needs, in a separate empty Chrome profile, with
screenshots of each page. Files are saved exactly as the reader would save them, into qgis/data/raw/<source>/."""
import sys
from pathlib import Path
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
from research_helpers.browser_tutor import Browser

FIG = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book/figs/"
RAW = Path(r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/data/raw")
PROFILE = str(Path.home() / "AppData/Local/tutorial_chrome_profile")  # empty browser profile for the tutorial
STEP = sys.argv[1] if len(sys.argv) > 1 else "explore"


def explore(b, url):
    b.go(url, wait=8); b.dismiss()
    print("==", b.page.title())
    for a in b.page.locator("a").all():
        try:
            t, h = a.inner_text().strip(), a.get_attribute("href") or ""
        except Exception:  # noqa: BLE001
            continue
        if any(k in (t + h).lower() for k in ("download", ".zip", "geojson", "shp")):
            print(" ", t[:60].replace("\n", " "), "|", h[:120])


def download(b, selector, folder, shot):
    folder.mkdir(parents=True, exist_ok=True)
    b.mark(selector); b.shot(FIG + shot)
    with b.page.expect_download(timeout=600000) as dl:
        b.page.locator(selector).first.click()
    d = dl.value; target = folder / d.suggested_filename; d.save_as(target)
    print("saved", target, target.stat().st_size)


with Browser(PROFILE) as b:
    if STEP == "gbapi":
        # geoBoundaries' documented address: /api/current/gbOpen/<ISO3>/<level>/ returns JSON with download links.
        b.go("https://www.geoboundaries.org/api/current/gbOpen/PAK/ADM2/", wait=5)
        b.mark("text=staticDownloadLink"); b.shot(FIG + "web_geoboundaries_api.png")
        import json
        meta = json.loads(b.page.inner_text("body"))
        print({k: meta.get(k) for k in ("boundaryYearRepresented", "boundarySource", "boundaryLicense", "staticDownloadLink")})
        folder = RAW / "geoboundaries_pak_adm2"; folder.mkdir(parents=True, exist_ok=True)
        r = b.ctx.request.get(meta["staticDownloadLink"], timeout=600000)
        t = folder / meta["staticDownloadLink"].split("/")[-1]; t.write_bytes(r.body()); print("saved", t, t.stat().st_size)
    if STEP == "geoboundaries":
        b.go("https://www.geoboundaries.org/countryDownloads.html", wait=10); b.dismiss()
        row = b.page.locator("tr:has-text('Pakistan')").filter(has_text="ADM2").first
        if not row.count():
            row = b.page.locator("tr:has-text('Pakistan')").first
        row.scroll_into_view_if_needed(); b.page.wait_for_timeout(1500)
        print("row:", row.inner_text()[:200].replace("\n", " | "))
        link = row.locator("a:has-text('Shapefile')").first
        sel = None
        rows = b.page.locator("tr:has-text('Pakistan')")
        for i in range(rows.count()):
            if "ADM2" in rows.nth(i).inner_text():
                rows.nth(i).scroll_into_view_if_needed()
                b.mark(f"tr:has-text('Pakistan') >> nth={i} >> a:has-text('Shapefile')")
                b.shot(FIG + "web_geoboundaries.png")
                folder = RAW / "geoboundaries_pak_adm2"; folder.mkdir(parents=True, exist_ok=True)
                with b.page.expect_download(timeout=600000) as dl:
                    rows.nth(i).locator("a:has-text('Shapefile')").first.click()
                d = dl.value; t = folder / d.suggested_filename; d.save_as(t); print("saved", t, t.stat().st_size)
                break
    if STEP == "explore":
        for u in ("https://data.humdata.org/dataset/cod-ab-pak",
                  "https://data.humdata.org/dataset/pakistan-union-council-boundaries-along-with-other-admin-boundaries-dataset",
                  "https://www.geoboundaries.org/countryDownloads.html"):
            explore(b, u)
