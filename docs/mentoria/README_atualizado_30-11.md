# Data centers e água

Quantos data centers, e de que tamanho, uma cidade consegue sustentar sem comprometer o próprio abastecimento de água?

Challenge 1 · Residência em IA · Instituto Eldorado
Squad: Alan, Ana, Antonio, Charles, Gabriel e Marla · Entrega: 18/12/2026

> Status: projeto em construção, atualizado após a mentoria de 30/11/2026. Os itens marcados com **[a confirmar]** dependem de decisão da equipe ou dos mentores.

## Contexto

Data centers consomem água, principalmente no resfriamento, e as cidades costumam aprová-los sem saber quanto. Em The Dalles (Oregon, EUA), onde o Google opera três campi, a participação do Google na água da cidade cresceu de cerca de 12% (2012) para cerca de um terço (2024), segundo reportagem da OPB com registros da cidade. No nosso cálculo, sobre a captação anual da cidade (12 meses), a participação passou de cerca de 13% (2018) para 24–26% (2023–2025).

Em Eldorado do Sul (RS), a Scala Data Centers prevê a Scala AI City: 1,8 GW de carga já autorizados pelo MME e 5 GW pedidos até 2033. Não há medição pública de água nesse caso.

## Pergunta essencial, challenge e solução

**Pergunta essencial:** qual a capacidade de uma cidade de suportar um ou mais data centers sem comprometer o abastecimento? **[a confirmar a redação final até 2/12]**

**Challenge:** medir a capacidade de suporte hídrico de uma cidade e dizer até que tamanho e eficiência de data center ela comporta.

**Solução:** um modelo de ML que prevê a demanda de água da cidade a partir do clima, da população e da tendência. Somada à água do data center e comparada à capacidade do sistema, essa demanda gera a **ficha técnica da cidade**: até quantos MW, com qual eficiência hídrica (WUE), ela comporta, e em quais meses fica no limite.

**Pergunta-guia do ML:** dado o clima, a população e a tendência, quanta água a cidade vai precisar em cada mês, e quanto sobra para um data center?

Big Idea: meio ambiente e tecnologia, o custo hídrico da infraestrutura da IA.

Analogia usada na mentoria: a cidade é o computador e o data center é o jogo. Em vez de responder "entra ou não entra", o projeto mostra a especificação. Com estas características, o data center "roda"; acima delas, não.

## Restrições do desafio

- O componente que aprende é ML tradicional, sem LLM. LLMs podem ser usados como apoio ao desenvolvimento, não como modelo do projeto.
- Dados próprios ou de terceiros, com refinamento da equipe. Todas as fontes são públicas.
- Equipe de seis pessoas e prazo de entrega em 18/12/2026.

## Como as peças se encaixam

```
Demanda da cidade sem o DC  ← ML (clima, população, tendência)
Demanda do data center      = WUE(clima, resfriamento) × carga de TI (MW) × 24   [m³/dia, com WUE em L/kWh]
Capacidade do sistema       ← dados (direitos de água, tratamento, reservatórios)

Folga = capacidade − (demanda da cidade + demanda do data center), mês a mês
Ficha técnica = maior MW que mantém a folga ≥ 0 (ou ≥ margem de segurança), para cada WUE
```

- **Onde está o ML:** na demanda da cidade, que depende de muitas variáveis cujo peso não conhecemos de antemão.
- **Onde não está:** a água do data center sai de uma fórmula. O WUE entra como parâmetro, não como alvo.

### WUE

WUE (Water Usage Effectiveness) é a água usada pelo data center, em litros, dividida pela energia entregue aos equipamentos de TI, em kWh (ISO/IEC 30134-9). Quanto menor, mais eficiente.

- Usamos o **WUE de site**, que conta só a água usada no local. A água consumida na geração da eletricidade fica fora do escopo e é declarada como limitação.
- Nos nossos dados o WUE não é medido. O **WUE aproximado** do campus River Rd é a água dos hidrômetros dividida pela energia estimada a partir do MW (Epoch AI), supondo carga total. O resultado, ≈ 1,19 L/kWh (mar/2025–fev/2026, de 0,6 a 2,1 ao longo do ano), é um piso.
- O tipo de resfriamento pesa muito mais que o clima: cerca de 0,02 L/kWh nos locais do Google resfriados a ar, contra cerca de 1 L/kWh nos evaporativos (~50×). O clima varia o consumo em 2–3×, com efeito isolado de cerca de +1% por °C.

