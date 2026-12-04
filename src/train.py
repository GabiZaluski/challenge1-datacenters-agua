# -*- coding: utf-8 -*-
"""Treino do modelo de fator sazonal (agua por kWh x clima).

Le os dados de data/processed/, junta por localidade + periodo, treina regressao linear
e Random Forest, e salva metricas em reports/.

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

# 1. Ler os dados
agua = pd.read_csv(os.path.join(PROC, "painel_agua_clima.csv"))
clima = pd.read_csv(os.path.join(PROC, "clima_por_local_periodo.csv"))

# 2. Juntar por localidade + periodo
# painel_agua_clima ja tem as colunas de clima (t_media_c, tw_medio_c, etc)
# porque foi gerado pelo mesmo script. Nao precisa de merge adicional.
df = agua.copy()

# 3. Filtrar linhas de alta confianca (sem baixa_confianca)
df = df[~df["baixa_confianca"]].copy()
df = df.dropna(subset=["retirada_l_por_kwh_total", "tw_p95_c"])

# 4. Criar variaveis
# Como os dados sao anuais (nao mensais), usamos o tw_p95_c como variavel climatica principal.
FEATURES = ["t_media_c", "tw_medio_c", "tw_p95_c", "tw_mes_mais_quente_c", "pct_horas_tw_acima_20", "dias_tmax_32"]
TARGET = "retirada_l_por_kwh_total"

# 5. Separar treino e teste por empresa (Meta tem serie 2020-2024, Microsoft so FY25)
# Estrategia: treinar na Meta (2020-2023) e testar na Meta 2024 + Microsoft FY25.
treino = df[(df.empresa == "Meta") & (df.ano <= 2023)].copy()
teste = df[(df.empresa == "Meta") & (df.ano == 2024)].copy()
teste_ms = df[df.empresa == "Microsoft"].copy()
teste = pd.concat([teste, teste_ms], ignore_index=True)

X_tr, y_tr = treino[FEATURES], treino[TARGET]
X_te, y_te = teste[FEATURES], teste[TARGET]

# 6. Linha de base: media do treino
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
imp = pd.DataFrame({"variavel": FEATURES, "importancia": rf.feature_importances_}).sort_values("importancia", ascending=False)
imp.to_csv(os.path.join(REP, "importancia_variaveis.csv"), index=False)

print("Metricas:")
print(metricas.to_string(index=False))
print("\nImportancia das variaveis (Random Forest):")
print(imp.to_string(index=False))
print("\nArquivos salvos em reports/:")
print("  metricas_fator_sazonal.csv")
print("  importancia_variaveis.csv")
