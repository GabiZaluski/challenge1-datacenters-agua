# -*- coding: utf-8 -*-
"""Treino do modelo de fator sazonal (agua por kWh x clima), versao 3.

Melhorias em relacao a v2:
- Integra a serie mensal da Virginia (virginia_agua_instalacoes_mensal_fator_sazonal.xlsx).
- Treina modelo mensal separado (granularidade mensal) alem do anual.
- Mantem o modelo anual como referencia.

Rode a partir da raiz do repositorio:
  python src/train.py
"""
import os
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
REP = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)

# --- Parte A: modelo anual (Meta + Microsoft), igual a v2 ---
agua = pd.read_csv(os.path.join(PROC, "painel_agua_clima.csv"))
df = agua[~agua["baixa_confianca"]].copy()
df = df.dropna(subset=["retirada_l_por_kwh_total", "tw_p95_c"])
df["tipo_resfriamento"] = df["empresa"]

FEATURES_ANUAL = ["t_media_c", "tw_medio_c", "tw_p95_c", "tw_mes_mais_quente_c",
                  "pct_horas_tw_acima_20", "dias_tmax_32", "tipo_resfriamento"]
TARGET = "retirada_l_por_kwh_total"

df_enc = pd.get_dummies(df, columns=["tipo_resfriamento"], drop_first=True)
feat_cols = [c for c in df_enc.columns if c not in ["empresa", "localidade", "pais", "ano", "periodo",
                                                     "retirada_agua_ml", "eletricidade_mwh",
                                                     "retirada_l_por_kwh_total", "baixa_confianca"]]

treino = df_enc[df_enc.ano <= 2023]
teste = df_enc[df_enc.ano >= 2024]
X_tr, y_tr = treino[feat_cols], treino[TARGET]
X_te, y_te = teste[feat_cols], teste[TARGET]

baseline_pred = np.full(len(y_te), y_tr.mean())
mae_base = mean_absolute_error(y_te, baseline_pred)
mape_base = mean_absolute_percentage_error(y_te, baseline_pred)

lr = LinearRegression().fit(X_tr, y_tr)
pred_lr = lr.predict(X_te)
mae_lr = mean_absolute_error(y_te, pred_lr)
mape_lr = mean_absolute_percentage_error(y_te, pred_lr)

rf = RandomForestRegressor(n_estimators=200, random_state=42).fit(X_tr, y_tr)
pred_rf = rf.predict(X_te)
mae_rf = mean_absolute_error(y_te, pred_rf)
mape_rf = mean_absolute_percentage_error(y_te, pred_rf)

metricas_anual = pd.DataFrame([
    {"granularidade": "anual", "modelo": "baseline_media", "mae": mae_base, "mape": mape_base, "n_teste": len(y_te)},
    {"granularidade": "anual", "modelo": "regressao_linear", "mae": mae_lr, "mape": mape_lr, "n_teste": len(y_te)},
    {"granularidade": "anual", "modelo": "random_forest", "mae": mae_rf, "mape": mape_rf, "n_teste": len(y_te)},
]).round(4)

# --- Parte B: modelo mensal (Virginia) ---
va_path = os.path.join(PROC, "virginia_agua_instalacoes_mensal_fator_sazonal.xlsx")
va = pd.read_excel(va_path)
print("Colunas da planilha da Virginia:", list(va.columns))
print("Primeiras linhas:")
print(va.head())

col_map = {}
for c in va.columns:
    cl = c.lower()
    if "agua" in cl or "water" in cl:
        col_map["agua"] = c
    elif "kwh" in cl or "energia" in cl or "mwh" in cl:
        col_map["energia"] = c
    elif "mw" in cl or "capacidade" in cl:
        col_map["capacidade"] = c
    elif "resfriamento" in cl or "cooling" in cl:
        col_map["resfriamento"] = c
    elif "data" in cl or "mes" in cl:
        col_map["data"] = c
    elif "local" in cl or "instalacao" in cl or "site" in cl:
        col_map["local"] = c

print("\nColunas identificadas:", col_map)

if "agua" in col_map and "energia" in col_map:
    va["agua_por_kwh"] = va[col_map["agua"]] / va[col_map["energia"]] * 1000
    va = va.dropna(subset=["agua_por_kwh"])
    if "data" in col_map:
        va["data"] = pd.to_datetime(va[col_map["data"]])
        va["ano"] = va["data"].dt.year
        va["mes"] = va["data"].dt.month
    va_treino = va[va.ano <= 2023]
    va_teste = va[va.ano >= 2024]
    if len(va_treino) > 0 and len(va_teste) > 0:
        X_tr_m, y_tr_m = va_treino[["mes"]], va_treino["agua_por_kwh"]
        X_te_m, y_te_m = va_teste[["mes"]], va_teste["agua_por_kwh"]
        medias_mes = va_treino.groupby("mes")["agua_por_kwh"].mean()
        baseline_m = va_teste["mes"].map(medias_mes).fillna(y_tr_m.mean())
        mae_base_m = mean_absolute_error(y_te_m, baseline_m)
        mape_base_m = mean_absolute_percentage_error(y_te_m, baseline_m)
        lr_m = LinearRegression().fit(X_tr_m, y_tr_m)
        pred_lr_m = lr_m.predict(X_te_m)
        mae_lr_m = mean_absolute_error(y_te_m, pred_lr_m)
        mape_lr_m = mean_absolute_percentage_error(y_te_m, pred_lr_m)
        rf_m = RandomForestRegressor(n_estimators=200, random_state=42).fit(X_tr_m, y_tr_m)
        pred_rf_m = rf_m.predict(X_te_m)
        mae_rf_m = mean_absolute_error(y_te_m, pred_rf_m)
        mape_rf_m = mean_absolute_percentage_error(y_te_m, pred_rf_m)
        metricas_mensal = pd.DataFrame([
            {"granularidade": "mensal", "modelo": "baseline_media_mes", "mae": mae_base_m, "mape": mape_base_m, "n_teste": len(y_te_m)},
            {"granularidade": "mensal", "modelo": "regressao_linear", "mae": mae_lr_m, "mape": mape_lr_m, "n_teste": len(y_te_m)},
            {"granularidade": "mensal", "modelo": "random_forest", "mae": mae_rf_m, "mape": mape_rf_m, "n_teste": len(y_te_m)},
        ]).round(4)
    else:
        print("Aviso: nao ha dados suficientes para separar treino/teste na Virginia.")
        metricas_mensal = pd.DataFrame()
else:
    print("Aviso: nao foi possivel identificar colunas de agua e energia na planilha da Virginia.")
    metricas_mensal = pd.DataFrame()

metricas = pd.concat([metricas_anual, metricas_mensal], ignore_index=True)
metricas.to_csv(os.path.join(REP, "metricas_fator_sazonal.csv"), index=False)

imp = pd.DataFrame({"variavel": feat_cols, "importancia": rf.feature_importances_}).sort_values("importancia", ascending=False)
imp.to_csv(os.path.join(REP, "importancia_variaveis.csv"), index=False)

print("\nMetricas:")
print(metricas.to_string(index=False))
print("\nImportancia das variaveis (Random Forest, modelo anual):")
print(imp.to_string(index=False))
print("\nArquivos salvos em reports/:")
print("  metricas_fator_sazonal.csv")
print("  importancia_variaveis.csv")
