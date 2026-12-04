# -*- coding: utf-8 -*-
"""Treino e validacao do fator sazonal do consumo de agua de data centers (v5).

O que muda em relacao a v4:
- Fator sazonal calculado sobre agua POR DIA (remove o efeito de 28 a 31 dias no mes) e
  somente para instalacao-ano com 12 meses completos (evita media anual enviesada).
- Validacoes que respondem a pergunta do projeto (o modelo vale fora do local de treino?):
    1. virginia_temporal                    treino <= 2024, teste = 2025 (mesmas instalacoes)
    2. virginia_instalacao_nova             instalacoes inteiras fora do treino (GroupKFold)
    3. virginia_instalacao_nova_feats_comuns   idem, so com as variaveis comuns aos dois locais
    4. dalles_campus_novo_feats_comuns      um campus de The Dalles fora do treino
    5. dalles_para_virginia                 treina no clima seco, testa no clima umido
    6. virginia_para_dalles                 treina no clima umido, testa no clima seco
- Duas linhas de base: media do mesmo mes no treino e constante 1 (sem sazonalidade).
- Metricas: MAE, RMSE e ganho percentual do MAE sobre a media do mes.

Cuidados de leitura (ver tambem o README):
- Nas validacoes entre climas so entram variaveis com a mesma definicao nos dois conjuntos
  (temperatura media e precipitacao). temperature_max e hot_days NAO sao comparaveis: no D4 sao
  maximo absoluto do mes e dias acima de 30 C; em The Dalles, media das maximas diarias e dias
  acima de 32,2 C. As fontes de clima tambem diferem (Open-Meteo e NOAA).
- O fator sazonal e relativo a cada instalacao; ele nao diz nada sobre o nivel de consumo.
- Observacoes mensais da mesma instalacao nao sao independentes.

Rode a partir da raiz do repositorio:
  python src/train.py
"""
import glob
import os
import re
import unicodedata

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
PROC = os.path.join(BASE, "data", "processed")
REP = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)

TARGET = "fator_sazonal"
MIN_MESES = 12                 # meses distintos exigidos por instalacao-ano
ANO_TESTE_VIRGINIA = 2025      # ano de teste do split temporal
MESES_RAMPA = 12               # descarta os primeiros meses apos a abertura de um campus
EXCLUIR_SITE_ANO = {("columbiard", 2025), ("columbiard", 2026)}  # reforma do campus original
RF_ARVORES = 200
SEMENTE = 42

FEATS_COMPLETO = ["temperature_mean", "temperature_max", "precipitation_sum",
                  "hot_days", "mes_sin", "mes_cos", "wue_evaporative"]
FEATS_COMUM = ["temperature_mean", "temp_mean_sq", "precipitation_sum"]


def norm(nome):
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def achar_arquivo(padrao):
    for pasta in (RAW, PROC):
        achados = sorted(glob.glob(os.path.join(pasta, padrao)))
        if achados:
            return achados[0]
    return None


def renomear(df, mapa, origem, opcionais=()):
    por_norm = {norm(c): c for c in df.columns}
    ren = {}
    for canon, chave in mapa.items():
        if chave in por_norm:
            ren[por_norm[chave]] = canon
        elif canon not in opcionais:
            raise KeyError(f"{origem}: coluna '{chave}' nao encontrada. "
                           f"Colunas disponiveis: {list(df.columns)}")
    return df.rename(columns=ren)


