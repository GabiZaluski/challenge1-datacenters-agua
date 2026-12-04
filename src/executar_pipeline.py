# -*- coding: utf-8 -*-
"""Roda o pipeline de validacao em sequencia e imprime um resumo curto.

Passos:
1. python src/train.py                -> gera reports/metricas_validacao_v5.csv
2. python src/relatorio_validacao.py  -> gera reports/relatorio_validacao_v5.md
3. Le o CSV e imprime um resumo:
   - quantos experimentos rodaram
   - quantos tiveram ganho positivo (melhor que a media do mes)
   - qual o melhor modelo por experimento

Rode a partir da raiz do repositorio:
  python src/executar_pipeline.py
"""
import os
import subprocess
import sys

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
CSV = os.path.join(REP, "metricas_validacao_v5.csv")
MD = os.path.join(REP, "relatorio_validacao_v5.md")


def rodar(arquivo):
    print(f"\n=== Rodando {arquivo} ===")
    resultado = subprocess.run([sys.executable, os.path.join(BASE, "src", arquivo)],
                               capture_output=True, text=True)
    print(resultado.stdout)
    if resultado.returncode != 0:
        print(resultado.stderr)
        raise SystemExit(f"{arquivo} falhou com codigo {resultado.returncode}.")


def resumo():
    if not os.path.exists(CSV):
        raise FileNotFoundError(f"{CSV} nao encontrado apos rodar o train.py.")
    df = pd.read_csv(CSV)
    if df.empty:
        raise ValueError(f"{CSV} esta vazio.")

    modelos = df["modelo"].unique().tolist()
    ordem = [m for m in ("baseline_media_mes", "regressao_linear", "random_forest",
                         "baseline_constante_1") if m in modelos]
    df["ordem"] = df["modelo"].map({m: i for i, m in enumerate(ordem)}).fillna(9)
    df = df.sort_values(["experimento", "ordem"]).drop(columns="ordem")

    print("\n=== Resumo ===")
    print(f"Experimentos: {df['experimento'].nunique()}")
    print(f"Linhas de metrica: {len(df)}")

    ganhos = df["ganho_mae_vs_media_mes_pct"].dropna()
    positivos = int((ganhos > 0).sum())
    negativos = int((ganhos < 0).sum())
    print(f"Modelos com ganho positivo vs media do mes: {positivos}")
    print(f"Modelos com ganho negativo vs media do mes: {negativos}")

    print("\nMelhor modelo por experimento (menor MAE):")
    for exp, g in df.groupby("experimento", sort=False):
        melhor = g.loc[g["mae"].idxmin()]
        ganho = melhor["ganho_mae_vs_media_mes_pct"]
        ganho_txt = "baseline" if pd.isna(ganho) else f"{ganho:+.1f}%"
        print(f"- {exp}: {melhor['modelo']} (MAE {melhor['mae']:.4f}, ganho {ganho_txt})")

    if os.path.exists(MD):
        print(f"\nRelatorio Markdown gerado: {MD}")
    else:
        print("\nAVISO: relatorio Markdown nao foi gerado.")


def main():
    rodar("train.py")
    rodar("relatorio_validacao.py")
    resumo()


if __name__ == "__main__":
    main()
