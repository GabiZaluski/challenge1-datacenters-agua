# -*- coding: utf-8 -*-
"""Treino, validação e explicabilidade do Modelo 1 (Bloco A — demanda urbana de água).

Modela a demanda mensal municipal de água sem data centers (`log_demanda_m3_dia`)
a partir de clima, população, sazonalidade e tendência temporal usando apenas as
8 cidades limpas do Oregon (`linha_limpa_treino == True`, 2.456 linhas).

A cidade de The Dalles (`validacao_externa_the_dalles`) nunca entra no treino e
é avaliada separadamente em `pre_google` (`1996-10..2005-12`) e
`com_google_subtraido` (`2017-11..2024-09`), mantendo `wy2025_verificar` e
`google_sem_hidrometro` fora das métricas principais.

Rode a partir da raiz do repositório:
  .venv/bin/python src/train_demanda_cidade.py
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


BASE_DIR = Path(__file__).resolve().parent.parent
PANEL_PATH = BASE_DIR / "data" / "processed" / "panel_cidades.csv"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figuras"

MG_TO_M3 = 3785.411784
ANO_REF = 2010.0

TARGET_LOG = "log_demanda_m3_dia"
TARGET_M3 = "demanda_cidade_sem_dc_m3_dia"
FEATURES = [
    "temp_max_media_c",
    "precipitacao_mm",
    "dias_acima_32c",
    "log_populacao",
    "mes_sin",
    "mes_cos",
    "ano_centrado",
]

MESES_VERAO = {6, 7, 8, 9}
MESES_INVERNO = {12, 1, 2}
HOLDOUT_INICIO = "2023-10"

RIDGE_ALPHAS = np.logspace(-3, 4, 71)
RANDOM_STATE = 42

ABLACOES: dict[str, list[str]] = {
    "completo": FEATURES,
    "sem_clima": ["log_populacao", "mes_sin", "mes_cos", "ano_centrado"],
    "sem_sazonalidade_calendario": [
        "temp_max_media_c",
        "precipitacao_mm",
        "dias_acima_32c",
        "log_populacao",
        "ano_centrado",
    ],
    "sem_demografia": [
        "temp_max_media_c",
        "precipitacao_mm",
        "dias_acima_32c",
        "mes_sin",
        "mes_cos",
        "ano_centrado",
    ],
    "sem_tendencia": [
        "temp_max_media_c",
        "precipitacao_mm",
        "dias_acima_32c",
        "log_populacao",
        "mes_sin",
        "mes_cos",
    ],
    "so_demografia_e_clima": [
        "log_populacao",
        "temp_max_media_c",
        "precipitacao_mm",
        "dias_acima_32c",
    ],
}

RECORTES = {
    "ano_todo": lambda df: np.ones(len(df), dtype=bool),
    "verao_critico": lambda df: df["mes_num"].isin(MESES_VERAO).to_numpy(),
    "inverno": lambda df: df["mes_num"].isin(MESES_INVERNO).to_numpy(),
}


def _normalizar_booleano(serie: pd.Series) -> pd.Series:
    if pd.api.types.is_bool_dtype(serie):
        return serie
    return serie.astype(str).str.strip().str.lower() == "true"


def carregar_e_validar_dados() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Lê panel_cidades.csv, valida contrato e separa treino vs. The Dalles."""
    if not PANEL_PATH.exists():
        raise FileNotFoundError(f"Painel não encontrado: {PANEL_PATH}")

    df = pd.read_csv(PANEL_PATH)
    df["linha_limpa_treino"] = _normalizar_booleano(df["linha_limpa_treino"])
    df["ano_centrado"] = (
        df["ano"].astype(float) + (df["mes_num"].astype(float) - 1.0) / 12.0 - ANO_REF
    )
    df["eh_verao"] = df["mes_num"].isin(MESES_VERAO)
    df["eh_inverno"] = df["mes_num"].isin(MESES_INVERNO)

    df_treino = df[
        (df["linha_limpa_treino"]) & (df["uso_no_modelo"] == "treino_cidade_limpa")
    ].copy()
    df_dalles = df[
        (df["cidade_id"] == "the_dalles")
        & (df["uso_no_modelo"] == "validacao_externa_the_dalles")
    ].copy()

    assert len(df_treino) == 2456, f"Esperadas 2456 linhas de treino, obtidas {len(df_treino)}"
    assert df_treino["cidade_id"].nunique() == 8, (
        f"Esperadas 8 cidades no treino, obtidas {df_treino['cidade_id'].nunique()}"
    )
    assert "the_dalles" not in set(df_treino["cidade_id"]), "Vazamento: The Dalles no treino!"
    nulos_treino = int(df_treino[FEATURES + [TARGET_LOG, TARGET_M3]].isna().sum().sum())
    assert nulos_treino == 0, f"Encontrados {nulos_treino} nulos no treino limpo!"
    assert len(df_dalles) == 348, f"Esperadas 348 linhas em The Dalles, obtidas {len(df_dalles)}"

    df_treino = df_treino.sort_values(["mes", "cidade_id"]).reset_index(drop=True)
    df_dalles = df_dalles.sort_values("mes").reset_index(drop=True)

    auditoria_dalles: dict[str, dict] = {}
    cols_necessarias = FEATURES + [TARGET_LOG, TARGET_M3]
    for periodo in [
        "pre_google",
        "com_google_subtraido",
        "wy2025_verificar",
        "google_sem_hidrometro",
    ]:
        sub = df_dalles[df_dalles["periodo_the_dalles"] == periodo]
        ok_mask = sub[cols_necessarias].notna().all(axis=1)
        sub_ok = sub[ok_mask]
        sub_drop = sub[~ok_mask]
        excluidos = []
        if periodo != "google_sem_hidrometro":
            for _, row in sub_drop.iterrows():
                faltantes = [c for c in cols_necessarias if pd.isna(row[c])]
                excluidos.append({"mes": row["mes"], "faltantes": faltantes})
        auditoria_dalles[periodo] = {
            "total": int(len(sub)),
            "validos": int(len(sub_ok)),
            "verao_validos": int(sub_ok["eh_verao"].sum()),
            "inverno_validos": int(sub_ok["eh_inverno"].sum()),
            "descartados_nulos": int(len(sub_drop)),
            "detalhes_descartados": excluidos,
            "periodo_valido": (
                f"{sub_ok['mes'].min()}..{sub_ok['mes'].max()}" if len(sub_ok) else None
            ),
        }

    auditoria = {
        "n_panel_total": int(len(df)),
        "n_treino": int(len(df_treino)),
        "n_cidades_treino": int(df_treino["cidade_id"].nunique()),
        "cidades_treino": sorted(df_treino["cidade_id"].unique().tolist()),
        "periodo_treino": f"{df_treino['mes'].min()}..{df_treino['mes'].max()}",
        "holdout_inicio": HOLDOUT_INICIO,
        "the_dalles": auditoria_dalles,
    }
    return df_treino, df_dalles, auditoria


def _prever_baseline_per_capita(train_df: pd.DataFrame, test_df: pd.DataFrame) -> np.ndarray:
    lpcd_por_mes = train_df.groupby("mes_num")["litros_per_capita_dia"].mean()
    lpcd_global = float(train_df["litros_per_capita_dia"].mean())
    lpcd_prev = test_df["mes_num"].map(lpcd_por_mes).fillna(lpcd_global).to_numpy()
    return lpcd_prev * test_df["populacao"].to_numpy() / 1000.0


def _prever_baseline_mes_cidade(train_df: pd.DataFrame, test_df: pd.DataFrame) -> np.ndarray:
    media_cidade_mes = train_df.groupby(["cidade_id", "mes_num"])[TARGET_M3].mean()
    fallback_pc = _prever_baseline_per_capita(train_df, test_df)
    pares = list(zip(test_df["cidade_id"], test_df["mes_num"]))
    vals = media_cidade_mes.reindex(pares).to_numpy()
    return np.where(np.isnan(vals), fallback_pc, vals)


