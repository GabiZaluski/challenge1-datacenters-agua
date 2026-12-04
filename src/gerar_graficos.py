# -*- coding: utf-8 -*-
"""Gera graficos de barras comparando o MAE dos modelos em cada experimento.

Le reports/metricas_validacao_v5.csv (gerado pelo train.py v5) e salva em
reports/figuras/:
- grafico_mae_por_experimento.png: MAE dos modelos em cada experimento
- grafico_ganho_por_experimento.png: ganho percentual do MAE vs media do mes

Rode a partir da raiz do repositorio:
  python src/gerar_graficos.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
CSV = os.path.join(REP, "metricas_validacao_v5.csv")
FIG = os.path.join(REP, "figuras")
os.makedirs(FIG, exist_ok=True)

if not os.path.exists(CSV):
    raise FileNotFoundError(f"{CSV} nao encontrado. Rode primeiro: python src/train.py")

df = pd.read_csv(CSV)
if df.empty:
    raise ValueError(f"{CSV} esta vazio. Verifique se o train.py rodou sem erro.")

ordem_modelos = ["baseline_media_mes", "regressao_linear", "random_forest", "baseline_constante_1"]
ordem_exp = ["virginia_temporal", "virginia_instalacao_nova", "virginia_instalacao_nova_feats_comuns",
             "dalles_campus_novo_feats_comuns", "dalles_para_virginia", "virginia_para_dalles"]
df["ordem_modelo"] = df["modelo"].map({m: i for i, m in enumerate(ordem_modelos)}).fillna(9)
df["ordem_exp"] = df["experimento"].map({e: i for i, e in enumerate(ordem_exp)}).fillna(9)
df = df.sort_values(["ordem_exp", "ordem_modelo"]).drop(columns=["ordem_modelo", "ordem_exp"])

exps = [e for e in ordem_exp if e in df["experimento"].unique()]
mods = [m for m in ordem_modelos if m in df["modelo"].unique()]
cores = {"baseline_media_mes": "#888888", "regressao_linear": "#1f77b4",
         "random_forest": "#2ca02c", "baseline_constante_1": "#d62728"}

# Grafico 1: MAE por experimento
fig, ax = plt.subplots(figsize=(12, 6))
largura = 0.8 / len(mods)
xs = np.arange(len(exps))
for i, m in enumerate(mods):
    valores = [df[(df["experimento"] == e) & (df["modelo"] == m)]["mae"].iloc[0]
               if len(df[(df["experimento"] == e) & (df["modelo"] == m)]) else np.nan
               for e in exps]
    ax.bar(xs + i * largura, valores, largura, label=m, color=cores.get(m, None))
ax.set_xticks(xs + largura * (len(mods) - 1) / 2)
ax.set_xticklabels(exps, rotation=20, ha="right")
ax.set_ylabel("MAE do fator sazonal")
ax.set_title("MAE por experimento e modelo (v5)")
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "grafico_mae_por_experimento.png"), dpi=150)
plt.close(fig)

# Grafico 2: ganho percentual vs media do mes
fig, ax = plt.subplots(figsize=(12, 6))
for i, m in enumerate(mods):
    if m == "baseline_media_mes":
        continue
    valores = [df[(df["experimento"] == e) & (df["modelo"] == m)]["ganho_mae_vs_media_mes_pct"].iloc[0]
               if len(df[(df["experimento"] == e) & (df["modelo"] == m)]) else np.nan
               for e in exps]
    ax.bar(xs + i * largura, valores, largura, label=m, color=cores.get(m, None))
ax.axhline(0, color="black", linewidth=0.8)
ax.set_xticks(xs + largura * (len(mods) - 2) / 2)
ax.set_xticklabels(exps, rotation=20, ha="right")
ax.set_ylabel("Ganho do MAE vs media do mes (%)")
ax.set_title("Ganho percentual do MAE vs baseline (v5)")
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "grafico_ganho_por_experimento.png"), dpi=150)
plt.close(fig)

print(f"Graficos salvos em {FIG}:")
print("- grafico_mae_por_experimento.png")
print("- grafico_ganho_por_experimento.png")
