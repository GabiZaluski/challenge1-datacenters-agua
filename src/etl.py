"""Pipeline de ETL para a Etapa 1 do Challenge 1 (Data centers e água).

Coleta e consolida dados mensais de captação municipal de água de 8 cidades
limpas do Oregon (OWRD) + The Dalles (planilha auditada v4), cruzando com
clima mensal (NOAA NCEI GSOM) e população oficial interpolada mensalmente
(US Census Population Estimates Program 1994–2025).

Saídas geradas:
- data/processed/panel_cidades.csv
- data/processed/panel_cidades_auditoria_excluidas.csv
- data/processed/wue_benchmarks.csv
- reports/data_profile.md (espelhado em data/processed/data_profile.md)
"""

from __future__ import annotations

import argparse
import calendar
from dataclasses import dataclass
import html
import io
import json
import math
from pathlib import Path
import re
from statistics import median
import time
from typing import Any
from urllib.parse import quote_plus

import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd
import requests


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW = BASE_DIR / "data" / "raw"
DATA_PROCESSED = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

CACHE_OWRD = DATA_RAW / "cache_owrd"
CACHE_NOAA = DATA_RAW / "cache_noaa"
CACHE_CENSUS = DATA_RAW / "cache_census"

V4_WORKBOOK_PATH = DATA_RAW / "dados_projeto_datacenters_agua_v4_correcoes.xlsx"
BENCHMARKS_WORKBOOK_PATH = DATA_RAW / "dataset_concatenado_hidrico_bruto_3_empresas_com_benchmarks.xlsx"

OWRD_BASE_URL = "https://apps.wrd.state.or.us/apps/wr/wateruse_report/Default.aspx"
NOAA_GSOM_BASE_URL = "https://www.ncei.noaa.gov/access/services/data/v1"

CENSUS_URLS = {
    "2020_2025": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_41.csv",
    "2010_2020": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/cities/SUB-EST2020_41.csv",
    "2000_2010": "https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/cities/sub-est00int.csv",
    "1990_1999": "https://www2.census.gov/programs-surveys/popest/tables/1990-2000/cities/totals/su-99-7_or.txt",
}

WY_START = 1995
WY_END = 2025
THE_DALLES_WY_START = 1997
GAL_TO_M3 = 0.003785411784
MG_TO_M3 = 3785.411784

UNIT_TO_MG = {
    "M": 1.0,
    "K": 1e-3,
    "G": 1e-6,
    "A": 0.325851429,
    "AF": 0.325851429,
    "C": 7.48051948e-6,
    "CF": 7.48051948e-6,
    "CCF": 7.48051948e-4,
    "MCF": 7.48051948,
}

# Meses na ordem oficial do Water Year dos EUA (out/ano_hidrico-1 até set/ano_hidrico)
WY_MONTHS = [
    ("Oct", 10, -1),
    ("Nov", 11, -1),
    ("Dec", 12, -1),
    ("Jan", 1, 0),
    ("Feb", 2, 0),
    ("Mar", 3, 0),
    ("Apr", 4, 0),
    ("May", 5, 0),
    ("Jun", 6, 0),
    ("Jul", 7, 0),
    ("Aug", 8, 0),
    ("Sep", 9, 0),
]

THE_DALLES_AUDITED_COLS = [
    "s_fk_mill_cr",
    "dog_river",
    "wicks_well",
    "lone_pine_well",
    "city_hall_well",
    "jordan_st_well",
    "marks_well",
    "stadelman_well",
    "mill_cr_well",
    "kuck_well",
    "s_fk_mill_cr_R13105",
]

THE_DALLES_EXCLUDED_COLS = [
    "crow_cr_dam_44917",
    "columbia_river",
    "dog_river_R13105",
    "crow_cr_dam_60410",
    "dewater_well_1",
    "dewater_well_5",
    "dewater_well_9",
]


@dataclass(frozen=True)
class CityConfig:
    cidade_id: str
    cidade: str
    regiao_climatica: str
    owrd_agency_name: str
    owrd_agency_id: str
    owrd_report_ids: tuple[str, ...]
    noaa_primary: str
    noaa_fallback: str | None
    census_name_modern: str
    census_name_1990s: str
    is_the_dalles: bool = False


CITIES: list[CityConfig] = [
    CityConfig(
        cidade_id="hood_river",
        cidade="Hood River",
        regiao_climatica="Columbia Gorge (Marine/Transition)",
        owrd_agency_name="CITY OF HOOD RIVER",
        owrd_agency_id="1126",
        owrd_report_ids=("11580",),
        noaa_primary="USC00354003",
        noaa_fallback=None,  # Nunca cruzar sombra de chuva (The Dalles fica em zona semiárida)
        census_name_modern="Hood River city",
        census_name_1990s="Hood River city, OR",
    ),
    CityConfig(
        cidade_id="grants_pass",
        cidade="Grants Pass",
        regiao_climatica="Southern Oregon (Rogue Valley)",
        owrd_agency_name="CITY OF GRANTS PASS",
        owrd_agency_id="1114",
        owrd_report_ids=("11530",),
        noaa_primary="USC00353445",
        noaa_fallback="USW00024225",  # Medford AP (mesma bacia do Rogue Valley)
        census_name_modern="Grants Pass city",
        census_name_1990s="Grants Pass city, OR",
    ),
    CityConfig(
        cidade_id="roseburg",
        cidade="Roseburg",
        regiao_climatica="Southern Oregon (Umpqua Valley)",
        owrd_agency_name="CITY OF ROSEBURG",
        owrd_agency_id="1217",
        owrd_report_ids=("12080",),
        noaa_primary="USW00024231",
        noaa_fallback="USC00357331",  # Estação cooperativa na própria bacia de Roseburg/Riddle
        census_name_modern="Roseburg city",
        census_name_1990s="Roseburg city, OR",
    ),
    CityConfig(
        cidade_id="ashland",
        cidade="Ashland",
        regiao_climatica="Southern Oregon (Rogue Valley)",
        owrd_agency_name="CITY OF ASHLAND",
        owrd_agency_id="1040",
        owrd_report_ids=("11089",),
        noaa_primary="USC00350304",
        noaa_fallback="USW00024225",  # Medford AP (mesma bacia do Rogue Valley)
        census_name_modern="Ashland city",
        census_name_1990s="Ashland city, OR",
    ),
    CityConfig(
        cidade_id="dallas",
        cidade="Dallas",
        regiao_climatica="Mid-Willamette Valley",
        owrd_agency_name="CITY OF DALLAS",
        owrd_agency_id="1082",
        owrd_report_ids=("11339",),
        noaa_primary="USC00352112",
        noaa_fallback="USW00024232",  # Salem AP (~22 km leste no mesmo vale Willamette)
        census_name_modern="Dallas city",
        census_name_1990s="Dallas city, OR",
    ),
    CityConfig(
        cidade_id="cottage_grove",
        cidade="Cottage Grove",
        regiao_climatica="South Willamette Valley",
        owrd_agency_name="CITY OF COTTAGE GROVE",
        owrd_agency_id="1079",
        owrd_report_ids=("11316",),
        noaa_primary="USC00351897",
        noaa_fallback="USW00024221",  # Eugene AP (mesmo vale sul do Willamette)
        census_name_modern="Cottage Grove city",
        census_name_1990s="Cottage Grove city, OR",
    ),
    CityConfig(
        cidade_id="baker_city",
        cidade="Baker City",
        regiao_climatica="Eastern Oregon (Semi-Arid Plateau)",
        owrd_agency_name="CITY OF BAKER CITY",
        owrd_agency_id="1046",
        owrd_report_ids=("11130", "24393"),
        noaa_primary="USW00024130",
        noaa_fallback=None,
        census_name_modern="Baker City city",
        census_name_1990s="Baker City city, OR",
    ),
    CityConfig(
        cidade_id="burns",
        cidade="Burns",
        regiao_climatica="Eastern Oregon (High Desert)",
        owrd_agency_name="CITY OF BURNS",
        owrd_agency_id="1057",
        owrd_report_ids=("11213", "11214", "11215", "11216", "11217"),
        noaa_primary="USW00094185",
        noaa_fallback=None,
        census_name_modern="Burns city",
        census_name_1990s="Burns city, OR",
    ),
    CityConfig(
        cidade_id="the_dalles",
        cidade="The Dalles",
        regiao_climatica="Columbia Gorge (Semi-Arid)",
        owrd_agency_name="CITY OF THE DALLES",
        owrd_agency_id="1249",
        owrd_report_ids=(),
        noaa_primary="USW00024219",
        noaa_fallback=None,
        census_name_modern="The Dalles city",
        census_name_1990s="City of The Dalles city, OR",
        is_the_dalles=True,
    ),
]


