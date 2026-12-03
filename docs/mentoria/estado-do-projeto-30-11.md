# Estado do projeto: Data centers e água (30/11/2026)

Substitui o estado de 28/11. Ler junto com: plano-fases-28-11.md (plano pela escada, atualizado em 29/11), guia-modelo-ml-regressao.md, teste-sinal-clima-28-11.md e the-dalles-qual-campus-e-ia.md.

## Essential question
Como a instalação de data centers afeta o uso de água de uma cidade, e como estimar esse impacto antes de um novo data center ser construído?
Caso medido: The Dalles (Oregon, 3 campi do Google). Aplicação: Eldorado do Sul (Scala AI City), em cenários.

## Estrutura: a escada de perguntas (objetivo final = Degrau 7)
| Degrau | Pergunta | Status |
|---|---|---|
| 1 | Quanta água um data center consome? | ✅ |
| 2 | Quanto isso pesa na água da cidade? | ✅ (ressalvas) |
| 3 | O que faz o consumo variar? | ✅ explorado; pipeline do modelo a construir |
| 4 | Quanto um data center de IA gasta por unidade de energia, e o que muda isso? | 🟡 |
| 5 | A cidade aguenta o crescimento? | 🟡 premissas a revisar |
| 6 | Quanto consumiria o data center de Eldorado do Sul? | ⬜ pesquisa a começar; decisão sobre o resfriamento até 8/12 |
| 7 | O que uma cidade precisa saber antes de aprovar um data center? | ⬜ |
Pontos de parada: 3 = mínimo; 5 = sólido; 7 = completo. Entrega em 18/12.

## Achados até 30/11
- Google: 173 → 407 milhões de galões/ano (ano hídrico 2018 → 2024); 551 em 2025.
- Participação na captação da cidade (12 meses): ~13% (2018) → ~24–26% (2023–2025). Mensal varia 12–53% por armazenamento (reservatório Crow Creek, ASR): não usar.
- Só o River Rd (3500 River Rd, dez/2024) é IA confirmada (Epoch: TPU v5p/v6e/v7, 154 MW, torre evaporativa). Taylor Lake e Columbia Rd: uso não divulgado. Antes de 2025, falar em "data centers", não "IA".
- Sazonalidade: ano típico (Columbia Rd 2020–2022) verão ≈ 2,2× inverno; R² = 0,95 com a temperatura máxima (exponencial). Associação; efeito isolado do calor (anomalia) ≈ +1%/°C (t = 3,3 Columbia; 1,7 Taylor).
- Teste de modelos (regressão linear em log da água, validação em blocos de 3 meses): MAPE só tendência ~25–29% → + mês ~6–7% → + anomalia ~igual → temperatura no lugar do mês ~6,4–6,5%. Decisão: modelo final usa temperatura (não o mês), para poder transferir a Eldorado.
- WUE aproximado do River Rd (mar/2025–fev/2026, 77 MW, carga total): ≈ 1,19 L/kWh — é um piso (energia real desconhecida). Mensal: 0,6–2,1 L/kWh.
- Tipo de resfriamento pesa ~50× (a ar ~0,02 L/kWh; evaporativo ~1) — mais que o clima (~2–3×).
- Eldorado: Scala promete WUE zero (sistema fechado, só carga inicial); 1,8 GW autorizado pelo MME; 5 GW pedidos até 2033; relatório da subcomissão da ALRS: 0,9 piscina olímpica/dia (fechado) a 31 (aberto).

## Correções e pendências nos dados
- **Serie_anual_cidade, coluna B:** incluir s_fk_mill_cr_R13105 (coluna K da Captacao_OWRD). Em jan–jun/2007 a água de Mill Creek foi reportada nesse registro (substituição, não duplicata); WY2007 sobe de 1.807,85 para ~2.055,1. Charles já corrigiu a fórmula na cópia dele; ajustar a nota do rodapé.
- Conferir a qual campus pertence o 231 Steelhead Way.
- Participacao_cidade: sinalizar a coluna "Participação no mês" como diagnóstico, não resultado.
- Umidade (NOAA horário) e população (Censo) ainda faltam; out/2024 sem clima.
- WMCP 2025 e Water Master Plan 2025 a buscar (Degrau 5).

## Modos de trabalho
- **Squad:** código com apoio de IA é aceito; o modelo não pode ser uma LLM.
- **Estudo individual do Charles:** sem código pronto da IA; explicação + revisão; números do squad como gabarito.
- Progresso do estudo: Degraus 1, 2 e 3 estudados em detalhe (planilhas, fórmulas, ano hídrico, somas móveis, gráfico de sazonalidade no Excel, causalidade, tendência, teste dos modelos); Degrau 4 iniciado (L/kWh, WUE).

## Arquivos
- Planilha: dados_projeto_datacenters_agua_v3.xlsx (clima preenchido). A cópia do Charles tem edições próprias (comentários nos cabeçalhos, correção do R13105, aba Sazonalidade com gráficos): **reenviar essa cópia** num chat novo.
- dataset_the_dalles_v1.csv; resultado_teste_clima_the_dalles.xlsx.
- Slides (14 + 7 de apêndice da versão de 27/11): https://claude.ai/artifact/5nYHKxXT4K5uS7t9bw674o — estrutura: gancho → essential question → escada → base de dados → um slide por degrau → cronograma → perguntas aos mentores.

## Próximos passos
1. Apresentação do esqueleto (30/11) e registrar o retorno dos mentores (3 perguntas: essential question; regressão atende ao ML?; parar no Degrau 5 é aceitável?).
2. Degrau 6: buscar o relatório da ALRS e o licenciamento FEPAM/outorga DRH.
3. Squad: montar o repositório e o pipeline do modelo (guia-modelo-ml-regressao.md).
4. Estudo do Charles: continuar no Degrau 4.
