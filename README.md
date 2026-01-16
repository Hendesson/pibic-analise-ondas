# Dashboard Análise de Ondas de Calor - Geocalor

Dashboard leve e independente para análise de ondas de calor.

## Características

- Gráficos polares de frequência mensal de ondas de calor
- Visualização de temperatura, EHF e umidade com ondas de calor
- Heatmap de frequência de ondas de calor por ano e cidade
- Calendário interativo de ondas de calor
- Mapas anuais de ondas de calor

## Requisitos

- Python 3.11+
- Docker (opcional)
- Arquivo de dados: `data/temp.xlsx` ou `processed/temp.parquet`

## Instalação Local

```bash
pip install -r requirements.txt
python app.py
```

## Executar com Docker

```bash
docker build -t dashboard-ondas-calor .
docker run -p 8050:8050 dashboard-ondas-calor
```
