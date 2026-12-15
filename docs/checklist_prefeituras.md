# Checklist de 1 página — Data center e água na sua cidade

Use antes de licenciar ou anunciar um data center. O objetivo é separar a capacidade do manancial da capacidade real de abastecimento (ETA, rede e reservação).

## 1. Dados mínimos
- Demanda urbana média e do mês crítico (m³/dia), com série mensal de pelo menos 5 anos.
- População atual e projeção para 10 anos; perdas de rede e reservação disponível.
- Capacidade do manancial (outorga) e capacidade da ETA/rede, registradas separadamente.
- MW do data center, tipo de resfriamento e WUE (L/kWh) informado pelo projeto.

## 2. Perguntas de triagem
1. A demanda urbana do mês crítico está documentada?
2. A capacidade da ETA/rede é conhecida e separada da outorga do manancial?
3. O projeto informa MW e tipo de resfriamento?
4. O WUE é verificado por fabricante, projeto ou contrato?
5. O consumo do data center foi somado à demanda do mês crítico?
6. A folga considera pico, perdas e margem de segurança?
7. Existe plano para seca, racionamento ou restrição de uso?
8. Há medição e divulgação pública do consumo mensal?
9. A outorga cobre a retirada adicional ou exige nova licença?
10. A prefeitura pode condicionar, limitar ou revogar a operação?

## 3. Conta rápida
`Demanda_DC (m³/dia) = WUE (L/kWh) × MW × 24`

`Folga = Capacidade − (Demanda da cidade no P90 + Demanda_DC)`

`MW_max = Folga ÷ (WUE × 24 × fator_sazonal)`

Se a folga for zero ou negativa, não há espaço sem nova fonte, redução de perdas ou mudança de resfriamento.

## 4. Semáforo
- **Verde:** folga maior que 20% no mês crítico; outorga e ETA compatíveis; monitoramento previsto.
- **Amarelo:** folga entre 0% e 20%, ou dados incompletos. Aprovar com condições e revisão anual.
- **Vermelho:** folga menor ou igual a zero, ou ETA acima da capacidade. Não aprovar sem nova fonte ou eficiência.

## 5. Sinais de alerta
- Dizer que “o manancial é grande” e ignorar que a ETA ou a rede é o gargalo.
- Usar a média anual e não o mês crítico.
- Aceitar WUE prometido sem garantia contratual ou medição.
- Não somar o consumo do data center à demanda do mês crítico.
- Não ter série mensal, outorga ou plano de seca documentados.

Complemento: Ficha Técnica do projeto (`reports/ficha_tecnica_resumo.md`). Valores são ordem de grandeza; a decisão final exige projeto e licenciamento locais.
