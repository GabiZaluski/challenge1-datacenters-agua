# -*- coding: utf-8 -*-
"""Gera o relatorio completo em Markdown com os resultados do train.py v6.

Le os artefatos gerados por src/train.py em reports/:
- metricas_validacao_v6.csv
- metricas_por_regime_v6.csv
- importancia_variaveis_v6.csv
- auditoria_modelo2_v6.json
- fator_sazonal_parametros_v6.json

E escreve reports/relatorio_validacao_v6.md.

Rode a partir da raiz do repositorio:
  python src/relatorio_validacao.py
"""
from __future__ import annotations

import json
import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")

CSV_GERAL = os.path.join(REP, "metricas_validacao_v6.csv")
CSV_REGIME = os.path.join(REP, "metricas_por_regime_v6.csv")
CSV_IMP = os.path.join(REP, "importancia_variaveis_v6.csv")
JSON_AUD = os.path.join(REP, "auditoria_modelo2_v6.json")
JSON_PARAMS = os.path.join(REP, "fator_sazonal_parametros_v6.json")
MD = os.path.join(REP, "relatorio_validacao_v6.md")

ORDEM_MODELOS = [
    "baseline_media_mes",
    "regressao_linear",
    "ridge_cv",
    "random_forest",
    "baseline_constante_1",
]


def ganho_txt(v: float) -> str:
    if pd.isna(v):
        return "—"
    return f"{v:+.1f}%"


def status_txt(v: float) -> str:
    if pd.isna(v):
        return "baseline"
    if v >= 1.0:
        return "melhor"
    if abs(v) < 1.0:
        return "empate"
    return "pior"


def ordenar_modelos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    mapa = {m: i for i, m in enumerate(ORDEM_MODELOS)}
    df["_ord"] = df["modelo"].map(mapa).fillna(99)
    return df.sort_values(["_ord"]).drop(columns="_ord")


def renderizar_blocos(df: pd.DataFrame) -> str:
    partes = []
    for exp, g in df.groupby("experimento", sort=False):
        g = ordenar_modelos(g)
        reg = g["regime_avaliado"].iloc[0]
        partes.append(f"#### `{exp}` *(regime avaliado: `{reg}`)*\n\n")
        partes.append(
            "| Modelo | MAE | RMSE | Ganho vs média do mês | Ganho vs constante 1 | n treino | n teste | Status |\n"
            "|---|---:|---:|---:|---:|---:|---:|---|\n"
        )
        for _, r in g.iterrows():
            partes.append(
                f"| `{r['modelo']}` | {r['mae']:.4f} | {r['rmse']:.4f} | "
                f"{ganho_txt(r['ganho_mae_vs_media_mes_pct'])} | "
                f"{ganho_txt(r['ganho_mae_vs_constante_1_pct'])} | "
                f"{int(r['n_treino'])} | {int(r['n_teste'])} | "
                f"{status_txt(r['ganho_mae_vs_media_mes_pct'])} |\n"
            )
        partes.append("\n")
    return "".join(partes)


