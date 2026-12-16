# Guia Simples do Projeto — Tudo Explicado Passo a Passo

> **Para quem é este guia:** para qualquer pessoa da equipe (ou de fora) entender, em linguagem direta e sem "economês" ou jargão pesado, **o que fizemos do começo ao fim**, **quais dados usamos**, **como os dois modelos se conectam** e **qual foi o resultado final**.

---

## A ideia central em uma frase

> **"Se uma cidade receber um data center, vai faltar água para os moradores no mês mais quente do ano?"**

O caso que motivou o projeto foi **Eldorado do Sul (RS)** (onde foi anunciada a Scala AI City), mas o método foi construído para funcionar em **qualquer cidade**.

---

## Por que existem 2 modelos separados (e não 1 só)?

A conta de água de uma cidade com data center tem **duas metades bem diferentes**:

1. **A Cidade (Modelo 1):** quanto os moradores, comércios e serviços já consomem de água mês a mês **sem** o data center.
2. **O Data Center (Modelo 2):** como o consumo de água de um data center **sobe no calor** ao longo do ano.

Nós treinamos os dois modelos **separadamente**, porque o comportamento da água de uma cidade (banho, irrigação, comércio) não é igual ao comportamento da água de um data center (resfriamento de servidores).

Depois, em uma terceira etapa chamada **Ficha Técnica (Bloco C)**, nós **cruzamos** essas duas metades com a **capacidade real da rede de água da cidade** para responder à pergunta final: **"Quantos MW cabem aqui sem comprometer o abastecimento?"**

---

## Passo a passo de tudo o que foi feito

### Passo 1 — Coleta e limpeza dos dados (`src/etl.py` e `src/preparar_modelo2.py`)

- **Todos os dados usados para treinar e testar os modelos são 100% públicos e reais.** Nenhum dado sintético (inventado) foi criado para treino.
- Como os dados públicos vêm bagunçados (unidades misturadas como galões e pés cúbicos, meses zerados, reformas em prédios, estações climáticas diferentes), escrevemos dois scripts de limpeza:
  - `src/etl.py`: junta água municipal (OWRD), clima (NOAA) e população (US Census) do Oregon e gera o arquivo limpo **`data/processed/panel_cidades.csv`**. Tudo que estava com erro (`520` meses anômalos) não foi apagado escondido — foi salvo à parte em `panel_cidades_auditoria_excluidas.csv` para auditoria.
  - `src/preparar_modelo2.py`: junta o consumo mensal real de data centers na Virgínia, em The Dalles e em Loudoun com clima padronizado (Open-Meteo) e gera o arquivo limpo **`data/processed/panel_datacenters_sazonal.csv`**. Meses de reforma, rampas iniciais e anos incompletos foram marcados e barrados do treino.

> **Dúvida comum — "Por que existem 12 arquivos em `data/processed/`?"**  
> **Apenas 2 deles entram no treino dos modelos:**
> 1. `data/processed/panel_cidades.csv` → treina o **Modelo 1**.
> 2. `data/processed/panel_datacenters_sazonal.csv` → treina o **Modelo 2**.
>
> Os outros arquivos da pasta são: arquivos intermediários de coleta (`src/coleta/`), a lista de meses descartados para auditoria (`panel_cidades_auditoria_excluidas.csv`), uma planilha para conferência visual no Excel (`painel_visualizacao_excel.xlsx`), os dados externos de Loudoun (`loudoun_ashburn_agua_clima_mensal.xlsx`) e os 35 benchmarks públicos de WUE (`wue_benchmarks.csv`).

---

### Passo 2 — Modelo 1: Quanto a cidade consome sem data center (`src/train_demanda_cidade.py`)

- **O que ele faz:** olha a população e o clima do mês (temperatura máxima, dias acima de 32,2 °C, chuva) e estima quantos `m³/dia` a cidade consome.
- **Com que dados foi treinado:** `2.456` meses limpos de **8 cidades do Oregon (EUA)** sem data centers de hiperescala (`panel_cidades.csv`).
- **Como foi testado sem "colar":**
  - Primeiro escondendo uma cidade inteira de cada vez (**LOCO** — *Leave-One-City-Out*). O modelo linear regularizado (`RidgeCV`) venceu o `RandomForest` e reduziu o erro em **`+22,9%`** no ano todo (e **`+29,8%`** no verão) comparado a uma conta simples de consumo por habitante.
  - Depois testando em uma cidade que ele nunca viu no treino: **The Dalles (OR)**, onde temos hidrômetros públicos do Google separados da captação total da cidade.
