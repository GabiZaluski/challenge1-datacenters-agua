# Relatório de Modelagem e Validação — Modelo 1 (Bloco A: Demanda Urbana de Água)

Gerado automaticamente por `src/train_demanda_cidade.py` a partir de `data/processed/panel_cidades.csv`.

## 1. Resumo Executivo

- **Treino estritamente limpo:** `2456` observações mensais de `8` cidades do Oregon (`1994-10..2025-09`), sem nenhuma linha de The Dalles no treino.
- **Modelo principal (`RidgeCV`, alpha=7.943, smearing de Duan=1.0445):** em Leave-One-City-Out (`loco`, cidade nunca vista), atinge MAE `2,845.9 m³/dia` (`0.75 MGD`), MAPE `33.3%` e ganho de `+22.9%` sobre o baseline per capita no ano todo (`+29.8%` no verão crítico).
- **Validação externa em The Dalles (modelo treinado nas 8 cidades):** no verão crítico (`jun–set`), o `RidgeCV` obtém MAPE `30.0%` (MAE `5,109.6 m³/dia`) em `pre_google` e MAPE `29.8%` (MAE `4,248.1 m³/dia`) em `com_google_subtraido`. No inverno (`dez–fev`), o erro sobe fortemente (MAPE `35.7%` em `pre_google` e `31.6%` em `com_google_subtraido`), consistente com a distorção documentada de recarga de aquífero (ASR).
- **Diagnóstico temporal vs. espacial (memorização pela árvore):** no `temporal_holdout` (mesmas 8 cidades no tempo), `random_forest_d5` faz MAE `1,354.1 m³/dia` vs. `2,138.9 m³/dia` do `RidgeCV`. Quando precisa generalizar para uma cidade nunca vista (`loco`), o `random_forest_d5` passa para MAE `3,446.4 m³/dia` (MAPE `33.2%`), enquanto o `RidgeCV` mantém MAE `2,845.9 m³/dia` (MAPE `33.3%`) — confirmando o `RidgeCV` como modelo principal mais estável para transferência entre cidades.
- **Margem conservadora P90 (para a Ficha Técnica):** usando o fator multiplicativo calibrado em `loco` (`×1.7201` no ano todo; `×1.8146` no verão crítico), a cobertura empírica em The Dalles no verão crítico é de `91.2%` (`pre_google`) e `100.0%` (`com_google_subtraido`) com o fator anual, e `94.1%` / `100.0%` com o fator específico de verão.

## 2. Contrato de Dados e Auditoria de The Dalles

- **Treino limpo:** `2456` linhas (`linha_limpa_treino == True` e `uso_no_modelo == 'treino_cidade_limpa'`), zero nulos nas 7 features e no alvo, cidades: `ashland, baker_city, burns, cottage_grove, dallas, grants_pass, hood_river, roseburg`.
- **Holdout temporal final:** últimos 24 meses limpos a partir de `2023-10` (`2023-10` a `2025-09`); `TimeSeriesSplit(5)` executado sobre os **meses únicos ordenados** anteriores a `2023-10`, impedindo vazamento transversal entre cidades no mesmo mês.
- **Auditoria de The Dalles (validação externa sem imputação silenciosa):**
  - `pre_google`: `111` linhas no painel → `109` válidas (`34` no verão, `28` no inverno), `2` descartadas por nulos (`[{'mes': '2000-08', 'faltantes': ['temp_max_media_c', 'precipitacao_mm', 'dias_acima_32c']}, {'mes': '2000-09', 'faltantes': ['temp_max_media_c', 'precipitacao_mm', 'dias_acima_32c']}]`).
  - `com_google_subtraido`: `83` linhas no painel → `82` válidas (`28` no verão, `20` no inverno), `1` descartadas por nulos (`[{'mes': '2024-01', 'faltantes': ['precipitacao_mm']}]`).
  - `wy2025_verificar`: `12` linhas no painel → `11` válidas (`4` no verão, `3` no inverno), `1` descartadas por nulos (`[{'mes': '2024-10', 'faltantes': ['temp_max_media_c', 'precipitacao_mm', 'dias_acima_32c']}]`).
  - `google_sem_hidrometro`: `142` linhas no painel → `0` válidas (`0` no verão, `0` no inverno), `142` descartadas por nulos (`sem alvo/clima`).
- **Nota diagnóstica sobre `wy2025_verificar` (FORA das métricas principais):** nas `11` linhas válidas, o `RidgeCV` teria MAE `9,582.3 m³/dia`, MAPE `66.8%` e viés `-1.8%` (consistente com anomalia de medição Mill Creek/Dog River em WY 2025).

## 3. Resultados Comparativos — Ano Todo vs. Verão Crítico vs. Inverno

### 3.1 Validações Temporais (8 cidades)