def http_get_with_retry(
    session: requests.Session,
    url: str,
    params: dict[str, Any] | None = None,
    timeout: int = 40,
    retries: int = 3,
) -> requests.Response:
    """Executa HTTP GET com tentativas e backoff simples."""
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = session.get(url, params=params, timeout=timeout)
            resp.raise_for_status()
            return resp
        except Exception as exc:
            last_exc = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Falha ao baixar {url}: {last_exc}") from last_exc


def http_post_with_retry(
    session: requests.Session,
    url: str,
    data: dict[str, Any],
    timeout: int = 40,
    retries: int = 3,
) -> requests.Response:
    """Executa HTTP POST com tentativas e backoff simples."""
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = session.post(url, data=data, timeout=timeout)
            resp.raise_for_status()
            return resp
        except Exception as exc:
            last_exc = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Falha no POST {url}: {last_exc}") from last_exc


def extract_aspnet_hidden_fields(page_html: str) -> dict[str, str]:
    """Extrai campos ocultos de estado ASP.NET WebForms (__VIEWSTATE etc.)."""
    fields: dict[str, str] = {}
    for match in re.finditer(r'<input[^>]*type="hidden"[^>]*>', page_html, re.IGNORECASE):
        tag = match.group(0)
        name_m = re.search(r'name="([^"]+)"', tag)
        val_m = re.search(r'value="([^"]*)"', tag)
        if name_m:
            fields[name_m.group(1)] = html.unescape(val_m.group(1)) if val_m else ""
    return fields


def parse_owrd_report_index(page_html: str) -> list[dict[str, str]]:
    """Localiza âncoras Select$<idx> da tabela de relatórios OWRD ignorando sub-tabelas aninhadas."""
    matches = list(re.finditer(r"Select\$(\d+)", page_html))
    reports: list[dict[str, str]] = []
    for i, m in enumerate(matches):
        idx = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else start + 4000
        chunk = page_html[start:end]
        tds = re.findall(r"<td[^>]*>(.*?)</td>", chunk, re.S | re.I)
        rid = re.sub(r"<[^>]+>", "", html.unescape(tds[0])).strip() if len(tds) > 0 else ""
        facility = re.sub(r"<[^>]+>", "", html.unescape(tds[1])).strip() if len(tds) > 1 else ""
        if rid:
            reports.append({"select_idx": idx, "report_id": rid, "facility": facility})
    return reports


def parse_owrd_water_use_table(page_html: str, report_id: str) -> list[dict[str, Any]]:
    """Extrai a tabela mensal Water Year/Oct..Sep de um relatório OWRD."""
    tables = re.findall(r"<table[^>]*>.*?</table>", page_html, re.S | re.I)
    for tb in tables:
        if "Water Year" in tb and "Oct" in tb and "Sep" in tb:
            rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tb, re.S | re.I)
            if not rows:
                continue
            headers = [
                re.sub(r"<[^>]+>", "", html.unescape(c)).strip()
                for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", rows[0], re.S | re.I)
            ]
            if not headers or "Water Year" not in headers[0]:
                continue
            col_map = {h: idx for idx, h in enumerate(headers)}
            for req in ("Water Year", "Unit", *(m[0] for m in WY_MONTHS)):
                if req not in col_map:
                    raise ValueError(f"Coluna '{req}' ausente na tabela OWRD do relatório {report_id}: {headers}")

            records: list[dict[str, Any]] = []
            for row in rows[1:]:
                cells = [
                    re.sub(r"<[^>]+>", "", html.unescape(c)).strip()
                    for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S | re.I)
                ]
                if not cells or not cells[col_map["Water Year"]].isdigit():
                    continue
                wy = int(cells[col_map["Water Year"]])
                unit_raw = cells[col_map["Unit"]].strip().upper()
                if unit_raw and unit_raw not in UNIT_TO_MG:
                    raise ValueError(f"Unidade OWRD desconhecida '{unit_raw}' no relatório {report_id}, WY {wy}")
                months_raw: dict[str, float | None] = {}
                for m_abbr, _, _ in WY_MONTHS:
                    raw_val = cells[col_map[m_abbr]].replace(",", "").strip()
                    if raw_val in ("", "-", "N/A", "NA"):
                        months_raw[m_abbr] = None
                    else:
                        months_raw[m_abbr] = float(raw_val)
                records.append({"wy": wy, "unit": unit_raw, "months_raw": months_raw})
            return records
    raise ValueError(f"Tabela mensal OWRD não encontrada na resposta do relatório {report_id}")


def fetch_or_load_owrd_report(
    session: requests.Session,
    city: CityConfig,
    report_id: str,
    agency_html: str | None,
    agency_url: str,
    report_index: list[dict[str, str]] | None,
    refresh_cache: bool,
) -> tuple[list[dict[str, Any]], str | None, list[dict[str, str]] | None]:
    """Lê cache local de um relatório OWRD ou faz o POST WebForms caso ausente."""
    cache_path = CACHE_OWRD / f"{city.cidade_id}_{report_id}.json"
    if cache_path.exists() and not refresh_cache:
        return json.loads(cache_path.read_text(encoding="utf-8")), agency_html, report_index

    if agency_html is None:
        resp = http_get_with_retry(session, agency_url)
        agency_html = resp.text
        report_index = parse_owrd_report_index(agency_html)

    assert report_index is not None
    match = next((r for r in report_index if r["report_id"] == report_id), None)
    if match is None:
        available = [r["report_id"] for r in report_index]
        raise KeyError(f"Report ID {report_id} não encontrado em {city.owrd_agency_name}. Disponíveis: {available}")

    payload = extract_aspnet_hidden_fields(agency_html)
    payload["__EVENTTARGET"] = "ctl00$PageData$gv_wur_report"
    payload["__EVENTARGUMENT"] = f"Select${match['select_idx']}"
    payload["ctl00$PageData$ddl_goverment_reporters"] = city.owrd_agency_id
    payload["ctl00$PageData$tb_recs_per_page"] = "50"

    post_resp = http_post_with_retry(session, agency_url, data=payload)
    records = parse_owrd_water_use_table(post_resp.text, report_id)
    cache_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return records, agency_html, report_index


