# Contexto do Projeto — Data Centers e Água (Passagem de Bastão)

> **Gerado em:** 01/12/2026  
> **Objetivo deste arquivo:** servir como memória completa e direta para continuar o projeto em outra máquina (PC de casa) sem perder o diagnóstico, as auditorias das planilhas, o teste do portal OWRD nem o plano de execução.

---

## 1. Visão Geral e Regras do Desafio

- **Projeto:** *Data centers e água* — Challenge 1 · Residência em IA · Instituto Eldorado.
- **Equipe (6 pessoas):** Alan, Ana, Antonio, Charles, Gabriel e Marla.
- **Prazo final:** **18/12/2026** (meta interna: **MVP completo fechado em 14/12/2026**, deixando 15–18/12 para slides e ensaio).
- **Repositório GitHub:** `https://github.com/AnaLLopes/first-challenge` *(mover o histórico do projeto anterior, TokenWise, para `docs/TOKENWISE.md`)*.
- **Restrições obrigatórias:**
  - O componente de aprendizado deve ser **ML tradicional** (sem LLM como modelo do produto; LLMs/agentes podem ser usados como apoio ao desenvolvimento).
  - Fontes públicas com refinamento, auditoria e modelagem da equipe.
  - Meta de volume sinalizada pelo orientador: **≥ 1.000 linhas reais** (e se possível validação externa em outra cidade).

---

## 2. Direção Aprovada na Mentoria (30/11/2026)

- **Pergunta essencial:** *"Qual a capacidade de uma cidade de suportar um ou mais data centers sem comprometer o próprio abastecimento de água?"*
- **Analogia central:** a cidade é o computador e o data center é o jogo → o produto final é a **Ficha Técnica da Cidade** (quantos MW cabem para cada eficiência hídrica `WUE`, mês a mês, destacando os meses críticos).
- **Onde entra o ML e onde entra fórmula (decisão fechada):**
  - **ML:** prevê a **demanda mensal de água da cidade sem o data center**, a partir de clima, população, sazonalidade e tendência.
  - **Fórmula (sem ML):** `Demanda_DC [m³/dia] = WUE [L/kWh] × Carga_TI [MW] × 24`.
  - **Ficha Técnica:**
    - `Folga_mensal = Capacidade_efetiva − Demanda_cidade_ML` (com margem conservadora via P90 dos resíduos).
    - `MW_max(mês, WUE) = max(0, Folga_mensal / (WUE × 24))`
    - O menor `MW_max` do ano (tipicamente julho/agosto) define o gargalo da cidade.
- **Papel de Eldorado do Sul (RS — Scala AI City):**
  - **Exemplo ilustrativo em cenários** (NÃO é previsão validada).
  - Números-âncora: 54 MW → 1,8 GW (autorizado MME) → 5 GW (pedido até 2033); Scala promete WUE zero (circuito fechado); relatório ALRS (mar/2026) estima 0,9 (fechado) a 31 (aberto) piscinas olímpicas/dia.
  - Rodar os **3 cenários** (fechado / híbrido / aberto) sobre os dados básicos de abastecimento local (SNIS/Corsan + clima INMET Porto Alegre).

---

## 3. Auditoria Real das Planilhas Existentes

### A. `dados_projeto_datacenters_agua_v3.xlsx` (The Dalles, Oregon)
1. **`Captacao_estadoOregon` (OWRD):** 444 meses (`1988-10` a `2025-09`), 18 pontos de captação.
   - `WY 1989–1996` são marcados como `SUSPEITO` (~2× o Plano de 2006) e ficam fora → sobram **348 meses** (`1996-10` a `2025-09`).
   - Fórmula oficial já usada em `Serie_anual_cidade` exclui `crow_cr_dam_44917`, `crow_cr_dam_60410`, `columbia_river`, `dog_river_R13105` e `dewater_well_1/5/9` (e inclui `s_fk_mill_cr_R13105`, que substituiu Mill Creek em jan–jun/2007).