- **Margem de segurança (P90):** como errar para baixo no verão pode causar falta d'água, adicionamos uma margem conservadora chamada **P90** (que cobre 90% dos piores casos). No verão de The Dalles, essa margem cobriu de **`91,2%` a `100%`** dos meses reais.

---

### Passo 3 — Modelo 2: Como o data center reage ao calor (`src/train.py`)

- **Por que ele não prevê litros diretamente?**  
  Porque nas faturas públicas da Virgínia sabemos quanta água cada data center gastou por mês, mas **não sabemos o tamanho em MW** de cada prédio.
- **A solução inteligente (fator sazonal):** em vez de tentar adivinhar o tamanho do prédio, dividimos o consumo de cada mês pela média anual daquele mesmo prédio:
  ```text
  fator_sazonal = água do mês ÷ média anual da instalação
  ```
  - `1,0` = mês normal (na média do ano).
  - `0,6` = inverno (gasta 40% menos que a média).
  - `1,6` = pico de verão (gasta 60% mais que a média).
- **Com que dados foi treinado:** `1.507` meses de **54 data centers na Virgínia** + `156` meses de **2 campi do Google em The Dalles** (`panel_datacenters_sazonal.csv`).
- **Validação externa pura:** testamos o modelo em **Loudoun Water (Ashburn, VA)** — `60` meses reais que **nunca entraram no treino**.
- **Duas descobertas fundamentais deste passo:**
  1. **Calor manda no consumo:** dias quentes (`42,7%`), temperatura média (`33,0%`) e temperatura máxima (`19,0%`) somam **`94,7%`** da explicação do modelo. O calendário puro (número do mês) quase não pesa (`0,4%`).
  2. **Nem todo data center se comporta igual:** na Virgínia existem 3 perfis:
     - `continuo_moderado`: usa água o ano todo e sobe no calor (parecido com The Dalles e Loudoun).
     - `plano`: quase não muda com o calor (circuito fechado/seco).
     - `verao_liga_desliga`: fica quase zerado no inverno e dispara no verão.
     - Quando separamos apenas o perfil `continuo_moderado`, o erro em Loudoun caiu quase pela metade (de `0,4883` para **`0,2726`**).

---

### Passo 4 — O Cruzamento na Ficha Técnica (`src/ficha_tecnica.py`)

É aqui que tudo se junta, **mês a mês**, usando uma conta física simples e transparente:

1. **Quanto sobra na cidade naquele mês?**
   ```text
   Folga da cidade = Capacidade do sistema − Demanda da cidade (com margem P90)
   ```
2. **Quanta água 1 MW de data center consome naquele mês?**
   ```text
   Demanda por MW (m³/dia) = WUE × 24 × fator_sazonal_P90
   ```
   *(Onde **WUE** é a eficiência hídrica da tecnologia de resfriamento, em litros por kWh: vai de `0,02` em sistemas quase sem água até `1,80` em torres evaporativas tradicionais.)*
3. **Quantos MW cabem na cidade naquele mês?**
   ```text
   MW máximo = Folga da cidade ÷ Demanda por MW
   ```

#### Resultado do cruzamento em The Dalles (validação completa)
- Capacidade do sistema: **`9,9 MGD` = `37.475,6 m³/dia`**.
- Como The Dalles já tem a série mensal real medida da cidade, a Ficha Técnica cruza o **P90 observado da cidade** com o **fator sazonal P90 do Modelo 2** (`fator_sazonal_parametros_v6.json`).
- **O que apareceu:**
  - Em **março** (mês frio/folgado), com resfriamento evaporativo (`WUE 1,80`), caberiam **`694,8 MW`**.
  - Em **junho** (mês crítico, quando a cidade e o data center consomem muito ao mesmo tempo), sobram só `8.300,1 m³/dia` de folga e o limite cai para **`141,8 MW`** — quase **5 vezes menos**!
  - Se o projeto usar uma tecnologia mais eficiente (`WUE 0,25` em vez de `1,80`), o limite em junho sobe de `141,8 MW` para **`1.021,2 MW`**.

