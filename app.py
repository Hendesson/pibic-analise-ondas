"""
Dashboard Análise de Ondas de Calor - Geocalor
Versão leve e independente para análise de ondas de calor
"""
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
import os
import logging
import pandas as pd
import calendar
from datetime import date
from data_processing import DataProcessor
from visualization import Visualizer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/5.15.4/css/all.min.css'
    ]
)
server = app.server
app.title = "Dashboard de Ondas de Calor - Análise"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

def get_image_url(app, image_name: str) -> str:
    return app.get_asset_url(image_name)

# Inicialização dos processadores
try:
    data_processor = DataProcessor()
    visualizer = Visualizer()
    df = data_processor.load_data()
    cidades = data_processor.cidades if data_processor.cidades else []
    anos = data_processor.anos if data_processor.anos else []
    if not isinstance(cidades, list):
        cidades = []
    if not isinstance(anos, list):
        anos = []
    logger.info(f"Dados inicializados: {len(df)} linhas, {len(cidades)} cidades, {len(anos)} anos")
except Exception as e:
    logger.error(f"Erro ao inicializar dados: {e}")
    df = pd.DataFrame()
    cidades = []
    anos = []
    data_processor = None
    visualizer = Visualizer()

# Layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.Img(src=app.get_asset_url('geocalor.png'), className="logo-img"),
            html.H2("Dashboard de Ondas de Calor - Análise", className="text-center my-4")
        ], width=12)
    ], align="center"),
    html.Br(),
    dbc.Row([
        dbc.Col([
            html.H5("Dias de Ondas de Calor por Mês (1981 a 2023)", className="text-center"),
            dbc.Row([
                dbc.Col(dcc.Dropdown(id="cidade-hw-total", options=[{"label": cidade, "value": cidade} for cidade in cidades], value=cidades[0] if cidades and len(cidades) > 0 else None), width=12)
            ]),
            dcc.Loading(dcc.Graph(id="grafico-polar-total"))
        ], width=6),
        dbc.Col([
            html.H5("Dias de Ondas de Calor por Mês (Ano)", className="text-center"),
            dbc.Row([
                dbc.Col(dcc.Dropdown(id="cidade-hw", options=[{"label": cidade, "value": cidade} for cidade in cidades], value=cidades[0] if cidades and len(cidades) > 0 else None), width=6),
                dbc.Col(dcc.Dropdown(id="ano-hw", options=[{"label": str(ano), "value": ano} for ano in anos if ano <= 2023], value=min(anos[-1], 2023) if anos and len(anos) > 0 else None), width=6)
            ]),
            dcc.Loading(dcc.Graph(id="grafico-polar"))
        ], width=6)
    ]),
    html.Br(),
    dbc.Row([
        dbc.Col([
            dbc.Button(
                "Mostrar/Ocultar Calendário de Ondas de Calor",
                id="btn-calendario",
                color="primary",
                className="mb-3"
            ),
            html.Div(id="calendar-container", style={"display": "none"})
        ], width=12)
    ]),
    html.Br(),
    html.H5("Temperatura Diária e Ondas de Calor", className="text-center mt-4 mb-2"),
    dbc.Row([
        dbc.Col([
            dcc.Loading(dcc.Graph(id="grafico-temp-hw"), type="circle"),
            html.P("Pico: valores de temperatura máxima acima do Percentil T95", className="text-center mb-2", style={"fontSize": "0.95em", "color": "#b85c00"})
        ], width=12)
    ]),
    html.Br(),
    html.H5("EHF Diário e Limiar de Onda de Calor (OC)", className="text-center mt-4 mb-2"),
    dbc.Row([
        dbc.Col([
            dcc.Loading(dcc.Graph(id="grafico-ehf-hw"), type="circle")
        ], width=12)
    ]),
    html.Br(),
    html.H5("Umidade Diária e Ondas de Calor", className="text-center mt-4 mb-2"),
    dbc.Row([
        dbc.Col([
            dcc.Loading(dcc.Graph(id="grafico-umidade-hw"), type="circle")
        ], width=12)
    ]),
    html.Br(),
    html.H6("Mapa de Temperatura Extrema", className="mb-2 ms-3"),
    html.Div([
        html.Img(
            src=get_image_url(app, 'limiares de temperaturas extremas.png'),
            id="img-mapa-temperatura",
            style={
                'width': '50px',
                'height': '50px',
                'objectFit': 'cover',
                'cursor': 'pointer',
                'transition': 'all 0.3s ease',
                'display': 'block',
                'marginLeft': '15px'
            }
        ),
        dbc.Tooltip("Clique para expandir", target="img-mapa-temperatura", id="mapa-temperatura-tooltip")
    ], id="container-mapa-temperatura", className="mb-4"),
    html.Br(),
    html.H5("Frequência de Ondas de Calor por Ano e Cidade", className="text-center mt-4 mb-2"),
    dbc.Row([
        dbc.Col([
            dbc.ButtonGroup([
                dbc.Button("Dias", id="btn-heatmap-dias", color="primary", active=True),
                dbc.Button("Eventos", id="btn-heatmap-eventos", color="primary")
            ], id="btn-group-heatmap", className="mb-3")
        ], width=12, className="text-center"),
        dbc.Col([
            dcc.Loading(dcc.Graph(id="heatmap-oc"), type="circle")
        ], width=12)
    ]),
    html.H6("Mapas Anuais", className="mb-2 ms-3"),
    html.Div([
        html.Div([
            dbc.Row([
                dbc.Col(dbc.Button(html.I(className="fas fa-chevron-left"), id="prev-year-map-button", color="primary", className="me-2"), width=2, className="d-flex justify-content-end align-items-center"),
                dbc.Col(html.H4(id="current-map-year", className="text-center mb-0"), width=8, className="d-flex justify-content-center align-items-center"),
                dbc.Col(dbc.Button(html.I(className="fas fa-chevron-right"), id="next-year-map-button", color="primary", className="ms-2"), width=2, className="d-flex justify-content-start align-items-center"),
            ], className="mb-3 align-items-center"),
        ], id="year-map-navigation", style={'display': 'none', 'width': '100%', 'justifyContent': 'center'}),
        html.Div([
            html.Img(
                src=get_image_url(app, 'DIAS 2010.png'),
                id="heatmap-year-map",
                style={
                    'width': '50px',
                    'height': '50px',
                    'objectFit': 'cover',
                    'cursor': 'pointer',
                    'transition': 'all 0.3s ease',
                    'display': 'block',
                    'margin': '0'
                }
            ),
            dbc.Tooltip("", target="heatmap-year-map", id="heatmap-year-tooltip")
        ], id="container-heatmap-year-map", className="mb-4 ms-3"),
        dcc.Store(id='current-year-map-index', data=0),
        dcc.Store(id='year-map-list', data=[str(y) for y in range(2010, 2024)])
    ])
], fluid=True)

