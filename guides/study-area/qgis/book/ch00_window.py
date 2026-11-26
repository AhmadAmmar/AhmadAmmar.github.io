# Chapter 0: the QGIS window, light theme, panels, plugins. Run inside QGIS after loading qgis_tutor.py.
from qgis.PyQt.QtWidgets import QAction, QApplication, QDockWidget
from qgis.PyQt.QtCore import QTimer

OUT = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book"
T.begin(OUT, "ch00_window")
mw = iface.mainWindow()
for d in ("Browser", "Layers"):
    T.dock(d).show()

T.text(r"""
\section{The QGIS window}
QGIS opens with five areas (Fig.~\ref{fig:ch00_tour}). Learn their names now; every later step refers to them.
\begin{enumerate}
\item The \textbf{menu bar}: every command lives here, grouped by what it acts on (\menu{Layer}, \menu{Vector},
\menu{Raster}, \menu{Processing}).
\item The \textbf{toolbars}: shortcuts to the commonest commands. Hover over an icon to read its name.
\item The \textbf{Browser} panel: your files, databases and web services, like a file explorer that understands maps.
\item The \textbf{Layers} panel: what is in the current map, drawn from the bottom of the list up. Untick a layer to
hide it; drag to reorder.
\item The \textbf{map canvas}: the map itself. Scroll to zoom, drag with the hand tool to pan.
\item The \textbf{status bar}: the coordinates under the mouse, the scale, and the project's coordinate reference
system (CRS). Clicking the CRS opens the project's CRS settings.
\end{enumerate}
""")
T.shot("ch00_tour", None, [mw.menuBar(), mw.findChild(QAction, "mActionNewProject"), T.dock("Browser"), T.dock("Layers"),
                         iface.mapCanvas(), "EPSG:"], r"The QGIS window. (1) menu bar; (2) toolbars; (3) Browser; (4) Layers; (5) map canvas; (6) project CRS.\label{fig:ch00_tour}")

T.text(r"""
\subsection{A light interface}
Screenshots, printouts and projectors read better with dark text on a light background. Open
\menu{Settings > Options > General} (Fig.~\ref{fig:ch00_options}), set \menu{UI theme} to \emph{default} and
\menu{Style} to \emph{Fusion}, and restart QGIS. On Windows in dark mode, QGIS 4 follows the system colours even with
the default theme; either switch Windows to light mode (\menu{Windows Settings > Personalisation > Colours}) or keep
the small \field{startup.py} file supplied with this guide in your QGIS profile folder (\menu{Settings > User
Profiles > Open Active Profile Folder}, then \field{python}).
""")
opt = mw.findChild(QAction, "mActionOptions")
T.later(opt.trigger)
