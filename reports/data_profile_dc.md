# Relatorio de qualidade — tabela do Modelo 2 (data centers)

Gerado automaticamente por `src/preparar_modelo2.py`. Tabela: `data/processed/panel_datacenters_sazonal.csv`.

## 1. Resumo

| grupo | locais | linhas | linhas_usaveis | locais_com_linha_usavel | local_anos_usaveis |
|---|---|---|---|---|---|
| loudoun_agregado | 1 | 60 | 60 | 1 | 5 |
| the_dalles | 3 | 315 | 156 | 2 | 13 |
| virginia_pw | 68 | 2109 | 1507 | 54 | 127 |

**Total: 2484 linhas, 1723 usaveis** (1663 para treino, 60 para validacao externa).

## 2. Clima padronizado (Open-Meteo) e prova de que a agregacao e a mesma da D4

The Dalles e Loudoun usavam NOAA/IEM, com `temperature_max` e `hot_days` definidos de outro jeito. Agora todos usam Open-Meteo com as definicoes da D4 (media das medias, maximo absoluto, soma da chuva, dias com Tmax >= 30 C). Teste: reproduzir a D4 para um local conhecido (abr-ago/2025):

| variavel | meses_comparados | dif_max_abs |
|---|---|---|
| temperature_mean | 5 | 0.003 |
| temperature_max | 5 | 0.047 |
| temperature_min | 5 | 0.044 |
| precipitation_sum | 5 | 0.0 |
| hot_days | 5 | 0.0 |

`dif_max_abs` proximo de zero = a agregacao coincide com a planilha.

## 3. Linhas excluidas (marcadas, nao apagadas)

| grupo | zero | ano_incompleto | rampa | reforma | intervalo_irregular | mudanca_de_nivel | clima_faltante |
|---|---|---|---|---|---|---|---|
| loudoun_agregado | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| the_dalles | 78 | 111 | 48 | 19 | 0 | 0 | 0 |
| virginia_pw | 102 | 549 | 0 | 0 | 20 | 36 | 0 |

Uma linha pode ter mais de um flag. `motivo_exclusao` lista todos. `ano_incompleto` = local-ano com menos de 12 meses validos (sem fator sazonal). `mudanca_de_nivel` = media anual mais que dobra/cai ao dobro entre anos completos vizinhos. A variacao anual tipica e menor (tabela abaixo), entao cortes mais apertados descartam dado demais (teste feito na preparacao: um corte de 30% excluia 46% das linhas da Virginia).

Variacao anual da media de agua (|ano a ano|), por local-ano com fator:

| grupo | count | 50% | 90% | max |
|---|---|---|---|---|
| loudoun_agregado | 5 | 0.33 | 0.33 | 0.33 |
| the_dalles | 16 | 0.23 | 0.72 | 0.73 |
| virginia_pw | 118 | 0.41 | 0.69 | 12.37 |

## 4. Regime sazonal dos locais (descricao, nao filtro)

Razao verao/inverno = agua media jun-ago / dez-fev. `plano` < 1.25; `continuo_moderado` entre 1.25 e 6.0; `verao_liga_desliga` > 6.0 (agua quase so no verao). Anos de rampa e de reforma nao entram no calculo.

| grupo | regime_site | locais | razao_mediana |
|---|---|---|---|
| loudoun_agregado | continuo_moderado | 1 | 2.68 |
| the_dalles | continuo_moderado | 2 | 2.02 |
| virginia_pw | continuo_moderado | 10 | 2.06 |
| virginia_pw | plano | 14 | 0.67 |
| virginia_pw | verao_liga_desliga | 31 | 90.03 |

Linhas usaveis por regime:

| grupo | regime_site | linhas_usaveis |
|---|---|---|
| loudoun_agregado | continuo_moderado | 60 |
| the_dalles | continuo_moderado | 156 |
| virginia_pw | continuo_moderado | 226 |
| virginia_pw | plano | 307 |
| virginia_pw | verao_liga_desliga | 974 |

**Estabilidade:** dos 46 locais com 2 ou mais anos completos, 39 (85%) mantem o mesmo regime em todos os anos.

## 5. Quanto o clima explica o fator sazonal (linhas usaveis, correlacao de Pearson)

