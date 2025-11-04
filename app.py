# app.py
import os
from datetime import datetime, timedelta
import json

import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
import pandas as pd
from flask_caching import Cache
from dash.dependencies import ALL

from src.data_loader import load_data, get_products_for_filters, get_product_summary, filter_df_time_range
from src.viz_helpers import (
    make_price_timeseries_figure,
    make_topic_bar_figure,
    make_radar_figure,
    make_platform_price_buttons
)
from components.kpi_cards import make_kpi_cards
from components.product_card import make_product_card
from components.layout_helpers import make_header

# ---- App and server ----
external_stylesheets = [dbc.themes.BOOTSTRAP]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets, suppress_callback_exceptions=True)
server = app.server

# ---- Caching ----
cache = Cache(app.server, config={
    "CACHE_TYPE": "SimpleCache",
    "CACHE_DEFAULT_TIMEOUT": 300
})

# ---- Load data once ----
DATA_PATH = os.path.join("data", "home_appliance_dashboard_data.csv")
df = load_data(DATA_PATH)  # raises helpful error if not found

# ---- UI layout values ----
platforms = sorted(df["platform"].unique().tolist())
categories = sorted(df["category"].unique().tolist())

# ---- Layout ----
app.layout = dbc.Container([
    make_header(),  # header with search (element A)

    # Hidden stores
    dcc.Store(id="compare-store", data=[]),  # Holds list of product_ids currently selected for compare (max 3)

    # Inspect modal (hidden until invoked)
    dbc.Modal(
        [
            dbc.ModalHeader(dbc.ModalTitle(id="inspect-modal-title")),
            dbc.ModalBody(id="inspect-modal-body"),
            dbc.ModalFooter(
                dbc.Button("Close", id="inspect-modal-close", className="ms-auto", n_clicks=0)
            ),
        ],
        id="inspect-modal",
        is_open=False,
        size="lg",
    ),

    # Filters card
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Platform"),
                            dcc.Dropdown(id="filter-platform", options=[{"label": p, "value": p} for p in platforms],
                                         value=platforms[0], clearable=False)
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Category"),
                            dcc.Dropdown(id="filter-category", options=[{"label": c, "value": c} for c in categories],
                                         value=categories[0], clearable=False)
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Date range"),
                            dcc.DatePickerRange(
                                id="filter-dates",
                                start_date=(df["date"].max() - pd.Timedelta(days=30)).date(),
                                end_date=df["date"].max().date(),
                                min_date_allowed=df["date"].min().date(),
                                max_date_allowed=df["date"].max().date()
                            )
                        ], width=6),
                    ], align="center")
                ])
            ])
        ], width=12)
    ], className="my-2"),

    # Main content rows
    dbc.Row([
        dbc.Col([
            dbc.Row([
                dbc.Col([
                    dcc.Dropdown(id="product-dropdown", placeholder="Select a product...", clearable=False)
                ], width=8),
                dbc.Col([
                    html.Div(id="regret-badge-container")
                ], width=4)
            ], className="mb-2"),

            dbc.Row([dbc.Col(html.Div(id="hero-area"), width=12)]),

            dbc.Row([
                dbc.Col(dcc.Graph(id="price-timeseries-graph"), width=8),
                dbc.Col(html.Div(id="kpi-cards-wrapper"), width=4)
            ]),

            dbc.Row([
                dbc.Col(dcc.Graph(id="topic-bar-chart"), width=7),
                dbc.Col(dcc.Graph(id="risk-radar-chart"), width=5)
            ]),

            dbc.Row([dbc.Col(html.Div(id="product-cards"), width=12)], className="my-3")
        ], width=8),

        dbc.Col([
            html.H5("Quick Suggestions"),
            html.Div(id="suggested-products"),
            html.Hr(),
            html.H6("Instructions"),
            html.P("Pick a platform & category, then a product to see price trends, comments, and risk.")
        ], width=4)
    ]),

    dcc.Store(id="filtered-df-store")
], fluid=True)


# ---- Callbacks ----

