# Dossiê de Dados Base — Eldorado do Sul (RS)

> **Coleta e auditoria:** 05/12/2026  
> **Código IBGE:** `4306767` (Eldorado do Sul — RS, Região Metropolitana de Porto Alegre)  
> **Finalidade:** reunir os dados públicos oficiais mínimos para alimentar os **cenários físicos ilustrativos** (sem previsão validada de ML) da Ficha Técnica da Cidade (`src/ficha_tecnica.py`) e registrar explicitamente as lacunas públicas para o checklist de licenciamento (Degrau 7).

**Legenda de classificação rigorosa:**
- `OFICIAL MEDIDO` — obtido diretamente de API governamental, PDF oficial da concessionária ou agregador oficial do SNIS/SINISA com verificação direta da página/documento.
- `DERIVADO` — conta exata de conversão de unidade ou verificação de consistência sobre dados oficiais (fórmula declarada).
- `CENÁRIO / PREMISSA` — cálculo físico de ordem de grandeza (`Demanda_DC = WUE × MW × 24`) ou projeção de planejamento.
- `NÃO DISPONÍVEL PUBLICAMENTE` / `PENDENTE` — dado não localizado em acesso aberto ou cujo arquivo/portal estava indisponível (`404` / throttling severo).

---

## 1. Resumo Consolidado para a Ficha Técnica (`src/ficha_tecnica.py`)

| Parâmetro | Valor original | Valor padronizado | Ano / Ref. | Classificação | Fonte direta |
|---|---|---|---:|---|---|
| População residente (Censo) | `39.559 hab` (`37.163` urb. / `2.396` rur.) | `39.559 hab` (`93,9%` urb.) | 2022 | `OFICIAL MEDIDO` | IBGE SIDRA (t/4714 e t/9923) |
| População residente (estimativa mais recente) | `41.013 hab` (`40.954` em 2024; `41.012` em 2025) | `41.013 hab` | 2026 | `OFICIAL MEDIDO` | IBGE SIDRA (t/6579) |
| População atendida com água (rede pública) | `38.107 hab` (`93,1%` total; `99,1%` urb.) | `38.107 hab` | 2024 | `OFICIAL MEDIDO` | SINISA 2024 (via IAS) |
| Consumo médio per capita de água (`IN022` / SINISA) | `180,7 L/hab/dia` (SNIS 2020: `133,9 L/hab/dia`) | `180,7 L/hab/dia` | 2024 | `OFICIAL MEDIDO` | SINISA 2024 (via IAS) |
| Demanda urbana consumida implícita (`pop. atend. × per capita`) | `38.107 × 180,7 L/dia` | **`6.885,9 m³/dia`** (`79,7 L/s` · `1,82 MGD`) | 2024 | `DERIVADO` | Derivado do SINISA 2024 |
| Volume de água produzido reportado (Eldorado) | `1.677 mil m³/ano` *(ver alerta na Seção 3.1)* | `4.582,0 m³/dia` (`53,0 L/s` · `1,21 MGD`, 366d) | 2024 | `OFICIAL MEDIDO` | SINISA 2024 (via IAS) |
| Índice de perdas na distribuição (`IN049` / SINISA) | `20,9%` (SNIS 2020: `41,62%`) | `20,9%` | 2024 | `OFICIAL MEDIDO` | SINISA 2024 (via IAS) |
| Volume disponibilizado implícito (`consumo ÷ (1 − perdas)`) | `6.885,9 ÷ 0,791` | **`8.705,4 m³/dia`** (`100,8 L/s` · `2,30 MGD`) | 2024 | `DERIVADO` | Derivado do SINISA 2024 |
| Índice de hidrometração | `99,9%` | `99,9%` | 2024 | `OFICIAL MEDIDO` | SINISA 2024 (via IAS) |
| **Sistema de abastecimento (SIGUA — integrado c/ Guaíba)** | **ETA 01 + ETA 03 (localizadas em Guaíba)** | **Eldorado NÃO possui ETA própria** | 2025 | `OFICIAL MEDIDO` | Corsan PRAE Eldorado (abr/2025) |
| Capacidade de **projeto** total do SIGUA (ETA 01 + ETA 03) | `110 + 260 = 370 L/s` | **`31.968 m³/dia`** (`8,45 MGD`) | 2025 | `OFICIAL MEDIDO` | Corsan PRAE Eldorado, p. 69–70 |
| Vazão **operacional atual** do SIGUA (captação Lago Guaíba) | `125 + 400 = 525 L/s` (`24 h/dia`) | **`45.360 m³/dia`** (`11,98 MGD`) — **`141,9%` do projeto** | 2025 | `OFICIAL MEDIDO` | Corsan PRAE Eldorado, p. 68–70 |
| Reservação local de água tratada em Eldorado do Sul | `6 reservatórios = 1.860 m³` | **`1.860 m³`** (`~6,5 h` do consumo implícito) | 2025 | `OFICIAL MEDIDO` | Corsan PRAE Eldorado, p. 66, 71–72 |
| Vazão outorgável — Bacia **Lago Guaíba** | `292,53 m³/s` (`13%` comprometido = `37,10 m³/s`) | `25.274.592 m³/dia` (ref.: `487,48 m³/s`) | 2022/2025 | `OFICIAL MEDIDO` | PRAE p. 38 e 41 (fonte SEMA 2022) |
| Vazão outorgável — Bacia **Baixo Jacuí** | `254,48 m³/s` (`9%` comprometido = `23,72 m³/s`) | `21.987.072 m³/dia` (ref.: `424,13 m³/s`) | 2022/2025 | `OFICIAL MEDIDO` | PRAE p. 38 e 41 (fonte SEMA 2022) |

