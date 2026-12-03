# Clima mensal do IEM (Iowa Environmental Mesonet)

Resultados dos scripts `src/coleta/baixar_iem*.py`. Cada arquivo traz um mes por linha: dias validos, temperatura
media e maxima media, umidade relativa, ponto de orvalho e bulbo umido (medio e media das maximas diarias).

| Arquivo | Estacao | Periodo |
|---|---|---|
| `dalles_clima_mensal_iem.csv` | DLS, The Dalles | nov/2017 a jul/2026 |
| `ashburn_iad_clima_mensal_iem.csv` | IAD, Dulles (Loudoun) | dez/2018 a dez/2023 |
| `virginia_IAD_clima_mensal_iem.csv` | IAD, Dulles (Loudoun) | dez/2022 a mai/2026 |
| `virginia_HEF_clima_mensal_iem.csv` | HEF, Manassas (perto de Prince William) | dez/2022 a mai/2026 |

Meses com menos de 25 dias validos tem menor confianca (ex.: out/2025 em HEF).
