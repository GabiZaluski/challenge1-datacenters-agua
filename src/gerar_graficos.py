# -*- coding: utf-8 -*-
"""Gera graficos de validacao da v6 (MAE, ganho vs baseline e desempenho por regime_site).

Le reports/metricas_validacao_v6.csv e reports/metricas_por_regime_v6.csv
(gerados pelo src/train.py v6) e salva em reports/figuras/:
- grafico_mae_por_experimento.png
- grafico_ganho_por_experimento.png
- grafico_desempenho_por_regime_v6.png

Rode a partir da raiz do repositorio:
  python src/gerar_graficos.py
"""
from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
CSV_GERAL = os.path.join(REP, "metricas_validacao_v6.csv")
CSV_REGIME = os.path.join(REP, "metricas_por_regime_v6.csv")
FIG = os.path.join(REP, "figuras")
os.makedirs(FIG, exist_ok=True)

ORDEM_MODELOS = [
    "baseline_media_mes",
    "regressao_linear",
    "ridge_cv",
    "random_forest",
    "baseline_constante_1",
]
ROTULOS_MODELOS = {
    "baseline_media_mes": "Baseline (média do mês)",
    "regressao_linear": "Regressão Linear",
    "ridge_cv": "RidgeCV",
    "random_forest": "Random Forest",
    "baseline_constante_1": "Baseline (constante 1)",
}
CORES = {
    "baseline_media_mes": "#7f7f7f",
    "regressao_linear": "#1f77b4",
    "ridge_cv": "#ff7f0e",
    "random_forest": "#2ca02c",
    "baseline_constante_1": "#d62728",
}

EXPS_PRINCIPAIS = [
    ("virginia_temporal", "Virgínia\n(temporal)"),
    ("virginia_instalacao_nova", "Virgínia\n(GroupKFold)"),
    ("dalles_campus_novo", "The Dalles\n(campus novo)"),
    ("dalles_para_virginia_continuo", "Dalles → VA\n(contínuo)"),
    ("virginia_continuo_para_dalles", "VA contínuo\n→ Dalles"),
    ("dalles_para_loudoun", "Dalles →\nLoudoun (ext.)"),
    ("virginia_continuo_para_loudoun", "VA contínuo →\nLoudoun (ext.)"),
    ("combinado_continuo_para_loudoun", "Comb. contínuo →\nLoudoun (ext.)"),
    ("combinado_continuo_clima_para_loudoun", "Comb. clima puro →\nLoudoun (ext.)"),
]


def plotar_experimentos(df: pd.DataFrame) -> None:
    exps_presentes = [(k, lbl) for k, lbl in EXPS_PRINCIPAIS if k in df["experimento"].unique()]
    mods = [m for m in ORDEM_MODELOS if m in df["modelo"].unique()]
    xs = np.arange(len(exps_presentes))

    # Grafico 1: MAE por experimento
    fig, ax = plt.subplots(figsize=(14, 6))
    largura = 0.82 / len(mods)
    for i, m in enumerate(mods):
        vals = []
        for k, _ in exps_presentes:
            sub = df[(df["experimento"] == k) & (df["modelo"] == m)]
            vals.append(float(sub["mae"].iloc[0]) if len(sub) else np.nan)
        ax.bar(
            xs + i * largura,
            vals,
            largura,
            label=ROTULOS_MODELOS.get(m, m),
            color=CORES.get(m),
        )
    ax.set_xticks(xs + largura * (len(mods) - 1) / 2)
    ax.set_xticklabels([lbl for _, lbl in exps_presentes], fontsize=9)
    ax.set_ylabel("MAE do fator sazonal (menor = melhor)")
    ax.set_title("Modelo 2 (v6) — MAE por experimento (incluindo validação externa em Loudoun)")
    ax.legend(ncol=3, loc="upper right", fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG, "grafico_mae_por_experimento.png"), dpi=150)
    plt.close(fig)

    # Grafico 2: Ganho percentual vs baseline_media_mes
    mods_ganho = [m for m in mods if m != "baseline_media_mes"]
    fig, ax = plt.subplots(figsize=(14, 6))
    largura_g = 0.82 / len(mods_ganho)
    for i, m in enumerate(mods_ganho):
        vals = []
        for k, _ in exps_presentes:
            sub = df[(df["experimento"] == k) & (df["modelo"] == m)]
            vals.append(
                float(sub["ganho_mae_vs_media_mes_pct"].iloc[0]) if len(sub) else np.nan
            )
        ax.bar(
            xs + i * largura_g,
            vals,
            largura_g,
            label=ROTULOS_MODELOS.get(m, m),
            color=CORES.get(m),
        )
    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_xticks(xs + largura_g * (len(mods_ganho) - 1) / 2)
    ax.set_xticklabels([lbl for _, lbl in exps_presentes], fontsize=9)
    ax.set_ylabel("Ganho do MAE vs média do mês (%)")
    ax.set_title("Modelo 2 (v6) — Ganho percentual sobre baseline mensal (positivo = melhor)")
    ax.legend(ncol=2, loc="best", fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG, "grafico_ganho_por_experimento.png"), dpi=150)
    plt.close(fig)