| validacao | recorte | modelo | n_teste | mae_m3_dia | mae_mgd | mape_pct | r2_m3_dia | vies_pct | mae_log | ganho_mae_vs_baseline_pct |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| temporal_cv | ano_todo | baseline_mes_cidade | 2017 | 1,622.4 | 0.43 | 18.1 | 0.920 | +2.7 | 0.171 | — |
| temporal_cv | ano_todo | baseline_mes_per_capita | 2017 | 4,170.6 | 1.10 | 42.7 | 0.561 | +27.9 | 0.364 | -157.1 |
| temporal_cv | ano_todo | ridge_cv | 2017 | 2,547.3 | 0.67 | 30.0 | 0.839 | +12.5 | 0.265 | -57.0 |
| temporal_cv | ano_todo | random_forest_d5 | 2017 | 2,142.1 | 0.57 | 25.6 | 0.874 | +13.8 | 0.222 | -32.0 |
| temporal_cv | verao_critico | baseline_mes_cidade | 678 | 2,543.9 | 0.67 | 18.4 | 0.891 | +2.5 | 0.172 | — |
| temporal_cv | verao_critico | baseline_mes_per_capita | 678 | 6,816.0 | 1.80 | 46.0 | 0.350 | +30.2 | 0.390 | -167.9 |
| temporal_cv | verao_critico | ridge_cv | 678 | 3,717.2 | 0.98 | 26.8 | 0.783 | +7.9 | 0.249 | -46.1 |
| temporal_cv | verao_critico | random_forest_d5 | 678 | 3,046.3 | 0.80 | 23.2 | 0.850 | +10.0 | 0.206 | -19.7 |
| temporal_cv | inverno | baseline_mes_cidade | 501 | 841.3 | 0.22 | 16.8 | 0.929 | +2.8 | 0.160 | — |
| temporal_cv | inverno | baseline_mes_per_capita | 501 | 2,687.3 | 0.71 | 42.0 | 0.298 | +27.0 | 0.363 | -219.4 |
| temporal_cv | inverno | ridge_cv | 501 | 1,651.2 | 0.44 | 27.0 | 0.722 | +3.5 | 0.270 | -96.3 |
| temporal_cv | inverno | random_forest_d5 | 501 | 1,440.0 | 0.38 | 26.6 | 0.729 | +17.0 | 0.225 | -71.2 |
| temporal_holdout | ano_todo | baseline_mes_cidade | 188 | 1,176.7 | 0.31 | 12.0 | 0.961 | -3.9 | 0.124 | — |
| temporal_holdout | ano_todo | baseline_mes_per_capita | 188 | 3,775.0 | 1.00 | 36.3 | 0.667 | +21.3 | 0.326 | -220.8 |
| temporal_holdout | ano_todo | ridge_cv | 188 | 2,138.9 | 0.57 | 21.6 | 0.888 | +3.8 | 0.214 | -81.8 |
| temporal_holdout | ano_todo | random_forest_d5 | 188 | 1,354.1 | 0.36 | 14.9 | 0.949 | +4.4 | 0.140 | -15.1 |
| temporal_holdout | verao_critico | baseline_mes_cidade | 61 | 1,660.9 | 0.44 | 11.3 | 0.955 | -3.4 | 0.114 | — |
| temporal_holdout | verao_critico | baseline_mes_per_capita | 61 | 6,282.0 | 1.66 | 39.3 | 0.525 | +24.5 | 0.351 | -278.2 |
| temporal_holdout | verao_critico | ridge_cv | 61 | 2,851.9 | 0.75 | 18.5 | 0.873 | +5.0 | 0.178 | -71.7 |
| temporal_holdout | verao_critico | random_forest_d5 | 61 | 2,269.8 | 0.60 | 18.4 | 0.928 | +8.1 | 0.163 | -36.7 |
| temporal_holdout | inverno | baseline_mes_cidade | 48 | 785.0 | 0.21 | 12.2 | 0.933 | -4.6 | 0.129 | — |
| temporal_holdout | inverno | baseline_mes_per_capita | 48 | 2,467.4 | 0.65 | 35.0 | 0.318 | +19.0 | 0.316 | -214.3 |
| temporal_holdout | inverno | ridge_cv | 48 | 1,677.5 | 0.44 | 21.3 | 0.682 | -7.5 | 0.245 | -113.7 |
| temporal_holdout | inverno | random_forest_d5 | 48 | 726.3 | 0.19 | 11.6 | 0.936 | +1.1 | 0.117 | +7.5 |

### 3.2 Validação Espacial (Leave-One-City-Out)

