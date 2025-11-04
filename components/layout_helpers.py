from dash import html, dcc
import dash_bootstrap_components as dbc

def make_header():
    return dbc.Navbar(
        dbc.Container([
            dbc.Row([
                dbc.Col(html.Div(html.H4("Home Appliance Decision Dashboard"), style={"paddingLeft": "6px"})),
            ], align="center"),
            dbc.Row([
                dbc.Col(dcc.Input(id="global-search", placeholder="Search products and parts", type="text", style={"width":"300px"}))
            ])
        ]),
        color="light",
        className="mb-2"
    )
