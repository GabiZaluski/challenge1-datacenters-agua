# Apresentação Final — Data Centers e Água: Capacidade Hídrica ou Gargalo de Infraestrutura?

> **Programa:** Challenge 1 · Residência em IA · Instituto Eldorado  
> **Equipe:** Alan, Antonio, Charles, Gabriel e Marla  
> **Data de Entrega:** 18/12/2026  
> **Deck editável de referência:** [`reports/apresentacao_mentores_data_centers_agua.pptx`](../reports/apresentacao_mentores_data_centers_agua.pptx)  
> **Dashboard interativo (opcional/demo):** `streamlit run app.py`  
> **Roteiro de fala + FAQ da banca:** [`docs/roteiro_apresentacao.md`](roteiro_apresentacao.md)

---

## Divisão Sugerida da Apresentação (Equipe de 5 Integrantes · ~12–14 min)

| Bloco | Slides | Tema | Tempo | Integrante sugerido |
|---|---|---|---:|---|
| **1. Problema e Dados** | Slides 1–3 | Pergunta essencial, analogia e auditoria das fontes públicas reais | 2,5 min | **Marla** |
| **2. Arquitetura e Modelo 1** | Slides 4–5 | Separação ML vs. fórmula física e Modelo 1 (demanda urbana) | 2,5 min | **Alan** |
| **3. Modelo 2 (v6)** | Slides 6–8 | Fator sazonal, importância do calor, regimes e validação externa | 3,0 min | **Gabriel** |
| **4. Fichas Técnicas** | Slides 9–10 | Validação em The Dalles e cenários físicos em Eldorado do Sul | 2,5 min | **Antonio** |
| **5. Produto, Limitações e Fechamento** | Slides 11–13 | Checklist de prefeituras, limitações declaradas e conclusão | 2,5 min | **Charles** |

*(Obs.: A estrutura também funciona perfeitamente para apresentação individual contínua de 10–12 minutos.)*

---

## Slide 1 — Capa
**Título:** Data Centers e Água: Capacidade Hídrica ou Gargalo de Infraestrutura?  
**Subtítulo:** Uma metodologia replicável para estimar demanda, sazonalidade e MW máximos por cidade  
**Rodapé:** Challenge 1 · Residência em IA · Instituto Eldorado · Equipe: Alan, Antonio, Charles, Gabriel e Marla · 18/12/2026

---

## Slide 2 — O Problema e a Analogia Central
**Pergunta essencial:**  
> *"Dada uma cidade qualquer, ela tem capacidade hídrica para suportar um data center do tamanho e do tipo de resfriamento previstos, sem comprometer o próprio abastecimento?"*

- **Analogia central:** a **cidade é o computador**, o **data center é o jogo** e o nosso produto final é a **Ficha Técnica** (requisitos mínimos e limite seguro antes de travar).
- **Três perguntas práticas:**
  1. **Quanta água** o data center consome mês a mês (clima, MW e WUE)?
  2. **Quanto isso pesa** sobre a demanda urbana no **mês crítico** (verão)?
  3. **Quantos MW cabem** antes de esgotar a folga do sistema?
- **A armadilha comum:** olhar apenas a água no rio (manancial) e ignorar o gargalo real — **ETA, adutora, rede e reservação**.

---

## Slide 3 — Base de Dados 100% Real e Auditoria Rigorosa
**Nenhum dado sintético foi inventado.** Todos os dados de treino e validação vêm de fontes públicas oficiais:

| Bloco | Fontes Públicas Reais | Volume Auditado | Papel no Projeto |
|---|---|---:|---|
| **Demanda urbana (Oregon)** | OWRD + NOAA GSOM + US Census PEP | **2.456** meses limpos (8 cidades) | Treino e CV do Modelo 1 |
| **Validação urbana (The Dalles)** | OWRD + Hidrômetros Google (WY 1997–2025) | **348** meses (194 limpos + 142 sem hidrômetro) | Validação externa Modelo 1 |
| **Data centers (fator sazonal)** | Virgínia (Prince William) + The Dalles + Open-Meteo | **1.663** linhas usáveis (56 locais) | Treino e CV do Modelo 2 v6 |
| **Validação externa DC** | Loudoun Water (2019–2023) + Open-Meteo | **60** meses (nunca vistos) | Validação externa Modelo 2 v6 |
| **Benchmarks WUE** | Planilha pública (AWS, Google, Meta, MS, etc.) | **35** registros (`0,02` a `2,85 L/kWh`) | Premissas físicas de cenários |
| **Caso Brasil (Eldorado do Sul)** | IBGE SIDRA + SINISA 2024 + PRAE Corsan 2025 + SEMA | Dossiê completo auditado | Cenários físicos (sem ML mensal) |