| validacao | recorte | modelo | n_teste | mae_m3_dia | mae_mgd | mape_pct | r2_m3_dia | vies_pct | mae_log | ganho_mae_vs_baseline_pct |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| loco | ano_todo | baseline_mes_per_capita | 2456 | 3,689.7 | 0.97 | 38.6 | 0.657 | +16.2 | 0.364 | — |
| loco | ano_todo | ridge_cv | 2456 | 2,845.9 | 0.75 | 33.3 | 0.806 | +6.7 | 0.321 | +22.9 |
| loco | ano_todo | random_forest_d5 | 2456 | 3,446.4 | 0.91 | 33.2 | 0.665 | +7.7 | 0.318 | +6.6 |
| loco | verao_critico | baseline_mes_per_capita | 817 | 5,969.6 | 1.58 | 42.0 | 0.495 | +19.2 | 0.394 | — |
| loco | verao_critico | ridge_cv | 817 | 4,191.0 | 1.11 | 30.8 | 0.739 | +2.2 | 0.314 | +29.8 |
| loco | verao_critico | random_forest_d5 | 817 | 5,711.7 | 1.51 | 35.7 | 0.515 | +2.3 | 0.362 | +4.3 |
| loco | inverno | baseline_mes_per_capita | 613 | 2,499.3 | 0.66 | 38.2 | 0.400 | +15.3 | 0.362 | — |
| loco | inverno | ridge_cv | 613 | 1,950.7 | 0.52 | 31.6 | 0.614 | -0.5 | 0.337 | +22.0 |
| loco | inverno | random_forest_d5 | 613 | 2,031.9 | 0.54 | 32.4 | 0.507 | +14.1 | 0.288 | +18.7 |

### 3.3 Validação Externa em The Dalles

| validacao | recorte | modelo | n_teste | mae_m3_dia | mae_mgd | mape_pct | r2_m3_dia | vies_pct | mae_log | ganho_mae_vs_baseline_pct |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| the_dalles_pre_google | ano_todo | baseline_mes_per_capita | 109 | 4,596.0 | 1.21 | 31.2 | -0.059 | -21.2 | 0.393 | — |
| the_dalles_pre_google | ano_todo | ridge_cv | 109 | 4,382.1 | 1.16 | 30.1 | 0.002 | -12.3 | 0.376 | +4.7 |
| the_dalles_pre_google | ano_todo | random_forest_d5 | 109 | 4,444.8 | 1.17 | 29.3 | -0.062 | -19.6 | 0.377 | +3.3 |
| the_dalles_pre_google | verao_critico | baseline_mes_per_capita | 34 | 4,590.2 | 1.21 | 24.8 | 0.015 | -1.3 | 0.261 | — |
| the_dalles_pre_google | verao_critico | ridge_cv | 34 | 5,109.6 | 1.35 | 30.0 | -0.078 | +8.5 | 0.288 | -11.3 |
| the_dalles_pre_google | verao_critico | random_forest_d5 | 34 | 4,965.3 | 1.31 | 26.0 | -0.187 | -5.1 | 0.292 | -8.2 |
| the_dalles_pre_google | inverno | baseline_mes_per_capita | 28 | 4,788.0 | 1.26 | 35.5 | -1.235 | -35.5 | 0.497 | — |
| the_dalles_pre_google | inverno | ridge_cv | 28 | 4,811.6 | 1.27 | 35.7 | -1.246 | -35.7 | 0.544 | -0.5 |
| the_dalles_pre_google | inverno | random_forest_d5 | 28 | 4,459.5 | 1.18 | 32.5 | -1.017 | -32.5 | 0.466 | +6.9 |
| the_dalles_com_google_subtraido | ano_todo | baseline_mes_per_capita | 82 | 3,131.9 | 0.83 | 30.9 | 0.206 | +17.9 | 0.258 | — |
| the_dalles_com_google_subtraido | ano_todo | ridge_cv | 82 | 3,127.4 | 0.83 | 29.3 | 0.275 | +5.9 | 0.285 | +0.1 |
| the_dalles_com_google_subtraido | ano_todo | random_forest_d5 | 82 | 2,814.9 | 0.74 | 26.1 | 0.480 | -5.3 | 0.280 | +10.1 |
| the_dalles_com_google_subtraido | verao_critico | baseline_mes_per_capita | 28 | 5,072.0 | 1.34 | 38.2 | -1.256 | +36.3 | 0.299 | — |
| the_dalles_com_google_subtraido | verao_critico | ridge_cv | 28 | 4,248.1 | 1.12 | 29.8 | -0.635 | +22.1 | 0.238 | +16.2 |
| the_dalles_com_google_subtraido | verao_critico | random_forest_d5 | 28 | 3,119.1 | 0.82 | 21.3 | 0.188 | +1.8 | 0.211 | +38.5 |
| the_dalles_com_google_subtraido | inverno | baseline_mes_per_capita | 20 | 2,215.7 | 0.59 | 24.0 | -0.234 | -4.3 | 0.246 | — |
| the_dalles_com_google_subtraido | inverno | ridge_cv | 20 | 3,224.2 | 0.85 | 31.6 | -1.303 | -23.2 | 0.416 | -45.5 |
| the_dalles_com_google_subtraido | inverno | random_forest_d5 | 20 | 2,982.6 | 0.79 | 29.5 | -1.004 | -20.4 | 0.364 | -34.6 |
| the_dalles_limpo_combinado | ano_todo | baseline_mes_per_capita | 191 | 3,967.4 | 1.05 | 31.1 | 0.047 | -4.4 | 0.335 | — |
| the_dalles_limpo_combinado | ano_todo | ridge_cv | 191 | 3,843.4 | 1.02 | 29.8 | 0.109 | -4.5 | 0.337 | +3.1 |
| the_dalles_limpo_combinado | ano_todo | random_forest_d5 | 191 | 3,745.0 | 0.99 | 27.9 | 0.129 | -13.4 | 0.335 | +5.6 |
| the_dalles_limpo_combinado | verao_critico | baseline_mes_per_capita | 62 | 4,807.8 | 1.27 | 30.9 | -0.287 | +15.7 | 0.278 | — |
| the_dalles_limpo_combinado | verao_critico | ridge_cv | 62 | 4,720.6 | 1.25 | 29.9 | -0.194 | +14.6 | 0.265 | +1.8 |
| the_dalles_limpo_combinado | verao_critico | random_forest_d5 | 62 | 4,131.5 | 1.09 | 23.9 | -0.060 | -2.0 | 0.256 | +14.1 |
| the_dalles_limpo_combinado | inverno | baseline_mes_per_capita | 48 | 3,716.2 | 0.98 | 30.7 | -0.946 | -22.5 | 0.392 | — |
| the_dalles_limpo_combinado | inverno | ridge_cv | 48 | 4,150.2 | 1.10 | 34.0 | -1.147 | -30.5 | 0.491 | -11.7 |
| the_dalles_limpo_combinado | inverno | random_forest_d5 | 48 | 3,844.1 | 1.02 | 31.2 | -0.917 | -27.5 | 0.424 | -3.4 |

