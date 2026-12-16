# -*- coding: utf-8 -*-
"""Dashboard fino em Streamlit — Ficha Tecnica da Cidade (Data Centers e Agua).

Le exclusivamente os CSVs pre-calculados em reports/:
- reports/ficha_the_dalles.csv
- reports/ficha_eldorado.csv

Nao executa treino nem requisicoes externas (100% offline).

Uso:
    streamlit run app.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "reports"
TD_CSV = REPORTS_DIR / "ficha_the_dalles.csv"
EL_CSV = REPORTS_DIR / "ficha_eldorado.csv"

MESES_PT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

WUE_DESCRICAO = {
    0.02: "0,02 L/kWh — Circuito fechado / ar (ultraeficiente)",
    0.05: "0,05 L/kWh — Circuito fechado com reposição mínima",
    0.25: "0,25 L/kWh — Híbrido eficiente",
    0.50: "0,50 L/kWh — Híbrido moderado",
    1.19: "1,19 L/kWh — Evaporativo (mediana setor)",
    1.80: "1,80 L/kWh — Evaporativo convencional / conservador",
}

DEMANDA_URBANA_ELDORADO = 6886.0
SIGUA_PROJETO = 31968.0
SIGUA_ATUAL = 45360.0
GUAIBA_OUTORGAVEL = 25274592.0
RESERVACAO_ELDORADO = 1860.0


@st.cache_data
def carregar_dados():
    td = pd.read_csv(TD_CSV)
    el = pd.read_csv(EL_CSV)
    return td, el


def formatar_num(valor: float, casas: int = 1) -> str:
    txt = f"{valor:,.{casas}f}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def semaforo_the_dalles(folga_m3: float, capacidade_m3: float) -> tuple[str, str]:
    pct_folga = 100.0 * folga_m3 / capacidade_m3 if capacidade_m3 > 0 else 0.0
    if folga_m3 <= 0:
        return "🔴 VERMELHO", f"Folga esgotada ({formatar_num(pct_folga)}% da capacidade)"
    if pct_folga <= 20.0:
        return "🟡 AMARELO", f"Folga restrita ({formatar_num(pct_folga)}% da capacidade no mês crítico)"
    return "🟢 VERDE", f"Folga > 20% ({formatar_num(pct_folga)}% da capacidade no mês crítico)"


def render_aba_the_dalles(td: pd.DataFrame) -> None:
    st.subheader("The Dalles (Oregon, EUA) — Validação Externa com Dados Mensais + ML v6")
    st.info(
        "**Nota metodológica:** A demanda urbana usa a captação mensal observada (OWRD) com "
        "margem conservadora **P90** (8–9 observações por mês — resultado próximo do máximo histórico). "
        "O fator sazonal do data center usa o **P90 da curva `the_dalles_continuo` (Modelo 2 v6)**. "
        "Fórmula física: `Demanda_DC (m³/dia) = WUE × MW × 24 × fator_sazonal`."
    )

    wues_disp = sorted(td["wue_l_kwh"].unique().tolist())
    wue_padrao = wues_disp.index(1.80) if 1.80 in wues_disp else 0
    wue_sel = st.selectbox(
        "Selecione o cenário de eficiência hídrica (WUE):",
        options=wues_disp,
        index=wue_padrao,
        format_func=lambda v: WUE_DESCRICAO.get(v, f"{v:.2f} L/kWh"),
        key="td_wue",
    )

    df_wue = td[td["wue_l_kwh"] == wue_sel].sort_values("mes").copy()
    df_wue["mes_nome"] = df_wue["mes"].map(MESES_PT)

    crit = df_wue.sort_values("mw_max").iloc[0]
    best = df_wue.sort_values("mw_max").iloc[-1]
    capacidade = float(df_wue["capacidade_m3_dia"].iloc[0])
    sem_label, sem_desc = semaforo_the_dalles(float(crit["folga_m3_dia"]), capacidade)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Capacidade do sistema", f"{formatar_num(capacidade)} m³/dia", "9,9 MGD")
    c2.metric(
        f"MW máximo — mês crítico ({MESES_PT[int(crit['mes'])]})",
        f"{formatar_num(crit['mw_max'])} MW",
        f"Folga P90: {formatar_num(crit['folga_m3_dia'])} m³/dia",
    )
    c3.metric(
        f"MW máximo — melhor mês ({MESES_PT[int(best['mes'])]})",
        f"{formatar_num(best['mw_max'])} MW",
        f"Folga P90: {formatar_num(best['folga_m3_dia'])} m³/dia",
    )
    c4.metric("Semáforo (mês crítico)", sem_label, sem_desc)

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        fig1, ax1 = plt.subplots(figsize=(6.4, 4.0))
        x = range(len(df_wue))
        ax1.fill_between(
            x,
            df_wue["demanda_cidade_p90_m3_dia"],
            capacidade,
            color="#d4edda",
            alpha=0.55,
            label="Folga disponível (P90)",
        )
        ax1.plot(
            x,
            df_wue["demanda_cidade_media_m3_dia"],
            marker="o",
            color="#1f77b4",
            linewidth=2,
            label="Demanda urbana média",
        )
        ax1.plot(
            x,
            df_wue["demanda_cidade_p90_m3_dia"],
            marker="s",
            color="#d95f02",
            linewidth=2,
            linestyle="--",
            label="Demanda urbana P90 (conservadora)",
        )
        ax1.axhline(
            capacidade,
            color="#b2182b",
            linewidth=2,
            linestyle="-",
            label=f"Capacidade ({formatar_num(capacidade)} m³/dia)",
        )
        ax1.set_xticks(list(x))
        ax1.set_xticklabels(df_wue["mes_nome"])
        ax1.set_ylabel("m³/dia")
        ax1.set_title("Demanda Urbana (Média e P90) vs. Capacidade")
        ax1.grid(axis="y", alpha=0.3)
        ax1.legend(fontsize=8, loc="upper right")
        fig1.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

    with col_g2:
        fig2, ax2 = plt.subplots(figsize=(6.4, 4.0))
        cores = [
            "#b2182b" if int(m) == int(crit["mes"]) else "#2b83ba"
            for m in df_wue["mes"]
        ]
        barras = ax2.bar(df_wue["mes_nome"], df_wue["mw_max"], color=cores)
        ax2.set_ylabel("MW máximos suportados")
        ax2.set_title(f"Capacidade Máxima de Data Center (WUE {wue_sel:.2f} L/kWh)")
        ax2.grid(axis="y", alpha=0.3)
        for bar, val in zip(barras, df_wue["mw_max"]):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{val:,.0f}".replace(",", "."),
                ha="center",
                va="bottom",
                fontsize=7.5,
            )
        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    with st.expander("Ver tabela mensal completa — The Dalles", expanded=True):
        cols_exibir = [
            "mes_nome",
            "demanda_cidade_media_m3_dia",
            "demanda_cidade_p90_m3_dia",
            "capacidade_m3_dia",
            "folga_m3_dia",
            "fator_sazonal_p90",
            "demanda_dc_por_mw_m3_dia",
            "mw_max",
        ]
        st.dataframe(df_wue[cols_exibir], width="stretch", hide_index=True)


def render_aba_eldorado(el: pd.DataFrame) -> None:
    st.subheader("Eldorado do Sul (RS) — Cenários Físicos (Scala AI City)")
    st.warning(
        "**AVISO METODOLÓGICO — CENÁRIO FÍSICO (sem ML mensal validado):** "
        "Eldorado do Sul não possui série mensal pública de consumo urbano nem definição contratual "
        "da tecnologia de resfriamento do empreendimento. Os números abaixo são **simulações físicas** "
        "(`WUE × MW × 24 × fator_sazonal`) ancoradas em dados oficiais (IBGE, SINISA 2024, PRAE Corsan 2025 e SEMA 2022). "
        "**Achado central:** o manancial (Lago Guaíba) tem água livre, mas a rede pública atual (SIGUA) já opera a **141,9%** da capacidade de projeto."
    )

    f1, f2, f3 = st.columns(3)
    cargas = sorted(el["carga_mw"].unique().tolist())
    wues = sorted(el["wue_l_kwh"].unique().tolist())
    fatores = sorted(el["fator_sazonal"].unique().tolist())

    carga_sel = f1.selectbox(
        "Carga elétrica do data center (MW):",
        options=cargas,
        index=cargas.index(1800) if 1800 in cargas else 0,
        format_func=lambda v: f"{v:,.0f} MW".replace(",", "."),
        key="el_mw",
    )
    wue_sel = f2.selectbox(
        "Eficiência hídrica (WUE):",
        options=wues,
        index=wues.index(1.80) if 1.80 in wues else 0,
        format_func=lambda v: WUE_DESCRICAO.get(v, f"{v:.2f} L/kWh"),
        key="el_wue",
    )
    fator_sel = f3.selectbox(
        "Fator sazonal:",
        options=fatores,
        index=0,
        format_func=lambda v: "1,00× (média anual)" if v == 1.0 else f"{v:.2f}× (pico de verão)",
        key="el_fator",
    )

    linha = el[
        (el["carga_mw"] == carga_sel)
        & (el["wue_l_kwh"] == wue_sel)
        & (el["fator_sazonal"] == fator_sel)
    ].iloc[0]

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric(
        "Demanda do data center",
        f"{formatar_num(linha['demanda_dc_m3_dia'])} m³/dia",
        f"{formatar_num(linha['demanda_dc_l_s'])} L/s",
    )
    k2.metric(
        "Piscinas olímpicas / dia",
        formatar_num(linha["piscinas_dia"], 2),
        "2.500 m³ por piscina",
    )
    k3.metric(
        "% do consumo urbano",
        f"{formatar_num(linha['pct_consumo_eldorado'])}%",
        "Ref.: 6.886 m³/dia",
    )
    k4.metric(
        "% do SIGUA atual",
        f"{formatar_num(linha['pct_sigua_atual'])}%",
        "Limite rede: 0 MW",
    )
    k5.metric(
        "Habitantes equivalentes",
        f"{int(linha['habitantes_equivalentes']):,}".replace(",", "."),
        "Base: 180,7 L/hab/dia",
    )

    st.error(
        f"**Separação obrigatória — Rede Pública vs. Manancial:**  \n"
        f"- **Rede Pública (SIGUA — ETA 01 + ETA 03 em Guaíba):** capacidade de projeto = `31.968 m³/dia` (370 L/s); "
        f"operação atual = `45.360 m³/dia` (525 L/s = **141,9%** do projeto); reservação local em Eldorado = `1.860 m³` (~6,5 h). "
        f"**Folga nominal na rede pública = 0 MW.**  \n"
        f"- **Manancial (Bacia Lago Guaíba):** vazão outorgável = `25.274.592 m³/dia` (292,53 m³/s; apenas 13% comprometida). "
        f"Este cenário representa **`{linha['pct_guaiba_outorgavel']:.5f}%`** da vazão outorgável do Guaíba."
    )

    df_carga = el[
        (el["carga_mw"] == carga_sel) & (el["fator_sazonal"] == fator_sel)
    ].sort_values("wue_l_kwh")

    col_e1, col_e2 = st.columns(2)

    with col_e1:
        fig_e1, ax_e1 = plt.subplots(figsize=(6.4, 4.2))
        labels = [f"WUE\n{w:.2f}" for w in df_carga["wue_l_kwh"]]
        cores = [
            "#b2182b" if w == wue_sel else "#4393c3" for w in df_carga["wue_l_kwh"]
        ]
        bars = ax_e1.bar(labels, df_carga["demanda_dc_m3_dia"], color=cores)
        ax_e1.axhline(
            DEMANDA_URBANA_ELDORADO,
            color="#1b7837",
            linestyle=":",
            linewidth=2,
            label=f"Consumo urbano Eldorado ({formatar_num(DEMANDA_URBANA_ELDORADO, 0)} m³/dia)",
        )
        ax_e1.axhline(
            SIGUA_PROJETO,
            color="#e66101",
            linestyle="--",
            linewidth=2,
            label=f"SIGUA projeto ({formatar_num(SIGUA_PROJETO, 0)} m³/dia)",
        )
        ax_e1.axhline(
            SIGUA_ATUAL,
            color="#b2182b",
            linestyle="-",
            linewidth=2,
            label=f"SIGUA atual — 141,9% ({formatar_num(SIGUA_ATUAL, 0)} m³/dia)",
        )
        ax_e1.set_ylabel("m³/dia")
        ax_e1.set_title(f"Demanda para {carga_sel:,} MW (fator {fator_sel:.2f}×) vs. SIGUA".replace(",", "."))
        ax_e1.grid(axis="y", alpha=0.3)
        ax_e1.legend(fontsize=7.5, loc="upper left")
        for b, val in zip(bars, df_carga["demanda_dc_m3_dia"]):
            ax_e1.text(
                b.get_x() + b.get_width() / 2,
                b.get_height(),
                f"{val:,.0f}".replace(",", "."),
                ha="center",
                va="bottom",
                fontsize=7.5,
            )
        fig_e1.tight_layout()
        st.pyplot(fig_e1)
        plt.close(fig_e1)

    with col_e2:
        fig_e2, ax_e2 = plt.subplots(figsize=(6.4, 4.2))
        itens = [
            "Reservação\nEldorado",
            "Consumo urbano\nEldorado",
            "SIGUA\nProjeto",
            "SIGUA\nAtual (141,9%)",
            f"Cenário DC\n({carga_sel} MW)",
            "Lago Guaíba\nOutorgável",
        ]
        valores = [
            RESERVACAO_ELDORADO,
            DEMANDA_URBANA_ELDORADO,
            SIGUA_PROJETO,
            SIGUA_ATUAL,
            float(linha["demanda_dc_m3_dia"]),
            GUAIBA_OUTORGAVEL,
        ]
        cores_comp = ["#878787", "#1b7837", "#e66101", "#b2182b", "#2166ac", "#5aae61"]
        ax_e2.barh(itens, valores, color=cores_comp)
        ax_e2.set_xscale("log")
        ax_e2.set_xlabel("m³/dia (escala logarítmica)")
        ax_e2.set_title("Contraste de Escala: Infraestrutura Local vs. Manancial")
        ax_e2.grid(axis="x", alpha=0.3)
        for i, v in enumerate(valores):
            ax_e2.text(
                v * 1.15,
                i,
                f"{v:,.0f} m³/dia".replace(",", "."),
                va="center",
                fontsize=7.5,
            )
        ax_e2.set_xlim(right=GUAIBA_OUTORGAVEL * 12)
        fig_e2.tight_layout()
        st.pyplot(fig_e2)
        plt.close(fig_e2)

    with st.expander("Ver tabela de cenários — Eldorado do Sul", expanded=True):
        cols_el = [
            "cenario",
            "demanda_dc_m3_dia",
            "demanda_dc_l_s",
            "piscinas_dia",
            "pct_consumo_eldorado",
            "pct_sigua_atual",
            "pct_guaiba_outorgavel",
            "habitantes_equivalentes",
            "limite_rede_sigua",
            "observacao",
        ]
        st.dataframe(df_carga[cols_el], width="stretch", hide_index=True)


def main() -> None:
    st.set_page_config(
        page_title="Ficha Técnica — Data Centers e Água",
        page_icon="💧",
        layout="wide",
    )
    st.title("💧 Ficha Técnica da Cidade — Data Centers e Água")
    st.caption(
        "Challenge 1 · Residência em IA · Instituto Eldorado · "
        "Painel leve 100% offline lendo exclusivamente `reports/ficha_the_dalles.csv` e `reports/ficha_eldorado.csv`."
    )

    if not TD_CSV.exists() or not EL_CSV.exists():
        st.error(
            "Arquivos CSV não encontrados em `reports/`. Execute `python src/ficha_tecnica.py` primeiro."
        )
        st.stop()

    td, el = carregar_dados()

    aba1, aba2 = st.tabs(
        [
            "📊 The Dalles (validado por ML / OWRD)",
            "🌊 Eldorado do Sul (cenários físicos)",
        ]
    )
    with aba1:
        render_aba_the_dalles(td)
    with aba2:
        render_aba_eldorado(el)


if __name__ == "__main__":
    main()
