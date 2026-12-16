# Relatório Técnico Detalhado — Dados, Metodologia e Rastreabilidade (MLflow)

> **Projeto:** Data Centers e Água — Challenge 1 (Residência em IA · Instituto Eldorado)  
> **Finalidade:** documentar de forma transparente e auditável **tudo o que foi feito com os dados** (coleta, limpeza, exclusões, transformações, feature engineering, validação), responder explicitamente **se houve criação de dados sintéticos ou se todos os dados são reais**, e explicar **se o MLflow foi utilizado e por quê**.

---

## 1. Resposta Direta às Duas Perguntas-Chave

### 1.1 Teve algum dado criado (sintético) ou todos os dados são reais?
**Todos os dados usados para treinar e validar os modelos de Machine Learning são 100% reais e provenientes de fontes públicas oficiais.** **Nenhum dado sintético, simulado ou artificial foi gerado** para treinar, balancear ou inflar os conjuntos de dados.

Para total transparência, é fundamental separar três categorias que existem no repositório:

| Categoria | O que entra aqui | É dado sintético? |
|---|---|---|
| **1. Dados Públicos Reais (Medidos / Oficiais)** | Captação mensal OWRD (8 cidades do Oregon + The Dalles), clima mensal NOAA GSOM e Open-Meteo, população US Census Bureau (PEP), hidrômetros públicos do Google em The Dalles, faturas mensais de data centers na Virgínia (Prince William) e em Loudoun Water, 35 benchmarks publicados de WUE, e dados oficiais de Eldorado do Sul (IBGE SIDRA, SINISA 2024, PRAE Corsan abr/2025, SEMA 2022). | **Não — 100% real.** |
| **2. Transformações e Derivações de ETL (Padrão Estatístico)** | Conversão de unidades (`1 MG = 3.785,411784 m³`), divisão pelos dias reais do mês (`calendar.monthrange`), interpolação linear mensal da população anual oficial do US Census Bureau, fallback climático NOAA na mesma bacia (0% a 30,8% conforme cidade), criação de `fator_sazonal`, `log_populacao`, `mes_sin/mes_cos`, `temp_mean_sq`, e consumo urbano implícito de Eldorado (`38.107 hab × 180,7 L/hab/dia = 6.885,9 m³/dia`). | **Não — transformação matemática/estatística determinística sobre dados reais.** |
| **3. Cenários Físicos Paramétricos (Bloco C — Ficha Técnica)** | Cálculo de ordem de grandeza `Demanda_DC = WUE × MW × 24 × fator_sazonal` aplicado sobre faixas de MW (`54`, `1.800`, `4.750`, `5.000 MW`) e WUE (`0,02` a `1,80 L/kWh`) em **Eldorado do Sul** e no cálculo de `MW_max` em **The Dalles**. | **Não é dado sintético de treino — é simulação física paramétrica** (premissa de engenharia declarada), sempre rotulada explicitamente como `CENARIO FISICO (sem ML mensal validado)` em Eldorado. |

> **Regra de ouro seguida no projeto:** onde não havia dado real (ex.: 142 meses sem hidrômetro do Google em The Dalles entre `2006-01` e `2017-10`, ou falta de série mensal pública em Eldorado do Sul), **não imputamos nem inventamos valores** — deixamos `NaN` ou mudamos explicitamente para análise de cenários físicos.

---

### 1.2 Utilizamos MLflow no projeto? Por quê?
**Não — o MLflow não foi utilizado neste projeto** (não há importação de `mlflow` em nenhum script de `src/` nem dependência no `requirements.txt`).

