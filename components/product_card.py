# components/product_card.py
from dash import html
import dash_bootstrap_components as dbc

def make_product_card(info: dict):
    """
    Return a product card with:
      - image
      - product info
      - Compare button (pattern id)
      - Inspect button (pattern id)
    The pattern ids use the product_id to let app callbacks detect clicks.
    """
    if not info:
        return html.Div()

    pid = info.get("product_id", "unknown")
    color = "danger" if info.get("risk_score", 0) > 50 else "secondary"
    card = dbc.Card([
        dbc.CardBody([
            dbc.Row([
                dbc.Col(
                    html.Img(src="/assets/dash.png", style={"width": "100px", "height": "100px", "object-fit": "contain"}),
                    width=3
                ),
                dbc.Col([
                    html.H5(f"{info.get('brand','')} {info.get('model','')}"),
                    html.P(f"Price: ${info.get('current_price',0):.2f}"),
                    html.P(f"Score: {info.get('avg_review_score',0)} ({info.get('review_count',0)} reviews)"),
                    dbc.Badge(f"Risk: {info.get('risk_score',0):.1f}", color=color, className="me-1")
                ], width=7),
                dbc.Col([
                
                    # Inspect button opens modal (pattern-matching id)
                    dbc.Button("Inspect", id={"type": "inspect-btn", "index": pid},
                               color="secondary", size="sm", n_clicks=0)
                ], width=2)
            ])
        ])
    ], className="mb-2")
    return card