### 3.4 Desempenho LOCO por Cidade (`RidgeCV` vs. Baseline e Árvore)

| cidade_id | regiao_climatica | recorte | modelo | n_teste | mae_m3_dia | mape_pct | vies_pct | ganho_mae_vs_baseline_pct |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| ashland | Southern Oregon (Rogue Valley) | ano_todo | baseline_mes_per_capita | 276 | 5,668.8 | 50.1 | +49.9 | — |
| ashland | Southern Oregon (Rogue Valley) | ano_todo | ridge_cv | 276 | 3,520.9 | 31.6 | +30.9 | +37.9 |
| ashland | Southern Oregon (Rogue Valley) | ano_todo | random_forest_d5 | 276 | 6,707.0 | 65.7 | +65.6 | -18.3 |
| ashland | Southern Oregon (Rogue Valley) | verao_critico | baseline_mes_per_capita | 92 | 9,413.4 | 54.4 | +54.4 | — |
| ashland | Southern Oregon (Rogue Valley) | verao_critico | ridge_cv | 92 | 5,605.1 | 31.8 | +31.0 | +40.5 |
| ashland | Southern Oregon (Rogue Valley) | verao_critico | random_forest_d5 | 92 | 8,082.1 | 47.5 | +47.3 | +14.1 |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | ano_todo | baseline_mes_per_capita | 347 | 2,326.2 | 26.0 | -1.0 | — |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | ano_todo | ridge_cv | 347 | 2,616.8 | 31.1 | +2.6 | -12.5 |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | ano_todo | random_forest_d5 | 347 | 4,030.4 | 34.4 | -30.2 | -73.3 |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | verao_critico | baseline_mes_per_capita | 115 | 3,788.3 | 22.0 | -19.4 | — |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | verao_critico | ridge_cv | 115 | 4,030.3 | 24.1 | -21.7 | -6.4 |
| baker_city | Eastern Oregon (Semi-Arid Plateau) | verao_critico | random_forest_d5 | 115 | 8,026.0 | 48.2 | -48.2 | -111.9 |
| burns | Eastern Oregon (High Desert) | ano_todo | baseline_mes_per_capita | 367 | 2,233.5 | 48.7 | -48.0 | — |
| burns | Eastern Oregon (High Desert) | ano_todo | ridge_cv | 367 | 1,878.9 | 40.2 | -39.1 | +15.9 |
| burns | Eastern Oregon (High Desert) | ano_todo | random_forest_d5 | 367 | 1,031.3 | 27.7 | +12.7 | +53.8 |
| burns | Eastern Oregon (High Desert) | verao_critico | baseline_mes_per_capita | 122 | 3,951.8 | 53.3 | -53.3 | — |
| burns | Eastern Oregon (High Desert) | verao_critico | ridge_cv | 122 | 3,427.0 | 46.6 | -46.5 | +13.3 |
| burns | Eastern Oregon (High Desert) | verao_critico | random_forest_d5 | 122 | 1,662.6 | 25.3 | -0.8 | +57.9 |
| cottage_grove | South Willamette Valley | ano_todo | baseline_mes_per_capita | 204 | 3,640.0 | 68.5 | +68.5 | — |
| cottage_grove | South Willamette Valley | ano_todo | ridge_cv | 204 | 3,016.4 | 63.2 | +63.2 | +17.1 |
| cottage_grove | South Willamette Valley | ano_todo | random_forest_d5 | 204 | 3,915.6 | 72.3 | +72.3 | -7.6 |
| cottage_grove | South Willamette Valley | verao_critico | baseline_mes_per_capita | 68 | 6,293.1 | 84.7 | +84.7 | — |
| cottage_grove | South Willamette Valley | verao_critico | ridge_cv | 68 | 3,860.5 | 52.6 | +52.6 | +38.7 |
| cottage_grove | South Willamette Valley | verao_critico | random_forest_d5 | 68 | 6,584.3 | 87.2 | +87.2 | -4.6 |
| dallas | Mid-Willamette Valley | ano_todo | baseline_mes_per_capita | 276 | 3,744.7 | 36.5 | +35.8 | — |
| dallas | Mid-Willamette Valley | ano_todo | ridge_cv | 276 | 1,410.6 | 15.9 | +12.1 | +62.3 |
| dallas | Mid-Willamette Valley | ano_todo | random_forest_d5 | 276 | 1,040.5 | 11.0 | -1.5 | +72.2 |
| dallas | Mid-Willamette Valley | verao_critico | baseline_mes_per_capita | 92 | 7,094.3 | 52.6 | +52.6 | — |
| dallas | Mid-Willamette Valley | verao_critico | ridge_cv | 92 | 1,773.4 | 13.4 | +12.1 | +75.0 |
| dallas | Mid-Willamette Valley | verao_critico | random_forest_d5 | 92 | 1,469.0 | 11.0 | +3.8 | +79.3 |
| grants_pass | Southern Oregon (Rogue Valley) | ano_todo | baseline_mes_per_capita | 360 | 7,276.4 | 35.8 | +35.6 | — |
| grants_pass | Southern Oregon (Rogue Valley) | ano_todo | ridge_cv | 360 | 3,017.2 | 12.2 | +1.0 | +58.5 |
| grants_pass | Southern Oregon (Rogue Valley) | ano_todo | random_forest_d5 | 360 | 4,703.1 | 17.3 | -7.1 | +35.4 |
| grants_pass | Southern Oregon (Rogue Valley) | verao_critico | baseline_mes_per_capita | 120 | 11,052.9 | 31.0 | +30.9 | — |
| grants_pass | Southern Oregon (Rogue Valley) | verao_critico | ridge_cv | 120 | 5,755.0 | 16.2 | +5.9 | +47.9 |
| grants_pass | Southern Oregon (Rogue Valley) | verao_critico | random_forest_d5 | 120 | 9,832.2 | 26.3 | -25.8 | +11.0 |
| hood_river | Columbia Gorge (Marine/Transition) | ano_todo | baseline_mes_per_capita | 268 | 1,727.2 | 43.0 | +34.8 | — |
| hood_river | Columbia Gorge (Marine/Transition) | ano_todo | ridge_cv | 268 | 2,055.0 | 58.1 | +54.9 | -19.0 |
| hood_river | Columbia Gorge (Marine/Transition) | ano_todo | random_forest_d5 | 268 | 1,382.0 | 31.1 | -2.5 | +20.0 |
| hood_river | Columbia Gorge (Marine/Transition) | verao_critico | baseline_mes_per_capita | 89 | 2,789.2 | 47.0 | +41.8 | — |
| hood_river | Columbia Gorge (Marine/Transition) | verao_critico | ridge_cv | 89 | 2,724.6 | 49.6 | +46.5 | +2.3 |
| hood_river | Columbia Gorge (Marine/Transition) | verao_critico | random_forest_d5 | 89 | 2,007.9 | 31.0 | +2.0 | +28.0 |
| roseburg | Southern Oregon (Umpqua Valley) | ano_todo | baseline_mes_per_capita | 358 | 2,826.5 | 15.8 | -5.4 | — |
| roseburg | Southern Oregon (Umpqua Valley) | ano_todo | ridge_cv | 358 | 4,968.4 | 28.5 | -28.0 | -75.8 |
| roseburg | Southern Oregon (Umpqua Valley) | ano_todo | random_forest_d5 | 358 | 4,711.4 | 24.9 | -12.2 | -66.7 |
| roseburg | Southern Oregon (Umpqua Valley) | verao_critico | baseline_mes_per_capita | 119 | 3,682.2 | 14.9 | +11.6 | — |
| roseburg | Southern Oregon (Umpqua Valley) | verao_critico | ridge_cv | 119 | 5,613.9 | 21.7 | -20.2 | -52.5 |
| roseburg | Southern Oregon (Umpqua Valley) | verao_critico | random_forest_d5 | 119 | 7,190.2 | 27.7 | -1.6 | -95.3 |