#### Por que tomamos essa decisão técnica?
1. **Porte e leveza dos modelos:** o projeto trabalha com modelos tabulares leves em `scikit-learn` (`RidgeCV`, `LinearRegression`, `RandomForestRegressor`) sobre `1.723` a `2.456` linhas. Todo o pipeline de treino e validação roda em **poucos segundos em CPU local**, sem necessidade de orquestrar dezenas de experimentos longos em GPU ou clusters distribuídos.
2. **Rastreabilidade 100% versionada via Git + artefatos auditáveis em disco:** em vez de depender de um servidor de tracking externo (que dificultaria a reprodução offline pela banca ou por gestores públicos), estruturamos o próprio repositório como registro imutável de experimentos:
   - **Histórico de versões auditável no Git (`v4` → `v5` → `v6`):** cada evolução tem commit, PR e arquivos versionados.
   - **Métricas em CSV:** `reports/modelo1_metricas.csv`, `reports/modelo1_ablacao.csv`, `reports/modelo1_loco_por_cidade.csv`, `reports/metricas_validacao_v6.csv`, `reports/metricas_por_regime_v6.csv`, `reports/importancia_variaveis_v6.csv`.
   - **Parâmetros e auditorias em JSON:** `reports/modelo1_resumo.json`, `reports/auditoria_modelo2_v6.json`, `reports/fator_sazonal_parametros_v6.json`.
   - **Modelos serializados:** `reports/modelo1_ridge_demanda_cidade.joblib` e `reports/modelo2_fator_sazonal_v6.joblib` (incluindo pipeline, features, `smearing_duan`, `p90_fatores` e metadados).
   - **Relatórios gerados automaticamente por código:** `reports/data_profile.md`, `reports/data_profile_dc.md`, `reports/relatorio_modelo1_cidades.md` e `reports/relatorio_validacao_v6.md`.
3. **Reprodutibilidade imediata e zero fricção:** qualquer pessoa clona o repositório, instala apenas `7` pacotes leves do `requirements.txt` e reproduz 100% dos números e figuras offline.

#### Qual o impacto na rastreabilidade e quando faria sentido adotar MLflow?
- **Impacto no escopo atual:** **nenhuma perda de rastreabilidade** — todos os hiperparâmetros, splits, métricas, coeficientes, resíduos e artefatos estão versionados no GitHub com correspondência exata com o código que os gerou.
- **Quando adotar MLflow (evolução para produção):** se o sistema evoluir para um serviço contínuo recebendo séries mensais de dezenas/centenas de municípios, com retreinamento automatizado (CI/CD de ML), busca ampla de hiperparâmetros, *Model Registry* (Staging/Production) e monitoramento de *data drift*, o MLflow passa a ser a ferramenta recomendada.

---

## 2. Inventário Completo das Fontes de Dados Reais

| Bloco | Fonte Pública | Granularidade / Período | Arquivos no Repositório |
|---|---|---|---|
| **Bloco A (Demanda Urbana)** | **OWRD** (Oregon Water Resources Department) | Mensal · WY 1995–2025 (8 cidades limpas + The Dalles) | `data/raw/owrd_bruto_todas_cidades.csv`, `data/raw/the_dalles_captacao_mensal.csv` |
| **Bloco A (Clima)** | **NOAA NCEI GSOM** (Global Summary of the Month) | Mensal · 1994–2025 (estação primária + fallback mesma bacia) | `data/raw/cache_noaa/` |
| **Bloco A (População)** | **US Census Bureau (PEP)** | Anual 1994–2025 (interpolada mensalmente) | `data/raw/cache_census/` |
| **Bloco A/B (The Dalles)** | **Hidrômetros públicos Google / Cidade de The Dalles** | Mensal · 2017-11 a 2025-09 (planilha auditada v4) | `data/raw/dados_projeto_datacenters_agua_v4_correcoes.xlsx` |
| **Bloco B (Data Centers Virgínia)** | **Registros públicos de água (Prince William County, VA)** | Mensal · 68 instalações (`2.109` linhas brutas) | `data/raw/virginia/`, `data/raw/D4_enriquecido_clima_eficiencia_v2.xlsx` |
| **Bloco B (Validação Externa DC)** | **Loudoun Water (Ashburn, VA)** | Mensal · 2019–2023 (`60` meses agregados) | `data/processed/loudoun_ashburn_agua_clima_mensal.xlsx` |
| **Bloco B (Clima Padronizado)** | **Open-Meteo** (reanalisado com mesma agregação da D4) | Mensal · todos os grupos (Virgínia, The Dalles, Loudoun) | `data/raw/clima_openmeteo/` |
| **Bloco B/C (Benchmarks WUE)** | **Relatórios públicos corporativos** (AWS, Digital Realty, Equinix, EC, Google, Meta, Microsoft) | 35 registros (`0,020` a `2,850 L/kWh`, mediana `0,180`) | `data/processed/wue_benchmarks.csv` |
| **Bloco C (Eldorado do Sul)** | **IBGE SIDRA** (`4306767`), **SNIS/SINISA 2024** (IAS), **Corsan PRAE** (abr/2025), **SEMA 2022**, **INMET A801** | Anual / institucional + climatologia mensal | `docs/eldorado_dados_base.md`, `data/raw/eldorado_snis_agua.csv` |

