# Data Centers e Água — Challenge 1 (Residência em IA · Instituto Eldorado)

> **Pergunta essencial:** *"Dada uma cidade qualquer, ela tem capacidade hídrica para suportar um data center do tamanho e do tipo de resfriamento previstos, sem comprometer o próprio abastecimento?"*

**Equipe:** Alan, Antonio, Charles, Gabriel e Marla · **Entrega:** 18/12/2026  
**Como contribuir (guia rápido para a equipe):** [COMO_CONTRIBUIR.md](COMO_CONTRIBUIR.md) · **Tarefas:** [GitHub Issues](https://github.com/GabiZaluski/challenge1-datacenters-agua/issues)

---

## O que o projeto entrega

Uma **metodologia e um modelo reutilizáveis** que, para qualquer cidade, respondem em faixas (cenários) a três perguntas:

1. **Quanta água** um data center consome, mês a mês, dado o clima local, a capacidade (MW) e o tipo de resfriamento?
2. **Quanto isso pesa** na demanda da cidade e na capacidade do sistema de abastecimento, principalmente nos meses críticos (verão)?
3. **Quantos MW cabem** na cidade para cada tecnologia de resfriamento antes de a folga do sistema se esgotar?

O produto final é a **Ficha Técnica da Cidade**: uma tabela de cenários que um licenciador ou uma prefeitura preenche com os dados locais (clima, população, capacidade do sistema) e lê o resultado.

> **Eldorado do Sul (RS)** e a Scala AI City são o **primeiro caso de aplicação** do modelo, não o seu limite. Nenhuma etapa do pipeline é específica de uma cidade.

---

## Como o modelo funciona

O sistema separa dois blocos, que se combinam na Ficha Técnica:

| Bloco | Pergunta | Entradas | Saída |
|---|---|---|---|
| **A. Demanda da cidade** | Quanto a cidade consome sem o data center? | População, clima mensal | Demanda mensal base (m³/dia) com margem para o pico |
| **B. Perfil do data center** | Como o consumo do data center varia no ano? | Clima mensal, tipo de resfriamento, MW | **Fator sazonal** (água do mês ÷ média anual da instalação) e litros por kWh (WUE) |
| **C. Capacidade e folga** | Cabe? | Capacidade do sistema de abastecimento | MW máximo por cenário de resfriamento |

A fórmula física de ordem de grandeza do bloco B é:

```text
Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 h
```

*(Nota de unidade: `1 MW × 24 h = 24.000 kWh`; multiplicando por `1 L/kWh`, resultam `24.000 L = 24 m³/dia` — os fatores `1.000` de `MW → kW` e `L → m³` se cancelam.)*

O modelo de ML aprende **a forma sazonal** (como o consumo sobe com o calor); o WUE de projeto e a capacidade em MW entram como premissas declaradas. A folga é então:

```text
Folga = Capacidade do sistema − (Demanda da cidade + Demanda_DC)
```

---

## O que já está pronto neste repositório

### Etapa 1 — ETL e refinamento (`src/etl.py`)

Pipeline reprodutível que integra **3 fontes públicas oficiais**:

1. **Água municipal mensal (1995–2025) — OWRD (Oregon Water Resources Department):** 8 cidades limpas do Oregon (sem data centers de hiperescala) + **The Dalles** (planilha auditada `v4`), mantida separada para validação externa.
2. **Clima mensal — NOAA NCEI GSOM:** temperatura média, máxima e mínima (°C), precipitação (mm) e dias quentes acima de 32,2 °C, com estação reserva apenas da mesma bacia climática.
3. **População oficial (1994–2025) — US Census Bureau (PEP):** interpolada mensalmente.

| Métrica | Valor | Observação |
|---|---:|---|
| Linhas limpas para treino da demanda urbana | 2.456 | 8 cidades limpas do Oregon, sem nulos em água, clima e população |
| Linhas de validação externa (The Dalles, WY 1997–2025) | 348 | Separadas do treino |
| Linhas barradas para auditoria | 520 | Erros de unidade, anos zerados, mudança de estação e lacunas climáticas |
| Benchmarks de WUE | 35 | Aba `WUE` da planilha das 3 empresas, sem imputação |

O detalhamento por cidade está em `reports/data_profile.md`.

### Bloco A — Modelo 1: demanda urbana de água (`src/train_demanda_cidade.py`)

- **Dados:** `2.456` meses limpos de 8 cidades do Oregon (`data/processed/panel_cidades.csv`), mantendo The Dalles totalmente fora do treino.
- **Modelo principal:** `Pipeline(StandardScaler(), RidgeCV(alpha=7.943))` sobre `log(demanda_m3_dia)` com correção de Duan (`1.0445`).
- **Resultados principais:**
  - **Leave-One-City-Out (cidade nunca vista):** `RidgeCV` atinge MAE `2.845,9 m³/dia` (`0,75 MGD`), MAPE `33,3%` e ganho de **`+22,9%`** sobre o baseline per capita no ano todo (**`+29,8%`** no verão crítico jun–set), superando o `RandomForest` (`3.446,4 m³/dia`), que memoriza cidades conhecidas no holdout temporal mas generaliza pior fora delas.
  - **Validação externa em The Dalles:** no verão crítico (`jun–set`), MAPE `30,0%` (`pre_google`) e `29,8%` (`com_google_subtraido`). No inverno (`dez–fev`), o erro sobe por causa da recarga artificial de aquífero (ASR).
  - **Margem conservadora P90 (para a Ficha Técnica):** fator calibrado em `LOCO` (`×1,720` no ano todo; `×1,815` no verão crítico) entrega cobertura empírica de **`91,2%` a `100,0%`** em The Dalles no verão.
- **Artefatos:** `reports/modelo1_ridge_demanda_cidade.joblib` e relatório completo em [reports/relatorio_modelo1_cidades.md](reports/relatorio_modelo1_cidades.md).

### Bloco B — Modelo 2: fator sazonal do data center (`src/preparar_modelo2.py` + `src/train.py`, v6)

- **Dados harmonizados:** `data/processed/panel_datacenters_sazonal.csv` (clima Open-Meteo padronizado para todos os grupos: `1.723` linhas usáveis — `1.507` Virgínia, `156` The Dalles e `60` **Loudoun** separadas exclusivamente para validação externa; `19` linhas de reforma de `columbia_rd` em 2025/2026 barradas, zero no treino).
- **Alvo:** fator sazonal = água/dia do mês ÷ média anual da própria instalação (`1,0` = média anual).
- **Variáveis (sem `wue_evaporative`, eliminando circularidade):** `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos` (e versão puramente climática `FEATS_CLIMA` sem calendário do Hemisfério Norte para transferência ao Hemisfério Sul).
- **Validação sem vazamento:** divisão temporal, `GroupKFold` por `site_id`, transferência entre climas, **validação externa em Loudoun (60 meses)** e avaliação segmentada por **`regime_site`** (`continuo_moderado`, `plano`, `verao_liga_desliga`).

Principais resultados da v6:

| Experimento | Melhor modelo | MAE | Ganho vs média do mês | Ganho vs constante 1 |
|---|---|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` / `regressao_linear` | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` *(GroupKFold)* | `random_forest` | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` *(GroupKFold)* | `ridge_cv` | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` *(mesmo regime)* | `ridge_cv` | `0,0849` | `+39,9%` | `+68,3%` |
| `virginia_continuo_para_loudoun` *(externa)* | `random_forest` *(RidgeCV: `0,2821`)* | `0,2726` | `+11,0%` | `+37,6%` |
| `combinado_continuo_para_loudoun` *(externa)* | `random_forest` *(RidgeCV: `0,2754`)* | `0,2682` | `+0,4%` | `+38,6%` |
| `virginia_regime_verao_liga_desliga` *(especialista)* | `random_forest` | `0,2529` | `+28,0%` | `+75,3%` |
| `combinado_regime_continuo_moderado` *(especialista)* | `ridge_cv` | `0,2470` | `+4,1%` | `+33,0%` |

- **Achados principais da v6:**
  - Em importância, `hot_days` (`42,7%`), `temperature_mean` (`33,0%`) e `temperature_max` (`19,0%`) dominam; `mes_sin`/`mes_cos` pesam juntos apenas `0,4%` — confirmando que a variação acompanha o calor, não o calendário fixo. **A leitura é de associação, não de causa.**
  - **Heterogeneidade de regimes:** misturar os 3 regimes da Virgínia derruba a transferência para locais contínuos (em Loudoun, erro de `0,488–0,515`, pior que constante `1,0`). Separar por `regime_site` reduz o erro pela metade em Loudoun (`0,268–0,282`), reduz **5×** em The Dalles (`0,0849`) e gera ganho de `+28,0%` em `verao_liga_desliga`.
- **Artefatos:** `reports/modelo2_fator_sazonal_v6.joblib`, `reports/fator_sazonal_parametros_v6.json` e relatório completo em [reports/relatorio_validacao_v6.md](reports/relatorio_validacao_v6.md).

### Ficha Técnica — resultados atuais (`src/ficha_tecnica.py`)

A Ficha Técnica combina os blocos A e B e gera três arquivos em `reports/`:

- `ficha_the_dalles.csv`: 12 meses × 6 cenários de WUE.
- `ficha_eldorado.csv`: 4 cargas × 6 WUE × 2 fatores sazonais.
- `ficha_tecnica_resumo.md`: síntese para leitura rápida.

**The Dalles (validação):** capacidade considerada de `9,9 MGD` = `37.475,6 m³/dia`; demanda urbana pela captação mensal observada (média e P90); fator sazonal P90 da curva `the_dalles_continuo` (v6).

| Indicador | Valor |
|---|---:|
| Limite com WUE `1,80 L/kWh` no mês crítico (junho) | **`141,8 MW`** |
| Limite com WUE `1,80 L/kWh` no melhor mês (março) | **`694,8 MW`** |

**Eldorado do Sul (cenários físicos):** demanda urbana de referência de `6.886 m³/dia`; SIGUA com `31.968 m³/dia` de projeto e `45.360 m³/dia` em operação (`141,9%` do projeto); Lago Guaíba com `25.274.592 m³/dia` outorgáveis.

| Cenário | Demanda do data center | Comparação |
|---|---:|---:|
| `1.800 MW`, WUE `0,05 L/kWh` | `2.160 m³/dia` | `31,4%` do consumo urbano |
| `1.800 MW`, WUE `1,80 L/kWh` | `77.760 m³/dia` | `1.129,2%` do consumo urbano; `171,4%` do SIGUA atual |

**Como rodar:**

```bash
python src/ficha_tecnica.py
```

**Limitação:** em The Dalles, cada mês tem poucas observações, então o P90 fica próximo do máximo observado. O resultado é conservador, mas sensível a poucos pontos. Em Eldorado, os números são cenários físicos, não previsão mensal de ML.

---

## Limitações declaradas

- **Um caso medido principal.** The Dalles tem hidrômetros públicos; os demais locais têm água medida, mas energia e MW estimados.
- **Energia, MW e tipo de resfriamento não constam nas bases da Virgínia.** A classificação `regime_site` descreve o padrão observado na água, não a tecnologia confirmada em contrato; o tipo de resfriamento entra sempre como premissa de cenário (fechado, híbrido, evaporativo).
- **Datas de faturamento.** Na base da Virgínia, a data registrada pode não ser a do consumo.
- **Capacidade do sistema de abastecimento é externa ao modelo de ML.** Depende de documentos locais e precisa ser informada para cada cidade.
- **Transferência entre climas e entre países.** O consumo per capita do Oregon (`405` a `1.117 L/hab/dia`) é muito maior que o brasileiro (`180,7 L/hab/dia` em Eldorado do Sul, SINISA 2024). O modelo transfere **a forma sazonal e a sensibilidade ao clima, não o nível**; níveis locais devem ser substituídos pelos dados da cidade analisada.
- **Amostra e autocorrelação.** Observações mensais da mesma instalação não são independentes; as métricas centrais usam `GroupKFold` por `site_id` e validação externa em Loudoun.

---

## Como aplicar a uma nova cidade

| Passo | O que informar | Fonte típica |
|---|---|---|
| 1 | Clima mensal da cidade | Estação meteorológica oficial (NOAA, INMET etc.) |
| 2 | População e demanda urbana mensal (ou per capita local) | Censo, companhia de saneamento, SNIS/SINISA |
| 3 | Capacidade do sistema de abastecimento e outorgas | Companhia de saneamento, órgão gestor de recursos hídricos |
| 4 | MW do data center e tecnologia de resfriamento (cenários) | Licenciamento, anúncios do projeto, benchmarks de WUE |
| 5 | Ler a Ficha Técnica | MW máximo por cenário e meses críticos |

### Caso de aplicação: Eldorado do Sul (RS)

Dossiê completo auditado em [docs/eldorado_dados_base.md](docs/eldorado_dados_base.md) e série em `data/raw/eldorado_snis_agua.csv` (IBGE 2026: `41.013 hab`; SINISA 2024: `180,7 L/hab/dia`, demanda urbana implícita de `6.886 m³/dia`; clima mensal INMET A801 já consolidado).

- **Insight central de engenharia (Manancial ≠ ETA):** no **manancial (Lago Guaíba)** há ampla vazão outorgável livre (`292,53 m³/s` = `25,27 milhões m³/dia`, apenas `13%` comprometida). O gargalo crítico está na **rede pública de abastecimento (SIGUA — integrado com Guaíba)**, que já opera **acima da capacidade de projeto** (`525 L/s` atuais vs. `370 L/s` de projeto, `141,9%` — folga nominal zero) e dispõe de apenas `1.860 m³` de reservação local (~6,5 h de consumo).
- **Aplicação em cenários físicos (sem previsão de ML mensal):** como não há série mensal pública nem definição contratual da tecnologia da Scala AI City (`54 MW` fase 1 → `1,8 GW` autorizados → `4,75–5 GW` solicitados), a Ficha Técnica compara cenários de WUE (`0,02` a `1,80 L/kWh`) sobre os dois limites (SIGUA vs. Lago Guaíba).

---

## Estrutura do Repositório

```text
challenge1-datacenters-agua/
├── src/
│   ├── etl.py                     # Etapa 1: OWRD + NOAA + US Census + The Dalles + WUE
│   ├── train_demanda_cidade.py    # Bloco A (Modelo 1): demanda urbana (RidgeCV + P90)
│   ├── preparar_modelo2.py        # Prepara painel harmonizado do Modelo 2 (Open-Meteo, flags, regimes)
│   ├── train.py                   # Bloco B (Modelo 2, v6): fator sazonal, Loudoun externa e regime_site
│   ├── relatorio_validacao.py     # Gera reports/relatorio_validacao_v6.md
│   ├── gerar_graficos.py          # Gera figuras da v6 em reports/figuras/
│   ├── executar_pipeline.py       # Roda train.py -> relatorio_validacao.py -> gerar_graficos.py
│   └── coleta/                    # Scripts de coleta (clima IEM, água da Virgínia)
├── data/
│   ├── raw/                       # Dados brutos (D4, clima_openmeteo/, eldorado_snis_agua.csv)
│   └── processed/                 # Painéis limpos (panel_cidades.csv, panel_datacenters_sazonal.csv, WUE)
├── reports/
│   ├── data_profile.md            # Qualidade e reconciliação do ETL (cidades)
│   ├── data_profile_dc.md         # Qualidade do painel do Modelo 2 (data centers)
│   ├── relatorio_modelo1_cidades.md
│   ├── relatorio_validacao_v6.md
│   ├── modelo1_ridge_demanda_cidade.joblib
│   ├── modelo2_fator_sazonal_v6.joblib
│   ├── fator_sazonal_parametros_v6.json
│   └── figuras/
├── docs/
│   ├── eldorado_dados_base.md     # Dossiê oficial auditado de Eldorado do Sul (IBGE, SINISA, PRAE Corsan)
│   └── mentoria/                  # Contexto e decisões da mentoria
├── COMO_CONTRIBUIR.md             # Guia rápido da equipe (GitHub Issues + IA + PR)
├── requirements.txt
└── README.md
```

## Como reproduzir

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/etl.py                   # Etapa 1 (usa cache em data/raw/cache_*)
python src/train_demanda_cidade.py  # Bloco A (Modelo 1): demanda urbana + P90
python src/preparar_modelo2.py      # Monta data/processed/panel_datacenters_sazonal.csv
python src/executar_pipeline.py     # Bloco B (Modelo 2 v6): treino, relatório e gráficos
python src/ficha_tecnica.py         # Ficha Técnica: The Dalles + Eldorado do Sul
```

---

## Próximas etapas (MVP 14/12 · Entrega 18/12)

1. **Ficha Técnica (concluída):** reconciliar a régua de capacidade de The Dalles (`ficha_the_dalles.csv`) e gerar os cenários físicos de Eldorado do Sul (`ficha_eldorado.csv`, SIGUA vs. Lago Guaíba). Resultados em `reports/ficha_tecnica_resumo.md`.
2. **Checklist de 1 página para prefeituras (Issue `#5`):** síntese prática em linguagem simples baseada nas lacunas reais encontradas em The Dalles e Eldorado do Sul.
3. **Higiene final e atualização pós-Ficha Técnica (Issues `#6` e `#7`):** incluir resultados finais da Ficha Técnica no README, limpar artefatos legados (`v4`/`v5`) e atualizar `reports/figuras/README.md`.
4. **Dashboard fino em Streamlit (`app.py` — Issue `#8`, opcional):** apenas se sobrar tempo após a Ficha Técnica, lendo somente CSVs pré-calculados.
5. **Apresentação e ensaio da banca (Issues `#9` e `#10`, 15–18/12):** roteiro de slides, gráficos finais, prints de backup e ensaio geral.