> **Constantes de conversão auditadas:** `1 L/s = 86,4 m³/dia` (`× 86.400 ÷ 1.000`); `1 m³/s = 86.400 m³/dia`; `1 MG (EUA) = 3.785,411784 m³` (mesma constante de `src/etl.py`); `2024` é ano bissexto (`366 dias`); `1 piscina olímpica padrão = 2.500 m³`.

---

## 2. População Oficial (IBGE + Projeção PRAE Corsan)

Dados extraídos diretamente da API oficial **IBGE SIDRA** (`apisidra.ibge.gov.br`, município `4306767`):

| Ano | População Total | Urbana | Rural | Tipo | Tabela IBGE |
|---:|---:|---:|---:|---|---|
| 2010 | `34.343` | `30.800` (`89,7%`) | `3.543` (`10,3%`) | Censo Demográfico | `t/1378` |
| 2019 | `41.285` | — | — | Estimativa anual | `t/6579` |
| 2020 | `41.902` | — | — | Estimativa anual | `t/6579` |
| 2021 | `42.490` | — | — | Estimativa anual | `t/6579` |
| **2022** | **`39.559`** | **`37.163` (`93,9%`)** | **`2.396` (`6,1%`)** | **Censo Demográfico** | `t/4714` / `t/9923` |
| 2024 | `40.954` | `38.472`* | `2.482`* | Estimativa anual (`*`divisão SINISA/IAS) | `t/6579` |
| 2025 | `41.012` | — | — | Estimativa anual | `t/6579` |
| **2026** | **`41.013`** | — | — | **Estimativa anual** | `t/6579` |

- **Acesso à água por forma de abastecimento — Censo 2022 (via IAS):**
  - Rede geral de distribuição: `31.414 hab` (`79,7%`)
  - Poço profundo ou artesiano: `6.203 hab` (`15,7%`)
  - Poço raso, freático ou cacimba: `992 hab` (`2,5%`)
  - Outros: `384 hab` (`1,0%`) · Sem água encanada no domicílio: `335 hab`.
  - *(Nota: a cobertura declarada pela Corsan ao SINISA 2024 é `38.107 hab = 93,1%` da pop. total / `99,1%` da urbana — diferença usual entre cadastro operacional do prestador e autodeclaração domiciliar do Censo.)*