---

## 3. Pipeline de ETL, Limpeza e Auditoria — Passo a Passo

### 3.1 Etapa 1 — Painel Municipal do Oregon (`src/etl.py`)
1. **Normalização de unidades linha a linha:** antes de somar pontos de captação de cada cidade, todos os códigos OWRD (`M`, `K`, `G`, `A`/`AF`, `C`/`CF`, `CCF`, `MCF`) foram convertidos para Milhões de Galões (`MG`) e depois para `m³/dia` usando `1 MG = 3.785,411784 m³` dividido pelos **dias exatos de cada mês** (`calendar.monthrange`).
2. **Detecção e separação de anomalias (`520` meses barrados):** meses com valor zero/nulo, anos *flat* ou incompletos, anomalias anuais de unidade (ex.: código `A` rotulado erroneamente em Dallas WY 2004/2006), outliers `> 10×` ou `> 3,5×`, ou clima faltante foram marcados com `linha_limpa_treino = False` e preservados integralmente em `data/processed/panel_cidades_auditoria_excluidas.csv`.
3. **Separação estrita de The Dalles (`348` meses, WY 1997–2025):**
   - Mantida **100% fora do treino** (`uso_no_modelo != 'treino_cidade_limpa'`).
   - Dividida em 4 períodos auditados: `pre_google` (`111` meses), `google_sem_hidrometro` (`142` meses com `NaN`, sem imputação), `com_google_subtraido` (`83` meses = `OWRD − Hidrômetros Google`) e `wy2025_verificar` (`12` meses marcados por anomalia Mill Creek/Dog River, fora da métrica principal).
   - Reconciliação ano a ano (WY 2018–2025) contra a planilha auditada v4 com **`Δ Máx Abs = 0,0000 MG`**.
4. **Saída limpa:** `data/processed/panel_cidades.csv` com **`2.456` meses limpos** de 8 cidades (Hood River, Grants Pass, Roseburg, Ashland, Dallas, Cottage Grove, Baker City e Burns), **zero nulos** em água, clima e população.

### 3.2 Etapa 2 — Painel Harmonizado de Data Centers (`src/preparar_modelo2.py`)
1. **Padronização climática (Open-Meteo):** substituiu fontes heterogêneas (NOAA/IEM vs. D4) por uma definição única (`temperature_mean`, `temperature_max`, `temperature_min`, `precipitation_sum`, `hot_days` = dias com `Tmax ≥ 30 °C`). Validada contra a D4 com `dif_max_abs <= 0,047 °C` e `0,0` em chuva e `hot_days`.
2. **Construção do alvo `fator_sazonal`:**
   ```text
   fator_sazonal = consumo_diario_do_mes ÷ media_anual_da_mesma_instalacao
   ```
   Remove o efeito de escala (já que MW não é informado na Virgínia) e mede apenas a **forma sazonal** (`1,0` = média anual).
3. **Exclusões auditadas (marcadas, nunca apagadas):** de `2.484` linhas brutas, `1.723` são usáveis (`1.507` Virgínia + `156` The Dalles para treino/CV; `60` Loudoun para validação externa). Foram barradas linhas zeradas, anos incompletos (`< 12` meses), rampas de entrada, intervalos irregulares, saltos de nível (`> 2×` ano a ano) e **`19` linhas de reforma de `columbia_rd` (2025/2026)** — corrigindo o bug `columbiard` → `columbia_rd` na v6.
4. **Remoção de circularidade:** a variável `wue_evaporative` do SiteFootprint foi removida de todas as listas de features por ser função determinística do próprio clima.
5. **Classificação descritiva `regime_site`:** baseada na razão verão/inverno (`jun–ago ÷ dez–fev`):
   - `plano` (`< 1,25×`): 14 locais na Virgínia (`307` linhas).
   - `continuo_moderado` (`1,25×` a `6,0×`): 10 locais na Virgínia (`226` linhas) + 2 campi em The Dalles (`156` linhas) + Loudoun (`60` linhas).
   - `verao_liga_desliga` (`> 6,0×`): 31 locais na Virgínia (`974` linhas, razão mediana `90,03×`).

