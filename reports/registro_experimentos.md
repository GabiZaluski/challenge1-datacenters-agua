# Registro Consolidado de Experimentos — Challenge 1 (Data Centers e Água)

> **Rastreabilidade:** todas as rodadas, hiperparâmetros, splits, métricas e modelos serializados estão versionados neste repositório (`reports/`).  
> **Integração opcional com MLflow:** para visualizar todos os experimentos na interface web do MLflow localmente, execute:
> ```bash
> pip install mlflow
> python src/registrar_mlflow.py
> mlflow ui
> ```

---

## 1. Evolução das Versões do Projeto

| Versão | Escopo / Mudança Principal | Artefatos Versionados |
|---|---|---|
| **Modelo 1 (Bloco A)** | `RidgeCV` (`alpha=7.943`, Duan `1.0445`) vs. `RandomForest(d=5)` e baselines sobre `2.456` meses de 8 cidades do Oregon; validação `TimeSeriesSplit(5)`, `temporal_holdout`, `LOCO` e externo em The Dalles + calibração P90. | `modelo1_metricas.csv`, `modelo1_ablacao.csv`, `modelo1_loco_por_cidade.csv`, `modelo1_residuos_p90.csv`, `modelo1_resumo.json`, `modelo1_ridge_demanda_cidade.joblib` |
| **Modelo 2 — v4** | Baseline inicial sobre dados brutos da Virgínia e The Dalles; identificou necessidade de padronização climática e auditoria de reformas. | `metricas_fator_sazonal_v4.csv`, `importancia_variaveis_v4.csv`, `cenarios_resfriamento_v4.csv` |
| **Modelo 2 — v5** | Ampliação da validação cruzada e testes de transferência entre climas. | `metricas_validacao_v5.csv`, `importancia_variaveis_v5.csv`, `cenarios_resfriamento_v5.csv`, `relatorio_validacao_v5.md` |
| **Modelo 2 — v6 (Final)** | Painel harmonizado com **Open-Meteo** (`1.723` linhas usáveis); correção do bug `columbiard` → `columbia_rd` (`19` linhas de reforma barradas); remoção de `wue_evaporative` (circularidade); versão puramente climática (Hemisfério Sul); validação externa em **Loudoun (60 meses)**; segmentação por `regime_site`. | `metricas_validacao_v6.csv`, `metricas_por_regime_v6.csv`, `importancia_variaveis_v6.csv`, `auditoria_modelo2_v6.json`, `fator_sazonal_parametros_v6.json`, `modelo2_fator_sazonal_v6.joblib`, `relatorio_validacao_v6.md` |

---

## 2. Resumo Quantitativo dos Principais Experimentos

### 2.1 Bloco A — Modelo 1 (Demanda Urbana)
| Experimento / Split | Modelo | n teste | MAE (`m³/dia`) | MAPE | Ganho vs. Baseline | Decisão |
|---|---|---:|---:|---:|---:|---|
| `temporal_holdout` (ano todo) | `random_forest_d5` | 188 | `1.354,1` | `14,9%` | `-15,1%` vs `mes_cidade` | Memoriza cidades já vistas |
| `temporal_holdout` (ano todo) | `ridge_cv` | 188 | `2.138,9` | `21,6%` | — | Mais estável fora da amostra |
| **`loco` (ano todo — cidade nova)** | **`ridge_cv`** | **2.456** | **`2.845,9`** | **`33,3%`** | **`+22,9%`** vs `per_capita` | **Modelo principal selecionado** |
| `loco` (ano todo — cidade nova) | `random_forest_d5` | 2.456 | `3.446,4` | `33,2%` | `+6,6%` vs `per_capita` | Piora na generalização espacial |
| **`loco` (verão crítico jun–set)** | **`ridge_cv`** | **817** | **`4.191,0`** | **`30,8%`** | **`+29,8%`** vs `per_capita` | **Base para margem P90 (`×1,815`)** |
| `the_dalles_com_google_subtraido` (verão) | `ridge_cv` | 28 | `4.248,1` | `29,8%` | `+16,2%` vs `per_capita` | Cobertura P90 = **`100,0%`** |

### 2.2 Bloco B — Modelo 2 v6 (Fator Sazonal de Data Centers)
| Experimento / Split | Melhor Modelo | n treino | n teste | MAE | Ganho vs. Média Mês | Ganho vs. Constante 1 |
|---|---|---:|---:|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` / `regressao_linear` | 871 | 636 | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` (`GroupKFold`) | `random_forest` | 1.507 | 1.507 | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` (`GroupKFold`) | `ridge_cv` | 156 | 156 | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` | `ridge_cv` | 226 | 156 | **`0,0849`** | **`+39,9%`** | **`+68,3%`** |
| `virginia_todos_para_loudoun` *(externo)* | `random_forest` | 1.507 | 60 | `0,4883` | `+5,3%` | `-11,8%` |
| **`virginia_continuo_para_loudoun` *(externo)*** | **`random_forest`** | **226** | **60** | **`0,2726`** | **`+11,0%`** | **`+37,6%`** |
| `virginia_regime_plano` (`GroupKFold`) | `baseline_constante_1` | 307 | 307 | `0,3731` | — | Exceção honesta (sem sazonalidade) |
