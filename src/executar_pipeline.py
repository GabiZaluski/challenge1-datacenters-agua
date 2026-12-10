# -*- coding: utf-8 -*-
"""Roda o pipeline de validacao do Modelo 2 (v6) em sequencia e imprime um resumo.

Passos:
1. python src/train.py                -> gera reports/metricas_validacao_v6.csv (+ regime + artefatos)
2. python src/relatorio_validacao.py  -> gera reports/relatorio_validacao_v6.md
3. python src/gerar_graficos.py       -> gera graficos v6 em reports/figuras/
4. Imprime resumo dos experimentos gerais e por regime_site.

Rode a partir da raiz do repositorio:
  python src/executar_pipeline.py
"""
from __future__ import annotations

import os
import subprocess
import sys

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
CSV_GERAL = os.path.join(REP, "metricas_validacao_v6.csv")
CSV_REGIME = os.path.join(REP, "metricas_por_regime_v6.csv")
MD = os.path.join(REP, "relatorio_validacao_v6.md")


def rodar(arquivo: str) -> None:
    print(f"\n=== Rodando src/{arquivo} ===")
    resultado = subprocess.run(
        [sys.executable, os.path.join(BASE, "src", arquivo)],
        capture_output=True,
        text=True,
    )
    print(resultado.stdout)
    if resultado.returncode != 0:
        print(resultado.stderr)
        raise SystemExit(f"{arquivo} falhou com codigo {resultado.returncode}.")


def resumo() -> None:
    if not os.path.exists(CSV_GERAL) or not os.path.exists(CSV_REGIME):
        raise FileNotFoundError("CSVs da v6 nao encontrados apos rodar o train.py.")

    df = pd.read_csv(CSV_GERAL)
    df_reg = pd.read_csv(CSV_REGIME)
    if df.empty or df_reg.empty:
        raise ValueError("CSVs de metricas v6 estao vazios.")

    print("\n=== Resumo Executivo (Modelo 2 — v6) ===")
    print(f"Experimentos gerais: {df['experimento'].nunique()} ({len(df)} linhas de metrica)")
    print(f"Experimentos por regime: {df_reg['experimento'].nunique()} ({len(df_reg)} linhas de metrica)")

    print("\nMelhor modelo por experimento geral (menor MAE):")
    for exp, g in df.groupby("experimento", sort=False):
        melhor = g.loc[g["mae"].idxmin()]
        ganho = melhor["ganho_mae_vs_media_mes_pct"]
        ganho_txt = "baseline" if pd.isna(ganho) else f"{ganho:+.1f}%"
        print(f"- {exp}: {melhor['modelo']} (MAE {melhor['mae']:.4f}, ganho vs mes {ganho_txt})")

    print("\nMelhor modelo por regime_site (menor MAE):")
    for exp, g in df_reg.groupby("experimento", sort=False):
        melhor = g.loc[g["mae"].idxmin()]
        ganho = melhor["ganho_mae_vs_media_mes_pct"]
        ganho_txt = "baseline" if pd.isna(ganho) else f"{ganho:+.1f}%"
        print(f"- {exp}: {melhor['modelo']} (MAE {melhor['mae']:.4f}, ganho vs mes {ganho_txt})")

    if os.path.exists(MD):
        print(f"\nRelatorio Markdown v6 gerado: {MD}")
    else:
        print("\nAVISO: relatorio Markdown v6 nao foi gerado.")


def main() -> None:
    rodar("train.py")
    rodar("relatorio_validacao.py")
    rodar("gerar_graficos.py")
    resumo()


if __name__ == "__main__":
    main()