2. **Furo 1 — Buraco de observabilidade (2006–2017):**
   - `1996-10` a `2005-12`: **111 meses** limpos (antes do Google).
   - **`2006-01` a `2017-10`: 142 meses (41% da série)** em que o campus Columbia Rd do Google já operava, mas **não existem leituras de hidrômetro do Google** (impossível subtrair o Google).
   - `2017-11` a `2024-09`: **83 meses** limpos com `OWRD − Google`.
   - `WY 2025` (12 meses): marcado como `VERIFICAR` (Mill Creek caiu a ~0 e Dog River dobrou — possível troca de ponto).
   - **Saldo limpo "cidade sem DC" só em The Dalles:** apenas **~194 meses**.
3. **Furo 2 — Distorção de inverno (ASR / recarga de aquífero):**
   - Mesmo excluindo `crow_cr_dam`, o `Resto da cidade` (OWRD − Google) em **janeiro (2018–2024)** varia de **36,6 a 172,6 milhões de galões** (4,7× no mesmo mês de inverno, chegando a passar da média de julho, 156,3 mi gal).
   - Em compensação, os meses de **verão (jun–set)** são consistentes e refletem a demanda de pico real.
4. **Furo 3 — Colunas faltantes na v3:**
   - Clima NOAA só está preenchido para `2017–2026` (`Dataset_v0`, faltando `2024-10`); `1997–2017` ainda está vazio.
   - `populacao`: 100% vazia.
   - `umidade_relativa_media`: 100% vazia (0/315 no `Dataset_v0`, não existe no NOAA GSOM mensal).
   - `capacidade_mw_ti_epoch`: preenchida em apenas **17 de 315 linhas** (todas do campus `river_rd`).
5. **Furo 4 — Régua de capacidade na aba `Cenarios_projecao`:**
   - Aplicar o fator de pico `2,2×` (Plano 2006) sobre a captação anual de 2024 gera `10,08 MGD > 9,9 MGD` (capacidade GSI 2020, pré-poços novos do Google). **Ação necessária:** reconciliar a unidade da ficha técnica (comparar demanda mensal média/pico contra a capacidade coerente) para não gerar folga negativa artificialmente em 2024.
6. **Armadilha VETADA (`Leituras_prefeitura`):**
   - **NÃO** usar as 2.189 leituras dos 34 hidrômetros para tentar bater 1.000 linhas: (a) são medidores do **Google**, não da cidade; (b) 26,5% (580 linhas) são zero e 5 medidores concentram 79,2% do volume; (c) replicar o mesmo clima em 34 hidrômetros do mesmo local é pseudorreplicação.

### B. `dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx`
- Aba `Dataset`: 294 linhas anuais (Google 175, Meta 90, Microsoft 29), mas só **145 têm retirada de água** e **105 têm água + eletricidade juntas** (Google não divulga MWh), com granularidades incompatíveis.
- **Uso correto:** NÃO entra no treino de ML da cidade. Usar apenas a aba **`WUE` (35 linhas)** como referência de parâmetros para os cenários da fórmula do data center:
  - Resfriamento a ar / circuito fechado: `~0,02 L/kWh`
  - Híbrido eficiente: `~0,25 L/kWh`
  - Híbrido moderado: `~0,50 L/kWh`
  - Evaporativo (referência River Rd / The Dalles): `~1,19 L/kWh` (faixa 0,6–2,1)

---

## 4. Solução Validada para ≥ 1.000 Linhas: Painel Multi-Cidade OWRD (Oregon)

