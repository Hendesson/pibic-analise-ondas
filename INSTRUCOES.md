# Instruções para Dashboard Ondas de Calor

Este projeto precisa de um `app.py` completo. Você pode:

1. **Copiar do projeto original:**
   - Copie `app.py` do projeto principal
   - Remova as abas que não são de ondas de calor
   - Mantenha apenas a aba "Análise de Ondas de Calor"

2. **Ou usar o código base:**
   - O projeto já tem `data_processing.py` e `visualization.py` configurados
   - Você precisa criar o `app.py` com os callbacks necessários
   - Veja o projeto original em `app.py` linhas 1148-1285 para referência

3. **Estrutura necessária:**
   - Gráficos polares (total e por ano)
   - Heatmap de frequência
   - Gráficos de temperatura, EHF e umidade com ondas de calor
   - Calendário interativo (opcional)

## Arquivos necessários:

- `data/temp.xlsx` ou `processed/temp.parquet`
- `assets/` com todas as imagens
- `app.py` (precisa ser criado ou copiado do original)

## Dependências:

Todas as dependências estão em `requirements.txt`. O projeto usa:
- `data_processing.py` com métodos para ondas de calor
- `visualization.py` com gráficos polares e outros
