# Relatório de validação — fator sazonal (v5)

Gerado automaticamente a partir de `reports/metricas_validacao_v5.csv`.

## Como ler

- **Ganho vs média do mês**: positivo = o modelo supera a média do mesmo mês no treino; negativo = o modelo é pior que esse baseline.
- **MAE** e **RMSE** estão na escala do fator sazonal (1 = média anual da instalação).
- O fator sazonal é relativo a cada instalação; ele não diz nada sobre o nível absoluto de consumo.

## Resultados

### dalles_campus_novo_feats_comuns
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.1422 | 0.2427 | — | 164 | 164 | baseline |
| regressao_linear | 0.1345 | 0.2341 | +5.4% | 164 | 164 | melhor |
| random_forest | 0.1680 | 0.2684 | -18.1% | 164 | 164 | pior |
| baseline_constante_1 | 0.2856 | 0.3493 | -100.8% | 164 | 164 | pior |

### dalles_para_virginia
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.7045 | 0.9603 | — | 164 | 1560 | baseline |
| regressao_linear | 0.7001 | 0.9185 | +0.6% | 164 | 1560 | melhor |
| random_forest | 0.7033 | 0.9331 | +0.2% | 164 | 1560 | melhor |
| baseline_constante_1 | 0.7909 | 1.0831 | -12.3% | 164 | 1560 | pior |

### virginia_instalacao_nova
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.5680 | 0.7711 | — | 1560 | 1560 | baseline |
| regressao_linear | 0.5552 | 0.7651 | +2.3% | 1560 | 1560 | melhor |
| random_forest | 0.5156 | 0.7259 | +9.2% | 1560 | 1560 | melhor |
| baseline_constante_1 | 0.7909 | 1.0831 | -39.2% | 1560 | 1560 | pior |

### virginia_instalacao_nova_feats_comuns
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.5680 | 0.7711 | — | 1560 | 1560 | baseline |
| regressao_linear | 0.6015 | 0.7959 | -5.9% | 1560 | 1560 | pior |
| random_forest | 0.5145 | 0.7265 | +9.4% | 1560 | 1560 | melhor |
| baseline_constante_1 | 0.7909 | 1.0831 | -39.2% | 1560 | 1560 | pior |

### virginia_para_dalles
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.4739 | 0.6239 | — | 1560 | 164 | baseline |
| regressao_linear | 0.4413 | 0.5262 | +6.9% | 1560 | 164 | melhor |
| random_forest | 0.3818 | 0.4685 | +19.4% | 1560 | 164 | melhor |
| baseline_constante_1 | 0.2856 | 0.3493 | +39.7% | 1560 | 164 | melhor |

### virginia_temporal
| Modelo | MAE | RMSE | Ganho vs média do mês | n treino | n teste | Status |
|---|---:|---:|---:|---:|---:|---|
| baseline_media_mes | 0.6239 | 0.8677 | — | 900 | 660 | baseline |
| regressao_linear | 0.5811 | 0.8332 | +6.9% | 900 | 660 | melhor |
| random_forest | 0.6428 | 0.8891 | -3.0% | 900 | 660 | pior |
| baseline_constante_1 | 0.7554 | 1.0555 | -21.1% | 900 | 660 | pior |

## Limitações e leitura

- **Entre climas** (`dalles_para_virginia`, `virginia_para_dalles`): usam apenas temperatura média, temperatura média ao quadrado e precipitação, porque `temperature_max` e `hot_days` têm definições diferentes entre os dois conjuntos. As fontes de clima também diferem (Open-Meteo e NOAA).
- **Instalação nova** (`virginia_instalacao_nova*`, `dalles_campus_novo_feats_comuns`): usa GroupKFold, ou seja, a instalação inteira fica fora do treino em cada fold. Isso responde à pergunta: o modelo aprende a forma sazonal ou só memoriza a instalação?
- **Autocorrelação**: observações mensais da mesma instalação não são independentes. As métricas devem ser lidas com essa cautela, principalmente nas validações temporais.
- **Fator sazonal**: o alvo é água do mês ÷ média anual da própria instalação. Ele remove o efeito de tamanho, mas não captura diferenças de nível entre instalações.
- **WUE e resfriamento**: os valores de WUE do D4 são estimativas, não medições. O tipo de resfriamento é uma premissa de cenário, não um dado observado.

## Próximos passos

1. Se o ganho for negativo em `dalles_para_virginia` e `virginia_para_dalles`, o modelo não transfere bem entre climas e isso deve entrar como limitação no relatório final.
2. Se o ganho for positivo nas validações de instalação nova, o modelo aprende a forma sazonal, não só a instalação.
3. Combinar os resultados com a Ficha Técnica: o fator sazonal entra como multiplicador do consumo médio anual estimado pela fórmula física (WUE × MW × 24).
