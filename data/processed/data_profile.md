# Relatório de Qualidade e Auditoria — Etapa 1 (ETL)

Este relatório foi gerado automaticamente por `src/etl.py` a partir dos arquivos reais processados em `data/processed/`.

## 1. Resumo Executivo

| Métrica | Valor | Meta / Critério |
|---|---|---|
| Total de linhas em `panel_cidades.csv` | **2,804** | Cidades limpas + The Dalles separado |
| Linhas limpas para treino (`linha_limpa_treino = True`) | **2,456** | Meta > 1.200 linhas reais |
| Quantidade de cidades limpas (sem data center) | **8** | Meta de 6 a 8 cidades |
| Linhas de validação externa (`The Dalles`, WY 1997–2025) | **348** | Mantida separada do treino |
| — `pre_google` (`1996-10` a `2005-12`) | 111 | Referência pré-Google |
| — `google_sem_hidrometro` (`2006-01` a `2017-10`) | 142 | Lacuna pública (`demanda_cidade_sem_dc = NaN`) |
| — `com_google_subtraido` (`2017-11` a `2024-09`) | 83 | `OWRD - Hidrômetros Google` |
| — `wy2025_verificar` (`2024-10` a `2025-09`) | 12 | Sinalizada com `flag_verificar = True` |
| Linhas das 8 cidades sinalizadas/excluídas para auditoria | **520** | Salvas em `panel_cidades_auditoria_excluidas.csv` |
| Linhas em `wue_benchmarks.csv` (aba `WUE`) | **35** | Exact match com planilha de benchmarks (35 linhas) |

## 2. Cobertura e Estatísticas por Cidade

| Cidade | Região Climática | Relatórios OWRD | Período Limpo | Meses Limpos | Meses Excluídos | População (Mín–Máx) | Demanda Média (m³/dia) | Mediana Per Capita (L/hab/dia) | Razão Verão/Inverno (Jul–Ago / Dez–Fev) | Estação NOAA Primária (Fallback) | % Fallback NOAA |
|---|---|---|---|---:|---:|---|---:|---:|---:|---|---:|
| **Hood River** | Columbia Gorge (Marine/Transition) | `11580` | 1997-10 a 2025-07 | 268 | 104 | 5,276–8,385 | 4,860.3 | 614.8 | 2.43× | `USC00354003 (sem fallback)` | 0.0% |
| **Grants Pass** | Southern Oregon (Rogue Valley) | `11530` | 1994-10 a 2025-09 | 360 | 12 | 21,305–39,411 | 21,886.8 | 539.5 | 3.08× | `USC00353445 (USW00024225)` | 30.8% |
| **Roseburg** | Southern Oregon (Umpqua Valley) | `12080` | 1994-10 a 2025-09 | 358 | 14 | 19,505–23,826 | 18,522.9 | 718.1 | 2.16× | `USW00024231 (USC00357331)` | 11.7% |
| **Ashland** | Southern Oregon (Rogue Valley) | `11089` | 1994-10 a 2025-09 | 276 | 96 | 17,958–21,542 | 12,028.1 | 477.2 | 2.81× | `USC00350304 (USW00024225)` | 2.2% |
| **Dallas** | Mid-Willamette Valley | `11339` | 1994-10 a 2025-09 | 276 | 96 | 10,857–17,902 | 9,445.9 | 516.0 | 2.29× | `USC00352112 (USW00024232)` | 13.8% |
| **Cottage Grove** | South Willamette Valley | `11316` | 2008-10 a 2025-09 | 204 | 168 | 9,545–10,887 | 5,175.7 | 404.6 | 2.41× | `USC00351897 (USW00024221)` | 1.5% |
| **Baker City** | Eastern Oregon (Semi-Arid Plateau) | `11130, 24393` | 1994-10 a 2025-09 | 347 | 25 | 9,664–10,241 | 9,319.7 | 755.6 | 3.66× | `USW00024130 (sem fallback)` | 0.0% |
| **Burns** | Eastern Oregon (High Desert) | `11213, 11214, 11215, 11216, 11217` | 1994-10 a 2025-09 | 367 | 5 | 2,689–3,056 | 4,243.8 | 1,116.9 | 3.32× | `USW00094185 (sem fallback)` | 0.0% |
| **The Dalles** | Columbia Gorge (Semi-Arid) | `11 pontos (planilha v4)` | 1996-10 a 2025-09 (194 limpos + 12 VERIFICAR; 142 s/ hidrômetro) | 206 | 142 | 11,321–16,014 | 12,988.0 | 853.0 | 1.71× | `USW00024219 (sem fallback)` | 0.0% |

## 3. Auditoria de Unidades OWRD e Fatores de Conversão

Todas as captações foram normalizadas **linha a linha** (ano hídrico a ano hídrico) antes da soma entre pontos de captação, usando os dias reais de cada mês do calendário (`calendar.monthrange`):