- **Auditoria transparente:** `520` meses anômalos do Oregon salvos à parte (`panel_cidades_auditoria_excluidas.csv`); `19` linhas de reforma de `columbia_rd` (2025/2026) barradas na v6.

---

## Slide 4 — Arquitetura: Onde Entra ML e Onde Entra Física
**Separação limpa de responsabilidades em 3 blocos:**

1. **Bloco A — Modelo 1 (ML: Demanda Urbana):** `RidgeCV` sobre `log(demanda_m3_dia)` + correção de Duan (`1,0445`) + margem conservadora **P90**.
2. **Bloco B — Modelo 2 v6 (ML: Forma Sazonal do Data Center):** aprende **como o consumo sobe com o calor** (`fator_sazonal = água do mês ÷ média anual`), **não** o nível absoluto.
3. **Bloco C — Fórmula Física + Capacidade Local → Ficha Técnica:**
   - `Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 × fator_sazonal`
   - `Folga = Capacidade do sistema − Demanda_cidade_P90`
   - `MW_max = max(0, Folga ÷ (WUE × 24 × fator_sazonal))`

> **Por que não prever consumo absoluto do DC com ML?** Porque bases públicas não informam MW nem tecnologia contratual por prédio. Separar *forma sazonal* (ML) de *escala* (fórmula física) evita chutar o que não está nos dados.

---

## Slide 5 — Bloco A: Modelo 1 (Demanda Urbana — `RidgeCV` + P90)
- **Treino:** `2.456` meses de 8 cidades do Oregon (`The Dalles` 100% fora do treino).
- **Por que `RidgeCV` e não `RandomForest`?**
  - No `temporal_holdout` (mesmas cidades), `RandomForest` vence (`MAE 1.354,1` vs. `2.138,9 m³/dia`).
  - Em **cidade nunca vista (`Leave-One-City-Out`)**, a árvore memoriza e piora (`MAE 3.446,4`), enquanto o **`RidgeCV` generaliza melhor (`MAE 2.845,9 m³/dia`, ganho de `+22,9%` no ano e `+29,8%` no verão crítico vs. baseline per capita)**.
- **Validação externa em The Dalles:** no verão crítico (`jun–set`), MAPE de **`30,0%`** (`pre_google`) e **`29,8%`** (`com_google_subtraido`). No inverno o erro sobe por recarga de aquífero (ASR).
- **Margem P90 (`loco`):** cobre **`91,2%` a `100,0%`** dos meses de verão em The Dalles.

**Gráficos recomendados:**
- [`reports/figuras/modelo1_the_dalles_real_vs_previsto.png`](../reports/figuras/modelo1_the_dalles_real_vs_previsto.png)
- [`reports/figuras/modelo1_residuos_e_ablacao.png`](../reports/figuras/modelo1_residuos_e_ablacao.png)

---

## Slide 6 — Bloco B: Modelo 2 v6 — Como Foi Construído e O Que Explica a Água
- **Painel harmonizado (`2.484` → `1.723` linhas usáveis):** clima **Open-Meteo** padronizado para Virgínia (`1.507`), The Dalles (`156`) e Loudoun (`60`).
- **Correções críticas da v6:**
  - Bug de reforma corrigido (`19` linhas de `columbia_rd` barradas).
  - Remoção de `wue_evaporative` (evita circularidade entre WUE e clima).
  - Versão **puramente climática** sem `mes_sin`/`mes_cos` do Hemisfério Norte para transferência ao Sul.
- **O que move o consumo (Random Forest — importância das variáveis):**
  - `hot_days` (**42,7%**) + `temperature_mean` (**33,0%**) + `temperature_max` (**19,0%**) = **94,7%** da importância!
  - `precipitation_sum`: `4,8%` · Calendário (`mes_sin` + `mes_cos`): apenas **`0,4%`**.

**Gráfico recomendado:**
- [`reports/figuras/grafico_mae_por_experimento.png`](../reports/figuras/grafico_mae_por_experimento.png)

---