## Escada de sete perguntas

| Degrau | Pergunta | Papel |
|---|---|---|
| 1 | Quanta água um data center consome? | Dado medido |
| 2 | Quanto isso pesa na água da cidade? | Dado medido |
| 3 | O que faz o consumo do data center variar? | Parâmetro: efeito do clima (% por °C) |
| 4 | Quanta água por unidade de energia (WUE)? | Parâmetro: fórmula água = WUE × energia |
| **5** | **Qual a capacidade de suporte da cidade?** | **Pergunta essencial; modelo de ML principal** |
| 6 | E em Eldorado do Sul? | Exemplo de aplicação da ficha técnica |
| 7 | O que a cidade precisa saber antes de aprovar? | Síntese |

**Pontos de parada:**
- Degrau 5 só com The Dalles = mínimo garantido (responde à pergunta essencial).
- Degrau 5 com validação antes e depois = projeto sólido.
- Degraus 6 e 7 = projeto completo.

## Dados

| Fonte | Uso |
|---|---|
| Hidrômetros da prefeitura de The Dalles (2017–2026, mensal) | Água por campus (Degraus 1–4) |
| Captação da cidade, OWRD (mensal; usamos 1997–2025) | Alvo do modelo; peso do data center na cidade |
| Clima de The Dalles, NOAA (2017–2026, mensal) | Variáveis do modelo; efeito do clima no data center |
| Capacidade em MW e chips, Epoch AI | Energia para o WUE aproximado |
| Relatório ambiental do Google (anual, por local) | Faixas de WUE por tipo de resfriamento |
| Plano Diretor 2006, WMCP 2020; WMCP e Water Master Plan 2025 (a buscar) | Capacidade do sistema de água |
| População (Censo; estimativas anuais) **[a buscar]** | Variável do modelo |
| Clima complementar: umidade, chuva, evapotranspiração **[a buscar]** | Variáveis do modelo |
| Outras cidades, como Council Bluffs (Iowa) **[a buscar]** | Mais dados e validação externa |
| ALRS, FEPAM, DRH/SEMA-RS, SNIS/SINISA, Corsan, INMET **[a buscar]** | Exemplo de Eldorado do Sul |

A captação anterior a 1997 tem dados duvidosos e fica fora. O período 1997–2005 serve de "antes" da cidade sem o Google, cujo primeiro campus abriu em 2006.

### Refinamento feito pela equipe

- 2.189 leituras de 34 medidores agrupadas em 3 campi pelo endereço (original, Taylor Lake e campus novo).
- Cada leitura distribuída pelos dias que cobre e somada por mês do calendário.
- Validação dos totais anuais contra a imprensa (2024: 439 contra 434 milhões de galões) e dos poços do estado contra a auditoria da cidade.
- Correção na série anual da cidade: em jan–jun/2007, a água de Mill Creek foi reportada no registro R13105 e passou a ser incluída.

### Dataset

- **Campi:** 315 linhas (105 meses × 3 campi, nov/2017 a jul/2026), com água por dia, MW (só o campus novo), temperatura e captação da cidade no mês.
- **Cidade (modelo principal):** uma linha por mês desde 1997 (cerca de 340 linhas), com captação, clima, população e tendência. **[em construção]**
- Antes de modelar, a equipe faz o perfil coluna por coluna: tipos, distribuição e faltantes. Para cada lacuna, a regra de tratamento (deixar nulo, imputar ou excluir) fica registrada.

## Modelo de ML e avaliação

**Alvo:** captação (ou demanda) mensal da cidade sem o data center. **[a confirmar até 2/12]**

1. **Linha de base (sem ML):** mesmo mês do ano anterior, ajustado pela tendência.
2. **Regressão linear, com Ridge/Lasso:** modelo principal. A regularização compensa o número pequeno de linhas, e o peso de cada variável fica visível.
3. **Random Forest:** comparação, porque capta efeitos não lineares. Não extrapola além dos valores vistos no treino, por isso não gera a ficha técnica.

**Seleção de variáveis:**
- Correlação e VIF para detectar colinearidade, com PCA se necessário.
- Estudo de ablação: tirar uma variável por vez e medir a piora.
- SHAP, para mostrar o peso de cada variável.