def treinar_e_prever_fold(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    features: list[str],
    incluir_baseline_cidade: bool,
    apenas_ridge: bool = False,
) -> tuple[dict[str, np.ndarray], dict]:
    """Ajusta modelos apenas em train_df e gera previsões em test_df (sem vazamento)."""
    y_train_log = train_df[TARGET_LOG].to_numpy()
    X_train = train_df[features]
    X_test = test_df[features]

    preds_m3: dict[str, np.ndarray] = {}
    preds_log: dict[str, np.ndarray] = {}
    info: dict = {"smearing": {}, "alpha_ridge": None, "ridge_pipeline": None, "rf_model": None}

    if not apenas_ridge:
        if incluir_baseline_cidade:
            p_base_c = _prever_baseline_mes_cidade(train_df, test_df)
            preds_m3["baseline_mes_cidade"] = p_base_c
            preds_log["baseline_mes_cidade"] = np.log(np.clip(p_base_c, 1e-6, None))

        p_base_pc = _prever_baseline_per_capita(train_df, test_df)
        preds_m3["baseline_mes_per_capita"] = p_base_pc
        preds_log["baseline_mes_per_capita"] = np.log(np.clip(p_base_pc, 1e-6, None))

    ridge_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("model", RidgeCV(alphas=RIDGE_ALPHAS)),
        ]
    )
    ridge_pipe.fit(X_train, y_train_log)
    tr_log_ridge = ridge_pipe.predict(X_train)
    smear_ridge = float(np.mean(np.exp(y_train_log - tr_log_ridge)))
    te_log_ridge = ridge_pipe.predict(X_test)
    preds_log["ridge_cv"] = te_log_ridge
    preds_m3["ridge_cv"] = smear_ridge * np.exp(te_log_ridge)
    info["smearing"]["ridge_cv"] = smear_ridge
    info["alpha_ridge"] = float(ridge_pipe.named_steps["model"].alpha_)
    info["ridge_pipeline"] = ridge_pipe

    if not apenas_ridge:
        rf = RandomForestRegressor(
            n_estimators=300,
            max_depth=5,
            min_samples_leaf=5,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
        rf.fit(X_train, y_train_log)
        tr_log_rf = rf.predict(X_train)
        smear_rf = float(np.mean(np.exp(y_train_log - tr_log_rf)))
        te_log_rf = rf.predict(X_test)
        preds_log["random_forest_d5"] = te_log_rf
        preds_m3["random_forest_d5"] = smear_rf * np.exp(te_log_rf)
        info["smearing"]["random_forest_d5"] = smear_rf
        info["rf_model"] = rf

    info["preds_log"] = preds_log
    return preds_m3, info


def calcular_metricas(
    y_real_m3: np.ndarray,
    y_pred_m3: np.ndarray,
    y_real_log: np.ndarray,
    y_pred_log: np.ndarray,
    baseline_mae_m3: float,
    eh_baseline_ref: bool,
) -> dict[str, float]:
    """Calcula métricas em m³/dia, MGD, MAPE, R², viés e escala log."""
    err = y_real_m3 - y_pred_m3
    mae_m3 = float(np.mean(np.abs(err)))
    rmse_m3 = float(np.sqrt(np.mean(err ** 2)))
    mape_pct = float(100.0 * np.mean(np.abs(err) / y_real_m3))
    r2_m3 = float(r2_score(y_real_m3, y_pred_m3))
    vies_pct = float(100.0 * np.mean((y_pred_m3 - y_real_m3) / y_real_m3))

    err_log = y_real_log - y_pred_log
    mae_log = float(np.mean(np.abs(err_log)))
    rmse_log = float(np.sqrt(np.mean(err_log ** 2)))

    ganho = (
        np.nan
        if eh_baseline_ref
        else float(100.0 * (baseline_mae_m3 - mae_m3) / baseline_mae_m3)
    )
    return {
        "mae_m3_dia": mae_m3,
        "rmse_m3_dia": rmse_m3,
        "mae_mgd": mae_m3 / MG_TO_M3,
        "rmse_mgd": rmse_m3 / MG_TO_M3,
        "mape_pct": mape_pct,
        "r2_m3_dia": r2_m3,
        "vies_pct": vies_pct,
        "mae_log": mae_log,
        "rmse_log": rmse_log,
        "ganho_mae_vs_baseline_pct": ganho,
    }


def avaliar_por_recorte(
    df_eval: pd.DataFrame,
    preds_m3: dict[str, np.ndarray],
    preds_log: dict[str, np.ndarray],
    validacao: str,
    baseline_ref: str,
    n_treino: int,
    extras: dict | None = None,
) -> list[dict]:
    """Avalia previsões nos recortes ano_todo, verao_critico e inverno."""
    y_real_m3_all = df_eval[TARGET_M3].to_numpy()
    y_real_log_all = df_eval[TARGET_LOG].to_numpy()
    linhas: list[dict] = []

    for recorte, mask_fn in RECORTES.items():
        mask = mask_fn(df_eval)
        n_te = int(mask.sum())
        if n_te == 0:
            continue
        y_r_m3 = y_real_m3_all[mask]
        y_r_log = y_real_log_all[mask]
        base_mae = float(np.mean(np.abs(y_r_m3 - preds_m3[baseline_ref][mask])))

        for modelo, pred_m3 in preds_m3.items():
            pred_log = preds_log[modelo]
            m = calcular_metricas(
                y_r_m3,
                pred_m3[mask],
                y_r_log,
                pred_log[mask],
                baseline_mae_m3=base_mae,
                eh_baseline_ref=(modelo == baseline_ref),
            )
            row = {
                "validacao": validacao,
                "recorte": recorte,
                "modelo": modelo,
                "baseline_referencia": baseline_ref,
                "n_treino": int(n_treino),
                "n_teste": n_te,
                **m,
            }
            if extras:
                row.update(extras)
            linhas.append(row)
    return linhas


def _montar_registros_predicao(
    df_eval: pd.DataFrame,
    preds_m3: dict[str, np.ndarray],
    validacao: str,
    incluir_metrica_principal: bool,
) -> pd.DataFrame:
    partes = []
    periodo_td = (
        df_eval["periodo_the_dalles"].fillna("")
        if "periodo_the_dalles" in df_eval.columns
        else pd.Series("", index=df_eval.index)
    )
    y_real = df_eval[TARGET_M3].to_numpy()
    for modelo, y_pred in preds_m3.items():
        parte = pd.DataFrame(
            {
                "validacao": validacao,
                "cidade_id": df_eval["cidade_id"].to_numpy(),
                "periodo_the_dalles": periodo_td.to_numpy(),
                "incluir_metrica_principal": bool(incluir_metrica_principal),
                "mes": df_eval["mes"].to_numpy(),
                "ano": df_eval["ano"].to_numpy(),
                "mes_num": df_eval["mes_num"].to_numpy(),
                "eh_verao": df_eval["eh_verao"].to_numpy(),
                "modelo": modelo,
                "y_real_m3_dia": y_real,
                "y_pred_m3_dia": y_pred,
                "residuo_m3_dia": y_real - y_pred,
                "razao_real_previsto": y_real / y_pred,
                "y_real_mgd": y_real / MG_TO_M3,
                "y_pred_mgd": y_pred / MG_TO_M3,
            }
        )
        partes.append(parte)
    return pd.concat(partes, ignore_index=True)


def executar_validacao_temporal(
    df_treino: pd.DataFrame,
) -> tuple[list[dict], list[pd.DataFrame]]:
    """Executa TimeSeriesSplit sobre meses únicos pré-holdout + holdout final."""
    df_pre = df_treino[df_treino["mes"] < HOLDOUT_INICIO].copy()
    df_hold = df_treino[df_treino["mes"] >= HOLDOUT_INICIO].copy()
    assert df_pre["mes"].max() < df_hold["mes"].min(), "Vazamento no holdout!"

    meses_unicos = np.array(sorted(df_pre["mes"].unique()))
    tss = TimeSeriesSplit(n_splits=5)

    dfs_oof: list[pd.DataFrame] = []
    preds_m3_oof: dict[str, list[np.ndarray]] = {}
    preds_log_oof: dict[str, list[np.ndarray]] = {}
    smear_folds: list[float] = []
    alphas_folds: list[float] = []

    for idx_tr_m, idx_te_m in tss.split(meses_unicos):
        meses_tr = set(meses_unicos[idx_tr_m])
        meses_te = set(meses_unicos[idx_te_m])
        tr_df = df_pre[df_pre["mes"].isin(meses_tr)]
        te_df = df_pre[df_pre["mes"].isin(meses_te)]
        assert tr_df["mes"].max() < te_df["mes"].min(), "Vazamento em fold temporal!"

        p_m3, info = treinar_e_prever_fold(
            tr_df, te_df, FEATURES, incluir_baseline_cidade=True
        )
        dfs_oof.append(te_df)
        for mod, vals in p_m3.items():
            preds_m3_oof.setdefault(mod, []).append(vals)
            preds_log_oof.setdefault(mod, []).append(info["preds_log"][mod])
        smear_folds.append(info["smearing"]["ridge_cv"])
        alphas_folds.append(info["alpha_ridge"])

    df_cv_eval = pd.concat(dfs_oof, ignore_index=True)
    p_m3_cv = {k: np.concatenate(v) for k, v in preds_m3_oof.items()}
    p_log_cv = {k: np.concatenate(v) for k, v in preds_log_oof.items()}

    metricas = avaliar_por_recorte(
        df_cv_eval,
        p_m3_cv,
        p_log_cv,
        validacao="temporal_cv",
        baseline_ref="baseline_mes_cidade",
        n_treino=len(df_pre),
        extras={
            "smearing_ridge": float(np.mean(smear_folds)),
            "alpha_ridge": float(np.median(alphas_folds)),
        },
    )
    preds_list = [
        _montar_registros_predicao(df_cv_eval, p_m3_cv, "temporal_cv", True)
    ]

    p_m3_hold, info_hold = treinar_e_prever_fold(
        df_pre, df_hold, FEATURES, incluir_baseline_cidade=True
    )
    metricas += avaliar_por_recorte(
        df_hold,
        p_m3_hold,
        info_hold["preds_log"],
        validacao="temporal_holdout",
        baseline_ref="baseline_mes_cidade",
        n_treino=len(df_pre),
        extras={
            "smearing_ridge": info_hold["smearing"]["ridge_cv"],
            "alpha_ridge": info_hold["alpha_ridge"],
        },
    )
    preds_list.append(
        _montar_registros_predicao(df_hold, p_m3_hold, "temporal_holdout", True)
    )
    return metricas, preds_list


def executar_validacao_loco(
    df_treino: pd.DataFrame,
) -> tuple[list[dict], pd.DataFrame, list[pd.DataFrame]]:
    """Executa Leave-One-City-Out (LOCO) nas 8 cidades limpas."""
    cidades = sorted(df_treino["cidade_id"].unique())
    dfs_te: list[pd.DataFrame] = []
    preds_m3_all: dict[str, list[np.ndarray]] = {}
    preds_log_all: dict[str, list[np.ndarray]] = {}
    linhas_por_cidade: list[dict] = []
    smear_folds: list[float] = []
    alphas_folds: list[float] = []

    for cidade in cidades:
        tr_df = df_treino[df_treino["cidade_id"] != cidade]
        te_df = df_treino[df_treino["cidade_id"] == cidade]
        assert cidade not in set(tr_df["cidade_id"]), f"Vazamento LOCO em {cidade}!"

        p_m3, info = treinar_e_prever_fold(
            tr_df, te_df, FEATURES, incluir_baseline_cidade=False
        )
        dfs_te.append(te_df)
        for mod, vals in p_m3.items():
            preds_m3_all.setdefault(mod, []).append(vals)
            preds_log_all.setdefault(mod, []).append(info["preds_log"][mod])
        smear_folds.append(info["smearing"]["ridge_cv"])
        alphas_folds.append(info["alpha_ridge"])

        linhas_cidade = avaliar_por_recorte(
            te_df,
            p_m3,
            info["preds_log"],
            validacao="loco",
            baseline_ref="baseline_mes_per_capita",
            n_treino=len(tr_df),
            extras={
                "cidade_id": cidade,
                "cidade": te_df["cidade"].iloc[0],
                "regiao_climatica": te_df["regiao_climatica"].iloc[0],
                "smearing_ridge": info["smearing"]["ridge_cv"],
                "alpha_ridge": info["alpha_ridge"],
            },
        )
        linhas_por_cidade.extend(
            [r for r in linhas_cidade if r["recorte"] in {"ano_todo", "verao_critico"}]
        )

    df_loco_eval = pd.concat(dfs_te, ignore_index=True)
    p_m3_loco = {k: np.concatenate(v) for k, v in preds_m3_all.items()}
    p_log_loco = {k: np.concatenate(v) for k, v in preds_log_all.items()}

    metricas_consolidadas = avaliar_por_recorte(
        df_loco_eval,
        p_m3_loco,
        p_log_loco,
        validacao="loco",
        baseline_ref="baseline_mes_per_capita",
        n_treino=len(df_treino),
        extras={
            "smearing_ridge": float(np.mean(smear_folds)),
            "alpha_ridge": float(np.median(alphas_folds)),
        },
    )
    preds_df = _montar_registros_predicao(df_loco_eval, p_m3_loco, "loco", True)
    df_por_cidade = pd.DataFrame(linhas_por_cidade)
    return metricas_consolidadas, df_por_cidade, [preds_df]


def executar_validacao_the_dalles(
    df_treino: pd.DataFrame, df_dalles: pd.DataFrame
) -> tuple[list[dict], list[pd.DataFrame], dict]:
    """Treina nas 8 cidades (2.456 linhas) e avalia externamente em The Dalles."""
    cols_necessarias = FEATURES + [TARGET_LOG, TARGET_M3]
    df_d_val = df_dalles[df_dalles[cols_necessarias].notna().all(axis=1)].copy()

    subconjuntos = {
        "the_dalles_pre_google": df_d_val[
            df_d_val["periodo_the_dalles"] == "pre_google"
        ].copy(),
        "the_dalles_com_google_subtraido": df_d_val[
            df_d_val["periodo_the_dalles"] == "com_google_subtraido"
        ].copy(),
        "the_dalles_limpo_combinado": df_d_val[
            df_d_val["periodo_the_dalles"].isin(["pre_google", "com_google_subtraido"])
        ].copy(),
    }
    df_wy25 = df_d_val[df_d_val["periodo_the_dalles"] == "wy2025_verificar"].copy()

    # Treina modelo final estritamente nas 8 cidades limpas e prevê todos os subconjuntos
    metricas: list[dict] = []
    preds_list: list[pd.DataFrame] = []
    info_final: dict = {}

    for nome, df_sub in subconjuntos.items():
        p_m3, info = treinar_e_prever_fold(
            df_treino, df_sub, FEATURES, incluir_baseline_cidade=False
        )
        info_final = info
        metricas += avaliar_por_recorte(
            df_sub,
            p_m3,
            info["preds_log"],
            validacao=nome,
            baseline_ref="baseline_mes_per_capita",
            n_treino=len(df_treino),
            extras={
                "smearing_ridge": info["smearing"]["ridge_cv"],
                "alpha_ridge": info["alpha_ridge"],
            },
        )
        if nome != "the_dalles_limpo_combinado":
            preds_list.append(
                _montar_registros_predicao(df_sub, p_m3, nome, True)
            )

    diag_wy25 = {}
    if not df_wy25.empty:
        p_m3_wy25, _ = treinar_e_prever_fold(
            df_treino, df_wy25, FEATURES, incluir_baseline_cidade=False
        )
        preds_list.append(
            _montar_registros_predicao(
                df_wy25, p_m3_wy25, "the_dalles_wy2025_verificar", False
            )
        )
        y_r = df_wy25[TARGET_M3].to_numpy()
        y_p = p_m3_wy25["ridge_cv"]
        diag_wy25 = {
            "n_valido": int(len(df_wy25)),
            "mae_m3_dia": float(np.mean(np.abs(y_r - y_p))),
            "mape_pct": float(100.0 * np.mean(np.abs(y_r - y_p) / y_r)),
            "vies_pct": float(100.0 * np.mean((y_p - y_r) / y_r)),
        }

    return metricas, preds_list, {**info_final, "diagnostico_wy2025": diag_wy25}


def calcular_explicabilidade_e_ablacao(
    df_treino: pd.DataFrame, df_dalles: pd.DataFrame, info_final: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extrai coeficientes padronizados do RidgeCV e roda estudo de ablação."""
    pipe: Pipeline = info_final["ridge_pipeline"]
    scaler: StandardScaler = pipe.named_steps["scaler"]
    ridge: RidgeCV = pipe.named_steps["model"]

    coef_pad = ridge.coef_
    coef_orig = coef_pad / scaler.scale_
    linhas_coef = []
    for idx, feat in enumerate(FEATURES):
        c_p = float(coef_pad[idx])
        c_o = float(coef_orig[idx])
        nota = (
            f"+1% população ≈ {c_o:+.3f}% demanda"
            if feat == "log_populacao"
            else f"+1 unid. ≈ {(np.exp(c_o) - 1.0) * 100:+.2f}% demanda"
        )
        linhas_coef.append(
            {
                "variavel": feat,
                "coef_padronizado": c_p,
                "coef_escala_original": c_o,
                "impacto_pct_por_1_dp": float((np.exp(c_p) - 1.0) * 100.0),
                "impacto_pct_por_1_unidade": float((np.exp(c_o) - 1.0) * 100.0),
                "abs_coef_padronizado": abs(c_p),
                "alpha_selecionado": float(ridge.alpha_),
                "intercepto_padronizado": float(ridge.intercept_),
                "media_treino": float(scaler.mean_[idx]),
                "dp_treino": float(scaler.scale_[idx]),
                "interpretacao": nota,
            }
        )
    df_coef = pd.DataFrame(linhas_coef).sort_values(
        "abs_coef_padronizado", ascending=False
    ).reset_index(drop=True)

    # Estudo de ablação com RidgeCV
    df_pre = df_treino[df_treino["mes"] < HOLDOUT_INICIO].copy()
    df_hold = df_treino[df_treino["mes"] >= HOLDOUT_INICIO].copy()
    cols_d = FEATURES + [TARGET_LOG, TARGET_M3]
    df_d_val = df_dalles[df_dalles[cols_d].notna().all(axis=1)].copy()
    df_d_pre = df_d_val[df_d_val["periodo_the_dalles"] == "pre_google"].copy()
    df_d_sub = df_d_val[df_d_val["periodo_the_dalles"] == "com_google_subtraido"].copy()
    cidades = sorted(df_treino["cidade_id"].unique())

    linhas_abl: list[dict] = []
    for variante, feats in ABLACOES.items():
        # 1. Temporal holdout
        p_hold, info_h = treinar_e_prever_fold(
            df_pre, df_hold, feats, incluir_baseline_cidade=False, apenas_ridge=True
        )
        # 2. LOCO
        dfs_l, p_l_m3, p_l_log = [], [], []
        for cid in cidades:
            tr_c = df_treino[df_treino["cidade_id"] != cid]
            te_c = df_treino[df_treino["cidade_id"] == cid]
            pm, inf = treinar_e_prever_fold(
                tr_c, te_c, feats, incluir_baseline_cidade=False, apenas_ridge=True
            )
            dfs_l.append(te_c)
            p_l_m3.append(pm["ridge_cv"])
            p_l_log.append(inf["preds_log"]["ridge_cv"])
        df_loco = pd.concat(dfs_l, ignore_index=True)
        loco_m3 = np.concatenate(p_l_m3)
        loco_log = np.concatenate(p_l_log)

        # 3 e 4. The Dalles pre_google e com_google_subtraido
        p_d_pre, inf_dp = treinar_e_prever_fold(
            df_treino, df_d_pre, feats, incluir_baseline_cidade=False, apenas_ridge=True
        )
        p_d_sub, inf_ds = treinar_e_prever_fold(
            df_treino, df_d_sub, feats, incluir_baseline_cidade=False, apenas_ridge=True
        )

        conjuntos = [
            ("temporal_holdout", df_hold, p_hold["ridge_cv"], info_h["preds_log"]["ridge_cv"]),
            ("loco", df_loco, loco_m3, loco_log),
            ("the_dalles_pre_google", df_d_pre, p_d_pre["ridge_cv"], inf_dp["preds_log"]["ridge_cv"]),
            ("the_dalles_com_google_subtraido", df_d_sub, p_d_sub["ridge_cv"], inf_ds["preds_log"]["ridge_cv"]),
        ]
        for val_nome, df_ev, ym3, ylog in conjuntos:
            for recorte in ("ano_todo", "verao_critico"):
                mask = RECORTES[recorte](df_ev)
                y_r = df_ev[TARGET_M3].to_numpy()[mask]
                y_rl = df_ev[TARGET_LOG].to_numpy()[mask]
                y_p = ym3[mask]
                y_pl = ylog[mask]
                err = y_r - y_p
                linhas_abl.append(
                    {
                        "variante": variante,
                        "n_features": len(feats),
                        "features": "+".join(feats),
                        "validacao": val_nome,
                        "recorte": recorte,
                        "n_teste": int(mask.sum()),
                        "mae_m3_dia": float(np.mean(np.abs(err))),
                        "rmse_m3_dia": float(np.sqrt(np.mean(err ** 2))),
                        "mape_pct": float(100.0 * np.mean(np.abs(err) / y_r)),
                        "r2_m3_dia": float(r2_score(y_r, y_p)),
                        "mae_log": float(np.mean(np.abs(y_rl - y_pl))),
                    }
                )

    df_abl = pd.DataFrame(linhas_abl)
    base_comp = df_abl[df_abl["variante"] == "completo"][
        ["validacao", "recorte", "mae_m3_dia", "mape_pct"]
    ].rename(columns={"mae_m3_dia": "mae_base", "mape_pct": "mape_base"})
    df_abl = df_abl.merge(base_comp, on=["validacao", "recorte"], how="left")
    df_abl["delta_mae_vs_completo_pct"] = (
        100.0 * (df_abl["mae_m3_dia"] - df_abl["mae_base"]) / df_abl["mae_base"]
    )
    df_abl["delta_mape_vs_completo_pp"] = df_abl["mape_pct"] - df_abl["mape_base"]
    df_abl = df_abl.drop(columns=["mae_base", "mape_base"])
    return df_coef, df_abl


def calcular_p90_e_cobertura(
    df_pred: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """Calcula P90 dos resíduos out-of-sample do RidgeCV e cobertura em The Dalles."""
    ridge_pred = df_pred[
        (df_pred["modelo"] == "ridge_cv") & (df_pred["incluir_metrica_principal"])
    ].copy()

    # Adiciona visão combinada limpa de The Dalles sem duplicar df_pred
    td_comb = ridge_pred[
        ridge_pred["validacao"].isin(
            ["the_dalles_pre_google", "the_dalles_com_google_subtraido"]
        )
    ].copy()
    td_comb["validacao"] = "the_dalles_limpo_combinado"
    ridge_all = pd.concat([ridge_pred, td_comb], ignore_index=True)

    ordem_val = [
        "temporal_cv",
        "temporal_holdout",
        "loco",
        "the_dalles_pre_google",
        "the_dalles_com_google_subtraido",
        "the_dalles_limpo_combinado",
    ]
    linhas_p90: list[dict] = []
    for val in ordem_val:
        sub_v = ridge_all[ridge_all["validacao"] == val]
        if sub_v.empty:
            continue
        for recorte in ("ano_todo", "verao_critico", "inverno"):
            if recorte == "ano_todo":
                sub = sub_v
            elif recorte == "verao_critico":
                sub = sub_v[sub_v["eh_verao"]]
            else:
                sub = sub_v[sub_v["mes_num"].isin(MESES_INVERNO)]
            if sub.empty:
                continue

            res = sub["residuo_m3_dia"].to_numpy()
            raz = sub["razao_real_previsto"].to_numpy()
            f80 = float(np.quantile(raz, 0.80))
            f90 = float(np.quantile(raz, 0.90))
            f95 = float(np.quantile(raz, 0.95))
            cob_interna = float(
                100.0
                * np.mean(sub["y_real_m3_dia"].to_numpy() <= sub["y_pred_m3_dia"].to_numpy() * f90)
            )
            p90_res = float(np.quantile(res, 0.90))
            p90_abs = float(np.quantile(np.abs(res), 0.90))

            linhas_p90.append(
                {
                    "validacao": val,
                    "recorte": recorte,
                    "n": int(len(sub)),
                    "media_real_m3_dia": float(sub["y_real_m3_dia"].mean()),
                    "media_prev_m3_dia": float(sub["y_pred_m3_dia"].mean()),
                    "p50_residuo_m3_dia": float(np.quantile(res, 0.50)),
                    "p90_residuo_m3_dia": p90_res,
                    "p90_residuo_mgd": p90_res / MG_TO_M3,
                    "p90_abs_residuo_m3_dia": p90_abs,
                    "p90_abs_residuo_mgd": p90_abs / MG_TO_M3,
                    "fator_p80": f80,
                    "fator_p90": f90,
                    "fator_p95": f95,
                    "margem_p90_pct": (f90 - 1.0) * 100.0,
                    "cobertura_interna_pct": cob_interna,
                }
            )

    df_p90 = pd.DataFrame(linhas_p90)

    # Teste de cobertura externa em The Dalles com fatores calibrados só nas 8 cidades
    td_pre = ridge_all[ridge_all["validacao"] == "the_dalles_pre_google"]
    td_sub = ridge_all[ridge_all["validacao"] == "the_dalles_com_google_subtraido"]
    alvos_td = {
        "pre_google_ano": td_pre,
        "pre_google_verao": td_pre[td_pre["eh_verao"]],
        "com_google_ano": td_sub,
        "com_google_verao": td_sub[td_sub["eh_verao"]],
    }

    coberturas_externas: dict[str, dict[str, float]] = {}
    for col_alvo in alvos_td:
        df_p90[f"cobertura_td_{col_alvo}_pct"] = np.nan

    for cal_val in ("loco", "temporal_cv"):
        for cal_rec in ("ano_todo", "verao_critico"):
            mask_row = (df_p90["validacao"] == cal_val) & (df_p90["recorte"] == cal_rec)
            if not mask_row.any():
                continue
            fator = float(df_p90.loc[mask_row, "fator_p90"].iloc[0])
            chave = f"{cal_val}_{cal_rec}"
            coberturas_externas[chave] = {"fator_p90": fator}
            for alvo_nome, df_alvo in alvos_td.items():
                cob = float(
                    100.0
                    * np.mean(
                        df_alvo["y_real_m3_dia"].to_numpy()
                        <= df_alvo["y_pred_m3_dia"].to_numpy() * fator
                    )
                )
                df_p90.loc[mask_row, f"cobertura_td_{alvo_nome}_pct"] = cob
                coberturas_externas[chave][alvo_nome] = cob

    return df_p90, coberturas_externas


def gerar_figuras(
    df_pred: pd.DataFrame,
    df_abl: pd.DataFrame,
    df_p90: pd.DataFrame,
    coberturas_externas: dict,
) -> None:
    """Gera gráficos de validação em The Dalles e de ablação/resíduos."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fator_loco_ano = coberturas_externas["loco_ano_todo"]["fator_p90"]

    # Figura 1: The Dalles Real vs RidgeCV + Banda P90 LOCO
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5), sharey=True)
    paineis = [
        ("the_dalles_pre_google", "The Dalles — Pré-Google (1996-10 a 2005-12)"),
        (
            "the_dalles_com_google_subtraido",
            "The Dalles — Pós-Google Subtraído (2017-11 a 2024-09)",
        ),
    ]
    ridge_df = df_pred[df_pred["modelo"] == "ridge_cv"].copy()
    for ax, (val_nome, titulo) in zip(axes, paineis):
        sub = ridge_df[ridge_df["validacao"] == val_nome].sort_values("mes").copy()
        datas = pd.to_datetime(sub["mes"] + "-01")
        y_real = sub["y_real_m3_dia"].to_numpy()
        y_prev = sub["y_pred_m3_dia"].to_numpy()
        y_p90 = y_prev * fator_loco_ano
        verao_mask = sub["eh_verao"].to_numpy()

        ax.fill_between(
            datas,
            y_prev,
            y_p90,
            color="#1f77b4",
            alpha=0.18,
            label=f"Margem P90 LOCO (×{fator_loco_ano:.2f})",
        )
        ax.plot(datas, y_prev, color="#1f77b4", linewidth=1.8, label="Previsto (RidgeCV)")
        ax.plot(datas, y_real, color="#222222", linewidth=1.5, label="Real (sem DC)")
        ax.scatter(
            datas[verao_mask],
            y_real[verao_mask],
            color="#d62728",
            s=24,
            zorder=4,
            label="Verão crítico (jun–set)",
        )
        mape_v = 100.0 * np.mean(np.abs(y_real - y_prev) / y_real)
        cob_v = 100.0 * np.mean(y_real <= y_p90)
        ax.set_title(f"{titulo}\nMAPE={mape_v:.1f}% | Cobertura P90 LOCO={cob_v:.1f}%")
        ax.set_xlabel("Mês")
        ax.grid(alpha=0.25)
        ax.tick_params(axis="x", rotation=25)

    axes[0].set_ylabel("Demanda urbana sem DC (m³/dia)")
    axes[0].legend(loc="upper left", fontsize=8.5)
    fig.suptitle(
        "Modelo 1 (Bloco A): Validação Externa em The Dalles — Real vs. RidgeCV",
        fontsize=13,
        fontweight="bold",
    )
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "modelo1_the_dalles_real_vs_previsto.png", dpi=150)
    plt.close(fig)

    # Figura 2: Ablação (esquerda) + Distribuição relativa verão vs inverno (direita)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))

    abl_plot = df_abl[
        (df_abl["recorte"] == "verao_critico")
        & (df_abl["validacao"].isin(["loco", "the_dalles_pre_google", "the_dalles_com_google_subtraido"]))
        & (df_abl["variante"] != "completo")
    ].copy()
    ordem_var = [
        "sem_demografia",
        "sem_clima",
        "sem_sazonalidade_calendario",
        "sem_tendencia",
        "so_demografia_e_clima",
    ]
    vals_plot = ["loco", "the_dalles_pre_google", "the_dalles_com_google_subtraido"]
    nomes_val = {
        "loco": "LOCO (8 cidades)",
        "the_dalles_pre_google": "The Dalles Pré-Google",
        "the_dalles_com_google_subtraido": "The Dalles Subtraído",
    }
    cores_val = {
        "loco": "#1f77b4",
        "the_dalles_pre_google": "#2ca02c",
        "the_dalles_com_google_subtraido": "#ff7f0e",
    }
    ys = np.arange(len(ordem_var))
    h = 0.25
    for idx, val_n in enumerate(vals_plot):
        sub_a = abl_plot[abl_plot["validacao"] == val_n].set_index("variante")
        deltas = [float(sub_a.loc[v, "delta_mae_vs_completo_pct"]) for v in ordem_var]
        ax1.barh(
            ys + (idx - 1) * h,
            deltas,
            height=h,
            label=nomes_val[val_n],
            color=cores_val[val_n],
        )
    ax1.axvline(0.0, color="black", linewidth=0.9)
    ax1.set_yticks(ys)
    ax1.set_yticklabels(ordem_var)
    ax1.invert_yaxis()
    ax1.set_xlabel("Variação no MAE vs. modelo completo (%) — verão crítico")
    ax1.set_title("Estudo de Ablação (RidgeCV)")
    ax1.legend(fontsize=8.5)
    ax1.grid(axis="x", alpha=0.25)

    # Painel direito: razão real/previsto verão vs inverno (LOCO e The Dalles combinado)
    ridge_loco = ridge_df[ridge_df["validacao"] == "loco"]
    ridge_td = ridge_df[
        ridge_df["validacao"].isin(
            ["the_dalles_pre_google", "the_dalles_com_google_subtraido"]
        )
    ]
    grupos = [
        ("LOCO Verão\n(jun–set)", ridge_loco[ridge_loco["eh_verao"]]["razao_real_previsto"].to_numpy()),
        ("LOCO Inverno\n(dez–fev)", ridge_loco[ridge_loco["mes_num"].isin(MESES_INVERNO)]["razao_real_previsto"].to_numpy()),
        ("The Dalles Verão\n(jun–set)", ridge_td[ridge_td["eh_verao"]]["razao_real_previsto"].to_numpy()),
        ("The Dalles Inverno\n(dez–fev)", ridge_td[ridge_td["mes_num"].isin(MESES_INVERNO)]["razao_real_previsto"].to_numpy()),
    ]
    bp = ax2.boxplot(
        [g[1] for g in grupos],
        patch_artist=True,
        showfliers=True,
        flierprops={"marker": "o", "markersize": 3.5, "alpha": 0.45},
    )
    ax2.set_xticklabels([g[0] for g in grupos])
    for patch, cor in zip(bp["boxes"], ["#d62728", "#1f77b4", "#ff7f0e", "#7f7f7f"]):
        patch.set_facecolor(cor)
        patch.set_alpha(0.55)
    fator_loco_verao = coberturas_externas["loco_verao_critico"]["fator_p90"]
    ax2.axhline(1.0, color="black", linestyle="-", linewidth=0.9, label="Razão = 1,00 (exato)")
    ax2.axhline(
        fator_loco_ano,
        color="#1f77b4",
        linestyle="--",
        linewidth=1.4,
        label=f"P90 LOCO ano todo (×{fator_loco_ano:.2f})",
    )
    ax2.axhline(
        fator_loco_verao,
        color="#d62728",
        linestyle=":",
        linewidth=1.6,
        label=f"P90 LOCO verão (×{fator_loco_verao:.2f})",
    )
    ax2.set_ylabel("Razão Real / Previsto (RidgeCV)")
    ax2.set_title("Distribuição de Resíduos Relativos: Verão vs. Inverno")
    ax2.legend(loc="upper left", fontsize=8.5)
    ax2.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "modelo1_residuos_e_ablacao.png", dpi=150)
    plt.close(fig)


