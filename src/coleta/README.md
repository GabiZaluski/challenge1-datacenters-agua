# Scripts de coleta

Todos usam fontes publicas e **nao precisam de chave de API**. Rode cada script dentro de uma pasta de trabalho
(por exemplo, uma pasta `tmp/` fora do Git); as saidas sao gravadas na pasta onde voce esta.

| Script | O que faz | Saida |
|---|---|---|
| `baixar_iem.py` | Clima mensal de The Dalles (estacao DLS, IEM) | `dalles_clima_mensal_iem.csv` |
| `baixar_iem_ashburn.py` | Clima mensal de Loudoun/Ashburn (estacao IAD, dez/2018 a dez/2023) | `ashburn_iad_clima_mensal_iem.csv` |
| `baixar_iem_virginia.py` | Clima mensal de Manassas (HEF) e Dulles (IAD), dez/2022 a mai/2026 | `virginia_HEF_clima_mensal_iem.csv`, `virginia_IAD_clima_mensal_iem.csv` |
| `baixar_agua_virginia.py` | Vazao do Potomac (USGS) e seca por condado (U.S. Drought Monitor) | `virginia_potomac_vazao_mensal.csv`, `virginia_seca_mensal_drought_monitor.csv` |
| `painel_clima_sites.py` | Clima de 48 locais (Open-Meteo, ERA5) ligado a retirada de agua por kWh (Meta e Microsoft) | `clima_por_local_periodo.csv`, `painel_agua_clima.csv`, `painel_agua_clima.png` |

Como rodar (a partir da raiz do repositorio):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
mkdir -p tmp && cd tmp
python ../src/coleta/baixar_iem.py
```

O `painel_clima_sites.py` precisa da planilha `dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx`
na pasta de trabalho (copie de `data/raw/`).

Observacoes:
- Os scripts do IEM calculam o bulbo umido pela formula de Stull (2011), uma aproximacao.
- Os arquivos em `data/raw/clima_iem/` e `data/raw/virginia/` sao resultados de execucoes reais desses scripts.
- O processamento dos CSV do INMET (clima de Eldorado do Sul) ainda nao esta em script; o resultado mensal esta em
  `data/processed/dados_consolidados_data_centers_agua.xlsx`, aba `Eldorado_clima_mensal`.
