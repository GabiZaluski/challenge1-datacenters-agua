# Roteiro de Apresentação (10 Slides · 7 Minutos) + Roteiro do Vídeo + FAQ

> **PowerPoint final:** [`reports/apresentacao_final_challenge1.pptx`](../reports/apresentacao_final_challenge1.pptx)  
> **Dinâmica oficial (RIA | Challenge 01):** **7 minutos** de apresentação + **7 minutos** de discussão com os mentores (Auditório, 18/12)  
> **Entrega dos slides:** **Quinta-feira (17/12), até o final da manhã**, em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`

---

## Parte 1 — Roteiro de Fala Cronometrado (Slides 01 a 10 · Exatamente 7m00s)

### Slide 01 — Capa *(0:00 – 0:15 · Marla · 15s)*
> "Bom dia/boa tarde! Somos Alan, Antonio, Charles, Gabriel e Marla. Nosso projeto traz uma Ficha Técnica Hídrica da Cidade para transformar anúncios de data centers em MW em vazão, cenários e decisão prática antes que a demanda aperte."

### Slide 02 — O Problema *(0:15 – 0:55 · Marla · 40s)*
> "Partimos do caso real de **Eldorado do Sul** e vimos que a conta da água é sempre local e chega antes do projeto. Hoje existem três travas: outorga, ETA e rede são municipais; o consumo varia muito no verão, então a média anual esconde o mês crítico; e a prefeitura recebe anúncios em MW, não em m³/dia. Nossa analogia resume tudo: **a cidade é o computador, o data center é o jogo pesado, e nós criamos a Ficha Técnica**."

### Slide 03 — A Solução *(0:55 – 1:35 · Marla · 40s)*
> "A solução funciona em quatro passos: entramos com dados públicos locais; aplicamos dois modelos de ML — demanda urbana e fator sazonal do data center; combinamos com cenários físicos de MW e WUE; e entregamos mês crítico, folga e semáforo para a prefeitura. O ponto-chave da arquitetura é esta fórmula: **`Demanda_DC = WUE × MW × 24 × fator sazonal`**. O ML aprende a forma sazonal no calor; o nível absoluto entra pelas premissas físicas do projeto."

### Slide 04 — Dados e Preparação *(1:35 – 2:15 · Alan · 40s)*
> "Todos os dados usados para treinar e validar nossos modelos são **100% reais e públicos — zero dados sintéticos**. Para demanda urbana, reunimos **2.456 meses limpos** de 8 cidades do Oregon (OWRD, NOAA e Censo), separando 520 meses anômalos em auditoria e mantendo The Dalles fora do treino. Para o Modelo 2, harmonizamos **1.723 observações mensais** com clima Open-Meteo — 1.507 na Virgínia, 156 em The Dalles e 60 em Loudoun como validação externa pura. Barrando 19 linhas de reforma e removendo `wue_evaporative`, eliminamos vazamento e circularidade."

### Slide 05 — EDA *(2:15 – 2:55 · Alan · 40s)*
> "Na análise exploratória, a sazonalidade salta aos olhos: em The Dalles, **julho chega a `1,68×`** a média anual, enquanto **janeiro cai para `0,59×`** — uma amplitude de quase **3 vezes**. Mais do que calendário, **o calor domina `94,7%`** da explicação (`hot_days`, temperatura média e máxima). E descobrimos que a Virgínia mistura **3 regimes distintos**: contínuo moderado, verão liga/desliga e plano."

### Slide 06 — Modelos *(2:55 – 3:40 · Gabriel · 45s)*
> "Construímos dois modelos complementares. No **Modelo 1 (demanda urbana)**, o **`RidgeCV`** sobre `log(demanda)` com correção de Duan venceu o `RandomForest` em cidade nunca vista (`Leave-One-City-Out`): **MAE `2.845,9 m³/dia`**, ganho de **`+22,9%` no ano** e **`+29,8%` no verão** sobre o baseline per capita, com margem **P90** cobrindo `91%` a `100%` dos verões em The Dalles. No **Modelo 2 v6 (fator sazonal)**, validado com `GroupKFold` por instalação e holdout externo em Loudoun, separar o regime contínuo derrubou o MAE em Loudoun em **44%** — de `0,4883` para **`0,2726`**."

### Slide 07 — Resultados *(3:40 – 4:20 · Gabriel · 40s)*
> "Neste gráfico comparamos nosso ganho de MAE contra um baseline honesto (a constante `1,0`). O ganho aparece em todos os cenários sazonais: `+24,3%` na Virgínia temporal, `+35,8%` em instalação nova, `+64,3%` em The Dalles, **`+68,3%`** transferindo da Virgínia contínua para The Dalles e **`+37,6%`** na validação externa em Loudoun. E mantemos uma exceção honesta: no **regime plano**, sem sazonalidade climática, a constante `1,0` vence qualquer modelo."

### Slide 08 — Aplicação Prática: The Dalles e Eldorado do Sul *(4:20 – 5:10 · Antonio · 50s)*
> "Aplicando a Ficha Técnica na prática: em **The Dalles** (`9,9 MGD`), com `WUE 1,80`, março suporta `694,8 MW`, mas o **mês crítico (junho)** limita em **`141,8 MW`** — e trocar para `WUE 0,25` eleva esse teto para **`1.021 MW`**.
>
> Já em **Eldorado do Sul**, como não há série mensal pública, fazemos **cenários físicos** sobre dados oficiais (IBGE, SINISA 2024 e PRAE Corsan 2025). E aqui está o maior achado: **manancial não é ETA**. O Lago Guaíba tem `25,27 milhões m³/dia` outorgáveis, mas o **SIGUA** já opera a **`141,9%` do projeto**, com só `1.860 m³` de reservação (~6h30) — ou seja, **0 MW de folga na rede atual**. Para `1.800 MW`, a tecnologia muda o consumo em **36 vezes**: de **`2.160 m³/dia`** (`WUE 0,05`) até **`77.760 m³/dia`** (`WUE 1,80` — `31` piscinas olímpicas por dia, `171%` de todo o SIGUA)."

### Slide 09 — Limitações e Futuro *(5:10 – 5:40 · Charles · 30s)*
> "Declaramos com transparência o que o modelo não resolve: o P90 mensal de The Dalles tem 8–9 observações por mês; no regime plano o clima não explica o consumo; o WUE é premissa contratual; e outorga, ETA e rede são sempre dados locais de engenharia. Nossa ferramenta é de triagem e comparação de cenários. Como próximos passos: integrar séries mensais brasileiras e adotar **MLflow com Model Registry** ao escalar para dezenas de cidades."

### Slide 10 — Demo em Vídeo e Fechamento *(5:40 – 7:00 · Antonio/Charles · 1m20s)*
> *(Disparar o vídeo de `1m15s` gravado do `app.py` e narrar por cima):*
> "Fechamos mostrando a Ficha Técnica funcionando no nosso **dashboard em Streamlit (`app.py`)**, 100% offline e carregando em menos de 2 segundos. Aqui alternamos cenários de WUE em The Dalles vendo o salto no mês crítico, passamos para Eldorado do Sul comparando `WUE 0,05` contra `1,80` frente ao SIGUA e ao Lago Guaíba, e mostramos o **Checklist de 1 página** com semáforo pronto para prefeituras. Obrigado — abrimos para os 7 minutos de discussão!"

---

## Parte 2 — Roteiro de Gravação do Vídeo de Demonstração (1m15s)

Grave a tela em **1080p (Full HD)** com `streamlit run app.py` em tela cheia e insira o `.mp4` (ou link/QR code) no **Slide 10** de `reports/apresentacao_final_challenge1.pptx`:

1. **`0:00 – 0:10`** — Mostrar o título do `app.py` e as 2 abas carregadas instantaneamente (`The Dalles` e `Eldorado do Sul`).
2. **`0:10 – 0:35`** — Aba **The Dalles**: mostrar `WUE 1,80` (`141,8 MW` em junho vs. `694,8 MW` em março) e trocar para `WUE 0,25` (`1.021,2 MW` em junho).
3. **`0:35 – 1:05`** — Aba **Eldorado do Sul**: destacar o banner `CENÁRIO FÍSICO` e o bloco vermelho `SIGUA 141,9% = 0 MW`; comparar `1.800 MW` em `WUE 0,05` (`2.160 m³/dia`, `0,86` piscinas/dia) vs. `WUE 1,80` (`77.760 m³/dia`, `31,1` piscinas/dia, `171,4%` do SIGUA).
4. **`1:05 – 1:15`** — Exibir rapidamente o **Checklist de 1 página** (`docs/checklist_prefeituras.md`) com as 10 perguntas e o semáforo.

---

## Parte 3 — FAQ para os 7 Minutos de Discussão com os Mentores

### 1. "Teve algum dado sintético/criado ou todos os dados são reais?"
> "**Todos os dados de treino e validação são 100% reais e públicos** — zero dados sintéticos. Fizemos apenas transformações padrão de ETL (conversão de unidades e interpolação mensal da população oficial do Censo) e, em Eldorado do Sul, **cenários físicos paramétricos** (`WUE × MW × 24`) explicitamente rotulados como `CENÁRIO FÍSICO (sem ML mensal validado)`."

### 2. "Por que vocês não usaram MLflow no registro de experimentos?"
> "Pelo porte leve dos modelos (`scikit-learn` sobre 1.723–2.456 linhas, rodando em segundos em CPU) e para garantir reprodução **100% offline** sem servidor externo. Garantimos rastreabilidade completa via **Git + artefatos versionados** (`v4 → v5 → v6` em CSV, JSON, Markdown e `.joblib`). Em produção contínua com dezenas de cidades, o MLflow com *Model Registry* é o próximo passo natural."

### 3. "Por que não treinaram um modelo de ML diretamente para Eldorado do Sul?"
> "Porque não existe série mensal pública de consumo urbano em Eldorado (SNIS/SINISA é anual), e transferir o nível absoluto do Oregon (`405–1.117 L/hab/dia`) para o Brasil (`180,7 L/hab/dia`) superestimaria o consumo em 3 a 5 vezes."

### 4. "Por que o erro do Modelo 1 sobe no inverno em The Dalles?"
> "Por causa da **recarga artificial de aquífero (ASR)** no inverno (`dez–fev`), quando a cidade capta água extra para injetar no subsolo. O gargalo real é o **verão crítico (`jun–set`)**, onde a margem P90 alcança `91,2%` a `100%` de cobertura."

### 5. "Por que `RidgeCV` em vez de `RandomForest` no Modelo 1?"
> "Para generalizar em **cidades nunca vistas (`LOCO`)**. O `RandomForest` memoriza no tempo mas piora no `LOCO` (`MAE 3.446` vs. `2.845,9 m³/dia` do `RidgeCV`)."

### 6. "Se o Lago Guaíba tem tanta água livre, qual o problema em Eldorado?"
> "**Manancial ≠ ETA.** O Guaíba tem `25,27 milhões m³/dia` outorgáveis, mas o SIGUA (em Guaíba, que abastece Eldorado) já opera a **`141,9%` do projeto** (`45.360` vs. `31.968 m³/dia`) com só `1.860 m³` de reservação local."

### 7. "Quais as limitações da base da Virgínia?"
> "Falta de MW e tipo de resfriamento por prédio, mistura de 3 regimes sazonais distintos, possível defasagem de data de faturamento e autocorrelação mensal (tratada com `GroupKFold` por `site_id` e validação externa em Loudoun)."

### 8. "Na fórmula `WUE × MW × 24`, não falta dividir por 1.000?"
> "Não — `1 MW = 1.000 kW` e `1 m³ = 1.000 L`, então os dois fatores `1.000` se cancelam (`WUE = 1,0` e `1 MW` = `24 m³/dia`)."

---

## Parte 4 — Checklist de Entrega Oficial (17/12 e 18/12)

- [ ] Inserir o vídeo de `1m15s` (`.mp4` ou link/QR code) no **Slide 10** de `reports/apresentacao_final_challenge1.pptx` e exportar cópia em PDF.
- [ ] **Quinta-feira (17/12) até o final da manhã:** subir em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`.
- [ ] **Compartilhar o repositório GitHub** com os 4 mentores: `@eduardo-riboli`, `@elsner2002`, `@skiereszdiego`, `@scale-richard`.
- [ ] **Ensaio cronometrado** com os 5 integrantes fechando em **≤ 7:00 minutos** (incluindo o vídeo).
- [ ] **Documentação CBL:** anexar versão atualizada se houver alterações.
