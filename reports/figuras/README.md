# Figuras

Índice das figuras vigentes em `reports/figuras/`. Todas as imagens listadas abaixo existem na pasta.

| Figura | Origem | Mensagem principal |
|---|---|---|
| `grafico_mae_por_experimento.png` | `src/gerar_graficos.py` | MAE dos modelos por experimento da v6. |
| `grafico_ganho_por_experimento.png` | `src/gerar_graficos.py` | Ganho percentual contra os baselines. |
| `grafico_desempenho_por_regime_v6.png` | `src/gerar_graficos.py` | Modelo global vs. especialistas por regime. |
| `modelo1_the_dalles_real_vs_previsto.png` | `src/train_demanda_cidade.py` | Demanda real e prevista em The Dalles. |
| `modelo1_residuos_e_ablacao.png` | `src/train_demanda_cidade.py` | Resíduos e ablação do Modelo 1. |
| `ficha_the_dalles_capacidade_e_mw.png` | `src/gerar_figuras_ficha.py` | Ficha Técnica de The Dalles: demanda urbana P90 vs. capacidade e MW máximos por mês. |
| `ficha_eldorado_sigua_vs_guaiba.png` | `src/gerar_figuras_ficha.py` | Ficha Técnica de Eldorado do Sul (cenários físicos): SIGUA saturado vs. Lago Guaíba. |
| `backup_apresentacao/backup_tabela_the_dalles.png` | `src/gerar_figuras_ficha.py` | Tabela de backup em alta resolução da Ficha Técnica de The Dalles. |
| `backup_apresentacao/backup_tabela_eldorado.png` | `src/gerar_figuras_ficha.py` | Tabela de backup em alta resolução dos cenários físicos de Eldorado do Sul. |
| `clima_the_dalles_vs_eldorado.png` | Análise exploratória (sem script dedicado) | Clima de Eldorado fora do domínio de The Dalles. |
| `painel_clima_vs_agua_por_kwh.png` | Análise exploratória (sem script dedicado) | Água por kWh contra bulbo úmido (Meta e Microsoft). |
| `loudoun_vs_dalles_fator_sazonal.png` | Análise exploratória (sem script dedicado) | Fator sazonal em Loudoun e The Dalles. |
| `virginia_regimes_sazonais.png` | Análise exploratória (sem script dedicado) | Regimes de uso de água na Virgínia. |
| `virginia_pressao_hidrica_e_limiar.png` | Análise exploratória (sem script dedicado) | Demanda frente à vazão do Potomac e limiar de temperatura. |

## Observação

As quatro figuras exploratórias são mantidas como apoio visual. Elas não são geradas por um script versionado; se forem usadas na apresentação, devem ser tratadas como material de contexto, não como resultado reprodutível do pipeline.
