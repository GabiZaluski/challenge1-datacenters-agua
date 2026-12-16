# Roteiro de Apresentação e FAQ da Banca — Data Centers e Água

> **Objetivo deste documento:** dar a você (e à equipe: Alan, Antonio, Charles, Gabriel e Marla) um roteiro em **linguagem clara, natural e segura** para apresentar o projeto do início ao fim, além de respostas diretas e honestas para todas as perguntas técnicas prováveis da banca.  
> **Tempo total alvo:** `12 a 14 minutos` (mais `5 a 10 minutos` para perguntas).  
> **Slides de referência:** [`docs/apresentacao.md`](apresentacao.md) e [`reports/apresentacao_mentores_data_centers_agua.pptx`](../reports/apresentacao_mentores_data_centers_agua.pptx).

---

## Parte 1 — Roteiro de Fala (Slide a Slide)

### Bloco 1 — Problema e Dados (~2,5 min · Marla)

#### Slide 1 — Capa *(20 s)*
> "Olá a todos! Nós somos o grupo do Challenge 1 — Alan, Antonio, Charles, Gabriel e Marla. O nosso projeto responde a uma pergunta muito atual e muito concreta para prefeituras e licenciadores: quando um data center quer se instalar em uma cidade, o problema é falta de água no manancial ou é gargalo de infraestrutura? E mais importante: como transformar dados públicos e Machine Learning em uma ferramenta prática de decisão?"

#### Slide 2 — O Problema e a Analogia Central *(1 min)*
> "Para deixar a ideia bem clara, a gente gosta de usar uma analogia simples: pense na **cidade como um computador** e no **data center como um jogo pesado**. Antes de instalar o jogo, você olha a ficha técnica para saber se o computador aguenta sem travar. O nosso produto final é exatamente isso: uma **Ficha Técnica Hídrica da Cidade**.
>
> Com ela, respondemos três perguntas: quanta água o data center consome mês a mês; quanto isso pesa junto com o consumo da população no mês mais quente do ano; e quantos megawatts cabem com segurança para cada tipo de resfriamento.
>
> E já adiantando o grande alerta do projeto: a armadilha clássica é olhar para um rio gigante e achar que 'tem água sobrando', esquecendo que quem entrega água tratada na torneira não é o rio — é a Estação de Tratamento, a adutora e os reservatórios."

#### Slide 3 — Base de Dados 100% Real e Auditoria *(1 min)*
> "Um ponto que fazemos questão de deixar transparente logo no início: **nenhum dado sintético foi inventado para treinar ou validar os nossos modelos**. Todos os números vêm de fontes públicas oficiais.
>
> Para aprender como uma cidade consome água, montamos um painel com **2.456 meses limpos de 8 cidades reais do Oregon**, cruzando captação municipal da OWRD, clima da NOAA e população do Censo americano — deixando **The Dalles** completamente separada fora do treino para validação externa. Também auditamos e separamos **520 meses anômalos** em um arquivo à parte, sem apagar nada silenciosamente.
>
> Para os data centers, reunimos **1.723 meses usáveis** de consumo real na Virgínia, em The Dalles e em Loudoun (que ficou 100% fora do treino como teste externo), todos com clima padronizado via Open-Meteo. E, para Eldorado do Sul, montamos um dossiê auditado com IBGE, SINISA 2024, o PRAE da Corsan de abril de 2025 e dados da SEMA."

---

### Bloco 2 — Arquitetura e Modelo 1 (~2,5 min · Alan)

#### Slide 4 — Onde Entra ML e Onde Entra Física *(1 min)*
> "Uma decisão de arquitetura que salvou a honestidade do projeto foi separar o que o Machine Learning consegue aprender do que precisa vir da física e da engenharia local.
>
> O projeto tem três blocos. No **Bloco A**, o Modelo 1 usa ML para estimar a demanda urbana mensal da cidade com uma margem conservadora de segurança (o P90). No **Bloco B**, o Modelo 2 aprende apenas a **forma sazonal** do data center — ou seja, quanto o consumo sobe no calor em relação à média do próprio prédio.
>
> E por que o ML não prevê direto quantos metros cúbicos um data center qualquer vai gastar? Porque as bases públicas não dizem quantos MW tem cada prédio nem qual tecnologia está no contrato. Então o nível absoluto vem da **fórmula física** no **Bloco C**: `WUE × MW × 24 × fator sazonal`. Somando isso à demanda da cidade e comparando com a capacidade real do sistema, chegamos ao `MW máximo`."