Teste prático feito em **01/12/2026** no portal oficial da OWRD:
- **URL base:** `https://apps.wrd.state.or.us/apps/wr/wateruse_report/Default.aspx?ddl_goverment_reporters=<NOME_AGENCIA>&tb_recs_per_page=50`
- **Acesso:** 100% público, **sem login e sem CAPTCHA**, com **750+ agências** no dropdown.
- **Mecanismo de extração:** não há botão "Exportar CSV"; os dados ficam em tabelas HTML por `Report ID` via ASP.NET WebForms (`__doPostBack`). Um script Python simples (com `requests` + `BeautifulSoup`) consegue baixar e parsear automaticamente.
- **Achados nas 3 cidades testadas:**
  - **`CITY OF HOOD RIVER` (EXCELENTE — modelo ideal):** apenas 3 relatórios (o principal `11580 - Central Collection Box` concentra quase tudo), WY 1989–2025 (~350+ meses), **sem data center** e sazonalidade limpa (Jan/Fev ~27–29 mi gal → Jul/Ago ~65–80 mi gal, ~2,6–2,9× no verão).
  - **`CITY OF PENDLETON` (cuidado):** 14 relatórios (rio + 13 poços), sinal de ASR no rio Umatilla (puxa muito no inverno/primavera) e typo em jun/2008 (`1,62 bilhão de galões`).
  - **`CITY OF REDMOND` (evitar/filtrar):** 15 relatórios misturando poços com esgoto (`WW Treatment Storage/Use`).
- **Regras obrigatórias do scraper/ETL OWRD:**
  1. Selecionar **6 a 8 cidades limpas do Oregon** (poucos pontos de captação, sem tratamento de esgoto misturado e com curva agregada verão > inverno — ex.: Hood River + cidades similares de portes variados).
  2. **Normalizar unidades linha a linha:** os relatórios alternam entre `M` (milhões de galões), `K` (milhares de galões) e `G` (galões) entre anos! Converter tudo para `m³/dia` (considerando o número real de dias de cada mês).
  3. Detectar e sinalizar outliers de digitação (ex.: saltos >10× em relação à mediana do mesmo mês).
  4. Cruzar cada cidade com:
     - **NOAA GSOM mensal** (estação mais próxima: `temp_max_media_c`, `precipitacao_mm`, `dias_max_32c`).
     - **US Census (Population Estimates Program):** 1 único arquivo CSV oficial com população anual de todas as cidades do Oregon (interpolar mensalmente).
- **Meta de volume:** 6–8 cidades × ~20–25 anos × 12 meses = **1.440 a 2.400 linhas reais e limpas** (+ The Dalles separado para validação externa e ficha técnica).

---

## 5. Desenho Técnico Enxuto (Arquitetura e Cortes do Dia 1)

### Cortes Definitivos (NÃO FAZER para garantir entrega em 14 dias)
- ❌ Umidade horária do NOAA e evapotranspiração (citar apenas em Limitações).
- ❌ PCA, VIF formal e SHAP (substituir por coeficientes padronizados + estudo de ablação).
- ❌ Painel por medidor do Google (`Leituras_prefeitura`).
- ❌ Busca por Council Bluffs (Iowa) e caça longa por WMCP/Water Master Plan 2025 (usar premissas oficiais 2020/2024 já levantadas).
- ❌ Validação contrafactual sobre `WY 2025` (ano marcado como `VERIFICAR`).
- ❌ Investigação profunda de licenciamento FEPAM/DRH em Eldorado do Sul (usar apenas SNIS/Corsan + INMET + 3 cenários fechados/híbrido/aberto).

### Modelagem de ML (simples, rápida e defensável)
- **Alvo:** `log(demanda_m3_dia)` (ou `litros_per_capita_dia`).
- **Features (6–7):** `temp_max_media_c`, `precipitacao_mm`, `dias_max_32c`, `log(populacao)`, `mes_sin`, `mes_cos`, `ano_centrado`.
- **3 modelos comparados:**
  1. **Baseline (sem ML):** média histórica do mesmo mês (por cidade).
  2. **Principal:** `Pipeline(StandardScaler(), RidgeCV())` — estável com colinearidade, extrapola cenários futuros, coeficientes interpretáveis.
  3. **Comparação não linear:** `HistGradientBoostingRegressor` ou `RandomForestRegressor` (raso, `max_depth=5`).
