# -*- coding: utf-8 -*-
"""Treino e validacao do fator sazonal do consumo de agua de data centers (v6).

O que muda em relacao a v5:
- Leitura migrada para o painel harmonizado `data/processed/panel_datacenters_sazonal.csv`
  (clima Open-Meteo padronizado para Virginia, The Dalles e Loudoun).
- Bug de filtro de reforma corrigido (`columbiard` -> `columbia_rd` + checagem explicita
  de `flag_reforma` e `usar_treino == True`, com assercao de zero linhas de reforma).
- Remocao de `wue_evaporative` das features (elimina circularidade com clima).
- Inclusao de Loudoun (`papel_sugerido == 'validacao_externa'`, 60 linhas) como
  validacao externa sem vazamento.
- Avaliacao segmentada por `regime_site` (`continuo_moderado`, `plano`,
  `verao_liga_desliga`), tanto por modelo global quanto por modelos especificos de regime.
- Exportacao de artefatos para o Bloco C (`reports/modelo2_fator_sazonal_v6.joblib` e
  `reports/fator_sazonal_parametros_v6.json`).

Rode a partir da raiz do repositorio:
  python src/train.py
"""
from __future__ import annotations

import json
import os
from datetime import date

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
REP = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)

PAINEL_CSV = os.path.join(PROC, "panel_datacenters_sazonal.csv")
TARGET = "fator_sazonal"
ANO_TESTE_VIRGINIA = 2025
EXCLUIR_SITE_ANO = {("columbia_rd", 2025), ("columbia_rd", 2026)}
RF_ARVORES = 200
RF_MAX_DEPTH = 6
SEMENTE = 42

# Variaveis harmonizadas (Open-Meteo) - SEM wue_evaporative (evita circularidade)
FEATS_HARMONIZADO = [
    "temperature_mean",
    "temperature_max",
    "hot_days",
    "precipitation_sum",
    "mes_sin",
    "mes_cos",
]
# Variaveis puramente climaticas (sem calendario fixo do Hemisferio Norte)
FEATS_CLIMA = [
    "temperature_mean",
    "temp_mean_sq",
    "temperature_max",
    "hot_days",
    "precipitation_sum",
]

REGIMES_ORDEM = ["continuo_moderado", "plano", "verao_liga_desliga"]


