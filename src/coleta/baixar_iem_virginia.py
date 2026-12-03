"""Clima mensal da Virginia (estacoes HEF e IAD, IEM). Saidas: virginia_HEF_clima_mensal_iem.csv e virginia_IAD_clima_mensal_iem.csv"""
import io, requests, numpy as np, pandas as pd

URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
for est in ["HEF", "IAD"]:
    p = {"station": est, "data": ["tmpf", "dwpf", "relh"],
         "year1": 2022, "month1": 12, "day1": 1, "year2": 2026, "month2": 6, "day2": 1,
         "tz": "America/New_York", "format": "onlycomma", "missing": "empty", "trace": "empty"}
    r = requests.get(URL, params=p, timeout=300)
    print(est, r.status_code, r.text[:120].replace("\n", " "))
    d = pd.read_csv(io.StringIO(r.text), parse_dates=["valid"])
    for c in ["tmpf", "dwpf", "relh"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["t"] = (d.tmpf - 32) / 1.8
    d["td"] = (d.dwpf - 32) / 1.8
    d["hora"] = d.valid.dt.floor("h")
    h = d.groupby("hora")[["t", "td", "relh"]].mean()
    R, T = h.relh, h.t
    h["tw"] = (T*np.arctan(0.151977*np.sqrt(R+8.313659)) + np.arctan(T+R)
               - np.arctan(R-1.676331) + 0.00391838*R**1.5*np.arctan(0.023101*R) - 4.686035)
    h["dia"] = h.index.floor("D")
    dia = h.groupby("dia").agg(tmax=("t", "max"), tmin=("t", "min"), n=("t", "count"),
                               rh=("relh", "mean"), td=("td", "mean"), tw=("tw", "mean"), twmax=("tw", "max"))
    dia = dia[dia.n >= 18].copy()
    dia["mes"] = dia.index.to_period("M")
    dia["tmed"] = (dia.tmax + dia.tmin) / 2
    m = dia.groupby("mes").agg(dias_validos=("n", "size"), temp_media_c=("tmed", "mean"),
            temp_max_media_c=("tmax", "mean"), umidade_relativa_media=("rh", "mean"),
            ponto_orvalho_medio_c=("td", "mean"), bulbo_umido_medio_c=("tw", "mean"),
            bulbo_umido_max_diaria_media_c=("twmax", "mean")).round(2)
    m.to_csv(f"virginia_{est}_clima_mensal_iem.csv")
    print(est, len(m), "meses")
