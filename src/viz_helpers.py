from typing import Dict
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

def make_price_timeseries_figure(df_sub: pd.DataFrame, product_id: str):
    if df_sub.empty:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_sub["date"], y=df_sub["price"], mode="lines+markers", name="Price",
        line=dict(width=2), marker=dict(size=6)
    ))
    # Mark promotions
    promos = df_sub[df_sub["promotion_flag"] == True]
    if not promos.empty:
        fig.add_trace(go.Scatter(
            x=promos["date"], y=promos["price"], mode="markers", name="Promotion",
            marker=dict(symbol="diamond", size=10, color="orange")
        ))
    fig.update_layout(
        title="Price trends",
        xaxis_title="Date",
        yaxis_title="Price (CNY)",
        margin=dict(l=30, r=10, t=40, b=30),
        template="simple_white",
        height=350
    )
    return fig

def make_topic_bar_figure(df_sub: pd.DataFrame):
    # naive topic counts from top_review_keywords column
    if df_sub.empty:
        return go.Figure()
    keywords = df_sub["top_review_keywords"].dropna().tolist()
    # split keywords
    flat = []
    for k in keywords:
        for tok in str(k).split(","):
            flat.append(tok.strip())
    if not flat:
        return go.Figure()
    s = pd.Series(flat).value_counts().reset_index()
    s.columns = ["topic", "count"]
    fig = px.bar(s.sort_values("count"), x="count", y="topic", orientation="h", title="Top comment topics")
    fig.update_layout(margin=dict(l=60, r=10, t=40, b=30), height=320)
    return fig

def make_radar_figure(latest: Dict):
    """
    Risk radar chart for a single product.
    Uses normalized values for risk-related metrics.
    Expected keys in `latest`:
      price_volatility, return_rate, complaint_rate, risk_score
    """
    import numpy as np
    import plotly.graph_objects as go

    if not latest or not isinstance(latest, dict):
        return go.Figure()

    # Extract numeric risk metrics
    pv = float(latest.get("price_volatility", 0) or 0)
    ret = float(latest.get("return_rate", 0) or 0)
    comp = float(latest.get("complaint_rate", 0) or 0)
    risk = float(latest.get("risk_score", 0) or 0)

    # Build consistent radar axes
    categories = ["Price Volatility", "Return Rate", "Complaint Rate", "Overall Risk"]
    values = [pv, ret, comp, risk]

    # Normalize for visual balance (avoid division by zero)
    maxv = max(values) if max(values) > 0 else 1.0
    vals_norm = [v / maxv for v in values]

    # Close radar loop
    categories += [categories[0]]
    vals_norm += [vals_norm[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals_norm,
        theta=categories,
        fill="toself",
        name=latest.get("model", "product"),
        line=dict(color="#d62728", width=2)
    ))

    fig.update_layout(
        title=dict(text="Risk Radar", x=0.5),
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 1])
        ),
        showlegend=False,
        margin=dict(l=30, r=10, t=40, b=30),
        height=340,
        template="plotly_white"
    )
    return fig


def make_platform_price_buttons(df, product_id, current_platform):
    # Create simple button-like HTML for platform price comparisons
    items = []
    product_rows = df[df["product_id"] == product_id]
    platforms = product_rows["platform"].unique().tolist()
    # show up to first 4
    for p in platforms[:4]:
        row = product_rows[product_rows["platform"] == p].sort_values("date").iloc[-1]
        price = float(row["price"])
        color = "outline-primary" if p != current_platform else "primary"
        items.append(
            {'platform': p, 'price': price, 'color': color}
        )
    # Build HTML markup for app.py to render - return a list of dbc.Button components
    from dash import html
    import dash_bootstrap_components as dbc
    btns = []
    for it in items:
        btns.append(dbc.Button(f"{it['platform']} ${it['price']:.0f}", color=it['color'], outline=(it['color']!="primary"), className="me-2", size="sm"))
    return btns