## Slide 7 — Bloco B: Resultados da v6 e Validação Externa em Loudoun
| Experimento | Melhor modelo | MAE | Ganho vs. média do mês | Ganho vs. constante 1 |
|---|---|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` / `regressao_linear` | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` | `random_forest` | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` | `ridge_cv` | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` | `ridge_cv` | **`0,0849`** | **`+39,9%`** | **`+68,3%`** |
| `virginia_continuo_para_loudoun` *(externo)* | `random_forest` | **`0,2726`** | **`+11,0%`** | **`+37,6%`** |
| `combinado_continuo_para_loudoun` *(externo)* | `random_forest` | `0,2682` | `+0,4%` | `+38,6%` |

- **Leitura honesta:** resultados fortes onde há consumo contínuo com sazonalidade (`The Dalles` e `Loudoun`); no regime `plano` (14 locais da Virgínia sem sazonalidade climática), a constante `1,0` vence qualquer modelo climático.

**Gráfico recomendado:**
- [`reports/figuras/grafico_ganho_por_experimento.png`](../reports/figuras/grafico_ganho_por_experimento.png)

---

## Slide 8 — O Achado dos Regimes Sazonais (`regime_site`)
- A base da Virgínia mistura **3 comportamentos distintos**:
  - `continuo_moderado` (10 locais, razão verão/inverno mediana `2,06×`) — igual a The Dalles (`2,02×`) e Loudoun (`2,68×`).
  - `verao_liga_desliga` (31 locais, razão mediana `90,03×`) — água quase só no verão.
  - `plano` (14 locais, razão mediana `0,67×`) — consumo independente do calor.
- **Impacto na validação externa em Loudoun:**
  - Treinando com **todos os regimes misturados:** MAE = **`0,4883`**.
  - Treinando apenas no regime **`continuo_moderado`:** MAE cai para **`0,2726`** (queda de **44%** no erro!).
- **Conclusão técnica:** misturar regimes é o principal erro de transferência — o regime operacional é uma variável de projeto.

**Gráficos recomendados:**
- [`reports/figuras/grafico_desempenho_por_regime_v6.png`](../reports/figuras/grafico_desempenho_por_regime_v6.png)
- [`reports/figuras/virginia_regimes_sazonais.png`](../reports/figuras/virginia_regimes_sazonais.png) *(contexto exploratório)*

---

## Slide 9 — Ficha Técnica Validada: The Dalles (Oregon, EUA)
- **Capacidade reconciliada do sistema:** `9,9 MGD` = **`37.475,6 m³/dia`**.
- **Demanda urbana:** captação mensal observada (OWRD) com margem conservadora **P90**.
- **Fator sazonal do DC:** P90 da curva `the_dalles_continuo` (v6).
- **Resultados para WUE `1,80 L/kWh` (evaporativo convencional):**
  - **Mês crítico (Junho):** folga P90 = `8.300,1 m³/dia` → limite de **`141,8 MW`**.
  - **Melhor mês (Março):** folga P90 = `24.436,7 m³/dia` → limite de **`694,8 MW`**.
- **Com tecnologia eficiente (`WUE 0,25 L/kWh`, híbrido eficiente):** o limite no mês crítico (Junho) sobe para **`1.021,2 MW`** (mais de `7×` maior!).

**Gráfico recomendado:**
- [`reports/figuras/ficha_the_dalles_capacidade_e_mw.png`](../reports/figuras/ficha_the_dalles_capacidade_e_mw.png)

---

## Slide 10 — Caso Brasil: Eldorado do Sul (RS) — Cenários Físicos (Scala AI City)
> **Aviso explícito:** `CENÁRIO FÍSICO (sem ML mensal validado)` — não há série mensal pública nem definição contratual do tipo de resfriamento.

- **Dados oficiais auditados:** população `41.013 hab` (IBGE 2026); consumo per capita `180,7 L/hab/dia` (SINISA 2024); demanda urbana de referência **`6.886 m³/dia`**.
- **O contraste central — Manancial ≠ ETA:**
  - **Lago Guaíba (manancial):** `25.274.592 m³/dia` outorgáveis (`292,53 m³/s`, só `13%` comprometida).
  - **SIGUA (rede pública — ETA 01 + ETA 03 em Guaíba):** projeto `31.968 m³/dia`, operação atual **`45.360 m³/dia` (`141,9%` do projeto — folga nominal = 0 MW)** + reservação local de apenas `1.860 m³` (~6,5 h).

