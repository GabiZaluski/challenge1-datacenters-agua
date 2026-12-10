# Relatório de Validação — Modelo 2: Fator Sazonal de Data Centers (v6)

Gerado automaticamente por `src/relatorio_validacao.py` a partir de `reports/metricas_validacao_v6.csv` e `reports/metricas_por_regime_v6.csv`.

---

## 1. Resumo Executivo e Auditoria de Entrada

- **Fonte harmonizada:** `data/processed/panel_datacenters_sazonal.csv` (clima Open-Meteo padronizado para todos os grupos: `2484` linhas brutas → **`1723` linhas usáveis**, zero nulos nas features).
- **Separação sem vazamento:**
  - **Virgínia (`virginia_pw`, treino):** `1507` linhas (`54` instalações).
  - **The Dalles (`the_dalles`, treino):** `156` linhas (`columbia_rd, taylor_lake`).
  - **Loudoun (`loudoun_agregado`, validação externa):** `60` linhas (nunca entra no treino).
- **Correções da v6 (Issues #1 e #2):**
  - Bug de filtro de reforma corrigido (`columbiard` → `columbia_rd` + `flag_reforma == False`): **`19` linhas barradas** (2025/2026) e **`0` no treino**.
  - Removida a variável circular `wue_evaporative` de todas as listas de features.
  - Features harmonizadas: ``temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos``.
  - Features puramente climáticas (sem calendário do Hemisfério Norte): ``temperature_mean`, `temp_mean_sq`, `temperature_max`, `hot_days`, `precipitation_sum``.
- **Destaque na validação externa (Loudoun, 60 meses):** o menor MAE entre modelos de ML foi de **`0.2594`** (`regressao_linear` em `dalles_para_loudoun`, ganho de `-10.2%` vs. média do mês e `+40.6%` vs. constante 1).

---

## 2. Como Ler as Métricas

- **MAE** e **RMSE** estão na escala do **fator sazonal** (`1.0` = média anual da própria instalação; ex.: `1.30` = mês consome 30% acima da média anual).
- **Ganho vs média do mês:** positivo = modelo supera a média histórica do mesmo mês no conjunto de treino; negativo = pior que esse baseline.
- **Ganho vs constante 1:** positivo = modelo captura sazonalidade melhor do que assumir consumo plano o ano inteiro.

---

## 3. Validações Internas e Entre Climas

### 3.1 Validações Internas (Temporal e Instalação Nova via `GroupKFold` por `site_id`)

#### `virginia_temporal` *(regime avaliado: `todos`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.6266 | 0.8777 | — | +18.1% | 871 | 636 | baseline |
| `regressao_linear` | 0.5794 | 0.8398 | +7.5% | +24.3% | 871 | 636 | melhor |
| `ridge_cv` | 0.5794 | 0.8397 | +7.5% | +24.3% | 871 | 636 | melhor |
| `random_forest` | 0.6290 | 0.9091 | -0.4% | +17.8% | 871 | 636 | empate |
| `baseline_constante_1` | 0.7652 | 1.0689 | -22.1% | — | 871 | 636 | pior |

#### `virginia_instalacao_nova` *(regime avaliado: `todos`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.5651 | 0.7715 | — | +29.6% | 1507 | 1507 | baseline |
| `regressao_linear` | 0.5518 | 0.7647 | +2.4% | +31.3% | 1507 | 1507 | melhor |
| `ridge_cv` | 0.5520 | 0.7646 | +2.3% | +31.3% | 1507 | 1507 | melhor |
| `random_forest` | 0.5158 | 0.7141 | +8.7% | +35.8% | 1507 | 1507 | melhor |
| `baseline_constante_1` | 0.8030 | 1.0966 | -42.1% | — | 1507 | 1507 | pior |

#### `dalles_campus_novo` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.0971 | 0.1270 | — | +63.7% | 156 | 156 | baseline |
| `regressao_linear` | 0.0969 | 0.1285 | +0.2% | +63.8% | 156 | 156 | empate |
| `ridge_cv` | 0.0958 | 0.1267 | +1.4% | +64.3% | 156 | 156 | melhor |
| `random_forest` | 0.1007 | 0.1284 | -3.7% | +62.4% | 156 | 156 | pior |
| `baseline_constante_1` | 0.2679 | 0.3158 | -175.8% | — | 156 | 156 | pior |


### 3.2 Transferência Entre Climas (The Dalles ↔ Virgínia)

#### `dalles_para_virginia_todos` *(regime avaliado: `todos`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.6995 | 0.9489 | — | +12.9% | 156 | 1507 | baseline |
| `regressao_linear` | 0.6918 | 0.9392 | +1.1% | +13.8% | 156 | 1507 | melhor |
| `ridge_cv` | 0.6950 | 0.9408 | +0.6% | +13.4% | 156 | 1507 | empate |
| `random_forest` | 0.7018 | 0.9368 | -0.3% | +12.6% | 156 | 1507 | empate |
| `baseline_constante_1` | 0.8030 | 1.0966 | -14.8% | — | 156 | 1507 | pior |

#### `dalles_para_virginia_continuo` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.3448 | 0.5182 | — | +21.3% | 156 | 226 | baseline |
| `regressao_linear` | 0.3409 | 0.5201 | +1.1% | +22.1% | 156 | 226 | melhor |
| `ridge_cv` | 0.3411 | 0.5201 | +1.1% | +22.1% | 156 | 226 | melhor |
| `random_forest` | 0.3438 | 0.5155 | +0.3% | +21.5% | 156 | 226 | empate |
| `baseline_constante_1` | 0.4379 | 0.6010 | -27.0% | — | 156 | 226 | pior |

#### `virginia_todos_para_dalles` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.4503 | 0.5696 | — | -68.1% | 1507 | 156 | baseline |
| `regressao_linear` | 0.4387 | 0.5708 | +2.6% | -63.8% | 1507 | 156 | melhor |
| `ridge_cv` | 0.4333 | 0.5616 | +3.8% | -61.7% | 1507 | 156 | melhor |
| `random_forest` | 0.3342 | 0.3809 | +25.8% | -24.8% | 1507 | 156 | melhor |
| `baseline_constante_1` | 0.2679 | 0.3158 | +40.5% | — | 1507 | 156 | melhor |

#### `virginia_continuo_para_dalles` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.1413 | 0.1812 | — | +47.2% | 226 | 156 | baseline |
| `regressao_linear` | 0.0909 | 0.1181 | +35.7% | +66.1% | 226 | 156 | melhor |
| `ridge_cv` | 0.0849 | 0.1111 | +39.9% | +68.3% | 226 | 156 | melhor |
| `random_forest` | 0.1400 | 0.1821 | +0.9% | +47.7% | 226 | 156 | empate |
| `baseline_constante_1` | 0.2679 | 0.3158 | -89.6% | — | 226 | 156 | pior |


---

## 4. Validação Externa em Loudoun (60 meses nunca vistos)

Loudoun (`loudoun_water`, 2019–2023) tem comportamento `continuo_moderado` (razão verão/inverno mediana `2,68×`). Comparar modelos treinados em **todos os regimes misturados** vs. apenas em **`continuo_moderado`** mostra o impacto direto da heterogeneidade da Virgínia:

#### `dalles_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.2354 | 0.2887 | — | +46.1% | 156 | 60 | baseline |
| `regressao_linear` | 0.2594 | 0.3294 | -10.2% | +40.6% | 156 | 60 | pior |
| `ridge_cv` | 0.2602 | 0.3280 | -10.5% | +40.4% | 156 | 60 | pior |
| `random_forest` | 0.2728 | 0.3290 | -15.9% | +37.5% | 156 | 60 | pior |
| `baseline_constante_1` | 0.4368 | 0.5114 | -85.6% | — | 156 | 60 | pior |

#### `virginia_todos_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.5155 | 0.6815 | — | -18.0% | 1507 | 60 | baseline |
| `regressao_linear` | 0.5153 | 0.6646 | +0.0% | -18.0% | 1507 | 60 | empate |
| `ridge_cv` | 0.5105 | 0.6574 | +1.0% | -16.9% | 1507 | 60 | empate |
| `random_forest` | 0.4883 | 0.6477 | +5.3% | -11.8% | 1507 | 60 | melhor |
| `baseline_constante_1` | 0.4368 | 0.5114 | +15.3% | — | 1507 | 60 | melhor |

#### `virginia_continuo_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.3064 | 0.3539 | — | +29.9% | 226 | 60 | baseline |
| `regressao_linear` | 0.2946 | 0.3531 | +3.9% | +32.6% | 226 | 60 | melhor |
| `ridge_cv` | 0.2821 | 0.3423 | +7.9% | +35.4% | 226 | 60 | melhor |
| `random_forest` | 0.2726 | 0.3431 | +11.0% | +37.6% | 226 | 60 | melhor |
| `baseline_constante_1` | 0.4368 | 0.5114 | -42.6% | — | 226 | 60 | pior |

#### `combinado_continuo_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.2694 | 0.3201 | — | +38.3% | 382 | 60 | baseline |
| `regressao_linear` | 0.2764 | 0.3351 | -2.6% | +36.7% | 382 | 60 | pior |
| `ridge_cv` | 0.2754 | 0.3344 | -2.2% | +37.0% | 382 | 60 | pior |
| `random_forest` | 0.2682 | 0.3280 | +0.4% | +38.6% | 382 | 60 | empate |
| `baseline_constante_1` | 0.4368 | 0.5114 | -62.2% | — | 382 | 60 | pior |

#### `combinado_continuo_clima_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.2694 | 0.3201 | — | +38.3% | 382 | 60 | baseline |
| `regressao_linear` | 0.2802 | 0.3377 | -4.0% | +35.9% | 382 | 60 | pior |
| `ridge_cv` | 0.2794 | 0.3371 | -3.7% | +36.0% | 382 | 60 | pior |
| `random_forest` | 0.2736 | 0.3406 | -1.6% | +37.4% | 382 | 60 | pior |
| `baseline_constante_1` | 0.4368 | 0.5114 | -62.2% | — | 382 | 60 | pior |

#### `combinado_todos_para_loudoun` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.4808 | 0.6343 | — | -10.0% | 1663 | 60 | baseline |
| `regressao_linear` | 0.4733 | 0.6133 | +1.6% | -8.3% | 1663 | 60 | melhor |
| `ridge_cv` | 0.4701 | 0.6080 | +2.2% | -7.6% | 1663 | 60 | melhor |
| `random_forest` | 0.4565 | 0.6218 | +5.0% | -4.5% | 1663 | 60 | melhor |
| `baseline_constante_1` | 0.4368 | 0.5114 | +9.1% | — | 1663 | 60 | melhor |


---

## 5. Avaliação Segmentada por `regime_site`

### 5.1 Modelo Global (`virginia_instalacao_nova` OOF) avaliado separadamente por regime

Quando um único modelo é treinado misturando os 3 regimes da Virgínia, ele precisa dar uma resposta intermediária que subestima os extremos de `verao_liga_desliga` e introduz ruído nos locais `plano`:

#### `global_oof_em_continuo_moderado` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.5252 | 0.7213 | — | -19.9% | 1507 | 226 | baseline |
| `regressao_linear` | 0.5204 | 0.7350 | +0.9% | -18.8% | 1507 | 226 | empate |
| `ridge_cv` | 0.5174 | 0.7303 | +1.5% | -18.2% | 1507 | 226 | melhor |
| `random_forest` | 0.5310 | 0.7406 | -1.1% | -21.3% | 1507 | 226 | pior |
| `baseline_constante_1` | 0.4379 | 0.6010 | +16.6% | — | 1507 | 226 | melhor |

#### `global_oof_em_plano` *(regime avaliado: `plano`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.7910 | 1.0308 | — | -112.0% | 1507 | 307 | baseline |
| `regressao_linear` | 0.7867 | 1.0309 | +0.5% | -110.9% | 1507 | 307 | empate |
| `ridge_cv` | 0.7842 | 1.0277 | +0.9% | -110.2% | 1507 | 307 | empate |
| `random_forest` | 0.7637 | 1.0276 | +3.4% | -104.7% | 1507 | 307 | melhor |
| `baseline_constante_1` | 0.3731 | 0.5598 | +52.8% | — | 1507 | 307 | melhor |

#### `global_oof_em_verao_liga_desliga` *(regime avaliado: `verao_liga_desliga`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.5032 | 0.6822 | — | +50.8% | 1507 | 974 | baseline |
| `regressao_linear` | 0.4850 | 0.6666 | +3.6% | +52.6% | 1507 | 974 | melhor |
| `ridge_cv` | 0.4868 | 0.6692 | +3.3% | +52.4% | 1507 | 974 | melhor |
| `random_forest` | 0.4341 | 0.5735 | +13.7% | +57.6% | 1507 | 974 | melhor |
| `baseline_constante_1` | 1.0232 | 1.2954 | -103.3% | — | 1507 | 974 | pior |


### 5.2 Modelos Especialistas (treinados e validados por `GroupKFold` dentro de cada regime)

#### `virginia_regime_continuo_moderado` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.3706 | 0.5371 | — | +15.4% | 226 | 226 | baseline |
| `regressao_linear` | 0.3692 | 0.5443 | +0.4% | +15.7% | 226 | 226 | empate |
| `ridge_cv` | 0.3616 | 0.5403 | +2.4% | +17.4% | 226 | 226 | melhor |
| `random_forest` | 0.3730 | 0.5538 | -0.7% | +14.8% | 226 | 226 | empate |
| `baseline_constante_1` | 0.4379 | 0.6010 | -18.2% | — | 226 | 226 | pior |

#### `virginia_regime_plano` *(regime avaliado: `plano`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.3623 | 0.5591 | — | +2.9% | 307 | 307 | baseline |
| `regressao_linear` | 0.3568 | 0.5622 | +1.5% | +4.4% | 307 | 307 | melhor |
| `ridge_cv` | 0.3574 | 0.5585 | +1.3% | +4.2% | 307 | 307 | melhor |
| `random_forest` | 0.3778 | 0.5805 | -4.3% | -1.3% | 307 | 307 | pior |
| `baseline_constante_1` | 0.3731 | 0.5598 | -3.0% | — | 307 | 307 | pior |

#### `virginia_regime_verao_liga_desliga` *(regime avaliado: `verao_liga_desliga`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.3510 | 0.5638 | — | +65.7% | 974 | 974 | baseline |
| `regressao_linear` | 0.3509 | 0.5416 | +0.0% | +65.7% | 974 | 974 | empate |
| `ridge_cv` | 0.3513 | 0.5417 | -0.1% | +65.7% | 974 | 974 | empate |
| `random_forest` | 0.2529 | 0.4238 | +28.0% | +75.3% | 974 | 974 | melhor |
| `baseline_constante_1` | 1.0232 | 1.2954 | -191.5% | — | 974 | 974 | pior |

#### `combinado_regime_continuo_moderado` *(regime avaliado: `continuo_moderado`)*

| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `baseline_media_mes` | 0.2575 | 0.4151 | — | +30.1% | 382 | 382 | baseline |
| `regressao_linear` | 0.2493 | 0.4191 | +3.2% | +32.4% | 382 | 382 | melhor |
| `ridge_cv` | 0.2470 | 0.4177 | +4.1% | +33.0% | 382 | 382 | melhor |
| `random_forest` | 0.2654 | 0.4425 | -3.1% | +28.0% | 382 | 382 | pior |
| `baseline_constante_1` | 0.3685 | 0.5044 | -43.1% | — | 382 | 382 | pior |


---

## 6. Importância das Variáveis e Coeficientes (sem `wue_evaporative`)

| Variável | Importância (Random Forest — `virginia_temporal`) |
|---|---:|
| `hot_days` | 0.4270 |
| `temperature_mean` | 0.3303 |
| `temperature_max` | 0.1903 |
| `precipitation_sum` | 0.0484 |
| `mes_sin` | 0.0023 |
| `mes_cos` | 0.0017 |


### Coeficientes padronizados — `RidgeCV` (`continuo_moderado`, clima puro, `alpha=0.464`)

| Variável climática | Coeficiente padronizado (`RidgeCV` — `continuo_moderado`) |
|---|---:|
| `temperature_mean` | -0.2664 |
| `temp_mean_sq` | +0.5939 |
| `temperature_max` | +0.0152 |
| `hot_days` | -0.0470 |
| `precipitation_sum` | -0.0037 |


---

## 7. Contrato para o Bloco C (`src/ficha_tecnica.py`)

O fator sazonal entra como **multiplicador** do consumo médio anual estimado pela fórmula física (`Demanda_DC_anual = WUE × MW × 24`):

```text
Demanda_DC(mês) = WUE × MW × 24 × fator_sazonal(mês)
```

### Picos de verão observados por grupo/regime (referência para cenários)

| Grupo / Regime | Média verão (jun–ago) | Mediana verão | P90 verão | Máximo mensal médio |
|---|---:|---:|---:|---:|
| `the_dalles_continuo` | 1.4188 | 1.4696 | 1.6032 | 1.5359 |
| `loudoun_externa_continuo` | 1.4764 | 1.5148 | 1.9432 | 1.9660 |
| `virginia_continuo_moderado` | 1.4957 | 1.3882 | 2.1379 | 1.5710 |
| `virginia_verao_liga_desliga` | 2.8595 | 2.9981 | 4.3152 | 3.6868 |


### Recomendação operacional para `src/ficha_tecnica.py`
1. **Artefato salvo:** `reports/modelo2_fator_sazonal_v6.joblib` (e resumo legível em `reports/fator_sazonal_parametros_v6.json`).
2. **Para The Dalles (Hemisfério Norte, regime `continuo_moderado`):** usar `modelo_continuo_harmonizado` (ou `modelo_continuo_clima`, treinado em `n=382` linhas de `continuo_moderado`), sempre aplicando `clip(lower=0.1)` e normalizando a média anual prevista para `1.0` se necessário para preservar o balanço anual.
3. **Para Eldorado do Sul (Hemisfério Sul — cenários físicos):** **não** usar `mes_sin`/`mes_cos` do Hemisfério Norte (verão invertido). Usar `modelo_continuo_clima` (puramente climático) ou a **faixa de sensibilidade sazonal de verão** (`~1,25×` a `~1,45×` no regime contínuo moderado, podendo superar `2,5×` em regime híbrido liga/desliga) como cenário ilustrativo sobre `WUE × MW × 24`.

---

## 8. Limitações Declaradas

- **Mistura de regimes sem metadado de tecnologia:** na Virgínia, não há registro oficial de MW nem de tecnologia de resfriamento por instalação. A classificação `regime_site` descreve o padrão observado na água, não a tecnologia confirmada em contrato.
- **Locais `plano`:** em instalações sem sazonalidade climática (14 locais na Virgínia), nenhum modelo climático supera a constante `1.0` — o que é esperado fisicamente (consumo independente do calor).
- **Autocorrelação serial:** meses da mesma instalação não são independentes; por isso as validações centrais usam `GroupKFold` por `site_id` e validação externa em Loudoun.
- **Fator sazonal é relativo:** o alvo (`água do mês ÷ média anual`) remove o efeito de escala e **não** prevê nível absoluto em `m³/dia` (que entra via fórmula física `WUE × MW × 24`).