def adicionar_features(df):
    df = df.copy()
    df["mes_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["mes_cos"] = np.cos(2 * np.pi * df["month"] / 12)
    df["temp_mean_sq"] = df["temperature_mean"] ** 2
    return df


def calcular_fator_sazonal(df):
    df = df.drop_duplicates(subset=["site", "year", "month"]).copy()
    grupo = df.groupby(["site", "year"])
    df["n_meses"] = grupo["month"].transform("nunique")
    df["media_anual_dia"] = grupo["agua_dia"].transform("mean")
    df = df[df["n_meses"] >= MIN_MESES].copy()
    df[TARGET] = df["agua_dia"] / df["media_anual_dia"]
    return adicionar_features(df)


def carregar_virginia():
    caminho = achar_arquivo("D4_enriquecido*.xlsx")
    if caminho is None:
        raise FileNotFoundError("D4_enriquecido_clima_eficiencia_v2.xlsx nao encontrado em data/raw.")
    bruto = pd.read_excel(caminho, sheet_name="Dataset mensal")
    mapa = {"site": "datacenterid", "year": "year", "month": "month", "zero_flag": "zeroflag",
            "water_m3": "waterm3", "temperature_mean": "temperaturemean",
            "temperature_max": "temperaturemax", "precipitation_sum": "precipitationsum",
            "hot_days": "hotdays", "wue_evaporative": "wueevaporative",
            "wue_dry": "wuedry", "wue_dtc_dry": "wuedtcdry"}
    df = renomear(bruto, mapa, "D4", opcionais=("wue_dry", "wue_dtc_dry"))
    df = df[(df["zero_flag"] == 0) & (df["water_m3"] > 0)].copy()
    primeiro_dia = pd.to_datetime(df["year"].astype(int).astype(str) + "-"
                                  + df["month"].astype(int).astype(str) + "-01")
    df["agua_dia"] = df["water_m3"] / primeiro_dia.dt.days_in_month.to_numpy()
    df["site"] = df["site"].astype(str)
    return bruto.shape[0], calcular_fator_sazonal(df)


def carregar_dalles():
    caminho = achar_arquivo("dados_projeto_datacenters_agua_v3*.xlsx")
    if caminho is None:
        print("AVISO: dados_projeto_datacenters_agua_v3.xlsx nao encontrado; "
              "validacoes com The Dalles serao puladas.")
        return None
    xls = pd.ExcelFile(caminho)
    aba = next((s for s in xls.sheet_names if norm(s) == "datasetv0"), None)
    if aba is None:
        print("AVISO: aba Dataset_v0 nao encontrada; validacoes com The Dalles puladas.")
        return None
    bruto = pd.read_excel(xls, sheet_name=aba)
    mapa = {"site": "campus", "year": "ano", "month": "mesnum", "agua_dia": "agualitrosdia",
            "temperature_mean": "tempmediac", "temperature_max": "tempmaxmediac",
            "hot_days": "diasmax32c", "precipitation_sum": "precipitacaomm",
            "meses_abertura": "mesesdesdeabertura"}
    df = renomear(bruto, mapa, "Dataset_v0", opcionais=("meses_abertura",))
    df["site"] = df["site"].astype(str).str.lower()
    df = df[df["agua_dia"] > 0].copy()
    if "meses_abertura" in df.columns:
        meses = pd.to_numeric(df["meses_abertura"], errors="coerce")
        tem_abertura = meses.groupby(df["site"]).transform(lambda s: s.notna().any())
        df = df[(~tem_abertura) | (meses >= MESES_RAMPA)].copy()
    excluir = [(s, int(a)) in EXCLUIR_SITE_ANO for s, a in zip(df["site"], df["year"])]
    df = df[~np.array(excluir)].copy()
    return bruto.shape[0], calcular_fator_sazonal(df)


def ajustar_e_prever(treino, teste, feats):
    y_tr = treino[TARGET]
    media_mes = treino.groupby("month")[TARGET].mean()
    preds = {
        "baseline_media_mes": teste["month"].map(media_mes).fillna(y_tr.mean()).to_numpy(),
        "baseline_constante_1": np.ones(len(teste)),
    }
    lr = LinearRegression().fit(treino[feats], y_tr)
    preds["regressao_linear"] = lr.predict(teste[feats])
    rf = RandomForestRegressor(n_estimators=RF_ARVORES, random_state=SEMENTE, n_jobs=-1)
    rf.fit(treino[feats], y_tr)
    preds["random_forest"] = rf.predict(teste[feats])
    return preds, rf


def resumir(experimento, y_real, preds, n_treino, feats):
    y_real = np.asarray(y_real)
    mae_base = float(np.mean(np.abs(y_real - preds["baseline_media_mes"])))
    linhas = []
    for modelo, y_prev in preds.items():
        mae = float(np.mean(np.abs(y_real - y_prev)))
        rmse = float(np.sqrt(np.mean((y_real - y_prev) ** 2)))
        ganho = np.nan if modelo == "baseline_media_mes" else 100 * (mae_base - mae) / mae_base
        linhas.append({"experimento": experimento, "modelo": modelo, "mae": mae, "rmse": rmse,
                       "ganho_mae_vs_media_mes_pct": ganho, "n_treino": n_treino,
                       "n_teste": len(y_real), "variaveis": "+".join(feats)})
    return linhas


def avaliar_split(experimento, treino, teste, feats):
    treino = treino.dropna(subset=feats + [TARGET])
    teste = teste.dropna(subset=feats + [TARGET])
    if len(treino) < 20 or len(teste) < 20:
        print(f"AVISO: {experimento} pulado (treino={len(treino)}, teste={len(teste)}).")
        return [], None
    preds, rf = ajustar_e_prever(treino, teste, feats)
    return resumir(experimento, teste[TARGET], preds, len(treino), feats), rf


def avaliar_grupos(experimento, df, feats, n_splits):
    df = df.dropna(subset=feats + [TARGET]).reset_index(drop=True)
    n_grupos = df["site"].nunique()
    if n_grupos < 2 or len(df) < 40:
        print(f"AVISO: {experimento} pulado (grupos={n_grupos}, linhas={len(df)}).")
        return []
    gkf = GroupKFold(n_splits=min(n_splits, n_grupos))
    y_all, preds_all = [], {}
    for idx_tr, idx_te in gkf.split(df, groups=df["site"]):
        preds, _ = ajustar_e_prever(df.iloc[idx_tr], df.iloc[idx_te], feats)
        y_all.append(df.iloc[idx_te][TARGET].to_numpy())
        for nome, valores in preds.items():
            preds_all.setdefault(nome, []).append(valores)
    preds_all = {k: np.concatenate(v) for k, v in preds_all.items()}
    return resumir(experimento, np.concatenate(y_all), preds_all, len(df), feats)


def main():
    n_bruto_v, vir = carregar_virginia()
    print(f"Virginia (D4): {n_bruto_v} linhas brutas -> {len(vir)} linhas em instalacao-ano completo "
          f"({vir['site'].nunique()} instalacoes, anos {sorted(vir['year'].unique().tolist())})")
    dal = carregar_dalles()
    if dal is not None:
        n_bruto_d, dal = dal
        print(f"The Dalles (Dataset_v0): {n_bruto_d} linhas brutas -> {len(dal)} linhas completas "
              f"({dal['site'].nunique()} campi: {sorted(dal['site'].unique().tolist())})")

    linhas = []
    treino_v = vir[vir["year"] < ANO_TESTE_VIRGINIA]
    teste_v = vir[vir["year"] == ANO_TESTE_VIRGINIA]
    res, rf_temporal = avaliar_split("virginia_temporal", treino_v, teste_v, FEATS_COMPLETO)
    linhas += res
    linhas += avaliar_grupos("virginia_instalacao_nova", vir, FEATS_COMPLETO, n_splits=10)
    linhas += avaliar_grupos("virginia_instalacao_nova_feats_comuns", vir, FEATS_COMUM, n_splits=10)

    if dal is not None:
        linhas += avaliar_grupos("dalles_campus_novo_feats_comuns", dal, FEATS_COMUM,
                                 n_splits=dal["site"].nunique())
        res, _ = avaliar_split("dalles_para_virginia", dal, vir, FEATS_COMUM)
        linhas += res
        res, _ = avaliar_split("virginia_para_dalles", vir, dal, FEATS_COMUM)
        linhas += res

    metricas = pd.DataFrame(linhas).round(4)
    metricas.to_csv(os.path.join(REP, "metricas_validacao_v5.csv"), index=False)

    if rf_temporal is not None:
        imp = pd.DataFrame({"variavel": FEATS_COMPLETO,
                            "importancia": rf_temporal.feature_importances_})
        imp = imp.sort_values("importancia", ascending=False).round(4)
        imp.to_csv(os.path.join(REP, "importancia_variaveis_v5.csv"), index=False)
        print("\nImportancia das variaveis (Random Forest, virginia_temporal):")
        print(imp.to_string(index=False))

    colunas_wue = [c for c in ("wue_evaporative", "wue_dry", "wue_dtc_dry") if c in vir.columns]
    cenarios = vir.groupby("month")[colunas_wue].mean().round(4)
    cenarios.to_csv(os.path.join(REP, "cenarios_resfriamento_v5.csv"))

    mostrar = metricas[["experimento", "modelo", "mae", "rmse", "ganho_mae_vs_media_mes_pct",
                        "n_treino", "n_teste"]]
    print("\nMetricas por experimento:")
    print(mostrar.to_string(index=False))
    print("\nLeitura: ganho positivo = melhor que a media do mesmo mes; negativo = pior.")
    print("Arquivos salvos em reports/: metricas_validacao_v5.csv, "
          "importancia_variaveis_v5.csv, cenarios_resfriamento_v5.csv")


if __name__ == "__main__":
    main()
