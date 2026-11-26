# Chapter 2: getting data. Part A: boundaries from HDX, QuickOSM by name and by coordinates, results map.
import processing
from qgis.core import *
from qgis.PyQt.QtWidgets import QApplication
OUT = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/book"
D = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/notebooks/data/"
OSM = r"C:/Users/Owner/dev/AhmadAmmar.github.io/guides/study-area/qgis/work/osm/"
P = QgsProject.instance(); root = P.layerTreeRoot()
T.begin(OUT, "ch02_data")
for l in P.mapLayers().values():
    root.findLayer(l.id()).setItemVisibilityChecked(l.name() in ("OpenStreetMap",))

T.text(r"""
\section{Getting data: three doors}
Data for a place reach you through three doors, and each has its own politics.
\begin{enumerate}
\item \textbf{Files someone has published}: official boundaries, censuses, research datasets. You download once;
the publisher decided what to include and when to stop updating.
\item \textbf{Live services}: OpenStreetMap through QuickOSM, web map services. You ask a question and get today's
answer; tomorrow's may differ, so record the date.
\item \textbf{Satellite catalogues}: images of the ground itself (Chapter~\ref{sec:sat}). Nobody chose what to map,
but someone chose the sensor, the date and the processing.
\end{enumerate}

\subsection{Administrative boundaries from HDX}
Pakistan's official administrative boundaries (country, province, district, tehsil) are published by the UN on the
Humanitarian Data Exchange: search \emph{Pakistan subnational administrative boundaries} at
\url{https://data.humdata.org} and download the GeoJSON zip. You do not need to unzip it: drag the zip onto QGIS
and choose the layer you want, here \field{pak\_admin3\_em} (tehsils) or \field{pak\_admin2} (districts). Each
unit has a name and a \textbf{P-code}, a stable identifier (Quetta district is \field{PK226}) that survives
spelling differences such as \emph{Quetta}/\emph{Kwatah}. Join tables by P-code, never by name.
""")
admin2 = QgsVectorLayer("/vsizip/" + D + "cod_ab.geojson.zip/pak_admin2.geojson", "Districts of Pakistan (HDX COD-AB)", "ogr")
admin3 = QgsVectorLayer("/vsizip/" + D + "cod_ab.geojson.zip/pak_admin3_em.geojson", "Tehsils of Pakistan (HDX COD-AB)", "ogr")
for l in (admin2, admin3):
    if not P.mapLayersByName(l.name()):
        P.addMapLayer(l)
admin3 = P.mapLayersByName("Tehsils of Pakistan (HDX COD-AB)")[0]
print("admin3 fields", [f.name() for f in admin3.fields()][:12], admin3.featureCount())
iface.setActiveLayer(admin3)
