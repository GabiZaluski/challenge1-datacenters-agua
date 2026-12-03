# -*- coding: utf-8 -*-
"""Painel anual: retirada de água por kWh (Meta e Microsoft) x clima do local.

Uso:
  pip install requests pandas numpy openpyxl matplotlib
  python painel_clima_sites.py

Entrada : dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx (aba Dataset), na mesma pasta.
Clima   : Open-Meteo Historical Weather API (reanalise ERA5), por latitude/longitude. Nao precisa de chave.
Saidas  : clima_por_local_periodo.csv, painel_agua_clima.csv, painel_agua_clima.png
"""
import os, sys, time, io
import numpy as np
import pandas as pd
import requests

ARQ = "dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx"
URL = "https://archive-api.open-meteo.com/v1/archive"
FAKE = os.environ.get("FAKE") == "1"  # modo de teste sem internet

# localidade (como aparece na planilha) -> (latitude, longitude). Coordenadas aproximadas do centro da cidade.
SITES = {
    # Meta
    "Altoona (IA)": (41.65, -93.47), "Clonee (Ireland)": (53.41, -6.44), "DeKalb (IL)": (41.93, -88.75),
    "Eagle Mountain (UT)": (40.31, -112.01), "Forest City (NC)": (35.33, -81.87), "Fort Worth (TX)": (32.90, -97.30),
    "Gallatin (TN)": (36.39, -86.45), "Henrico (VA)": (37.53, -77.35), "Huntsville (AL)": (34.73, -86.59),
    "Kansas City (MO)": (39.20, -94.55), "Los Lunas (NM)": (34.81, -106.73), "Luleå (Sweden)": (65.58, 22.15),
    "Mesa (AZ)": (33.42, -111.83), "New Albany (OH)": (40.08, -82.81), "Odense (Denmark)": (55.40, 10.39),
    "Prineville (OR)": (44.30, -120.83), "Sarpy (NE)": (41.15, -96.04), "Stanton Springs (GA)": (33.55, -83.85),
    # Microsoft
    "Ashburn (VA)": (39.04, -77.49), "Atlanta (GA)": (33.75, -84.39), "Boydton (VA)": (36.67, -78.39),
    "Busan": (35.18, 129.08), "Cheyenne (WY)": (41.14, -104.82), "Chicago (IL)": (41.88, -87.63),
    "Copenhagen": (55.68, 12.57), "Des Moines (IA)": (41.59, -93.62), "Dublin": (53.35, -6.26),
    "East Wenatchee (WA)": (47.42, -120.31), "Gävle – Sandviken": (60.67, 17.14), "Hollands Kroon": (52.85, 4.95),
    "Jakarta": (-6.20, 106.85), "Kuala Lumpur": (3.14, 101.69), "Madrid": (40.42, -3.70), "Malmo": (55.60, 13.00),
    "Manassas (VA)": (38.75, -77.48), "Melbourne": (-37.81, 144.96), "Milan": (45.46, 9.19),
    "Phoenix (AZ)": (33.45, -112.07), "Queretaro": (20.59, -100.39), "Quincy (WA)": (47.23, -119.85),
    "San Antonio (TX)": (29.42, -98.49), "Singapore": (1.35, 103.82), "Sydney": (-33.87, 151.21),
    "Taipei": (25.03, 121.57), "Vienna": (48.21, 16.37), "Warsaw": (52.23, 21.01),
    # Referencias do projeto (mesma fonte de clima, para comparar com o treino)
    "REF The Dalles (OR)": (45.60, -121.18), "REF Eldorado do Sul (RS)": (-30.08, -51.62),
}

# periodos: Meta = ano-calendario; Microsoft = ano fiscal jul-jun (FY25 = 2024-07-01 a 2025-06-30)
PERIODOS = {f"{a}": (f"{a}-01-01", f"{a}-12-31") for a in range(2020, 2025)}
PERIODOS["FY25"] = ("2024-07-01", "2025-06-30")
INI, FIM = "2020-01-01", "2025-06-30"


def baixar(lat, lon):
    if FAKE:
        idx = pd.date_range(INI, FIM + " 23:00", freq="h")
        d = idx.dayofyear.values
        base = 25 - abs(lat) * 0.35
        t = base + (12 * np.sin((d - 110 + (0 if lat >= 0 else 182)) / 365 * 2 * np.pi)) + 4 * np.sin(idx.hour.values / 24 * 2 * np.pi)
        rh = np.clip(70 - 0.8 * (t - base) + 10 * np.sin(idx.hour.values / 24 * 2 * np.pi + 3), 15, 100)
        return pd.DataFrame({"time": idx, "t": t, "rh": rh})
    params = {"latitude": lat, "longitude": lon, "start_date": INI, "end_date": FIM,
              "hourly": "temperature_2m,relative_humidity_2m", "timezone": "auto", "models": "era5"}
    for tent in range(5):
        r = requests.get(URL, params=params, timeout=180)
        if r.status_code == 400 and "models" in params:  # tenta sem escolher o modelo
            params.pop("models")
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(10 * (tent + 1))
            continue
        r.raise_for_status()
        h = r.json()["hourly"]
        return pd.DataFrame({"time": pd.to_datetime(h["time"]), "t": h["temperature_2m"], "rh": h["relative_humidity_2m"]})
    raise RuntimeError(f"Falha ao baixar {lat},{lon}: {r.status_code} {r.text[:200]}")


