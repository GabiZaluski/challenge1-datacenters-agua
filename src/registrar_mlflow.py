# -*- coding: utf-8 -*-
"""Exporta o registro versionado de experimentos (reports/) para o MLflow local (opcional).

O pipeline principal do projeto versiona todas as metricas, parametros e artefatos
em Git (CSV, JSON, Markdown e .joblib) para reproducao 100% offline e leve.
Este script permite importar todos os experimentos auditados (Modelo 1 + Modelo 2 v6)
para uma instancia local do MLflow quando desejado:

    pip install mlflow
    python src/registrar_mlflow.py
    mlflow ui
"""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"


def main() -> None:
    try:
        import mlflow
    except ImportError as exc:
        raise SystemExit(
            "MLflow nao instalado. Para usar este exportador opcional, rode:\n"
            "  pip install mlflow\n"
            "  python src/registrar_mlflow.py"
        ) from exc

    mlflow.set_tracking_uri(f"file://{(BASE / 'mlruns').resolve()}")

    # 1. Modelo 1 — Demanda Urbana
    mlflow.set_experiment("challenge1_modelo1_demanda_urbana")
    m1_df = pd.read_csv(REPORTS / "modelo1_metricas.csv")
    with open(REPORTS / "modelo1_resumo.json", encoding="utf-8") as f:
        m1_resumo = json.load(f)

    for (validacao, recorte, modelo), grp in m1_df.groupby(["validacao", "recorte", "modelo"]):
        row = grp.iloc[0]
        with mlflow.start_run(run_name=f"{modelo}__{validacao}__{recorte}"):
            mlflow.log_params({
                "bloco": "A_demanda_urbana",
                "modelo": str(modelo),
                "validacao": str(validacao),
                "recorte": str(recorte),
                "alpha_ridge": m1_resumo.get("alpha_ridge", "n/a"),
                "smearing_duan": m1_resumo.get("smearing_duan", "n/a"),
            })
            for col in ("mae_m3_dia", "mape_pct", "r2_m3_dia", "vies_pct"):
                if col in row and pd.notna(row[col]):
                    mlflow.log_metric(col, float(row[col]))

    # 2. Modelo 2 v6 — Fator Sazonal
    mlflow.set_experiment("challenge1_modelo2_fator_sazonal_v6")
    m2_df = pd.read_csv(REPORTS / "metricas_validacao_v6.csv")
    for _, row in m2_df.iterrows():
        run_name = f"{row['modelo']}__{row['experimento']}"
        with mlflow.start_run(run_name=run_name):
            mlflow.log_params({
                "bloco": "B_fator_sazonal_v6",
                "experimento": str(row["experimento"]),
                "modelo": str(row["modelo"]),
                "n_treino": int(row["n_treino"]) if pd.notna(row.get("n_treino")) else 0,
                "n_teste": int(row["n_teste"]) if pd.notna(row.get("n_teste")) else 0,
            })
            for col in ("mae", "rmse"):
                if col in row and pd.notna(row[col]):
                    mlflow.log_metric(col, float(row[col]))

    print("Experimentos importados para mlruns/ com sucesso! Execute `mlflow ui` para visualizar.")


if __name__ == "__main__":
    main()
