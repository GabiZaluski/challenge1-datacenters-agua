# Model Card — Data Centers e Água (Modelos 1 e 2 v6)

> **Projeto:** Challenge 1 — Residência em IA (RIA) · Instituto Eldorado  
> **Equipe:** Alan, Antonio, Charles, Gabriel e Marla  
> **Versão:** `v6` (Dezembro de 2026)  
> **Artefatos serializados:** [`reports/modelo1_ridge_demanda_cidade.joblib`](../reports/modelo1_ridge_demanda_cidade.joblib) e [`reports/modelo2_fator_sazonal_v6.joblib`](../reports/modelo2_fator_sazonal_v6.joblib)

---

## 1. Visão Geral e Finalidade

Este Model Card documenta os dois modelos de Machine Learning que compõem a metodologia da **Ficha Técnica Hídrica da Cidade**:

| Componente | Modelo | Finalidade | Saída |
|---|---|---|---|
| **Modelo 1 (Bloco A)** | `Pipeline(StandardScaler(), RidgeCV(alpha=7.943))` + correção de Duan (`1,0445`) | Estimar a **demanda urbana mensal de água** de uma cidade sem data center a partir de população e clima, acrescida de margem conservadora **P90**. | Demanda mensal (`m³/dia`) e faixa P90 |
| **Modelo 2 v6 (Bloco B)** | `RidgeCV` (principal para regime contínuo) e `RandomForestRegressor` (comparativo/especialista) | Estimar o **fator sazonal mensal** de consumo de água de um data center (`água do mês ÷ média anual da instalação`), capturando como o consumo sobe no calor. | Fator sazonal adimensional (`1,0` = média anual) |

Os dois modelos são combinados no **Bloco C** (`src/ficha_tecnica.py`) com a fórmula física `Demanda_DC (m³/dia) = WUE × MW × 24 × fator_sazonal` e com a capacidade local do sistema de abastecimento para estimar o `MW_max` suportado no mês crítico.

---

## 2. Uso Pretendido e Usos Fora de Escopo

### Uso pretendido
- **Triagem técnica inicial e comparação de cenários** por prefeituras, secretarias de meio ambiente/saneamento e equipes de planejamento urbano antes de licenciar ou anunciar data centers.
- Identificação do **mês crítico (verão/estiagem)** e sensibilidade da demanda hídrica à tecnologia de resfriamento (`WUE`).

### Fora de escopo (NÃO utilizar para)
- **Substituir projeto executivo de engenharia, estudo hidrológico de outorga ou licenciamento ambiental formal.**
- **Prever o nível absoluto em `m³/dia` de um data center diretamente via ML** (o Modelo 2 prevê apenas a *forma sazonal*; a escala entra pelas premissas físicas `WUE × MW × 24`).
- **Transferir diretamente o nível absoluto per capita do Oregon (`405–1.117 L/hab/dia`) para municípios brasileiros (`~150–180 L/hab/dia`)** sem ancoragem em dados locais (SNIS/SINISA/concessionária).
- **Aplicar previsão sazonal climática a instalações em regime `plano`** (onde o consumo não responde ao calor).

---

## 3. Dados de Treinamento e Validação (100% Públicos Reais)

**Nenhum dado sintético foi gerado para treino ou validação.**

| Modelo | Dados de Treino | Dados de Validação Externa (Zero Vazamento) | Exclusões Auditadas |
|---|---|---|---|
| **Modelo 1** | `2.456` meses limpos de `8` cidades do Oregon (OWRD + NOAA GSOM + US Census PEP, 1994–2025). | **The Dalles (OR):** `191` meses limpos (`109` `pre_google` + `82` `com_google_subtraido`). | `520` meses anômalos salvos em `panel_cidades_auditoria_excluidas.csv`; `142` meses sem hidrômetro em The Dalles mantidos como `NaN`; `12` meses WY 2025 sinalizados (`VERIFICAR`). |
| **Modelo 2 v6** | `1.663` meses usáveis (`1.507` Virgínia — 54 instalações + `156` The Dalles — 2 campi), clima harmonizado via Open-Meteo. | **Loudoun Water (VA):** `60` meses agregados (2019–2023), nunca vistos no treino. Total usável: `1.723` de `2.484` linhas brutas. | `761` linhas marcadas (zeros, anos incompletos, rampas, saltos `>2×`); `19` linhas de reforma de `columbia_rd` (2025/2026) barradas; `wue_evaporative` removida (circularidade). |

**Variáveis do Modelo 2 v6:**
- **Alvo:** `fator_sazonal = água/dia do mês ÷ média anual da instalação` (`1,0` = média anual).
- **Features harmonizadas (`FEATS_HARMONIZADAS`):** `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`.
- **Features climáticas puras (`FEATS_CLIMA`, transferência Hemisfério Norte → Sul):** `temperature_mean`, `temp_mean_sq`, `temperature_max`, `hot_days`, `precipitation_sum`.
- **Artefatos adicionais:** [`reports/fator_sazonal_parametros_v6.json`](../reports/fator_sazonal_parametros_v6.json) e [`reports/relatorio_validacao_v6.md`](../reports/relatorio_validacao_v6.md).

---

## 4. Desempenho e Métricas Auditadas