| grupo | regime_site | temperature_mean | temperature_max | hot_days | precipitation_sum | linhas |
|---|---|---|---|---|---|---|
| loudoun_agregado | continuo_moderado | 0.77 | 0.68 | 0.63 | 0.37 | 60 |
| the_dalles | continuo_moderado | 0.91 | 0.88 | 0.88 | -0.64 | 156 |
| virginia_pw | continuo_moderado | 0.48 | 0.44 | 0.47 | 0.21 | 226 |
| virginia_pw | plano | -0.18 | -0.16 | -0.11 | -0.08 | 307 |
| virginia_pw | verao_liga_desliga | 0.77 | 0.73 | 0.89 | 0.36 | 974 |

Virginia com os 3 regimes misturados (1507 linhas): temperature_mean = 0.6, temperature_max = 0.58, hot_days = 0.71, precipitation_sum = 0.28.

## 6. Nulos nas linhas usaveis

| coluna | nulos |
|---|---|
| fator_sazonal | 0 |
| temperature_mean | 0 |
| temperature_max | 0 |
| temperature_min | 0 |
| precipitation_sum | 0 |
| hot_days | 0 |
| mes_sin | 0 |
| mes_cos | 0 |
| temp_mean_sq | 0 |

Esperado: 0 em todas as colunas (linhas com clima faltante ja foram excluidas).

## 7. Achados que a equipe precisa conhecer

- **A Virginia nao e uma populacao homogenea.** Entre os locais da Virginia: 31 `verao_liga_desliga`, 14 `plano`, 10 `continuo_moderado`. Em `verao_liga_desliga` a agua no inverno e quase zero (razao mediana 90x), o oposto do consumo continuo de The Dalles (razao ~2.0x). Com os dados atuais nao da para saber se isso e resfriamento hibrido ou irrigacao: nao ha tecnologia nem MW por instalacao.
- **O clima explica muito em um regime e quase nada em outro.** Correlacao do fator com `hot_days`: continuo_moderado = 0.47, plano = -0.11, verao_liga_desliga = 0.89. Com os 3 regimes juntos (temperature_mean = 0.6, temperature_max = 0.58, hot_days = 0.71, precipitation_sum = 0.28) o modelo precisa dar uma resposta unica para locais que reagem de formas muito diferentes (nos `plano` o clima nao explica nada).
- **Reforma de Columbia Rd (The Dalles):** o consumo cai ~63% em 2025. Havia uma regra no `train.py` para excluir esse periodo, mas a chave usada (`columbiard`) nao coincide com o nome do campus (`columbia_rd`), entao nenhuma linha era excluida (12 linhas de 2025 entravam no treino). Nesta tabela elas estao marcadas em `flag_reforma`.
- **WUE/PUE do SiteFootprint ficaram de fora.** Sao funcao exclusiva do clima (mesmo valor para todas as instalacoes no mesmo local-mes); usar como variavel preditora e circular. O `train.py` atual ainda usa `wue_evaporative` em `FEATS_COMPLETO`.
- **Fator sazonal usa a media do proprio ano** (inclui meses posteriores ao mes previsto) e, em locais que crescem, a tendencia se mistura com a sazonalidade (ver `salto_anual`). Serve para descrever a forma sazonal; nao e previsao para frente.

## 8. Contrato para o treino

- Alvo: `fator_sazonal`. Filtro: `usar_treino == True`.
- `papel_sugerido == 'treino'` (Virginia + The Dalles) e `'validacao_externa'` (Loudoun, agregado de varias instalacoes).
- Validar sempre por **local inteiro fora do treino** (GroupKFold por `site_id`) e por ano; as linhas do mesmo local nao sao independentes.
- Variaveis comparaveis entre todos os grupos: `temperature_mean`, `temperature_max`, `hot_days`, `precipitation_sum`, `mes_sin`, `mes_cos`.
- `regime_site` descreve o comportamento sazonal do local. **Hipotese (nao verificada):** reflete resfriamento hibrido/evaporativo versus uso sem relacao com clima; so da para confirmar com tecnologia e MW por instalacao. Pode ser usado para treinar/avaliar por regime.