| Cenário (1.800 MW autorizados · fator 1,00×) | Demanda do DC | Piscinas olímpicas/dia | % Consumo Eldorado | % SIGUA Atual | % Guaíba Outorgável |
|---|---:|---:|---:|---:|---:|
| **WUE `0,05 L/kWh`** (circuito fechado) | **`2.160 m³/dia`** | `0,86` | `31,4%` | `4,8%` | `0,00855%` |
| **WUE `0,50 L/kWh`** (híbrido moderado) | `21.600 m³/dia` | `8,64` | `313,7%` | `47,6%` | `0,08546%` |
| **WUE `1,80 L/kWh`** (evaporativo) | **`77.760 m³/dia`** | **`31,10`** | **`1.129,2%`** | **`171,4%`** | `0,30766%` |

**Gráfico recomendado:**
- [`reports/figuras/ficha_eldorado_sigua_vs_guaiba.png`](../reports/figuras/ficha_eldorado_sigua_vs_guaiba.png)

---

## Slide 11 — Produto para Gestor Público: Checklist de 1 Página + Dashboard
- **Checklist de 1 página ([`docs/checklist_prefeituras.md`](checklist_prefeituras.md)):**
  - **Dados mínimos** (série mensal de 5 anos, ETA separada da outorga, MW e WUE contratuais).
  - **10 perguntas de triagem** em linguagem livre de jargão para prefeitos e secretários.
  - **Conta rápida + Semáforo** (🟢 folga > 20% · 🟡 0–20% ou dados incompletos · 🔴 folga ≤ 0 ou ETA saturada).
  - **Sinais de alerta** (ex.: usar média anual em vez do mês crítico; confundir água no rio com capacidade da ETA).
- **Dashboard fino (`app.py` em Streamlit):**
  - 100% offline sobre os CSVs pré-calculados (`< 2s` de carga), com 2 abas interativas (The Dalles e Eldorado do Sul).

---

## Slide 12 — Transparência Metodológica e Limitações Declaradas
1. **Nenhum dado sintético inventado:** 100% dados públicos reais; cenários de Eldorado são simulações físicas explicitamente rotuladas.
2. **Poucas observações no P90 mensal de The Dalles:** 8–9 observações por mês deixam o P90 próximo do máximo histórico (conservador).
3. **Regime plano:** sem sazonalidade climática, a constante `1,0` vence modelos climáticos.
4. **WUE e tecnologia são premissas contratuais:** não constam nas bases públicas da Virgínia e precisam ser exigidas em licenciamento.
5. **Capacidade hídrica é local e externa ao ML:** outorga, ETA, adutora e reservação dependem de engenharia e documentos locais.
6. **Rastreabilidade sem MLflow:** experimentos versionados via Git + relatórios automáticos (CSV/JSON/Markdown) + modelos `.joblib`, garantindo reprodução 100% offline.

---

## Slide 13 — Conclusão: O Que Queremos Que Fique
1. **O gargalo nem sempre é o manancial.** Em Eldorado do Sul, o Lago Guaíba tem água, mas a rede pública (SIGUA) já opera a `141,9%` do projeto.
2. **A tecnologia de resfriamento muda tudo em uma ordem de grandeza.** Para `1.800 MW`, a demanda varia de `2.160 m³/dia` (`WUE 0,05`) até `77.760 m³/dia` (`WUE 1,80`) — diferença de **`36×`**.
3. **A Ficha Técnica transforma dados e ML em decisão pública.** MW máximo, mês crítico, semáforo e checklist prático para qualquer prefeitura.

**Obrigado! Perguntas?**

---

## Apêndice — Slides de Backup Offline (Plano B para a Banca)
Caso a demonstração ao vivo do `app.py` ou a projeção interativa falhe, utilize os prints em alta resolução salvos em `reports/figuras/backup_apresentacao/`:

- **Backup A — Tabela Ficha Técnica The Dalles:** [`reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png`](../reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png)
- **Backup B — Tabela Cenários Físicos Eldorado do Sul:** [`reports/figuras/backup_apresentacao/backup_tabela_eldorado.png`](../reports/figuras/backup_apresentacao/backup_tabela_eldorado.png)
- **Backup C — Clima The Dalles vs. Eldorado (domínio climático):** [`reports/figuras/clima_the_dalles_vs_eldorado.png`](../reports/figuras/clima_the_dalles_vs_eldorado.png)
