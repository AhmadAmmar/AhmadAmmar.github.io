"""Shot list, web part: Copernicus Browser in a separate, empty Chrome profile (no account used or logged out).
Run: python web_copernicus.py   (eo environment; research-helpers on PYTHONPATH)"""
import sys
from pathlib import Path
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
from research_helpers.browser_tutor import Browser, PLACEHOLDER

FIG = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book/figs/"
PROFILE = str(Path.home() / "AppData/Local/tutorial_chrome_profile")  # empty browser profile for the tutorial
STEP = sys.argv[1] if len(sys.argv) > 1 else "all"


def search(b):
    b.go("https://browser.dataspace.copernicus.eu/?zoom=10&lat=30.19&lng=67.0", wait=12)
    an = b.page.get_by_text("Use anonymously")
    if an.count():
        b.mark("text=Log in", "text=Use anonymously"); b.shot(FIG + "web_cop_welcome.png")
        an.click(); b.page.wait_for_timeout(2500)
    b.dismiss()
    b.page.locator("#search-tabButton").click(); b.page.wait_for_timeout(4000); b.dismiss()
    s2 = b.page.get_by_text("SENTINEL-2", exact=True).first
    s2.click(); b.page.wait_for_timeout(1500)
    b.mark("#search-tabButton", "label:has-text('SENTINEL-2')"); b.shot(FIG + "web_cop_search.png")
    b.page.get_by_text("L2A", exact=True).first.click(); b.page.wait_for_timeout(800)
    sl = b.page.locator("[role=slider]").first
    sl.focus()
    for _ in range(90):
        sl.press("ArrowLeft")
    b.mark("text=L2A", "[role=slider]"); b.shot(FIG + "web_cop_filters.png")
    b.page.get_by_text("TIME RANGE:").scroll_into_view_if_needed(); b.page.wait_for_timeout(800)
    tr = b.page.get_by_text("TIME RANGE:").locator("xpath=..")
    ins = tr.locator("input").all()
    print("time inputs:", [(i.get_attribute("placeholder"), i.get_attribute("class"), i.input_value()) for i in ins])
    dates = ["2025-09-01", "2025-09-30"]
    for i, d in zip([i for i in ins if (i.get_attribute("class") or "").startswith("date-picker")], dates):
        i.click(); i.fill(d); i.press("Enter"); b.page.wait_for_timeout(500)
    b.page.keyboard.press("Escape")
    b.mark("text=TIME RANGE:"); b.shot(FIG + "web_cop_dates.png")
    btn = b.page.get_by_text("Search", exact=True).last
    print("search btn:", btn.count())
    btn.scroll_into_view_if_needed(); btn.click(); b.page.wait_for_timeout(8000)
    print("results text:", b.page.inner_text("body")[:1500])
    b.shot(FIG + "web_cop_results.png")


def register(b):
    b.go("https://browser.dataspace.copernicus.eu", wait=10)
    b.page.get_by_text("Log in").first.click(); b.page.wait_for_timeout(6000)
    reg = b.page.get_by_role("link", name="REGISTER").or_(b.page.get_by_role("button", name="REGISTER")).first
    reg.scroll_into_view_if_needed(); b.mark("role=link[name='REGISTER']"); b.shot(FIG + "web_cop_login.png")
    reg.click(); b.page.wait_for_timeout(6000)
    fields = [(i.get_attribute("name"), i.get_attribute("type"), i.get_attribute("id")) for i in b.page.locator("input, select").all()]
    print("FIELDS", fields)
    val = {"email": PLACEHOLDER["email"], "firstName": PLACEHOLDER["first"], "lastName": PLACEHOLDER["last"],
           "password": PLACEHOLDER["password"], "password-confirm": PLACEHOLDER["password"]}
    for name, v in val.items():
        loc = b.page.locator(f"input[name='{name}']")
        if loc.count():
            b.fill(f"input[name='{name}']", v)
    b.page.locator("input[name='email']").scroll_into_view_if_needed()
    b.mark("input[name='firstName']", "input[name='email']", "input[name='password']")
    b.shot(FIG + "web_cop_register_form.png")       # NOT submitted: placeholders only


with Browser(PROFILE) as b:
    {"search": search, "register": register}.get(STEP, lambda b: (search(b), register(b)))(b)