def carregar_painel() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Carrega e audita data/processed/panel_datacenters_sazonal.csv."""
    if not os.path.exists(PAINEL_CSV):
        raise FileNotFoundError(
            f"{PAINEL_CSV} nao encontrado. Rode primeiro: python src/preparar_modelo2.py"
        )
    bruto = pd.read_csv(PAINEL_CSV)

    # Garantir tipos booleanos limpos
    for col in ("usar_treino", "flag_reforma"):
        if col in bruto.columns:
            bruto[col] = bruto[col].astype(bool)

    # Dupla trava defensiva: usar_treino == True, flag_reforma == False e EXCLUIR_SITE_ANO
    site_norm = bruto["site_id"].astype(str).str.lower()
    anos_int = bruto["year"].astype(int)
    mascara_reforma_explicita = [
        (s, a) in EXCLUIR_SITE_ANO for s, a in zip(site_norm, anos_int)
    ]
    usavel = bruto[
        (bruto["usar_treino"])
        & (~bruto["flag_reforma"])
        & (~np.array(mascara_reforma_explicita))
    ].copy()

    # Assercao obrigatoria (Issue #1): zero linhas de reforma de columbia_rd (2025/2026)
    vazou_reforma = usavel[
        (usavel["site_id"].astype(str).str.lower() == "columbia_rd")
        & (usavel["year"].astype(int).isin([2025, 2026]))
    ]
    assert len(vazou_reforma) == 0, (
        f"ERRO: {len(vazou_reforma)} linhas de reforma de columbia_rd entraram no treino!"
    )
    assert int(usavel["flag_reforma"].sum()) == 0, "ERRO: linhas com flag_reforma==True entraram!"

    # Conferir ausencia de nulos nas features harmonizadas e alvo
    cols_check = sorted(set(FEATS_HARMONIZADO + FEATS_CLIMA + [TARGET]))
    nulos = usavel[cols_check].isna().sum()
    assert int(nulos.sum()) == 0, f"ERRO: nulos inesperados nas linhas usaveis:\n{nulos[nulos > 0]}"

    # Conferir que wue_evaporative nao esta em nenhuma lista de features
    assert "wue_evaporative" not in FEATS_HARMONIZADO and "wue_evaporative" not in FEATS_CLIMA

    vir = usavel[(usavel["grupo"] == "virginia_pw") & (usavel["papel_sugerido"] == "treino")].copy()
    dal = usavel[(usavel["grupo"] == "the_dalles") & (usavel["papel_sugerido"] == "treino")].copy()
    lou = usavel[
        (usavel["grupo"] == "loudoun_agregado") & (usavel["papel_sugerido"] == "validacao_externa")
    ].copy()

    n_reforma_barradas = int(
        (
            (bruto["site_id"].astype(str).str.lower() == "columbia_rd")
            & (bruto["year"].astype(int).isin([2025, 2026]))
        ).sum()
    )
    auditoria = {
        "linhas_brutas": int(len(bruto)),
        "linhas_usaveis_total": int(len(usavel)),
        "linhas_virginia_treino": int(len(vir)),
        "sites_virginia_treino": int(vir["site_id"].nunique()),
        "linhas_dalles_treino": int(len(dal)),
        "sites_dalles_treino": sorted(dal["site_id"].unique().tolist()),
        "linhas_loudoun_externa": int(len(lou)),
        "columbia_rd_reforma_barradas": n_reforma_barradas,
        "columbia_rd_reforma_no_treino": 0,
    }
    return vir, dal, lou, auditoria


def ajustar_e_prever(
    treino: pd.DataFrame, teste: pd.DataFrame, feats: list[str]
) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Ajusta baselines e modelos apenas no treino e retorna predicoes no teste."""
    y_tr = treino[TARGET].to_numpy()
    media_mes = treino.groupby("month")[TARGET].mean()
    preds: dict[str, np.ndarray] = {
        "baseline_media_mes": teste["month"].map(media_mes).fillna(float(np.mean(y_tr))).to_numpy(),
        "baseline_constante_1": np.ones(len(teste), dtype=float),
    }

    lr = LinearRegression().fit(treino[feats], y_tr)
    preds["regressao_linear"] = lr.predict(teste[feats])

    ridge = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-2, 3, 25))),
        ]
    )
    ridge.fit(treino[feats], y_tr)
    preds["ridge_cv"] = ridge.predict(teste[feats])

    rf = RandomForestRegressor(
        n_estimators=RF_ARVORES,
        max_depth=RF_MAX_DEPTH,
        min_samples_leaf=3,
        random_state=SEMENTE,
        n_jobs=-1,
    )
    rf.fit(treino[feats], y_tr)
    preds["random_forest"] = rf.predict(teste[feats])

    return preds, {"regressao_linear": lr, "ridge_cv": ridge, "random_forest": rf}


def calcular_metricas(
    experimento: str,
    categoria: str,
    regime_avaliado: str,
    y_real: np.ndarray,
    preds: dict[str, np.ndarray],
    n_treino: int,
    feats: list[str],
) -> list[dict]:
    """Calcula MAE, RMSE, ganho vs baseline_media_mes e ganho vs baseline_constante_1."""
    y_real = np.asarray(y_real, dtype=float)
    mae_mes = float(np.mean(np.abs(y_real - preds["baseline_media_mes"])))
    mae_const = float(np.mean(np.abs(y_real - preds["baseline_constante_1"])))
    linhas = []
    for modelo, y_prev in preds.items():
        y_prev = np.asarray(y_prev, dtype=float)
        mae = float(np.mean(np.abs(y_real - y_prev)))
        rmse = float(np.sqrt(np.mean((y_real - y_prev) ** 2)))
        ganho_mes = (
            np.nan
            if modelo == "baseline_media_mes"
            else 100.0 * (mae_mes - mae) / mae_mes
        )
        ganho_const = (
            np.nan
            if modelo == "baseline_constante_1"
            else 100.0 * (mae_const - mae) / mae_const
        )
        linhas.append(
            {
                "experimento": experimento,
                "categoria": categoria,
                "regime_avaliado": regime_avaliado,
                "modelo": modelo,
                "mae": mae,
                "rmse": rmse,
                "ganho_mae_vs_media_mes_pct": ganho_mes,
                "ganho_mae_vs_constante_1_pct": ganho_const,
                "n_treino": int(n_treino),
                "n_teste": int(len(y_real)),
                "variaveis": "+".join(feats),
            }
        )
    return linhas


