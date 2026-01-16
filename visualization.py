"""
Visualizações para dashboard de ondas de calor.
"""
import plotly.graph_objs as go
import plotly.express as px
from typing import Optional
import pandas as pd
import logging

logger = logging.getLogger(__name__)

class Visualizer:
    def __init__(self):
        pass

    def create_polar_plot(self, df_polar: pd.DataFrame, cidade: str, ano: Optional[int]) -> go.Figure:
        """Cria o gráfico polar de frequência mensal."""
        if df_polar.empty or df_polar["frequencia"].sum() == 0:
            fig = go.Figure()
            fig.add_annotation(
                text="Nenhuma onda de calor registrada para esta cidade/ano",
                xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False
            )
            return fig
        
        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=df_polar["frequencia"],
            theta=df_polar["mes"],
            fill="toself",
            mode="lines+markers",
            line=dict(color="blue", width=2),
            marker=dict(color="blue", size=8),
            name="Frequência"
        ))
        
        title = f"Frequência de Ondas de Calor em {cidade}"
        if ano is not None:
            title += f" - {ano}"
        else:
            title += " (Todos os anos)"
        
        fig.update_layout(
            title=title,
            polar=dict(
                radialaxis=dict(visible=True, tickfont=dict(size=10), gridcolor="rgba(0,0,0,0.1)"),
                angularaxis=dict(direction="clockwise", tickfont=dict(size=10))
            ),
            showlegend=False,
            height=400,
            margin=dict(l=50, r=50, t=100, b=50),
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(size=12)
        )
        return fig

    def create_temperature_hw_plot(self, df: pd.DataFrame, cidade: str, ano: int) -> go.Figure:
        """Cria o gráfico de temperaturas com indicadores de ondas de calor."""
        if df.empty:
            return go.Figure()
        
        dff = df[(df["cidade"] == cidade) & (df["year"] == ano)].copy()
        if dff.empty:
            return go.Figure()
        
        dff['index'] = pd.to_datetime(dff['index'])
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(x=dff["index"], y=dff["tempMax"], mode='lines+markers', name="Máxima", line=dict(color="red"), marker=dict(size=4)))
        fig.add_trace(go.Scatter(x=dff["index"], y=dff["tempMed"], mode='lines+markers', name="Média", line=dict(color="orange"), marker=dict(size=4)))
        fig.add_trace(go.Scatter(x=dff["index"], y=dff["tempMin"], mode='lines+markers', name="Mínima", line=dict(color="blue"), marker=dict(size=4)))
        
        # Adiciona formas para dias de onda de calor
        shapes = []
        for index, row in dff.iterrows():
            if 'isHW' in row and pd.notna(row['isHW']):
                is_hw_day = str(row['isHW']).strip().upper() in ['VERDADEIRO', 'TRUE', '1']
                if is_hw_day:
                    shapes.append({
                        'type': 'rect', 'xref': 'x', 'yref': 'paper',
                        'x0': row['index'] - pd.Timedelta(days=0.5),
                        'x1': row['index'] + pd.Timedelta(days=0.5),
                        'y0': 0, 'y1': 1,
                        'fillcolor': 'orange', 'opacity': 0.4,
                        'line': dict(width=0), 'layer': 'below'
                    })
        
        # Picos de temperatura
        high_temp_threshold = dff['tempMax'].quantile(0.95) if not dff['tempMax'].empty else None
        annotations = []
        if high_temp_threshold is not None:
            for index, row in dff.iterrows():
                if row['tempMax'] >= high_temp_threshold:
                    annotations.append({
                        'x': row['index'], 'y': row['tempMax'],
                        'text': 'Pico', 'showarrow': True,
                        'arrowhead': 2, 'ax': 0, 'ay': -40,
                        'bgcolor': 'rgba(255, 68, 68, 0.8)',
                        'font': dict(color='white', size=10)
                    })
        
        fig.update_layout(
            title=f"Temperatura Diária e Ondas de Calor ({cidade}, {ano})",
            xaxis_title="Data", yaxis_title="Temperatura (°C)",
            shapes=shapes, annotations=annotations,
            plot_bgcolor="white", paper_bgcolor="white",
            font=dict(size=12), hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        return fig

    def create_umidity_hw_plot(self, df: pd.DataFrame, cidade: str, ano: int) -> go.Figure:
        """
        Cria o gráfico de umidade com indicadores de ondas de calor.
        
        Args:
            df: DataFrame com os dados
            cidade: Nome da cidade
            ano: Ano de análise
            
        Returns:
            Figura do Plotly
        """
        if df.empty:
            return go.Figure()
        
        dff = df[
            (df["cidade"] == cidade) &
            (df["year"] == ano)
        ].copy()
        
        if dff.empty:
            return go.Figure()
        
        # Garante que 'index' é datetime para plotagem
        dff['index'] = pd.to_datetime(dff['index'])
        
        # Verifica se tem a coluna HumidadeMed
        if "HumidadeMed" not in dff.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        # Adiciona trace de umidade
        fig.add_trace(go.Scatter(
            x=dff["index"],
            y=dff["HumidadeMed"],
            mode='lines+markers',
            name="Umidade Média",
            line=dict(color="rgb(0, 128, 255)"),
            marker=dict(size=4)
        ))
        
        # Mapeamento de intensidade para cor (transparência ou tonalidade de laranja)
        def get_hw_color_intensity(intensity):
            intensity_map = {
                "low-intensity": 0.4,  # Mais transparente
                "severe": 0.6,       # Médio
                "extreme": 0.8       # Menos transparente/Mais opaco
            }
            return intensity_map.get(str(intensity).strip().lower(), 0.3) # Default para opacidade baixa
        
        # Adiciona formas para dias de onda de calor
        shapes = []
        for index, row in dff.iterrows():
            is_hw_day = False
            if 'isHW' in row and pd.notna(row['isHW']):
                is_hw_day = str(row['isHW']).strip().upper() in ['VERDADEIRO', 'TRUE', '1']
            
            if is_hw_day:
                opacity = get_hw_color_intensity(row.get('HW_Intensity', 'low-intensity'))
                shapes.append({
                    'type': 'rect',
                    'xref': 'x',
                    'yref': 'paper',
                    'x0': row['index'] - pd.Timedelta(days=0.5),
                    'x1': row['index'] + pd.Timedelta(days=0.5),
                    'y0': 0,
                    'y1': 1,
                    'fillcolor': 'orange',
                    'opacity': opacity,
                    'line': dict(width=0),
                    'layer': 'below'
                })
        
        # Adiciona anotações para dias de onda de calor
        hw_day_annotations = []
        for index, row in dff.iterrows():
            is_hw_day = False
            if 'isHW' in row and pd.notna(row['isHW']):
                is_hw_day = str(row['isHW']).strip().upper() in ['VERDADEIRO', 'TRUE', '1']

            if is_hw_day and 'HWDay_Intensity' in row and pd.notna(row['HWDay_Intensity']):
                hw_day_annotations.append({
                    'x': row['index'],
                    'y': 1.02,
                    'xref': 'x',
                    'yref': 'paper',
                    'text': str(row['HWDay_Intensity']),
                    'showarrow': False,
                    'bgcolor': 'rgba(255, 165, 0, 0.6)',
                    'bordercolor': 'orange',
                    'borderwidth': 1,
                    'borderpad': 2,
                    'font': dict(color='white', size=9),
                    'textangle': 0,
                    'xanchor': 'center',
                    'yanchor': 'bottom'
                })

        fig.update_layout(
            title=f"Umidade Diária e Ondas de Calor em {cidade} - {ano}",
            xaxis_title="Data",
            yaxis_title="Umidade Relativa (%)",
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(size=12),
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            shapes=shapes,
            annotations=hw_day_annotations
        )
        
        return fig