#### Slide 5 — Modelo 1: Demanda Urbana (`RidgeCV` + P90) *(1,5 min)*
> "No Modelo 1, treinamos sobre os 2.456 meses das 8 cidades do Oregon para prever a demanda urbana a partir de população e clima.
>
> Aqui aparece um achado bem didático de Machine Learning: quando avaliamos no tempo dentro das mesmas cidades, o `RandomForest` parece melhor. Mas quando fazemos o teste que realmente importa — prever uma **cidade nunca vista** no `Leave-One-City-Out` — a árvore memoriza o perfil das cidades de treino e o erro dispara para `3.446 m³/dia`. Já o **`RidgeCV`** generaliza muito melhor: fica em **`2.845,9 m³/dia`**, superando o baseline per capita em **`+22,9%` no ano** e **`+29,8%` no verão crítico**.
>
> Na validação externa em The Dalles, o erro no verão crítico ficou em torno de **`30%` de MAPE**, e quando aplicamos a margem conservadora **P90**, ela cobriu de **`91,2%` a `100%`** dos meses de verão. No inverno o erro sobe por causa de uma particularidade local de The Dalles — eles injetam água no aquífero (ASR) no inverno —, mas o gargalo real de abastecimento é sempre o verão."

---

### Bloco 3 — Modelo 2 v6 (~3 min · Gabriel)

#### Slide 6 — Modelo 2 v6: Como Foi Construído e O Que Explica a Água *(1 min)*
> "Passando para o Bloco B, chegamos à versão **v6** do Modelo 2 depois de corrigir dois pontos importantes de auditoria: primeiro, barramos **19 linhas de reforma** de um campus de The Dalles em 2025/2026 que antes passavam por um bug de nome; segundo, removemos a variável `wue_evaporative`, que era calculada a partir do próprio clima e criava circularidade.
>
> Também criamos uma versão **puramente climática**, sem variáveis de calendário do Hemisfério Norte (`mes_sin`/`mes_cos`), para que a lógica possa ser transferida ao Hemisfério Sul sem inverter verão e inverno.
>
> E olha o resultado da importância de variáveis: **`hot_days` (42,7%)**, **`temperature_mean` (33,0%)** e **`temperature_max` (19,0%)** somam **94,7%** de tudo o que o modelo usa. O calendário responde por apenas `0,4%`. Ou seja: é o calor que puxa o consumo."

#### Slide 7 — Resultados da v6 e Validação Externa em Loudoun *(1 min)*
> "Na validação, fomos bem rigorosos para não ter vazamento: usamos `GroupKFold` por instalação inteira e deixamos **Loudoun** (60 meses reais) 100% fora do treino.
>
> Os resultados mostram consistência onde há sazonalidade contínua: transferindo da Virgínia contínua para The Dalles, o `RidgeCV` chegou a **MAE `0,0849`** (`+68,3%` sobre assumir consumo constante). E na validação externa em **Loudoun**, o `RandomForest` no regime contínuo atingiu **MAE `0,2726`**, ganhando **`+11,0%`** da média histórica do mês e **`+37,6%`** da constante 1."

#### Slide 8 — O Achado dos Regimes Sazonais (`regime_site`) *(1 min)*
> "Mas talvez a descoberta mais valiosa do Modelo 2 seja esta: a base da Virgínia não é homogênea. Ela mistura três perfis completamente diferentes:
> - locais **contínuos moderados** (como The Dalles e Loudoun, onde o verão é ~2× a 2,7× o inverno);
> - locais **verão liga/desliga** (quase zero no inverno e pico enorme no verão);
> - e locais **planos**, onde o consumo não reage ao calor — e neles, honestamente, a constante `1,0` vence qualquer modelo climático.
>
> Quando a gente misturava os três regimes no treino, o erro em Loudoun era **`0,4883`**. Ao separar apenas o regime contínuo moderado, o erro caiu quase pela metade, para **`0,2726`**. A lição é direta: o regime de resfriamento não é ruído, é uma variável de projeto."

---

### Bloco 4 — Fichas Técnicas (~2,5 min · Antonio)