def avaliar_split(
    experimento: str,
    categoria: str,
    treino: pd.DataFrame,
    teste: pd.DataFrame,
    feats: list[str],
    regime_avaliado: str = "todos",
) -> tuple[list[dict], dict[str, object], dict[str, np.ndarray]]:
    treino = treino.dropna(subset=feats + [TARGET])
    teste = teste.dropna(subset=feats + [TARGET])
    if len(treino) < 20 or len(teste) < 12:
        print(f"AVISO: {experimento} pulado (treino={len(treino)}, teste={len(teste)}).")
        return [], {}, {}
    preds, modelos = ajustar_e_prever(treino, teste, feats)
    linhas = calcular_metricas(
        experimento, categoria, regime_avaliado, teste[TARGET].to_numpy(), preds, len(treino), feats
    )
    return linhas, modelos, preds


def avaliar_grupos(
    experimento: str,
    categoria: str,
    df: pd.DataFrame,
    feats: list[str],
    n_splits: int,
    regime_avaliado: str = "todos",
) -> tuple[list[dict], pd.DataFrame]:
    """GroupKFold por site_id (instalacao inteira fora do treino em cada fold)."""
    df = df.dropna(subset=feats + [TARGET]).reset_index(drop=True)
    n_grupos = df["site_id"].nunique()
    if n_grupos < 2 or len(df) < 24:
        print(f"AVISO: {experimento} pulado (grupos={n_grupos}, linhas={len(df)}).")
        return [], pd.DataFrame()

    gkf = GroupKFold(n_splits=min(n_splits, n_grupos))
    preds_all: dict[str, np.ndarray] = {}
    for idx_tr, idx_te in gkf.split(df, groups=df["site_id"]):
        preds, _ = ajustar_e_prever(df.iloc[idx_tr], df.iloc[idx_te], feats)
        for nome, valores in preds.items():
            if nome not in preds_all:
                preds_all[nome] = np.empty(len(df), dtype=float)
            preds_all[nome][idx_te] = valores

    linhas = calcular_metricas(
        experimento, categoria, regime_avaliado, df[TARGET].to_numpy(), preds_all, len(df), feats
    )
    oof = df[["grupo", "site_id", "year", "month", "regime_site", TARGET]].copy()
    for nome, valores in preds_all.items():
        oof[f"pred_{nome}"] = valores
    return linhas, oof