**Avaliação:**
- Divisão no tempo: validação em blocos e um teste final intocado, nos últimos 12 meses. **[a confirmar]**
- Métricas: MAE, MAPE e ganho sobre a linha de base. O modelo só vale se superar a linha de base.
- Intervalos de incerteza, porque meses vizinhos são autocorrelacionados.
- Validação antes e depois:
  - cidade em 1997–2005, sem o Google, contra o período posterior;
  - contrafactual do campus novo: treinado até 2024, o modelo prevê 2025–26 como se o campus não existisse, e a diferença estima o efeito da expansão;
  - outra cidade, se houver dados.

**Teste exploratório já feito (por campus):** regressão em log da água. O MAPE caiu de ~25–29% (só tendência) para ~6,4–6,5% (com temperatura), em validação de blocos de 3 meses. Esse resultado alimenta o parâmetro de clima do Degrau 3.

## Exemplo: Eldorado do Sul

O exemplo **não é uma previsão validada**. O modelo da demanda é treinado em The Dalles, e a ponte para Eldorado é declarada como premissa. A demanda da cidade vem dos dados da Corsan e do SNIS, e a tecnologia de resfriamento ainda não é pública.

| Cenário | Resfriamento | Referência de WUE | Observação |
|---|---|---|---|
| Fechado | Circuito fechado, só carga inicial | Próximo de zero | Promessa da Scala (WUE zero), a verificar no licenciamento |
| Híbrido | Água só nos dias quentes | A definir com os dados dos locais do Google | Usa o clima mensal de Eldorado (INMET) |
| Aberto | Evaporativo, como The Dalles | Cerca de 1 L/kWh (0,6 a 2,1 no River Rd) | Extrapolação de clima seco para clima úmido |

A referência externa é o relatório da subcomissão da ALRS (mar/2026), que estimou de 0,9 (fechado) a 31 (aberto) piscinas olímpicas por dia. Cada cenário é calculado por fase de capacidade (54 MW → 1,8 GW → 5 GW) e comparado à folga do sistema Eldorado–Guaíba. A decisão sobre o tipo de resfriamento sai até 8/12.

## Indicadores

- **Capacidade de suporte:** folga do sistema mês a mês; MW máximo comportado para cada WUE; meses críticos.
- **Impacto na cidade:** participação do data center na água captada; consumo do resto da cidade.
- **Eficiência hídrica:** litros por kWh por local; diferença entre resfriamento a água e a ar.
- **Avaliação do modelo:** MAE e MAPE da demanda; ganho sobre a linha de base; peso das variáveis (SHAP, ablação).
- **Exemplo:** faixa de consumo de Eldorado por tecnologia e fase; equivalente em consumo da população local.

## Stakeholders

- **Quem usa a solução:** prefeituras, companhias de saneamento e órgãos licenciadores (no RS, FEPAM e DRH/SEMA).
- **Quem é afetado:** a população das cidades que recebem data centers (no exemplo, Eldorado do Sul e Guaíba) e os rios e aquíferos de onde a água sai.
- **Quem acompanha:** imprensa, pesquisadores e sociedade civil.

## Limitações

- **Poucas linhas:** cerca de 340 meses na cidade e cerca de 100 por campus, abaixo das 1.000 linhas sugeridas pelos mentores. Mitigação:
  - verificar se as leituras permitem um painel por medidor;
  - buscar outras cidades;
  - usar poucas variáveis com regularização;
  - fazer validação rigorosa.
- Há um único caso com o consumo do próprio data center medido mês a mês (The Dalles). Os dados dos outros locais do Google são anuais.
- O MW é estimado por satélite, supondo carga total, e só existe para o campus novo. Se o MW representar a instalação inteira, e não só a carga de TI, o WUE aproximado tende a ser subestimado. **[verificar]**
- Os medidores podem incluir usos de água que não são de resfriamento. **[verificar]**
- A captação da cidade inclui reservatório (Crow Creek) e aquífero (ASR) e não equivale a consumo. A participação do data center é um piso, e a participação mensal (12% a 53%) não deve ser usada.
- Antes de 2025, só o campus River Rd é de IA confirmada. Antes disso, o correto é falar em "data centers", não em "IA".
- Os resultados indicam associação, não causalidade.
- A água indireta da geração de eletricidade fica fora do escopo.
- Participação e crescimento devem indicar a base de cálculo (captação ou consumo) e o período (ano civil ou hídrico).

