# Data Centers e Água — Challenge 1 (Residência em IA · Instituto Eldorado)

> **Pergunta essencial:** *"Dada uma cidade qualquer, ela tem capacidade hídrica para suportar um data center do tamanho e do tipo de resfriamento previstos, sem comprometer o próprio abastecimento?"*

**Equipe:** Alan, Antonio, Charles, Gabriel e Marla · **Entrega:** 18/12/2026  
**Como contribuir:** [COMO_CONTRIBUIR.md](COMO_CONTRIBUIR.md) · **Guia simples passo a passo:** [docs/GUIA_SIMPLES_DO_PROJETO.md](docs/GUIA_SIMPLES_DO_PROJETO.md) · **Tarefas:** [GitHub Issues](https://github.com/GabiZaluski/challenge1-datacenters-agua/issues)

---

## O que o projeto entrega

Uma **metodologia e um modelo reutilizáveis** que respondem, em faixas de cenário, a três perguntas:

1. **Quanta água** um data center consome, mês a mês, dado o clima local, a capacidade em MW e o tipo de resfriamento?
2. **Quanto isso pesa** na demanda da cidade e na capacidade do sistema de abastecimento, principalmente no mês crítico?
3. **Quantos MW cabem** na cidade para cada tecnologia de resfriamento antes de a folga do sistema se esgotar?

O produto final é a **Ficha Técnica da Cidade**: uma tabela de cenários que um licenciador ou uma prefeitura preenche com dados locais e lê o resultado.

> **Eldorado do Sul (RS)** e a Scala AI City são o primeiro caso de aplicação, não o limite do modelo. Nenhuma etapa do pipeline é específica de uma cidade.

---

## Como o modelo funciona

O sistema separa dois blocos, combinados na Ficha Técnica:

| Bloco | Pergunta | Entradas | Saída |
|---|---|---|---|
| **A. Demanda da cidade** | Quanto a cidade consome sem o data center? | População, clima mensal | Demanda mensal base (m³/dia) com margem para o pico |
| **B. Perfil do data center** | Como o consumo varia no ano? | Clima mensal, tipo de resfriamento, MW | Fator sazonal (água do mês ÷ média anual) e WUE |
| **C. Capacidade e folga** | Cabe? | Capacidade do sistema de abastecimento | MW máximo por cenário de resfriamento |

A fórmula física de ordem de grandeza do bloco B é:

```text
Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 h
```

*(Nota de unidade: `1 MW = 1.000 kW` e `1 m³ = 1.000 L`; os dois fatores `1.000` se cancelam. Por isso `WUE × MW × 24` resulta diretamente em `m³/dia`.)*

O modelo de ML aprende **a forma sazonal** — como o consumo sobe com o calor. O WUE de projeto e a capacidade em MW entram como premissas declaradas. A folga é:

```text
Folga = Capacidade do sistema − (Demanda da cidade + Demanda_DC)
```

---

## Pipeline e Resultados Finais

### Etapa 1 — ETL e refinamento (`src/etl.py`)

Pipeline reprodutível que integra três fontes públicas:

1. **Água municipal mensal (1995–2025) — OWRD:** 8 cidades limpas do Oregon, sem data centers de hiperescala, mais The Dalles separada para validação externa.
2. **Clima mensal — NOAA NCEI GSOM:** temperatura média, máxima e mínima, precipitação e dias quentes acima de 32,2 °C.
3. **População oficial (1994–2025) — US Census Bureau (PEP):** interpolada mensalmente.

| Métrica | Valor | Observação |
|---|---:|---|
| Linhas limpas para treino da demanda urbana | 2.456 | 8 cidades do Oregon, sem nulos em água, clima e população |
| Linhas de validação externa (The Dalles, WY 1997–2025) | 348 | Separadas do treino |
| Linhas barradas para auditoria | 520 | Erros de unidade, anos zerados, mudança de estação e lacunas climáticas |
| Benchmarks de WUE | 35 | Aba `WUE` da planilha das 3 empresas, sem imputação |

Detalhamento em `reports/data_profile.md`.

### Bloco A — Modelo 1: demanda urbana (`src/train_demanda_cidade.py`)

- **Dados:** 2.456 meses limpos de 8 cidades do Oregon (`data/processed/panel_cidades.csv`), com The Dalles totalmente fora do treino.
- **Modelo:** `Pipeline(StandardScaler(), RidgeCV(alpha=7.943))` sobre `log(demanda_m3_dia)`, com correção de Duan (`1.0445`).
- **Leave-One-City-Out:** MAE `2.845,9 m³/dia`, MAPE `33,3%` e ganho de `+22,9%` sobre o baseline per capita no ano todo (`+29,8%` no verão crítico jun–set).
- **Validação externa em The Dalles:** MAPE `30,0%` (`pre_google`) e `29,8%` (`com_google_subtraido`) no verão crítico.
- **Margem P90:** cobertura empírica de `91,2%` a `100,0%` em The Dalles no verão.
- **Artefatos:** `reports/modelo1_ridge_demanda_cidade.joblib` e `reports/relatorio_modelo1_cidades.md`.

### Bloco B — Modelo 2 v6: fator sazonal (`src/preparar_modelo2.py` + `src/train.py`)

- **Painel harmonizado:** `data/processed/panel_datacenters_sazonal.csv`, com `1.723` linhas usáveis — `1.507` Virgínia, `156` The Dalles e `60` Loudoun (validação externa). `19` linhas de reforma de `columbia_rd` em 2025/2026 foram barradas.
- **Alvo:** `fator_sazonal = água/dia do mês ÷ média anual da instalação` (`1,0` = média anual).
- **Variáveis:** `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`; versão puramente climática sem calendário do Hemisfério Norte para transferência ao Sul. `wue_evaporative` foi removida para evitar circularidade.
- **Validação:** divisão temporal, `GroupKFold` por `site_id`, transferência entre climas, validação externa em Loudoun e avaliação por `regime_site`.

| Experimento | Melhor modelo | MAE | Ganho vs média do mês | Ganho vs constante 1 |
|---|---|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` / `regressao_linear` | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` | `random_forest` | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` | `ridge_cv` | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` | `ridge_cv` | `0,0849` | `+39,9%` | `+68,3%` |
| `virginia_continuo_para_loudoun` | `random_forest` | `0,2726` | `+11,0%` | `+37,6%` |
| `combinado_continuo_para_loudoun` | `random_forest` | `0,2682` | `+0,4%` | `+38,6%` |

**Achados:** `hot_days` (42,7%), `temperature_mean` (33,0%) e `temperature_max` (19,0%) dominam a importância; `mes_sin`/`mes_cos` somam apenas 0,4%. A leitura é de associação, não de causa. Misturar regimes piora a transferência: em Loudoun, o modelo global tem MAE `0,4883`; separando o regime contínuo, cai para `0,2726`.

**Artefatos:** `reports/modelo2_fator_sazonal_v6.joblib`, `reports/fator_sazonal_parametros_v6.json` e `reports/relatorio_validacao_v6.md`.

### Bloco C — Ficha Técnica (`src/ficha_tecnica.py`)

Gera:

- `reports/ficha_the_dalles.csv`: 12 meses × 6 cenários de WUE.
- `reports/ficha_eldorado.csv`: 4 cargas × 6 WUE × 2 fatores sazonais.
- `reports/ficha_tecnica_resumo.md`: síntese para leitura rápida.

**The Dalles:** capacidade de `9,9 MGD` = `37.475,6 m³/dia`; demanda urbana pela captação mensal observada; fator sazonal P90 da curva `the_dalles_continuo` (v6).

| Indicador | Valor |
|---|---:|
| Limite com WUE `1,80 L/kWh` no mês crítico (junho) | **`141,8 MW`** |
| Limite com WUE `1,80 L/kWh` no melhor mês (março) | **`694,8 MW`** |

**Eldorado do Sul (cenários físicos):** demanda urbana de referência `6.886 m³/dia`; SIGUA com `31.968 m³/dia` de projeto e `45.360 m³/dia` em operação (`141,9%` do projeto); Lago Guaíba com `25.274.592 m³/dia` outorgáveis.

| Cenário | Demanda do data center | Comparação |
|---|---:|---:|
| `1.800 MW`, WUE `0,05 L/kWh` | `2.160 m³/dia` | `31,4%` do consumo urbano |
| `1.800 MW`, WUE `1,80 L/kWh` | `77.760 m³/dia` | `1.129,2%` do consumo urbano; `171,4%` do SIGUA atual |

### Degrau 7 — Checklist para prefeituras

O checklist de uma página está em [`docs/checklist_prefeituras.md`](docs/checklist_prefeituras.md). Ele organiza dados mínimos, 10 perguntas de triagem, conta rápida, semáforo e sinais de alerta. É uma ferramenta de triagem, não substitui projeto, outorga ou licenciamento.

### Dashboard interativo (`app.py`)

Painel fino em Streamlit (`streamlit run app.py`) que lê **exclusivamente** os CSVs pré-calculados em `reports/` (`100%` offline, sem treino ao vivo e com carga inicial `< 2s`). Possui duas abas interativas:
- **The Dalles (validado por ML / OWRD):** seletor de WUE, demanda mensal (média e P90) vs. capacidade (`9,9 MGD`) e `MW_max` com destaque do mês crítico.
- **Eldorado do Sul (cenários físicos):** seletores de carga (`54` a `5.000 MW`), WUE e fator sazonal, destacando o contraste entre **SIGUA saturado (`141,9%` do projeto, `0 MW` de folga)** e **Lago Guaíba (`25,27 milhões m³/dia` outorgáveis)**.

---

## Transparência: Origem dos Dados e Rastreabilidade

- **Dados 100% reais (zero dados sintéticos):** todos os dados de treino e validação (`2.456` meses do Oregon, `348` meses de The Dalles, `1.507` meses da Virgínia, `60` meses de Loudoun, `35` benchmarks de WUE e dados oficiais de Eldorado do Sul) vêm de fontes públicas reais. Onde não há série mensal pública (caso de Eldorado do Sul), o projeto utiliza **cenários físicos paramétricos** (`WUE × MW × 24`), explicitamente rotulados como `CENARIO FISICO (sem ML mensal validado)`.
- **Por que não utilizamos MLflow:** os modelos são leves em `scikit-learn` (treinam em segundos em CPU local) e a rastreabilidade completa foi garantida via **Git + artefatos versionados** (`v4` → `v5` → `v6` em CSV, JSON, Markdown e `.joblib`), permitindo reprodução 100% offline sem servidor de tracking externo.
- Detalhamento completo em [`docs/relatorio_dados_e_metodologia.md`](docs/relatorio_dados_e_metodologia.md).

---

## Limitações declaradas

- **Um caso medido principal.** The Dalles tem hidrômetros públicos; nos demais locais, água é medida, mas energia e MW são estimados.
- **Energia, MW e tipo de resfriamento não constam nas bases da Virgínia.** `regime_site` descreve o padrão observado na água, não a tecnologia confirmada em contrato.
- **Datas de faturamento.** Na base da Virgínia, a data registrada pode não ser a do consumo.
- **Capacidade do sistema é externa ao modelo.** Outorga, ETA, rede e reservação dependem de documentos locais.
- **Transferência entre climas e países.** O modelo transfere a forma sazonal e a sensibilidade ao clima, não o nível absoluto de consumo.
- **Amostra e autocorrelação.** As métricas centrais usam `GroupKFold` por `site_id` e validação externa em Loudoun.

---

## Como aplicar a uma nova cidade

| Passo | O que informar | Fonte típica |
|---|---|---|
| 1 | Clima mensal | Estação meteorológica oficial (NOAA, INMET etc.) |
| 2 | População e demanda urbana mensal | Censo, companhia de saneamento, SNIS/SINISA |
| 3 | Capacidade do sistema e outorgas | Companhia de saneamento e órgão gestor de recursos hídricos |
| 4 | MW e tecnologia de resfriamento | Licenciamento, anúncios do projeto, benchmarks de WUE |
| 5 | Ler a Ficha Técnica | MW máximo por cenário e meses críticos |

### Caso de aplicação: Eldorado do Sul (RS)

Dossiê em [`docs/eldorado_dados_base.md`](docs/eldorado_dados_base.md) e série em `data/raw/eldorado_snis_agua.csv` (IBGE 2026: `41.013 hab`; SINISA 2024: `180,7 L/hab/dia`, demanda urbana implícita de `6.886 m³/dia`).

- **Manancial ≠ ETA:** no Lago Guaíba há ampla vazão outorgável (`292,53 m³/s` = `25,27 milhões m³/dia`). O gargalo está na rede pública (SIGUA), que opera acima da capacidade de projeto (`525 L/s` atuais vs. `370 L/s` de projeto, `141,9%`).
- **Cenários físicos:** como não há série mensal pública nem definição contratual da tecnologia da Scala AI City, a Ficha Técnica compara WUE de `0,02` a `1,80 L/kWh` sobre os limites do SIGUA e do Lago Guaíba.

---

## Estrutura do repositório

```text
challenge1-datacenters-agua/
├── notebooks/
│   └── 01_eda_datacenters_agua.ipynb  # Notebook de EDA com visualizações e conclusões
├── src/
│   ├── etl.py                         # Etapa 1: OWRD + NOAA + US Census + The Dalles + WUE
│   ├── train_demanda_cidade.py        # Bloco A: demanda urbana (RidgeCV + P90)
│   ├── preparar_modelo2.py            # Painel harmonizado do Modelo 2
│   ├── train.py                       # Bloco B: fator sazonal v6
│   ├── relatorio_validacao.py         # Relatório da v6
│   ├── gerar_graficos.py              # Figuras da v6
│   ├── executar_pipeline.py           # Pipeline da v6
│   ├── ficha_tecnica.py               # Bloco C: Ficha Técnica
│   ├── gerar_figuras_ficha.py         # Figuras finais e prints de backup
│   ├── gerar_diagrama_arquitetura.py  # Diagrama visual da arquitetura
│   ├── gerar_apresentacao_final.py    # Gerador do PowerPoint final (10 slides)
│   └── registrar_mlflow.py            # Exportador opcional de experimentos para MLflow
├── app.py                             # Dashboard fino em Streamlit (100% offline sobre CSVs)
├── data/
│   ├── raw/                           # Dados brutos
│   └── processed/                     # Painéis limpos
├── reports/
│   ├── data_profile.md
│   ├── data_profile_dc.md
│   ├── registro_experimentos.md       # Registro consolidado de experimentos (v4 -> v6 + Modelo 1)
│   ├── relatorio_modelo1_cidades.md
│   ├── relatorio_validacao_v6.md
│   ├── ficha_the_dalles.csv
│   ├── ficha_eldorado.csv
│   ├── ficha_tecnica_resumo.md
│   ├── apresentacao_final_challenge1.pptx
│   └── figuras/                       # Figuras + backup_apresentacao/ + slides_final/
├── docs/
│   ├── GUIA_SIMPLES_DO_PROJETO.md     # Explicação simples passo a passo para a equipe
│   ├── ARQUITETURA.md                 # Diagrama de arquitetura (Mermaid + PNG)
│   ├── arquitetura_solucao.png        # Representação visual da arquitetura
│   ├── MODEL_CARD.md                  # Model Card formal (Modelos 1 e 2 v6)
│   ├── eldorado_dados_base.md
│   ├── checklist_prefeituras.md
│   ├── apresentacao.md                # Estrutura dos 10 slides (7 min)
│   ├── roteiro_apresentacao.md        # Roteiro cronometrado + roteiro vídeo + FAQ
│   ├── relatorio_dados_e_metodologia.md  # Documentação completa dos dados e MLflow
│   ├── artefatos/                     # Documentação CBL atualizada
│   └── mentoria/
├── COMO_CONTRIBUIR.md
├── requirements.txt
└── README.md
```

## Como reproduzir

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/etl.py
python src/train_demanda_cidade.py
python src/preparar_modelo2.py
python src/train.py
python src/relatorio_validacao.py
python src/gerar_graficos.py
python src/ficha_tecnica.py
python src/gerar_figuras_ficha.py
streamlit run app.py
```

Alternativa para o Bloco B: `python src/executar_pipeline.py` roda treino, relatório e gráficos em sequência.

---

## Mapa dos Entregáveis Técnicos (RIA | Challenge 01)

| Item solicitado | Localização no repositório |
|---|---|
| **README.md** | [`README.md`](README.md) (contextualização, tecnologias e reprodução) |
| **Notebook de EDA** | [`notebooks/01_eda_datacenters_agua.ipynb`](notebooks/01_eda_datacenters_agua.ipynb) |
| **Documentação dos dados** | [`docs/relatorio_dados_e_metodologia.md`](docs/relatorio_dados_e_metodologia.md), [`docs/eldorado_dados_base.md`](docs/eldorado_dados_base.md), [`reports/data_profile.md`](reports/data_profile.md), [`reports/data_profile_dc.md`](reports/data_profile_dc.md) |
| **Pipeline de Machine Learning** | [`src/etl.py`](src/etl.py), [`src/train_demanda_cidade.py`](src/train_demanda_cidade.py), [`src/preparar_modelo2.py`](src/preparar_modelo2.py), [`src/train.py`](src/train.py), [`src/ficha_tecnica.py`](src/ficha_tecnica.py) |
| **Registro de experimentos** | [`reports/registro_experimentos.md`](reports/registro_experimentos.md) + CSVs/JSONs versionados + exportador opcional [`src/registrar_mlflow.py`](src/registrar_mlflow.py) |
| **Model Card** | [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) |
| **Diagrama de arquitetura** | [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) e [`docs/arquitetura_solucao.png`](docs/arquitetura_solucao.png) |
| **Protótipo funcional** | [`app.py`](app.py) (`streamlit run app.py`) + [`docs/checklist_prefeituras.md`](docs/checklist_prefeituras.md) |
| **Apresentação Final (7 min) + Roteiro** | [`reports/apresentacao_final_challenge1.pptx`](reports/apresentacao_final_challenge1.pptx), [`docs/apresentacao.md`](docs/apresentacao.md) e [`docs/roteiro_apresentacao.md`](docs/roteiro_apresentacao.md) |
| **Documentação CBL** | `docs/artefatos/` |