## 4. Explicabilidade e Estudo de Ablação (`RidgeCV`)

Modelo final treinado nas `2456` linhas limpas das 8 cidades (`alpha=7.9433`, `smearing=1.0445`):

| variavel | coef_padronizado | coef_escala_original | impacto_pct_por_1_dp | interpretacao |
| --- | ---: | ---: | ---: | --- |
| log_populacao | +0.5349 | +0.68879 | +70.73 | +1% população ≈ +0.689% demanda |
| temp_max_media_c | +0.1745 | +0.01954 | +19.06 | +1 unid. ≈ +1.97% demanda |
| dias_acima_32c | +0.1269 | +0.02351 | +13.54 | +1 unid. ≈ +2.38% demanda |
| mes_cos | -0.0891 | -0.12602 | -8.52 | +1 unid. ≈ -11.84% demanda |
| mes_sin | -0.0795 | -0.11242 | -7.64 | +1 unid. ≈ -10.63% demanda |
| ano_centrado | -0.0657 | -0.00754 | -6.36 | +1 unid. ≈ -0.75% demanda |
| precipitacao_mm | -0.0324 | -0.00051 | -3.19 | +1 unid. ≈ -0.05% demanda |

### 4.1 Ablação por bloco de features

| validacao | recorte | variante | mae_m3_dia | mape_pct | delta_mae_vs_completo_pct | delta_mape_vs_completo_pp |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| temporal_holdout | ano_todo | completo | 2,138.9 | 21.6 | +0.0 | +0.0 |
| temporal_holdout | verao_critico | completo | 2,851.9 | 18.5 | +0.0 | +0.0 |
| loco | ano_todo | completo | 2,845.9 | 33.3 | +0.0 | +0.0 |
| loco | verao_critico | completo | 4,191.0 | 30.8 | +0.0 | +0.0 |
| the_dalles_pre_google | ano_todo | completo | 4,382.1 | 30.1 | +0.0 | +0.0 |
| the_dalles_pre_google | verao_critico | completo | 5,109.6 | 30.0 | +0.0 | +0.0 |
| the_dalles_com_google_subtraido | ano_todo | completo | 3,127.4 | 29.3 | +0.0 | +0.0 |
| the_dalles_com_google_subtraido | verao_critico | completo | 4,248.1 | 29.8 | +0.0 | +0.0 |
| temporal_holdout | ano_todo | sem_clima | 2,498.2 | 25.0 | +16.8 | +3.3 |
| temporal_holdout | verao_critico | sem_clima | 3,714.6 | 22.8 | +30.3 | +4.3 |
| loco | ano_todo | sem_clima | 3,043.5 | 36.0 | +6.9 | +2.7 |
| loco | verao_critico | sem_clima | 4,582.4 | 34.6 | +9.3 | +3.8 |
| the_dalles_pre_google | ano_todo | sem_clima | 4,343.5 | 30.1 | -0.9 | -0.0 |
| the_dalles_pre_google | verao_critico | sem_clima | 4,515.4 | 23.4 | -11.6 | -6.6 |
| the_dalles_com_google_subtraido | ano_todo | sem_clima | 2,783.0 | 28.2 | -11.0 | -1.1 |
| the_dalles_com_google_subtraido | verao_critico | sem_clima | 2,935.2 | 21.2 | -30.9 | -8.6 |
| temporal_holdout | ano_todo | sem_sazonalidade_calendario | 2,145.0 | 21.5 | +0.3 | -0.2 |
| temporal_holdout | verao_critico | sem_sazonalidade_calendario | 2,862.0 | 17.8 | +0.4 | -0.7 |
| loco | ano_todo | sem_sazonalidade_calendario | 2,839.3 | 32.8 | -0.2 | -0.5 |
| loco | verao_critico | sem_sazonalidade_calendario | 4,191.1 | 29.8 | +0.0 | -1.0 |
| the_dalles_pre_google | ano_todo | sem_sazonalidade_calendario | 4,288.6 | 29.1 | -2.1 | -1.0 |
| the_dalles_pre_google | verao_critico | sem_sazonalidade_calendario | 5,264.9 | 31.1 | +3.0 | +1.1 |
| the_dalles_com_google_subtraido | ano_todo | sem_sazonalidade_calendario | 3,119.1 | 29.0 | -0.3 | -0.3 |
| the_dalles_com_google_subtraido | verao_critico | sem_sazonalidade_calendario | 4,364.5 | 30.4 | +2.7 | +0.6 |
| temporal_holdout | ano_todo | sem_demografia | 4,341.6 | 57.7 | +103.0 | +36.0 |
| temporal_holdout | verao_critico | sem_demografia | 6,428.9 | 60.3 | +125.4 | +41.9 |
| loco | ano_todo | sem_demografia | 5,559.5 | 72.9 | +95.3 | +39.6 |
| loco | verao_critico | sem_demografia | 8,458.4 | 69.4 | +101.8 | +38.6 |
| the_dalles_pre_google | ano_todo | sem_demografia | 5,055.8 | 35.9 | +15.4 | +5.8 |
| the_dalles_pre_google | verao_critico | sem_demografia | 7,466.2 | 48.2 | +46.1 | +18.2 |
| the_dalles_com_google_subtraido | ano_todo | sem_demografia | 4,143.8 | 36.3 | +32.5 | +6.9 |
| the_dalles_com_google_subtraido | verao_critico | sem_demografia | 6,364.4 | 43.0 | +49.8 | +13.2 |
| temporal_holdout | ano_todo | sem_tendencia | 2,496.3 | 26.8 | +16.7 | +5.1 |
| temporal_holdout | verao_critico | sem_tendencia | 3,715.5 | 23.9 | +30.3 | +5.5 |
| loco | ano_todo | sem_tendencia | 2,896.8 | 33.7 | +1.8 | +0.5 |
| loco | verao_critico | sem_tendencia | 4,274.3 | 31.4 | +2.0 | +0.6 |
| the_dalles_pre_google | ano_todo | sem_tendencia | 4,676.3 | 32.0 | +6.7 | +1.9 |
| the_dalles_pre_google | verao_critico | sem_tendencia | 5,018.7 | 27.6 | -1.8 | -2.4 |
| the_dalles_com_google_subtraido | ano_todo | sem_tendencia | 3,303.9 | 31.5 | +5.6 | +2.2 |
| the_dalles_com_google_subtraido | verao_critico | sem_tendencia | 4,978.8 | 35.1 | +17.2 | +5.3 |
| temporal_holdout | ano_todo | so_demografia_e_clima | 2,542.5 | 27.0 | +18.9 | +5.4 |
| temporal_holdout | verao_critico | so_demografia_e_clima | 3,803.8 | 23.7 | +33.4 | +5.3 |
| loco | ano_todo | so_demografia_e_clima | 2,892.2 | 33.3 | +1.6 | +0.0 |
| loco | verao_critico | so_demografia_e_clima | 4,285.1 | 30.4 | +2.2 | -0.4 |
| the_dalles_pre_google | ano_todo | so_demografia_e_clima | 4,577.0 | 31.0 | +4.4 | +0.9 |
| the_dalles_pre_google | verao_critico | so_demografia_e_clima | 5,111.3 | 28.3 | +0.0 | -1.7 |
| the_dalles_com_google_subtraido | ano_todo | so_demografia_e_clima | 3,382.7 | 32.0 | +8.2 | +2.7 |
| the_dalles_com_google_subtraido | verao_critico | so_demografia_e_clima | 5,182.3 | 36.1 | +22.0 | +6.3 |