- **Projeção populacional do PRAE Corsan (p. 147, `CENÁRIO / PREMISSA`):** `40.968` (2025–2026) → `40.850` (2030) → `40.646` (2033) → `40.458` (2035) → `39.821` (2040) → `37.925` (2050).
- **Município parceiro no sistema integrado — Guaíba (`4309308`, IBGE SIDRA):** Censo 2022 = `92.924 hab`; Estimativas: `95.956` (2024), `95.946` (2025), `95.946` (2026). **Total SIGUA (Guaíba + Eldorado do Sul em 2026) = `136.959 hab`.**

---

## 3. Demanda Urbana Atual de Água (SNIS / SINISA)

Série estruturada salva em [`data/raw/eldorado_snis_agua.csv`](../data/raw/eldorado_snis_agua.csv) (prestador: **CORSAN**, empresa privada após desestatização / Grupo Aegea; área de atuação declarada no SINISA 2024: Sede).

| Município | Ano | Fonte | Pop. Atendida | Cobertura Total | Vol. Produzido (`mil m³/ano`) | Vol. Produzido (`m³/dia`) | Consumo Per Capita (`L/hab/dia`) | Perdas Distrib. (%) | Hidrometração (%) | Tarifa Média (`R$/m³`) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Eldorado do Sul | 2020 | SNIS (InfoSanbas) | — | — | — | — | `133,90` | `41,62%` | — | `R$ 8,75` |
| Eldorado do Sul | 2021–2023 | SNIS / SINISA | `PENDENTE` | — | — | — | — | — | — | — |
| **Eldorado do Sul** | **2024** | **SINISA (IAS)** | **`38.107`** | **`93,1%`** | **`1.677`** | **`4.582,0`** *(366d)* / `4.594,5` *(365d)* | **`180,7`** | **`20,9%`** | **`99,9%`** | **`R$ 13,20`** |
| Guaíba *(SIGUA)* | 2024 | SINISA (IAS) | — | — | `7.831` | `21.396,2` *(366d)* / `21.454,8` *(365d)* | `273,2` | `36,3%` | `99,9%` | — |

### 3.1 Alerta de Auditoria — Por que `1.677 mil m³/ano` não fecha com `180,7 L/hab/dia`?

- Se aplicarmos `1.677 mil m³/ano` com `20,9%` de perdas, o consumo resultante seria apenas `1.326,5 mil m³/ano = 3.624,3 m³/dia`, ou **`95,1 L/hab/dia`** para `38.107 hab` — quase metade dos **`180,7 L/hab/dia`** declarados no mesmo SINISA 2024.
- Inversamente, `38.107 hab × 180,7 L/hab/dia` gera **`6.885,9 m³/dia`** (`2.520,3 mil m³/ano` em 366d; `2.513,4` em 365d). Dividindo por `(1 − 0,209)` de perdas, o volume disponibilizado implícito é **`8.705,4 m³/dia` (`100,8 L/s` = `3.186,2 mil m³/ano` em 366d)**.
- **Explicações possíveis (não confirmadas sem abrir a planilha completa do SINISA):**
  1. **Sistema integrado (água tratada importada / `AG018`):** a página resumida do IAS exibe `Volume produzido` e `Volume exportado` (`0`), mas **não exibe** `Volume importado` (`AG018`) nem `Volume consumido` (`AG010`). Como Eldorado recebe água tratada de **Guaíba**, **Arroio dos Ratos** e **DMAE (Porto Alegre)**, parte do volume distribuído pode estar contabilizada fora de `AG006`.
  2. **Enchente histórica de maio/2024 no RS:** inundou grande parte do município e afetou operação e faturamento no ano-base 2024. *(Note que a soma `produzido` Eldorado `1.677` + Guaíba `7.831` = `9.508 mil m³/ano` = `300,7 L/s`, também inferior à captação média normal de `525 L/s` do PRAE Corsan 2025.)*