---

## 4. Feature Engineering, Splits e Validação Sem Vazamento

### 4.1 Modelo 1 — Demanda Urbana (`src/train_demanda_cidade.py`)
- **Alvo:** `log(demanda_cidade_sem_dc_m3_dia)` com correção de **smearing de Duan (`1,0445`)** ao retornar para `m³/dia`.
- **Features (7):** `log_populacao`, `temp_max_media_c`, `dias_acima_32c`, `precipitacao_mm`, `mes_sin`, `mes_cos` e `ano_centrado`.
- **Protocolo de validação em 4 camadas:**
  1. `TimeSeriesSplit(5)` sobre meses únicos anteriores a `2023-10` (impedindo vazamento transversal entre cidades no mesmo mês).
  2. `temporal_holdout` final nos últimos 24 meses (`2023-10` a `2025-09`).
  3. **`Leave-One-City-Out (LOCO)`** — avalia generalização para cidade nunca vista (critério decisivo que elegeu `RidgeCV` com `MAE 2.845,9 m³/dia`, `+22,9%` no ano e `+29,8%` no verão sobre o baseline per capita, contra `3.446,4 m³/dia` do `RandomForest`).
  4. **Validação externa em The Dalles** (`pre_google` e `com_google_subtraido`), onde a margem conservadora **P90** calibrada em `loco` (`×1,720` anual / `×1,815` verão) atingiu cobertura empírica de **`91,2%` a `100,0%`** no verão crítico.

### 4.2 Modelo 2 v6 — Fator Sazonal de Data Centers (`src/train.py`)
- **Conjuntos de features:**
  - *Harmonizado:* `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`.
  - *Puramente climático (transferência ao Hemisfério Sul):* `temperature_mean`, `temp_mean_sq`, `temperature_max`, `hot_days`, `precipitation_sum`.
- **Protocolo de validação sem vazamento:**
  - Divisão temporal na Virgínia (`virginia_temporal`).
  - `GroupKFold` por `site_id` inteiro (`virginia_instalacao_nova` e `dalles_campus_novo`), evitando que meses autocorrelacionados da mesma instalação vazem entre treino e teste.
  - Transferência entre climas (`The Dalles ↔ Virgínia`).
  - **Validação externa pura em Loudoun (`60` meses nunca vistos)**, comprovando que separar o regime `continuo_moderado` reduz o MAE de `0,4883` para **`0,2726`** (`+11,0%` vs. média do mês e `+37,6%` vs. constante 1).

### 4.3 Bloco C — Ficha Técnica (`src/ficha_tecnica.py`)
- **Fórmula física validada:** `Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 × fator_sazonal` (teste de sanidade: `WUE = 1,0`, `MW = 1`, `fator = 1,0` → `24,0 m³/dia`).
- **The Dalles (`reports/ficha_the_dalles.csv`):** 12 meses × 6 WUE (`72` linhas, zero nulos), capacidade reconciliada `9,9 MGD = 37.475,6 m³/dia`, demanda urbana P90 observada e fator sazonal P90 (`the_dalles_continuo` v6) → teto de **`141,8 MW`** em junho e **`694,8 MW`** em março para `WUE 1,80`.
- **Eldorado do Sul (`reports/ficha_eldorado.csv`):** 4 cargas (`54`, `1.800`, `4.750`, `5.000 MW`) × 6 WUE × 2 fatores (`1,00×` e `1,60×`) = `48` linhas, zero nulos, separando explicitamente **rede pública saturada (SIGUA `141,9%` → `0 MW` adicionais)** e **manancial (Lago Guaíba `25,27 milhões m³/dia`)**.

---

## 5. Como Reproduzir Todo o Pipeline (100% Offline)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/etl.py
python src/train_demanda_cidade.py
python src/preparar_modelo2.py
python src/executar_pipeline.py
python src/ficha_tecnica.py
python src/gerar_figuras_ficha.py
streamlit run app.py
```