def plotar_por_regime(df_reg: pd.DataFrame) -> None:
    regimes = [
        ("continuo_moderado", "Contínuo moderado\n(10 locais VA)"),
        ("plano", "Plano\n(14 locais VA)"),
        ("verao_liga_desliga", "Verão liga/desliga\n(31 locais VA)"),
    ]
    mods = ["baseline_media_mes", "ridge_cv", "random_forest", "baseline_constante_1"]
    mods = [m for m in mods if m in df_reg["modelo"].unique()]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)
    paineis = [
        ("regime_modelo_global", "Modelo global (3 regimes misturados — OOF)"),
        ("regime_especialista", "Modelos especialistas (treinados por regime — GroupKFold)"),
    ]
    xs = np.arange(len(regimes))
    largura = 0.80 / len(mods)

    for ax, (cat, titulo) in zip(axes, paineis):
        sub_cat = df_reg[
            (df_reg["categoria"] == cat)
            & (~df_reg["experimento"].str.startswith("combinado_"))
        ]
        for i, m in enumerate(mods):
            vals = []
            for reg_k, _ in regimes:
                s = sub_cat[(sub_cat["regime_avaliado"] == reg_k) & (sub_cat["modelo"] == m)]
                vals.append(float(s["mae"].iloc[0]) if len(s) else np.nan)
            ax.bar(
                xs + i * largura,
                vals,
                largura,
                label=ROTULOS_MODELOS.get(m, m),
                color=CORES.get(m),
            )
        ax.set_xticks(xs + largura * (len(mods) - 1) / 2)
        ax.set_xticklabels([lbl for _, lbl in regimes], fontsize=9.5)
        ax.set_title(titulo, fontsize=11)
        ax.grid(axis="y", alpha=0.3)

    axes[0].set_ylabel("MAE do fator sazonal (menor = melhor)")
    axes[1].legend(loc="upper left", fontsize=9)
    fig.suptitle(
        "Modelo 2 (v6) — Desempenho por regime_site na Virgínia (GroupKFold por site_id)",
        fontsize=12.5,
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG, "grafico_desempenho_por_regime_v6.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    if not os.path.exists(CSV_GERAL) or not os.path.exists(CSV_REGIME):
        raise FileNotFoundError(
            "CSVs da v6 nao encontrados em reports/. Rode primeiro: python src/train.py"
        )
    df_geral = pd.read_csv(CSV_GERAL)
    df_regime = pd.read_csv(CSV_REGIME)
    if df_geral.empty or df_regime.empty:
        raise ValueError("CSVs de metricas v6 estao vazios.")

    plotar_experimentos(df_geral)
    plotar_por_regime(df_regime)

    print(f"Graficos v6 salvos em {FIG}:")
    print("- grafico_mae_por_experimento.png")
    print("- grafico_ganho_por_experimento.png")
    print("- grafico_desempenho_por_regime_v6.png")


if __name__ == "__main__":
    main()