def bulbo_umido(T, RH):  # Stull (2011)
    RH = np.clip(RH, 5, 99)
    return (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) + np.arctan(T + RH) - np.arctan(RH - 1.676331)
            + 0.00391838 * RH ** 1.5 * np.arctan(0.023101 * RH) - 4.686035)


def resumo(df, ini, fim):
    d = df[(df.time >= ini) & (df.time <= fim + " 23:59")].copy()
    d["tw"] = bulbo_umido(d.t, d.rh)
    d["dia"] = d.time.dt.floor("D")
    dia = d.groupby("dia").agg(tmax=("t", "max"), twmax=("tw", "max"))
    mes_quente = dia.groupby(dia.index.to_period("M")).twmax.mean().max()
    return {"horas": len(d), "t_media_c": d.t.mean(), "umidade_rel_media": d.rh.mean(), "tw_medio_c": d.tw.mean(),
            "tw_p95_c": d.tw.quantile(0.95), "tw_mes_mais_quente_c": mes_quente,
            "pct_horas_tw_acima_20": (d.tw > 20).mean() * 100, "dias_tmax_32": int((dia.tmax >= 32.2).sum())}


def main():
    D = pd.read_excel(ARQ, sheet_name="Dataset")
    linhas = []
    for i, (nome, (lat, lon)) in enumerate(SITES.items(), 1):
        print(f"[{i}/{len(SITES)}] {nome}", flush=True)
        df = baixar(lat, lon)
        for per, (a, b) in PERIODOS.items():
            linhas.append({"localidade": nome, "periodo_clima": per, "lat": lat, "lon": lon, **resumo(df, a, b)})
        if not FAKE:
            time.sleep(2)
    C = pd.DataFrame(linhas).round(3)
    C.to_csv("clima_por_local_periodo.csv", index=False)

    ok = D[D.empresa.isin(["Meta", "Microsoft"]) & D.retirada_agua_ml.notna() & D.eletricidade_mwh.notna()].copy()
    ok["periodo_clima"] = np.where(ok.empresa == "Microsoft", "FY25", ok.ano.astype(int).astype(str))
    ok = ok.merge(C, on=["localidade", "periodo_clima"], how="left")
    ok["retirada_l_por_kwh_total"] = ok.retirada_agua_ml / ok.eletricidade_mwh * 1000  # ML/MWh = 1000 L/kWh
    ok["baixa_confianca"] = (ok.eletricidade_mwh < 50000) | (ok.retirada_agua_ml <= 0)
    cols = ["empresa", "localidade", "pais", "ano", "periodo", "retirada_agua_ml", "eletricidade_mwh", "retirada_l_por_kwh_total",
            "baixa_confianca", "t_media_c", "umidade_rel_media", "tw_medio_c", "tw_p95_c", "tw_mes_mais_quente_c",
            "pct_horas_tw_acima_20", "dias_tmax_32"]
    P = ok[cols].round(3)
    P.to_csv("painel_agua_clima.csv", index=False)
    print("\nLinhas no painel:", len(P), "| sem clima:", int(P.tw_medio_c.isna().sum()))

    v = P[~P.baixa_confianca].dropna(subset=["tw_p95_c", "retirada_l_por_kwh_total"])
    print("Linhas usadas (alta confianca):", len(v))
    for var in ["t_media_c", "tw_medio_c", "tw_p95_c", "tw_mes_mais_quente_c", "umidade_rel_media"]:
        rho = v[[var, "retirada_l_por_kwh_total"]].rank().corr().iloc[0, 1]
        print(f"  correlacao de postos (Spearman) retirada/kWh x {var}: {rho:.2f}")
    ref = C[C.localidade.str.startswith("REF") & (C.periodo_clima == "2024")][["localidade", "tw_p95_c", "tw_mes_mais_quente_c"]]
    print("\nReferencias (2024):\n", ref.to_string(index=False))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7.5, 5))
        for emp, cor in [("Meta", "#2c3e50"), ("Microsoft", "#e67e22")]:
            g = v[v.empresa == emp]
            ax.scatter(g.tw_p95_c, g.retirada_l_por_kwh_total, s=22, c=cor, alpha=.75, label=emp)
        for _, r in ref.iterrows():
            ax.axvline(r.tw_p95_c, ls="--", lw=1, c="#c0392b" if "Dalles" in r.localidade else "#1a7f5a")
            ax.text(r.tw_p95_c, ax.get_ylim()[1] * 0.95, r.localidade.replace("REF ", ""), rotation=90, fontsize=8, va="top")
        ax.set_yscale("log")
        ax.set_xlabel("Bulbo umido, percentil 95 horario (C)")
        ax.set_ylabel("Retirada de agua por kWh de eletricidade total (L/kWh)")
        ax.legend()
        plt.tight_layout()
        plt.savefig("painel_agua_clima.png", dpi=140)
    except Exception as e:
        print("Grafico nao gerado:", e)


if __name__ == "__main__":
    main()
