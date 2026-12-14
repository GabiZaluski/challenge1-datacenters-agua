# -*- coding: utf-8 -*-
"""Gera a Ficha Tecnica da Cidade (The Dalles e Eldorado do Sul).

Saidas:
- reports/ficha_the_dalles.csv
- reports/ficha_eldorado.csv
- reports/ficha_tecnica_resumo.md

Entrada de The Dalles: data/raw/the_dalles_captacao_mensal.csv
(captacao mensal da cidade, OWRD, em milhoes de galoes).
Fator sazonal: reports/fator_sazonal_parametros_v6.json, se existir;
caso contrario usa os valores P90 de FATOR_P90_FALLBACK.

Rode a partir da raiz do repositorio:
  python src/ficha_tecnica.py
"""
import glob
import json
import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)

M3_POR_MG = 3785.411784
CAPACIDADE_THE_DALLES_MGD = 9.9
WUE_CENARIOS = [0.02, 0.05, 0.25, 0.50, 1.19, 1.80]
FATOR_P90_FALLBACK = {1: 0.7553, 2: 0.7735, 3: 0.8141, 4: 0.8787, 5: 1.0836,
                      6: 1.3547, 7: 1.6602, 8: 1.6105, 9: 1.4010, 10: 1.0838,
                      11: 0.8899, 12: 0.8620}

DEMANDA_URBANA_ELDORADO = 6886.0
SIGUA_PROJETO = 31968.0
SIGUA_ATUAL = 45360.0
GUAIRA_OUTORVAVEL = 25274592.0
PISCINA_OLIMPICA = 2500.0
PER_CAPITA = 180.7
CARGAS_ELDORADO = [54, 1800, 4750, 5000]


def achar_arquivo(padrao):
    for pasta in (os.path.join(BASE, "data", "raw"), os.path.join(BASE, "data", "processed")):
        achados = sorted(glob.glob(os.path.join(pasta, padrao)))
        if achados:
            return achados[0]
    raise FileNotFoundError(f"Arquivo {padrao} nao encontrado em data/raw ou data/processed.")


def fatores_p90():
    caminho = os.path.join(REP, "fator_sazonal_parametros_v6.json")
    if not os.path.exists(caminho):
        return FATOR_P90_FALLBACK
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    curva = dados.get("curvas_mensais_referencia", {}).get("the_dalles_continuo", {})
    return {m: float(curva.get(str(m), {}).get("p90", FATOR_P90_FALLBACK[m])) for m in range(1, 13)}


def ficha_the_dalles():
    caminho = achar_arquivo("the_dalles_captacao_mensal.csv")
    df = pd.read_csv(caminho)
    df["dias"] = df["mes"].str[:7].map(lambda s: pd.Period(s).days_in_month)
    df["captacao_m3_dia"] = df["captacao_cidade_mi_galoes_mes"] * M3_POR_MG / df["dias"]
    cidade = df.groupby("mes_num")["captacao_m3_dia"].agg(
        media="mean", p90=lambda s: s.quantile(0.90)).reset_index()
    cidade = cidade.rename(columns={"mes_num": "mes"})
    cidade["fator_sazonal_p90"] = cidade["mes"].map(fatores_p90())
    capacidade = CAPACIDADE_THE_DALLES_MGD * M3_POR_MG

    linhas = []
    for _, r in cidade.iterrows():
        folga = capacidade - r["p90"]
        for wue in WUE_CENARIOS:
            dc_por_mw = wue * 24 * r["fator_sazonal_p90"]
            linhas.append({
                "cidade": "The Dalles",
                "mes": int(r["mes"]),
                "demanda_cidade_media_m3_dia": round(r["media"], 1),
                "demanda_cidade_p90_m3_dia": round(r["p90"], 1),
                "capacidade_m3_dia": round(capacidade, 1),
                "wue_l_kwh": wue,
                "fator_sazonal_p90": r["fator_sazonal_p90"],
                "demanda_dc_por_mw_m3_dia": round(dc_por_mw, 2),
                "folga_m3_dia": round(folga, 1),
                "mw_max": round(max(0.0, folga / dc_por_mw), 1),
            })
    return pd.DataFrame(linhas)


