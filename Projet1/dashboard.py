"""
Dashboard interactif de visualisation du réseau électrique
Lance avec : python dashboard.py puis ouvre http://127.0.0.1:8050
"""

import time
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, Input, Output, State, callback

from electric_network import creer_reseau_complexe
from algorithms import bfs, non_deterministic_search, greedy_search, hill_climbing, a_star

# ============================================================
# 1. Création du réseau
# ============================================================
graphe = creer_reseau_complexe()
noeud_ids = [n.id for n in graphe.noeuds]
noeud_sources_ids = [n.id for n in graphe.noeuds if n.type == "centrale"]
noeud_destinations_ids = [n.id for n in graphe.noeuds if n.type == "consommateur"]

ALGOS = {
    "BFS": bfs,
    "Non-Deterministic": non_deterministic_search,
    "Greedy": greedy_search,
    "Hill Climbing": hill_climbing,
    "A*": a_star,
}

# ============================================================
# 2. Couleurs et styles globaux
# ============================================================
COLORS = {
    "bg":        "#fafafa",
    "card":      "#ffffff",
    "border":    "#e0e0e0",
    "text":      "#2c3e50",
    "muted":     "#7f8c8d",
    "accent":    "#3498db",
    "accent2":   "#2980b9",
    "success":   "#27ae60",
    "danger":    "#e74c3c",
    "node_gen":  "#e74c3c",   # centrales
    "node_post": "#3498db",   # postes
    "node_cons": "#27ae60",   # consommateurs
    "edge":      "#d5d8dc",
    "path":      "#e74c3c",
}

FONT = "'Segoe UI', system-ui, -apple-system, sans-serif"

# ============================================================
# 3. Fonction de dessin du graphe
# ============================================================
def dessiner_graphe(chemin=None, cible=None):
    """Construit une figure Plotly du réseau électrique."""
    fig = go.Figure()

    # --- Arcs (lignes grises) ---
    edge_x, edge_y = [], []
    mid_x, mid_y, mid_text = [], [], []

    for arc in graphe.arcs:
        x0, y0 = arc.source.position
        x1, y1 = arc.destination.position
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]
        mid_x.append((x0 + x1) / 2)
        mid_y.append((y0 + y1) / 2)
        mid_text.append(
            f"<b>{arc.source.id} → {arc.destination.id}</b><br>"
            f"Longueur : {arc.longueur} km<br>"
            f"Capacité : {arc.capacite_max} MW<br>"
            f"Charge : {arc.charge_actuelle} MW<br>"
            f"Coût : {arc.cout():.4f}"
        )

    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y, mode="lines",
        line=dict(width=1.2, color=COLORS["edge"]),
        hoverinfo="none", showlegend=False,
    ))

    fig.add_trace(go.Scatter(
        x=mid_x, y=mid_y, mode="markers",
        marker=dict(size=14, opacity=0),
        hoverinfo="text", text=mid_text,
        showlegend=False,
    ))

    # --- Chemin trouvé ---
    if chemin and len(chemin) >= 2:
        path_x, path_y = [], []
        for i in range(len(chemin) - 1):
            x0, y0 = chemin[i].position
            x1, y1 = chemin[i + 1].position
            path_x += [x0, x1, None]
            path_y += [y0, y1, None]
        fig.add_trace(go.Scatter(
            x=path_x, y=path_y, mode="lines",
            line=dict(width=4, color=COLORS["path"]),
            hoverinfo="none", name="Chemin trouvé",
        ))

    # --- Noeuds (par type) ---
    styles = {
        "centrale":     (COLORS["node_gen"],  "square",  18, "Centrales"),
        "poste":        (COLORS["node_post"], "circle",  11, "Postes"),
        "consommateur": (COLORS["node_cons"], "diamond", 15, "Consommateurs"),
    }

    for type_noeud, (couleur, symbole, taille, legende) in styles.items():
        noeuds = [n for n in graphe.noeuds if n.type == type_noeud]
        xs = [n.position[0] for n in noeuds]
        ys = [n.position[1] for n in noeuds]
        texts = []
        for n in noeuds:
            hover = (
                f"<b>{n.id}</b><br>"
                f"Type : {n.type}<br>"
                f"Tension : {n.tension / 1000:.0f} kV<br>"
                f"Capacité : {n.capacite} MW"
            )
            if cible and n != cible:
                h = graphe.heuristique_admissible(n, cible)
                hover += f"<br>h → {cible.id} : {h:.4f}"
            texts.append(hover)

        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="markers+text",
            marker=dict(size=taille, color=couleur, symbol=symbole,
                        line=dict(width=1.5, color="white")),
            text=[n.id for n in noeuds],
            textposition="top center",
            textfont=dict(size=9, color=COLORS["text"], family=FONT),
            hoverinfo="text", hovertext=texts,
            name=legende,
        ))

    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=580,
        margin=dict(l=10, r=10, t=20, b=10),
        plot_bgcolor="#f8f9fa",
        paper_bgcolor=COLORS["card"],
        font=dict(family=FONT),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.01, xanchor="center", x=0.5,
            font=dict(size=12, color=COLORS["text"]),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor=COLORS["border"], borderwidth=1,
        ),
        hoverlabel=dict(
            bgcolor="white", font_size=12, font_family=FONT,
            bordercolor=COLORS["border"],
        ),
    )
    return fig

