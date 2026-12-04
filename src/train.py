# -*- coding: utf-8 -*-
"""Treino do modelo de fator sazonal (agua por kWh x clima), versao 4.

Mudancas em relacao a v3:
- Usa o D4_enriquecido_clima_eficiencia_v2.xlsx (agua mensal + clima + PUE/WUE estimado).
- Alvo: fator sazonal = agua do mes / media anual da propria instalacao.
- Features: temperatura, precipitacao, dias quentes, mes (seno/cosseno) e WUE evaporativo.
- Metricas: MAE e RMSE (MAPE e instavel com valores proximos de zero).
- Split temporal: treino <= 2024, teste >= 2025.
- Cenarios de tecnologia de resfriamento via colunas de PUE/WUE estimado.

Rode a partir da raiz do repositorio:
  python src/train.py
"""
import os
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
REP = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)

D4_PATH = os.path.join(RAW, "D4_enriquecido_clima_eficiencia_v2.xlsx")

# --- 1. Carregar e preparar o D4 ---
df = pd.read_excel(D4_PATH, sheet_name="Dataset mensal")
print("Colunas do D4:", list(df.columns))
print("Linhas:", len(df))

# Filtrar zeros e valores invalidos
df = df[df["zero_flag"] == 0]
df = df[df["water_m3"] > 0]

# Calcular fator sazonal: agua do mes / media anual da propria instalacao
annual_mean = df.groupby(["datacenter_id", "year"])["water_m3"].mean().rename("media_anual_instalacao")
df = df.merge(annual_mean, on=["datacenter_id", "year"], how="left")
df["fator_sazonal"] = df["water_m3"] / df["media_anual_instalacao"]
df = df.dropna(subset=["fator_sazonal"])

# Features
df["mes_sin"] = np.sin(2 * np.pi * df["month"] / 12)
df["mes_cos"] = np.cos(2 * np.pi * df["month"] / 12)

FEATURES = ["temperature_mean", "temperature_max", "precipitation_sum", "hot_days",
            "mes_sin", "mes_cos", "wue_evaporative"]
TARGET = "fator_sazonal"

df_model = df.dropna(subset=FEATURES + [TARGET])
print("Linhas validas para o modelo:", len(df_model))

# --- 2. Split temporal ---
treino = df_model[df_model["year"] <= 2024]
teste = df_model[df_model["year"] >= 2025]
X_tr, y_tr = treino[FEATURES], treino[TARGET]
X_te, y_te = teste[FEATURES], teste[TARGET]
print("Treino:", len(X_tr), "Teste:", len(X_te))

# --- 3. Modelos ---
# Baseline: media do fator sazonal por mes no treino
medias_mes = treino.groupby("month")[TARGET].mean()
baseline_pred = teste["month"].map(medias_mes).fillna(y_tr.mean())
mae_base = mean_absolute_error(y_te, baseline_pred)
rmse_base = np.sqrt(mean_squared_error(y_te, baseline_pred))

lr = LinearRegression().fit(X_tr, y_tr)
pred_lr = lr.predict(X_te)
mae_lr = mean_absolute_error(y_te, pred_lr)
rmse_lr = np.sqrt(mean_squared_error(y_te, pred_lr))

rf = RandomForestRegressor(n_estimators=200, random_state=42).fit(X_tr, y_tr)
pred_rf = rf.predict(X_te)
mae_rf = mean_absolute_error(y_te, pred_rf)
rmse_rf = np.sqrt(mean_squared_error(y_te, pred_rf))

metricas = pd.DataFrame([
    {"modelo": "baseline_media_mes", "mae": mae_base, "rmse": rmse_base, "n_teste": len(y_te)},
    {"modelo": "regressao_linear", "mae": mae_lr, "rmse": rmse_lr, "n_teste": len(y_te)},
    {"modelo": "random_forest", "mae": mae_rf, "rmse": rmse_rf, "n_teste": len(y_te)},
]).round(4)

# --- 4. Importancia das variaveis ---
imp = pd.DataFrame({"variavel": FEATURES, "importancia": rf.feature_importances_}).sort_values("importancia", ascending=False)

# --- 5. Cenarios de tecnologia de resfriamento ---
# Usar o WUE estimado para simular cenarios
cenarios = df_model.groupby("month").agg(
    wue_evap=('wue_evaporative', 'mean'),
    wue_dry=('wue_dry', 'mean'),
    wue_tcd=('wue_dtc_dry', 'mean'),
).round(4)

# --- 6. Salvar resultados ---
metricas.to_csv(os.path.join(REP, "metricas_fator_sazonal_v4.csv"), index=False)
imp.to_csv(os.path.join(REP, "importancia_variaveis_v4.csv"), index=False)
cenarios.to_csv(os.path.join(REP, "cenarios_resfriamento_v4.csv"), index=False)

print("\nMetricas:")
print(metricas.to_string(index=False))
print("\nImportancia das variaveis (Random Forest):")
print(imp.to_string(index=False))
print("\nCenarios de resfriamento (media mensal de WUE estimado):")
print(cenarios.to_string())
print("\nArquivos salvos em reports/:")
print("  metricas_fator_sazonal_v4.csv")
print("  importancia_variaveis_v4.csv")
print("  cenarios_resfriamento_v4.csv")
