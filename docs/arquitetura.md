# Arquitetura da Solução

## Visão geral

A solução é um pipeline offline que transforma dados públicos em uma Ficha Técnica de capacidade hídrica para data centers. O fluxo separa dados, modelos e decisão.

```mermaid
flowchart LR
    A[Fontes públicas<br/>OWRD, NOAA, US Census,<br/>Open-Meteo, IBGE, SINISA] --> B[ETL<br/>src/etl.py]
    B --> C[Painel de cidades<br/>panel_cidades.csv]
    B --> D[Painel de data centers<br/>panel_datacenters_sazonal.csv]
    C --> E[Modelo 1<br/>demanda urbana<br/>RidgeCV + P90]
    D --> F[Modelo 2 v6<br/>fator sazonal<br/>RidgeCV / RandomForest]
    E --> G[Ficha Técnica<br/>src/ficha_tecnica.py]
    F --> G
    G --> H[CSVs e resumo<br/>The Dalles + Eldorado]
    H --> I[Dashboard Streamlit<br/>app.py]
    H --> J[Checklist para prefeituras<br/>docs/checklist_prefeituras.md]
    F --> K[Relatórios e artefatos<br/>relatorio_validacao_v6.md<br/>modelo2_fator_sazonal_v6.joblib]
```

## Componentes

| Componente | Arquivo | Função |
|---|---|---|
| ETL | `src/etl.py` | Coleta, limpeza e reconciliação das fontes públicas |
| Modelo 1 | `src/train_demanda_cidade.py` | Estima a demanda urbana mensal com margem P90 |
| Preparação do Modelo 2 | `src/preparar_modelo2.py` | Harmoniza clima, calcula fator sazonal, flags e regimes |
| Modelo 2 v6 | `src/train.py` | Treina e valida o fator sazonal |
| Relatórios | `src/relatorio_validacao.py` | Gera métricas e relatório da v6 |
| Figuras | `src/gerar_graficos.py` | Gera gráficos de desempenho |
| Ficha Técnica | `src/ficha_tecnica.py` | Combina demanda urbana, fator sazonal, WUE e capacidade |
| Dashboard | `app.py` | Visualização interativa dos CSVs da Ficha Técnica |
| Checklist | `docs/checklist_prefeituras.md` | Triagem para prefeituras |

## Fluxo de dados

1. **Coleta:** OWRD, NOAA, US Census, Open-Meteo, IBGE, SINISA e documentos locais.
2. **Limpeza:** normalização de unidades, exclusão de anos incompletos, reformas, rampas e lacunas.
3. **Harmonização:** clima padronizado para Virgínia, The Dalles e Loudoun.
4. **Modelagem:** demanda urbana (Modelo 1) e fator sazonal (Modelo 2 v6).
5. **Decisão:** Ficha Técnica com MW máximo, mês crítico, folga e semáforo.
6. **Entrega:** CSVs, resumo, dashboard e checklist.

## Implantação

- Execução local, sem dependência de servidor de tracking.
- Dados e artefatos versionados no repositório.
- Dashboard lê apenas CSVs pré-calculados; não treina nem faz requisições externas.
- Reprodução documentada no `README.md`.
