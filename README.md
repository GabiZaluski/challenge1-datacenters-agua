# Data Centers e Água — Challenge 1 (Residência em IA · Instituto Eldorado)

> **Pergunta essencial:** *"Qual a capacidade de uma cidade de suportar um ou mais data centers sem comprometer o próprio abastecimento de água?"*  
> **Analogia central:** a cidade é o computador e o data center é o jogo — o produto final é a **Ficha Técnica da Cidade** (quantos MW de data center cabem para cada eficiência hídrica `WUE`, mês a mês, destacando os meses críticos).

**Equipe:** Alan, Ana, Antonio, Charles, Gabriel e Marla · **Entrega:** 18/12/2026

---

## O que já está pronto neste repositório (Etapa 1 — ETL e Refinamento)

Para treinar um modelo de ML tradicional robusto (meta ≥ 1.000 linhas reais, sem vazamento nem pseudorreplicação), construímos um pipeline reprodutível (`src/etl.py`) que integra **3 fontes públicas oficiais**:

1. **Água municipal mensal (1995–2025) — OWRD (Oregon Water Resources Department):** coleta e auditoria de **8 cidades limpas do Oregon** (sem data centers de hiperescala, sem esgoto misturado e com sazonalidade verão > inverno verificada) + **The Dalles** (planilha auditada `v4`, separada para validação externa e análise "antes e depois" do Google).
2. **Clima mensal — NOAA NCEI GSOM:** temperatura média, máxima e mínima (`°C`), precipitação (`mm`) e dias quentes acima de 32,2 °C (`DX90`), usando estação reserva **apenas da mesma bacia climática** (registrada por linha).
3. **População oficial (1994–2025) — US Census Bureau (PEP):** unificação de 4 arquivos históricos oficiais filtrados por municípios incorporados (`SUMLEV=162`), interpolados mensalmente para evitar degraus anuais artificiais.

### Resumo do Dataset Consolidado

| Métrica | Valor | Observação |
|---|---:|---|
| **Linhas limpas para treino (`linha_limpa_treino = True`)** | **2.456** | 8 cidades limpas do Oregon, **0% de nulos** em água, clima e população |
| **Linhas de validação externa (`The Dalles`, WY 1997–2025)** | **348** | Mantidas separadas (`linha_limpa_treino = False`): 111 pré-Google, 142 sem hidrômetro (`NaN`), 83 `OWRD − Google` e 12 `WY 2025 VERIFICAR` |
| **Linhas barradas para auditoria** | **520** | Erros reais de unidade do portal (ex.: Dallas WY 2004/2006), anos zerados, mudança de estação e lacunas climáticas — salvas em CSV próprio |
| **Benchmarks de WUE** | **35** | Extraídos da aba `WUE` da planilha das 3 empresas (sem imputação) para uso na fórmula do data center |

### Cidades Limpas de Controle (Grupo sem Data Center)

| Cidade | Região Climática | Meses Limpos | População | Demanda Média (m³/dia) | Mediana (L/hab/dia) | Verão / Inverno |
|---|---|---:|---|---:|---:|---:|
| **Hood River** | Columbia Gorge | 268 | 5.276–8.385 | 4.860,3 | 614,8 | 2,43× |
| **Grants Pass** | Southern OR (Rogue Valley) | 360 | 21.305–39.411 | 21.886,8 | 539,5 | 3,08× |
| **Roseburg** | Southern OR (Umpqua Valley) | 358 | 19.505–23.826 | 18.522,9 | 718,1 | 2,16× |
| **Ashland** | Southern OR (Rogue Valley) | 276 | 17.958–21.542 | 12.028,1 | 477,2 | 2,81× |
| **Dallas** | Mid-Willamette Valley | 276 | 10.857–17.902 | 9.445,9 | 516,0 | 2,29× |
| **Cottage Grove** | South Willamette Valley | 204 | 9.545–10.887 | 5.175,7 | 404,6 | 2,41× |
| **Baker City** | Eastern OR (Semi-Arid) | 347 | 9.664–10.241 | 9.319,7 | 755,6 | 3,66× |
| **Burns** | Eastern OR (High Desert) | 367 | 2.689–3.056 | 4.243,8 | 1.116,9 | 3,32× |

---

## Estrutura do Repositório

