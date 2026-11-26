# Chapter 0, part 2 (continues T_STATE from part 1). Options dialog is open (modal) when this starts.
from qgis.PyQt.QtWidgets import QAction, QApplication
mw = iface.mainWindow()
o = T.top("Options")
if o is not None:
    T.shot("ch00_options", o, ["General", "UI theme", "Style"],
           r"\menu{Settings > Options}. (1) the General page; (2) UI theme; (3) Style.\label{fig:ch00_options}")
    o.reject()

T.text(r"""
\subsection{Make room for the Layers panel}
On a laptop screen the Browser and Layers panels share the left side and the layer list is cramped. Three ways to
give it room:
\begin{itemize}
\item drag the thin bar between the two panels (just above the word \emph{Layers}) upwards;
\item close the Browser with its \textbf{×} (you can bring it back from \menu{View > Panels > Browser}, or with
\menu{Ctrl + 2}); the Layers panel is \menu{Ctrl + 1};
\item float a panel with its \emph{undock} button (the small square beside the ×) and drop it anywhere.
\end{itemize}
Fig.~\ref{fig:ch00_panels} shows the \menu{View > Panels} list: every panel QGIS has, each switched on or off by a
tick. After closing the Browser, the Layers panel fills the whole left side (Fig.~\ref{fig:ch00_layers_tall}).
""")
m = T.menu("View")
pan = next((a for a in m.actions() if a.text().replace("&", "").startswith("Panels")), None)
if pan:
    m.setActiveAction(pan); sub = pan.menu(); sub.popup(m.mapToGlobal(m.actionGeometry(pan).topRight())); QApplication.processEvents()
    T.shot("ch00_panels", sub, ["Browser", "Layers"], r"\menu{View > Panels}. (1) Browser; (2) Layers. A tick means the panel is shown.\label{fig:ch00_panels}", r"0.45\linewidth")
    sub.close()
m.close()
T.dock("Browser").hide(); QApplication.processEvents()
T.shot("ch00_layers_tall", None, [T.dock("Layers")], r"The Browser closed: the Layers panel (1) now has the whole left side.\label{fig:ch00_layers_tall}")

T.text(r"""
\section{Plugins: adding abilities to QGIS}
A plugin is a small program written by someone in the QGIS community that adds a tool. They are free, installed
from inside QGIS, and reviewed (lightly) before they appear in the official list. Open \menu{Plugins > Manage and
Install Plugins} (Fig.~\ref{fig:ch00_pluginmenu}).
""")
pm = T.menu("Plugins")
T.shot("ch00_pluginmenu", pm, ["Manage and Install"], r"The Plugins menu. (1) Manage and Install Plugins.\label{fig:ch00_pluginmenu}", r"0.45\linewidth")
pm.close()
