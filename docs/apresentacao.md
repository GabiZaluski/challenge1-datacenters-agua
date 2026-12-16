# Apresentação Final (7 minutos) — Data Centers e Água: Capacidade Hídrica ou Gargalo de Infraestrutura?

> **Programa:** RIA | Challenge 01 — Residência em IA · Instituto Eldorado  
> **Equipe:** Alan, Antonio, Charles, Gabriel e Marla  
> **Dinâmica oficial:** **7 minutos** de apresentação + **7 minutos** de discussão/feedback com os mentores (Auditório, 18/12)  
> **Prazo de entrega dos slides:** **Quinta-feira (17/12), até o final da manhã** em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`  
> **Deck editável base:** [`reports/apresentacao_mentores_data_centers_agua.pptx`](../reports/apresentacao_mentores_data_centers_agua.pptx)  
> **Roteiro cronometrado (7 min) + roteiro do vídeo + FAQ (7 min):** [`docs/roteiro_apresentacao.md`](roteiro_apresentacao.md)

---

## Estrutura Oficial (4 Pilares · 8 Slides · 7:00 min exatos)

| Pilar da Banca | Slides | Conteúdo Central | Tempo | Integrante sugerido |
|---|---|---|---:|---|
| **1. Problema e Solução** | Slides 1–2 | Capa, origem do problema (CBL), analogia e como a solução mitiga o risco | **1m10s** | **Marla** |
| **2. Dados, Preparação e EDA** | Slides 3–4 | Coleta 100% real, limpeza/auditoria e principais descobertas da EDA | **1m35s** | **Alan** |
| **3. Modelos e Experimentação** | Slides 5–6 | Modelos testados, validação sem vazamento e resultados (Modelo 1 + Modelo 2 v6) | **1m45s** | **Gabriel** |
| **4. Demonstração (Vídeo)** | Slide 7 | **Vídeo gravado (1m15s)** do `app.py` + resultados The Dalles e Eldorado | **1m20s** | **Antonio** |
| **3/4. Limitações, Futuro e Fechamento** | Slide 8 | Limitações declaradas, melhorias futuras (ex.: MLflow) e síntese final | **0m30s** | **Charles** |
| **TOTAL** | **8 slides** | **Cobre 100% da rubrica oficial dentro do limite** | **7m00s** | **5 integrantes** |

*(Observação: o Slide 8 fecha a apresentação e prepara o gancho direto para os **7 minutos de discussão com os mentores**.)*

---

## Slide 1 — Capa *(0m15s)*
**Título:** Data Centers e Água: Capacidade Hídrica ou Gargalo de Infraestrutura?  
**Subtítulo:** Metodologia replicável + Ficha Técnica Hídrica para estimar demanda, sazonalidade e MW máximos por cidade  
**Rodapé:** RIA · Challenge 01 · Instituto Eldorado · Alan, Antonio, Charles, Gabriel e Marla · 18/12/2026

---

## Slide 2 — Problema, Origem e Solução *(0m55s · Pilar 1)*
**Como chegamos ao problema (processo CBL):**
- Partimos do debate concreto da **Scala AI City em Eldorado do Sul (RS)** e percebemos uma lacuna maior: **prefeituras não têm ferramenta objetiva** para responder *"este data center cabe na nossa cidade sem faltar água no verão?"*.
- **Armadilha clássica:** olhar só a água no rio (manancial) e ignorar o gargalo real — **ETA, adutora, rede e reservação**.

**Nossa solução (analogia central):**
- **Cidade = computador · Data center = jogo pesado · Nosso produto = Ficha Técnica.**
- **Mitigação concreta do problema:** entrega (1) **Ficha Técnica quantitativa** (`MW_max` por cenário de resfriamento e mês crítico), (2) **Protótipo interativo offline (`app.py`)** e (3) **Checklist de 1 página** com semáforo para gestores públicos.

---

## Slide 3 — Dados, Coleta e Preparação *(0m50s · Pilar 2)*
**100% dados públicos reais (zero dados sintéticos inventados):**

| Bloco | Fontes Públicas Coletadas | Volume Final Limpo | Principais Etapas de Limpeza e Preparação |
|---|---|---:|---|
| **Demanda urbana (Oregon)** | OWRD + NOAA GSOM + US Census PEP | **2.456** meses (8 cidades) | Conversão linha a linha (`1 MG = 3.785,4 m³`), dias reais do mês; **520** meses anômalos salvos à parte (`auditoria_excluidas.csv`). |
| **Validação urbana (The Dalles)** | OWRD + Hidrômetros públicos Google | **348** meses (194 limpos) | Mantida **100% fora do treino**; `142` meses sem hidrômetro mantidos como `NaN` (zero imputação). |
| **Data centers (sazonalidade)** | Virgínia (Prince William) + The Dalles + **Open-Meteo** | **1.663** linhas treino + **60** Loudoun (externo) | Clima harmonizado via Open-Meteo; **19** linhas de reforma (`columbia_rd`) barradas; removida `wue_evaporative` (circularidade). |
| **Caso Brasil (Eldorado do Sul)** | IBGE SIDRA + SINISA 2024 + PRAE Corsan 2025 + SEMA | Dossiê auditado + 35 benchmarks WUE | Sem série mensal pública → **cenários físicos** (nunca forçamos ML onde não há dado). |

---

## Slide 4 — Principais Resultados da EDA *(0m45s · Pilar 2)*
**Três descobertas exploratórias que definiram toda a modelagem:**

1. **O calor domina o consumo de água em data centers:** na análise exploratória e na importância de variáveis, `hot_days` (`42,7%`), `temperature_mean` (`33,0%`) e `temperature_max` (`19,0%`) concentram **94,7%** do sinal — calendário soma apenas `0,4%`.
2. **A Virgínia não é homogênea — existem 3 regimes distintos (`regime_site`):**
   - `continuo_moderado` (10 locais, razão verão/inverno `2,06×` — igual a The Dalles `2,02×` e Loudoun `2,68×`).
   - `verao_liga_desliga` (31 locais, razão mediana `90,03×`).
   - `plano` (14 locais, consumo independente do calor).
3. **Contraste de infraestrutura em Eldorado do Sul (Manancial ≠ ETA):** Lago Guaíba tem `25,27 milhões m³/dia` outorgáveis (`13%` comprometida), mas o **SIGUA** já opera a **`141,9%` do projeto** (`45.360` vs. `31.968 m³/dia`) com apenas `1.860 m³` de reservação (~6,5 h).

**Gráficos recomendados (escolher 2 lado a lado):**
- [`reports/figuras/virginia_regimes_sazonais.png`](../reports/figuras/virginia_regimes_sazonais.png)
- [`reports/figuras/ficha_eldorado_sigua_vs_guaiba.png`](../reports/figuras/ficha_eldorado_sigua_vs_guaiba.png)

---

## Slide 5 — Arquitetura, Modelos Testados e Estratégia de Validação *(0m50s · Pilar 3)*
**Arquitetura em 3 blocos (separando ML de Física):**
- **Bloco A (ML — Modelo 1):** prevê demanda urbana mensal (`log(m³/dia)` + correção de Duan `1,0445` + margem **P90**).
- **Bloco B (ML — Modelo 2 v6):** aprende a **forma sazonal** (`fator_sazonal = água do mês ÷ média anual`) com versão puramente climática (sem calendário do Hemisfério Norte).
- **Bloco C (Física → Ficha Técnica):** `Demanda_DC = WUE × MW × 24 × fator_sazonal` → `Folga = Capacidade − Demanda_P90` → `MW_max`.

**Modelos testados e estratégia anti-vazamento:**
- **Comparados:** Baselines (`média do mês`, `per capita`, `constante 1`), `LinearRegression`, `RidgeCV` e `RandomForest`.
- **Validação rigorosa:** `TimeSeriesSplit(5)` em meses únicos, **`Leave-One-City-Out` (LOCO)** para cidade nunca vista, **`GroupKFold` por `site_id`** (evita vazamento por autocorrelação) e **holdouts externos puros** (The Dalles e Loudoun).

---

## Slide 6 — Resultados da Experimentação *(0m55s · Pilar 3)*
**Modelo 1 (Demanda Urbana — `RidgeCV` vence na generalização espacial):**
- No `temporal_holdout`, `RandomForest` memoriza as mesmas cidades (`MAE 1.354` vs. `2.139 m³/dia`).
- Em **cidade nunca vista (`LOCO`)**, **`RidgeCV` vence com folga (`MAE 2.845,9 m³/dia`, `+22,9%` no ano e `+29,8%` no verão crítico vs. baseline per capita; RF piora para `3.446,4`)**.
- Em **The Dalles (externo):** MAPE `~30%` no verão e margem **P90** com cobertura empírica de **`91,2%` a `100,0%`**.

**Modelo 2 v6 (Fator Sazonal — separar regimes derruba o erro):**
- **Transferência Virgínia contínua → The Dalles:** `RidgeCV` atinge **MAE `0,0849`** (`+68,3%` vs. constante 1).
- **Validação externa em Loudoun (60 meses nunca vistos):**
  - Treino misturando os 3 regimes: MAE = `0,4883`.
  - Treino separado em `continuo_moderado`: MAE cai para **`0,2726`** (**−44% no erro**, `+11,0%` vs. média do mês e `+37,6%` vs. constante 1).

**Gráficos recomendados (lado a lado):**
- [`reports/figuras/modelo1_the_dalles_real_vs_previsto.png`](../reports/figuras/modelo1_the_dalles_real_vs_previsto.png)
- [`reports/figuras/grafico_desempenho_por_regime_v6.png`](../reports/figuras/grafico_desempenho_por_regime_v6.png)

---

## Slide 7 — Demonstração em Vídeo: Protótipo (`app.py`) e Resultados *(1m20s · Pilar 4)*
> **Requisito oficial da banca:** apresentar um **vídeo demonstrando o modelo/solução em funcionamento e os resultados obtidos** (evita falhas técnicas no auditório).

**O que o vídeo gravado (1m15s) demonstra na tela:**
1. **Abertura do `app.py` (10 s):** carregamento `< 2s`, 100% offline sobre `reports/ficha_the_dalles.csv` e `reports/ficha_eldorado.csv`.
2. **Aba 1 — The Dalles (25 s):** alternância de WUE mostrando que, em `WUE 1,80`, o gargalo de **junho limita em `141,8 MW`** (vs. `694,8 MW` em março) e que trocar para `WUE 0,25` eleva o teto crítico para **`1.021,2 MW`**.
3. **Aba 2 — Eldorado do Sul (30 s):** aviso explícito `CENÁRIO FÍSICO`, seleção de **`1.800 MW`** comparando `WUE 0,05` (**`2.160 m³/dia`**, `0,86` piscinas/dia, `31,4%` da cidade) vs. `WUE 1,80` (**`77.760 m³/dia`**, `31,1` piscinas/dia, **`171,4%` do SIGUA atual**), destacando o limite de **`0 MW` na rede pública atual**.
4. **Checklist de 1 página (10 s):** visualização rápida de `docs/checklist_prefeituras.md` (10 perguntas + semáforo).

**Prints de backup (se o vídeo travar no projetor):**
- [`reports/figuras/ficha_the_dalles_capacidade_e_mw.png`](../reports/figuras/ficha_the_dalles_capacidade_e_mw.png)
- [`reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png`](../reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png)
- [`reports/figuras/backup_apresentacao/backup_tabela_eldorado.png`](../reports/figuras/backup_apresentacao/backup_tabela_eldorado.png)

---

## Slide 8 — Limitações, Melhorias Futuras e Conclusão *(0m30s · Pilar 3 + Fechamento)*
**Limitações declaradas (honestidade técnica):**
- Sem MW e sem tecnologia contratual nas bases da Virgínia (`regime_site` é descritivo).
- No regime `plano`, o clima não explica o consumo (constante `1,0` vence).
- P90 mensal de The Dalles tem 8–9 observações/mês (conservador) e Eldorado não tem série mensal pública.

**Melhorias futuras:**
- Integrar séries mensais oficiais de concessionárias brasileiras (Corsan/SNIS mensal) e exigir hidrometração + WUE contratuais.
- Adotar **MLflow** e *Model Registry* quando o pipeline escalar para retreinamento contínuo em dezenas de cidades.

**Mensagem final:** *O gargalo nem sempre é o rio — tecnologia muda o consumo em até `36×`, e a Ficha Técnica transforma dados públicos em decisão segura.* **Obrigado! Abrimos para os 7 minutos de discussão.**

---

## Apêndice — Slides Ocultos para os 7 Minutos de Discussão com os Mentores
- **Apêndice A — Tabela completa The Dalles:** `reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png`
- **Apêndice B — Tabela completa Eldorado:** `reports/figuras/backup_apresentacao/backup_tabela_eldorado.png`
- **Apêndice C — Ablação e resíduos Modelo 1:** `reports/figuras/modelo1_residuos_e_ablacao.png`
- **Apêndice D — MAE e ganhos da v6:** `reports/figuras/grafico_mae_por_experimento.png` e `grafico_ganho_por_experimento.png`
- **Apêndice E — Clima The Dalles vs. Eldorado:** `reports/figuras/clima_the_dalles_vs_eldorado.png`
