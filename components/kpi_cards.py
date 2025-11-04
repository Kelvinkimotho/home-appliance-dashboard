from dash import html
import dash_bootstrap_components as dbc

def make_kpi_cards(latest):
    # expects dict from get_product_summary
    if not latest:
        return html.Div()
    cards = []
    cards.append(dbc.Card([
        dbc.CardBody([
            html.H6("Lowest", className="card-title"),
            html.H4(f"${latest['lowest_price']:.2f}", className="card-text")
        ])
    ], className="mb-2"))
    cards.append(dbc.Card([
        dbc.CardBody([
            html.H6("Average", className="card-title"),
            html.H4(f"${latest['avg_price']:.2f}", className="card-text")
        ])
    ], className="mb-2"))
    cards.append(dbc.Card([
        dbc.CardBody([
            html.H6("Volatility", className="card-title"),
            html.H4(f"{latest['price_volatility']:.3f}", className="card-text")
        ])
    ], className="mb-2"))
    cards.append(dbc.Card([
        dbc.CardBody([
            html.H6("Return Rate", className="card-title"),
            html.H4(f"{latest['return_rate']:.1%}", className="card-text")
        ])
    ], className="mb-2"))
    return html.Div(cards)
