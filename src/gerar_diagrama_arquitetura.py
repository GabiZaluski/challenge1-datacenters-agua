# -*- coding: utf-8 -*-
"""Gera o diagrama visual de arquitetura da solucao em alta resolucao.

Saida:
- docs/arquitetura_solucao.png

Uso:
    python src/gerar_diagrama_arquitetura.py
"""
from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "docs" / "arquitetura_solucao.png"


def draw_box(ax, x, y, w, h, title, body, edge="#0D7C9D", face="#FFFFFF", title_color="#0F2537"):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        linewidth=1.8, edgecolor=edge, facecolor=face, zorder=3,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 0.14, title, ha="center", va="top",
            fontsize=10.5, fontweight="bold", color=title_color, zorder=4)
    ax.text(x + w / 2, y + h - 0.34, body, ha="center", va="top",
            fontsize=8.8, color="#334155", linespacing=1.35, zorder=4)


def draw_arrow(ax, x1, y1, x2, y2, color="#0D7C9D"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=2.0, mutation_scale=15),
        zorder=2,
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(15.0, 7.6), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    ax.text(0.4, 7.18, "ARQUITETURA DA SOLUÇÃO · CHALLENGE 1 (DATA CENTERS E ÁGUA)",
            fontsize=15, fontweight="bold", color="#0F2537")
    ax.text(0.4, 6.84, "Fluxo ponta a ponta: Fontes Públicas Reais → ETL & Auditoria → Modelos ML → Motor Físico (Ficha Técnica) → Produtos de Decisão",
            fontsize=10, color="#475569")

    # Headers das 5 colunas
    cols = [
        (0.4, "1. FONTES REAIS"),
        (3.35, "2. ETL E AUDITORIA"),
        (6.3, "3. MODELOS ML"),
        (9.25, "4. MOTOR FÍSICO"),
        (12.2, "5. PRODUTOS FINAIS"),
    ]
    for cx, label in cols:
        hdr = patches.FancyBboxPatch((cx, 6.15), 2.45, 0.42, boxstyle="round,pad=0.01,rounding_size=0.03",
                                     facecolor="#0F2537", edgecolor="none", zorder=3)
        ax.add_patch(hdr)
        ax.text(cx + 1.225, 6.36, label, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#FFFFFF", zorder=4)

    # Coluna 1: Fontes
    draw_box(ax, 0.4, 4.45, 2.45, 1.45, "Oregon (Bloco A)", "OWRD (água mensal)\nNOAA GSOM (clima)\nUS Census PEP (pop.)", edge="#0F2537")
    draw_box(ax, 0.4, 2.55, 2.45, 1.55, "Data Centers (Bloco B)", "Virgínia (54 sites)\nThe Dalles (Google)\nLoudoun (externo)\nClima Open-Meteo", edge="#0D7C9D")
    draw_box(ax, 0.4, 0.70, 2.45, 1.50, "Caso Brasil + WUE", "IBGE + SINISA 2024\nPRAE Corsan (SIGUA)\nSEMA (Lago Guaíba)\n35 Benchmarks WUE", edge="#E07A16")

    # Coluna 2: ETL
    draw_box(ax, 3.35, 4.45, 2.45, 1.45, "src/etl.py", "panel_cidades.csv\n2.456 meses limpos\n520 anômalos auditados\nThe Dalles separada", edge="#0F2537", face="#F1F5F9")
    draw_box(ax, 3.35, 2.55, 2.45, 1.55, "preparar_modelo2.py", "panel_datacenters_sazonal\n1.723 linhas usáveis\n19 reformas barradas\n3 regimes (regime_site)", edge="#0D7C9D", face="#E6F4F8")
    draw_box(ax, 3.35, 0.70, 2.45, 1.50, "Dossiê Auditado", "eldorado_dados_base.md\neldorado_snis_agua.csv\nwue_benchmarks.csv\n100% dados reais", edge="#E07A16", face="#FDF2E6")

    # Coluna 3: ML
    draw_box(ax, 6.3, 4.45, 2.45, 1.45, "Modelo 1 (Bloco A)", "RidgeCV + Duan + P90\nLOCO: MAE 2.845,9\n+22,9% ano / +29,8% verão\nThe Dalles P90: 91–100%", edge="#0F2537")
    draw_box(ax, 6.3, 2.55, 2.45, 1.55, "Modelo 2 v6 (Bloco B)", "RidgeCV / RandomForest\nGroupKFold + Loudoun\n+68,3% vs constante\nRegime: −44% MAE", edge="#0D7C9D")
    draw_box(ax, 6.3, 0.70, 2.45, 1.50, "Registro & Artefatos", "Git + CSV + JSON + MD\n.joblib versionados\nMODEL_CARD.md\nregistrar_mlflow.py (opc.)", edge="#64748B", face="#F8FAFC")

    # Coluna 4: Motor Físico
    draw_box(ax, 9.25, 2.35, 2.45, 3.55, "src/ficha_tecnica.py",
             "Fórmula Física:\nWUE × MW × 24 × fator\n\nFolga = Cap. − Dem_P90\nMW_max = Folga ÷ DC/MW\n\nSaídas:\n• ficha_the_dalles.csv\n  (141,8 vs 694,8 MW)\n• ficha_eldorado.csv\n  (SIGUA 0 MW vs Guaíba)",
             edge="#E07A16", face="#FDF2E6")

    # Coluna 5: Produtos Finais
    draw_box(ax, 12.2, 4.45, 2.45, 1.45, "Dashboard (app.py)", "Streamlit 100% offline\nCarga < 2s sobre CSVs\nAbas The Dalles &\nEldorado do Sul", edge="#0D7C9D", face="#E6F4F8")
    draw_box(ax, 12.2, 2.55, 2.45, 1.55, "Checklist Prefeituras", "1 página sem jargão\n10 perguntas + Semáforo\nSepara ETA vs. Manancial\nExige WUE contratual", edge="#0F2537")
    draw_box(ax, 12.2, 0.70, 2.45, 1.50, "Apresentação & Docs", "PowerPoint Final (10 sl.)\nRoteiro 7m + FAQ\nNotebook EDA (.ipynb)\nRelatório Dados & MLflow", edge="#E07A16")

    # Setas
    draw_arrow(ax, 2.88, 5.18, 3.32, 5.18, "#0F2537")
    draw_arrow(ax, 2.88, 3.32, 3.32, 3.32, "#0D7C9D")
    draw_arrow(ax, 2.88, 1.45, 3.32, 1.45, "#E07A16")

    draw_arrow(ax, 5.83, 5.18, 6.27, 5.18, "#0F2537")
    draw_arrow(ax, 5.83, 3.32, 6.27, 3.32, "#0D7C9D")
    draw_arrow(ax, 5.83, 1.45, 9.22, 2.95, "#E07A16")

    draw_arrow(ax, 8.78, 5.18, 9.22, 4.75, "#0F2537")
    draw_arrow(ax, 8.78, 3.32, 9.22, 3.85, "#0D7C9D")
    draw_arrow(ax, 7.52, 2.52, 7.52, 2.24, "#64748B")

    draw_arrow(ax, 11.73, 4.90, 12.17, 5.18, "#0D7C9D")
    draw_arrow(ax, 11.73, 3.90, 12.17, 3.32, "#0F2537")
    draw_arrow(ax, 11.73, 2.90, 12.17, 1.45, "#E07A16")

    fig.tight_layout()
    fig.savefig(OUT, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Diagrama salvo em: {OUT}")


if __name__ == "__main__":
    main()
