# -*- coding: utf-8 -*-
"""Disponibilidade de agua na regiao dos data centers da Virginia (Prince William e Loudoun).
 1) Vazao diaria do Rio Potomac em Little Falls (USGS 01646500) -> resumo mensal
 2) Seca semanal do U.S. Drought Monitor por condado -> resumo mensal
Saidas: virginia_potomac_vazao_mensal.csv, virginia_seca_mensal_drought_monitor.csv
"""
import io, sys, requests, numpy as np, pandas as pd

INI, FIM = "2018-12-01", "2026-05-31"
REF_INI, REF_FIM = "1990-01-01", "2025-12-31"
USGS = "https://waterservices.usgs.gov/nwis/dv/"
USDM = "https://usdmdataservices.unl.edu/api/CountyStatistics/GetDroughtSeverityStatisticsByAreaPercent"
CONDADOS = {"51153": "Prince William", "51107": "Loudoun", "51059": "Fairfax"}


def vazao():
    p = {"format": "json", "sites": "01646500", "parameterCd": "00060", "startDT": REF_INI, "endDT": FIM}
    r = requests.get(USGS, params=p, timeout=300)
    print("USGS", r.status_code, len(r.text), "bytes")
    r.raise_for_status()
    ts = r.json()["value"]["timeSeries"][0]["values"][0]["value"]
    d = pd.DataFrame(ts)
    d["dia"] = pd.to_datetime(d.dateTime)
    d["q"] = pd.to_numeric(d.value, errors="coerce")
    d = d[d.q > -999].dropna(subset=["q"])
    d["mes"] = d.dia.dt.to_period("M")
    m = d.groupby("mes").agg(dias=("q", "size"), vazao_media_cfs=("q", "mean"),
                             vazao_min_diaria_cfs=("q", "min"), vazao_p10_diaria_cfs=("q", lambda s: s.quantile(0.10)))
    m = m[m.dias >= 25].copy()
    m["mes_num"] = m.index.month
    ref = m[(m.index >= pd.Period(REF_INI[:7])) & (m.index <= pd.Period(REF_FIM[:7]))]
    def pct(row):
        base = ref[ref.mes_num == row.mes_num].vazao_media_cfs
        return round((base < row.vazao_media_cfs).mean() * 100, 1)
    m["percentil_historico_do_mes"] = m.apply(pct, axis=1)
    out = m[(m.index >= pd.Period(INI[:7])) & (m.index <= pd.Period(FIM[:7]))].round(1)
    out.to_csv("virginia_potomac_vazao_mensal.csv")
    print(out.tail(), len(out), "meses")


def seca():
    partes = []
    for fips, nome in CONDADOS.items():
        p = {"aoi": fips, "startdate": "12/1/2018", "enddate": "5/31/2026", "statisticsType": 1}
        r = requests.get(USDM, params=p, headers={"Accept": "text/csv"}, timeout=300)
        print("USDM", nome, r.status_code, len(r.text), "bytes")
        r.raise_for_status()
        d = pd.read_csv(io.StringIO(r.text))
        d.columns = [c.strip() for c in d.columns]
        d["condado"] = nome
        partes.append(d)
    d = pd.concat(partes)
    col_data = [c for c in d.columns if c.lower() in ("mapdate", "validstart", "validend")][0]
    d["data"] = pd.to_datetime(d[col_data].astype(str).str[:10])
    d["mes"] = d.data.dt.to_period("M")
    for c in ["D0", "D1", "D2", "D3", "D4"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    m = d.groupby(["condado", "mes"]).agg(semanas=("data", "size"), pct_area_D0_ou_pior=("D0", "mean"),
                                          pct_area_D1_ou_pior=("D1", "mean"), pct_area_D2_ou_pior=("D2", "mean"),
                                          pct_area_D3_ou_pior_max=("D3", "max")).round(1).reset_index()
    m.to_csv("virginia_seca_mensal_drought_monitor.csv", index=False)
    print(m.tail(), len(m), "linhas")


if __name__ == "__main__":
    vazao()
    seca()
