# Pass 2 for the R book: run planned steps in the live RStudio session and capture the whole RStudio window after
# each one, without mouse or keyboard. Each step sends code to the Console (so the reader sees it typed and its
# output), optionally selects lines of a script in the editor, waits until R is idle, then captures.
#   source("book/shots/rstudio_shots.R"); .shots$run(steps)
# Everything lives in the hidden environment `.shots`, so the Environment pane shows only the reader's objects.
# Lessons (Nov 2026): on Windows shQuote() uses single quotes, which cmd passes through literally; system2(env=) is
# ignored on Windows, so PYTHONPATH is set with Sys.setenv(); later() callbacks run only when R is idle, i.e. after
# the console code has finished.

.shots <- new.env()
local(envir = .shots, {
  PY  <- "C:/Users/Owner/anaconda3/envs/eo/python.exe"
  FIG <- "C:/Users/Owner/dev/AhmadAmmar.github.io/guides/habitat-r/book/figs"
  Sys.setenv(PYTHONPATH = "C:/Users/Owner/dev/research-helpers/src")

  capture <- function(name) {
    out <- file.path(FIG, paste0(name, ".png"))
    system2(PY, c("-m", "research_helpers.wincap", shQuote("- RStudio", type = "cmd"), shQuote(out, type = "cmd")),
            stdout = TRUE, stderr = TRUE)
  }

  show_lines <- function(file, from, to) {
    rstudioapi::navigateToFile(file, line = from)
    Sys.sleep(0.6)
    ctx <- rstudioapi::getSourceEditorContext()
    rstudioapi::setSelectionRanges(rstudioapi::document_range(c(from, 1), c(to, Inf)), id = ctx$id)
  }

  # step: list(name, code = NULL, file = NULL, lines = c(from, to), plot = FALSE, wait = 1, clear = FALSE)
  run <- function(steps, i = 1) {
    if (i > length(steps)) { message("shots done: ", length(steps)); return(invisible()) }
    s <- steps[[i]]
    # Pane layout for the purpose of the step (taught in chapter 1):
    #   code    -> editor zoomed (Ctrl+Shift+1), whole lines visible
    #   console -> console zoomed (Ctrl+Shift+2), wide tables visible
    #   plot    -> Plots pane zoomed (Ctrl+Shift+6)
    #   output  -> all four panes (Ctrl+Shift+0), the default
    lay <- if (is.null(s$layout)) "output" else s$layout
    cmd <- c(code = "layoutZoomSource", console = "layoutZoomConsole",
             plot = "layoutZoomPlots", output = "layoutEndZoom")[[lay]]
    rstudioapi::executeCommand("layoutEndZoom", quiet = TRUE)
    if (lay != "output") rstudioapi::executeCommand(cmd, quiet = TRUE)
    Sys.sleep(1.2)   # R reads the console width when it prints; let the resized pane report its width first
    if (isTRUE(s$clear)) rstudioapi::executeCommand("consoleClear")
    if (!is.null(s$file)) show_lines(s$file, s$lines[1], s$lines[2])
    # Some packages (ENMeval) run the event loop during long computations, so "R is idle" is not a reliable signal:
    # the step's code sets a flag when it ends, and the capture waits for the flag.
    assign("done", FALSE, envir = .shots)
    if (!is.null(s$code)) {
      n <- length(parse(text = s$code)); k <- 0
      # A task callback runs after each completed top-level expression, never during one.
      id <- addTaskCallback(function(...) {
        k <<- k + 1
        if (k >= n) { assign("done", TRUE, envir = .GlobalEnv$.shots); return(FALSE) }   # FALSE removes it
        TRUE
      })
      rstudioapi::sendToConsole(s$code, execute = TRUE, focus = FALSE, echo = TRUE)
    } else assign("done", TRUE, envir = .shots)
    wait_done <- function() {
      if (!isTRUE(get("done", envir = .shots))) return(later::later(wait_done, 1))
      later::later(function() {
        if (isTRUE(s$plot)) rstudioapi::executeCommand("activatePlots")
        if (isTRUE(s$env)) rstudioapi::executeCommand("activateEnvironment")
        later::later(function() { capture(s$name); run(steps, i + 1) }, delay = 1.5)
      }, delay = if (is.null(s$wait)) 1 else min(s$wait, 3))
    }
    later::later(wait_done, 1)
  }
})