- **Consistência externa:** o valor derivado **`6.885,9 m³/dia`** reconcilia exatamente o dado divulgado pelo relatório da subcomissão da ALRS (`2.160 m³/dia ÷ 6.885,9 m³/dia = 31,4%`, reportado como *"cerca de um terço"* / `30–32%` do consumo da população de Eldorado do Sul).
- **Recomendação para a Ficha Técnica:** usar **faixa de demanda urbana** em vez de número único — de `4.582 m³/dia` (piso `AG006` SINISA 2024) até **`6.886 m³/dia` (consumo implícito)** / **`8.705 m³/dia` (disponibilizado com perdas)**.

---

## 4. Capacidade do Sistema de Abastecimento (Corsan PRAE — Abril/2025)

Fonte primária oficial verificada: **Plano Regional de Água e Esgoto (PRAE) — Caderno Individual do Município de Eldorado do Sul**, Corsan, **abril/2025**, 147 p. (Seção 3.1, p. 66–76).

### 4.1 Arquitetura do Abastecimento (3 setores)
Eldorado do Sul **não possui ETA própria**. O município integra o **SIGUA (Sistema Integrado Guaíba–Eldorado do Sul)**:
1. **Zona urbana principal (todos os bairros da sede):** abastecida principalmente por gravidade via **Adutora de Ferro DN 400 mm** a partir da **ETA 03 de Guaíba**.
2. **Parque Eldorado:** abastecido a partir de **Arroio dos Ratos** via rede **DEFOFO DN 150 mm** (até reservatório R-4, bombeado ao R-5).
3. **Bairro Picada (Ilha da Pintada):** cerca de `700 economias` abastecidas pela **ETA do DMAE (Porto Alegre)** via *booster*; segundo o PRAE (p. 67), em fase de conclusão de obras para migrar à água fornecida por Guaíba.

### 4.2 Captação e Estações de Tratamento de Água (ETAs em Guaíba)
Captação superficial no **Lago Guaíba** (próxima à esquina da Av. João Pessoa com Rua São José, em Guaíba), operando **24 h/dia**:

| Unidade | Localização | Vazão de **Projeto** | Projeto (`m³/dia`) | Vazão **Operacional Atual** | Atual (`m³/dia`) | Taxa de Ocupação | Participação |
|---|---|---:|---:|---:|---:|---:|---:|
| **ETA 01 (Velha)** — via EBA 01 | Rua Pedras Brancas, Guaíba (`30°06'44"S, 51°19'04"O`) | `110 L/s` | `9.504 m³/dia` | **`125 L/s`** | `10.800 m³/dia` | **`113,6%`** *(acima do projeto)* | `23%` |
| **ETA 03 (Nova)** — via EEAB 07 | Rua Pedras Brancas, Guaíba (`30°06'47"S, 51°19'05"O`) | `260 L/s` | `22.464 m³/dia` | **`~400 L/s`** | `34.560 m³/dia` | **`153,8%`** *(acima do projeto)* | `77%` |
| **Total SIGUA (Guaíba + Eldorado)** | **Sistema Integrado** | **`370 L/s`** | **`31.968 m³/dia`** | **`525 L/s`** | **`45.360 m³/dia`** | **`141,9%` — folga nominal = 0** | `100%` |

> O próprio PRAE afirma textualmente que tanto a ETA 01 quanto a ETA 03 estão *"operando próximo da sua capacidade máxima"* (p. 69–70).

### 4.3 Reservação Local de Água Tratada em Eldorado do Sul (Quadro 30, p. 71–72)

| Reservatório | Localização | Tipo | Volume (`m³`) | Área abastecida |
|---|---|---|---:|---|
| R-10A | Av. Nestor Jardim Filho, 100 | Elevado | `500` | Região Central (vaso comunicante c/ R-10B) |
| R-10B | Av. Nestor Jardim Filho, 100 | Elevado | `500` | Região Central |
| Centro Novo | Rua Grécia | Elevado | `500` | Centro Novo |
| R-4 | Estrada da Agronomia | Enterrado | `100` | Parque Eldorado (alimenta R-5) |
| R-5 | Estrada Mariana Pimentel | Apoiado/elevado | `200` | Parque Eldorado |
| Progresso / Costaneira | Rua A, 35 | Elevado | `60` | Progresso / Costaneira |
| **Total** | **6 reservatórios** | — | **`1.860 m³`** | **~6,5 h** do consumo implícito (`6.886 m³/dia`) |