def main() -> None:
    for caminho in (CSV_GERAL, CSV_REGIME, JSON_AUD, JSON_PARAMS):
        if not os.path.exists(caminho):
            raise FileNotFoundError(
                f"{caminho} nao encontrado. Rode primeiro: python src/train.py"
            )

    df_geral = pd.read_csv(CSV_GERAL)
    df_regime = pd.read_csv(CSV_REGIME)
    df_imp = pd.read_csv(CSV_IMP) if os.path.exists(CSV_IMP) else pd.DataFrame()
    with open(JSON_AUD, encoding="utf-8") as f:
        aud = json.load(f)
    with open(JSON_PARAMS, encoding="utf-8") as f:
        params = json.load(f)

    # Melhor resultado em Loudoun (validacao externa)
    df_lou = df_geral[df_geral["categoria"] == "validacao_externa_loudoun"]
    df_lou_ml = df_lou[~df_lou["modelo"].str.startswith("baseline_")]
    melhor_lou = df_lou_ml.loc[df_lou_ml["mae"].idxmin()]

    # Secoes separadas
    sec_interna = renderizar_blocos(df_geral[df_geral["categoria"] == "interna"])
    sec_climas = renderizar_blocos(df_geral[df_geral["categoria"] == "entre_climas"])
    sec_loudoun = renderizar_blocos(df_lou)
    sec_reg_global = renderizar_blocos(df_regime[df_regime["categoria"] == "regime_modelo_global"])
    sec_reg_esp = renderizar_blocos(df_regime[df_regime["categoria"] == "regime_especialista"])

    # Tabela de importancia
    imp_md = ""
    if not df_imp.empty:
        imp_md = "| Variável | Importância (Random Forest — `virginia_temporal`) |\n|---|---:|\n"
        for _, r in df_imp.iterrows():
            imp_md += f"| `{r['variavel']}` | {r['importancia_rf_virginia_temporal']:.4f} |\n"

    # Tabela de coeficientes Ridge (modelo continuo puramente climatico)
    coefs_clima = params.get("ridge_continuo_clima_coefs", {})
    coefs_md = "| Variável climática | Coeficiente padronizado (`RidgeCV` — `continuo_moderado`) |\n|---|---:|\n"
    for var, val in coefs_clima.items():
        coefs_md += f"| `{var}` | {val:+.4f} |\n"

    # Tabela de picos de verao para o Bloco C
    picos = params.get("picos_verao_referencia", {})
    picos_md = (
        "| Grupo / Regime | Média verão (jun–ago) | Mediana verão | P90 verão | Máximo mensal médio |\n"
        "|---|---:|---:|---:|---:|\n"
    )
    for grupo, vals in picos.items():
        picos_md += (
            f"| `{grupo}` | {vals['media_verao']:.4f} | {vals['mediana_verao']:.4f} | "
            f"{vals['p90_verao']:.4f} | {vals['max_mensal_medio']:.4f} |\n"
        )

    texto = f"""# Relatório de Validação — Modelo 2: Fator Sazonal de Data Centers (v6)

Gerado automaticamente por `src/relatorio_validacao.py` a partir de `reports/metricas_validacao_v6.csv` e `reports/metricas_por_regime_v6.csv`.

---

## 1. Resumo Executivo e Auditoria de Entrada

- **Fonte harmonizada:** `data/processed/panel_datacenters_sazonal.csv` (clima Open-Meteo padronizado para todos os grupos: `{aud['linhas_brutas']}` linhas brutas → **`{aud['linhas_usaveis_total']}` linhas usáveis**, zero nulos nas features).
- **Separação sem vazamento:**
  - **Virgínia (`virginia_pw`, treino):** `{aud['linhas_virginia_treino']}` linhas (`{aud['sites_virginia_treino']}` instalações).
  - **The Dalles (`the_dalles`, treino):** `{aud['linhas_dalles_treino']}` linhas (`{', '.join(aud['sites_dalles_treino'])}`).
  - **Loudoun (`loudoun_agregado`, validação externa):** `{aud['linhas_loudoun_externa']}` linhas (nunca entra no treino).
- **Correções da v6 (Issues #1 e #2):**
  - Bug de filtro de reforma corrigido (`columbiard` → `columbia_rd` + `flag_reforma == False`): **`{aud['columbia_rd_reforma_barradas']}` linhas barradas** (2025/2026) e **`{aud['columbia_rd_reforma_no_treino']}` no treino**.
  - Removida a variável circular `wue_evaporative` de todas as listas de features.
  - Features harmonizadas: `{', '.join(f'`{c}`' for c in params['feats_harmonizado'])}`.
  - Features puramente climáticas (sem calendário do Hemisfério Norte): `{', '.join(f'`{c}`' for c in params['feats_clima'])}`.
- **Destaque na validação externa (Loudoun, 60 meses):** o menor MAE entre modelos de ML foi de **`{melhor_lou['mae']:.4f}`** (`{melhor_lou['modelo']}` em `{melhor_lou['experimento']}`, ganho de `{ganho_txt(melhor_lou['ganho_mae_vs_media_mes_pct'])}` vs. média do mês e `{ganho_txt(melhor_lou['ganho_mae_vs_constante_1_pct'])}` vs. constante 1).

---

## 2. Como Ler as Métricas

- **MAE** e **RMSE** estão na escala do **fator sazonal** (`1.0` = média anual da própria instalação; ex.: `1.30` = mês consome 30% acima da média anual).
- **Ganho vs média do mês:** positivo = modelo supera a média histórica do mesmo mês no conjunto de treino; negativo = pior que esse baseline.
- **Ganho vs constante 1:** positivo = modelo captura sazonalidade melhor do que assumir consumo plano o ano inteiro.

---

## 3. Validações Internas e Entre Climas

### 3.1 Validações Internas (Temporal e Instalação Nova via `GroupKFold` por `site_id`)

{sec_interna}
### 3.2 Transferência Entre Climas (The Dalles ↔ Virgínia)

{sec_climas}
---

## 4. Validação Externa em Loudoun (60 meses nunca vistos)

Loudoun (`loudoun_water`, 2019–2023) tem comportamento `continuo_moderado` (razão verão/inverno mediana `2,68×`). Comparar modelos treinados em **todos os regimes misturados** vs. apenas em **`continuo_moderado`** mostra o impacto direto da heterogeneidade da Virgínia:

{sec_loudoun}
---

## 5. Avaliação Segmentada por `regime_site`

### 5.1 Modelo Global (`virginia_instalacao_nova` OOF) avaliado separadamente por regime

Quando um único modelo é treinado misturando os 3 regimes da Virgínia, ele precisa dar uma resposta intermediária que subestima os extremos de `verao_liga_desliga` e introduz ruído nos locais `plano`:

{sec_reg_global}
### 5.2 Modelos Especialistas (treinados e validados por `GroupKFold` dentro de cada regime)

{sec_reg_esp}
---

## 6. Importância das Variáveis e Coeficientes (sem `wue_evaporative`)

{imp_md}

### Coeficientes padronizados — `RidgeCV` (`continuo_moderado`, clima puro, `alpha={params['ridge_continuo_clima_alpha']:.3f}`)

{coefs_md}

---

## 7. Contrato para o Bloco C (`src/ficha_tecnica.py`)

O fator sazonal entra como **multiplicador** do consumo médio anual estimado pela fórmula física (`Demanda_DC_anual = WUE × MW × 24`):

```text
Demanda_DC(mês) = WUE × MW × 24 × fator_sazonal(mês)
```

### Picos de verão observados por grupo/regime (referência para cenários)

{picos_md}

### Recomendação operacional para `src/ficha_tecnica.py`
1. **Artefato salvo:** `reports/modelo2_fator_sazonal_v6.joblib` (e resumo legível em `reports/fator_sazonal_parametros_v6.json`).
2. **Para The Dalles (Hemisfério Norte, regime `continuo_moderado`):** usar `modelo_continuo_harmonizado` (ou `modelo_continuo_clima`, treinado em `n={params['n_treino_continuo']}` linhas de `continuo_moderado`), sempre aplicando `clip(lower=0.1)` e normalizando a média anual prevista para `1.0` se necessário para preservar o balanço anual.
3. **Para Eldorado do Sul (Hemisfério Sul — cenários físicos):** **não** usar `mes_sin`/`mes_cos` do Hemisfério Norte (verão invertido). Usar `modelo_continuo_clima` (puramente climático) ou a **faixa de sensibilidade sazonal de verão** (`~1,25×` a `~1,45×` no regime contínuo moderado, podendo superar `2,5×` em regime híbrido liga/desliga) como cenário ilustrativo sobre `WUE × MW × 24`.

---

## 8. Limitações Declaradas

- **Mistura de regimes sem metadado de tecnologia:** na Virgínia, não há registro oficial de MW nem de tecnologia de resfriamento por instalação. A classificação `regime_site` descreve o padrão observado na água, não a tecnologia confirmada em contrato.
- **Locais `plano`:** em instalações sem sazonalidade climática (14 locais na Virgínia), nenhum modelo climático supera a constante `1.0` — o que é esperado fisicamente (consumo independente do calor).
- **Autocorrelação serial:** meses da mesma instalação não são independentes; por isso as validações centrais usam `GroupKFold` por `site_id` e validação externa em Loudoun.
- **Fator sazonal é relativo:** o alvo (`água do mês ÷ média anual`) remove o efeito de escala e **não** prevê nível absoluto em `m³/dia` (que entra via fórmula física `WUE × MW × 24`).
"""

    with open(MD, "w", encoding="utf-8") as f:
        f.write(texto)
    print(f"Relatorio v6 gerado: {MD}")
    print(
        f"Experimentos gerais: {df_geral['experimento'].nunique()} | "
        f"Experimentos por regime: {df_regime['experimento'].nunique()}"
    )


if __name__ == "__main__":
    main()
