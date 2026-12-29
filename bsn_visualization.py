"""Diagramm: Knoten bis zu fester Tiefe mit und ohne Beschneiden (Achsen gesperrt)."""

from __future__ import annotations

import plotly.graph_objects as go

LINIEN = (
    ("ohne Beschneiden", "ohne Beschneiden", "#c0392b", "solid"),
    ("alle drei Regeln", "die drei Regeln", "#1f6fb2", "dash"),
    ("alle drei und Abtauschwert", "drei Regeln + Abtauschwert", "#2e8b57", "dot"),
)


def knoten_je_tiefe(zeilen: list[dict]) -> go.Figure:
    """Zusammengezählte Knoten über die Teststellungen, logarithmisch: je Tiefe ohne Beschneiden und mit."""
    tiefen = [z["tiefe"] for z in zeilen]
    fig = go.Figure()
    for schluessel, name, farbe, strich in LINIEN:
        werte = [next(v["knoten"] for v in z["varianten"] if v["name"] == schluessel) for z in zeilen]
        fig.add_trace(go.Scatter(x=tiefen, y=werte, mode="lines+markers", name=name, line=dict(color=farbe, dash=strich), marker=dict(size=9),
                                 hovertemplate="Tiefe %{x}: %{y:,.0f} Knoten<extra>" + name + "</extra>"))
    fig.update_layout(height=300, margin=dict(l=8, r=8, t=8, b=8), separators=",.", legend=dict(orientation="h", y=1.18))
    fig.update_xaxes(title="Suchtiefe (Halbzüge)", fixedrange=True, dtick=1)
    fig.update_yaxes(title="Knoten (logarithmisch)", type="log", fixedrange=True, dtick=1)
    return fig
