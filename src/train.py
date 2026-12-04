# -*- coding: utf-8 -*-
"""Treino do modelo de fator sazonal (agua por kWh x clima), versao 2.

Melhorias em relacao a v1:
- Inclui tipo de resfriamento como feature (derivado de empresa, por enquanto).
- Separa treino/teste por tempo (ate 2023 treino, 2024+ teste), nao por empresa.
- Prepara estrutura para integrar a serie mensal da Virginia (placeholder).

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

# 1. Ler os dados anuais (Meta + Microsoft)
agua = pd.read_csv(os.path.join(PROC, "painel_agua_clima.csv"))

# 2. Filtrar linhas de alta confianca
df = agua[~agua["baixa_confianca"]].copy()
df = df.dropna(subset=["retirada_l_por_kwh_total", "tw_p95_c"])

# 3. Criar variavel tipo_resfriamento (proxy: empresa)
df["tipo_resfriamento"] = df["empresa"]

FEATURES = ["t_media_c", "tw_medio_c", "tw_p95_c", "tw_mes_mais_quente_c",
            "pct_horas_tw_acima_20", "dias_tmax_32", "tipo_resfriamento"]
TARGET = "retirada_l_por_kwh_total"

# 4. One-hot encoding para tipo_resfriamento
df_enc = pd.get_dummies(df, columns=["tipo_resfriamento"], drop_first=True)
feat_cols = [c for c in df_enc.columns if c not in ["empresa", "localidade", "pais", "ano", "periodo",
                                                     "retirada_agua_ml", "eletricidade_mwh",
                                                     "retirada_l_por_kwh_total", "baixa_confianca"]]

# 5. Separar treino/teste por tempo
treino = df_enc[df_enc.ano <= 2023]
teste = df_enc[df_enc.ano >= 2024]

X_tr, y_tr = treino[feat_cols], treino[TARGET]
X_te, y_te = teste[feat_cols], teste[TARGET]

# 6. Baseline: media do treino
baseline_pred = np.full(len(y_te), y_tr.mean())
mae_base = mean_absolute_error(y_te, baseline_pred)
mape_base = mean_absolute_percentage_error(y_te, baseline_pred)

# 7. Regressao linear
lr = LinearRegression().fit(X_tr, y_tr)
pred_lr = lr.predict(X_te)
mae_lr = mean_absolute_error(y_te, pred_lr)
mape_lr = mean_absolute_percentage_error(y_te, pred_lr)

# 8. Random Forest
rf = RandomForestRegressor(n_estimators=200, random_state=42).fit(X_tr, y_tr)
pred_rf = rf.predict(X_te)
mae_rf = mean_absolute_error(y_te, pred_rf)
mape_rf = mean_absolute_percentage_error(y_te, pred_rf)

# 9. Salvar metricas
metricas = pd.DataFrame([
    {"modelo": "baseline_media", "mae": mae_base, "mape": mape_base, "n_teste": len(y_te)},
    {"modelo": "regressao_linear", "mae": mae_lr, "mape": mape_lr, "n_teste": len(y_te)},
    {"modelo": "random_forest", "mae": mae_rf, "mape": mape_rf, "n_teste": len(y_te)},
]).round(4)
metricas.to_csv(os.path.join(REP, "metricas_fator_sazonal.csv"), index=False)

# 10. Importancia das variaveis (Random Forest)
imp = pd.DataFrame({"variavel": feat_cols, "importancia": rf.feature_importances_}).sort_values("importancia", ascending=False)
imp.to_csv(os.path.join(REP, "importancia_variaveis.csv"), index=False)

print("Metricas:")
print(metricas.to_string(index=False))
print("\nImportancia das variaveis (Random Forest):")
print(imp.to_string(index=False))
print("\nArquivos salvos em reports/:")
print("  metricas_fator_sazonal.csv")
print("  importancia_variaveis.csv")
