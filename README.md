# Data Centers e Água — Challenge 1 (Residência em IA · Instituto Eldorado)

> **Pergunta essencial:** *"Dada uma cidade qualquer, ela tem capacidade hídrica para suportar um data center do tamanho e do tipo de resfriamento previstos, sem comprometer o próprio abastecimento?"*

**Equipe:** Alan, Antonio, Charles, Gabriel e Marla · **Entrega:** 18/12/2026  
**Como contribuir (guia rápido para a equipe):** [COMO_CONTRIBUIR.md](COMO_CONTRIBUIR.md) · **Tarefas:** [GitHub Issues](https://github.com/GabiZaluski/challenge1-datacenters-agua/issues)

---

## O que o projeto entrega

Uma **metodologia e um modelo reutilizáveis** que, para qualquer cidade, respondem em faixas (cenários) a três perguntas:

1. **Quanta água** um data center consome, mês a mês, dado o clima local, a capacidade (MW) e o tipo de resfriamento?
2. **Quanto isso pesa** na demanda da cidade e na capacidade do sistema de abastecimento, principalmente nos meses críticos (verão)?
3. **Quantos MW cabem** na cidade para cada tecnologia de resfriamento antes de a folga do sistema se esgotar?

O produto final é a **Ficha Técnica da Cidade**: uma tabela de cenários que um licenciador ou uma prefeitura preenche com os dados locais (clima, população, capacidade do sistema) e lê o resultado.

> **Eldorado do Sul (RS)** e a Scala AI City são o **primeiro caso de aplicação** do modelo, não o seu limite. Nenhuma etapa do pipeline é específica de uma cidade.

---

## Como o modelo funciona

O sistema separa dois blocos, que se combinam na Ficha Técnica:

| Bloco | Pergunta | Entradas | Saída |
|---|---|---|---|
| **A. Demanda da cidade** | Quanto a cidade consome sem o data center? | População, clima mensal | Demanda mensal base (m³/dia) com margem para o pico |
| **B. Perfil do data center** | Como o consumo do data center varia no ano? | Clima mensal, tipo de resfriamento, MW | **Fator sazonal** (água do mês ÷ média anual da instalação) e litros por kWh (WUE) |
| **C. Capacidade e folga** | Cabe? | Capacidade do sistema de abastecimento | MW máximo por cenário de resfriamento |

A fórmula física de ordem de grandeza do bloco B é:

```text
Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24 h ÷ 1.000 (conferir a unidade:  1 MW durante 24 h = 24.000 kWh, e 24.000 kWh × 1 L/kWh = 24.000 L = 24 m³. Logo WUE × MW × 24 já sai em m³/dia, sem dividir por 1.000), portanto acho que a formula não divide 1000.
```

O modelo de ML aprende **a forma sazonal** (como o consumo sobe com o calor); o WUE de projeto e a capacidade em MW entram como premissas declaradas. A folga é então:

```text
Folga = Capacidade do sistema − (Demanda da cidade + Demanda_DC)
```

---

## O que já está pronto neste repositório

### Etapa 1 — ETL e refinamento (`src/etl.py`)

Pipeline reprodutível que integra **3 fontes públicas oficiais**:

1. **Água municipal mensal (1995–2025) — OWRD (Oregon Water Resources Department):** 8 cidades limpas do Oregon (sem data centers de hiperescala) + **The Dalles** (planilha auditada `v4`), mantida separada para validação externa.
2. **Clima mensal — NOAA NCEI GSOM:** temperatura média, máxima e mínima (°C), precipitação (mm) e dias quentes acima de 32,2 °C, com estação reserva apenas da mesma bacia climática.
3. **População oficial (1994–2025) — US Census Bureau (PEP):** interpolada mensalmente.

| Métrica | Valor | Observação |
|---|---:|---|
| Linhas limpas para treino da demanda urbana | 2.456 | 8 cidades limpas do Oregon, sem nulos em água, clima e população |
| Linhas de validação externa (The Dalles, WY 1997–2025) | 348 | Separadas do treino |
| Linhas barradas para auditoria | 520 | Erros de unidade, anos zerados, mudança de estação e lacunas climáticas |
| Benchmarks de WUE | 35 | Aba `WUE` da planilha das 3 empresas, sem imputação |

O detalhamento por cidade está em `reports/data_profile.md`.

### Etapa 2 — Modelo do fator sazonal do data center (`src/train.py`, v4)

- **Dados:** `D4_enriquecido_clima_eficiencia_v2.xlsx` (água mensal de instalações da Virgínia, clima mensal e estimativas de PUE/WUE por tecnologia de resfriamento).
- **Alvo:** fator sazonal = água do mês ÷ média anual da própria instalação (remove o efeito de tamanho e permite comparar locais).
- **Variáveis:** temperatura média e máxima, precipitação, dias quentes, mês (seno/cosseno) e WUE evaporativo estimado.
- **Validação:** divisão temporal (treino até 2024, teste a partir de 2025), com baseline "média do mesmo mês".
- **Métricas:** MAE e RMSE. O MAPE foi abandonado porque explode com valores próximos de zero.

Resultado atual (985 observações de teste):

| Modelo | MAE | RMSE |
|---|---:|---:|
| Baseline (média do mês) | 0,6388 | 0,8796 |
| Regressão linear | 0,6067 | 0,8485 |
| Random Forest | 0,6367 | 0,8850 |

A regressão linear supera o baseline por uma margem pequena (cerca de 5% no MAE) e o Random Forest não o supera. Em importância, dias quentes (38%), temperatura máxima (24%) e temperatura média (22%) dominam; o mês isolado quase não pesa. Isso indica que o efeito sazonal passa pelo clima, não por um calendário fixo. **A leitura é de associação, não de causa.**

### Resultados exploratórios anteriores

- Em The Dalles, o erro médio do fator é de 2,5 a 7,5 pontos percentuais em campus não visto.
- Em instalações de regime híbrido da Virgínia, a água só sobe acima de cerca de 25 °C de temperatura máxima média do mês (R² 0,87).
- Em Loudoun, a inclinação por °C é cerca de duas vezes a de The Dalles; a amplitude é tratada como faixa.

---

## Limitações declaradas

- **Um caso medido principal.** The Dalles tem hidrômetros públicos; os demais locais têm água medida, mas energia e MW estimados.
- **Energia e MW por instalação não estão nas bases da Virgínia.** O fator sazonal não precisa deles; litros por kWh, sim. Os valores de PUE e WUE do D4 são **estimativas**, não medições, e o WUE de resfriamento seco entra como zero no modelo.
- **Tipo de resfriamento não consta nas bases de água.** É uma premissa de cenário (fechado, híbrido, evaporativo), nunca um dado observado.
- **Datas de faturamento.** Na base da Virgínia, a data registrada pode não ser a do consumo.
- **Capacidade do sistema de abastecimento é externa ao modelo de ML.** Depende de documentos locais e precisa ser informada para cada cidade.
- **Transferência entre climas e entre países.** O consumo per capita do Oregon (405 a 1.117 L/hab/dia) é muito maior que o brasileiro (cerca de 150 L/hab/dia). O modelo transfere **a forma sazonal e a sensibilidade ao clima, não o nível**; níveis locais devem ser substituídos pelos dados da cidade analisada.
- **Amostra e autocorrelação.** Observações mensais da mesma instalação não são independentes; as métricas devem ser lidas com essa cautela.

---

## Como aplicar a uma nova cidade

| Passo | O que informar | Fonte típica |
|---|---|---|
| 1 | Clima mensal da cidade | Estação meteorológica oficial (NOAA, INMET etc.) |
| 2 | População e demanda urbana mensal (ou per capita local) | Censo, companhia de saneamento, SNIS |
| 3 | Capacidade do sistema de abastecimento e outorgas | Companhia de saneamento, órgão gestor de recursos hídricos |
| 4 | MW do data center e tecnologia de resfriamento (cenários) | Licenciamento, anúncios do projeto, benchmarks de WUE |
| 5 | Ler a Ficha Técnica | MW máximo por cenário e meses críticos |

### Caso de aplicação: Eldorado do Sul (RS)

A Scala AI City tem 1,8 GW de carga autorizada e 5 GW pedidos até 2033. Como o tipo de resfriamento definitivo não é público, a aplicação usa **três cenários**: fechado (promessa da empresa), híbrido e evaporativo. Os dados locais de capacidade (Corsan, SNIS, DRH/FEPAM) ainda precisam ser levantados e **não** estão neste repositório.

---

## Estrutura do Repositório

```text
challenge1-datacenters-agua/
├── src/
│   ├── etl.py                    # Etapa 1: OWRD + NOAA + US Census + v4 + WUE (Modelo 1, cidades)
│   ├── preparar_modelo2.py       # Prepara a tabela do Modelo 2 (data centers): clima padronizado, flags, regimes
│   ├── train.py                  # Etapa 2 (v4): fator sazonal do data center
│   └── coleta/                   # Scripts de coleta (clima IEM, água da Virgínia)
├── data/
│   ├── raw/                      # Dados brutos e enriquecidos de entrada (inclui o D4 enriquecido e clima_openmeteo/)
│   └── processed/                # Saídas limpas e consolidados (painéis, Virgínia, Loudoun/Ashburn, WUE)
│                                 #   panel_datacenters_sazonal.csv = tabela de treino do Modelo 2
├── reports/
│   ├── data_profile.md           # Qualidade, nulos e reconciliação do ETL (cidades)
│   ├── data_profile_dc.md        # Qualidade da tabela do Modelo 2 (data centers)
│   ├── metricas_fator_sazonal_v4.csv
│   ├── importancia_variaveis_v4.csv
│   ├── cenarios_resfriamento_v4.csv
│   └── figuras/
├── docs/mentoria/                # Contexto e decisões da mentoria
├── requirements.txt
└── README.md
```

## Como reproduzir

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/etl.py                 # Etapa 1 (usa o cache em data/raw/cache_*)
python src/etl.py --refresh-cache # Opcional: baixa de novo OWRD, NOAA e Census
python src/preparar_modelo2.py    # Monta data/processed/panel_datacenters_sazonal.csv + reports/data_profile_dc.md
python src/train.py               # Etapa 2: treina e salva as métricas em reports/
```

---

## Próximas etapas

1. **Validação cruzada entre climas:** treinar em The Dalles (clima seco) e testar em Virgínia e Loudoun (clima úmido), mantendo cada local fora do treino. Responde à tensão central do projeto: *um caso medido num clima seco basta para estimar um data center num clima mais úmido?*
2. **Modelo de demanda urbana (bloco A):** treinar com as 2.456 linhas limpas (baseline, `RidgeCV` e árvore rasa), com validação temporal, Leave-One-City-Out e validação externa em The Dalles.
3. **Ficha Técnica (`src/ficha_tecnica.py`):** combinar demanda urbana, fator sazonal e a fórmula física do data center em um cálculo parametrizado por cidade, com saída em faixas por cenário de resfriamento.
4. **Aplicação ao primeiro caso:** preencher a Ficha com os dados de Eldorado do Sul quando a capacidade local estiver disponível; se não houver dado público, apresentar as premissas declaradas.
5. **Dashboard (opcional):** Streamlit lendo apenas resultados pré-calculados. Prioridade menor que a Ficha Técnica.