#### Slide 9 — Ficha Técnica Validada: The Dalles (OR) *(1 min)*
> "Juntando os três blocos, chegamos à **Ficha Técnica**. Primeiro, aplicamos no nosso caso de validação, **The Dalles**, com capacidade reconciliada de `9,9 MGD` (`37.475,6 m³/dia`), demanda urbana no P90 e fator sazonal P90 da v6.
>
> Com resfriamento evaporativo convencional (`WUE 1,80 L/kWh`), no melhor mês (março) caberiam até **`694,8 MW`**. Mas quem manda na segurança hídrica é o **mês crítico — junho**, onde a folga cai e o teto desce para **`141,8 MW`**. Já se o projeto usar tecnologia híbrida eficiente (`WUE 0,25`), o teto no mesmo mês crítico sobe para **`1.021 MW`**. Isso mostra na prática o peso da tecnologia."

#### Slide 10 — Caso Brasil: Eldorado do Sul (RS) *(1,5 min)*
> "Agora trazemos a metodologia para casa: **Eldorado do Sul**, onde está prevista a Scala AI City. Aqui somos 100% transparentes: como não existe série mensal pública de consumo urbano nem especificação contratual do resfriamento, nós **não** fazemos previsão de ML para Eldorado — entregamos **cenários físicos** sobre dados oficiais auditados.
>
> E o achado de engenharia é marcante. O **Lago Guaíba** tem `25,27 milhões de m³/dia` de vazão outorgável, com apenas `13%` comprometida — ou seja, no manancial há água. Mas Eldorado não tem ETA própria; depende do sistema integrado **SIGUA**, em Guaíba, que foi projetado para `31.968 m³/dia` e hoje já opera em **`45.360 m³/dia`** — **`141,9%` da capacidade de projeto**, com apenas `1.860 m³` de reservação local (cerca de 6 horas e meia de consumo).
>
> Olhem a diferença da tecnologia para a fase de **`1.800 MW` autorizados**:
> - Com circuito fechado (`WUE 0,05`), o consumo é de **`2.160 m³/dia`** — menos de 1 piscina olímpica por dia, cerca de `31,4%` do consumo urbano de Eldorado (`6.886 m³/dia`).
> - Com evaporativo convencional (`WUE 1,80`), sobe para **`77.760 m³/dia`** — **31 piscinas olímpicas por dia**, mais de **11 vezes** o consumo de toda a cidade e **`171%`** de tudo o que o SIGUA produz hoje.
>
> Na rede pública atual, portanto, o limite adicional é **zero MW** — qualquer projeto relevante precisa de captação/tratamento próprios ou ampliação estrutural e tecnologia fechada garantida em contrato."

---

### Bloco 5 — Produto, Limitações e Fechamento (~2,5 min · Charles)

#### Slide 11 — Checklist de 1 Página + Dashboard *(1 min)*
> "Para que isso não fique só em código, traduzimos o aprendizado em dois produtos práticos.
>
> O primeiro é o **Checklist de 1 página para prefeituras**: sem jargão de TI, com 10 perguntas objetivas, a conta rápida, um **semáforo** (verde, amarelo e vermelho) e os sinais de alerta que qualquer prefeito ou secretário pode usar antes de assinar um licenciamento.
>
> O segundo é um **dashboard leve em Streamlit (`app.py`)**, 100% offline, que lê os CSVs da Ficha Técnica e permite simular na hora diferentes cenários de MW e WUE para The Dalles e Eldorado do Sul." *(Se houver tempo e tela, mostrar 30 s do `app.py`; se não, usar os prints de backup.)*

#### Slide 12 — Transparência e Limitações *(45 s)*
> "Também fazemos questão de declarar nossas limitações com clareza: o P90 mensal de The Dalles usa 8–9 anos por mês, então é bem conservador; no regime plano o clima não explica o consumo; o WUE é sempre uma premissa que precisa estar amarrada em contrato; e a capacidade de ETA, rede e outorga é sempre um dado local de engenharia, fora do ML."

#### Slide 13 — Conclusão *(45 s)*
> "Se pudermos deixar três mensagens finais, são estas:
> 1. **O gargalo nem sempre é o rio** — em Eldorado do Sul, o problema já está na estação de tratamento e na reservação.
> 2. **A tecnologia de resfriamento muda o consumo em até 36 vezes** para a mesma carga elétrica.
> 3. **Dados abertos + ML bem delimitado + Ficha Técnica** dão ao gestor público um critério objetivo para decidir antes que falte água na torneira.
>
> Muito obrigado! Ficamos abertos às perguntas da banca."