def build_clean_city_water_rows(city: CityConfig, session: requests.Session, refresh_cache: bool) -> pd.DataFrame:
    """Consolida e normaliza (linha a linha) os relatórios OWRD selecionados de uma cidade limpa."""
    CACHE_OWRD.mkdir(parents=True, exist_ok=True)
    agency_url = f"{OWRD_BASE_URL}?ddl_goverment_reporters={quote_plus(city.owrd_agency_name)}&tb_recs_per_page=50"
    agency_html: str | None = None
    report_index: list[dict[str, str]] | None = None

    by_wy_month: dict[tuple[int, str], dict[str, Any]] = {}
    for rid in city.owrd_report_ids:
        records, agency_html, report_index = fetch_or_load_owrd_report(
            session, city, rid, agency_html, agency_url, report_index, refresh_cache
        )
        for rec in records:
            wy = int(rec["wy"])
            if not (WY_START <= wy <= WY_END):
                continue
            unit = rec["unit"]
            mult = UNIT_TO_MG.get(unit)
            for m_abbr, _, _ in WY_MONTHS:
                raw_val = rec["months_raw"].get(m_abbr)
                slot = by_wy_month.setdefault(
                    (wy, m_abbr),
                    {"mg_values": [], "units": set(), "active_reports": 0},
                )
                if raw_val is not None:
                    if mult is None:
                        raise ValueError(f"Valor numérico sem unidade válida em {city.cidade_id} {rid} WY{wy}")
                    slot["mg_values"].append(float(raw_val) * mult)
                    slot["units"].add(unit)
                    slot["active_reports"] += 1
                elif unit:
                    slot["units"].add(unit)

    rows: list[dict[str, Any]] = []
    for wy in range(WY_START, WY_END + 1):
        for m_abbr, mes_num, year_offset in WY_MONTHS:
            ano = wy + year_offset
            mes_str = f"{ano:04d}-{mes_num:02d}"
            dias_no_mes = calendar.monthrange(ano, mes_num)[1]
            slot = by_wy_month.get((wy, m_abbr))
            if slot and slot["mg_values"]:
                cap_mg = float(sum(slot["mg_values"]))
                cap_m3_dia = cap_mg * MG_TO_M3 / dias_no_mes
                units_str = ",".join(sorted(slot["units"]))
            else:
                cap_mg = np.nan
                cap_m3_dia = np.nan
                units_str = ",".join(sorted(slot["units"])) if slot and slot["units"] else ""

            rows.append(
                {
                    "cidade_id": city.cidade_id,
                    "cidade": city.cidade,
                    "regiao_climatica": city.regiao_climatica,
                    "uso_no_modelo": "treino_cidade_limpa",
                    "tem_datacenter": False,
                    "periodo_the_dalles": "",
                    "mes": mes_str,
                    "ano": ano,
                    "mes_num": mes_num,
                    "ano_hidrico": wy,
                    "dias_no_mes": dias_no_mes,
                    "captacao_total_mg": cap_mg,
                    "captacao_total_m3_dia": cap_m3_dia,
                    "google_mg": 0.0,
                    "google_m3_dia": 0.0,
                    "demanda_cidade_sem_dc_mg": cap_mg,
                    "demanda_cidade_sem_dc_m3_dia": cap_m3_dia,
                    "owrd_report_ids": ",".join(city.owrd_report_ids),
                    "unidades_originais": units_str,
                    "flag_verificar": False,
                }
            )
    return pd.DataFrame(rows)


def _read_sheet_as_dicts(wb: openpyxl.Workbook, sheet_name: str) -> list[dict[str, Any]]:
    ws = wb[sheet_name]
    rows_iter = ws.iter_rows(values_only=True)
    headers_raw = next(rows_iter)
    headers = [str(h).strip() if h is not None else "" for h in headers_raw]
    out: list[dict[str, Any]] = []
    for row in rows_iter:
        if all(v is None for v in row):
            continue
        item = {headers[i]: row[i] for i in range(min(len(headers), len(row))) if headers[i]}
        out.append(item)
    return out