@app.callback(
    Output("grafico-polar-total", "figure"),
    [Input("cidade-hw-total", "value")]
)
def update_hw_total(cidade_total):
    if not cidade_total or df.empty or data_processor is None:
        return visualizer.create_polar_plot(pd.DataFrame(), "", None)
    df_polar_total = data_processor.calculate_hw_monthly_all_years(cidade_total)
    return visualizer.create_polar_plot(df_polar_total, cidade_total, None)

def create_calendar_component(dias_calor, ano, mes, cidade):
    """Cria um componente de calendário com os dias de ondas de calor destacados."""
    cal = calendar.monthcalendar(ano, mes)
    month_name = calendar.month_name[mes]
    
    header = html.Div([
        html.H4(f"{month_name} {ano}", className="text-center mb-3"),
        html.Div([
            html.Div(day, className="text-center fw-bold")
            for day in ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        ], className="d-flex justify-content-between mb-2")
    ])
    
    def get_intensity_color(intensity):
        if pd.isna(intensity):
            return "#e63946"
        intensity = str(intensity).strip().lower()
        if intensity == "low-intensity":
            return "#ff9f1c"
        elif intensity == "severe":
            return "#e63946"
        elif intensity == "extreme":
            return "#dc2f3d"
        else:
            return "#e63946"
    
    weeks = []
    for week in cal:
        week_divs = []
        for day in week:
            if day == 0:
                week_divs.append(html.Div("", className="calendar-day"))
            else:
                current_date = date(ano, mes, day)
                is_heat_wave = current_date in dias_calor
                
                if is_heat_wave:
                    try:
                        dia_data = df[(df["cidade"] == cidade) & (df["index"].dt.date == current_date)].iloc[0]
                        intensity_color = get_intensity_color(dia_data.get('HWDay_Intensity', None))
                        popup_content = html.Div([
                            html.H5(f"Dia {day}/{mes}/{ano}", className="text-center mb-3"),
                            html.P(f"Temperatura Máxima: {dia_data.get('tempMax', 'N/A')}°C", className="mb-2"),
                            html.P(f"Temperatura Média: {dia_data.get('tempMed', 'N/A')}°C", className="mb-2"),
                            html.P(f"Temperatura Mínima: {dia_data.get('tempMin', 'N/A')}°C", className="mb-2"),
                        ], className="p-3")
                        day_button = dbc.Button(
                            str(day),
                            id={"type": "calendar-day", "index": f"{ano}-{mes}-{day}"},
                            className="calendar-day heat-wave",
                            style={
                                "backgroundColor": intensity_color,
                                "color": "white",
                                "borderRadius": "50%",
                                "width": "40px",
                                "height": "40px",
                                "display": "flex",
                                "alignItems": "center",
                                "justifyContent": "center",
                                "margin": "2px",
                                "border": "none",
                                "padding": "0"
                            }
                        )
                        day_div = html.Div([
                            day_button,
                            dbc.Popover(popup_content, target={"type": "calendar-day", "index": f"{ano}-{mes}-{day}"}, trigger="click", placement="top", className="popover-custom")
                        ])
                    except:
                        day_div = html.Div(str(day), className="calendar-day", style={"backgroundColor": "#e63946", "color": "white", "borderRadius": "50%", "width": "40px", "height": "40px", "display": "flex", "alignItems": "center", "justifyContent": "center", "margin": "2px"})
                else:
                    day_div = html.Div(str(day), className="calendar-day", style={"backgroundColor": "transparent", "color": "black", "borderRadius": "50%", "width": "40px", "height": "40px", "display": "flex", "alignItems": "center", "justifyContent": "center", "margin": "2px"})
                week_divs.append(day_div)
        weeks.append(html.Div(week_divs, className="d-flex justify-content-between mb-2"))
    
    return html.Div([
        header,
        html.Div(weeks, className="calendar-body")
    ], className="calendar-container p-3", style={"backgroundColor": "white", "borderRadius": "10px", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"})

def create_calendar_grid(dias_calor, ano, cidade):
    """Cria a grade de calendários para todos os meses."""
    calendars = []
    for mes in range(1, 13):
        calendars.append(
            dbc.Col(create_calendar_component(dias_calor, ano, mes, cidade), width=4, className="mb-4")
        )
    return dbc.Row(calendars)

@app.callback(
    [Output("grafico-polar", "figure"),
     Output("calendar-container", "children")],
    [Input("cidade-hw", "value"), Input("ano-hw", "value")]
)
def update_hw_annual(cidade, ano):
    if df.empty or not cidade or not ano or data_processor is None:
        return visualizer.create_polar_plot(pd.DataFrame(), "", 0), []
    df_polar = data_processor.calculate_hw_monthly(cidade, ano)
    dias_calor = data_processor.get_heat_wave_days(cidade)
    calendar_children = create_calendar_grid(dias_calor, ano, cidade)
    return visualizer.create_polar_plot(df_polar, cidade, ano), calendar_children

@app.callback(
    Output("calendar-container", "style"),
    [Input("btn-calendario", "n_clicks")],
    [State("calendar-container", "style")]
)
def toggle_calendar(n_clicks, current_style):
    if n_clicks is None:
        n_clicks = 0
    if n_clicks % 2 == 0:
        return {"display": "none"}
    else:
        return {"display": "block"}

@app.callback(
    Output("grafico-temp-hw", "figure"),
    [Input("cidade-hw", "value"), Input("ano-hw", "value")]
)
def update_temp_hw_plot(cidade, ano):
    if df.empty or not cidade or not ano:
        return go.Figure()
    return visualizer.create_temperature_hw_plot(df, cidade, ano)

@app.callback(
    Output("grafico-ehf-hw", "figure"),
    [Input("cidade-hw", "value"), Input("ano-hw", "value")]
)
def update_ehf_hw_plot(cidade, ano):
    if df.empty or not cidade or not ano:
        return go.Figure()
    dff = df[(df["cidade"] == cidade) & (df["year"] == ano)].copy()
    if dff.empty:
        return go.Figure()
    dff["index"] = pd.to_datetime(dff["index"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dff["index"], y=dff["EHF"], mode="lines", name="EHF", line=dict(color="black")))
    fig.add_trace(go.Scatter(x=dff["index"], y=[0]*len(dff), mode="lines", name="Limiar OC", line=dict(color="red", dash="dash")))
    max_abs_ehf = max(abs(dff["EHF"].max()), abs(dff["EHF"].min()), 12)
    y_tickvals = [-12, 0, 12]
    if max_abs_ehf > 12:
        step = 6
        max_tick = int((max_abs_ehf // step + 1) * step)
        y_tickvals = list(range(-max_tick, max_tick+1, step))
    fig.update_layout(
        title=f"EHF Diário e Limiar de Onda de Calor (OC) ({cidade}, {ano})",
        xaxis_title="Data", yaxis_title="EHF (°C)",
        legend=dict(orientation="h"),
        yaxis=dict(tickvals=y_tickvals, zeroline=True, zerolinecolor='red')
    )
    return fig

@app.callback(
    Output("grafico-umidade-hw", "figure"),
    [Input("cidade-hw", "value"), Input("ano-hw", "value")]
)
def update_umidity_hw_plot(cidade, ano):
    if df.empty or not cidade or not ano:
        return go.Figure()
    return visualizer.create_umidity_hw_plot(df, cidade, ano)

@app.callback(
    [Output("heatmap-oc", "figure"),
     Output("btn-heatmap-dias", "active"),
     Output("btn-heatmap-eventos", "active")],
    [Input("btn-heatmap-dias", "n_clicks"),
     Input("btn-heatmap-eventos", "n_clicks")]
)
def update_heatmap(dias_clicks, eventos_clicks):
    if df.empty or data_processor is None:
        return {}, True, False
    
    ctx = dash.callback_context
    button_id = None
    if ctx.triggered:
        button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if button_id == "btn-heatmap-eventos":
        df_heatmap_data = data_processor.prepare_heatmap_events_data()
        is_dias_active = False
        is_eventos_active = True
        title = "Frequência de Eventos de Ondas de Calor por Ano e Cidade"
        color_bar_title = "Número de Eventos"
        color_scale = "Oranges"
    else:
        df_heatmap_data = data_processor.prepare_heatmap_data()
        is_dias_active = True
        is_eventos_active = False
        title = "Frequência de Dias de Ondas de Calor por Ano e Cidade"
        color_bar_title = "Número de Dias"
        color_scale = "Reds"
    
    if df_heatmap_data.empty:
        return {}, is_dias_active, is_eventos_active
    
    fig = px.imshow(
        df_heatmap_data.pivot(index='cidade', columns='year', values='count').fillna(0),
        labels=dict(x="Ano", y="Cidade", color=color_bar_title),
        color_continuous_scale=color_scale,
        aspect="auto"
    )
    
    fig.update_layout(
        title=title,
        xaxis_title="Ano",
        yaxis_title="Cidade",
        coloraxis_colorbar_title=color_bar_title,
        height=500
    )
    
    return fig, is_dias_active, is_eventos_active

@app.callback(
    [Output('img-mapa-temperatura', 'style'),
     Output('mapa-temperatura-tooltip', 'children')],
    [Input('img-mapa-temperatura', 'n_clicks')],
    [State('img-mapa-temperatura', 'style')]
)
def toggle_mapa_temperatura_size(n_clicks, current_style):
    if n_clicks is None:
        n_clicks = 0
    
    initial_map_style = {
        'width': '50px',
        'height': '50px',
        'objectFit': 'cover',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'display': 'block',
        'marginLeft': '15px'
    }
    
    expanded_map_style = {
        'width': '80%',
        'height': 'auto',
        'objectFit': 'contain',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'display': 'block',
        'margin': '0 auto'
    }
    
    if n_clicks % 2 == 0:
        return initial_map_style, "Clique para expandir"
    else:
        return expanded_map_style, "Clique para reduzir"

@app.callback(
    [Output('heatmap-year-map', 'style'),
     Output('year-map-navigation', 'style')],
    [Input('heatmap-year-map', 'n_clicks')],
    [State('heatmap-year-map', 'style'),
     State('year-map-navigation', 'style')]
)
def toggle_heatmap_map_size(n_clicks, current_map_style, current_nav_style):
    if n_clicks is None:
        n_clicks = 0
    
    initial_map_style = {
        'width': '50px',
        'height': '50px',
        'objectFit': 'cover',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'display': 'block',
        'margin': '0'
    }
    
    expanded_map_style = {
        'width': '50%',
        'height': 'auto',
        'objectFit': 'contain',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'display': 'block',
        'margin': '0 auto'
    }
    
    hidden_nav_style = {'display': 'none'}
    visible_nav_style = {'display': 'flex', 'justifyContent': 'center', 'width': '100%'}
    
    if n_clicks % 2 == 0:
        return initial_map_style, hidden_nav_style
    else:
        return expanded_map_style, visible_nav_style

@app.callback(
    Output('current-year-map-index', 'data'),
    [Input('prev-year-map-button', 'n_clicks'),
     Input('next-year-map-button', 'n_clicks')],
    [State('current-year-map-index', 'data'),
     State('year-map-list', 'data')]
)
def update_year_map_index(prev_clicks, next_clicks, current_index, year_list):
    if not year_list:
        return 0
    
    ctx = dash.callback_context
    if not ctx.triggered:
        return current_index
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    n_years = len(year_list)
    
    if button_id == 'prev-year-map-button':
        return (current_index - 1 + n_years) % n_years
    elif button_id == 'next-year-map-button':
        return (current_index + 1) % n_years
    
    return current_index

@app.callback(
    [Output('heatmap-year-map', 'src'),
     Output('current-map-year', 'children'),
     Output('heatmap-year-tooltip', 'children')],
    [Input('current-year-map-index', 'data'),
     Input('year-map-list', 'data')]
)
def update_heatmap_year_map(current_index, year_list):
    if not year_list:
        return '', '', ''
    
    year = year_list[current_index]
    img_src = get_image_url(app, f'DIAS {year}.png')
    return img_src, f'Ano: {year}', f'Mapa do Ano {year}'

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8050)