---

## Parte 2 — FAQ da Banca (Perguntas & Respostas Prontas)

### 1. "Teve algum dado criado/sintético ou todos os dados são reais?"
**Resposta clara e direta:**
> "**Todos os dados usados para treinar e validar os nossos modelos são 100% reais e públicos** — não geramos nenhum dado sintético ou artificial para inflar amostra ou simular consumo no treino.
>
> O que fizemos de forma explícita e documentada foi:
> 1. **Transformações padrão de ETL:** interpolação linear mensal da população anual oficial do US Census Bureau e conversão exata de unidades (ex.: milhões de galões para m³/dia pelos dias reais do mês).
> 2. **Cenários físicos paramétricos** (especialmente em Eldorado do Sul): quando calculamos `1.800 MW × WUE × 24`, isso **não** é dado sintético nem previsão de ML — é uma conta física de engenharia com premissas declaradas, sempre rotulada como `CENÁRIO FÍSICO (sem ML mensal validado)`."

---

### 2. "Vocês utilizaram MLflow no projeto? Por quê?"
**Resposta clara e direta:**
> "**Não, não utilizamos MLflow** — e essa foi uma decisão consciente de engenharia para o porte e o prazo deste projeto.
>
> Os nossos modelos são leves (`RidgeCV`, `LinearRegression` e `RandomForestRegressor` em `scikit-learn`), rodando em poucos segundos sobre 1.723 a 2.456 linhas em CPU local. Em vez de subir um servidor de tracking externo que complicaria a reprodução offline pela banca ou por técnicos de prefeitura, garantimos **rastreabilidade completa via Git + artefatos versionados**: cada versão do pipeline (`v4`, `v5`, `v6`) salva automaticamente suas métricas em CSV, auditoria em JSON, relatórios em Markdown e os modelos serializados em `.joblib` dentro de `reports/`.
>
> Se esse projeto evoluir para produção contínua — recebendo dados mensais de dezenas de cidades com retreinamento agendado, busca extensa de hiperparâmetros e gestão de versões em *Model Registry* — aí sim o MLflow entra como próximo passo natural."

---

### 3. "Por que vocês não treinaram um modelo de ML diretamente para Eldorado do Sul?"
**Resposta clara e direta:**
> "Por dois motivos objetivos:
> 1. **Falta de série mensal pública:** os dados oficiais brasileiros disponíveis (SNIS/SINISA) para Eldorado do Sul são anuais, não mensais — não existe histórico mensal público de consumo urbano nem de um data center operando lá.
> 2. **Transferência de nível entre países seria inválida:** as cidades do Oregon têm consumo mediano entre `405` e `1.117 L/hab/dia`, enquanto Eldorado do Sul está em `180,7 L/hab/dia`. Jogar o nível do Oregon direto no Brasil superestimaria a demanda em 3 a 5 vezes. Por isso, mantivemos a honestidade técnica: em Eldorado do Sul usamos **cenários físicos** ancorados nos dados oficiais locais (IBGE, SINISA 2024 e PRAE Corsan 2025)."

---

### 4. "Por que o erro do Modelo 1 sobe tanto no inverno em The Dalles?"
**Resposta clara e direta:**
> "Porque The Dalles opera um programa de **recarga artificial de aquífero (ASR — Aquifer Storage and Recovery)** no inverno (`dez–fev`): a cidade capta água a mais quando o rio está cheio para injetar no subsolo e usar depois. Como o modelo foi treinado apenas com clima e população, ele não tem como adivinhar uma operação artificial de recarga. Por sorte, o gargalo real de abastecimento é o **verão crítico (`jun–set`)**, onde o modelo performa de forma consistente (MAPE `~30%` e cobertura P90 de `91,2%` a `100%`)."

---

