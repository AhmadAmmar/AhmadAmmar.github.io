# Chapter 1: where is Quetta? coordinates, CRS, when to project. Part A (main window + layer information).
from qgis.core import *
from qgis.PyQt.QtWidgets import QApplication
OUT = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book"
T.begin(OUT, "ch01_crs")
P = QgsProject.instance()
T.text(r"""
\section{Where is Quetta? Coordinates and reference systems}
\subsection{Two ways to say where}
A place on Earth can be named by \textbf{angles} or by \textbf{distances}. Angles: \emph{latitude}, degrees north or
south of the equator, and \emph{longitude}, degrees east or west of Greenwich. The centre of Quetta City tehsil is
at about \textbf{30.14° N, 66.98° E}. Distances: metres east and north from an origin chosen for a region. In the
system used in this guide, the same point is \textbf{305,595 m east, 3,336,126 m north}.

\paragraph{How do we know Quetta's coordinates?} Not by looking them up once and trusting them. Three ways, each
checkable against the others: (1) hover the mouse over the city on the basemap and read the \emph{Coordinate} box in
the status bar (Fig.~\ref{fig:ch01_status}, \textbf{1}); (2) type \field{> Quetta} in the search bar at the bottom left
(\menu{Ctrl + K}); the \field{>} sends the name to an online gazetteer (Nominatim, built from OpenStreetMap) and
zooms to the answer; (3) compute the centre of the boundary polygon with \menu{Vector > Geometry Tools > Centroids}.
They agree to within a kilometre or two; they disagree about \emph{what} ``Quetta'' is: a point, a city, a tehsil, a
district. Decide which you mean before you measure anything.
""")
T.shot("ch01_status", None, ["Coordinate", "EPSG:"], r"The status bar. (1) the coordinate under the mouse, here in metres (UTM); (2) the project CRS.\label{fig:ch01_status}")

T.text(r"""
\subsection{What a CRS is}
A \textbf{coordinate reference system} (CRS) is the rulebook that turns numbers into places: which shape of the Earth
(the \emph{ellipsoid}, usually WGS 84), where the origin is, and the units. Every layer has one, and QGIS shows it in
\menu{Layer Properties > Information} (Fig.~\ref{fig:ch01_info}). The Quetta boundary arrives in \textbf{EPSG:4326}:
latitude and longitude on WGS 84, the system of GPS and web maps. EPSG codes are just catalogue numbers for these
rulebooks.
""")
b = P.mapLayersByName("Quetta City tehsil")[0]
iface.setActiveLayer(b)
T.later(lambda: iface.showLayerProperties(b, "mOptsPage_Information"))
