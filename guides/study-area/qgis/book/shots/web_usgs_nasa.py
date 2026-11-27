"""Shot list, web part: USGS EarthExplorer (Landsat) and NASA Earthdata, in a separate empty Chrome profile.
Registration forms are filled with placeholders and never submitted."""
import sys
from pathlib import Path
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
from research_helpers.browser_tutor import Browser, PLACEHOLDER

FIG = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book/figs/"
PROFILE = str(Path.home() / "AppData/Local/tutorial_chrome_profile")  # empty browser profile for the tutorial
STEP = sys.argv[1] if len(sys.argv) > 1 else "explore"


def explore(b):
    for url in ("https://earthexplorer.usgs.gov/", "https://ers.cr.usgs.gov/register", "https://urs.earthdata.nasa.gov/users/new",
                "https://search.earthdata.nasa.gov/search"):
        b.go(url, wait=8); b.dismiss()
        print("==", url, b.page.title())
        print([(i.get_attribute("name") or i.get_attribute("id"), i.get_attribute("type")) for i in b.page.locator("input, select").all() if i.is_visible()][:25])
        print([t.strip()[:30] for t in b.page.locator("a, button, [role=tab]").all_inner_texts() if t.strip()][:40])


def earthexplorer(b):
    p = b.page
    b.go("https://earthexplorer.usgs.gov/", wait=10); b.dismiss()
    p.locator("#tab1").click(); p.wait_for_timeout(2000)                       # Search Criteria tab
    p.get_by_text("Decimal", exact=True).first.click(); p.wait_for_timeout(800)
    for k, (lat, lon) in enumerate(((30.00, 66.80), (30.00, 67.25), (30.30, 67.25), (30.30, 66.80))):
        p.locator("#coordEntryAdd").click(); p.wait_for_timeout(1200)
        p.locator("#latitude:visible").fill(str(lat)); p.locator("#longitude:visible").fill(str(lon))
        if k == 0:
            b.mark("#latitude:visible", "#longitude:visible"); b.shot(FIG + "web_ee_coordinate.png")
        p.locator("button:visible", has_text="Add").last.click(); p.wait_for_timeout(1500)
    p.fill("input[name=start_linked]", "09/01/2025"); p.fill("input[name=end_linked]", "09/30/2025")
    b.mark("#coordEntryAdd", "input[name=start_linked]"); b.shot(FIG + "web_ee_criteria.png")
    p.get_by_text("Data Sets", exact=False).first.click(); p.wait_for_timeout(4000)
    p.fill("#dataSetSearchInput", "Landsat 8-9"); p.wait_for_timeout(1500)
    b.press("(All Matched Results)"); p.wait_for_timeout(2500)
    p.wait_for_timeout(3000)
    labels = [t for t in p.locator("label, .collName, span").all_inner_texts() if "Landsat 8-9" in t]
    print("landsat labels:", labels[:8])
    box = p.locator("label:has-text('Landsat 8-9 OLI/TIRS C2 L2') input, input[type=checkbox] >> xpath=..//*[contains(text(),'Landsat 8-9 OLI/TIRS C2 L2')]/preceding::input[1]").first
    tgt = p.get_by_text("Landsat 8-9 OLI/TIRS C2 L2", exact=True).first
    if tgt.count():
        cb = tgt.locator("xpath=preceding::input[@type='checkbox'][1]")
        if not cb.is_checked():
            cb.evaluate('e => e.click()')
        p.wait_for_timeout(1000); print("ticked:", cb.is_checked())
        b.mark("text=Landsat 8-9 OLI/TIRS C2 L2")
    p.wait_for_timeout(1500); b.shot(FIG + "web_ee_notice.png"); b.press("OK"); p.wait_for_timeout(1500)
    b.mark("#dataSetSearchInput", "text=Landsat 8-9 OLI/TIRS C2 L2"); b.shot(FIG + "web_ee_datasets.png")
    print("clicked:", b.press("Results", exact=False)); p.wait_for_timeout(12000)
    print("results:", p.locator("#resultsTabContent, #searchResults").all_inner_texts()[:1])
    b.press("OK"); p.wait_for_timeout(1500)
    b.shot(FIG + "web_ee_results.png")


def usgs_register(b):
    b.go("https://ers.cr.usgs.gov/register", wait=6); b.dismiss()
    b.fill("input[name=username]", PLACEHOLDER["first"].lower() + "_example") if False else b.page.fill("input[name=username]", "reader_example")
    b.fill("input[name=newPassword]", PLACEHOLDER["password"]); b.fill("input[name=confirmNewPassword]", PLACEHOLDER["password"])
    b.mark("input[name=username]", "input[name=newPassword]", "text=Continue"); b.shot(FIG + "web_usgs_register.png")   # NOT submitted


def nasa_register(b):
    b.go("https://urs.earthdata.nasa.gov/users/new", wait=6); b.dismiss(); p = b.page
    p.fill("input[name='user[uid]']", "reader_example")
    for n, v in (("user[password]", PLACEHOLDER["password"]), ("user[password_confirmation]", PLACEHOLDER["password"]),
                 ("user[first_name]", PLACEHOLDER["first"]), ("user[last_name]", PLACEHOLDER["last"]),
                 ("user[email_address]", PLACEHOLDER["email"])):
        b.fill(f"input[name='{n}']", v)
    b.mark("input[name='user[uid]']", "input[name='user[email_address]']"); b.shot(FIG + "web_nasa_register.png")   # NOT submitted


def nasa_search(b):
    b.go("https://search.earthdata.nasa.gov/search?q=HLS%20Sentinel-2", wait=10); b.dismiss()
    b.mark("input[name=keywordSearch]"); b.shot(FIG + "web_nasa_search.png")


with Browser(PROFILE) as b:
    for name in (["earthexplorer", "usgs_register", "nasa_register", "nasa_search"] if STEP == "all" else [STEP]):
        try:
            globals()[name](b)
        except Exception as e:  # noqa: BLE001
            print("FAILED", name, type(e).__name__, str(e)[:300])