### 5. "Por que vocês escolheram `RidgeCV` em vez de `RandomForest` no Modelo 1?"
**Resposta clara e direta:**
> "Porque o nosso objetivo é **generalizar para cidades nunca vistas**, não apenas prever o próximo mês das mesmas cidades. No teste temporal dentro das 8 cidades de treino, o `RandomForest` tem MAE menor (`1.354` vs. `2.139 m³/dia`), mas quando tiramos uma cidade inteira do treino (`Leave-One-City-Out`), a árvore memoriza o perfil de treino e o MAE pula para `3.446 m³/dia`, enquanto o `RidgeCV` mantém `2.845,9 m³/dia` (`+22,9%` sobre o baseline per capita no ano e `+29,8%` no verão). Além disso, o `RidgeCV` é interpretável, estável e extrapola de forma suave."

---

### 6. "Se o Lago Guaíba tem tanta água livre, qual é o problema em Eldorado do Sul?"
**Resposta clara e direta:**
> "**Manancial não é Estação de Tratamento (ETA).** O Lago Guaíba tem `25,27 milhões de m³/dia` outorgáveis (só `13%` comprometida), então não falta água bruta no lago. O problema é que Eldorado do Sul não tem ETA própria e depende do **SIGUA** (em Guaíba), que foi projetado para `31.968 m³/dia` (`370 L/s`) e hoje já opera em `45.360 m³/dia` (`525 L/s` — **`141,9%` do projeto**), com apenas `1.860 m³` de reservação local (~6,5 horas de consumo). Ou seja, **não há folga na rede pública atual** — um grande empreendimento não pode simplesmente 'plugar' na rede da cidade sem infraestrutura própria ou ampliação prévia."

---

### 7. "Quais são as limitações dos dados da Virgínia no Modelo 2?"
**Resposta clara e direta:**
> "São quatro limitações que declaramos abertamente:
> 1. **Sem MW e sem tipo de resfriamento por instalação:** sabemos quanta água cada prédio gastou, mas não o porte elétrico nem a tecnologia em contrato; por isso `regime_site` descreve o padrão observado na água, não a tecnologia confirmada.
> 2. **Três regimes muito diferentes misturados** (`continuo_moderado`, `verao_liga_desliga` e `plano`): misturá-los no treino piora muito o erro; no regime `plano`, o clima não explica o consumo.
> 3. **Datas de faturamento:** o mês da fatura pode ter pequena defasagem em relação ao mês exato do consumo.
> 4. **Autocorrelação mensal:** meses da mesma instalação não são independentes — por isso validamos sempre com `GroupKFold` por instalação inteira (`site_id`) e com Loudoun 100% fora do treino."

---

### 8. "Na fórmula `WUE × MW × 24`, não falta dividir por 1.000?"
**Resposta clara e direta:**
> "Não, os dois fatores `1.000` se cancelam exatamente! `WUE` está em `L/kWh`. Como `1 MW = 1.000 kW` e `1 m³ = 1.000 L`, temos `(L/kWh) × (1.000 kW) × 24 h = 24.000 L/dia ÷ 1.000 L/m³ = 24 m³/dia`. Teste rápido: `WUE = 1,0 L/kWh` e `1 MW` dão exatamente `24 m³/dia`."

---

## Parte 3 — Checklist Final de Ensaio e Entrega (18/12/2026 · Issue #10)

- [ ] Realizar pelo menos **1 ensaio geral cronometrado** com os 5 integrantes (Alan, Antonio, Charles, Gabriel e Marla), garantindo que o tempo total fique entre **12 e 14 minutos**.
- [ ] Alinhar o FAQ da Parte 2 entre todos os membros para evitar qualquer contradição na hora das perguntas.
- [ ] Conferir se todos os números dos slides batem 100% com `reports/relatorio_modelo1_cidades.md`, `reports/relatorio_validacao_v6.md`, `reports/ficha_the_dalles.csv` e `reports/ficha_eldorado.csv`.
- [ ] Garantir o **Plano B offline** pronto:
  - Deck salvo em `.pptx` (`reports/apresentacao_mentores_data_centers_agua.pptx`) e exportado em `.pdf`.
  - Prints de backup em alta resolução disponíveis em `reports/figuras/backup_apresentacao/` (`backup_tabela_the_dalles.png` e `backup_tabela_eldorado.png`) e figuras finais (`ficha_the_dalles_capacidade_e_mw.png`, `ficha_eldorado_sigua_vs_guaiba.png`).
  - `streamlit run app.py` testado localmente antes da apresentação (carrega em `< 2s`, 100% offline).
- [ ] Repositório GitHub 100% sincronizado com a última versão antes da entrega em **18/12/2026**.