# ============================================================
# 4. Layout Dash
# ============================================================
app = Dash(__name__)
app.title = "Réseau Électrique — Dashboard"

# -- styles réutilisables --
card_style = {
    "backgroundColor": COLORS["card"],
    "borderRadius": "10px",
    "border": f"1px solid {COLORS['border']}",
    "padding": "20px 24px",
    "marginBottom": "16px",
    "boxShadow": "0 1px 3px rgba(0,0,0,0.04)",
}

label_style = {
    "fontSize": "12px",
    "fontWeight": "600",
    "color": COLORS["muted"],
    "textTransform": "uppercase",
    "letterSpacing": "0.5px",
    "marginBottom": "6px",
    "display": "block",
}

btn_primary = {
    "backgroundColor": COLORS["accent"],
    "color": "white",
    "border": "none",
    "borderRadius": "6px",
    "padding": "9px 24px",
    "fontSize": "14px",
    "fontWeight": "600",
    "cursor": "pointer",
    "marginRight": "10px",
    "marginTop": "22px",
    "fontFamily": FONT,
}

btn_secondary = {
    **btn_primary,
    "backgroundColor": "white",
    "color": COLORS["accent"],
    "border": f"1.5px solid {COLORS['accent']}",
    "marginRight": "0",
}

dropdown_style = {
    "fontFamily": FONT,
    "fontSize": "14px",
}

app.layout = html.Div([

    # -- Titre --
    html.Div([
        html.H1("Réseau Électrique", style={
            "margin": "0", "fontSize": "22px", "fontWeight": "700",
            "color": COLORS["text"],
        }),
        html.P("Visualisation interactive et comparaison des algorithmes de recherche",
               style={"margin": "2px 0 0", "fontSize": "13px", "color": COLORS["muted"]}),
    ], style={"padding": "20px 0 10px"}),

    # -- Contrôles --
    html.Div([
        html.Div([
            html.Div([
                html.Label("Source", style=label_style),
                dcc.Dropdown(id="dd-source", options=noeud_sources_ids, value="C1_Nuclear",
                             clearable=False, style=dropdown_style),
            ], style={"flex": "1", "minWidth": "180px"}),

            html.Div([
                html.Label("Destination", style=label_style),
                dcc.Dropdown(id="dd-dest", options=noeud_destinations_ids, value="CONS_DataCenter",
                             clearable=False, style=dropdown_style),
            ], style={"flex": "1", "minWidth": "180px"}),

            html.Div([
                html.Label("Algorithme", style=label_style),
                dcc.Dropdown(id="dd-algo", options=list(ALGOS.keys()), value="BFS",
                             clearable=False, style=dropdown_style),
            ], style={"flex": "1", "minWidth": "160px"}),

            html.Div([
                html.Button("Lancer", id="btn-lancer", n_clicks=0, style=btn_primary),
                html.Button("Comparer tous", id="btn-comparer", n_clicks=0, style=btn_secondary),
            ], style={"display": "flex", "alignItems": "flex-start", "flexShrink": "0"}),
        ], style={
            "display": "flex", "gap": "16px", "alignItems": "flex-end",
            "flexWrap": "wrap",
        }),
    ], style=card_style),

    # -- Graphe --
    html.Div([
        dcc.Graph(id="graphe", figure=dessiner_graphe(),
                  config={"displayModeBar": False}),
    ], style={**card_style, "padding": "12px"}),

    # -- Résultat textuel --
    html.Div(id="resultat", style={
        **card_style, "fontSize": "14px", "lineHeight": "1.7",
        "color": COLORS["text"], "display": "none",
    }),

    # -- Tableau comparatif --
    html.Div(id="tableau-comparatif", style={"marginBottom": "30px"}),

], style={
    "maxWidth": "1060px",
    "margin": "0 auto",
    "padding": "0 24px 40px",
    "fontFamily": FONT,
    "backgroundColor": COLORS["bg"],
    "minHeight": "100vh",
})

