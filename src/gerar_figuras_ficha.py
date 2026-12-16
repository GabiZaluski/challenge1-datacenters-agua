# -*- coding: utf-8 -*-
"""Gera graficos finais da Ficha Tecnica e prints de backup para a apresentacao (Issue #9).

Saidas:
- reports/figuras/ficha_the_dalles_capacidade_e_mw.png
- reports/figuras/ficha_eldorado_sigua_vs_guaiba.png
- reports/figuras/backup_apresentacao/backup_tabela_the_dalles.png
- reports/figuras/backup_apresentacao/backup_tabela_eldorado.png

Uso:
    python src/gerar_figuras_ficha.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"
FIG_DIR = REPORTS / "figuras"
BACKUP_DIR = FIG_DIR / "backup_apresentacao"
FIG_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

MESES = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

DEMANDA_URBANA_ELDORADO = 6886.0
SIGUA_PROJETO = 31968.0
SIGUA_ATUAL = 45360.0
GUAIBA_OUTORGAVEL = 25274592.0
RESERVACAO_ELDORADO = 1860.0


def fmt_br(val: float, dec: int = 1) -> str:
    return f"{val:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_figura_the_dalles(td: pd.DataFrame) -> None:
    df = td[td["wue_l_kwh"] == 1.80].sort_values("mes").copy()
    df["mes_nome"] = df["mes"].map(MESES)
    cap = float(df["capacidade_m3_dia"].iloc[0])
    crit = df.sort_values("mw_max").iloc[0]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=200)
    x = list(range(len(df)))

    ax1.fill_between(
        x,
        df["demanda_cidade_p90_m3_dia"],
        cap,
        color="#c7e9c0",
        alpha=0.6,
        label="Folga disponível (P90)",
    )
    ax1.plot(
        x,
        df["demanda_cidade_media_m3_dia"],
        marker="o",
        linewidth=2.2,
        color="#1f78b4",
        label="Demanda urbana média",
    )
    ax1.plot(
        x,
        df["demanda_cidade_p90_m3_dia"],
        marker="s",
        linewidth=2.2,
        linestyle="--",
        color="#e66101",
        label="Demanda urbana P90 (conservadora)",
    )
    ax1.axhline(
        cap,
        color="#b2182b",
        linewidth=2.4,
        label=f"Capacidade: 9,9 MGD ({fmt_br(cap)} m³/dia)",
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["mes_nome"], fontsize=10)
    ax1.set_ylabel("m³/dia", fontsize=11)
    ax1.set_title("A. Demanda Urbana vs. Capacidade do Sistema", fontsize=12, fontweight="bold")
    ax1.grid(axis="y", alpha=0.3)
    ax1.legend(fontsize=9, loc="lower right")

    cores = ["#b2182b" if int(m) == int(crit["mes"]) else "#2b83ba" for m in df["mes"]]
    bars = ax2.bar(df["mes_nome"], df["mw_max"], color=cores)
    ax2.set_ylabel("MW máximos suportados", fontsize=11)
    ax2.set_title("B. MW Máximos por Mês (WUE 1,80 L/kWh · Fator P90 v6)", fontsize=12, fontweight="bold")
    ax2.grid(axis="y", alpha=0.3)
    for bar, val in zip(bars, df["mw_max"]):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 10,
            fmt_br(val, 1),
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold" if val == crit["mw_max"] else "normal",
            color="#b2182b" if val == crit["mw_max"] else "#222222",
        )
    ax2.set_ylim(0, df["mw_max"].max() * 1.15)

    fig.suptitle(
        "Ficha Técnica Validada — The Dalles (OR): Gargalo no Verão (Junho = 141,8 MW | Março = 694,8 MW)",
        fontsize=13.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(FIG_DIR / "ficha_the_dalles_capacidade_e_mw.png", dpi=200)
    plt.close(fig)


def gerar_figura_eldorado(el: pd.DataFrame) -> None:
    df_1800 = el[(el["carga_mw"] == 1800) & (el["fator_sazonal"] == 1.0)].sort_values("wue_l_kwh")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)

    labels = [f"WUE\n{w:.2f}" for w in df_1800["wue_l_kwh"]]
    cores = ["#2b83ba" if w <= 0.25 else "#fdae61" if w <= 0.50 else "#b2182b" for w in df_1800["wue_l_kwh"]]
    bars = ax1.bar(labels, df_1800["demanda_dc_m3_dia"], color=cores)
    ax1.axhline(
        DEMANDA_URBANA_ELDORADO,
        color="#1b7837",
        linestyle=":",
        linewidth=2.2,
        label="Consumo urbano Eldorado (6.886 m³/dia)",
    )
    ax1.axhline(
        SIGUA_PROJETO,
        color="#e66101",
        linestyle="--",
        linewidth=2.2,
        label="SIGUA projeto (31.968 m³/dia)",
    )
    ax1.axhline(
        SIGUA_ATUAL,
        color="#b2182b",
        linestyle="-",
        linewidth=2.2,
        label="SIGUA atual — 141,9% (45.360 m³/dia)",
    )
    ax1.set_ylabel("m³/dia", fontsize=11)
    ax1.set_title("A. Demanda para 1.800 MW (Média Anual) vs. Rede Pública", fontsize=11.5, fontweight="bold")
    ax1.grid(axis="y", alpha=0.3)
    ax1.legend(fontsize=8.5, loc="upper left")
    for b, val in zip(bars, df_1800["demanda_dc_m3_dia"]):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 1200,
            fmt_br(val, 0),
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    ax1.set_ylim(0, df_1800["demanda_dc_m3_dia"].max() * 1.15)

    itens = [
        "Reservação local\nEldorado (~6,5 h)",
        "Consumo urbano\nEldorado",
        "1.800 MW\n(WUE 0,05)",
        "SIGUA\nProjeto",
        "SIGUA Atual\n(141,9%)",
        "1.800 MW\n(WUE 1,80)",
        "Lago Guaíba\nOutorgável",
    ]
    valores = [
        RESERVACAO_ELDORADO,
        DEMANDA_URBANA_ELDORADO,
        2160.0,
        SIGUA_PROJETO,
        SIGUA_ATUAL,
        77760.0,
        GUAIBA_OUTORGAVEL,
    ]
    cores_b = ["#737373", "#1b7837", "#2b83ba", "#e66101", "#b2182b", "#d73027", "#5aae61"]
    ax2.barh(itens, valores, color=cores_b)
    ax2.set_xscale("log")
    ax2.set_xlabel("m³/dia (escala logarítmica)", fontsize=11)
    ax2.set_title("B. Manancial ≠ ETA: Escala do SIGUA vs. Lago Guaíba", fontsize=11.5, fontweight="bold")
    ax2.grid(axis="x", alpha=0.3)
    for i, v in enumerate(valores):
        ax2.text(v * 1.18, i, f"{fmt_br(v, 0)} m³/dia", va="center", fontsize=8.5)
    ax2.set_xlim(right=GUAIBA_OUTORGAVEL * 15)

    fig.suptitle(
        "Eldorado do Sul (RS) — CENÁRIO FÍSICO (sem ML mensal validado): Gargalo na Rede Pública (SIGUA), não no Lago Guaíba",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "ficha_eldorado_sigua_vs_guaiba.png", dpi=200)
    plt.close(fig)


def salvar_tabela_png(df: pd.DataFrame, titulo: str, subtitulo: str, destino: Path) -> None:
    fig, ax = plt.subplots(figsize=(13, 0.55 * len(df) + 2.0), dpi=200)
    ax.axis("off")
    ax.set_title(titulo, fontsize=13, fontweight="bold", pad=18, loc="left")
    fig.text(0.015, 0.92, subtitulo, fontsize=9.5, color="#444444")

    tabela = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        loc="center",
        cellLoc="center",
    )
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(9.5)
    tabela.scale(1.0, 1.55)

    for (row, col), cell in tabela.get_celld().items():
        if row == 0:
            cell.set_facecolor("#1f4e78")
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#f7f9fc" if row % 2 == 1 else "#ffffff")
        cell.set_edgecolor("#d0d7de")

    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(destino, dpi=200, bbox_inches="tight")
    plt.close(fig)


def gerar_backups_tabelas(td: pd.DataFrame, el: pd.DataFrame) -> None:
    linhas_td = []
    for wue, grp in td.groupby("wue_l_kwh"):
        crit = grp.sort_values("mw_max").iloc[0]
        best = grp.sort_values("mw_max").iloc[-1]
        linhas_td.append(
            [
                f"{wue:.2f}",
                MESES[int(crit["mes"])],
                fmt_br(crit["folga_m3_dia"], 1),
                f"{crit['fator_sazonal_p90']:.4f}",
                fmt_br(crit["mw_max"], 1),
                MESES[int(best["mes"])],
                fmt_br(best["mw_max"], 1),
            ]
        )
    df_td_tab = pd.DataFrame(
        linhas_td,
        columns=[
            "WUE (L/kWh)",
            "Mês Crítico",
            "Folga Crítica (m³/dia)",
            "Fator P90 (Crítico)",
            "MW Máx (Crítico)",
            "Melhor Mês",
            "MW Máx (Melhor)",
        ],
    )
    salvar_tabela_png(
        df_td_tab,
        "Backup — Ficha Técnica Validada: The Dalles (OR)",
        "Capacidade: 9,9 MGD (37.475,6 m³/dia) · Demanda urbana P90 (OWRD) · Fator sazonal P90 (Modelo 2 v6).",
        BACKUP_DIR / "backup_tabela_the_dalles.png",
    )

    sel = el[
        (el["wue_l_kwh"].isin([0.05, 0.50, 1.80]))
        & (el["fator_sazonal"] == 1.0)
    ].sort_values(["carga_mw", "wue_l_kwh"])
    df_el_tab = pd.DataFrame(
        {
            "Carga (MW)": [fmt_br(v, 0) for v in sel["carga_mw"]],
            "WUE (L/kWh)": [f"{v:.2f}" for v in sel["wue_l_kwh"]],
            "Demanda DC (m³/dia)": [fmt_br(v, 1) for v in sel["demanda_dc_m3_dia"]],
            "Piscinas/dia": [fmt_br(v, 2) for v in sel["piscinas_dia"]],
            "% Consumo Eldorado": [f"{fmt_br(v, 1)}%" for v in sel["pct_consumo_eldorado"]],
            "% SIGUA Atual": [f"{fmt_br(v, 1)}%" for v in sel["pct_sigua_atual"]],
            "% Guaíba Outorg.": [f"{v:.4f}%" for v in sel["pct_guaiba_outorgavel"]],
            "Limite Rede SIGUA": ["0 MW (141,9% proj.)"] * len(sel),
        }
    )
    salvar_tabela_png(
        df_el_tab,
        "Backup — Ficha Técnica (Cenários Físicos): Eldorado do Sul (RS)",
        "CENÁRIO FÍSICO (sem ML mensal validado) · Fator 1,00× (média anual) · Consumo urbano ref.: 6.886 m³/dia · SIGUA atual: 45.360 m³/dia.",
        BACKUP_DIR / "backup_tabela_eldorado.png",
    )


def main() -> None:
    td = pd.read_csv(REPORTS / "ficha_the_dalles.csv")
    el = pd.read_csv(REPORTS / "ficha_eldorado.csv")
    gerar_figura_the_dalles(td)
    gerar_figura_eldorado(el)
    gerar_backups_tabelas(td, el)
    print("Figuras da Ficha Tecnica e backups gerados com sucesso!")


if __name__ == "__main__":
    main()