@app.callback(
    Output("product-dropdown", "options"),
    Output("product-dropdown", "value"),
    Input("filter-platform", "value"),
    Input("filter-category", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_products(platform, category, start_date, end_date):
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    prod_list = get_products_for_filters(df, platform, category, start, end)
    options = [{"label": f"{r['brand']} {r['model']}", "value": r["product_id"]} for r in prod_list]
    value = options[0]["value"] if options else None
    return options, value


@app.callback(
    Output("price-timeseries-graph", "figure"),
    Output("topic-bar-chart", "figure"),
    Output("risk-radar-chart", "figure"),
    Output("kpi-cards-wrapper", "children"),
    Output("hero-area", "children"),
    Output("regret-badge-container", "children"),
    Output("product-cards", "children"),
    Output("suggested-products", "children"),
    Input("product-dropdown", "value"),
    Input("filter-platform", "value"),
    Input("filter-category", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_product_views(product_id, platform, category, start_date, end_date):
    # defensive default
    if product_id is None:
        return {}, {}, {}, html.Div(), html.Div(), html.Div(), html.Div(), html.Div()

    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    df_sub = filter_df_time_range(df, platform, product_id, start, end)

    # Price timeseries
    fig_price = make_price_timeseries_figure(df_sub, product_id)

    # comment topics
    fig_topics = make_topic_bar_figure(df_sub)

    # radar chart
    latest = get_product_summary(df, platform, product_id)
    # ensure numeric defaults
    latest.setdefault("price_volatility", 0.0)
    latest.setdefault("return_rate", 0.0)
    latest.setdefault("complaint_rate", 0.0)
    latest.setdefault("product_id", product_id)
    fig_radar = make_radar_figure(latest)

    # KPIs
    kpi_children = make_kpi_cards(latest)

    # Hero area
    hero_children = html.Div([
        html.Div([html.Img(src="/assets/dash.png", style={"width": "220px", "height": "220px", "object-fit": "contain"})],
                 style={"float": "left", "margin-right": "20px"}),
        html.Div([
            html.H3(f"{latest.get('brand','')} {latest.get('model','')}", style={"marginTop": 0}),
            html.H4(f"${latest.get('current_price',0):.2f}", style={"color": "#0b6efb"}),
            html.P(f"SKU: {latest.get('product_id')} | Platform: {platform}"),
            html.Div(make_platform_price_buttons(df, latest["product_id"], platform), style={"marginTop": "8px"})
        ])
    ], style={"overflow": "auto"})

    # Regret badge
    if latest.get("regret_flag"):
        regret_msg = dbc.Badge("Lowest in 1 year — No Regret!", color="danger", className="p-2")
    else:
        if latest.get("risk_score", 0) > 40:
            regret_msg = dbc.Badge("Regret Risk: High", color="warning", className="p-2")
        else:
            regret_msg = dbc.Badge("OK to buy", color="success", className="p-2")

    # Product cards (top 3 similar)
    similar = df[(df["category"] == category) & (df["platform"] == platform)]
    top_products = similar.groupby("product_id")["date"].count().nlargest(10).index.tolist()
    sample_prods = top_products[:3]
    candidates = []
    for pid in sample_prods:
        info = get_product_summary(df, platform, pid)
        candidates.append(make_product_card(info))

    # Suggested products (simple list)
    suggested = [html.Div(html.Small(f"{s}")) for s in top_products[:5]]

    return fig_price, fig_topics, fig_radar, kpi_children, hero_children, regret_msg, candidates, suggested


# ------------------------
# Compare button handler
# Pattern-matching callback: toggles product_id in compare-store (max 3)
# ------------------------
@app.callback(
    Output("compare-store", "data"),
    Input({"type": "compare-btn", "index": ALL}, "n_clicks"),
    State({"type": "compare-btn", "index": ALL}, "id"),
    State("compare-store", "data")
)
def handle_compare(clicks, ids, current_store):
    """
    clicks: list of n_clicks for all compare buttons currently rendered
    ids: corresponding list of id dicts
    current_store: list stored (product_id list)
    """
    if current_store is None:
        current_store = []

    # If no ids available, do nothing
    if not ids:
        return current_store

    # Identify which button triggered callback
    triggered = callback_context.triggered
    if not triggered:
        return current_store
    trig = triggered[0]
    trig_id = trig.get("prop_id", "").split(".")[0]
    try:
        clicked_id = json.loads(trig_id)
        pid = clicked_id.get("index")
    except Exception:
        return current_store

    # Toggle pid in store
    if pid in current_store:
        current_store = [p for p in current_store if p != pid]
    else:
        # add, but cap at 3
        current_store = [pid] + current_store
        if len(current_store) > 3:
            current_store = current_store[:3]

    return current_store


# ------------------------
# Inspect button handler
# Pattern-matching callback: open modal with product details
# ------------------------
@app.callback(
    Output("inspect-modal", "is_open"),
    Output("inspect-modal-title", "children"),
    Output("inspect-modal-body", "children"),
    Input({"type": "inspect-btn", "index": ALL}, "n_clicks"),
    Input("inspect-modal-close", "n_clicks"),
    State({"type": "inspect-btn", "index": ALL}, "id"),
    State("inspect-modal", "is_open")
)
def handle_inspect(inspect_clicks, close_clicks, inspect_ids, is_open):
    # Determine triggered
    triggered = callback_context.triggered
    title = ""
    body = ""
    if not triggered:
        return False, title, body

    trig = triggered[0]
    prop = trig.get("prop_id", "")
    # If close clicked, just close modal
    if prop.startswith("inspect-modal-close"):
        return False, title, body

    # Otherwise inspect button triggered
    try:
        trig_id = prop.split(".")[0]
        clicked = json.loads(trig_id)
        pid = clicked.get("index")
    except Exception:
        return False, title, body

    # Use get_product_summary to fetch info (pick platform by probing df)
    row = df[df["product_id"] == pid]
    if row.empty:
        title = f"Product {pid}"
        body = html.Div("No data available")
        return True, title, body

    # find latest row for any platform (just show aggregated product info)
    latest_row = row.sort_values("date").iloc[-1].to_dict()
    title = f"{latest_row.get('brand','')} {latest_row.get('model','')}"
    # Build body with key details
    body = html.Div([
        html.P(f"Product ID: {latest_row.get('product_id')}"),
        html.P(f"Platform: {latest_row.get('platform')}"),
        html.P(f"Price: ${float(latest_row.get('price',0)):.2f}"),
        html.P(f"Avg score: {latest_row.get('avg_review_score', 'N/A')} ({latest_row.get('review_count', 0)} reviews)"),
        html.P(f"Return rate: {latest_row.get('return_rate', 0)}"),
        html.P(f"Complaint rate: {latest_row.get('complaint_rate', 0)}"),
        html.P(f"Top keywords: {latest_row.get('top_review_keywords', '')}")
    ])
    return True, title, body


if __name__ == "__main__":
    #app.run_server(debug=True, port=8050)
    app.run(debug=True, port=8050)