### 4.1 Modelo 1 — Demanda Urbana (`RidgeCV`)
| Validação | Recorte | MAE (`m³/dia`) | MAPE | Ganho vs. baseline per capita | Observação |
|---|---|---:|---:|---:|---|
| **Leave-One-City-Out (`LOCO`)** | Ano todo (`n=2.456`) | **`2.845,9`** | `33,3%` | **`+22,9%`** | Supera `RandomForest` (`MAE 3.446,4`) em cidade nunca vista |
| **Leave-One-City-Out (`LOCO`)** | Verão crítico (`n=817`) | **`4.191,0`** | `30,8%` | **`+29,8%`** | Foco no período de gargalo |
| **Externo — The Dalles** | Verão `pre_google` (`n=34`) | `5.109,6` | `30,0%` | — | Cobertura P90 (`loco`): **`91,2%`–`94,1%`** |
| **Externo — The Dalles** | Verão `com_google_subtraido` (`n=28`) | `4.248,1` | `29,8%` | **`+16,2%`** | Cobertura P90 (`loco`): **`100,0%`** |

### 4.2 Modelo 2 v6 — Fator Sazonal
| Experimento | Melhor Modelo | MAE (fator) | Ganho vs. média do mês | Ganho vs. constante `1,0` |
|---|---|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` / `regressao_linear` | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` (`GroupKFold`) | `random_forest` | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` (`GroupKFold`) | `ridge_cv` | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` | `ridge_cv` | **`0,0849`** | **`+39,9%`** | **`+68,3%`** |
| `virginia_continuo_para_loudoun` *(externo)* | `random_forest` | **`0,2726`** | **`+11,0%`** | **`+37,6%`** |
| `combinado_continuo_para_loudoun` *(externo)* | `random_forest` | **`0,2682`** | **`+0,4%`** | **`+38,6%`** |
| `virginia_todos_para_loudoun` *(comparativo)* | `random_forest` | `0,4883` | `+5,3%` | `-11,8%` |

> **Leitura por regime:** o modelo é mais consistente no regime `continuo_moderado`. No regime `plano`, a constante `1,0` vence os modelos climáticos. No regime `verao_liga_desliga`, a amplitude sazonal é muito maior e exige modelo especialista.

---

## 5. Explicabilidade

- **Modelo 1 (`RidgeCV`):** `log_populacao` (`+0,535`, maior peso), `temp_max_media_c` (`+0,175`) e `dias_acima_32c` (`+0,127`) puxam a demanda para cima; `precipitacao_mm` (`-0,032`) reduz.
- **Modelo 2 v6 (`RandomForest`):** `hot_days` (**`42,7%`**), `temperature_mean` (**`33,0%`**) e `temperature_max` (**`19,0%`**) somam **`94,7%`** da importância; calendário (`mes_sin` + `mes_cos`) soma apenas **`0,4%`**. A relação documentada é de associação estatística, não de causalidade controlada.

---

## 6. Limitações, Riscos e Condições de Utilização

| Risco / Limitação | Impacto | Mitigação Aplicada no Projeto |
|---|---|---|
| **Ausência de MW e tecnologia na Virgínia** | `regime_site` descreve o padrão observado na água, não a tecnologia confirmada em contrato. | Separação entre forma sazonal (ML) e escala física (`WUE × MW × 24`); exigência de WUE contratual no Checklist. |
| **Regime `plano` sem sazonalidade** | Modelos climáticos perdem para a constante `1,0` nos 14 sites planos da Virgínia. | Avaliação segmentada por regime e recomendação explícita de usar fator `1,0` para circuitos fechados/planos. |
| **Distorção de inverno em The Dalles (ASR)** | Recarga artificial de aquífero eleva erro no inverno (`dez–fev`). | Avaliação principal ancorada no verão crítico (`jun–set`), que define o gargalo real. |
| **Transferência Hemisfério Norte → Sul** | `mes_sin`/`mes_cos` do Norte invertem estações no Sul; per capita dos EUA difere do Brasil. | Versão **puramente climática** no Modelo 2 v6; em Eldorado do Sul, uso exclusivo de **cenários físicos** rotulados. |
| **Subdimensionamento por média anual** | Média anual mascara picos de verão e pode levar à falta de água. | Adoção de **margem conservadora P90** e análise obrigatória pelo **mês crítico**. |
| **Poucos pontos no P90 (The Dalles)** | 8–9 observações por mês fazem o P90 ficar próximo do máximo observado. | Tratar o P90 explicitamente como **cenário conservador**, não como estimativa pontual precisa. |
| **Autocorrelação intra-instalação** | Meses da mesma instalação não são estatisticamente independentes. | Validação com `GroupKFold` por `site_id` e holdout externo completo em Loudoun Water. |
| **Confusão entre manancial e ETA** | Aprovar projeto por haver água no rio quando a ETA está saturada. | Separação obrigatória entre capacidade da rede/ETA (ex.: SIGUA `141,9%`) e vazão outorgável do manancial (Lago Guaíba). |

---

## 7. Condições de Uso

- Utilizar o modelo para **triagem técnica e comparação de cenários**, nunca como decisão isolada de licenciamento ou outorga.
- Declarar explicitamente `MW`, `WUE`, regime operacional e capacidade local do sistema (outorga, ETA, rede e reservação).
- Apresentar resultados sempre em **faixa de cenários**, nunca como número único.
- Revisar a calibração quando houver nova série mensal medida, mudança de tecnologia de resfriamento ou atualização de outorga.
- Manter a rastreabilidade por versão (`v4` → `v5` → `v6`) e pelos relatórios de validação.

---

## 8. Reprodutibilidade

```bash
python src/etl.py
python src/train_demanda_cidade.py
python src/preparar_modelo2.py
python src/train.py
python src/relatorio_validacao.py
python src/gerar_graficos.py
python src/ficha_tecnica.py
```

Relatórios principais: [`reports/relatorio_modelo1_cidades.md`](../reports/relatorio_modelo1_cidades.md), [`reports/relatorio_validacao_v6.md`](../reports/relatorio_validacao_v6.md), [`reports/ficha_tecnica_resumo.md`](../reports/ficha_tecnica_resumo.md) e [`reports/data_profile_dc.md`](../reports/data_profile_dc.md).