*(Referência complementar de esgoto — PRAE p. 77–78: ETE Centro Novo, operada pela Ambiental Metrosul, tem porte de `3.456 m³/dia` / `40 L/s`.)*

### 4.4 Disponibilidade Hídrica do Manancial (Bacia — PRAE Quadros 12 e 14, p. 38 e 41; fonte SEMA 2022)

| Bacia Hidrográfica | Vazão de Referência (`m³/s`) | Vazão Outorgável (`m³/s`) | Outorgável (`m³/dia`) | Demanda Total (`m³/s`) | Comprometimento |
|---|---:|---:|---:|---:|---:|
| **Baixo Jacuí** *(exutório no Lago Guaíba)* | `424,13` | `254,48` | `21.987.072` | `23,72` | **`9%`** |
| **Lago Guaíba** *(soma dos afluentes diretos)* | `487,48` | `292,53` | `25.274.592` | `37,10` | **`13%`** |

> **Insight central de engenharia (Manancial ≠ ETA):** no nível do **manancial (Lago Guaíba)** há ampla vazão outorgável livre (`~255 m³/s` = `22,1 milhões m³/dia`). O gargalo crítico está na **infraestrutura pública de captação/tratamento/reservação (SIGUA)**, que já opera **acima da capacidade de projeto (`525` vs. `370 L/s`)**.

---

## 5. Contexto Scala AI City e Cenários Físicos (Fórmula `WUE × MW × 24`)

### 5.1 Números públicos verificados
- **Anúncio:** novembro/2024; investimento inicial divulgado de **`R$ 3 bilhões`** (~`US$ 500 milhões` na fase 1).
- **Fases / potência elétrica:**
  - **Fase inicial (TI):** **`54 MW`** (*IT Forum*, citando a Scala).
  - **Capacidade já concedida/autorizada (MME/rede):** **`1.800 MW` (`1,8 GW`)** (*Brasil de Fato*, cobertura do relatório da subcomissão da ALRS, 26/03/2026).
  - **Potencial máximo / pedido de longo prazo (até 2033):** **`4.750 MW` (`4,75 GW`)** no anúncio da Scala (*Scala Data Centers* / *IT Forum*) e **`5.000 MW` (`5 GW`)** solicitados até 2033, ainda não autorizados (*Brasil de Fato* / *Convergência Digital*).
- **Resfriamento e licenciamento:** a Scala declara projeto com energia 100% renovável e sistemas de resfriamento sustentáveis (promessa pública de `WUE zero` / circuito fechado em declarações à imprensa, mas **sem especificação técnica definitiva publicada em EIA/Rima**). O relatório final da **Subcomissão Especial da ALRS** (apresentado em março/2026, >200 páginas, coord. dep. Matheus Gomes) apontou ausência de exigência de **EIA/Rima** e estimou consumo de **`0,9 piscina olímpica/dia`** (sistema fechado eficiente, *"cerca de um terço do consumo da população de Eldorado do Sul"*) até **`31 piscinas olímpicas/dia`** (sistema aberto).

### 5.2 Tabela de Cenários Físicos — `Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24` (`CENÁRIO / PREMISSA`, sem ML)

*Referências usadas para comparação relativa: consumo implícito Eldorado = `6.885,9 m³/dia`; operação atual total do SIGUA = `45.360 m³/dia` (`525 L/s`); vazão outorgável Lago Guaíba = `25.274.592 m³/dia` (`292,53 m³/s`); hab. equivalentes a `180,7 L/hab/dia` (SINISA 2024).*