def _tabela_md(df: pd.DataFrame, colunas: list[str], fmt: dict[str, str] | None = None) -> str:
    fmt = fmt or {}
    cabecalho = "| " + " | ".join(colunas) + " |"
    sep = "| " + " | ".join("---:" if c in fmt or df[c].dtype.kind in "fiu" else "---" for c in colunas) + " |"
    linhas = [cabecalho, sep]
    for _, row in df[colunas].iterrows():
        cels = []
        for c in colunas:
            val = row[c]
            if pd.isna(val):
                cels.append("—")
            elif c in fmt:
                cels.append(format(val, fmt[c]))
            else:
                cels.append(str(val))
        linhas.append("| " + " | ".join(cels) + " |")
    return "\n".join(linhas)


def gerar_relatorio_markdown(
    auditoria: dict,
    df_metricas: pd.DataFrame,
    df_loco_cidade: pd.DataFrame,
    df_coef: pd.DataFrame,
    df_abl: pd.DataFrame,
    df_p90: pd.DataFrame,
    coberturas_externas: dict,
    info_final: dict,
) -> str:
    """Gera reports/relatorio_modelo1_cidades.md integralmente a partir dos resultados."""
    td_aud = auditoria["the_dalles"]
    diag_wy25 = info_final.get("diagnostico_wy2025", {})

    def _pick(val: str, rec: str, mod: str) -> pd.Series:
        sub = df_metricas[
            (df_metricas["validacao"] == val)
            & (df_metricas["recorte"] == rec)
            & (df_metricas["modelo"] == mod)
        ]
        return sub.iloc[0]

    r_hold_ano = _pick("temporal_holdout", "ano_todo", "ridge_cv")
    rf_hold_ano = _pick("temporal_holdout", "ano_todo", "random_forest_d5")
    r_loco_ano = _pick("loco", "ano_todo", "ridge_cv")
    rf_loco_ano = _pick("loco", "ano_todo", "random_forest_d5")
    r_loco_ver = _pick("loco", "verao_critico", "ridge_cv")
    r_pre_ano = _pick("the_dalles_pre_google", "ano_todo", "ridge_cv")
    r_pre_ver = _pick("the_dalles_pre_google", "verao_critico", "ridge_cv")
    r_pre_inv = _pick("the_dalles_pre_google", "inverno", "ridge_cv")
    r_sub_ano = _pick("the_dalles_com_google_subtraido", "ano_todo", "ridge_cv")
    r_sub_ver = _pick("the_dalles_com_google_subtraido", "verao_critico", "ridge_cv")
    r_sub_inv = _pick("the_dalles_com_google_subtraido", "inverno", "ridge_cv")

    cob_loco_ano = coberturas_externas["loco_ano_todo"]
    cob_loco_ver = coberturas_externas["loco_verao_critico"]
    cob_cv_ano = coberturas_externas["temporal_cv_ano_todo"]

    abl_sem_cal_loco = df_abl[
        (df_abl["variante"] == "sem_sazonalidade_calendario")
        & (df_abl["validacao"] == "loco")
        & (df_abl["recorte"] == "verao_critico")
    ].iloc[0]
    abl_sem_cal_pre = df_abl[
        (df_abl["variante"] == "sem_sazonalidade_calendario")
        & (df_abl["validacao"] == "the_dalles_pre_google")
        & (df_abl["recorte"] == "verao_critico")
    ].iloc[0]
    abl_sem_cal_sub = df_abl[
        (df_abl["variante"] == "sem_sazonalidade_calendario")
        & (df_abl["validacao"] == "the_dalles_com_google_subtraido")
        & (df_abl["recorte"] == "verao_critico")
    ].iloc[0]

    partes: list[str] = []
    partes.append("# Relatório de Modelagem e Validação — Modelo 1 (Bloco A: Demanda Urbana de Água)")
    partes.append("")
    partes.append(
        "Gerado automaticamente por `src/train_demanda_cidade.py` a partir de "
        "`data/processed/panel_cidades.csv`."
    )
    partes.append("")
    partes.append("## 1. Resumo Executivo")
    partes.append("")
    partes.append(
        f"- **Treino estritamente limpo:** `{auditoria['n_treino']}` observações mensais "
        f"de `{auditoria['n_cidades_treino']}` cidades do Oregon (`{auditoria['periodo_treino']}`), "
        "sem nenhuma linha de The Dalles no treino."
    )
    partes.append(
        f"- **Modelo principal (`RidgeCV`, alpha={info_final['alpha_ridge']:.3f}, "
        f"smearing de Duan={info_final['smearing']['ridge_cv']:.4f}):** "
        f"em Leave-One-City-Out (`loco`, cidade nunca vista), atinge "
        f"MAE `{r_loco_ano['mae_m3_dia']:,.1f} m³/dia` (`{r_loco_ano['mae_mgd']:.2f} MGD`), "
        f"MAPE `{r_loco_ano['mape_pct']:.1f}%` e ganho de `{r_loco_ano['ganho_mae_vs_baseline_pct']:+.1f}%` "
        f"sobre o baseline per capita no ano todo (`{r_loco_ver['ganho_mae_vs_baseline_pct']:+.1f}%` no verão crítico)."
    )
    partes.append(
        f"- **Validação externa em The Dalles (modelo treinado nas 8 cidades):** "
        f"no verão crítico (`jun–set`), o `RidgeCV` obtém MAPE `{r_pre_ver['mape_pct']:.1f}%` "
        f"(MAE `{r_pre_ver['mae_m3_dia']:,.1f} m³/dia`) em `pre_google` e MAPE `{r_sub_ver['mape_pct']:.1f}%` "
        f"(MAE `{r_sub_ver['mae_m3_dia']:,.1f} m³/dia`) em `com_google_subtraido`. "
        f"No inverno (`dez–fev`), o erro sobe fortemente (MAPE `{r_pre_inv['mape_pct']:.1f}%` em `pre_google` "
        f"e `{r_sub_inv['mape_pct']:.1f}%` em `com_google_subtraido`), consistente com a distorção documentada de recarga de aquífero (ASR)."
    )
    partes.append(
        f"- **Diagnóstico temporal vs. espacial (memorização pela árvore):** "
        f"no `temporal_holdout` (mesmas 8 cidades no tempo), `random_forest_d5` faz "
        f"MAE `{rf_hold_ano['mae_m3_dia']:,.1f} m³/dia` vs. `{r_hold_ano['mae_m3_dia']:,.1f} m³/dia` do `RidgeCV`. "
        f"Quando precisa generalizar para uma cidade nunca vista (`loco`), o `random_forest_d5` "
        f"passa para MAE `{rf_loco_ano['mae_m3_dia']:,.1f} m³/dia` (MAPE `{rf_loco_ano['mape_pct']:.1f}%`), "
        f"enquanto o `RidgeCV` mantém MAE `{r_loco_ano['mae_m3_dia']:,.1f} m³/dia` (MAPE `{r_loco_ano['mape_pct']:.1f}%`) — "
        "confirmando o `RidgeCV` como modelo principal mais estável para transferência entre cidades."
    )
    partes.append(
        f"- **Margem conservadora P90 (para a Ficha Técnica):** "
        f"usando o fator multiplicativo calibrado em `loco` (`×{cob_loco_ano['fator_p90']:.4f}` no ano todo; "
        f"`×{cob_loco_ver['fator_p90']:.4f}` no verão crítico), a cobertura empírica em The Dalles no verão crítico "
        f"é de `{cob_loco_ano['pre_google_verao']:.1f}%` "
        f"(`pre_google`) e `{cob_loco_ano['com_google_verao']:.1f}%` (`com_google_subtraido`) com o fator anual, "
        f"e `{cob_loco_ver['pre_google_verao']:.1f}%` / `{cob_loco_ver['com_google_verao']:.1f}%` com o fator específico de verão."
    )
    partes.append("")
    partes.append("## 2. Contrato de Dados e Auditoria de The Dalles")
    partes.append("")
    partes.append(
        f"- **Treino limpo:** `{auditoria['n_treino']}` linhas (`linha_limpa_treino == True` e "
        f"`uso_no_modelo == 'treino_cidade_limpa'`), zero nulos nas 7 features e no alvo, "
        f"cidades: `{', '.join(auditoria['cidades_treino'])}`."
    )
    partes.append(
        f"- **Holdout temporal final:** últimos 24 meses limpos a partir de `{HOLDOUT_INICIO}` "
        f"(`2023-10` a `2025-09`); `TimeSeriesSplit(5)` executado sobre os **meses únicos ordenados** "
        "anteriores a `2023-10`, impedindo vazamento transversal entre cidades no mesmo mês."
    )
    partes.append("- **Auditoria de The Dalles (validação externa sem imputação silenciosa):**")
    for p_nome in ["pre_google", "com_google_subtraido", "wy2025_verificar", "google_sem_hidrometro"]:
        info_p = td_aud[p_nome]
        partes.append(
            f"  - `{p_nome}`: `{info_p['total']}` linhas no painel → `{info_p['validos']}` válidas "
            f"(`{info_p['verao_validos']}` no verão, `{info_p['inverno_validos']}` no inverno), "
            f"`{info_p['descartados_nulos']}` descartadas por nulos (`{info_p['detalhes_descartados'] if info_p['detalhes_descartados'] else 'sem alvo/clima'}`)."
        )
    if diag_wy25:
        partes.append(
            f"- **Nota diagnóstica sobre `wy2025_verificar` (FORA das métricas principais):** "
            f"nas `{diag_wy25['n_valido']}` linhas válidas, o `RidgeCV` teria MAE `{diag_wy25['mae_m3_dia']:,.1f} m³/dia`, "
            f"MAPE `{diag_wy25['mape_pct']:.1f}%` e viés `{diag_wy25['vies_pct']:+.1f}%` "
            "(consistente com anomalia de medição Mill Creek/Dog River em WY 2025)."
        )
    partes.append("")
    partes.append("## 3. Resultados Comparativos — Ano Todo vs. Verão Crítico vs. Inverno")
    partes.append("")

    fmt_metricas = {
        "mae_m3_dia": ",.1f",
        "rmse_m3_dia": ",.1f",
        "mae_mgd": ".2f",
        "mape_pct": ".1f",
        "r2_m3_dia": ".3f",
        "vies_pct": "+.1f",
        "mae_log": ".3f",
        "ganho_mae_vs_baseline_pct": "+.1f",
    }
    cols_metricas = [
        "validacao",
        "recorte",
        "modelo",
        "n_teste",
        "mae_m3_dia",
        "mae_mgd",
        "mape_pct",
        "r2_m3_dia",
        "vies_pct",
        "mae_log",
        "ganho_mae_vs_baseline_pct",
    ]

    for titulo_sec, lista_vals in [
        ("### 3.1 Validações Temporais (8 cidades)", ["temporal_cv", "temporal_holdout"]),
        ("### 3.2 Validação Espacial (Leave-One-City-Out)", ["loco"]),
        (
            "### 3.3 Validação Externa em The Dalles",
            ["the_dalles_pre_google", "the_dalles_com_google_subtraido", "the_dalles_limpo_combinado"],
        ),
    ]:
        partes.append(titulo_sec)
        partes.append("")
        sub_m = df_metricas[df_metricas["validacao"].isin(lista_vals)].copy()
        partes.append(_tabela_md(sub_m, cols_metricas, fmt_metricas))
        partes.append("")

    partes.append("### 3.4 Desempenho LOCO por Cidade (`RidgeCV` vs. Baseline e Árvore)")
    partes.append("")
    cols_cid = [
        "cidade_id",
        "regiao_climatica",
        "recorte",
        "modelo",
        "n_teste",
        "mae_m3_dia",
        "mape_pct",
        "vies_pct",
        "ganho_mae_vs_baseline_pct",
    ]
    sub_loco_c = df_loco_cidade[
        df_loco_cidade["modelo"].isin(["baseline_mes_per_capita", "ridge_cv", "random_forest_d5"])
    ].copy()
    partes.append(
        _tabela_md(
            sub_loco_c,
            cols_cid,
            {
                "mae_m3_dia": ",.1f",
                "mape_pct": ".1f",
                "vies_pct": "+.1f",
                "ganho_mae_vs_baseline_pct": "+.1f",
            },
        )
    )
    partes.append("")

    partes.append("## 4. Explicabilidade e Estudo de Ablação (`RidgeCV`)")
    partes.append("")
    partes.append(
        f"Modelo final treinado nas `{auditoria['n_treino']}` linhas limpas das 8 cidades "
        f"(`alpha={info_final['alpha_ridge']:.4f}`, `smearing={info_final['smearing']['ridge_cv']:.4f}`):"
    )
    partes.append("")
    partes.append(
        _tabela_md(
            df_coef,
            [
                "variavel",
                "coef_padronizado",
                "coef_escala_original",
                "impacto_pct_por_1_dp",
                "interpretacao",
            ],
            {
                "coef_padronizado": "+.4f",
                "coef_escala_original": "+.5f",
                "impacto_pct_por_1_dp": "+.2f",
            },
        )
    )
    partes.append("")
    partes.append("### 4.1 Ablação por bloco de features")
    partes.append("")
    partes.append(
        _tabela_md(
            df_abl,
            [
                "validacao",
                "recorte",
                "variante",
                "mae_m3_dia",
                "mape_pct",
                "delta_mae_vs_completo_pct",
                "delta_mape_vs_completo_pp",
            ],
            {
                "mae_m3_dia": ",.1f",
                "mape_pct": ".1f",
                "delta_mae_vs_completo_pct": "+.1f",
                "delta_mape_vs_completo_pp": "+.1f",
            },
        )
    )
    partes.append("")
    partes.append(
        "**Leitura crítica para transferência ao Hemisfério Sul (Eldorado do Sul):** "
        "no conjunto completo, `mes_sin` e `mes_cos` estão ancorados no calendário do Hemisfério Norte "
        "(verão em julho). Ao remover `mes_sin`/`mes_cos` (`sem_sazonalidade_calendario`) no verão crítico, "
        f"o MAE muda `{abl_sem_cal_loco['delta_mae_vs_completo_pct']:+.1f}%` em `loco`, "
        f"`{abl_sem_cal_pre['delta_mae_vs_completo_pct']:+.1f}%` em `the_dalles_pre_google` e "
        f"`{abl_sem_cal_sub['delta_mae_vs_completo_pct']:+.1f}%` em `the_dalles_com_google_subtraido`. "
        "Para aplicar o modelo a uma cidade do Hemisfério Sul sem deslocar o calendário em 6 meses, "
        "o Bloco C deve usar a versão puramente climática/demográfica ou deslocar o mês em +6 ao calcular `mes_sin`/`mes_cos`, "
        "além de ancorar o nível no consumo per capita local."
    )
    partes.append("")

    partes.append("## 5. Margem Conservadora P90 e Cobertura Empírica em The Dalles")
    partes.append("")
    partes.append(
        "Convenção de sinal: `residuo_m3_dia = y_real - y_pred` (positivo = cidade consumiu **mais** do que "
        "o modelo previu). A demanda conservadora para a Ficha Técnica usa o fator multiplicativo "
        "`Demanda_P90 = y_pred * fator_p90` (`razao_real_previsto = y_real / y_pred`)."
    )
    partes.append("")
    partes.append(
        _tabela_md(
            df_p90,
            [
                "validacao",
                "recorte",
                "n",
                "p50_residuo_m3_dia",
                "p90_residuo_m3_dia",
                "p90_residuo_mgd",
                "fator_p80",
                "fator_p90",
                "fator_p95",
                "margem_p90_pct",
                "cobertura_interna_pct",
            ],
            {
                "p50_residuo_m3_dia": "+,.1f",
                "p90_residuo_m3_dia": "+,.1f",
                "p90_residuo_mgd": "+.2f",
                "fator_p80": ".3f",
                "fator_p90": ".3f",
                "fator_p95": ".3f",
                "margem_p90_pct": "+.1f",
                "cobertura_interna_pct": ".1f",
            },
        )
    )
    partes.append("")
    partes.append("### 5.1 Teste de cobertura externa em The Dalles (fatores calibrados só nas 8 cidades)")
    partes.append("")
    df_cob = df_p90[
        (df_p90["validacao"].isin(["loco", "temporal_cv"]))
        & (df_p90["recorte"].isin(["ano_todo", "verao_critico"]))
    ].copy()
    partes.append(
        _tabela_md(
            df_cob,
            [
                "validacao",
                "recorte",
                "fator_p90",
                "cobertura_td_pre_google_ano_pct",
                "cobertura_td_pre_google_verao_pct",
                "cobertura_td_com_google_ano_pct",
                "cobertura_td_com_google_verao_pct",
            ],
            {
                "fator_p90": ".3f",
                "cobertura_td_pre_google_ano_pct": ".1f",
                "cobertura_td_pre_google_verao_pct": ".1f",
                "cobertura_td_com_google_ano_pct": ".1f",
                "cobertura_td_com_google_verao_pct": ".1f",
            },
        )
    )
    partes.append("")
    partes.append(
        f"Nota: em `temporal_cv` (`ano_todo`), o fator P90 (`×{cob_cv_ano['fator_p90']:.3f}`) "
        "reflete erro intra-cidade (onde a média histórica da cidade seria conhecida) e subestima a "
        "incerteza de transferir para uma cidade nova; já o fator calibrado em `loco` "
        f"(`×{cob_loco_ano['fator_p90']:.3f}` ano todo / `×{cob_loco_ver['fator_p90']:.3f}` verão) "
        "incorpora a variabilidade entre cidades e é a escolha recomendada quando não há calibração local prévia."
    )
    partes.append("")

    partes.append("## 6. Limitações e Contrato de Uso para `src/ficha_tecnica.py`")
    partes.append("")
    partes.append(
        "1. **Transferência de nível vs. forma (Oregon → Brasil):** as 8 cidades do Oregon têm consumo "
        "mediano de `405` a `1.117 L/hab/dia` (com `Burns` chegando a `~1.506 L/hab/dia` médios), muito acima "
        "do padrão brasileiro (`~150 L/hab/dia`). O modelo transfere **sensibilidade climática e forma sazonal**, "
        "não o nível absoluto de outro país — para Eldorado do Sul, ancorar o nível em SNIS/Corsan."
    )
    partes.append(
        "2. **Distorção de inverno em The Dalles (ASR):** entre dez–fev, a captação inclui recarga de aquífero; "
        "o desempenho representativo da demanda urbana está no recorte `verao_critico` (jun–set)."
    )
    partes.append(
        "3. **Autocorrelação serial e tamanho da amostra espacial:** as 2.456 linhas pertencem a apenas 8 cidades; "
        "erros de cidade nova (`loco`) dominam a incerteza total frente aos erros temporais."
    )
    partes.append(
        "4. **Uso do artefato salvo (`reports/modelo1_ridge_demanda_cidade.joblib`):**\n"
        "   - Carregar `art = joblib.load('reports/modelo1_ridge_demanda_cidade.joblib')`.\n"
        "   - Calcular `ano_centrado = ano + (mes_num - 1)/12 - art['ano_ref']`.\n"
        "   - Prever `demanda_m3_dia = art['smearing_duan'] * np.exp(art['pipeline'].predict(X[art['features']]))`.\n"
        "   - Aplicar margem P90 correspondente (ex.: `art['p90_fatores']['loco_verao_critico']` quando aplicável a cidade sem histórico)."
    )
    partes.append("")
    return "\n".join(partes)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    df_treino, df_dalles, auditoria = carregar_e_validar_dados()
    print(
        f"Dados validados: {auditoria['n_treino']} treino "
        f"({auditoria['n_cidades_treino']} cidades, {auditoria['periodo_treino']}); "
        f"348 The Dalles (separadas)."
    )

    met_temp, preds_temp = executar_validacao_temporal(df_treino)
    met_loco, df_loco_cidade, preds_loco = executar_validacao_loco(df_treino)
    met_td, preds_td, info_final = executar_validacao_the_dalles(df_treino, df_dalles)

    df_metricas = pd.DataFrame(met_temp + met_loco + met_td)
    df_pred = pd.concat(preds_temp + preds_loco + preds_td, ignore_index=True)

    df_coef, df_abl = calcular_explicabilidade_e_ablacao(df_treino, df_dalles, info_final)
    df_p90, coberturas_externas = calcular_p90_e_cobertura(df_pred)

    gerar_figuras(df_pred, df_abl, df_p90, coberturas_externas)

    # Persistência em CSV
    df_metricas.round(6).to_csv(REPORTS_DIR / "modelo1_metricas.csv", index=False)
    df_loco_cidade.round(6).to_csv(REPORTS_DIR / "modelo1_loco_por_cidade.csv", index=False)
    df_coef.round(6).to_csv(REPORTS_DIR / "modelo1_coeficientes.csv", index=False)
    df_abl.round(6).to_csv(REPORTS_DIR / "modelo1_ablacao.csv", index=False)
    df_p90.round(6).to_csv(REPORTS_DIR / "modelo1_residuos_p90.csv", index=False)
    df_pred.round(6).to_csv(REPORTS_DIR / "modelo1_predicoes.csv", index=False)

    p90_fatores = {}
    for _, row in df_p90.iterrows():
        p90_fatores[f"{row['validacao']}_{row['recorte']}"] = float(row["fator_p90"])

    artefato = {
        "pipeline": info_final["ridge_pipeline"],
        "features": FEATURES,
        "ano_ref": ANO_REF,
        "mg_to_m3": MG_TO_M3,
        "smearing_duan": info_final["smearing"]["ridge_cv"],
        "alpha": info_final["alpha_ridge"],
        "p90_fatores": p90_fatores,
        "n_treino": auditoria["n_treino"],
        "cidades_treino": auditoria["cidades_treino"],
    }
    joblib.dump(artefato, REPORTS_DIR / "modelo1_ridge_demanda_cidade.joblib")

    resumo_json = {
        "auditoria": auditoria,
        "modelo_principal": {
            "nome": "ridge_cv",
            "alpha": info_final["alpha_ridge"],
            "smearing_duan": info_final["smearing"]["ridge_cv"],
            "ano_ref": ANO_REF,
            "features": FEATURES,
        },
        "metricas_principais": df_metricas[
            df_metricas["modelo"].isin(["baseline_mes_cidade", "baseline_mes_per_capita", "ridge_cv", "random_forest_d5"])
        ].round(6).to_dict(orient="records"),
        "coeficientes_padronizados": df_coef.round(6).to_dict(orient="records"),
        "p90_residuos": df_p90.round(6).to_dict(orient="records"),
        "coberturas_externas_the_dalles": coberturas_externas,
        "diagnostico_wy2025_fora_metrica": info_final.get("diagnostico_wy2025", {}),
    }
    (REPORTS_DIR / "modelo1_resumo.json").write_text(
        json.dumps(resumo_json, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md = gerar_relatorio_markdown(
        auditoria=auditoria,
        df_metricas=df_metricas,
        df_loco_cidade=df_loco_cidade,
        df_coef=df_coef,
        df_abl=df_abl,
        df_p90=df_p90,
        coberturas_externas=coberturas_externas,
        info_final=info_final,
    )
    (REPORTS_DIR / "relatorio_modelo1_cidades.md").write_text(md, encoding="utf-8")

    # Resumo no terminal
    print("\n=== RESUMO MODELO 1 (BLOCO A — RIDGE_CV vs BASELINES E RF) ===")
    resumo_cols = [
        "validacao",
        "recorte",
        "modelo",
        "mae_m3_dia",
        "mape_pct",
        "r2_m3_dia",
        "ganho_mae_vs_baseline_pct",
    ]
    print(df_metricas[df_metricas["recorte"].isin(["ano_todo", "verao_critico"])][resumo_cols].round(3).to_string(index=False))

    print("\n=== COEFICIENTES PADRONIZADOS (RidgeCV) ===")
    print(df_coef[["variavel", "coef_padronizado", "impacto_pct_por_1_dp"]].round(4).to_string(index=False))

    print("\n=== COBERTURA P90 EXTERNA EM THE DALLES ===")
    print(json.dumps(coberturas_externas, indent=2))
    print("\nArtefatos gravados em reports/ com sucesso.")


if __name__ == "__main__":
    main()