```text
challenge1-datacenters-agua/
├── src/
│   └── etl.py                                        # Pipeline reprodutível (OWRD + NOAA + US Census + v4 + WUE)
├── data/
│   ├── raw/                                          # Dados brutos originais intactos (sem limpeza)
│   │   ├── dados_projeto_datacenters_agua_v4_correcoes.xlsx
│   │   ├── dados_projeto_datacenters_agua_v3.xlsx
│   │   ├── dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx
│   │   ├── cache_owrd/                               # 13 relatórios brutos OWRD (.json) com unidades originais
│   │   ├── owrd_bruto_todas_cidades.csv              # Mesmos 13 relatórios OWRD brutos em tabela plana (fácil de ler no GitHub/Excel)
│   │   ├── cache_noaa/                               # CSV bruto da API NOAA GSOM (1994–2025)
│   │   └── cache_census/                             # 4 arquivos oficiais do US Census PEP (1994–2025)
│   └── processed/                                    # Saídas limpas e auditadas prontas para ML
│       ├── panel_cidades.csv                         # Painel consolidado (2.804 linhas)
│       ├── panel_cidades_auditoria_excluidas.csv     # Log dos 520 meses descartados + motivo exato
│       ├── painel_visualizacao_excel.xlsx            # Planilha Excel pronta (5 abas: Limpo, The Dalles, Excluídas, WUE e OWRD Bruto)
│       ├── wue_benchmarks.csv                        # 35 benchmarks de WUE (aba WUE)
│       └── data_profile.md                           # Espelho do relatório automático de qualidade
├── reports/
│   └── data_profile.md                               # Relatório completo de qualidade, nulos e reconciliação
├── docs/
│   └── mentoria/                                     # Documentos de contexto e decisões da mentoria (30/11)
├── requirements.txt
└── README.md
```

---

## Como Reproduzir o ETL Localmente

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Executa usando os arquivos brutos já salvos em data/raw/cache_*
python src/etl.py

# (Opcional) Força novo download direto das APIs públicas da OWRD, NOAA e US Census
python src/etl.py --refresh-cache
```

## Componente do data center

O consumo do data center não é uma constante. O projeto usa o **fator sazonal** (água do mês ÷ média móvel de 12 meses) como alvo de um segundo modelo, treinado em dados mensais de The Dalles, Loudoun e instalações da Virgínia (ver `data/processed/dados_consolidados_data_centers_agua.xlsx` e o dicionário em cada arquivo).

Resultados exploratórios:
- Em The Dalles, o erro médio do fator é de 2,5 a 7,5 pontos percentuais em campus não visto.
- Em instalações de regime híbrido da Virgínia, a água só sobe acima de cerca de 25 °C de temperatura máxima média do mês (R² 0,87).
- Em Loudoun, a inclinação por °C é cerca de duas vezes a de The Dalles; a amplitude é tratada como faixa.

## Capacidade da cidade (a definir)

A Ficha Técnica compara a demanda (cidade + data center) com a capacidade de oferta. Para The Dalles, a capacidade vem do Plano Diretor e do WMCP. Para Eldorado do Sul, deve vir do SNIS, da Corsan e das outorgas. **[a confirmar com os mentores]**

## Transferência para Eldorado do Sul

O consumo per capita do Oregon (405 a 1.117 L/hab/dia) é muito maior que o brasileiro (cerca de 150 L/hab/dia). O modelo da cidade transfere a forma sazonal e a sensibilidade ao clima, não o nível.

---

## Próximas Etapas do Pipeline

1. **Etapa 2 (`src/train.py`):** treinar Baseline (média histórica mensal), `RidgeCV` (modelo principal explicável) e árvore rasa (`HistGradientBoosting` / `RandomForest`) sobre as 2.456 linhas limpas (`linha_limpa_treino == True`), com validação temporal, Leave-One-City-Out e validação externa em **The Dalles** (`pre_google` + `com_google_subtraido`).
2. **Etapa 3 (`src/ficha_tecnica.py`):** cruzar a previsão de demanda municipal (ML + margem P90) com a fórmula física do data center (`Demanda_DC = WUE × MW × 24`) para gerar a **Ficha Técnica** de The Dalles e os **3 cenários ilustrativos de Eldorado do Sul** (fechado / híbrido / aberto).
3. **Etapa 4 (`app.py`):** dashboard Streamlit fino lendo apenas os CSVs pré-calculados.