| Carga | Cenário / Tecnologia (`WUE` em `L/kWh`) | Demanda DC (`m³/dia`) | Vazão (`L/s`) | Piscinas olímp./dia (`2.500 m³`) | % Consumo Eldorado | % SIGUA Atual (`525 L/s`) | % Guaíba Outorgável | Hab. equivalentes (`180,7 L/d`) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **54 MW** *(fase 1)* | Fechado / a ar (`0,02`) | `25,9` | `0,3` | `0,01` | `0,4%` | `0,1%` | `<0,001%` | `143` |
| **54 MW** *(fase 1)* | Fechado / limite Redata (`0,05`) | `64,8` | `0,8` | `0,03` | `0,9%` | `0,1%` | `<0,001%` | `359` |
| **54 MW** *(fase 1)* | Híbrido eficiente (`0,25`) | `324,0` | `3,7` | `0,13` | `4,7%` | `0,7%` | `0,001%` | `1.793` |
| **54 MW** *(fase 1)* | Híbrido moderado (`0,50`) | `648,0` | `7,5` | `0,26` | `9,4%` | `1,4%` | `0,003%` | `3.586` |
| **54 MW** *(fase 1)* | Evaporativo ref. River Rd (`1,19`) | `1.542,2` | `17,8` | `0,62` | `22,4%` | `3,4%` | `0,006%` | `8.535` |
| **54 MW** *(fase 1)* | Aberto / ref. ALRS (`1,80`) | `2.332,8` | `27,0` | `0,93` | `33,9%` | `5,1%` | `0,009%` | `12.910` |
| **1.800 MW** *(1,8 GW)* | Fechado / a ar (`0,02`) | `864,0` | `10,0` | `0,35` | `12,5%` | `1,9%` | `0,003%` | `4.781` |
| **1.800 MW** *(1,8 GW)* | **Fechado / ref. ALRS (`0,05`)** | **`2.160,0`** | **`25,0`** | **`0,86` (~`0,9`)** | **`31,4%`** | **`4,8%`** | **`0,009%`** | **`11.954`** |
| **1.800 MW** *(1,8 GW)* | Híbrido eficiente (`0,25`) | `10.800,0` | `125,0` | `4,32` | `156,8%` | `23,8%` | `0,043%` | `59.768` |
| **1.800 MW** *(1,8 GW)* | Híbrido moderado (`0,50`) | `21.600,0` | `250,0` | `8,64` | `313,7%` | `47,6%` | `0,085%` | `119.535` |
| **1.800 MW** *(1,8 GW)* | Evaporativo ref. River Rd (`1,19`) | `51.408,0` | `595,0` | `20,56` | `746,6%` | `113,3%` | `0,203%` | `284.494` |
| **1.800 MW** *(1,8 GW)* | **Aberto / ref. ALRS (`1,80`)** | **`77.760,0`** | **`900,0`** | **`31,10` (~`31`)** | **`1.129,3%`** | **`171,4%`** | **`0,308%`** | **`430.327`** |
| **4.750 MW** *(4,75 GW)* | Fechado (`0,02`) a Aberto (`1,80`) | `2.280` – `205.200` | `26,4` – `2.375` | `0,91` – `82,1` | `33%` – `2.980%` | `5%` – `452%` | `0,01%` – `0,81%` | `12,6 mil` – `1,14 mi` |
| **5.000 MW** *(5 GW)* | Fechado (`0,02`) a Aberto (`1,80`) | `2.400` – `216.000` | `27,8` – `2.500` | `0,96` – `86,4` | `35%` – `3.137%` | `5%` – `476%` | `0,01%` – `0,85%` | `13,3 mil` – `1,20 mi` |

*(Nota: os valores `2.160 m³/dia` e `77.760 m³/dia` em `1.800 MW` correspondem a `WUE = 0,05` e `1,80 L/kWh` a 100% de carga de TI. Note que mesmo `2.160 m³/dia` já supera toda a reservação tratada local de Eldorado do Sul, `1.860 m³`.)*

