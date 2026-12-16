# Apresentação Final (10 Slides · 7 Minutos) — Data Centers e Água

> **Arquivo PowerPoint final pronto:** [`reports/apresentacao_final_challenge1.pptx`](../reports/apresentacao_final_challenge1.pptx) *(gerado por [`src/gerar_apresentacao_final.py`](../src/gerar_apresentacao_final.py))*  
> **Roteiro cronometrado (7m00s) + roteiro do vídeo + FAQ (7 min):** [`docs/roteiro_apresentacao.md`](roteiro_apresentacao.md)  
> **Dinâmica oficial (RIA | Challenge 01):** **7 min** de apresentação + **7 min** de discussão com os mentores (Auditório, 18/12)  
> **Prazo de entrega:** **Quinta-feira (17/12), até o final da manhã** em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`

---

## Mapa da Apresentação (10 Slides · 7m00s Cravados)

| Slide | Seção | Título no PowerPoint | Tempo | Integrante sugerido |
|---:|---|---|---:|---|
| **01** | Capa | Data centers e água — Como decidir antes que a demanda aperte | `0m15s` | **Marla** |
| **02** | O Problema | A conta da água é local — e chega antes do projeto | `0m40s` | **Marla** |
| **03** | A Solução | Ficha Técnica da Cidade: de MW para vazão | `0m40s` | **Marla** |
| **04** | Dados e Preparação | 100% dados públicos reais — zero dados sintéticos | `0m40s` | **Alan** |
| **05** | EDA | A sazonalidade é real — e mensurável | `0m40s` | **Alan** |
| **06** | Modelos | Dois modelos, uma decisão | `0m45s` | **Gabriel** |
| **07** | Resultados | O ganho aparece quando o baseline é honesto | `0m40s` | **Gabriel** |
| **08** | Aplicação Prática | The Dalles (validação) e Eldorado do Sul (cenários físicos) | `0m50s` | **Antonio** |
| **09** | Limitações e Futuro | O que o modelo não resolve — e como evoluir | `0m30s` | **Charles** |
| **10** | Demo (Vídeo) | Veja a Ficha Técnica em ação (`app.py` + Vídeo 1m15s) | `1m20s` | **Antonio / Charles** |
| **TOTAL** | **4 pilares oficiais** | **10 slides alinhados ao PowerPoint final** | **7m00s** | **5 integrantes** |

---

## Resumo Slide a Slide (Espelho Exato de `apresentacao_final_challenge1.pptx`)

- **Slide 01 — Capa:** Título *"Data centers e água: Como decidir antes que a demanda aperte"*, subtítulo *"Uma Ficha Técnica da Cidade para transformar MW em vazão, cenário e prioridade de infraestrutura"*, equipe (`Alan · Antonio · Charles · Gabriel · Marla`) e `Dezembro de 2026`.
- **Slide 02 — O Problema:** 3 pilares (*Demanda local*, *Sazonalidade*, *Decisão sem número*) + analogia central (*cidade = computador, data center = jogo pesado, produto = Ficha Técnica*).
- **Slide 03 — A Solução:** Fluxo em 4 passos (`1 Dados públicos` → `2 Modelos de ML` → `3 Cenários físicos` → `4 Decisão pública`) + fórmula física `Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 × fator sazonal` + `Folga` e `MW_max`.
- **Slide 04 — Dados e Preparação:** 4 KPIs (`2.456` Oregon · `1.507` Virgínia · `156` The Dalles · `60` Loudoun externo) + alvo/features do Modelo 2 v6 + auditoria de limpeza (`520` meses barrados no Oregon, `19` linhas de reforma barradas, remoção de `wue_evaporative`, `GroupKFold` e `LOCO`).
- **Slide 05 — EDA:** Gráfico de sazonalidade de The Dalles (`slide5_eda_sazonalidade.png`): pico julho **`1,68×`**, vale janeiro **`0,59×`**, amplitude **`~2,8×`**, calor responde por **`94,7%`** e 3 regimes na Virgínia (`continuo_moderado`, `verao_liga_desliga`, `plano`).
- **Slide 06 — Modelos:** Lado a lado — **Modelo 1 (`RidgeCV` + Duan + P90)**: `MAE 2.845,9 m³/dia`, `MAPE 33,3%`, `+22,9%` no ano / `+29,8%` no verão (LOCO), P90 cobre `91,2–100%` em The Dalles; **Modelo 2 v6 (`RidgeCV` / `RandomForest`)**: `+68,3%` Virgínia contínua → The Dalles (`MAE 0,0849`), `+24,3%` Virgínia temporal, e Loudoun externo com queda de **44%** no MAE ao separar regime contínuo (`0,4883` → `0,2726`).
- **Slide 07 — Resultados:** Gráfico horizontal de ganho sobre constante `1,0` (`slide7_resultados_ganho.png`: `24,3%`, `35,8%`, `64,3%`, **`68,3%`**, `37,6%`) + leitura honesta da exceção no regime `plano`.
- **Slide 08 — Aplicação Prática:** **The Dalles** (`9,9 MGD`, `WUE 1,80`: Junho crítico = **`141,8 MW`** vs. Março = **`694,8 MW`**; `WUE 0,25` = **`1.021,2 MW`**) e **Eldorado do Sul (`CENÁRIO FÍSICO`)**: Lago Guaíba (`25,27 milhões m³/dia`, `13%` uso) ≠ **SIGUA (`141,9%` do projeto → `0 MW` na rede atual, reservação `1.860 m³`)**; `1.800 MW`: `WUE 0,05` = **`2.160 m³/dia`** (`31,4%` da cidade) vs. `WUE 1,80` = **`77.760 m³/dia`** (**`171,4%` do SIGUA**, `31,1` piscinas/dia — diferença de `36×`).
- **Slide 09 — Limitações e Futuro:** 4 cards (*Poucos dados no P90*, *Regime plano*, *WUE é premissa*, *Capacidade é local*) + uso responsável + melhorias futuras (séries mensais brasileiras + **MLflow** em produção).
- **Slide 10 — Demo:** Passos do `app.py` (Streamlit 100% offline) + Checklist de 1 página + caixa destacada **`▶ Vídeo demonstrativo (1m15s)`** (pronta para inserir o `.mp4` ou link/QR code) + link do GitHub e fechamento para os 7 min de discussão.