#### Resultado do cruzamento em Eldorado do Sul (caso Brasil)
- **Cuidado metodológico:** o consumo por habitante no Oregon (`405` a `1.117 L/hab/dia`) é muito maior que no Brasil (`180,7 L/hab/dia` em Eldorado do Sul), e não existe série mensal pública de data centers na cidade. Por isso, **não** chutamos nem inventamos dados de ML para Eldorado — usamos os **números oficiais locais** (IBGE, SINISA 2024, PRAE Corsan 2025, SEMA 2022) em **cenários físicos**.
- **O que apareceu (o grande achado do projeto):**
  - **Ter água no rio não significa ter água na torneira!**
  - O **Lago Guaíba** tem água de sobra para outorga (`25,27 milhões m³/dia`).
  - Porém, a estação e a rede pública atual (**SIGUA**) têm projeto de `31.968 m³/dia`, mas já operam em `45.360 m³/dia` (**`141,9%`** da capacidade). Resultado: pela rede pública atual cabem **`0 MW` adicionais**.
  - A escolha da tecnologia muda tudo: para **`1.800 MW`**, um sistema com `WUE 0,05` gasta **`2.160 m³/dia`** (`31,4%` do consumo urbano de Eldorado), enquanto um sistema evaporativo com `WUE 1,80` gasta **`77.760 m³/dia`** (`1.129%` do consumo urbano e `171,4%` de todo o SIGUA atual) — uma diferença de **`36×`**.

---

### Passo 5 — Os produtos entregues para quem decide

Para que uma prefeitura ou a banca não precise rodar código nem ler planilhas gigantes, empacotamos tudo em produtos prontos:

1. **Dashboard interativo (`app.py`):** roda com `streamlit run app.py`, funciona **100% offline**, lê apenas os CSVs prontos (`ficha_the_dalles.csv` e `ficha_eldorado.csv`) e permite trocar o WUE, a carga em MW e o fator sazonal na hora.
2. **Checklist de 1 página para prefeituras (`docs/checklist_prefeituras.md`):** lista os dados mínimos, 10 perguntas de triagem e um semáforo simples para uso antes de licenciar qualquer projeto.
3. **Documentação técnica completa:** Notebook de análise exploratória (`notebooks/01_eda_datacenters_agua.ipynb`), Model Card (`docs/MODEL_CARD.md`), Arquitetura (`docs/ARQUITETURA.md`), Registro de Experimentos (`reports/registro_experimentos.md`) e Apresentação final (`reports/apresentacao_final_challenge1.pptx`).

---

## Glossário rápido (para não travar na apresentação)

| Termo | O que significa em português simples |
|---|---|
| **MW (Megawatt)** | Tamanho/potência elétrica do data center. Quanto mais MW, mais calor gera e mais precisa resfriar. |
| **WUE (`L/kWh`)** | Quantos litros de água o sistema de resfriamento gasta para cada kWh de energia de TI. Varia de `~0,02` (quase fechado) a `~1,80` (torre evaporativa). |
| **Fator sazonal** | Multiplicador que mostra quanto o consumo do mês fica acima ou abaixo da média anual (`1,0` = média; `1,6` = 60% acima da média). |
| **P90** | Margem de segurança conservadora: um valor alto o suficiente para cobrir 90% dos casos históricos e evitar falta d'água no pico. |
| **LOCO / GroupKFold** | Jeitos honestos de testar o modelo escondendo uma cidade inteira ou um data center inteiro de cada vez, para evitar "cola" (vazamento de dados). |
| **Manancial vs. ETA/SIGUA** | **Manancial** é o rio/lago (Lago Guaíba, água bruta); **ETA/SIGUA** é a estação e tubulação que trata e leva a água até as casas. Pode sobrar água no rio e faltar capacidade na estação. |
| **Cenário físico (Eldorado)** | Conta exata de engenharia (`WUE × MW × 24 × fator`) sobre dados reais da cidade — **não** é dado sintético de treino. |

---

## Onde está cada coisa no repositório

| Quero ver... | Onde abrir |
|---|---|
| Visão geral do projeto | [`README.md`](../README.md) |
| Análise exploratória com gráficos | [`notebooks/01_eda_datacenters_agua.ipynb`](../notebooks/01_eda_datacenters_agua.ipynb) |
| Detalhes de todos os dados e por que não usamos MLflow | [`docs/relatorio_dados_e_metodologia.md`](relatorio_dados_e_metodologia.md) |
| Ficha técnica dos modelos (métricas, limitações e riscos) | [`docs/MODEL_CARD.md`](MODEL_CARD.md) |
| Desenho da arquitetura do sistema | [`docs/ARQUITETURA.md`](ARQUITETURA.md) e [`docs/arquitetura_solucao.png`](arquitetura_solucao.png) |
| Resultado resumido da Ficha Técnica | [`reports/ficha_tecnica_resumo.md`](../reports/ficha_tecnica_resumo.md) |
| Checklist para prefeituras | [`docs/checklist_prefeituras.md`](checklist_prefeituras.md) |
| Apresentação final e roteiro | [`reports/apresentacao_final_challenge1.pptx`](../reports/apresentacao_final_challenge1.pptx) e [`docs/roteiro_apresentacao.md`](roteiro_apresentacao.md) |
