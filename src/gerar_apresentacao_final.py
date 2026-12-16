# -*- coding: utf-8 -*-
"""Gera a apresentacao final em PowerPoint (10 slides, 7 minutos) do Challenge 1.

Saida:
- reports/apresentacao_final_challenge1.pptx

Uso:
    python src/gerar_apresentacao_final.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"
DATA_PROC = BASE / "data" / "processed"
TMP_CHARTS = REPORTS / "figuras" / "slides_final"
TMP_CHARTS.mkdir(parents=True, exist_ok=True)
OUT_PPTX = REPORTS / "apresentacao_final_challenge1.pptx"

# Paleta executiva (alinhada ao deck de referencia)
C_NAVY = RGBColor(0x0F, 0x25, 0x37)
C_TEAL = RGBColor(0x0D, 0x7C, 0x9D)
C_TEAL_LIGHT = RGBColor(0xE6, 0xF4, 0xF8)
C_ORANGE = RGBColor(0xE0, 0x7A, 0x16)
C_ORANGE_LIGHT = RGBColor(0xFD, 0xF2, 0xE6)
C_BG = RGBColor(0xF8, 0xFA, 0xFC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xDC, 0xE4, 0xEC)
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)
C_MUTED = RGBColor(0x5B, 0x6B, 0x7C)
C_RED = RGBColor(0xB9, 0x1C, 0x1C)
C_RED_LIGHT = RGBColor(0xFE, 0xF2, 0xF2)

FONT = "Calibri"


def gerar_grafico_eda_sazonalidade() -> Path:
    df = pd.read_csv(DATA_PROC / "panel_datacenters_sazonal.csv")
    td = df[(df["grupo"] == "the_dalles") & (df["usar_treino"] == True) & (df["year"] == 2018)]
    mensal = td.groupby("month")["fator_sazonal"].mean().reindex(range(1, 13))
    meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=250)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    x = list(range(12))
    y = mensal.values
    ax.axhline(1.0, color="#94A3B8", linestyle="--", linewidth=1.3, zorder=1)
    ax.fill_between(x, 1.0, y, where=(y >= 1.0), interpolate=True, color="#0D7C9D", alpha=0.14, zorder=2)
    ax.plot(x, y, color="#0D7C9D", linewidth=3.0, marker="o", markersize=8.5,
            markerfacecolor="#FFFFFF", markeredgewidth=2.6, markeredgecolor="#0D7C9D", zorder=3)

    ax.set_xticks(x)
    ax.set_xticklabels(meses, fontsize=11, color="#334155")
    ax.set_ylabel("Fator sazonal", fontsize=12, color="#1E293B", labelpad=8)
    ax.set_ylim(0.45, 1.85)
    ax.set_title("The Dalles — consumo mensal relativo à média anual", fontsize=13.5,
                 fontweight="bold", color="#0F2537", loc="left", pad=12)
    ax.grid(True, axis="both", color="#E2E8F0", linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#475569")

    fig.tight_layout()
    out = TMP_CHARTS / "slide5_eda_sazonalidade.png"
    fig.savefig(out, dpi=250)
    plt.close(fig)
    return out


def gerar_grafico_resultados_ganho() -> Path:
    labels = [
        "Virgínia →\nLoudoun",
        "Virgínia →\nThe Dalles",
        "The Dalles\ncampus novo",
        "Virgínia\ninstalação nova",
        "Virgínia\ntemporal",
    ]
    valores = [37.6, 68.3, 64.3, 35.8, 24.3]
    cores = ["#0D7C9D", "#E07A16", "#0D7C9D", "#0D7C9D", "#0D7C9D"]

    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=250)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    bars = ax.barh(labels, valores, color=cores, height=0.58, zorder=3)
    ax.set_xlim(0, 82)
    ax.set_xlabel("Ganho sobre a constante 1,0 (%)", fontsize=11.5, color="#1E293B", labelpad=8)
    ax.set_title("Ganho de MAE sobre o baseline trivial", fontsize=13.5,
                 fontweight="bold", color="#0F2537", loc="left", pad=12)
    ax.grid(True, axis="x", color="#E2E8F0", linewidth=0.8, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(axis="y", labelsize=10.5, colors="#334155")
    ax.tick_params(axis="x", labelsize=10.5, colors="#475569")

    for bar, val in zip(bars, valores):
        ax.text(val + 1.5, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%",
                va="center", ha="left", fontsize=11.5, fontweight="bold", color="#0F2537")

    fig.tight_layout()
    out = TMP_CHARTS / "slide7_resultados_ganho.png"
    fig.savefig(out, dpi=250)
    plt.close(fig)
    return out


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if radius:
        try:
            shp.adjustments[0] = 0.06
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1.0)
    else:
        shp.line.fill.background()
    return shp


def add_text(slide, left, top, width, height, text, size=14, bold=False, color=C_TEXT,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_header_footer(slide, kicker: str, title: str, num: str) -> None:
    set_bg(slide, C_BG)
    # Faixa fina superior
    add_rect(slide, 0, 0, 13.333, 0.08, C_TEAL, radius=False)
    add_text(slide, 0.65, 0.30, 6.0, 0.30, kicker.upper(), size=11, bold=True, color=C_TEAL)
    add_text(slide, 0.65, 0.60, 12.0, 0.60, title, size=27, bold=True, color=C_NAVY)
    # Rodapé
    add_rect(slide, 0.65, 6.95, 12.03, 0.015, C_BORDER, radius=False)
    add_text(slide, 0.65, 7.03, 8.0, 0.30, "Challenge 1 · Data Centers e Água · 2026", size=10, color=C_MUTED)
    add_text(slide, 11.7, 7.03, 1.0, 0.30, num, size=11, bold=True, color=C_TEAL, align=PP_ALIGN.RIGHT)


def add_card(slide, left, top, width, height, title, body, accent=C_TEAL,
             fill=C_WHITE, title_size=15, body_size=13):
    add_rect(slide, left, top, width, height, fill, border_color=C_BORDER, radius=True)
    add_rect(slide, left, top, 0.08, height, accent, radius=False)
    add_text(slide, left + 0.22, top + 0.16, width - 0.34, 0.38, title, size=title_size, bold=True, color=C_NAVY)
    add_text(slide, left + 0.22, top + 0.56, width - 0.34, height - 0.68, body, size=body_size, color=C_TEXT)


def build_presentation() -> None:
    img_eda = gerar_grafico_eda_sazonalidade()
    img_res = gerar_grafico_resultados_ganho()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 — CAPA
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_NAVY)
    add_rect(s1, 0, 0, 0.22, 7.5, C_TEAL, radius=False)
    add_rect(s1, 0.95, 1.10, 4.1, 0.40, C_TEAL, radius=True)
    add_text(s1, 1.05, 1.15, 3.9, 0.30, "CHALLENGE 1 · DATA CENTERS E ÁGUA", size=11.5, bold=True, color=C_WHITE)

    add_text(s1, 0.95, 1.85, 11.2, 1.05, "Data centers e água", size=48, bold=True, color=C_WHITE)
    add_text(s1, 0.95, 2.85, 11.2, 0.70, "Como decidir antes que a demanda aperte", size=28, bold=False, color=RGBColor(0x7D, 0xD3, 0xFC))
    add_text(
        s1, 0.95, 3.85, 9.8, 0.95,
        "Uma Ficha Técnica da Cidade para transformar MW em vazão, cenário e prioridade de infraestrutura.",
        size=18, color=RGBColor(0xCB, 0xD5, 0xE1),
    )

    add_rect(s1, 0.95, 5.45, 11.4, 0.02, RGBColor(0x33, 0x4E, 0x68), radius=False)
    add_text(s1, 0.95, 5.70, 8.5, 0.40, "Alan · Antonio · Charles · Gabriel · Marla", size=16, bold=True, color=C_WHITE)
    add_text(s1, 0.95, 6.12, 8.5, 0.35, "Residência em IA (RIA) · Instituto Eldorado · Dezembro de 2026", size=13, color=RGBColor(0x94, 0xA3, 0xB8))

    # =========================================================================
    # SLIDE 2 — O PROBLEMA
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header_footer(s2, "O problema", "A conta da água é local — e chega antes do projeto", "02")

    cards_s2 = [
        (
            "Demanda local",
            "Outorga, ETA, rede e reservação são municipais. O data center entra na conta real do sistema — não basta ter água no rio.",
            C_TEAL,
        ),
        (
            "Sazonalidade",
            "O consumo varia fortemente com o clima e o regime de operação. Olhar apenas a média anual esconde o gargalo do mês crítico.",
            C_ORANGE,
        ),
        (
            "Decisão sem número",
            "O município recebe anúncios em MW, mas não recebe vazão em m³/dia. Sem vazão e sem folga calculada, não há dimensionamento.",
            C_NAVY,
        ),
    ]
    for idx, (t, b, col) in enumerate(cards_s2):
        add_card(s2, 0.65 + idx * 4.10, 1.55, 3.85, 3.35, t, b, accent=col, title_size=18, body_size=14.5)

    add_rect(s2, 0.65, 5.30, 12.03, 1.15, C_TEAL_LIGHT, border_color=C_TEAL, radius=True)
    add_text(
        s2, 0.95, 5.52, 11.4, 0.72,
        "Falta uma ponte entre o projeto do data center e a capacidade hídrica da cidade.\n"
        "Analogia central: cidade = computador · data center = jogo pesado · nosso produto = Ficha Técnica.",
        size=15, bold=True, color=C_NAVY,
    )

    # =========================================================================
    # SLIDE 3 — A SOLUÇÃO
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header_footer(s3, "A solução", "Ficha Técnica da Cidade: de MW para vazão", "03")

    steps = [
        ("1", "Dados públicos", "Clima, população, consumo urbano e capacidade real do sistema (ETA e manancial)."),
        ("2", "Modelos de ML", "Modelo 1 (demanda urbana + P90) e Modelo 2 v6 (fator sazonal do data center)."),
        ("3", "Cenários físicos", "MW, WUE (tecnologia de resfriamento) e regime operacional em faixas claras."),
        ("4", "Decisão pública", "Mês crítico, folga disponível, MW máximos, dashboard offline e checklist com semáforo."),
    ]
    for i, (num_s, stitle, sbody) in enumerate(steps):
        x = 0.65 + i * 3.08
        add_rect(s3, x, 1.55, 2.75, 2.85, C_WHITE, border_color=C_BORDER, radius=True)
        add_rect(s3, x + 0.20, 1.78, 0.46, 0.46, C_TEAL if i < 3 else C_ORANGE, radius=True)
        add_text(s3, x + 0.20, 1.82, 0.46, 0.38, num_s, size=15, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        add_text(s3, x + 0.20, 2.38, 2.35, 0.38, stitle, size=16, bold=True, color=C_NAVY)
        add_text(s3, x + 0.20, 2.82, 2.35, 1.45, sbody, size=13, color=C_TEXT)
        if i < 3:
            add_text(s3, x + 2.77, 2.70, 0.30, 0.45, "→", size=22, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)

    add_rect(s3, 0.65, 4.78, 12.03, 1.70, C_NAVY, radius=True)
    add_text(
        s3, 0.95, 5.00, 11.4, 0.55,
        "Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 × fator sazonal",
        size=21, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER,
    )
    add_text(
        s3, 0.95, 5.68, 11.4, 0.60,
        "O ML entrega a forma sazonal (como o consumo sobe no calor). O nível absoluto entra pelas premissas físicas do projeto.\n"
        "Folga = Capacidade do sistema − Demanda_cidade_P90   |   MW_max = max(0, Folga ÷ (WUE × 24 × fator sazonal))",
        size=13, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.CENTER,
    )

    # =========================================================================
    # SLIDE 4 — DADOS
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header_footer(s4, "Dados e preparação", "100% dados públicos reais — zero dados sintéticos", "04")

    kpis_s4 = [
        ("2.456", "Oregon (Modelo 1)", "8 cidades limpas · OWRD + NOAA + US Census · The Dalles fora do treino", C_NAVY),
        ("1.507", "Virgínia (Modelo 2)", "54 instalações · clima Open-Meteo padronizado", C_TEAL),
        ("156", "The Dalles (Modelo 2)", "2 campi com hidrômetros públicos do Google", C_TEAL),
        ("60", "Loudoun (Externo)", "Validação externa pura · nunca entra no treino", C_ORANGE),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis_s4):
        x = 0.65 + i * 3.07
        add_rect(s4, x, 1.50, 2.84, 1.95, C_WHITE, border_color=C_BORDER, radius=True)
        add_rect(s4, x, 1.50, 2.84, 0.09, col, radius=False)
        add_text(s4, x + 0.18, 1.72, 2.48, 0.62, val, size=32, bold=True, color=col)
        add_text(s4, x + 0.18, 2.38, 2.48, 0.32, lbl, size=13.5, bold=True, color=C_NAVY)
        add_text(s4, x + 0.18, 2.72, 2.48, 0.65, sub, size=11, color=C_MUTED)

    add_card(
        s4, 0.65, 3.75, 5.85, 2.85,
        "Alvo e features do Modelo 2 (v6)",
        "Alvo: fator_sazonal = consumo diário do mês ÷ média anual da instalação.\n\n"
        "Features harmonizadas: temperatura média e máxima, dias quentes (≥ 30 °C), "
        "precipitação e calendário sen/cos.\n\n"
        "Versão puramente climática (sem calendário do Hemisfério Norte) para transferência ao Sul.",
        accent=C_TEAL, title_size=15.5, body_size=13,
    )
    add_card(
        s4, 6.83, 3.75, 5.85, 2.85,
        "Auditoria rigorosa e cuidados de dados",
        "• 520 meses anômalos do Oregon separados em arquivo de auditoria (zero deleção silenciosa).\n"
        "• 19 linhas de reforma (columbia_rd 2025/2026) barradas na v6.\n"
        "• Anos incompletos e rampas excluídos do treino; 142 meses sem hidrômetro mantidos como NaN.\n"
        "• wue_evaporative removida para eliminar circularidade com o clima.\n"
        "• Validação sem vazamento: GroupKFold por instalação e LOCO por cidade.",
        accent=C_ORANGE, title_size=15.5, body_size=12.5,
    )

    # =========================================================================
    # SLIDE 5 — EDA
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header_footer(s5, "Análise exploratória (EDA)", "A sazonalidade é real — e mensurável", "05")

    add_rect(s5, 0.65, 1.48, 7.75, 5.05, C_WHITE, border_color=C_BORDER, radius=True)
    s5.shapes.add_picture(str(img_eda), Inches(0.78), Inches(1.62), width=Inches(7.48))
    add_text(s5, 0.82, 6.18, 7.3, 0.28, "Fonte: painel sazonal harmonizado, The Dalles (2018).", size=10.5, color=C_MUTED)

    add_text(s5, 8.68, 1.48, 4.0, 0.35, "O que os dados mostram", size=16, bold=True, color=C_NAVY)
    add_card(s5, 8.68, 1.92, 4.0, 1.05, "Pico no verão", "Julho chega a 1,68× a média anual.", accent=C_ORANGE, title_size=14, body_size=12.5)
    add_card(s5, 8.68, 3.10, 4.0, 1.05, "Vale no inverno", "Janeiro fica em 0,59× a média (amplitude de ~2,8×).", accent=C_TEAL, title_size=14, body_size=12.5)
    add_card(s5, 8.68, 4.28, 4.0, 1.05, "Calor domina (94,7%)", "hot_days (42,7%) + temp_mean (33,0%) + temp_max (19,0%).", accent=C_NAVY, title_size=14, body_size=12)
    add_card(s5, 8.68, 5.46, 4.0, 1.07, "3 regimes na Virgínia", "Contínuo moderado (10), verão liga/desliga (31) e plano (14).", accent=C_TEAL, title_size=14, body_size=12)

    # =========================================================================
    # SLIDE 6 — MODELOS
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header_footer(s6, "Modelos e experimentação", "Dois modelos, uma decisão", "06")

    # Card esquerdo — Modelo 1
    add_rect(s6, 0.65, 1.50, 5.85, 5.10, C_WHITE, border_color=C_BORDER, radius=True)
    add_rect(s6, 0.65, 1.50, 5.85, 0.10, C_NAVY, radius=False)
    add_text(s6, 0.90, 1.75, 5.35, 0.40, "Modelo 1 · Demanda urbana", size=19, bold=True, color=C_NAVY)
    add_text(s6, 0.90, 2.18, 5.35, 0.45, "RidgeCV sobre log(demanda), com correção de Duan (1,0445) e margem conservadora P90.", size=13, color=C_MUTED)
    add_text(s6, 0.90, 2.80, 5.35, 0.72, "MAE 2.845,9 m³/dia", size=30, bold=True, color=C_TEAL)
    add_text(
        s6, 0.90, 3.60, 5.35, 2.75,
        "• MAPE 33,3% · ganho de +22,9% no ano e +29,8% no verão crítico vs. baseline per capita.\n\n"
        "• Validação Leave-One-City-Out (LOCO): RandomForest memoriza no tempo, mas RidgeCV generaliza melhor em cidade nunca vista.\n\n"
        "• Validação externa em The Dalles: margem P90 cobre 91,2% a 100% dos meses de verão.",
        size=13, color=C_TEXT,
    )

    # Card direito — Modelo 2
    add_rect(s6, 6.83, 1.50, 5.85, 5.10, C_WHITE, border_color=C_BORDER, radius=True)
    add_rect(s6, 6.83, 1.50, 5.85, 0.10, C_TEAL, radius=False)
    add_text(s6, 7.08, 1.75, 5.35, 0.40, "Modelo 2 · Fator sazonal v6", size=19, bold=True, color=C_NAVY)
    add_text(s6, 7.08, 2.18, 5.35, 0.45, "RidgeCV e RandomForest com clima Open-Meteo + avaliação segmentada por regime_site.", size=13, color=C_MUTED)
    add_text(s6, 7.08, 2.80, 5.35, 0.72, "+68,3% vs. constante", size=30, bold=True, color=C_ORANGE)
    add_text(
        s6, 7.08, 3.60, 5.35, 2.75,
        "• Transferência Virgínia contínua → The Dalles: MAE 0,0849 (+68,3% vs. constante 1,0).\n\n"
        "• Virgínia temporal: +24,3% vs. constante 1,0 e +7,5% vs. média do mês.\n\n"
        "• Validação externa em Loudoun (60 meses fora do treino): separar o regime contínuo reduz o MAE em 44% (de 0,4883 para 0,2726).",
        size=13, color=C_TEXT,
    )

    # =========================================================================
    # SLIDE 7 — RESULTADOS
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header_footer(s7, "Resultados", "O ganho aparece quando o baseline é honesto", "07")

    add_rect(s7, 0.65, 1.48, 7.75, 5.05, C_WHITE, border_color=C_BORDER, radius=True)
    s7.shapes.add_picture(str(img_res), Inches(0.78), Inches(1.62), width=Inches(7.48))

    add_text(s7, 8.68, 1.48, 4.0, 0.35, "Leitura dos resultados", size=16, bold=True, color=C_NAVY)
    add_card(
        s7, 8.68, 1.95, 4.0, 1.45,
        "Consistência no regime contínuo",
        "O modelo vence a média do mês e a constante 1,0 na maioria dos cenários — inclusive na validação externa em Loudoun (+37,6%).",
        accent=C_TEAL, title_size=14, body_size=12.5,
    )
    add_card(
        s7, 8.68, 3.58, 4.0, 1.45,
        "Exceção honesta: regime plano",
        "Em locais sem sazonalidade climática (14 sites na Virgínia), a constante 1,0 é mais honesta do que forçar um modelo climático.",
        accent=C_ORANGE, title_size=14, body_size=12.5,
    )
    add_card(
        s7, 8.68, 5.21, 4.0, 1.32,
        "Faixa de erro (MAE do fator)",
        "MAE entre 0,08 e 0,58 conforme o cenário. Separar regimes é o maior ganho de transferência.",
        accent=C_NAVY, title_size=14, body_size=12.5,
    )

    # =========================================================================
    # SLIDE 8 — APLICAÇÃO: THE DALLES + ELDORADO DO SUL
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header_footer(s8, "Aplicação prática", "The Dalles (validação) e Eldorado do Sul (cenários físicos)", "08")

    # The Dalles
    add_rect(s8, 0.65, 1.50, 5.85, 5.10, C_WHITE, border_color=C_BORDER, radius=True)
    add_rect(s8, 0.65, 1.50, 5.85, 0.10, C_TEAL, radius=False)
    add_text(s8, 0.90, 1.75, 5.35, 0.38, "The Dalles (OR) · Validado por ML + OWRD", size=17.5, bold=True, color=C_NAVY)
    add_text(s8, 0.90, 2.15, 5.35, 0.35, "Capacidade: 9,9 MGD (37.475,6 m³/dia) · Demanda P90 · Fator P90 v6", size=12, color=C_MUTED)

    add_rect(s8, 0.90, 2.65, 2.55, 1.45, C_ORANGE_LIGHT, border_color=C_ORANGE, radius=True)
    add_text(s8, 1.05, 2.75, 2.25, 0.28, "MÊS CRÍTICO (JUNHO)", size=10.5, bold=True, color=C_ORANGE)
    add_text(s8, 1.05, 3.05, 2.25, 0.55, "141,8 MW", size=26, bold=True, color=C_NAVY)
    add_text(s8, 1.05, 3.65, 2.25, 0.30, "com WUE 1,80 L/kWh", size=11.5, color=C_TEXT)

    add_rect(s8, 3.65, 2.65, 2.60, 1.45, C_TEAL_LIGHT, border_color=C_TEAL, radius=True)
    add_text(s8, 3.80, 2.75, 2.30, 0.28, "MELHOR MÊS (MARÇO)", size=10.5, bold=True, color=C_TEAL)
    add_text(s8, 3.80, 3.05, 2.30, 0.55, "694,8 MW", size=26, bold=True, color=C_NAVY)
    add_text(s8, 3.80, 3.65, 2.30, 0.30, "com WUE 1,80 L/kWh", size=11.5, color=C_TEXT)

    add_text(
        s8, 0.90, 4.35, 5.35, 2.00,
        "• Trocar para tecnologia híbrida eficiente (WUE 0,25 L/kWh) eleva o teto do mês crítico de 141,8 MW para 1.021,2 MW (> 7×).\n\n"
        "• Prova que olhar a média anual mascara o gargalo real do verão.",
        size=13.5, color=C_TEXT,
    )

    # Eldorado do Sul
    add_rect(s8, 6.83, 1.50, 5.85, 5.10, C_WHITE, border_color=C_BORDER, radius=True)
    add_rect(s8, 6.83, 1.50, 5.85, 0.10, C_ORANGE, radius=False)
    add_text(s8, 7.08, 1.75, 5.35, 0.38, "Eldorado do Sul (RS) · Cenário Físico (sem ML)", size=17.5, bold=True, color=C_NAVY)
    add_text(s8, 7.08, 2.15, 5.35, 0.35, "Consumo urbano ref.: 6.886 m³/dia · IBGE, SINISA 2024 e PRAE Corsan 2025", size=12, color=C_MUTED)

    add_rect(s8, 7.08, 2.65, 5.35, 1.15, C_RED_LIGHT, border_color=C_RED, radius=True)
    add_text(
        s8, 7.25, 2.75, 5.05, 0.95,
        "MANANCIAL ≠ ETA: Lago Guaíba tem 25,27 milhões m³/dia outorgáveis (13% uso).\n"
        "Mas a rede pública (SIGUA) já opera a 141,9% do projeto (45.360 m³/dia) + 1.860 m³ de reservação (~6,5 h) → 0 MW de folga na rede atual.",
        size=11.5, bold=True, color=C_RED,
    )

    add_text(
        s8, 7.08, 4.02, 5.35, 2.35,
        "Cenários para 1.800 MW autorizados (fator 1,00×):\n\n"
        "• WUE 0,05 (fechado): 2.160 m³/dia · 0,86 piscina/dia · 31,4% do consumo urbano.\n"
        "• WUE 0,50 (híbrido): 21.600 m³/dia · 8,64 piscinas/dia · 47,6% do SIGUA.\n"
        "• WUE 1,80 (evaporativo): 77.760 m³/dia · 31,1 piscinas/dia · 171,4% do SIGUA (36× diferença pela tecnologia!).",
        size=12.8, color=C_TEXT,
    )

    # =========================================================================
    # SLIDE 9 — LIMITAÇÕES E PRÓXIMOS PASSOS
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header_footer(s9, "Limitações e futuro", "O que o modelo não resolve — e como evoluir", "09")

    lims = [
        ("Poucos dados no P90", "The Dalles tem 8–9 observações por mês; o P90 fica próximo do máximo histórico (conservador).", C_TEAL),
        ("Regime plano", "Sem sazonalidade climática, o modelo não supera a constante 1,0 — e declaramos isso abertamente.", C_ORANGE),
        ("WUE é premissa", "Tecnologia e consumo precisam ser confirmados em contrato; bases da Virgínia não informam MW.", C_NAVY),
        ("Capacidade é local", "Outorga, ETA, rede e reservação são dados de engenharia local, externos ao ML.", C_TEAL),
    ]
    coords = [(0.65, 1.50), (6.83, 1.50), (0.65, 3.40), (6.83, 3.40)]
    for (x, y), (t, b, col) in zip(coords, lims):
        add_card(s9, x, y, 5.85, 1.65, t, b, accent=col, title_size=16, body_size=13.5)

    add_rect(s9, 0.65, 5.32, 12.03, 1.25, C_TEAL_LIGHT, border_color=C_TEAL, radius=True)
    add_text(
        s9, 0.92, 5.47, 11.5, 0.98,
        "Uso responsável: ferramenta de triagem e comparação de cenários — não substitui projeto, outorga ou licenciamento.\n"
        "Melhorias futuras: integrar séries mensais de concessionárias no Brasil e adotar MLflow + Model Registry ao escalar para dezenas de cidades.",
        size=13.5, bold=True, color=C_NAVY,
    )

    # =========================================================================
    # SLIDE 10 — DEMO E FECHAMENTO
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header_footer(s10, "Demo", "Veja a Ficha Técnica em ação", "10")

    # Esquerda: app.py + Checklist
    add_rect(s10, 0.65, 1.55, 5.75, 4.95, C_WHITE, border_color=C_BORDER, radius=True)
    add_rect(s10, 0.65, 1.55, 5.75, 0.10, C_TEAL, radius=False)
    add_text(s10, 0.92, 1.82, 5.20, 0.42, "app.py · dashboard Streamlit (100% offline)", size=18, bold=True, color=C_NAVY)
    add_text(
        s10, 0.92, 2.40, 5.20, 2.75,
        "1. Selecione a cidade (The Dalles ou Eldorado do Sul) e o cenário de MW.\n\n"
        "2. Ajuste o WUE (tecnologia de resfriamento) e o fator sazonal.\n\n"
        "3. Veja mês crítico, folga, semáforo e contraste SIGUA vs. manancial.\n\n"
        "4. Complemento: Checklist de 1 página para prefeituras (docs/checklist_prefeituras.md).",
        size=14, color=C_TEXT,
    )
    add_text(s10, 0.92, 5.75, 5.20, 0.45, "github.com/GabiZaluski/challenge1-datacenters-agua", size=13, bold=True, color=C_TEAL)

    # Direita: caixa do Vídeo Demonstrativo
    add_rect(s10, 6.75, 1.55, 5.93, 3.80, C_NAVY, radius=True)
    add_rect(s10, 9.20, 2.45, 1.05, 1.05, C_TEAL, radius=True)
    add_text(s10, 9.20, 2.60, 1.05, 0.75, "▶", size=34, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_text(s10, 7.10, 3.70, 5.25, 0.45, "Vídeo demonstrativo (1m15s)", size=20, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_text(
        s10, 7.10, 4.20, 5.25, 0.85,
        "Inserir o arquivo .mp4 (ou link/QR code) aqui antes da entrega final (17/12).\n"
        "Roteiro exato de gravação em docs/roteiro_apresentacao.md.",
        size=12, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.CENTER,
    )

    add_rect(s10, 6.75, 5.58, 5.93, 0.92, C_ORANGE_LIGHT, border_color=C_ORANGE, radius=True)
    add_text(
        s10, 7.00, 5.76, 5.45, 0.55,
        "Obrigado! Abrimos para os 7 minutos de discussão com os mentores.",
        size=15, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER,
    )

    prs.save(str(OUT_PPTX))
    print(f"Apresentacao final gerada: {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_presentation()