## Cronograma

| Etapa | Prazo | Ponto de parada |
|---|---|---|
| Estrutura CBL, variável alvo, pontuação de viabilidade, WBS | até 2/12 | |
| Degraus 1 e 2: ajustes | até 2/12 | |
| 5a: perfil dos dados e novas variáveis | 1 a 5/12 | |
| Degraus 3 e 4: parâmetros (WUE × energia) | até 8/12 | |
| 5b: modelo da demanda da cidade | 3 a 9/12 | |
| 5c: ficha técnica e validação | 9 a 12/12 | Mínimo garantido |
| Degrau 6: Eldorado do Sul (exemplo) | pesquisa já; 9 a 14/12 | |
| Degrau 7: síntese | 12 a 14/12 | Projeto completo |
| Entrega e ensaio | 14 a 18/12 | |

**Plano B:**
- Menos de 1.000 linhas: painel por medidor, mais cidades, Ridge/Lasso e o limite declarado.
- Plano 2025 da cidade não encontrado: premissas de 2020, declaradas.
- Licenciamento de Eldorado indisponível: três cenários de resfriamento, sem escolher um.

## Estado atual

- [x] Fontes oficiais identificadas.
- [x] Dataset dos campi v0: 315 linhas.
- [x] Temperatura preenchida nos meses dos campi (falta out/2024).
- [x] Teste exploratório do efeito do clima por campus.
- [ ] Umidade, chuva, evapotranspiração e população.
- [ ] Capacidade do sistema (WMCP e Water Master Plan 2025).
- [ ] Perfil coluna por coluna e regras de tratamento das lacunas.
- [ ] Dataset da cidade (mensal, desde 1997).
- [ ] Linha de base, regressão (com Ridge/Lasso) e Random Forest treinados.
- [ ] Ablação e SHAP.
- [ ] Ficha técnica de The Dalles e validação antes e depois.
- [ ] Exemplo de Eldorado do Sul.
- [ ] Síntese e checklist para licenciamento.

## Retorno dos mentores (30/11/2026)

1. **Pergunta essencial:** muda para a capacidade de suporte da cidade (o antigo Degrau 5). A pergunta anterior desce para o challenge e a solução.
2. **Regressão como ML:** atende, desde que o ML fique onde o problema é complexo (muitas variáveis da cidade) e mostre quais variáveis pesam. Para a água do data center, a fórmula WUE × energia basta.
3. **Escopo:** o Degrau 5 é o centro do projeto, e Eldorado entra como exemplo.
4. **Dados:** buscar mais dados (ideal: 1.000 linhas ou mais), mais variáveis e outros casos para validar.
5. **Gestão:** pontuar a viabilidade de 1 a 5 em seis critérios, cada membro separadamente, e tirar a média. Os critérios são impacto nas pessoas, stakeholder, disponibilidade de dados, viabilidade em 3 semanas, aprendizado e relevância do ML. Também é preciso detalhar a WBS.

## Histórico: TokenWise

O repositório contém a exploração anterior do grupo, o TokenWise: um recomendador de modelo de IA mais econômico. Ele foi interrompido por prazo, sem falha conceitual identificada. Os arquivos e as instruções de coleta estão preservados em `docs/TOKENWISE.md`. **[mover o conteúdo do README anterior]**

## Referências

- [Prefeitura de The Dalles: Google data centers e leituras de hidrômetros](https://www.thedalles.gov/business/google_data_centers/)
- [OPB (2026): As Google's water demands grow, The Dalles aims to pull more from Mount Hood forest](https://www.opb.org/article/2026/01/15/as-googles-water-demands-grow-the-dalles-aims-to-pull-more-from-mount-hood-forest/)
- [Epoch AI: Frontier AI Data Centers](https://epoch.ai/data/ai-data-centers)
- [OWRD: Water Use Reports, City of The Dalles](https://apps.wrd.state.or.us/apps/wr/wateruse_report)
- [NOAA NCEI: clima mensal, estação USW00024219 (The Dalles)](https://www.ncei.noaa.gov)
- [Lei et al. (2025), Resources, Conservation and Recycling 219](https://doi.org/10.1016/j.resconrec.2025.108310)
- [ISO/IEC 30134-9:2022: Water usage effectiveness (WUE)](https://www.iso.org/standard/77692.html)
- [Scala Data Centers](https://scaladatacenters.com/data-centers/)