def exportar_artefato_bloco_c(
    vir: pd.DataFrame, dal: pd.DataFrame, lou: pd.DataFrame
) -> dict:
    """Treina e salva o artefato do fator sazonal para consumo do Bloco C (ficha_tecnica.py)."""
    vir_cont = vir[vir["regime_site"] == "continuo_moderado"].copy()
    treino_cont = pd.concat([dal, vir_cont], ignore_index=True)

    # Modelo puramente climatico (recomendado para transferencia Hemisferio Sul / Eldorado)
    modelo_clima_cont = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-2, 3, 25))),
        ]
    )
    modelo_clima_cont.fit(treino_cont[FEATS_CLIMA], treino_cont[TARGET].to_numpy())

    # Modelo harmonizado (clima + calendario Hemisferio Norte, para The Dalles / EUA)
    modelo_harm_cont = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-2, 3, 25))),
        ]
    )
    modelo_harm_cont.fit(treino_cont[FEATS_HARMONIZADO], treino_cont[TARGET].to_numpy())

    # Modelo especifico de The Dalles (clima puro, referencia local)
    modelo_dalles_clima = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-2, 3, 25))),
        ]
    )
    modelo_dalles_clima.fit(dal[FEATS_CLIMA], dal[TARGET].to_numpy())

    def curva_mensal(df_sub: pd.DataFrame) -> dict[str, dict[str, float]]:
        g = df_sub.groupby("month")[TARGET]
        res = {}
        for m in range(1, 13):
            if m in g.groups:
                vals = g.get_group(m).to_numpy()
                res[str(m)] = {
                    "media": round(float(np.mean(vals)), 4),
                    "mediana": round(float(np.median(vals)), 4),
                    "p90": round(float(np.quantile(vals, 0.90)), 4),
                    "n": int(len(vals)),
                }
        return res

    curvas = {
        "the_dalles_continuo": curva_mensal(dal),
        "loudoun_externa_continuo": curva_mensal(lou),
        "virginia_continuo_moderado": curva_mensal(vir_cont),
        "virginia_verao_liga_desliga": curva_mensal(
            vir[vir["regime_site"] == "verao_liga_desliga"]
        ),
        "virginia_plano": curva_mensal(vir[vir["regime_site"] == "plano"]),
    }

    # Resumo de picos de verao (jun-ago no Hemisferio Norte)
    def pico_verao(df_sub: pd.DataFrame) -> dict[str, float]:
        verao = df_sub[df_sub["month"].isin([6, 7, 8])][TARGET].to_numpy()
        return {
            "media_verao": round(float(np.mean(verao)), 4),
            "mediana_verao": round(float(np.median(verao)), 4),
            "p90_verao": round(float(np.quantile(verao, 0.90)), 4),
            "max_mensal_medio": round(float(df_sub.groupby("month")[TARGET].mean().max()), 4),
        }

    picos = {
        "the_dalles_continuo": pico_verao(dal),
        "loudoun_externa_continuo": pico_verao(lou),
        "virginia_continuo_moderado": pico_verao(vir_cont),
        "virginia_verao_liga_desliga": pico_verao(
            vir[vir["regime_site"] == "verao_liga_desliga"]
        ),
    }

    artefato = {
        "versao": "v6",
        "data_treino": str(date.today()),
        "alvo": TARGET,
        "feats_clima": FEATS_CLIMA,
        "feats_harmonizado": FEATS_HARMONIZADO,
        "modelo_continuo_clima": modelo_clima_cont,
        "modelo_continuo_harmonizado": modelo_harm_cont,
        "modelo_dalles_clima": modelo_dalles_clima,
        "n_treino_continuo": int(len(treino_cont)),
        "curvas_mensais_referencia": curvas,
        "picos_verao_referencia": picos,
        "nota_uso_bloco_c": (
            "Para cidades do Hemisferio Norte (The Dalles), usar modelo_continuo_harmonizado "
            "ou modelo_continuo_clima (clip >= 0.1). Para Hemisferio Sul (Eldorado do Sul), "
            "usar exclusivamente modelo_continuo_clima (sem mes_sin/mes_cos do HN) ou a faixa "
            "de pico de verao de picos_verao_referencia como sensibilidade fisica."
        ),
    }
    joblib.dump(artefato, os.path.join(REP, "modelo2_fator_sazonal_v6.joblib"))

    # Tambem salva versao JSON legivel (sem objetos sklearn) para auditoria e Bloco C
    parametros_json = {
        k: v
        for k, v in artefato.items()
        if not k.startswith("modelo_")
    }
    parametros_json["ridge_continuo_clima_alpha"] = float(
        modelo_clima_cont.named_steps["ridge"].alpha_
    )
    parametros_json["ridge_continuo_clima_coefs"] = {
        f: round(float(c), 4)
        for f, c in zip(FEATS_CLIMA, modelo_clima_cont.named_steps["ridge"].coef_)
    }
    parametros_json["ridge_continuo_harmonizado_alpha"] = float(
        modelo_harm_cont.named_steps["ridge"].alpha_
    )
    parametros_json["ridge_continuo_harmonizado_coefs"] = {
        f: round(float(c), 4)
        for f, c in zip(FEATS_HARMONIZADO, modelo_harm_cont.named_steps["ridge"].coef_)
    }
    with open(os.path.join(REP, "fator_sazonal_parametros_v6.json"), "w", encoding="utf-8") as f:
        json.dump(parametros_json, f, ensure_ascii=False, indent=2)

    return parametros_json


