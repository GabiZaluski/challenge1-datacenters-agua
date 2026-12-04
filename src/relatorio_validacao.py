# -*- coding: utf-8 -*-
"""Gera um relatorio em Markdown com os resultados do train.py v5.

Le reports/metricas_validacao_v5.csv (gerado pelo train.py) e escreve
reports/relatorio_validacao_v5.md com:
- Tabela de metricas por experimento e modelo
- Leitura automatica de ganho/perda vs baseline
- Avisos de limitacoes (entre climas, fator sazonal, autocorrelacao)

Rode a partir da raiz do repositorio:
  python src/relatorio_validacao.py
"""
import os
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(BASE, "reports")
CSV = os.path.join(REP, "metricas_validacao_v5.csv")
MD = os.path.join(REP, "relatorio_validacao_v5.md")

if not os.path.exists(CSV):
    raise FileNotFoundError(f"{CSV} nao encontrado. Rode primeiro: python src/train.py")

df = pd.read_csv(CSV)
if df.empty:
    raise ValueError(f"{CSV} esta vazio. Verifique se o train.py rodou sem erro.")

ordem = ["baseline_media_mes", "regressao_linear", "random_forest", "baseline_constante_1"]
df["ordem"] = df["modelo"].map({m: i for i, m in enumerate(ordem)}).fillna(9)
df = df.sort_values(["experimento", "ordem"]).drop(columns="ordem")


def ganho_txt(v):
    if pd.isna(v):
        return "—"
    return f"{v:+.1f}%"


def status(v):
    if pd.isna(v):
        return "baseline"
    return "melhor" if v > 0 else ("empate" if abs(v) < 1 else "pior")


linhas = []
for exp, g in df.groupby("experimento", sort=False):
    linhas.append(f"### {exp}\n")
    linhas.append("| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |\n|---|---:|---:|---:|---:|---:|---|\n")
    for _, r in g.iterrows():
        linhas.append(f"| {r['modelo']} | {r['mae']:.4f} | {r['rmse']:.4f} | "
                      f"{ganho_txt(r['ganho_mae_vs_media_mes_pct'])} | {int(r['n_treino'])} | "
                      f"{int(r['n_teste'])} | {status(r['ganho_mae_vs_media_mes_pct'])} |\n")
    linhas.append("\n")

texto = (
"# Relatório de validação — fator sazonal (v5)\n\n"
"Gerado automaticamente a partir de `reports/metricas_validacao_v5.csv`.\n\n"
"## Como ler\n\n"
"- **Ganho vs média do mês**: positivo = o modelo supera a média do mesmo mês no treino; "
"negativo = o modelo é pior que esse baseline.\n"
"- **MAE** e **RMSE** estão na escala do fator sazonal (1 = média anual da instalação).\n"
"- O fator sazonal é relativo a cada instalação; ele não diz nada sobre o nível absoluto de consumo.\n\n"
"## Resultados\n\n" + "".join(linhas) +
"## Limitações e leitura\n\n"
"- **Entre climas** (`dalles_para_virginia`, `virginia_para_dalles`): usam apenas temperatura média, "
"temperatura média ao quadrado e precipitação, porque `temperature_max` e `hot_days` têm definições "
"diferentes entre os dois conjuntos. As fontes de clima também diferem (Open-Meteo e NOAA).\n"
"- **Instalação nova** (`virginia_instalacao_nova*`, `dalles_campus_novo_feats_comuns`): usa GroupKFold, "
"ou seja, a instalação inteira fica fora do treino em cada fold. Isso responde à pergunta: o modelo "
"aprende a forma sazonal ou só memoriza a instalação?\n"
"- **Autocorrelação**: observações mensais da mesma instalação não são independentes. As métricas "
"devem ser lidas com essa cautela, principalmente nas validações temporais.\n"
"- **Fator sazonal**: o alvo é água do mês ÷ média anual da própria instalação. Ele remove o efeito "
"de tamanho, mas não captura diferenças de nível entre instalações.\n"
"- **WUE e resfriamento**: os valores de WUE do D4 são estimativas, não medições. O tipo de resfriamento "
"é uma premissa de cenário, não um dado observado.\n\n"
"## Próximos passos\n\n"
"1. Se o ganho for negativo em `dalles_para_virginia` e `virginia_para_dalles`, o modelo não transfere "
"bem entre climas e isso deve entrar como limitação no relatório final.\n"
"2. Se o ganho for positivo nas validações de instalação nova, o modelo aprende a forma sazonal, não só "
"a instalação.\n"
"3. Combinar os resultados com a Ficha Técnica: o fator sazonal entra como multiplicador do consumo "
"médio anual estimado pela fórmula física (WUE × MW × 24).\n"
)
with open(MD, "w", encoding="utf-8") as f:
    f.write(texto)
print(f"Relatorio gerado: {MD}")
print(f"Experimentos: {df['experimento'].nunique()}, linhas de metrica: {len(df)}")