- `1 galão (EUA) = 3,785411784 litros = 0,003785411784 m³` (`1 MG = 3.785,411784 m³`)
- `M` (Million Gallons) -> `× 1.0 MG`
- `K` (Thousand Gallons) -> `× 1e-3 MG`
- `G` (Gallons) -> `× 1e-6 MG`
- `A` / `AF` (Acre-Feet) -> `× 0.325851429 MG` *(nota: quando o código `A` apareceu rotulado erroneamente sobre volumes de ~1.000 MG em Dallas WY 2004 e WY 2006, a anomalia anual excluiu os dois anos automaticamente)*
- `C` / `CF` (Cubic Feet) -> `× 7.48051948e-6 MG` | `CCF` -> `× 7.48051948e-4 MG` | `MCF` -> `× 7.48051948 MG`

| Cidade | Códigos de Unidade OWRD Observados (1995–2025) |
|---|---|
| Hood River | Bruto: `G, K` — Limpo: `G, K` |
| Grants Pass | Bruto: `G, M` — Limpo: `G, M` |
| Roseburg | Bruto: `G, M` — Limpo: `G, M` |
| Ashland | Bruto: `M` — Limpo: `M` |
| Dallas | Bruto: `A, M` — Limpo: `M` |
| Cottage Grove | Bruto: `M` — Limpo: `M` |
| Baker City | Bruto: `G, M` — Limpo: `G, M` |
| Burns | Bruto: `G` — Limpo: `G` |

## 4. Auditoria de Nulos por Grupo de Uso

| Coluna | Nulos no Treino Limpo (`8 cidades`) | % | Nulos em The Dalles (`348 meses`) | % | Motivo Esperado |
|---|---:|---:|---:|---:|---|
| `captacao_total_m3_dia` | 0 | 0.0% | 0 | 0.0% | Captação bruta OWRD |
| `google_m3_dia` | 0 | 0.0% | 142 | 40.8% | Esperado apenas na lacuna `2006-01..2017-10` de The Dalles |
| `demanda_cidade_sem_dc_m3_dia` | 0 | 0.0% | 142 | 40.8% | Esperado apenas na lacuna `2006-01..2017-10` de The Dalles |
| `populacao` | 0 | 0.0% | 0 | 0.0% | US Census PEP 1994–2025 completo |
| `litros_per_capita_dia` | 0 | 0.0% | 142 | 40.8% | Derivado de `demanda_cidade_sem_dc_m3_dia` |
| `temp_media_c` | 0 | 0.0% | 3 | 0.9% | NOAA GSOM + fallback mesma bacia |
| `temp_max_media_c` | 0 | 0.0% | 3 | 0.9% | NOAA GSOM + fallback mesma bacia |
| `temp_min_media_c` | 0 | 0.0% | 3 | 0.9% | NOAA GSOM + fallback mesma bacia |
| `precipitacao_mm` | 0 | 0.0% | 4 | 1.1% | NOAA GSOM + fallback mesma bacia |
| `dias_acima_32c` | 0 | 0.0% | 3 | 0.9% | NOAA GSOM DX90 + fallback mesma bacia |

## 5. Log de Anomalias e Exclusões (Auditabilidade 100%)

Total de meses das 8 cidades no intervalo WY 1995–2025 excluídos do conjunto limpo (`linha_limpa_treino = False`): **520 meses** (salvos integralmente em `data/processed/panel_cidades_auditoria_excluidas.csv`).

