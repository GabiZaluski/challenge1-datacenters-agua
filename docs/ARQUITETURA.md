# Arquitetura da Solução — Data Centers e Água

> **Representação visual em alta resolução:** [`docs/arquitetura_solucao.png`](arquitetura_solucao.png) *(gerada por [`src/gerar_diagrama_arquitetura.py`](../src/gerar_diagrama_arquitetura.py))*

## Diagrama de Fluxo de Dados e Componentes

```mermaid
flowchart LR
    subgraph FONTES["1. Fontes Públicas Reais (100% sem dados sintéticos)"]
        F1["OWRD + NOAA GSOM + US Census<br/>(8 cidades Oregon + The Dalles)"]
        F2["Virgínia (54 sites) + The Dalles<br/>+ Loudoun + Open-Meteo"]
        F3["IBGE + SINISA 2024 + PRAE Corsan<br/>+ SEMA + 35 Benchmarks WUE"]
    end

    subgraph ETL["2. ETL e Harmonização (src/)"]
        E1["src/etl.py<br/>panel_cidades.csv (2.456 limpos)<br/>+ auditoria_excluidas.csv (520)"]
        E2["src/preparar_modelo2.py<br/>panel_datacenters_sazonal.csv<br/>(1.723 usáveis · 3 regimes)"]
    end

    subgraph ML["3. Pipeline de ML e Validação (src/)"]
        M1["src/train_demanda_cidade.py<br/>Modelo 1: RidgeCV + Duan + P90<br/>(LOCO + Holdout The Dalles)"]
        M2["src/train.py (v6)<br/>Modelo 2: RidgeCV / RF<br/>(GroupKFold + Externo Loudoun)"]
    end

    subgraph FICHA["4. Motor Físico e Ficha Técnica"]
        C1["src/ficha_tecnica.py<br/>Demanda_DC = WUE × MW × 24 × fator<br/>Folga = Capacidade − Demanda_P90"]
        C2["reports/ficha_the_dalles.csv<br/>reports/ficha_eldorado.csv"]
    end

    subgraph PRODUTOS["5. Produtos Finais e Decisão"]
        P1["app.py (Streamlit)<br/>Dashboard 100% offline"]
        P2["docs/checklist_prefeituras.md<br/>Checklist 1 página + Semáforo"]
        P3["reports/apresentacao_final_challenge1.pptx<br/>+ Relatórios e Figuras"]
    end

    F1 --> E1 --> M1 --> C1
    F2 --> E2 --> M2 --> C1
    F3 --> C1
    C1 --> C2 --> P1
    C2 --> P2
    C2 --> P3
```

## Responsabilidade de Cada Camada

1. **Ingestão e Fontes (`data/raw/`):** coleta de séries públicas oficiais sem geração de dados sintéticos.
2. **ETL e Auditoria (`src/etl.py`, `src/preparar_modelo2.py`):** conversão exata de unidades, harmonização climática via Open-Meteo, detecção de anomalias (marcadas/separadas em arquivos de auditoria, nunca apagadas silenciosamente) e geração dos relatórios `reports/data_profile.md` e `reports/data_profile_dc.md`.
3. **Modelagem e Registro (`src/train_demanda_cidade.py`, `src/train.py`):** treino e validação sem vazamento (`TimeSeriesSplit`, `LOCO`, `GroupKFold` por `site_id`, holdouts externos em The Dalles e Loudoun), salvando artefatos `.joblib`, métricas CSV, parâmetros JSON e relatórios Markdown versionados no Git (com exportador opcional `src/registrar_mlflow.py`).
4. **Ficha Técnica (`src/ficha_tecnica.py`):** integra os blocos de ML com a fórmula física (`WUE × MW × 24 × fator_sazonal`) e limites locais de infraestrutura (ETA/rede vs. manancial), gerando os CSVs pré-calculados em `reports/`.
5. **Camada de Consumo (`app.py`, `docs/checklist_prefeituras.md`, `reports/apresentacao_final_challenge1.pptx`):** interface leve e 100% offline para gestores públicos e apresentação.