**Leitura crítica para transferência ao Hemisfério Sul (Eldorado do Sul):** no conjunto completo, `mes_sin` e `mes_cos` estão ancorados no calendário do Hemisfério Norte (verão em julho). Ao remover `mes_sin`/`mes_cos` (`sem_sazonalidade_calendario`) no verão crítico, o MAE muda `+0.0%` em `loco`, `+3.0%` em `the_dalles_pre_google` e `+2.7%` em `the_dalles_com_google_subtraido`. Para aplicar o modelo a uma cidade do Hemisfério Sul sem deslocar o calendário em 6 meses, o Bloco C deve usar a versão puramente climática/demográfica ou deslocar o mês em +6 ao calcular `mes_sin`/`mes_cos`, além de ancorar o nível no consumo per capita local.

## 5. Margem Conservadora P90 e Cobertura Empírica em The Dalles

Convenção de sinal: `residuo_m3_dia = y_real - y_pred` (positivo = cidade consumiu **mais** do que o modelo previu). A demanda conservadora para a Ficha Técnica usa o fator multiplicativo `Demanda_P90 = y_pred * fator_p90` (`razao_real_previsto = y_real / y_pred`).

| validacao | recorte | n | p50_residuo_m3_dia | p90_residuo_m3_dia | p90_residuo_mgd | fator_p80 | fator_p90 | fator_p95 | margem_p90_pct | cobertura_interna_pct |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| temporal_cv | ano_todo | 2017 | -512.4 | +4,022.9 | +1.06 | 1.251 | 1.433 | 1.603 | +43.3 | 90.0 |
| temporal_cv | verao_critico | 678 | -106.5 | +5,139.9 | +1.36 | 1.275 | 1.419 | 1.549 | +41.9 | 90.0 |
| temporal_cv | inverno | 501 | -25.5 | +3,691.5 | +0.98 | 1.360 | 1.603 | 1.850 | +60.3 | 90.0 |
| temporal_holdout | ano_todo | 188 | -260.8 | +3,880.6 | +1.03 | 1.256 | 1.433 | 1.553 | +43.3 | 89.9 |
| temporal_holdout | verao_critico | 61 | -660.1 | +3,739.7 | +0.99 | 1.170 | 1.290 | 1.354 | +29.0 | 90.2 |
| temporal_holdout | inverno | 48 | +559.2 | +4,425.3 | +1.17 | 1.483 | 1.642 | 1.716 | +64.2 | 89.6 |
| loco | ano_todo | 2456 | -233.8 | +5,083.9 | +1.34 | 1.453 | 1.720 | 1.942 | +72.0 | 90.0 |
| loco | verao_critico | 817 | +161.8 | +6,177.8 | +1.63 | 1.473 | 1.815 | 2.093 | +81.5 | 90.0 |
| loco | inverno | 613 | +288.4 | +5,008.9 | +1.32 | 1.658 | 1.867 | 2.078 | +86.7 | 89.9 |
| the_dalles_pre_google | ano_todo | 109 | +1,916.3 | +9,270.8 | +2.45 | 1.650 | 2.006 | 2.588 | +100.6 | 89.9 |
| the_dalles_pre_google | verao_critico | 34 | -927.0 | +9,122.3 | +2.41 | 1.320 | 1.599 | 1.791 | +59.9 | 88.2 |
| the_dalles_pre_google | inverno | 28 | +3,032.8 | +11,231.7 | +2.97 | 2.415 | 2.839 | 3.497 | +183.9 | 89.3 |
| the_dalles_com_google_subtraido | ano_todo | 82 | +302.8 | +4,467.5 | +1.18 | 1.309 | 1.591 | 1.754 | +59.1 | 89.0 |
| the_dalles_com_google_subtraido | verao_critico | 28 | -3,286.3 | +3,137.6 | +0.83 | 1.092 | 1.202 | 1.253 | +20.2 | 89.3 |
| the_dalles_com_google_subtraido | inverno | 20 | +2,449.5 | +5,811.1 | +1.54 | 1.706 | 1.983 | 2.090 | +98.3 | 90.0 |
| the_dalles_limpo_combinado | ano_todo | 191 | +1,294.4 | +7,736.4 | +2.04 | 1.532 | 1.848 | 2.163 | +84.8 | 90.1 |
| the_dalles_limpo_combinado | verao_critico | 62 | -1,679.5 | +5,928.3 | +1.57 | 1.184 | 1.321 | 1.623 | +32.1 | 88.7 |
| the_dalles_limpo_combinado | inverno | 48 | +2,804.6 | +9,141.3 | +2.41 | 1.979 | 2.462 | 3.058 | +146.2 | 89.6 |