---

## 6. Confirmação do Clima Mensal Já Presente no Repositório

Arquivo verificado: [`data/processed/dados_consolidados_data_centers_agua.xlsx`](../data/processed/dados_consolidados_data_centers_agua.xlsx), aba **`Eldorado_clima_mensal`** (estação **INMET A801 — Porto Alegre**, proxy oficial mais próxima):
- **Cobertura:** `2017-01` a `2026-10` — **`118` meses consecutivos**, **0 meses faltantes**, **0 nulos** nas 13 colunas (`temp_media_c`, `temp_max_media_c`, `dias_max_32c`, `precipitacao_mm`, `umidade_relativa_media`, `ponto_orvalho_medio_c`, `bulbo_umido_medio_c`, `bulbo_umido_max_diaria_media_c`, `dias_validos`, `cobertura_dias`).
- **Meses com cobertura diária `< 90%`:** apenas 2 (`2021-01` e `2026-07`, ambos com `27/31` dias = `87,1%`).
- **Mês mais quente (climatologia):** janeiro (`T_media = 26,0 °C`, `T_max = 30,8 °C`, `10,6` dias `> 32 °C`, bulbo úmido máx. médio **`23,9 °C`** — acima do máximo observado em The Dalles, `~20 °C`).
- **Pendência menor já documentada em `src/coleta/README.md`:** o processamento dos CSVs brutos do INMET ainda não está versionado como script `.py` (apenas o resultado mensal na planilha). **Não é necessário recoletar o clima.**

---

## 7. Lacunas e Dados Não Disponíveis Publicamente (Insumo para o Degrau 7)

