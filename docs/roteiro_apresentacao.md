# Roteiro de Apresentação (7 Minutos) + Roteiro do Vídeo + FAQ da Banca

> **Dinâmica Oficial (RIA | Challenge 01):**
> - **Apresentação:** **7 minutos cravados** (Auditório, sexta-feira 18/12)
> - **Discussão / Feedback com mentores:** **7 minutos** logo após a fala
> - **Entrega dos slides:** **Quinta-feira (17/12), até o final da manhã**, em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`
> - **Slides de referência:** [`docs/apresentacao.md`](apresentacao.md)

---

## Parte 1 — Roteiro de Fala Cronometrado (Exatamente 7m00s)

> **Dica de ritmo:** em 7 minutos, cada frase conta. Fale com calma e naturalidade, sem ler de cabeça baixa, respeitando as marcações de tempo entre parênteses.

### Slide 1 — Capa *(0:00 – 0:15 · Marla · 15s)*
> "Bom dia/boa tarde a todos! Somos Alan, Antonio, Charles, Gabriel e Marla. Nosso projeto responde a uma pergunta cada vez mais urgente para prefeituras e licenciadores: quando um data center chega a uma cidade, o limite é a água no manancial ou é a infraestrutura de abastecimento?"

### Slide 2 — Problema, Origem e Solução *(0:15 – 1:10 · Marla · 55s)*
> "A gente começou investigando o debate real da **Scala AI City em Eldorado do Sul**, aqui no Rio Grande do Sul, e logo percebeu um problema maior: **nenhuma prefeitura tem uma régua simples e objetiva** para responder se um data center cabe na cidade sem comprometer o abastecimento no verão. A armadilha comum é olhar só para o tamanho do rio e esquecer a Estação de Tratamento, a rede e os reservatórios.
>
> Para resolver isso, usamos uma analogia simples: **a cidade é o computador, o data center é o jogo pesado, e o nosso produto é a Ficha Técnica**. Nós mitigamos esse problema entregando uma metodologia replicável com três produtos: a **Ficha Técnica quantitativa** (quantos MW cabem no mês crítico), um **dashboard interativo offline** e um **checklist de 1 página** com semáforo para gestores públicos."

### Slide 3 — Dados, Coleta e Preparação *(1:10 – 2:00 · Alan · 50s)*
> "Um ponto central do nosso trabalho: **100% dos dados de treino e validação são reais e públicos — nenhum dado sintético foi inventado**.
>
> Para modelar a demanda urbana, integramos captação mensal da OWRD, clima da NOAA e população do Censo americano para **8 cidades limpas do Oregon**, chegando a **2.456 meses limpos**. Convertemos unidades linha a linha pelos dias reais de cada mês e separamos **520 meses anômalos** em um arquivo de auditoria, sem apagar nada silenciosamente. **The Dalles** ficou 100% fora do treino para validação externa, preservando como `NaN` os 142 meses sem hidrômetro público.
>
> Para data centers, harmonizamos clima via Open-Meteo em **1.723 meses usáveis** da Virgínia, The Dalles e Loudoun (que ficou 100% fora do treino), barramos **19 linhas de reforma** de um campus e removemos `wue_evaporative` para eliminar circularidade. Em Eldorado do Sul, onde não há série mensal pública, reunimos IBGE, SINISA 2024, PRAE Corsan 2025 e SEMA para cenários físicos."

### Slide 4 — Principais Achados da EDA *(2:00 – 2:45 · Alan · 45s)*
> "Três descobertas da nossa EDA guiaram toda a engenharia do projeto:
>
> Primeiro: **o calor domina o consumo de água** — `hot_days`, temperatura média e máxima somam **94,7%** da importância, enquanto o calendário responde por apenas `0,4%`.
>
> Segundo: **a Virgínia mistura 3 perfis totalmente diferentes** — locais contínuos moderados (iguais a The Dalles e Loudoun), locais que só usam água no verão e locais planos que não reagem ao calor.
>
> Terceiro: em **Eldorado do Sul**, o Lago Guaíba tem `25,27 milhões de m³/dia` outorgáveis (só `13%` comprometida), mas a rede pública atual — o **SIGUA** — já opera a **`141,9%` da capacidade de projeto**, com apenas `1.860 m³` de reservação local (~6h30 de água)."

### Slide 5 — Arquitetura, Modelos Testados e Estratégia de Validação *(2:45 – 3:35 · Gabriel · 50s)*
> "Por isso separamos a arquitetura em 3 blocos: o **Modelo 1** prevê a demanda urbana mensal com margem de segurança **P90**; o **Modelo 2 (v6)** aprende apenas a **forma sazonal** do data center (quanto sobe no calor em relação à média anual), inclusive em uma versão puramente climática para transferência ao Hemisfério Sul; e o **Bloco C** aplica a fórmula física `WUE × MW × 24 × fator sazonal` para calcular a folga e o `MW máximo`.
>
> Comparamos baselines (`constante 1`, `média do mês`, `per capita`), `LinearRegression`, `RidgeCV` e `RandomForest`, sempre sem vazamento: `TimeSeriesSplit` em meses únicos, **`Leave-One-City-Out`** para cidade nunca vista, **`GroupKFold` por instalação** e validação externa pura em The Dalles e Loudoun."

### Slide 6 — Resultados da Experimentação *(3:35 – 4:30 · Gabriel · 55s)*
> "Os resultados trouxeram duas lições fortes de experimentação:
>
> No **Modelo 1**, o `RandomForest` parecia melhor no teste temporal dentro das mesmas cidades, mas ao testar em uma **cidade nunca vista (`LOCO`)**, ele memorizou e piorou para `3.446 m³/dia`. O **`RidgeCV`** generalizou muito melhor: **MAE `2.845,9 m³/dia`**, ganhando **`+22,9%` no ano** e **`+29,8%` no verão crítico** sobre o baseline. Em The Dalles (externo), a margem **P90** cobriu de **`91,2%` a `100%`** dos meses de verão.
>
> No **Modelo 2 v6**, separar o regime operacional fez toda a diferença: transferindo da Virgínia contínua para The Dalles, o `RidgeCV` atingiu **MAE `0,0849`** (`+68,3%` vs. constante 1). E em **Loudoun (60 meses externos)**, treinar misturando os 3 regimes dava MAE `0,4883`; ao isolar o regime contínuo moderado, o erro caiu **44%**, para **`0,2726`** (`+11,0%` sobre a média do mês)."

### Slide 7 — Demonstração em Vídeo (`app.py` + Resultados) *(4:30 – 5:50 · Antonio · 1m20s)*
> *(Disparar o vídeo gravado de ~1m15s e narrar por cima ou deixar com áudio limpo):*
>
> "Aqui vemos nossa solução rodando na prática no **dashboard em Streamlit (`app.py`)**, que carrega em menos de 2 segundos, 100% offline sobre os resultados da Ficha Técnica.
>
> Na **Aba 1 (The Dalles)**, com capacidade de `9,9 MGD`, vemos que em resfriamento evaporativo (`WUE 1,80`), o mês crítico — **junho** — limita o sistema em **`141,8 MW`**, contra `694,8 MW` em março. Mas ao trocar o seletor para tecnologia híbrida eficiente (`WUE 0,25`), o teto no mês crítico salta para **`1.021 MW`**.
>
> Na **Aba 2 (Eldorado do Sul)** — com o aviso explícito de **cenário físico, sem ML mensal** —, simulando os **`1.800 MW`** autorizados: com circuito fechado (`WUE 0,05`), o consumo é `2.160 m³/dia` (`0,86` piscinas olímpicas/dia, `31%` do consumo da cidade). Já com evaporativo (`WUE 1,80`), explode para **`77.760 m³/dia`** — **31 piscinas por dia**, `171%` de tudo o que o SIGUA produz hoje. Como o SIGUA já está em `141,9%`, o limite adicional na rede pública é **zero MW**. E fechamos mostrando o **Checklist de 1 página** com semáforo pronto para prefeituras."

### Slide 8 — Limitações, Melhorias Futuras e Conclusão *(5:50 – 6:20 → 7:00 com margem · Charles · 30s–40s)*
> "Como limitações declaradas: as bases da Virgínia não informam MW nem tecnologia contratual; no regime plano o clima não explica o consumo; e Eldorado não possui série mensal pública. Como próximos passos, planejamos integrar séries mensais de concessionárias brasileiras e adotar **MLflow com Model Registry** quando o pipeline escalar para retreinamento contínuo em dezenas de cidades.
>
> A mensagem que fica é direta: **o gargalo nem sempre é o rio, a tecnologia muda o consumo em até 36 vezes, e a Ficha Técnica transforma dados públicos em decisão segura.** Obrigado — abrimos para os 7 minutos de discussão!"

---

## Parte 2 — Roteiro de Gravação do Vídeo de Demonstração (1m15s)

Grave a tela em **1080p (Full HD)** com o `streamlit run app.py` aberto em tela cheia (sem abas pessoais ou notificações):

1. **`0:00 – 0:10`** — Mostrar o título do `app.py` e as 2 abas carregadas instantaneamente (`The Dalles` e `Eldorado do Sul`).
2. **`0:10 – 0:35`** — Na aba **The Dalles**:
   - Mostrar o padrão `WUE 1,80 L/kWh` (destacar `141,8 MW` em junho vs. `694,8 MW` em março e os dois gráficos).
   - Trocar o seletor para `WUE 0,25 L/kWh` e mostrar o teto crítico subir para `1.021,2 MW`.
3. **`0:35 – 1:05`** — Clicar na aba **Eldorado do Sul**:
   - Apontar o banner amarelo `CENÁRIO FÍSICO (sem ML mensal validado)` e o bloco vermelho `SIGUA 141,9% = 0 MW`.
   - Deixar em `1.800 MW` + `WUE 0,05` (`2.160 m³/dia`, `0,86` piscinas/dia) e depois trocar para `WUE 1,80` (`77.760 m³/dia`, `31,1` piscinas/dia, `171,4%` do SIGUA), passando o mouse pelo gráfico logarítmico `SIGUA vs. Lago Guaíba`.
4. **`1:05 – 1:15`** — Mostrar rapidamente o PDF/Markdown do **Checklist de 1 página** (`docs/checklist_prefeituras.md`) destacando as 10 perguntas e o semáforo.

---

## Parte 3 — FAQ para os 7 Minutos de Discussão com os Mentores

### 1. "Teve algum dado sintético/criado ou todos os dados são reais?"
> "**Todos os dados de treino e validação são 100% reais e públicos** — zero dados sintéticos. O que fizemos foram transformações determinísticas de ETL (conversão de unidades e interpolação linear mensal da população anual oficial do Censo) e, em Eldorado do Sul, **simulações físicas paramétricas** (`WUE × MW × 24`) sempre rotuladas como `CENÁRIO FÍSICO (sem ML mensal validado)`."

### 2. "Por que vocês não usaram MLflow no registro de experimentos?"
> "Pelo porte leve dos modelos (`scikit-learn` sobre 1.723–2.456 linhas, rodando em segundos em CPU) e para garantir reprodução **100% offline** sem servidor de tracking externo. Toda a rastreabilidade foi versionada via **Git + artefatos em disco** (`v4 → v5 → v6` em CSV, JSON, Markdown e `.joblib`). Em produção contínua com dezenas de cidades e retreinamento recorrente, o MLflow com *Model Registry* é o nosso primeiro próximo passo."

### 3. "Por que não treinaram um modelo de ML diretamente para Eldorado do Sul?"
> "Por dois motivos: não existe série mensal pública de consumo urbano em Eldorado (SNIS/SINISA é anual), e transferir nível absoluto do Oregon (`405–1.117 L/hab/dia`) para o Brasil (`180,7 L/hab/dia`) superestimaria o consumo em 3 a 5 vezes. Por honestidade técnica, usamos cenários físicos ancorados nos dados oficiais locais."

### 4. "Por que o erro do Modelo 1 sobe no inverno em The Dalles?"
> "Por causa da **recarga artificial de aquífero (ASR)** no inverno (`dez–fev`), quando a cidade capta água extra para injetar no subsolo. Como o gargalo real é o **verão crítico (`jun–set`)**, avaliamos e calibramos a margem P90 nesse período, atingindo `91,2%` a `100%` de cobertura."

### 5. "Por que `RidgeCV` em vez de `RandomForest` no Modelo 1?"
> "Porque o objetivo é generalizar para **cidades nunca vistas (`LOCO`)**. A árvore memoriza as cidades de treino (melhor no temporal, pior no `LOCO`: `MAE 3.446` vs. `2.845,9 m³/dia` do `RidgeCV`)."

### 6. "Se o Lago Guaíba tem tanta água livre, qual o problema em Eldorado?"
> "**Manancial ≠ ETA.** O Guaíba tem `25,27 milhões m³/dia` outorgáveis, mas Eldorado não tem ETA própria e depende do SIGUA (em Guaíba), que já opera a **`141,9%` do projeto** (`45.360` vs. `31.968 m³/dia`) com só `1.860 m³` de reservação local."

### 7. "Quais as limitações da base da Virgínia?"
> "Falta de MW e tipo de resfriamento por prédio (`regime_site` descreve o padrão observado na água, não contrato), mistura de 3 regimes distintos, possível defasagem de data de faturamento e autocorrelação mensal (tratada com `GroupKFold` por `site_id` e validação externa em Loudoun)."

### 8. "Na fórmula `WUE × MW × 24`, não falta dividir por 1.000?"
> "Não — `1 MW = 1.000 kW` e `1 m³ = 1.000 L`, então os dois fatores `1.000` se cancelam (`WUE = 1,0` e `1 MW` = `24 m³/dia`)."

---

## Parte 4 — Checklist de Entrega Oficial (17/12 e 18/12)

- [ ] **Quinta-feira (17/12) até o final da manhã:** subir a apresentação final (PPTX + PDF + vídeo de 1m15s) em `2_First Challenge > Grupos > Grupo [número] > "Apresentação Final"`.
- [ ] **Compartilhar o repositório GitHub** com os 4 mentores: `@eduardo-riboli`, `@elsner2002`, `@skiereszdiego`, `@scale-richard`.
- [ ] **Ensaio cronometrado** com os 5 integrantes garantindo **≤ 7:00 minutos** (incluindo o vídeo de 1m15s!).
- [ ] **Documentação CBL:** anexar versão atualizada caso tenha havido alterações.
- [ ] **Backup offline:** levar slides em PDF + PPTX + vídeo em `.mp4` + prints em `reports/figuras/backup_apresentacao/`.
