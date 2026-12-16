# Model Card — Data Centers e Água

**Versão:** v6  
**Data:** 16/12/2026  
**Equipe:** Alan, Antonio, Charles, Gabriel e Marla  
**Repositório:** [challenge1-datacenters-agua](https://github.com/GabiZaluski/challenge1-datacenters-agua)

---

## 1. Finalidade

O modelo estima a **forma sazonal** do consumo de água de data centers e apoia a **Ficha Técnica da Cidade**. Ele responde quanto o consumo de um mês tende a ficar acima ou abaixo da média anual da instalação, dado o clima local e o regime de uso.

O modelo **não prevê o consumo absoluto** de um data center específico. O nível absoluto entra pela fórmula física:

```text
Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 × fator_sazonal(mês)
```

### Usuários previstos

- Prefeituras e órgãos de licenciamento.
- Equipes de saneamento e recursos hídricos.
- Analistas que precisam comparar cenários de MW e WUE.
- Pesquisadores que vão reutilizar a metodologia.

### Fora do escopo

- Substituir projeto de engenharia, outorga ou licenciamento.
- Estimar a capacidade da ETA, da rede ou da reservação sem dados locais.
- Prever o consumo de uma instalação sem informação de MW e tecnologia de resfriamento.

---

## 2. Dados

| Grupo | Uso | Linhas | Observação |
|---|---|---:|---|
| Virgínia | Treino | 1.507 | 54 instalações; clima Open-Meteo |
| The Dalles | Treino e validação | 156 | 2 campi; série mensal pública |
| Loudoun | Validação externa | 60 | Nunca entra no treino |
| Total usável | — | 1.723 | De 2.484 linhas brutas |

- **Alvo:** `fator_sazonal = água/dia do mês ÷ média anual da instalação`.
- **Features harmonizadas:** `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`.
- **Features climáticas puras:** `temperature_mean`, `temp_mean_sq`, `temperature_max`, `hot_days`, `precipitation_sum`.
- **Removida:** `wue_evaporative`, para evitar circularidade.
- **Auditoria:** 19 linhas de reforma de `columbia_rd` em 2025/2026 foram barradas; zero no treino.

---

## 3. Modelos

### Modelo 1 — demanda urbana

- **Modelo:** `Pipeline(StandardScaler(), RidgeCV(alpha=7.943))` sobre `log(demanda_m3_dia)`, com correção de Duan (`1.0445`).
- **Validação:** Leave-One-City-Out (LOCO), com The Dalles fora do treino.
- **Resultado:** MAE `2.845,9 m³/dia`, MAPE `33,3%`, ganho `+22,9%` sobre o baseline per capita no ano todo (`+29,8%` no verão crítico).

### Modelo 2 — fator sazonal v6

- **Baselines:** média histórica do mês e constante `1,0`.
- **Modelos testados:** regressão linear, `RidgeCV` e `RandomForest`.
- **Validação:** divisão temporal, `GroupKFold` por `site_id`, transferência entre climas e validação externa em Loudoun.
- **Artefatos:** `reports/modelo2_fator_sazonal_v6.joblib` e `reports/fator_sazonal_parametros_v6.json`.

---

## 4. Desempenho

| Experimento | Melhor modelo | MAE | Ganho vs média do mês | Ganho vs constante 1 |
|---|---|---:|---:|---:|
| `virginia_temporal` | `ridge_cv` | `0,5794` | `+7,5%` | `+24,3%` |
| `virginia_instalacao_nova` | `random_forest` | `0,5158` | `+8,7%` | `+35,8%` |
| `dalles_campus_novo` | `ridge_cv` | `0,0958` | `+1,4%` | `+64,3%` |
| `virginia_continuo_para_dalles` | `ridge_cv` | `0,0849` | `+39,9%` | `+68,3%` |
| `virginia_continuo_para_loudoun` | `random_forest` | `0,2726` | `+11,0%` | `+37,6%` |
| `combinado_continuo_para_loudoun` | `random_forest` | `0,2682` | `+0,4%` | `+38,6%` |

O modelo é mais consistente no regime `continuo_moderado`. No regime `plano`, a constante `1,0` vence os modelos climáticos. No regime `verao_liga_desliga`, a amplitude é muito maior e exige modelo especialista.

---

## 5. Limitações

- **Poucos pontos no P90:** The Dalles tem 8–9 observações por mês; o P90 fica próximo do máximo.
- **Regime plano:** sem sazonalidade climática, o modelo não supera a constante `1,0`.
- **WUE é premissa:** o tipo de resfriamento e o WUE precisam ser verificados no projeto.
- **Capacidade é local:** outorga, ETA, rede e reservação não são previstas pelo ML.
- **Sem MW e tecnologia por instalação na Virgínia:** `regime_site` descreve o padrão da água, não a tecnologia confirmada.
- **Autocorrelação:** meses da mesma instalação não são independentes; por isso a validação usa `GroupKFold` por `site_id`.
- **Transferência:** o modelo transfere a forma sazonal e a sensibilidade ao clima, não o nível absoluto de consumo.

---

## 6. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Usar o fator sazonal como previsão absoluta | Sempre multiplicar por `WUE × MW × 24` e declarar as premissas |
| Aplicar modelo de Hemisfério Norte no Sul | Usar `FEATS_CLIMA` sem `mes_sin`/`mes_cos` ou inverter a sazonalidade |
| Ignorar a capacidade da ETA/rede | Preencher a Ficha Técnica com dados locais de outorga, ETA, rede e reservação |
| Superestimar o WUE | Usar faixa de cenários e exigir verificação contratual |
| Transferir para regime diferente | Classificar o regime antes de escolher o modelo |
| Poucos dados em The Dalles | Tratar o P90 como cenário conservador, não como estimativa precisa |

---

## 7. Condições de uso

- Usar o modelo para **triagem e comparação de cenários**, não para decisão isolada de licenciamento.
- Declarar MW, WUE, regime e capacidade do sistema.
- Apresentar resultados em faixa, não como número único.
- Revisar o modelo quando houver nova série mensal, mudança de tecnologia ou nova outorga.
- Manter a rastreabilidade por versão (`v4`, `v5`, `v6`) e os relatórios de validação.

---

## 8. Reprodutibilidade

```bash
python src/preparar_modelo2.py
python src/train.py
python src/relatorio_validacao.py
python src/gerar_graficos.py
python src/ficha_tecnica.py
```

Relatórios principais: `reports/relatorio_validacao_v6.md`, `reports/ficha_tecnica_resumo.md` e `reports/data_profile_dc.md`.