### 5.1 Teste de cobertura externa em The Dalles (fatores calibrados só nas 8 cidades)

| validacao | recorte | fator_p90 | cobertura_td_pre_google_ano_pct | cobertura_td_pre_google_verao_pct | cobertura_td_com_google_ano_pct | cobertura_td_com_google_verao_pct |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| temporal_cv | ano_todo | 1.433 | 69.7 | 82.4 | 86.6 | 100.0 |
| temporal_cv | verao_critico | 1.419 | 69.7 | 82.4 | 86.6 | 100.0 |
| loco | ano_todo | 1.720 | 81.7 | 91.2 | 93.9 | 100.0 |
| loco | verao_critico | 1.815 | 84.4 | 94.1 | 95.1 | 100.0 |

Nota: em `temporal_cv` (`ano_todo`), o fator P90 (`×1.433`) reflete erro intra-cidade (onde a média histórica da cidade seria conhecida) e subestima a incerteza de transferir para uma cidade nova; já o fator calibrado em `loco` (`×1.720` ano todo / `×1.815` verão) incorpora a variabilidade entre cidades e é a escolha recomendada quando não há calibração local prévia.

## 6. Limitações e Contrato de Uso para `src/ficha_tecnica.py`

1. **Transferência de nível vs. forma (Oregon → Brasil):** as 8 cidades do Oregon têm consumo mediano de `405` a `1.117 L/hab/dia` (com `Burns` chegando a `~1.506 L/hab/dia` médios), muito acima do padrão brasileiro (`~150 L/hab/dia`). O modelo transfere **sensibilidade climática e forma sazonal**, não o nível absoluto de outro país — para Eldorado do Sul, ancorar o nível em SNIS/Corsan.
2. **Distorção de inverno em The Dalles (ASR):** entre dez–fev, a captação inclui recarga de aquífero; o desempenho representativo da demanda urbana está no recorte `verao_critico` (jun–set).
3. **Autocorrelação serial e tamanho da amostra espacial:** as 2.456 linhas pertencem a apenas 8 cidades; erros de cidade nova (`loco`) dominam a incerteza total frente aos erros temporais.
4. **Uso do artefato salvo (`reports/modelo1_ridge_demanda_cidade.joblib`):**
   - Carregar `art = joblib.load('reports/modelo1_ridge_demanda_cidade.joblib')`.
   - Calcular `ano_centrado = ano + (mes_num - 1)/12 - art['ano_ref']`.
   - Prever `demanda_m3_dia = art['smearing_duan'] * np.exp(art['pipeline'].predict(X[art['features']]))`.
   - Aplicar margem P90 correspondente (ex.: `art['p90_fatores']['loco_verao_critico']` quando aplicável a cidade sem histórico).
