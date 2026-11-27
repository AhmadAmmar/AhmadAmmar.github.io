"""Web part of the R book: where to download R, Rtools and RStudio (separate empty Chrome profile)."""
import sys
sys.path.insert(0, r"C:/Users/Owner/dev/research-helpers/src")
from research_helpers.browser_tutor import Browser

FIG = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/habitat-r/book/figs/"
PROFILE = r"C:/Users/Owner/AppData/Local/Temp/claude/a37d9ee43acbb737/48d9d9b6-d85a-4a32-a8ea-1c8f722cc445/scratchpad/chrome_tutorial"

with Browser(PROFILE) as b:
    b.go("https://cloud.r-project.org/", wait=4); b.dismiss()
    b.mark("text=Download R for Windows"); b.shot(FIG + "web_cran_home.png")
    b.go("https://cloud.r-project.org/bin/windows/base/", wait=4)
    b.mark("a:has-text('Download R-')"); b.shot(FIG + "web_cran_base.png")
    print("R link:", b.page.locator("a:has-text('Download R-')").first.inner_text())
    b.go("https://cloud.r-project.org/bin/windows/Rtools/", wait=4)
    b.mark("a:has-text('RTools 4.5')"); b.shot(FIG + "web_rtools.png")
    b.go("https://posit.co/download/rstudio-desktop/", wait=8); b.dismiss()
    b.mark("a:has-text('DOWNLOAD RSTUDIO DESKTOP FOR WINDOWS')"); b.shot(FIG + "web_rstudio.png")
    print("RStudio button:", b.page.locator("a:has-text('RSTUDIO')").all_inner_texts()[:4])