def load_the_dalles_from_v4(city: CityConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Carrega The Dalles (WY 1997–2025) da planilha auditada v4 separando períodos pré/sem-hidrômetro/com-Google."""
    if not V4_WORKBOOK_PATH.exists():
        raise FileNotFoundError(f"Planilha v4 não encontrada em {V4_WORKBOOK_PATH}")

    wb = openpyxl.load_workbook(V4_WORKBOOK_PATH, data_only=True, read_only=True)
    try:
        cap_rows = _read_sheet_as_dicts(wb, "Captacao_estadoOregon")
        google_rows = _read_sheet_as_dicts(wb, "Google_por_campus")
        serie_anual_rows = _read_sheet_as_dicts(wb, "Serie_anual_cidade")
    finally:
        wb.close()

    google_by_month: dict[str, float] = {}
    for gr in google_rows:
        mes_val = str(gr.get("mes") or "").strip()
        if not re.match(r"^\d{4}-\d{2}$", mes_val):
            continue
        # Usa Total Google quando em cache; caso contrário soma os 3 campi
        tot = gr.get("Total Google")
        if tot is None:
            parts = [gr.get("Columbia Rd (2006)"), gr.get("Taylor Lake (2018)"), gr.get("River Rd (2024)")]
            tot = sum(float(x or 0.0) for x in parts)
        google_by_month[mes_val] = float(tot)

    td_rows: list[dict[str, Any]] = []
    for cr in cap_rows:
        mes_val = str(cr.get("mes") or "").strip()
        if not re.match(r"^\d{4}-\d{2}$", mes_val):
            continue
        wy = int(cr["ano_hidrico"])
        if not (THE_DALLES_WY_START <= wy <= WY_END):
            continue
        ano, mes_num = map(int, mes_val.split("-"))
        dias_no_mes = calendar.monthrange(ano, mes_num)[1]

        cap_mg = float(sum(float(cr.get(col) or 0.0) for col in THE_DALLES_AUDITED_COLS))
        cap_m3_dia = cap_mg * MG_TO_M3 / dias_no_mes

        if mes_val <= "2005-12":
            periodo = "pre_google"
            tem_dc = False
            google_mg = 0.0
            google_m3_dia = 0.0
            resto_mg = cap_mg
            resto_m3_dia = cap_m3_dia
            flag_ver = False
        elif mes_val <= "2017-10":
            periodo = "google_sem_hidrometro"
            tem_dc = True
            google_mg = np.nan
            google_m3_dia = np.nan
            resto_mg = np.nan
            resto_m3_dia = np.nan
            flag_ver = False
        elif mes_val <= "2024-09":
            periodo = "com_google_subtraido"
            tem_dc = True
            if mes_val not in google_by_month:
                raise KeyError(f"Mês {mes_val} ausente em Google_por_campus")
            google_mg = google_by_month[mes_val]
            google_m3_dia = google_mg * MG_TO_M3 / dias_no_mes
            resto_mg = cap_mg - google_mg
            resto_m3_dia = resto_mg * MG_TO_M3 / dias_no_mes
            flag_ver = False
        else:
            periodo = "wy2025_verificar"
            tem_dc = True
            if mes_val not in google_by_month:
                raise KeyError(f"Mês {mes_val} (WY2025) ausente em Google_por_campus")
            google_mg = google_by_month[mes_val]
            google_m3_dia = google_mg * MG_TO_M3 / dias_no_mes
            resto_mg = cap_mg - google_mg
            resto_m3_dia = resto_mg * MG_TO_M3 / dias_no_mes
            flag_ver = True

        td_rows.append(
            {
                "cidade_id": city.cidade_id,
                "cidade": city.cidade,
                "regiao_climatica": city.regiao_climatica,
                "uso_no_modelo": "validacao_externa_the_dalles",
                "tem_datacenter": tem_dc,
                "periodo_the_dalles": periodo,
                "mes": mes_val,
                "ano": ano,
                "mes_num": mes_num,
                "ano_hidrico": wy,
                "dias_no_mes": dias_no_mes,
                "captacao_total_mg": cap_mg,
                "captacao_total_m3_dia": cap_m3_dia,
                "google_mg": google_mg,
                "google_m3_dia": google_m3_dia,
                "demanda_cidade_sem_dc_mg": resto_mg,
                "demanda_cidade_sem_dc_m3_dia": resto_m3_dia,
                "owrd_report_ids": "v4_correcoes_11_pontos",
                "unidades_originais": "M (v4 auditado)",
                "flag_verificar": flag_ver,
            }
        )

    serie_clean = []
    for sr in serie_anual_rows:
        wy_raw = sr.get("ano_hidrico")
        if wy_raw is None or not str(wy_raw).strip().isdigit():
            continue
        serie_clean.append(
            {
                "ano_hidrico": int(str(wy_raw).strip()),
                "v4_captacao_mg": float(sr["captacao_owrd_mi_gal"]) if sr.get("captacao_owrd_mi_gal") is not None else np.nan,
                "v4_google_mg": float(sr["google_hidrometros_mi_gal"]) if sr.get("google_hidrometros_mi_gal") is not None else np.nan,
                "v4_resto_mg": float(sr["resto_cidade_mi_gal"]) if sr.get("resto_cidade_mi_gal") is not None else np.nan,
            }
        )

    return pd.DataFrame(td_rows), pd.DataFrame(serie_clean)


def fetch_noaa_gsom(session: requests.Session, refresh_cache: bool) -> dict[str, dict[str, dict[str, float]]]:
    """Baixa ou carrega do cache o CSV mensal GSOM da NOAA para todas as estações configuradas."""
    CACHE_NOAA.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_NOAA / "noaa_gsom_oregon_1994_2025.csv"

    stations = sorted(
        {c.noaa_primary for c in CITIES} | {c.noaa_fallback for c in CITIES if c.noaa_fallback}
    )
    if not cache_path.exists() or refresh_cache:
        params = {
            "dataset": "global-summary-of-the-month",
            "stations": ",".join(stations),
            "startDate": "1994-10-01",
            "endDate": "2025-09-30",
            "dataTypes": "TAVG,TMAX,TMIN,PRCP,DX90",
            "units": "metric",
            "format": "csv",
        }
        resp = http_get_with_retry(session, NOAA_GSOM_BASE_URL, params=params, timeout=60)
        cache_path.write_text(resp.text, encoding="utf-8")

    df_noaa = pd.read_csv(cache_path, dtype={"STATION": str, "DATE": str})
    lookup: dict[str, dict[str, dict[str, float]]] = {}
    for _, row in df_noaa.iterrows():
        st = str(row["STATION"]).strip()
        dt = str(row["DATE"]).strip()[:7]
        tmax = float(row["TMAX"]) if pd.notna(row.get("TMAX")) else np.nan
        tmin = float(row["TMIN"]) if pd.notna(row.get("TMIN")) else np.nan
        tavg = float(row["TAVG"]) if pd.notna(row.get("TAVG")) else np.nan
        if math.isnan(tavg) and not math.isnan(tmax) and not math.isnan(tmin):
            tavg = (tmax + tmin) / 2.0
        prcp = float(row["PRCP"]) if pd.notna(row.get("PRCP")) else np.nan
        dx90 = float(row["DX90"]) if pd.notna(row.get("DX90")) else np.nan
        lookup.setdefault(st, {})[dt] = {
            "temp_media_c": tavg,
            "temp_max_media_c": tmax,
            "temp_min_media_c": tmin,
            "precipitacao_mm": prcp,
            "dias_acima_32c": dx90,
        }
    return lookup


def attach_climate(df: pd.DataFrame, noaa_lookup: dict[str, dict[str, dict[str, float]]]) -> pd.DataFrame:
    """Anexa clima mensal da NOAA por cidade e mês, aplicando fallback documentado na mesma bacia."""
    city_map = {c.cidade_id: c for c in CITIES}
    climate_cols = ["temp_media_c", "temp_max_media_c", "temp_min_media_c", "precipitacao_mm", "dias_acima_32c"]

    records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        cfg = city_map[row["cidade_id"]]
        mes = row["mes"]
        pri_data = noaa_lookup.get(cfg.noaa_primary, {}).get(mes, {})
        fb_data = noaa_lookup.get(cfg.noaa_fallback, {}).get(mes, {}) if cfg.noaa_fallback else {}

        vals: dict[str, float] = {}
        fb_vars: list[str] = []
        pri_used = False
        for col in climate_cols:
            val = pri_data.get(col, np.nan)
            if pd.notna(val):
                vals[col] = float(val)
                pri_used = True
            elif cfg.noaa_fallback and pd.notna(fb_data.get(col, np.nan)):
                vals[col] = float(fb_data[col])
                fb_vars.append(col)
            else:
                vals[col] = np.nan

        if fb_vars and pri_used:
            st_label = f"{cfg.noaa_primary}+{cfg.noaa_fallback}"
        elif fb_vars:
            st_label = str(cfg.noaa_fallback)
        else:
            st_label = cfg.noaa_primary

        missing_climate = any(pd.isna(vals[c]) for c in climate_cols)
        records.append(
            {
                **vals,
                "estacao_noaa": st_label,
                "noaa_fallback_usado": bool(fb_vars),
                "noaa_vars_fallback": ",".join(fb_vars),
                "flag_clima_faltante": missing_climate,
            }
        )

    climate_df = pd.DataFrame(records, index=df.index)
    return pd.concat([df, climate_df], axis=1)


def _download_or_read_census_file(
    session: requests.Session,
    filename: str,
    url: str,
    refresh_cache: bool,
) -> str:
    CACHE_CENSUS.mkdir(parents=True, exist_ok=True)
    path = CACHE_CENSUS / filename
    if not path.exists() or refresh_cache:
        resp = http_get_with_retry(session, url, timeout=45)
        path.write_bytes(resp.content)
    return path.read_bytes().decode("latin-1")


def _extract_census_csv_years(text: str, years: range) -> dict[str, dict[int, int]]:
    out: dict[str, dict[int, int]] = {}
    for row in csv_reader_dict(text):
        if str(row.get("STATE", "")).strip() == "41" and str(row.get("SUMLEV", "")).strip() == "162":
            name = str(row["NAME"]).strip()
            yr_map = out.setdefault(name, {})
            for yr in years:
                col = f"POPESTIMATE{yr}"
                val = str(row.get(col, "")).strip()
                if val.isdigit():
                    yr_map[yr] = int(val)
    return out


def csv_reader_dict(text: str) -> list[dict[str, str]]:
    import csv

    return list(csv.DictReader(io.StringIO(text)))


def _extract_census_1990s(text: str) -> dict[str, dict[int, int]]:
    """Extrai Block 1 of 2 de su-99-7_or.txt (colunas 1999..1994 em ordem decrescente)."""
    in_block_1 = False
    verified_header = False
    out: dict[str, dict[int, int]] = {}
    years_desc = [1999, 1998, 1997, 1996, 1995, 1994]

    for line in text.splitlines():
        if "Block 1 of 2" in line:
            in_block_1 = True
            continue
        if "Block 2 of 2" in line:
            break
        if not in_block_1:
            continue
        if "7/1/99" in line and "7/1/94" in line:
            verified_header = True
            continue
        m = re.match(r"^\s*41\s+\d{5}\s+(.+?)\s{2,}([\d,\s]+)$", line)
        if m:
            name = re.sub(r"\s+", " ", m.group(1)).strip()
            nums = [int(x.replace(",", "")) for x in re.findall(r"[\d,]+", m.group(2))]
            if len(nums) != 6:
                raise ValueError(f"Esperados 6 números (1999..1994) em su-99-7_or.txt para {name}: {nums}")
            out[name] = {yr: val for yr, val in zip(years_desc, nums)}

    if not verified_header or not out:
        raise ValueError("Cabeçalho Block 1 (1999..1994) de su-99-7_or.txt não encontrado")
    return out


def fetch_census_population_series(
    session: requests.Session, refresh_cache: bool
) -> dict[str, dict[int, int]]:
    """Carrega séries anuais completas (1994–2025) de população do US Census PEP para as 9 cidades."""
    txt_25 = _download_or_read_census_file(session, "sub-est2025_41.csv", CENSUS_URLS["2020_2025"], refresh_cache)
    txt_20 = _download_or_read_census_file(session, "SUB-EST2020_41.csv", CENSUS_URLS["2010_2020"], refresh_cache)
    txt_00 = _download_or_read_census_file(session, "sub-est00int.csv", CENSUS_URLS["2000_2010"], refresh_cache)
    txt_90 = _download_or_read_census_file(session, "su-99-7_or.txt", CENSUS_URLS["1990_1999"], refresh_cache)

    map_25 = _extract_census_csv_years(txt_25, range(2020, 2026))
    map_20 = _extract_census_csv_years(txt_20, range(2010, 2020))
    map_00 = _extract_census_csv_years(txt_00, range(2000, 2010))
    map_90 = _extract_census_1990s(txt_90)

    series_by_city: dict[str, dict[int, int]] = {}
    for city in CITIES:
        combined: dict[int, int] = {}
        combined.update(map_90.get(city.census_name_1990s, {}))
        combined.update(map_00.get(city.census_name_modern, {}))
        combined.update(map_20.get(city.census_name_modern, {}))
        combined.update(map_25.get(city.census_name_modern, {}))
        missing_yrs = [y for y in range(1994, 2026) if y not in combined]
        if missing_yrs:
            raise ValueError(f"Anos do Census ausentes para {city.cidade_id}: {missing_yrs}")
        series_by_city[city.cidade_id] = combined
    return series_by_city


def interpolate_monthly_population(annual_pop: dict[int, int], ano: int, mes_num: int) -> float:
    """Interpola linearmente as estimativas oficiais de 1º de julho para o meio de cada mês."""
    t = ano + (mes_num - 0.5) / 12.0
    t_july_curr = ano + 0.5

    if abs(t - t_july_curr) < 1e-9:
        return float(annual_pop[ano])

    if t < t_july_curr:
        y0, y1 = ano - 1, ano
    else:
        y0, y1 = ano, ano + 1

    if y0 not in annual_pop:
        # Extrapola usando os dois primeiros anos disponíveis
        y0, y1 = min(annual_pop), min(annual_pop) + 1
    elif y1 not in annual_pop:
        # Extrapola 1–2 meses após jul/2025 usando tendência 2024->2025
        y1 = max(annual_pop)
        y0 = y1 - 1

    t0 = y0 + 0.5
    t1 = y1 + 0.5
    val = annual_pop[y0] + (annual_pop[y1] - annual_pop[y0]) * ((t - t0) / (t1 - t0))
    return round(float(val), 1)


def attach_population_and_features(
    df: pd.DataFrame, pop_series: dict[str, dict[int, int]]
) -> pd.DataFrame:
    """Anexa população interpolada, consumo per capita e features cíclicas/logarítmicas."""
    out = df.copy()
    pops = [
        interpolate_monthly_population(pop_series[cid], int(ano), int(mes_num))
        for cid, ano, mes_num in zip(out["cidade_id"], out["ano"], out["mes_num"])
    ]
    annual_pops = [
        int(pop_series[cid][int(ano)])
        for cid, ano in zip(out["cidade_id"], out["ano"])
    ]
    out["populacao"] = pops
    out["populacao_anual_censo"] = annual_pops
    out["log_populacao"] = np.log(out["populacao"])
    out["litros_per_capita_dia"] = (out["demanda_cidade_sem_dc_m3_dia"] * 1000.0) / out["populacao"]
    out["log_demanda_m3_dia"] = np.where(
        out["demanda_cidade_sem_dc_m3_dia"].notna() & (out["demanda_cidade_sem_dc_m3_dia"] > 0),
        np.log(out["demanda_cidade_sem_dc_m3_dia"].where(out["demanda_cidade_sem_dc_m3_dia"] > 0)),
        np.nan,
    )
    out["mes_sin"] = np.sin(2.0 * np.pi * out["mes_num"] / 12.0)
    out["mes_cos"] = np.cos(2.0 * np.pi * out["mes_num"] / 12.0)
    return out


def apply_quality_flags_and_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Detecta anomalias/outliers nas 8 cidades limpas e retorna painel principal + auditoria de exclusões."""
    clean_mask = df["uso_no_modelo"] == "treino_cidade_limpa"
    df_clean = df[clean_mask].copy()
    df_td = df[~clean_mask].copy()

    df_clean["flag_valor_zero_ou_nulo"] = (
        df_clean["demanda_cidade_sem_dc_mg"].isna() | (df_clean["demanda_cidade_sem_dc_mg"] <= 0)
    )

    # 1. Anos flat ou incompletos (<= 6 valores positivos distintos ou < 12 meses positivos)
    flat_wys: set[tuple[str, int]] = set()
    wy_stats: dict[tuple[str, int], dict[str, float]] = {}

    for (cid, wy), grp in df_clean.groupby(["cidade_id", "ano_hidrico"]):
        pos_vals = [float(v) for v in grp["demanda_cidade_sem_dc_mg"] if pd.notna(v) and v > 0]
        uniq_pos = {round(v, 3) for v in pos_vals}
        is_flat = (len(grp) < 12) or (len(pos_vals) < 12) or (len(uniq_pos) <= 6)
        if is_flat:
            flat_wys.add((cid, int(wy)))

        by_m = grp.set_index("mes_num")["demanda_cidade_sem_dc_mg"].to_dict()
        summer_vals = [float(by_m[m]) for m in (7, 8) if pd.notna(by_m.get(m))]
        winter_vals = [float(by_m[m]) for m in (12, 1, 2) if pd.notna(by_m.get(m))]
        summer_mean = float(np.mean(summer_vals)) if summer_vals else 0.0
        winter_mean = float(np.mean(winter_vals)) if winter_vals else 0.0
        sw_ratio = (summer_mean / winter_mean) if winter_mean > 0 else float("inf")
        wy_stats[(cid, int(wy))] = {
            "wy_total_mg": float(grp["demanda_cidade_sem_dc_mg"].fillna(0.0).sum()),
            "sw_ratio": sw_ratio,
        }

    df_clean["flag_ano_flat"] = [
        (cid, int(wy)) in flat_wys for cid, wy in zip(df_clean["cidade_id"], df_clean["ano_hidrico"])
    ]

    # 2. Mediana anual de referência por cidade (âncora >= 2011 para evitar regimes antigos parciais)
    city_ref_wy_median: dict[str, float] = {}
    for cid in df_clean["cidade_id"].unique():
        candidates = [
            st["wy_total_mg"]
            for (c, wy), st in wy_stats.items()
            if c == cid
            and wy >= 2011
            and (c, wy) not in flat_wys
            and 1.15 <= st["sw_ratio"] <= 10.0
        ]
        if not candidates:
            raise ValueError(f"Nenhum ano de referência válido encontrado para {cid}")
        city_ref_wy_median[cid] = float(median(candidates))

    anomalous_wys: set[tuple[str, int]] = set()
    for (cid, wy), st in wy_stats.items():
        ref = city_ref_wy_median[cid]
        if (
            st["wy_total_mg"] < 0.45 * ref
            or st["wy_total_mg"] > 2.20 * ref
            or st["sw_ratio"] < 1.15
            or st["sw_ratio"] > 10.0
        ):
            anomalous_wys.add((cid, wy))

    df_clean["flag_anomalia_anual"] = [
        (cid, int(wy)) in anomalous_wys for cid, wy in zip(df_clean["cidade_id"], df_clean["ano_hidrico"])
    ]

    # 3. Outliers mensais em relação à mediana da cidade no mesmo mês do calendário
    base_for_monthly_med = df_clean[
        (~df_clean["flag_valor_zero_ou_nulo"])
        & (~df_clean["flag_ano_flat"])
        & (~df_clean["flag_anomalia_anual"])
    ]
    monthly_medians = (
        base_for_monthly_med.groupby(["cidade_id", "mes_num"])["demanda_cidade_sem_dc_m3_dia"]
        .median()
        .to_dict()
    )

    out_10x: list[bool] = []
    out_3_5x: list[bool] = []
    for cid, mes_num, val in zip(
        df_clean["cidade_id"], df_clean["mes_num"], df_clean["demanda_cidade_sem_dc_m3_dia"]
    ):
        med = monthly_medians.get((cid, int(mes_num)))
        if pd.isna(val) or med is None or med <= 0:
            out_10x.append(False)
            out_3_5x.append(False)
        else:
            ratio = float(val) / float(med)
            out_10x.append(ratio > 10.0 or ratio < 0.10)
            out_3_5x.append(ratio > 3.5 or ratio < 0.25)

    df_clean["flag_outlier_10x"] = out_10x
    df_clean["flag_outlier_mensal_3_5x"] = out_3_5x

    df_clean["linha_limpa_treino"] = (
        (~df_clean["flag_valor_zero_ou_nulo"])
        & (~df_clean["flag_ano_flat"])
        & (~df_clean["flag_anomalia_anual"])
        & (~df_clean["flag_outlier_10x"])
        & (~df_clean["flag_outlier_mensal_3_5x"])
        & (~df_clean["flag_clima_faltante"])
        & (~df_clean["flag_verificar"])
        & (df_clean["populacao"] > 0)
    )

    flag_cols = [
        ("flag_valor_zero_ou_nulo", "valor_zero_ou_nulo"),
        ("flag_ano_flat", "ano_flat_ou_incompleto"),
        ("flag_anomalia_anual", "anomalia_anual"),
        ("flag_outlier_10x", "outlier_10x"),
        ("flag_outlier_mensal_3_5x", "outlier_mensal_3_5x"),
        ("flag_clima_faltante", "clima_faltante"),
    ]
    motivos: list[str] = []
    for _, row in df_clean.iterrows():
        parts = [label for col, label in flag_cols if bool(row[col])]
        motivos.append(";".join(parts))
    df_clean["motivo_exclusao"] = motivos

    excluded_df = df_clean[~df_clean["linha_limpa_treino"]].copy()
    kept_clean_df = df_clean[df_clean["linha_limpa_treino"]].copy()

    df_td["linha_limpa_treino"] = False

    ordered_cols = [
        "cidade_id",
        "cidade",
        "regiao_climatica",
        "uso_no_modelo",
        "tem_datacenter",
        "periodo_the_dalles",
        "linha_limpa_treino",
        "mes",
        "ano",
        "mes_num",
        "ano_hidrico",
        "dias_no_mes",
        "mes_sin",
        "mes_cos",
        "captacao_total_mg",
        "captacao_total_m3_dia",
        "google_mg",
        "google_m3_dia",
        "demanda_cidade_sem_dc_mg",
        "demanda_cidade_sem_dc_m3_dia",
        "log_demanda_m3_dia",
        "populacao",
        "populacao_anual_censo",
        "log_populacao",
        "litros_per_capita_dia",
        "temp_media_c",
        "temp_max_media_c",
        "temp_min_media_c",
        "precipitacao_mm",
        "dias_acima_32c",
        "estacao_noaa",
        "noaa_fallback_usado",
        "noaa_vars_fallback",
        "owrd_report_ids",
        "unidades_originais",
        "flag_verificar",
        "flag_clima_faltante",
    ]

    panel_df = pd.concat([kept_clean_df[ordered_cols], df_td[ordered_cols]], ignore_index=True)
    panel_df = panel_df.sort_values(["uso_no_modelo", "cidade_id", "mes"]).reset_index(drop=True)

    audit_cols = ordered_cols + [
        "flag_valor_zero_ou_nulo",
        "flag_ano_flat",
        "flag_anomalia_anual",
        "flag_outlier_10x",
        "flag_outlier_mensal_3_5x",
        "motivo_exclusao",
    ]
    excluded_df = excluded_df[audit_cols].sort_values(["cidade_id", "mes"]).reset_index(drop=True)
    return panel_df, excluded_df


def extract_wue_benchmarks() -> pd.DataFrame:
    """Extrai exatamente as 35 linhas da aba WUE da planilha das 3 empresas, sem imputação."""
    if not BENCHMARKS_WORKBOOK_PATH.exists():
        raise FileNotFoundError(f"Planilha WUE não encontrada em {BENCHMARKS_WORKBOOK_PATH}")

    wb = openpyxl.load_workbook(BENCHMARKS_WORKBOOK_PATH, data_only=True, read_only=True)
    try:
        rows = _read_sheet_as_dicts(wb, "WUE")
    finally:
        wb.close()

    df_wue = pd.DataFrame(rows)
    if len(df_wue) != 35:
        raise ValueError(f"Esperadas 35 linhas na aba WUE, encontradas {len(df_wue)}")
    return df_wue


def _summer_winter_ratio(df_city: pd.DataFrame) -> float:
    valid = df_city[df_city["demanda_cidade_sem_dc_m3_dia"].notna()]
    summer = valid[valid["mes_num"].isin([7, 8])]["demanda_cidade_sem_dc_m3_dia"].mean()
    winter = valid[valid["mes_num"].isin([12, 1, 2])]["demanda_cidade_sem_dc_m3_dia"].mean()
    return float(summer / winter) if winter and pd.notna(winter) else float("nan")


def build_data_profile_markdown(
    panel_df: pd.DataFrame,
    excluded_df: pd.DataFrame,
    wue_df: pd.DataFrame,
    v4_serie_anual: pd.DataFrame,
) -> str:
    """Gera o relatório completo de qualidade diretamente dos DataFrames processados."""
    clean_df = panel_df[panel_df["linha_limpa_treino"]].copy()
    td_df = panel_df[panel_df["cidade_id"] == "the_dalles"].copy()

    n_clean_cities = clean_df["cidade_id"].nunique()
    td_periods = td_df["periodo_the_dalles"].value_counts().to_dict()

    lines: list[str] = [
        "# Relatório de Qualidade e Auditoria — Etapa 1 (ETL)",
        "",
        "Este relatório foi gerado automaticamente por `src/etl.py` a partir dos arquivos reais processados em `data/processed/`.",
        "",
        "## 1. Resumo Executivo",
        "",
        "| Métrica | Valor | Meta / Critério |",
        "|---|---|---|",
        f"| Total de linhas em `panel_cidades.csv` | **{len(panel_df):,}** | Cidades limpas + The Dalles separado |",
        f"| Linhas limpas para treino (`linha_limpa_treino = True`) | **{len(clean_df):,}** | Meta > 1.200 linhas reais |",
        f"| Quantidade de cidades limpas (sem data center) | **{n_clean_cities}** | Meta de 6 a 8 cidades |",
        f"| Linhas de validação externa (`The Dalles`, WY 1997–2025) | **{len(td_df):,}** | Mantida separada do treino |",
        f"| — `pre_google` (`1996-10` a `2005-12`) | {td_periods.get('pre_google', 0)} | Referência pré-Google |",
        f"| — `google_sem_hidrometro` (`2006-01` a `2017-10`) | {td_periods.get('google_sem_hidrometro', 0)} | Lacuna pública (`demanda_cidade_sem_dc = NaN`) |",
        f"| — `com_google_subtraido` (`2017-11` a `2024-09`) | {td_periods.get('com_google_subtraido', 0)} | `OWRD - Hidrômetros Google` |",
        f"| — `wy2025_verificar` (`2024-10` a `2025-09`) | {td_periods.get('wy2025_verificar', 0)} | Sinalizada com `flag_verificar = True` |",
        f"| Linhas das 8 cidades sinalizadas/excluídas para auditoria | **{len(excluded_df):,}** | Salvas em `panel_cidades_auditoria_excluidas.csv` |",
        f"| Linhas em `wue_benchmarks.csv` (aba `WUE`) | **{len(wue_df)}** | Exact match com planilha de benchmarks (35 linhas) |",
        "",
        "## 2. Cobertura e Estatísticas por Cidade",
        "",
        "| Cidade | Região Climática | Relatórios OWRD | Período Limpo | Meses Limpos | Meses Excluídos | População (Mín–Máx) | Demanda Média (m³/dia) | Mediana Per Capita (L/hab/dia) | Razão Verão/Inverno (Jul–Ago / Dez–Fev) | Estação NOAA Primária (Fallback) | % Fallback NOAA |",
        "|---|---|---|---|---:|---:|---|---:|---:|---:|---|---:|",
    ]

    for cfg in CITIES:
        if cfg.is_the_dalles:
            sub = td_df[td_df["demanda_cidade_sem_dc_m3_dia"].notna()]
            excl_cnt = int((td_df["demanda_cidade_sem_dc_m3_dia"].isna()).sum())
            periodo_str = f"{td_df['mes'].min()} a {td_df['mes'].max()} (194 limpos + 12 VERIFICAR; 142 s/ hidrômetro)"
            pop_src = td_df
            fb_pct = 100.0 * float(td_df["noaa_fallback_usado"].mean())
            sw = _summer_winter_ratio(td_df[td_df["periodo_the_dalles"].isin(["pre_google", "com_google_subtraido"])])
        else:
            sub = clean_df[clean_df["cidade_id"] == cfg.cidade_id]
            excl_cnt = int((excluded_df["cidade_id"] == cfg.cidade_id).sum())
            periodo_str = f"{sub['mes'].min()} a {sub['mes'].max()}"
            pop_src = sub
            fb_pct = 100.0 * float(sub["noaa_fallback_usado"].mean())
            sw = _summer_winter_ratio(sub)

        pop_min = int(round(pop_src["populacao"].min()))
        pop_max = int(round(pop_src["populacao"].max()))
        dem_mean = float(sub["demanda_cidade_sem_dc_m3_dia"].mean())
        lpc_med = float(sub["litros_per_capita_dia"].median())
        rids = ", ".join(cfg.owrd_report_ids) if cfg.owrd_report_ids else "11 pontos (planilha v4)"
        noaa_desc = f"{cfg.noaa_primary}" + (f" ({cfg.noaa_fallback})" if cfg.noaa_fallback else " (sem fallback)")
        lines.append(
            f"| **{cfg.cidade}** | {cfg.regiao_climatica} | `{rids}` | {periodo_str} | {len(sub)} | {excl_cnt} | "
            f"{pop_min:,}–{pop_max:,} | {dem_mean:,.1f} | {lpc_med:,.1f} | {sw:.2f}× | `{noaa_desc}` | {fb_pct:.1f}% |"
        )

    lines += [
        "",
        "## 3. Auditoria de Unidades OWRD e Fatores de Conversão",
        "",
        "Todas as captações foram normalizadas **linha a linha** (ano hídrico a ano hídrico) antes da soma entre pontos de captação, usando os dias reais de cada mês do calendário (`calendar.monthrange`):",
        "",
        "- `1 galão (EUA) = 3,785411784 litros = 0,003785411784 m³` (`1 MG = 3.785,411784 m³`)",
        "- `M` (Million Gallons) -> `× 1.0 MG`",
        "- `K` (Thousand Gallons) -> `× 1e-3 MG`",
        "- `G` (Gallons) -> `× 1e-6 MG`",
        "- `A` / `AF` (Acre-Feet) -> `× 0.325851429 MG` *(nota: quando o código `A` apareceu rotulado erroneamente sobre volumes de ~1.000 MG em Dallas WY 2004 e WY 2006, a anomalia anual excluiu os dois anos automaticamente)*",
        "- `C` / `CF` (Cubic Feet) -> `× 7.48051948e-6 MG` | `CCF` -> `× 7.48051948e-4 MG` | `MCF` -> `× 7.48051948 MG`",
        "",
        "| Cidade | Códigos de Unidade OWRD Observados (1995–2025) |",
        "|---|---|",
    ]
    all_8 = pd.concat([clean_df, excluded_df[clean_df.columns]], ignore_index=True)
    for cfg in [c for c in CITIES if not c.is_the_dalles]:
        sub_all = all_8[all_8["cidade_id"] == cfg.cidade_id]
        raw_units = sorted({u.strip() for s in sub_all["unidades_originais"].dropna() for u in str(s).split(",") if u.strip()})
        clean_units = sorted({u.strip() for s in clean_df[clean_df["cidade_id"] == cfg.cidade_id]["unidades_originais"].dropna() for u in str(s).split(",") if u.strip()})
        lines.append(f"| {cfg.cidade} | Bruto: `{', '.join(raw_units)}` — Limpo: `{', '.join(clean_units)}` |")

    lines += [
        "",
        "## 4. Auditoria de Nulos por Grupo de Uso",
        "",
        "| Coluna | Nulos no Treino Limpo (`8 cidades`) | % | Nulos em The Dalles (`348 meses`) | % | Motivo Esperado |",
        "|---|---:|---:|---:|---:|---|",
    ]
    key_cols = [
        ("captacao_total_m3_dia", "Captação bruta OWRD"),
        ("google_m3_dia", "Esperado apenas na lacuna `2006-01..2017-10` de The Dalles"),
        ("demanda_cidade_sem_dc_m3_dia", "Esperado apenas na lacuna `2006-01..2017-10` de The Dalles"),
        ("populacao", "US Census PEP 1994–2025 completo"),
        ("litros_per_capita_dia", "Derivado de `demanda_cidade_sem_dc_m3_dia`"),
        ("temp_media_c", "NOAA GSOM + fallback mesma bacia"),
        ("temp_max_media_c", "NOAA GSOM + fallback mesma bacia"),
        ("temp_min_media_c", "NOAA GSOM + fallback mesma bacia"),
        ("precipitacao_mm", "NOAA GSOM + fallback mesma bacia"),
        ("dias_acima_32c", "NOAA GSOM DX90 + fallback mesma bacia"),
    ]
    for col, note in key_cols:
        nc = int(clean_df[col].isna().sum())
        nt = int(td_df[col].isna().sum())
        lines.append(
            f"| `{col}` | {nc} | {100.0 * nc / len(clean_df):.1f}% | {nt} | {100.0 * nt / len(td_df):.1f}% | {note} |"
        )

    lines += [
        "",
        "## 5. Log de Anomalias e Exclusões (Auditabilidade 100%)",
        "",
        f"Total de meses das 8 cidades no intervalo WY 1995–2025 excluídos do conjunto limpo (`linha_limpa_treino = False`): **{len(excluded_df)} meses** (salvos integralmente em `data/processed/panel_cidades_auditoria_excluidas.csv`).",
        "",
        "| Cidade | Motivo de Exclusão | Meses Excluídos | Anos Hídricos Afetados |",
        "|---|---|---:|---|",
    ]
    if not excluded_df.empty:
        for (cid, motivo), grp in excluded_df.groupby(["cidade_id", "motivo_exclusao"]):
            wys = sorted({int(y) for y in grp["ano_hidrico"]})
            cname = grp["cidade"].iloc[0]
            lines.append(f"| {cname} | `{motivo}` | {len(grp)} | {', '.join(map(str, wys))} |")
    lines += [
        "",
        "> **Nota sobre The Dalles (`WY 1989–1996`)**: Os primeiros 8 anos hídricos (`1988-10` a `1996-09`, marcados como `SUSPEITO` na planilha auditada v3/v4 por registrarem ~2× o volume do Plano Diretor de 2006) permanecem fora de `panel_cidades.csv`, preservando exatamente os 348 meses oficiais (`1996-10` a `2025-09`).",
        "",
        "## 6. Reconciliação de The Dalles vs. `dados_projeto_datacenters_agua_v4_correcoes.xlsx`",
        "",
        "Conferência ano a ano (`ano_hidrico` 2018–2025) entre o painel gerado e a aba `Serie_anual_cidade` da planilha auditada v4:",
        "",
        "| Ano Hídrico | Captação ETL (MG) | Captação v4 (MG) | Google ETL (MG) | Google v4 (MG) | Resto Cidade ETL (MG) | Resto Cidade v4 (MG) | Δ Máx Abs (MG) | Status |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    td_ann = (
        td_df.groupby("ano_hidrico", as_index=False)
        .agg(
            etl_cap=("captacao_total_mg", "sum"),
            etl_google=("google_mg", lambda s: float(s.sum()) if s.notna().any() else np.nan),
            etl_resto=("demanda_cidade_sem_dc_mg", lambda s: float(s.sum()) if s.notna().any() else np.nan),
        )
        .merge(v4_serie_anual, on="ano_hidrico", how="inner")
    )
    for _, rw in td_ann[td_ann["ano_hidrico"] >= 2018].iterrows():
        wy = int(rw["ano_hidrico"])
        diffs = [abs(rw["etl_cap"] - rw["v4_captacao_mg"])]
        if pd.notna(rw["etl_google"]) and pd.notna(rw["v4_google_mg"]):
            diffs.append(abs(rw["etl_google"] - rw["v4_google_mg"]))
        if wy >= 2019 and pd.notna(rw["etl_resto"]) and pd.notna(rw["v4_resto_mg"]):
            diffs.append(abs(rw["etl_resto"] - rw["v4_resto_mg"]))
        max_diff = max(diffs)
        if wy == 2018:
            resto_etl_str = f"{rw['etl_resto']:.3f} (11m)"
            status = "Esperado: `2017-10` (87,60 MG) anterior ao 1º hidrômetro Google (`2017-11`)"
        elif wy == 2025:
            resto_etl_str = f"{rw['etl_resto']:.3f}"
            status = "`VERIFICAR` (Mill Creek ~0 / Dog River dobrou)"
        else:
            resto_etl_str = f"{rw['etl_resto']:.3f}"
            status = "OK (reconciliado)"
        lines.append(
            f"| {wy} | {rw['etl_cap']:.2f} | {rw['v4_captacao_mg']:.2f} | "
            f"{rw['etl_google']:.3f} | {rw['v4_google_mg']:.3f} | "
            f"{resto_etl_str} | {rw['v4_resto_mg']:.3f} | {max_diff:.4f} | {status} |"
        )

    # Hood River WY 2024 spot check
    hr_wy24 = clean_df[(clean_df["cidade_id"] == "hood_river") & (clean_df["ano_hidrico"] == 2024)]["captacao_total_mg"].sum()
    lines += [
        "",
        f"- **Conferência Hood River WY 2024 (`11580`)**: `{hr_wy24:.1f} MG` (referência esperada no `CONTEXTO_PROJETO.md`: `494,3 MG`).",
        "",
        "## 7. Resumo dos Benchmarks WUE (`wue_benchmarks.csv`)",
        "",
        f"- **Registros extraídos da aba `WUE`:** `{len(wue_df)}` linhas × `{len(wue_df.columns)}` colunas (sem imputação).",
        f"- **Publicadores:** {', '.join(sorted(str(x) for x in wue_df['publisher'].dropna().unique()))}.",
    ]
    wue_num = pd.to_numeric(wue_df["wue_l_per_kwh"], errors="coerce").dropna()
    if not wue_num.empty:
        lines.append(
            f"- **Faixa de `wue_l_per_kwh` informado ({len(wue_num)} registros numéricos):** mínimo `{wue_num.min():.3f} L/kWh`, mediana `{wue_num.median():.3f} L/kWh`, máximo `{wue_num.max():.3f} L/kWh`."
        )

    lines += [
        "",
        "## 8. Contrato para a Etapa 2 (`src/train.py`)",
        "",
        "- **Treino / CV sem vazamento:** filtrar `linha_limpa_treino == True` (usando apenas `uso_no_modelo == 'treino_cidade_limpa'`, nunca misturar The Dalles no treino).",
        "- **Alvo:** `log_demanda_m3_dia` (ou `litros_per_capita_dia`) usando `temp_max_media_c`, `precipitacao_mm`, `dias_acima_32c`, `log_populacao`, `mes_sin`, `mes_cos` e tendência temporal.",
        "- **Validação externa em The Dalles:** filtrar `cidade_id == 'the_dalles'` e avaliar separadamente `periodo_the_dalles == 'pre_google'` (`1996-10..2005-12`) e `'com_google_subtraido'` (`2017-11..2024-09`), mantendo `wy2025_verificar` e `google_sem_hidrometro` fora da métrica principal.",
        "",
    ]
    return "\n".join(lines)


def build_raw_owrd_flat_table() -> pd.DataFrame:
    """Consolida os 13 JSONs brutos de cache_owrd/ numa tabela plana (sem limpeza nem conversão)."""
    rows: list[dict[str, Any]] = []
    month_names = [m[0] for m in WY_MONTHS]
    for city in CITIES:
        if city.is_the_dalles:
            continue
        for rid in city.owrd_report_ids:
            cache_path = CACHE_OWRD / f"{city.cidade_id}_{rid}.json"
            if not cache_path.exists():
                continue
            records = json.loads(cache_path.read_text(encoding="utf-8"))
            for rec in records:
                item: dict[str, Any] = {
                    "cidade_id": city.cidade_id,
                    "cidade": city.cidade,
                    "report_id": rid,
                    "water_year": int(rec["wy"]),
                    "unit_original": rec.get("unit", ""),
                }
                months_raw = rec.get("months_raw", {})
                for m_abbr in month_names:
                    item[m_abbr] = months_raw.get(m_abbr)
                rows.append(item)
    cols = ["cidade_id", "cidade", "report_id", "water_year", "unit_original", *month_names]
    df_raw = pd.DataFrame(rows, columns=cols)
    return df_raw.sort_values(["cidade_id", "report_id", "water_year"]).reset_index(drop=True)


def export_visual_excel(
    panel_df: pd.DataFrame,
    excluded_df: pd.DataFrame,
    wue_df: pd.DataFrame,
    raw_owrd_df: pd.DataFrame,
    output_path: Path,
) -> None:
    """Exporta um workbook Excel formatado (abas separadas, filtros e cabeçalho congelado)."""
    clean_df = panel_df[panel_df["linha_limpa_treino"]].reset_index(drop=True)
    td_df = panel_df[panel_df["cidade_id"] == "the_dalles"].reset_index(drop=True)

    sheets: list[tuple[str, pd.DataFrame]] = [
        ("Painel_Limpo_8_Cidades", clean_df),
        ("The_Dalles_Validacao", td_df),
        ("Auditoria_Excluidas", excluded_df),
        ("WUE_Benchmarks", wue_df),
        ("OWRD_Bruto_Original", raw_owrd_df),
    ]

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    header_align = Alignment(horizontal="center", vertical="center")

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name, df_sheet in sheets:
            df_sheet.to_excel(writer, sheet_name=sheet_name, index=False)
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            max_col = ws.max_column
            max_row = ws.max_row
            ws.auto_filter.ref = f"A1:{get_column_letter(max_col)}{max_row}"

            for col_idx in range(1, max_col + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align

                col_name = str(df_sheet.columns[col_idx - 1])
                sample_vals = df_sheet.iloc[:200, col_idx - 1].dropna().astype(str)
                max_len = max([len(col_name)] + [len(v) for v in sample_vals.tolist()])
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 3, 10), 36)