| Item buscado | Status | Motivo / Detalhe | Como tratar no projeto |
|---|---|---|---|
| **Série completa SNIS/SINISA 2021–2023 + `AG010`/`AG018` de 2024** | `PENDENTE` *(throttling)* | Os arquivos `SINISA_Resultados_Ref2024.zip` (`19,1 MB`) e `Ref2023.zip` (`19,9 MB`) respondem HTTP 200 no `gov.br`, mas a transferência foi limitada a `~7 KB/s` (`>40 min`). `painelsaneamento.org.br` deu timeout. | Baixar manualmente em navegador se desejado; caso contrário, usar a faixa auditada de 2024 (`4.582` a `8.705 m³/dia`) e 2020 (`133,9 L/hab/dia`). |
| **Vazão exclusiva entregue pela adutora DN 400 a Eldorado do Sul** | `NÃO DISPONÍVEL PUBLICAMENTE` | O PRAE Corsan 2025 traz a vazão total do SIGUA (`525 L/s`), mas não publica a vazão medida exclusiva da adutora DN 400 que entra em Eldorado. | Usar `consumo implícito` (`79,7 L/s`) e `disponibilizado implícito` (`100,8 L/s`) como faixa declarada. |
| **Fichas do Atlas Águas ANA (`RS-RM-SAA-038.pdf` e `CC_RS-RM-SAA-038.pdf`)** | `INDISPONÍVEL (HTTP 404)` | URLs indexadas em `portal1.snirh.gov.br/arquivos/RIO_TDR_SNIRH/` retornaram `404` em 05/12/2026; números de snippet de busca não foram promovidos a dado oficial. | Não citar números sem acesso ao PDF; manter o PRAE Corsan 2025 como fonte primária. |
| **Portaria de outorga específica da Corsan (SIOUT/DRHS-RS) para o SIGUA** | `NÃO DISPONÍVEL PUBLICAMENTE` | O PRAE 2025 (p. 103) lista *"regularização e monitoramento das licenças e outorgas"* sem informar número de portaria ou vazão outorgada específica da captação em Guaíba. | Incluir no **checklist para prefeituras** (exigir portaria de outorga vigente e vazão horária/diária autorizada). |
| **Projeto de água e tipo definitivo de resfriamento da Scala AI City (FEPAM)** | `NÃO DISPONÍVEL PUBLICAMENTE` | Não há EIA/Rima nem outorga hídrica pública definindo se a captação seria da rede pública (Corsan/SIGUA), poços profundos ou captação própria no Jacuí/Guaíba, nem WUE contratual garantido (incluindo volume de carga inicial e reposição/*blowdown*). | Tratar exclusivamente via **cenários de WUE** e incluir no **checklist de licenciamento** (Degrau 7). |
| **Série mensal de consumo urbano de Eldorado do Sul** | `NÃO DISPONÍVEL PUBLICAMENTE` | SNIS/SINISA é anual; não há hidrômetros mensais abertos como na OWRD (Oregon). | Explicar por que Eldorado **não** permite validação de ML mensal, reforçando o uso de cenários físicos. |

---

## 8. Fontes e Links Oficiais Verificados

1. **IBGE — Localidades (código `4306767`):** https://servicodados.ibge.gov.br/api/v1/localidades/municipios/4306767
2. **IBGE SIDRA — Censo 2022 população residente (`t/4714`):** https://apisidra.ibge.gov.br/values/t/4714/n6/4306767/v/93/p/all
3. **IBGE SIDRA — Censo 2022 urbana vs. rural (`t/9923`):** https://apisidra.ibge.gov.br/values/t/9923/n6/4306767/v/93/p/2022/c1/all
4. **IBGE SIDRA — Censo 2010 (`t/1378`):** https://apisidra.ibge.gov.br/values/t/1378/n6/4306767/v/93/p/2010/c1/all/c2/0/c287/0/c455/0
5. **IBGE SIDRA — Estimativas anuais 2019–2026 (`t/6579`):** https://apisidra.ibge.gov.br/values/t/6579/n6/4306767/v/9324/p/last%206
6. **IBGE SIDRA — Guaíba (`4309308`, Censo 2022 e estimativas):** https://apisidra.ibge.gov.br/values/t/4714/n6/4309308/v/93/p/2022 e https://apisidra.ibge.gov.br/values/t/6579/n6/4309308/v/9324/p/last%203
7. **Instituto Água e Saneamento (IAS) — SINISA 2024, Eldorado do Sul:** https://www.aguaesaneamento.org.br/municipios-e-saneamento/rs/eldorado-do-sul
8. **Instituto Água e Saneamento (IAS) — SINISA 2024, Guaíba:** https://www.aguaesaneamento.org.br/municipios-e-saneamento/rs/guaiba
9. **InfoSanbas — SNIS 2020, Eldorado do Sul:** https://infosanbas.org.br/municipio/eldorado-do-sul-rs/
10. **Ministério das Cidades — Resultados SINISA (Ref. 2024, pág. oficial):** https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa/resultados-sinisa-2025
11. **CORSAN — PRAE Caderno Individual: Eldorado do Sul (abril/2025, PDF, 147 p.):** https://www.corsan.com.br/wp-content/uploads/2025/04/PRAE-Caderno-Individual-ELDORADO-DO-SUL.pdf
12. **Brasil de Fato — Relatório da Subcomissão de Data Centers da ALRS (26/03/2026):** https://www.brasildefato.com.br/2026/03/26/relatorio-de-subcomissao-da-assembleia-aponta-impactos-energeticos-ambientais-e-politicos-de-data-centers-no-rs/
13. **Scala Data Centers — Anúncio oficial (R$ 3 bi / 4.750 MW):** https://scaladatacenters.com/scala_na_midia/depois-da-tragedia-a-inteligencia-artificial-scala-tera-cidade-de-data-centers-no-rs-com-investimento-inicial-de-r-3-bilhoes/
14. **IT Forum — Fase inicial 54 MW / expansão 4,75 GW:** https://itforum.com.br/noticias/eldorado-do-sul-rs-scala-ai-city/
15. **Convergência Digital — Scala AI City (5 GW / energia renovável):** https://convergenciadigital.com.br/mercado/scala-ai-city-contrata-eletronet-para-conectividade-em-polo-no-rio-grande-do-sul/