- **Validação sem vazamento:**
  - Temporal: `TimeSeriesSplit` + **holdout final intocado (últimos 12–24 meses, até set/2024)**.
  - Espacial (externa): **Leave-One-City-Out**, testando o modelo treinado nas outras cidades em **The Dalles** (pré-Google 1997–2005 e `OWRD − Google` 2018–2024).
  - Reportar **MAE (m³/dia e MGD)**, **MAPE (%)**, **R²** e **ganho sobre baseline** (separando ano todo vs. meses críticos de verão jun–set).
- **Explicabilidade:** tabela de **coeficientes padronizados** + **estudo de ablação** (removendo 1 bloco de features por vez).

### Pipeline em 4 Arquivos
1. `src/etl.py` → coleta OWRD + NOAA + Census, limpeza, conversão de unidades, `data/processed/panel_cidades.csv`, `data/processed/wue_benchmarks.csv` e relatório automático de qualidade (`reports/data_profile.md`).
2. `src/train.py` → treino, validação temporal + espacial, ablação, salvamento do modelo e métricas (`reports/metrics.json`, gráficos de resíduos e ablação).
3. `src/ficha_tecnica.py` → calcula folga mensal, P90 de incerteza, `MW_max` por WUE e mês crítico para **The Dalles** e para os **3 cenários de Eldorado do Sul** (`reports/ficha_the_dalles.csv`, `reports/ficha_eldorado.csv`).
4. `app.py` → dashboard **Streamlit fino (2 abas: The Dalles + Eldorado)** lendo apenas os CSVs pré-calculados.

---

## 6. Cronograma Enxuto (01/12 a 18/12)

- **Semana 1 (01/12 – 07/12):**
  - *Dias 1–2 (01–02/12):* Entregáveis de gestão (Essential Question final, matriz de viabilidade 1–5, WBS) + reconciliar regra de capacidade de The Dalles + listar 6–8 cidades limpas na OWRD.
  - *Dias 3–4 (03–04/12):* Finalizar `src/etl.py` + `wue_benchmarks.csv` + dados base de Eldorado (SNIS/INMET). **04/12 = DATA FREEZE** (nenhuma fonte nova depois daqui).
  - *Dias 5–7 (05–07/12):* Finalizar `src/train.py` (Baseline + Ridge + árvore + validação + ablação + auditoria de resíduos verão vs. inverno).
- **Semana 2 (08/12 – 14/12):**
  - *Dias 8–9 (08–09/12):* Finalizar `src/ficha_tecnica.py` e validação histórica em The Dalles. **09/12 = MODEL FREEZE**.
  - *Dias 10–11 (10–11/12):* Rodar cenários de Eldorado do Sul (Degrau 6) + escrever checklist de 1 página para prefeituras (Degrau 7).
  - *Dias 12–14 (12–14/12):* Montar `app.py` (Streamlit), limpar README/repo e fechar **MVP completo em 14/12**.
- **Buffer final (15/12 – 18/12):** Slides, prints de backup da demo e ensaio das perguntas da banca.

---

## 7. Prompt Pronto para Continuar em Casa (com `/goal`)

Ao abrir o Antigravity no PC de casa com o repositório aberto como Workspace e as duas planilhas em `data/raw/`, use:

```text
/goal Leia @CONTEXTO_PROJETO.md e os arquivos em data/raw/.
Execute a Etapa 1 (ETL):
1. Explore o portal OWRD (https://apps.wrd.state.or.us/apps/wr/wateruse_report/) e selecione de 6 a 8 cidades limpas do Oregon (como CITY OF HOOD RIVER: poucos pontos de captação, sem esgoto misturado e com sazonalidade limpa verão > inverno).
2. Escreva e rode src/etl.py para baixar e consolidar os dados mensais dessas cidades + The Dalles, normalizando unidades (M/K/G -> m³/dia), sinalizando outliers e cruzando com clima mensal (NOAA GSOM) e população anual (US Census).
3. Gere data/processed/panel_cidades.csv (meta >= 1.200 linhas limpas), data/processed/wue_benchmarks.csv (a partir da aba WUE da planilha das 3 empresas) e um relatório automático reports/data_profile.md com contagem de linhas, nulos, sazonalidade por cidade e alertas de qualidade.
```