def main() -> None:
    vir, dal, lou, auditoria = carregar_painel()
    print("=== Auditoria de Entrada (v6 — panel_datacenters_sazonal.csv) ===")
    print(
        f"Painel bruto: {auditoria['linhas_brutas']} linhas -> "
        f"{auditoria['linhas_usaveis_total']} usaveis (0 nulos nas features harmonizadas)."
    )
    print(
        f"Treino Virginia: {auditoria['linhas_virginia_treino']} linhas "
        f"({auditoria['sites_virginia_treino']} instalacoes, anos {sorted(vir['year'].unique().tolist())})"
    )
    print(
        f"Treino The Dalles: {auditoria['linhas_dalles_treino']} linhas "
        f"({len(auditoria['sites_dalles_treino'])} campi: {auditoria['sites_dalles_treino']})"
    )
    print(
        f"Validacao externa Loudoun: {auditoria['linhas_loudoun_externa']} linhas "
        f"(anos {sorted(lou['year'].unique().tolist())}, regime={lou['regime_site'].unique().tolist()})"
    )
    print(
        f"Check reforma columbia_rd (2025/2026): {auditoria['columbia_rd_reforma_barradas']} "
        f"linhas barradas, {auditoria['columbia_rd_reforma_no_treino']} no treino (OK)."
    )
    print(f"Features harmonizadas (sem wue_evaporative): {FEATS_HARMONIZADO}")

    vir_cont = vir[vir["regime_site"] == "continuo_moderado"].copy()
    comb_todos = pd.concat([vir, dal], ignore_index=True)
    comb_cont = pd.concat([vir_cont, dal], ignore_index=True)

    linhas_gerais: list[dict] = []

    # 1. Validacoes internas (Virginia e The Dalles)
    treino_v = vir[vir["year"] < ANO_TESTE_VIRGINIA]
    teste_v = vir[vir["year"] == ANO_TESTE_VIRGINIA]
    res, modelos_temp, _ = avaliar_split(
        "virginia_temporal", "interna", treino_v, teste_v, FEATS_HARMONIZADO
    )
    linhas_gerais += res

    res, oof_vir = avaliar_grupos(
        "virginia_instalacao_nova", "interna", vir, FEATS_HARMONIZADO, n_splits=10
    )
    linhas_gerais += res

    res, _ = avaliar_grupos(
        "dalles_campus_novo",
        "interna",
        dal,
        FEATS_HARMONIZADO,
        n_splits=dal["site_id"].nunique(),
        regime_avaliado="continuo_moderado",
    )
    linhas_gerais += res

    # 2. Transferencia entre climas (The Dalles <-> Virginia)
    res, _, _ = avaliar_split(
        "dalles_para_virginia_todos", "entre_climas", dal, vir, FEATS_HARMONIZADO
    )
    linhas_gerais += res

    res, _, _ = avaliar_split(
        "dalles_para_virginia_continuo",
        "entre_climas",
        dal,
        vir_cont,
        FEATS_HARMONIZADO,
        regime_avaliado="continuo_moderado",
    )
    linhas_gerais += res

    res, _, _ = avaliar_split(
        "virginia_todos_para_dalles",
        "entre_climas",
        vir,
        dal,
        FEATS_HARMONIZADO,
        regime_avaliado="continuo_moderado",
    )
    linhas_gerais += res

    res, _, _ = avaliar_split(
        "virginia_continuo_para_dalles",
        "entre_climas",
        vir_cont,
        dal,
        FEATS_HARMONIZADO,
        regime_avaliado="continuo_moderado",
    )
    linhas_gerais += res

    # 3. Validacao externa em Loudoun (60 linhas, papel_sugerido == 'validacao_externa')
    for nome_exp, df_tr, feats_exp in [
        ("dalles_para_loudoun", dal, FEATS_HARMONIZADO),
        ("virginia_todos_para_loudoun", vir, FEATS_HARMONIZADO),
        ("virginia_continuo_para_loudoun", vir_cont, FEATS_HARMONIZADO),
        ("combinado_continuo_para_loudoun", comb_cont, FEATS_HARMONIZADO),
        ("combinado_continuo_clima_para_loudoun", comb_cont, FEATS_CLIMA),
        ("combinado_todos_para_loudoun", comb_todos, FEATS_HARMONIZADO),
    ]:
        res, _, _ = avaliar_split(
            nome_exp,
            "validacao_externa_loudoun",
            df_tr,
            lou,
            feats_exp,
            regime_avaliado="continuo_moderado",
        )
        linhas_gerais += res

    # 4. Avaliacao segmentada por regime_site (Issue #2)
    linhas_regime: list[dict] = []

    # 4a. Modelo global (virginia_instalacao_nova OOF) avaliado em cada regime_site
    for reg in REGIMES_ORDEM:
        sub = oof_vir[oof_vir["regime_site"] == reg]
        preds_sub = {
            m: sub[f"pred_{m}"].to_numpy()
            for m in (
                "baseline_media_mes",
                "baseline_constante_1",
                "regressao_linear",
                "ridge_cv",
                "random_forest",
            )
        }
        linhas_regime += calcular_metricas(
            f"global_oof_em_{reg}",
            "regime_modelo_global",
            reg,
            sub[TARGET].to_numpy(),
            preds_sub,
            len(oof_vir),
            FEATS_HARMONIZADO,
        )

    # 4b. Modelos treinados e validados (GroupKFold por site_id) DENTRO de cada regime_site
    for reg in REGIMES_ORDEM:
        sub_vir = vir[vir["regime_site"] == reg].copy()
        n_sites = sub_vir["site_id"].nunique()
        res_reg, _ = avaliar_grupos(
            f"virginia_regime_{reg}",
            "regime_especialista",
            sub_vir,
            FEATS_HARMONIZADO,
            n_splits=min(10, n_sites),
            regime_avaliado=reg,
        )
        linhas_regime += res_reg

    # 4c. Combinado continuo_moderado (The Dalles + Virginia continuo_moderado) em GroupKFold
    res_cc, _ = avaliar_grupos(
        "combinado_regime_continuo_moderado",
        "regime_especialista",
        comb_cont,
        FEATS_HARMONIZADO,
        n_splits=min(10, comb_cont["site_id"].nunique()),
        regime_avaliado="continuo_moderado",
    )
    linhas_regime += res_cc

    # Salvar CSVs principais
    df_metricas = pd.DataFrame(linhas_gerais).round(4)
    df_metricas.to_csv(os.path.join(REP, "metricas_validacao_v6.csv"), index=False)

    df_regime = pd.DataFrame(linhas_regime).round(4)
    df_regime.to_csv(os.path.join(REP, "metricas_por_regime_v6.csv"), index=False)

    # Importancia das variaveis (Random Forest em virginia_temporal + coeficientes Ridge em continuo)
    if "random_forest" in modelos_temp:
        rf_temp = modelos_temp["random_forest"]
        imp = (
            pd.DataFrame(
                {
                    "variavel": FEATS_HARMONIZADO,
                    "importancia_rf_virginia_temporal": rf_temp.feature_importances_,
                }
            )
            .sort_values("importancia_rf_virginia_temporal", ascending=False)
            .round(4)
        )
        imp.to_csv(os.path.join(REP, "importancia_variaveis_v6.csv"), index=False)
        print("\nImportancia das variaveis (Random Forest, virginia_temporal — SEM wue_evaporative):")
        print(imp.to_string(index=False))

    # Exportar artefato e parametros para Bloco C
    params_bloco_c = exportar_artefato_bloco_c(vir, dal, lou)

    # Salvar resumo de auditoria em JSON
    with open(os.path.join(REP, "auditoria_modelo2_v6.json"), "w", encoding="utf-8") as f:
        json.dump(auditoria, f, ensure_ascii=False, indent=2)

    cols_print = [
        "experimento",
        "modelo",
        "mae",
        "rmse",
        "ganho_mae_vs_media_mes_pct",
        "n_treino",
        "n_teste",
    ]
    print("\n=== Metricas gerais (reports/metricas_validacao_v6.csv) ===")
    print(df_metricas[cols_print].to_string(index=False))

    print("\n=== Metricas por regime_site (reports/metricas_por_regime_v6.csv) ===")
    print(df_regime[cols_print].to_string(index=False))

    print("\n=== Picos de verao de referencia (Bloco C) ===")
    print(json.dumps(params_bloco_c["picos_verao_referencia"], indent=2))
    print(
        "\nArquivos salvos em reports/: metricas_validacao_v6.csv, metricas_por_regime_v6.csv, "
        "importancia_variaveis_v6.csv, auditoria_modelo2_v6.json, "
        "fator_sazonal_parametros_v6.json, modelo2_fator_sazonal_v6.joblib"
    )


if __name__ == "__main__":
    main()