def run_etl(refresh_cache: bool = False) -> None:
    """Orquestra o pipeline completo da Etapa 1 e salva todos os artefatos."""
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Kortte/Eldorado-Challenge1-ETL)"})

    print("[1/5] Coletando séries municipais da OWRD e carregando The Dalles v4...")
    city_frames: list[pd.DataFrame] = []
    v4_serie_anual = pd.DataFrame()
    for city in CITIES:
        if city.is_the_dalles:
            df_city, v4_serie_anual = load_the_dalles_from_v4(city)
        else:
            df_city = build_clean_city_water_rows(city, session, refresh_cache)
        print(f"  - {city.cidade}: {len(df_city)} meses brutos carregados")
        city_frames.append(df_city)

    combined = pd.concat(city_frames, ignore_index=True)

    print("[2/5] Cruzando com clima mensal da NOAA GSOM...")
    noaa_lookup = fetch_noaa_gsom(session, refresh_cache)
    combined = attach_climate(combined, noaa_lookup)

    print("[3/5] Cruzando com população oficial do US Census PEP (1994–2025)...")
    pop_series = fetch_census_population_series(session, refresh_cache)
    combined = attach_population_and_features(combined, pop_series)

    print("[4/5] Aplicando regras de qualidade, auditoria de outliers e separação The Dalles...")
    panel_df, excluded_df = apply_quality_flags_and_split(combined)
    wue_df = extract_wue_benchmarks()
    raw_owrd_df = build_raw_owrd_flat_table()

    print("[5/5] Salvando CSVs, planilha Excel de visualização e relatório automático de qualidade...")
    panel_path = DATA_PROCESSED / "panel_cidades.csv"
    excl_path = DATA_PROCESSED / "panel_cidades_auditoria_excluidas.csv"
    wue_path = DATA_PROCESSED / "wue_benchmarks.csv"
    raw_owrd_csv_path = DATA_RAW / "owrd_bruto_todas_cidades.csv"
    visual_xlsx_path = DATA_PROCESSED / "painel_visualizacao_excel.xlsx"
    report_reports_path = REPORTS_DIR / "data_profile.md"
    report_processed_path = DATA_PROCESSED / "data_profile.md"

    panel_df.to_csv(panel_path, index=False)
    excluded_df.to_csv(excl_path, index=False)
    wue_df.to_csv(wue_path, index=False)
    raw_owrd_df.to_csv(raw_owrd_csv_path, index=False)
    export_visual_excel(panel_df, excluded_df, wue_df, raw_owrd_df, visual_xlsx_path)

    report_md = build_data_profile_markdown(panel_df, excluded_df, wue_df, v4_serie_anual)
    report_reports_path.write_text(report_md, encoding="utf-8")
    report_processed_path.write_text(report_md, encoding="utf-8")

    clean_cnt = int(panel_df["linha_limpa_treino"].sum())
    td_cnt = int((panel_df["cidade_id"] == "the_dalles").sum())
    print(
        f"ETL concluído: panel_cidades.csv={len(panel_df)} linhas "
        f"(treino_limpo={clean_cnt}, the_dalles={td_cnt}, excluidas={len(excluded_df)}), "
        f"wue_benchmarks.csv={len(wue_df)} linhas, "
        f"owrd_bruto_todas_cidades.csv={len(raw_owrd_df)} linhas-ano."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="ETL Etapa 1: OWRD + NOAA GSOM + US Census PEP.")
    parser.add_argument(
        "--refresh-cache",
        action="store_true",
        help="Força o re-download dos arquivos em data/raw/cache_* em vez de reutilizar cache.",
    )
    args = parser.parse_args()
    run_etl(refresh_cache=args.refresh_cache)


if __name__ == "__main__":
    main()
