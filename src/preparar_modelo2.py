# -*- coding: utf-8 -*-
"""Prepara a tabela de treino do Modelo 2 (consumo de agua de data centers ao longo do ano).

O que este script resolve (ver reports/data_profile_dc.md):
1. Junta Virginia (D4), The Dalles (campi do Google) e Loudoun (agregado) em UMA tabela longa,
   uma linha por local-mes, com os mesmos nomes de coluna e as mesmas unidades (m3/dia).
2. Padroniza o CLIMA: The Dalles e Loudoun passam a usar a mesma fonte e as mesmas definicoes
   da planilha D4 (Open-Meteo, ERA5). Antes, temperature_max e hot_days nao eram comparaveis
   entre os conjuntos (maximo absoluto do mes x media das maximas; limiar 30 C x 32,2 C).
   A agregacao e validada contra a propria D4 (ver validar_harmonizacao).
3. Calcula o alvo (fator_sazonal) com a mesma regra do train.py: agua por dia / media por dia do
   mesmo ano, so para local-ano com 12 meses validos.
4. Marca (nao apaga) linhas problematicas com flags auditaveis e define usar_treino.
5. Descreve o regime sazonal de cada local (plano, continuo_moderado, verao_liga_desliga).
6. NAO inclui WUE/PUE sinteticos (SiteFootprint): sao funcao do clima e ficam so como cenario.

Importante: os flags de exclusao usam so propriedades que NAO dependem do padrao sazonal
(zeros, ano incompleto, rampa, reforma, intervalo de leitura, mudanca de nivel entre anos).
O regime sazonal e uma DESCRICAO do local e nao filtra linhas.

Saidas:
  data/processed/panel_datacenters_sazonal.csv
  data/raw/clima_openmeteo/*.csv           (cache do clima diario, reprodutivel)
  reports/data_profile_dc.md

Rode a partir da raiz do repositorio:
  python src/preparar_modelo2.py            # usa o cache local quando existir
  python src/preparar_modelo2.py --refresh  # baixa o clima de novo
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROC = BASE / "data" / "processed"
REP = BASE / "reports"
CACHE_OM = RAW / "clima_openmeteo"

D4_PATH = RAW / "D4_enriquecido_clima_eficiencia_v2.xlsx"
DALLES_PATH = RAW / "dados_projeto_datacenters_agua_v3.xlsx"
LOUDOUN_PATH = PROC / "loudoun_ashburn_agua_clima_mensal.xlsx"

OM_URL = "https://archive-api.open-meteo.com/v1/archive"
OM_VARS = "temperature_2m_mean,temperature_2m_max,temperature_2m_min,precipitation_sum"
LIMIAR_DIA_QUENTE_C = 30.0     # mesma definicao de hot_days da D4

DALLES_LATLON = (45.60, -121.18)      # estacao de referencia do projeto (clima_por_local_periodo.csv)
LOUDOUN_LATLON = (39.04, -77.49)      # Ashburn (clima_por_local_periodo.csv)

MIN_MESES = 12                 # meses validos exigidos por local-ano para calcular o fator
MESES_RAMPA = 12               # descarta o 1o ano apos a abertura de um campus
SALTO_ANUAL_MAX = 1.00         # mudanca de nivel entre anos completos vizinhos acima de 100% (dobrou) = excluida
                               # (0,30 descartava 46% da Virginia: variacao anual de ~40% e normal nesses dados)
INTERVALO_OK = (27, 33)        # dias entre leituras considerados regulares
LIM_PLANO, LIM_LIGA_DESLIGA = 1.25, 6.0   # razao verao/inverno que separa os regimes

COLUNAS_CLIMA = ["temperature_mean", "temperature_max", "temperature_min", "precipitation_sum", "hot_days"]


# --------------------------------------------------------------------------- clima (Open-Meteo)
def baixar_clima_diario(nome: str, lat: float, lon: float, ini: str, fim: str, refresh: bool) -> pd.DataFrame:
    """Clima diario do Open-Meteo (ERA5) com cache local. timezone=auto, como na D4."""
    CACHE_OM.mkdir(parents=True, exist_ok=True)
    caminho = CACHE_OM / f"{nome}_diario.csv"
    if caminho.exists() and not refresh:
        return pd.read_csv(caminho)
    params = {"latitude": lat, "longitude": lon, "start_date": ini, "end_date": fim,
              "daily": OM_VARS, "timezone": "auto"}
    ultimo = None
    for tentativa in range(3):
        try:
            r = requests.get(OM_URL, params=params, timeout=120)
            r.raise_for_status()
            diario = pd.DataFrame(r.json()["daily"])
            diario.to_csv(caminho, index=False)
            return diario
        except Exception as exc:  # noqa: BLE001
            ultimo = exc
            time.sleep(2 * (tentativa + 1))
    raise RuntimeError(f"Falha ao baixar Open-Meteo ({nome}): {ultimo}")


def agregar_mensal(diario: pd.DataFrame) -> pd.DataFrame:
    """Mesmas definicoes da D4: media das medias, maximo das maximas, minimo das minimas,
    soma da chuva e dias com Tmax >= 30 C."""
    d = diario.copy()
    t = pd.to_datetime(d["time"])
    d["year"], d["month"] = t.dt.year, t.dt.month
    g = d.groupby(["year", "month"])
    m = g.agg(temperature_mean=("temperature_2m_mean", "mean"),
              temperature_max=("temperature_2m_max", "max"),
              temperature_min=("temperature_2m_min", "min"),
              precipitation_sum=("precipitation_sum", "sum"),
              dias_clima=("temperature_2m_mean", "count")).reset_index()
    m["hot_days"] = g["temperature_2m_max"].apply(lambda s: int((s >= LIMIAR_DIA_QUENTE_C).sum())).to_numpy()
    return m


def clima_mensal(nome: str, latlon: tuple[float, float], ini: str, fim: str, refresh: bool) -> pd.DataFrame:
    m = agregar_mensal(baixar_clima_diario(nome, latlon[0], latlon[1], ini, fim, refresh))
    m["dias_no_mes"] = pd.to_datetime(m["year"].astype(str) + "-" + m["month"].astype(str) + "-01").dt.days_in_month
    incompleto = m["dias_clima"] < m["dias_no_mes"]
    m.loc[incompleto, COLUNAS_CLIMA] = np.nan      # mes de clima incompleto nao vira feature
    return m.drop(columns=["dias_no_mes"])


def validar_harmonizacao(d4: pd.DataFrame, refresh: bool) -> pd.DataFrame:
    """Reproduz a D4 para um local conhecido: prova que a agregacao aqui e a mesma da planilha."""
    ref = d4[(d4["year"] == 2025) & (d4["month"].between(4, 8))]
    lat, lon = ref.groupby(["latitude", "longitude"]).size().idxmax()
    alvo = ref[(ref["latitude"] == lat) & (ref["longitude"] == lon)].drop_duplicates("month")
    mine = clima_mensal("validacao_d4", (lat, lon), "2025-04-01", "2025-08-31", refresh)
    j = alvo.merge(mine, on=["year", "month"], suffixes=("_d4", "_aqui"))
    linhas = []
    for c in COLUNAS_CLIMA:
        dif = (j[f"{c}_aqui"] - j[f"{c}_d4"]).abs()
        linhas.append({"variavel": c, "meses_comparados": len(j), "dif_max_abs": round(float(dif.max()), 3)})
    return pd.DataFrame(linhas)


# --------------------------------------------------------------------------- carga das 3 fontes
def carregar_virginia(d4: pd.DataFrame) -> pd.DataFrame:
    d = d4.copy()
    dias = pd.to_datetime(d["year"].astype(str) + "-" + d["month"].astype(str) + "-01").dt.days_in_month
    out = pd.DataFrame({
        "grupo": "virginia_pw", "site_id": d["datacenter_id"].astype(str), "unidade": "instalacao",
        "empresa": d["company"], "year": d["year"], "month": d["month"], "dias_no_mes": dias.to_numpy(),
        "agua_m3_dia": (d["water_m3"] / dias).to_numpy(),
        "flag_zero": ((d["zero_flag"] == 1) | (d["water_m3"] <= 0)).to_numpy(),
        "interval_days": d["interval_days"], "meses_desde_abertura": np.nan,
        "lat": d["latitude"], "lon": d["longitude"], "clima_fonte": "open-meteo (ERA5), planilha D4",
    })
    for c in COLUNAS_CLIMA:
        out[c] = d[c].to_numpy()
    out["flag_rampa"] = False
    out["flag_reforma"] = False
    return out


def carregar_dalles(refresh: bool) -> pd.DataFrame:
    d = pd.read_excel(DALLES_PATH, sheet_name="Dataset_v0")
    clima = clima_mensal("the_dalles", DALLES_LATLON, "2017-11-01", "2026-07-31", refresh)
    out = pd.DataFrame({
        "grupo": "the_dalles", "site_id": d["campus"].astype(str).str.lower(), "unidade": "campus",
        "empresa": "Google", "year": d["ano"], "month": d["mes_num"],
        "agua_m3_dia": d["agua_litros_dia"] / 1000.0,
        "interval_days": np.nan, "meses_desde_abertura": d["meses_desde_abertura"],
        "lat": DALLES_LATLON[0], "lon": DALLES_LATLON[1], "clima_fonte": "open-meteo (ERA5), mesmas definicoes da D4",
        "noaa_temp_media_c": d["temp_media_c"], "noaa_temp_max_media_c": d["temp_max_media_c"],
        "noaa_dias_max_32c": d["dias_max_32c"],
    })
    out["dias_no_mes"] = pd.to_datetime(out["year"].astype(str) + "-" + out["month"].astype(str) + "-01").dt.days_in_month
    out["flag_zero"] = ~(out["agua_m3_dia"] > 0)
    abertura = out["meses_desde_abertura"]
    out["flag_rampa"] = abertura.notna() & (abertura < MESES_RAMPA)
    # Reforma do campus original: o nivel cai ~63% em 2025 (1,63 -> 0,60 milhao de L/dia).
    out["flag_reforma"] = (out["site_id"] == "columbia_rd") & (out["year"] >= 2025)
    out = out.merge(clima, on=["year", "month"], how="left")
    return out.drop(columns=["dias_clima"])


def carregar_loudoun(refresh: bool) -> pd.DataFrame:
    d = pd.read_excel(LOUDOUN_PATH, sheet_name="Dados_mensais")
    clima = clima_mensal("loudoun", LOUDOUN_LATLON, "2019-01-01", "2023-12-31", refresh)
    out = pd.DataFrame({
        "grupo": "loudoun_agregado", "site_id": "loudoun_water", "unidade": "agregado_concessionaria",
        "empresa": "varias (Loudoun Water)", "year": d["ano"], "month": d["mes_num"],
        "interval_days": np.nan, "meses_desde_abertura": np.nan,
        "lat": LOUDOUN_LATLON[0], "lon": LOUDOUN_LATLON[1], "clima_fonte": "open-meteo (ERA5), mesmas definicoes da D4",
    })
    out["dias_no_mes"] = pd.to_datetime(out["year"].astype(str) + "-" + out["month"].astype(str) + "-01").dt.days_in_month
    out["agua_m3_dia"] = (d["agua_potavel_m3"] / out["dias_no_mes"]).to_numpy()
    out["flag_zero"] = ~(out["agua_m3_dia"] > 0)
    out["flag_rampa"] = False
    out["flag_reforma"] = False
    out = out.merge(clima, on=["year", "month"], how="left")
    return out.drop(columns=["dias_clima"])


# --------------------------------------------------------------------------- alvo, flags, regime
def adicionar_fator_e_flags(df: pd.DataFrame) -> pd.DataFrame:
    chave = ["grupo", "site_id", "year"]
    df = df.copy()
    assert not df.duplicated(["grupo", "site_id", "year", "month"]).any(), "local-mes duplicado"
    df["mes"] = df["year"].astype(int).astype(str) + "-" + df["month"].astype(int).astype(str).str.zfill(2)

    # Rampa e reforma contaminam a media do ano inteiro (o denominador do fator): o flag vale para o local-ano todo.
    for c in ("flag_rampa", "flag_reforma"):
        df[c] = df.groupby(chave)[c].transform("any")

    ok = ~df["flag_zero"]
    g = df[ok].groupby(chave)
    n = g["month"].nunique().rename("n_meses_ano")
    media = g["agua_m3_dia"].mean().rename("media_anual_m3_dia")
    df = df.merge(n, on=chave, how="left").merge(media, on=chave, how="left")
    df["n_meses_ano"] = df["n_meses_ano"].fillna(0).astype(int)
    df["flag_ano_incompleto"] = df["n_meses_ano"] < MIN_MESES
    completo = ok & ~df["flag_ano_incompleto"]
    df["fator_sazonal"] = np.where(completo, df["agua_m3_dia"] / df["media_anual_m3_dia"], np.nan)

    # Mudanca de nivel entre anos completos vizinhos (tendencia contamina o fator dentro do ano).
    anos = (df[completo].drop_duplicates(chave)[chave + ["media_anual_m3_dia"]]
            .sort_values(chave).reset_index(drop=True))
    prev = anos.groupby(["grupo", "site_id"])["media_anual_m3_dia"].shift(1)
    prox = anos.groupby(["grupo", "site_id"])["media_anual_m3_dia"].shift(-1)
    ano_prev = anos.groupby(["grupo", "site_id"])["year"].shift(1)
    ano_prox = anos.groupby(["grupo", "site_id"])["year"].shift(-1)
    sobe = (anos["media_anual_m3_dia"] / prev - 1).where(ano_prev == anos["year"] - 1)
    desce = (prox / anos["media_anual_m3_dia"] - 1).where(ano_prox == anos["year"] + 1)
    anos["salto_anual"] = pd.concat([sobe.abs(), desce.abs()], axis=1).max(axis=1)
    df = df.merge(anos[chave + ["salto_anual"]], on=chave, how="left")
    df["flag_mudanca_de_nivel"] = df["salto_anual"] > SALTO_ANUAL_MAX

    lo, hi = INTERVALO_OK
    df["flag_intervalo_irregular"] = df["interval_days"].notna() & ~df["interval_days"].between(lo, hi)

    df["classe_volume"] = pd.cut(df["media_anual_m3_dia"], [0, 2, 10, 50, np.inf],
                                 labels=["<2", "2-10", "10-50", ">50"]).astype("object")
    df["mes_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["mes_cos"] = np.cos(2 * np.pi * df["month"] / 12)
    df["temp_mean_sq"] = df["temperature_mean"] ** 2
    return df


def adicionar_regime(df: pd.DataFrame) -> pd.DataFrame:
    """Razao verao/inverno por local-ano completo e regime do local (mediana dos anos).
    Anos de rampa de abertura e de reforma ficam fora: refletem outra coisa que nao o padrao sazonal."""
    comp = df[df["fator_sazonal"].notna() & ~df["flag_rampa"] & ~df["flag_reforma"]]
    verao = comp[comp["month"].isin([6, 7, 8])].groupby(["grupo", "site_id", "year"])["agua_m3_dia"].mean()
    inverno = comp[comp["month"].isin([12, 1, 2])].groupby(["grupo", "site_id", "year"])["agua_m3_dia"].mean()
    razao = (verao / inverno.where(inverno > 0)).rename("razao_verao_inverno").reset_index()
    sw_site = razao.groupby(["grupo", "site_id"])["razao_verao_inverno"].median().rename("sw_site").reset_index()
    df = df.merge(razao, on=["grupo", "site_id", "year"], how="left").merge(sw_site, on=["grupo", "site_id"], how="left")

    def rotular(x: float) -> str | float:
        if pd.isna(x):
            return np.nan
        if x < LIM_PLANO:
            return "plano"
        return "verao_liga_desliga" if x > LIM_LIGA_DESLIGA else "continuo_moderado"

    df["regime_site"] = df["sw_site"].map(rotular)
    df["regime_local_ano"] = df["razao_verao_inverno"].map(rotular)
    return df


def definir_uso(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    flags = [("flag_zero", "zero_ou_sem_leitura"), ("flag_ano_incompleto", "ano_incompleto"),
             ("flag_rampa", "rampa_abertura"), ("flag_reforma", "reforma_campus"),
             ("flag_intervalo_irregular", "intervalo_leitura_irregular"),
             ("flag_mudanca_de_nivel", "mudanca_de_nivel_acima_de_100pct")]
    sem_clima = df[COLUNAS_CLIMA].isna().any(axis=1)
    df["flag_clima_faltante"] = sem_clima
    flags.append(("flag_clima_faltante", "clima_faltante"))
    motivos = pd.DataFrame({rot: np.where(df[col], rot, "") for col, rot in flags})
    df["motivo_exclusao"] = motivos.apply(lambda r: ";".join(x for x in r if x), axis=1)
    df["usar_treino"] = df["motivo_exclusao"] == ""
    df["papel_sugerido"] = np.select(
        [df["usar_treino"] & (df["grupo"] != "loudoun_agregado"), df["usar_treino"]],
        ["treino", "validacao_externa"], default="")
    return df


COLUNAS_FINAIS = [
    "grupo", "site_id", "unidade", "empresa", "year", "month", "mes", "dias_no_mes",
    "agua_m3_dia", "n_meses_ano", "media_anual_m3_dia", "fator_sazonal",
    "regime_site", "sw_site", "razao_verao_inverno", "classe_volume", "salto_anual",
    "temperature_mean", "temperature_max", "temperature_min", "precipitation_sum", "hot_days",
    "temp_mean_sq", "mes_sin", "mes_cos", "clima_fonte", "lat", "lon",
    "interval_days", "meses_desde_abertura",
    "noaa_temp_media_c", "noaa_temp_max_media_c", "noaa_dias_max_32c",
    "flag_zero", "flag_ano_incompleto", "flag_rampa", "flag_reforma", "flag_intervalo_irregular",
    "flag_mudanca_de_nivel", "flag_clima_faltante", "motivo_exclusao", "usar_treino", "papel_sugerido",
    "regime_local_ano",
]


# --------------------------------------------------------------------------- relatorio
def md_tabela(df: pd.DataFrame, index: bool = True) -> str:
    t = df.reset_index() if index else df
    cab = "| " + " | ".join(str(c) for c in t.columns) + " |"
    sep = "|" + "|".join("---" for _ in t.columns) + "|"
    linhas = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in t.to_numpy()]
    return "\n".join([cab, sep, *linhas])


def gerar_relatorio(df: pd.DataFrame, validacao: pd.DataFrame) -> str:
    elig = df[df["usar_treino"]]
    L: list[str] = ["# Relatorio de qualidade — tabela do Modelo 2 (data centers)", "",
                    "Gerado automaticamente por `src/preparar_modelo2.py`. Tabela: `data/processed/panel_datacenters_sazonal.csv`.",
                    "", "## 1. Resumo", ""]
    resumo = df.groupby("grupo").agg(locais=("site_id", "nunique"), linhas=("mes", "size"),
                                     linhas_usaveis=("usar_treino", "sum"))
    resumo["locais_com_linha_usavel"] = elig.groupby("grupo")["site_id"].nunique()
    resumo["local_anos_usaveis"] = elig.groupby("grupo").apply(lambda g: g.groupby(["site_id", "year"]).ngroups,
                                                               include_groups=False)
    resumo = resumo.fillna(0).astype(int)
    L += [md_tabela(resumo), "", f"**Total: {len(df)} linhas, {int(df['usar_treino'].sum())} usaveis** "
          f"({int((df['papel_sugerido'] == 'treino').sum())} para treino, "
          f"{int((df['papel_sugerido'] == 'validacao_externa').sum())} para validacao externa).", ""]

    L += ["## 2. Clima padronizado (Open-Meteo) e prova de que a agregacao e a mesma da D4", "",
          "The Dalles e Loudoun usavam NOAA/IEM, com `temperature_max` e `hot_days` definidos de outro jeito. "
          "Agora todos usam Open-Meteo com as definicoes da D4 (media das medias, maximo absoluto, soma da chuva, "
          "dias com Tmax >= 30 C). Teste: reproduzir a D4 para um local conhecido (abr-ago/2025):", "",
          md_tabela(validacao, index=False), "",
          "`dif_max_abs` proximo de zero = a agregacao coincide com a planilha.", ""]

    L += ["## 3. Linhas excluidas (marcadas, nao apagadas)", ""]
    flags = ["flag_zero", "flag_ano_incompleto", "flag_rampa", "flag_reforma", "flag_intervalo_irregular",
             "flag_mudanca_de_nivel", "flag_clima_faltante"]
    ex = df.groupby("grupo")[flags].sum().astype(int)
    ex.columns = [c.replace("flag_", "") for c in ex.columns]
    L += [md_tabela(ex), "", "Uma linha pode ter mais de um flag. `motivo_exclusao` lista todos. "
          "`ano_incompleto` = local-ano com menos de 12 meses validos (sem fator sazonal). "
          f"`mudanca_de_nivel` = media anual mais que dobra/cai ao dobro entre anos completos vizinhos. "
          "A variacao anual tipica e menor (tabela abaixo), entao cortes mais apertados descartam dado demais "
          "(teste feito na preparacao: um corte de 30% excluia 46% das linhas da Virginia).", ""]
    salto = df[df["fator_sazonal"].notna()].drop_duplicates(["grupo", "site_id", "year"]).groupby("grupo")["salto_anual"] \
        .describe(percentiles=[0.5, 0.9]).round(2)[["count", "50%", "90%", "max"]]
    salto["count"] = salto["count"].astype(int)
    L += ["Variacao anual da media de agua (|ano a ano|), por local-ano com fator:", "", md_tabela(salto), ""]

    L += ["## 4. Regime sazonal dos locais (descricao, nao filtro)", "",
          f"Razao verao/inverno = agua media jun-ago / dez-fev. `plano` < {LIM_PLANO}; "
          f"`continuo_moderado` entre {LIM_PLANO} e {LIM_LIGA_DESLIGA}; `verao_liga_desliga` > {LIM_LIGA_DESLIGA} "
          "(agua quase so no verao). Anos de rampa e de reforma nao entram no calculo.", ""]
    sites = df.drop_duplicates(["grupo", "site_id"]).dropna(subset=["regime_site"])
    reg = sites.groupby(["grupo", "regime_site"]).agg(locais=("site_id", "size"),
                                                     razao_mediana=("sw_site", lambda s: round(s.median(), 2)))
    L += [md_tabela(reg), "", "Linhas usaveis por regime:", ""]
    por_linha = elig.groupby(["grupo", "regime_site"]).size().rename("linhas_usaveis")
    L += [md_tabela(por_linha.to_frame()), ""]
    anos_reg = df.dropna(subset=["regime_local_ano"]).drop_duplicates(["grupo", "site_id", "year"])
    multi = anos_reg.groupby(["grupo", "site_id"]).filter(lambda g: len(g) >= 2)
    estavel = multi.groupby(["grupo", "site_id"])["regime_local_ano"].nunique().eq(1)
    L += [f"**Estabilidade:** dos {len(estavel)} locais com 2 ou mais anos completos, "
          f"{int(estavel.sum())} ({100 * estavel.mean():.0f}%) mantem o mesmo regime em todos os anos.", ""]

    L += ["## 5. Quanto o clima explica o fator sazonal (linhas usaveis, correlacao de Pearson)", ""]
    vars_corr = ["temperature_mean", "temperature_max", "hot_days", "precipitation_sum"]
    corr = (elig.groupby(["grupo", "regime_site"])
            .apply(lambda g: pd.Series({c: round(g["fator_sazonal"].corr(g[c]), 2) for c in vars_corr}
                                       | {"linhas": len(g)}), include_groups=False))
    corr["linhas"] = corr["linhas"].astype(int)
    vir = elig[elig["grupo"] == "virginia_pw"]
    pooled = {c: round(vir["fator_sazonal"].corr(vir[c]), 2) for c in vars_corr}
    L += [md_tabela(corr), "",
          f"Virginia com os 3 regimes misturados ({len(vir)} linhas): "
          + ", ".join(f"{k} = {v}" for k, v in pooled.items()) + ".", ""]

    L += ["## 6. Nulos nas linhas usaveis", ""]
    cols = ["fator_sazonal"] + COLUNAS_CLIMA + ["mes_sin", "mes_cos", "temp_mean_sq"]
    nulos = pd.DataFrame({"coluna": cols, "nulos": [int(elig[c].isna().sum()) for c in cols]})
    L += [md_tabela(nulos, index=False)
          , "", "Esperado: 0 em todas as colunas (linhas com clima faltante ja foram excluidas).", ""]

    cr = df[(df["site_id"] == "columbia_rd") & (df["year"] == 2025) & (~df["flag_ano_incompleto"])]
    L += ["## 7. Achados que a equipe precisa conhecer", ""]
    bimodal = sites[sites["grupo"] == "virginia_pw"]["regime_site"].value_counts()
    mix = ", ".join(f"{k} = {v}" for k, v in pooled.items())
    L += [f"- **A Virginia nao e uma populacao homogenea.** Entre os locais da Virginia: "
          + ", ".join(f"{v} `{k}`" for k, v in bimodal.items())
          + ". Em `verao_liga_desliga` a agua no inverno e quase zero (razao mediana "
          f"{sites[sites['regime_site'] == 'verao_liga_desliga']['sw_site'].median():.0f}x), o oposto do consumo continuo de "
          f"The Dalles (razao ~{sites[sites['grupo'] == 'the_dalles']['sw_site'].median():.1f}x). "
          "Com os dados atuais nao da para saber se isso e resfriamento hibrido ou irrigacao: nao ha tecnologia nem MW por instalacao.",
          f"- **O clima explica muito em um regime e quase nada em outro.** Correlacao do fator com `hot_days`: "
          + ", ".join(f"{r} = {g['fator_sazonal'].corr(g['hot_days']):.2f}" for r, g in vir.groupby("regime_site"))
          + f". Com os 3 regimes juntos ({mix}) o modelo precisa dar uma resposta unica para locais que reagem de formas muito diferentes "
          "(nos `plano` o clima nao explica nada).",
          f"- **Reforma de Columbia Rd (The Dalles):** o consumo cai ~63% em 2025. Havia uma regra no `train.py` para excluir esse "
          f"periodo, mas a chave usada (`columbiard`) nao coincide com o nome do campus (`columbia_rd`), entao nenhuma linha era "
          f"excluida ({len(cr)} linhas de 2025 entravam no treino). Nesta tabela elas estao marcadas em `flag_reforma`.",
          "- **WUE/PUE do SiteFootprint ficaram de fora.** Sao funcao exclusiva do clima (mesmo valor para todas as instalacoes no "
          "mesmo local-mes); usar como variavel preditora e circular. O `train.py` atual ainda usa `wue_evaporative` em `FEATS_COMPLETO`.",
          "- **Fator sazonal usa a media do proprio ano** (inclui meses posteriores ao mes previsto) e, em locais que crescem, "
          "a tendencia se mistura com a sazonalidade (ver `salto_anual`). Serve para descrever a forma sazonal; nao e previsao para frente.", ""]
    L += ["## 8. Contrato para o treino", "",
          "- Alvo: `fator_sazonal`. Filtro: `usar_treino == True`.",
          "- `papel_sugerido == 'treino'` (Virginia + The Dalles) e `'validacao_externa'` (Loudoun, agregado de varias instalacoes).",
          "- Validar sempre por **local inteiro fora do treino** (GroupKFold por `site_id`) e por ano; as linhas do mesmo local nao sao independentes.",
          "- Variaveis comparaveis entre todos os grupos: `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`.",
          "- `regime_site` descreve o comportamento sazonal do local. **Hipotese (nao verificada):** reflete resfriamento hibrido/evaporativo "
          "versus uso sem relacao com clima; so da para confirmar com tecnologia e MW por instalacao. Pode ser usado para treinar/avaliar por regime.", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="Prepara a tabela do Modelo 2.")
    ap.add_argument("--refresh", action="store_true", help="baixa o clima do Open-Meteo de novo")
    args = ap.parse_args()

    d4 = pd.read_excel(D4_PATH, sheet_name="Dataset mensal")
    print(f"D4: {len(d4)} linhas | The Dalles: {DALLES_PATH.name} | Loudoun: {LOUDOUN_PATH.name}")
    validacao = validar_harmonizacao(d4, args.refresh)
    assert validacao["dif_max_abs"].max() < 0.15, f"Agregacao Open-Meteo diverge da D4:\n{validacao}"

    df = pd.concat([carregar_virginia(d4), carregar_dalles(args.refresh), carregar_loudoun(args.refresh)],
                   ignore_index=True)
    df = adicionar_fator_e_flags(df)
    df = adicionar_regime(df)
    df = definir_uso(df)
    for c in COLUNAS_FINAIS:
        if c not in df.columns:
            df[c] = np.nan
    df = df[COLUNAS_FINAIS].sort_values(["grupo", "site_id", "year", "month"]).reset_index(drop=True)

    PROC.mkdir(parents=True, exist_ok=True)
    REP.mkdir(parents=True, exist_ok=True)
    df.round(6).to_csv(PROC / "panel_datacenters_sazonal.csv", index=False)
    (REP / "data_profile_dc.md").write_text(gerar_relatorio(df, validacao), encoding="utf-8")

    por_grupo = df.groupby("grupo").agg(linhas=("mes", "size"), usaveis=("usar_treino", "sum"))
    print(por_grupo.to_string())
    print(f"Total: {len(df)} linhas, {int(df['usar_treino'].sum())} usaveis")


if __name__ == "__main__":
    main()