# ============================================================
# 5. Callback : Lancer un algorithme
# ============================================================
@callback(
    Output("graphe", "figure"),
    Output("resultat", "children"),
    Output("resultat", "style"),
    Input("btn-lancer", "n_clicks"),
    State("dd-source", "value"),
    State("dd-dest", "value"),
    State("dd-algo", "value"),
    prevent_initial_call=True,
)
def lancer_algorithme(n_clicks, source_id, dest_id, algo_nom):
    visible = {
        **card_style, "fontSize": "14px", "lineHeight": "1.7",
        "color": COLORS["text"],
    }

    source = graphe.get_noeud_by_id(source_id)
    cible = graphe.get_noeud_by_id(dest_id)

    if source is None or cible is None:
        return dessiner_graphe(), "Noeud source ou destination introuvable.", visible

    if source == cible:
        return dessiner_graphe(cible=cible), "La source et la destination sont identiques.", visible

    algo_fn = ALGOS[algo_nom]
    resultat = algo_fn(graphe, source, cible)

    if resultat.succes:
        chemin_ids = " → ".join(n.id for n in resultat.chemin)
        texte = html.Div([
            html.Span(resultat.algorithme, style={
                "backgroundColor": COLORS["accent"],
                "color": "white",
                "padding": "3px 10px",
                "borderRadius": "4px",
                "fontSize": "13px",
                "fontWeight": "600",
                "marginRight": "12px",
            }),
            html.Span(f"Coût {resultat.cout:.4f}", style={
                "fontWeight": "600", "marginRight": "16px",
            }),
            html.Span(f"{len(resultat.noeuds_explores)} noeuds explorés", style={
                "color": COLORS["muted"], "marginRight": "16px",
            }),
            html.Span(f"{resultat.temps_execution * 1000:.2f} ms", style={
                "color": COLORS["muted"],
            }),
            html.Div(chemin_ids, style={
                "marginTop": "8px",
                "fontFamily": "monospace",
                "fontSize": "13px",
                "color": COLORS["text"],
                "backgroundColor": "#f4f6f7",
                "padding": "8px 12px",
                "borderRadius": "6px",
            }),
        ])
        return dessiner_graphe(chemin=resultat.chemin, cible=cible), texte, visible
    else:
        return dessiner_graphe(cible=cible), f"{algo_nom} : aucun chemin trouvé.", visible

# ============================================================
# 6. Callback : Comparer tous les algorithmes
# ============================================================
@callback(
    Output("tableau-comparatif", "children"),
    Input("btn-comparer", "n_clicks"),
    State("dd-source", "value"),
    State("dd-dest", "value"),
    prevent_initial_call=True,
)
def comparer_tous(n_clicks, source_id, dest_id):
    source = graphe.get_noeud_by_id(source_id)
    cible = graphe.get_noeud_by_id(dest_id)

    if source is None or cible is None:
        return html.Div("Noeud source ou destination introuvable.",
                        style={**card_style, "color": COLORS["danger"]})

    if source == cible:
        return html.Div("La source et la destination sont identiques.",
                        style={**card_style, "color": COLORS["danger"]})

    rows = []
    for nom, algo_fn in ALGOS.items():
        res = algo_fn(graphe, source, cible)
        rows.append({
            "Algorithme": res.algorithme,
            "Coût": f"{res.cout:.4f}" if res.succes else "N/A",
            "Longueur": len(res.chemin) if res.succes else "N/A",
            "Explorés": len(res.noeuds_explores),
            "Temps (ms)": f"{res.temps_execution * 1000:.2f}",
            "Chemin": " → ".join(n.id for n in res.chemin) if res.succes else "Aucun",
        })

    colonnes = [{"name": c, "id": c} for c in rows[0].keys()]

    return html.Div([
        html.H3("Comparaison des algorithmes", style={
            "fontSize": "16px", "fontWeight": "600",
            "color": COLORS["text"], "marginBottom": "12px",
        }),
        dash_table.DataTable(
            data=rows,
            columns=colonnes,
            style_table={"overflowX": "auto", "borderRadius": "8px"},
            style_header={
                "backgroundColor": "#f4f6f7",
                "fontWeight": "600",
                "fontSize": "12px",
                "color": COLORS["text"],
                "textTransform": "uppercase",
                "letterSpacing": "0.3px",
                "border": "none",
                "borderBottom": f"2px solid {COLORS['border']}",
                "padding": "10px 12px",
            },
            style_cell={
                "textAlign": "left",
                "padding": "10px 12px",
                "fontSize": "13px",
                "fontFamily": FONT,
                "color": COLORS["text"],
                "border": "none",
                "borderBottom": f"1px solid {COLORS['border']}",
            },
            style_data_conditional=[{
                "if": {"row_index": "odd"},
                "backgroundColor": "#fafbfc",
            }],
        ),
    ], style=card_style)

# ============================================================
# 7. Lancement
# ============================================================
if __name__ == "__main__":
    app.run(debug=True)