def ficha_eldorado():
    linhas = []
    for mw in CARGAS_ELDORADO:
        for wue in WUE_CENARIOS:
            for fator in (1.0, 1.60):
                dc = wue * mw * 24 * fator
                linhas.append({
                    "cidade": "Eldorado do Sul",
                    "cenario": f"{mw} MW | WUE {wue:.2f} | fator {fator:.2f}",
                    "carga_mw": mw,
                    "wue_l_kwh": wue,
                    "fator_sazonal": fator,
                    "demanda_dc_m3_dia": round(dc, 1),
                    "demanda_dc_l_s": round(dc / 86.4, 1),
                    "piscinas_dia": round(dc / PISCINA_OLIMPICA, 2),
                    "pct_consumo_eldorado": round(100 * dc / DEMANDA_URBANA_ELDORADO, 1),
                    "pct_sigua_atual": round(100 * dc / SIGUA_ATUAL, 1),
                    "pct_guaiba_outorgavel": round(100 * dc / GUAIRA_OUTORVAVEL, 5),
                    "habitantes_equivalentes": round(dc * 1000 / PER_CAPITA),
                    "limite_rede_sigua": "0 MW (SIGUA ja em 141.9% do projeto)",
                    "limite_manancial_mw": round((GUAIRA_OUTORVAVEL - DEMANDA_URBANA_ELDORADO) / (wue * 24 * fator)),
                    "observacao": "CENARIO FISICO (sem ML mensal validado)",
                })
    return pd.DataFrame(linhas)


def resumo(td, el):
    crit = td[td["wue_l_kwh"] == 1.80].sort_values("mw_max").iloc[0]
    best = td[td["wue_l_kwh"] == 1.80].sort_values("mw_max").iloc[-1]
    e = el[(el["carga_mw"] == 1800) & (el["wue_l_kwh"] == 0.05) & (el["fator_sazonal"] == 1.0)].iloc[0]
    a = el[(el["carga_mw"] == 1800) & (el["wue_l_kwh"] == 1.80) & (el["fator_sazonal"] == 1.0)].iloc[0]
    return (
        "# Ficha Tecnica — resumo\n\n"
        "## The Dalles (validacao)\n\n"
        f"- Capacidade considerada: 9,9 MGD = {CAPACIDADE_THE_DALLES_MGD * M3_POR_MG:,.1f} m3/dia.\n"
        "- Demanda da cidade: captacao mensal observada (media e P90).\n"
        "- Fator sazonal do data center: P90 da curva `the_dalles_continuo` (v6).\n"
        f"- Pior mes para WUE 1,80 L/kWh: mes {int(crit['mes'])}, com **{crit['mw_max']:.1f} MW** maximos.\n"
        f"- Melhor mes para WUE 1,80 L/kWh: mes {int(best['mes'])}, com **{best['mw_max']:.1f} MW** maximos.\n\n"
        "## Eldorado do Sul (cenarios fisicos)\n\n"
        f"- Demanda urbana de referencia: {DEMANDA_URBANA_ELDORADO:,.0f} m3/dia.\n"
        f"- SIGUA: {SIGUA_PROJETO:,.0f} m3/dia de projeto; operacao atual {SIGUA_ATUAL:,.0f} m3/dia (141,9% do projeto).\n"
        f"- Lago Guaiba: {GUAIRA_OUTORVAVEL:,.0f} m3/dia outorgaveis.\n"
        f"- 1.800 MW com WUE 0,05: **{e['demanda_dc_m3_dia']:,.1f} m3/dia** ({e['pct_consumo_eldorado']:.1f}% do consumo urbano).\n"
        f"- 1.800 MW com WUE 1,80: **{a['demanda_dc_m3_dia']:,.1f} m3/dia** ({a['pct_consumo_eldorado']:.1f}% do consumo urbano; {a['pct_sigua_atual']:.1f}% do SIGUA atual).\n"
        "- Limite da rede publica: **0 MW adicionais** enquanto o SIGUA estiver acima da capacidade de projeto.\n"
    )


def main():
    td = ficha_the_dalles()
    el = ficha_eldorado()
    td.to_csv(os.path.join(REP, "ficha_the_dalles.csv"), index=False)
    el.to_csv(os.path.join(REP, "ficha_eldorado.csv"), index=False)
    with open(os.path.join(REP, "ficha_tecnica_resumo.md"), "w", encoding="utf-8") as f:
        f.write(resumo(td, el))
    print(f"The Dalles: {len(td)} linhas -> reports/ficha_the_dalles.csv")
    print(f"Eldorado do Sul: {len(el)} linhas -> reports/ficha_eldorado.csv")
    print("Resumo: reports/ficha_tecnica_resumo.md")


if __name__ == "__main__":
    main()