| Cidade | Motivo de Exclusão | Meses Excluídos | Anos Hídricos Afetados |
|---|---|---:|---|
| Ashland | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual` | 96 | 1996, 1997, 1998, 1999, 2007, 2009, 2010, 2011 |
| Baker City | `ano_flat_ou_incompleto;anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 2 | 2005 |
| Baker City | `anomalia_anual` | 12 | 1999 |
| Baker City | `clima_faltante` | 1 | 2001 |
| Baker City | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 10 | 2005 |
| Burns | `clima_faltante` | 5 | 1995, 1996 |
| Cottage Grove | `ano_flat_ou_incompleto;anomalia_anual` | 24 | 1995, 1996, 1997, 1998, 2002, 2007 |
| Cottage Grove | `ano_flat_ou_incompleto;anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 24 | 1995, 1996, 1997, 1998, 2002 |
| Cottage Grove | `ano_flat_ou_incompleto;anomalia_anual;outlier_mensal_3_5x` | 11 | 1995, 1996, 1997, 1998, 2002 |
| Cottage Grove | `anomalia_anual` | 51 | 1999, 2000, 2001, 2003, 2004, 2005, 2006, 2008 |
| Cottage Grove | `anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 19 | 1999, 2000, 2001, 2003, 2005 |
| Cottage Grove | `anomalia_anual;outlier_mensal_3_5x` | 26 | 1999, 2000, 2001, 2003, 2004, 2005, 2006, 2008 |
| Cottage Grove | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 13 | 1995, 1996, 1997, 1998, 2002, 2007 |
| Dallas | `anomalia_anual` | 24 | 2004, 2006 |
| Dallas | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual` | 72 | 1996, 1997, 1998, 1999, 2000, 2007 |
| Grants Pass | `ano_flat_ou_incompleto;anomalia_anual;outlier_10x;outlier_mensal_3_5x` | 12 | 1997 |
| Hood River | `anomalia_anual` | 12 | 1995, 1996, 1997, 2013 |
| Hood River | `anomalia_anual;clima_faltante` | 10 | 2013 |
| Hood River | `anomalia_anual;outlier_mensal_3_5x` | 26 | 1995, 1996, 1997, 2013 |
| Hood River | `clima_faltante` | 32 | 2005, 2011, 2012, 2014, 2016, 2017, 2018, 2019, 2025 |
| Hood River | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual` | 23 | 2009, 2010 |
| Hood River | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual;clima_faltante` | 1 | 2010 |
| Roseburg | `clima_faltante` | 2 | 2025 |
| Roseburg | `valor_zero_ou_nulo;ano_flat_ou_incompleto;anomalia_anual` | 12 | 2009 |

> **Nota sobre The Dalles (`WY 1989–1996`)**: Os primeiros 8 anos hídricos (`1988-10` a `1996-09`, marcados como `SUSPEITO` na planilha auditada v3/v4 por registrarem ~2× o volume do Plano Diretor de 2006) permanecem fora de `panel_cidades.csv`, preservando exatamente os 348 meses oficiais (`1996-10` a `2025-09`).

## 6. Reconciliação de The Dalles vs. `dados_projeto_datacenters_agua_v4_correcoes.xlsx`

Conferência ano a ano (`ano_hidrico` 2018–2025) entre o painel gerado e a aba `Serie_anual_cidade` da planilha auditada v4:

| Ano Hídrico | Captação ETL (MG) | Captação v4 (MG) | Google ETL (MG) | Google v4 (MG) | Resto Cidade ETL (MG) | Resto Cidade v4 (MG) | Δ Máx Abs (MG) | Status |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2018 | 1327.00 | 1327.00 | 166.720 | 166.720 | 1072.680 (11m) | 1160.280 | 0.0000 | Esperado: `2017-10` (87,60 MG) anterior ao 1º hidrômetro Google (`2017-11`) |
| 2019 | 1332.20 | 1332.20 | 222.725 | 222.725 | 1109.475 | 1109.475 | 0.0000 | OK (reconciliado) |
| 2020 | 1343.80 | 1343.80 | 263.503 | 263.503 | 1080.297 | 1080.297 | 0.0000 | OK (reconciliado) |
| 2021 | 1602.80 | 1602.80 | 337.160 | 337.160 | 1265.640 | 1265.640 | 0.0000 | OK (reconciliado) |
| 2022 | 1492.80 | 1492.80 | 346.065 | 346.065 | 1146.735 | 1146.735 | 0.0000 | OK (reconciliado) |
| 2023 | 1446.80 | 1446.80 | 385.385 | 385.385 | 1061.415 | 1061.415 | 0.0000 | OK (reconciliado) |
| 2024 | 1672.30 | 1672.30 | 407.314 | 407.314 | 1264.986 | 1264.986 | 0.0000 | OK (reconciliado) |
| 2025 | 2012.40 | 2012.40 | 550.779 | 550.779 | 1461.621 | 1461.621 | 0.0000 | `VERIFICAR` (Mill Creek ~0 / Dog River dobrou) |

- **Conferência Hood River WY 2024 (`11580`)**: `494.3 MG` (referência esperada no `CONTEXTO_PROJETO.md`: `494,3 MG`).

## 7. Resumo dos Benchmarks WUE (`wue_benchmarks.csv`)

- **Registros extraídos da aba `WUE`:** `35` linhas × `24` colunas (sem imputação).
- **Publicadores:** Amazon Web Services, Digital Realty, Equinix, European Commission, Google, Meta, Microsoft.
- **Faixa de `wue_l_per_kwh` informado (35 registros numéricos):** mínimo `0.020 L/kWh`, mediana `0.180 L/kWh`, máximo `2.850 L/kWh`.

## 8. Contrato para a Etapa 2 (`src/train.py`)

- **Treino / CV sem vazamento:** filtrar `linha_limpa_treino == True` (usando apenas `uso_no_modelo == 'treino_cidade_limpa'`, nunca misturar The Dalles no treino).
- **Alvo:** `log_demanda_m3_dia` (ou `litros_per_capita_dia`) usando `temp_max_media_c`, `precipitacao_mm`, `dias_acima_32c`, `log_populacao`, `mes_sin`, `mes_cos` e tendência temporal.
- **Validação externa em The Dalles:** filtrar `cidade_id == 'the_dalles'` e avaliar separadamente `periodo_the_dalles == 'pre_google'` (`1996-10..2005-12`) e `'com_google_subtraido'` (`2017-11..2024-09`), mantendo `wy2025_verificar` e `google_sem_hidrometro` fora da métrica principal.
