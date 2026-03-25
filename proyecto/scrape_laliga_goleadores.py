import argparse
import json
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.laliga.com/estadisticas/laliga-easports/goleadores"


def _clean_text(s: str) -> str:
    return " ".join(s.split()).strip()


def _try_parse_number(value: str) -> Any:
    """
    Convierte valores numéricos típicos (int/float) a tipos nativos.
    Si no es numérico, devuelve el string limpio.
    """
    s = _clean_text(value).replace("\u00a0", " ")
    # Normaliza coma decimal a punto decimal si aparece.
    s = s.replace(",", ".")
    try:
        if s.lower().endswith(".0"):
            # A veces sale como "10.0" para columnas enteras
            f = float(s)
            if f.is_integer():
                return int(f)
        f = float(s)
        if f.is_integer():
            return int(f)
        return f
    except ValueError:
        return _clean_text(value)


def _parse_goleadores_table(html: str, base_url: str) -> List[Dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")

    # La página suele venir con 2 tablas separadas:
    # - Tabla A: una columna `NOMBRE`
    # - Tabla B: columnas `EQUIPO/GAF/PJ/GPP`
    name_table = None
    stats_table = None

    for table in soup.find_all("table"):
        header_cells = table.select("thead tr th")
        if not header_cells:
            header_cells = table.select("tr th")

        headers = [_clean_text(th.get_text(" ", strip=True)) for th in header_cells]
        header_set = {h.upper() for h in headers if h}

        if "NOMBRE" in header_set and len(header_set) <= 2:
            name_table = table
        if {"EQUIPO", "GAF", "PJ", "GPP"}.issubset(header_set):
            stats_table = table

    if not name_table or not stats_table:
        return []

    # Mapeo de índices para la tabla de estadísticas.
    stats_header_cells = stats_table.select("thead tr th")
    if not stats_header_cells:
        stats_header_cells = stats_table.select("tr th")
    stats_headers = [_clean_text(th.get_text(" ", strip=True)) for th in stats_header_cells]
    stats_headers_upper = [h.upper() for h in stats_headers]

    def header_index(headers_upper: List[str], name: str) -> Optional[int]:
        name_upper = name.upper()
        for i, h in enumerate(headers_upper):
            if h == name_upper:
                return i
        for i, h in enumerate(headers_upper):
            if name_upper in h:
                return i
        return None

    idx_equipo = header_index(stats_headers_upper, "EQUIPO")
    idx_gaf = header_index(stats_headers_upper, "GAF")
    idx_pj = header_index(stats_headers_upper, "PJ")
    idx_gpp = header_index(stats_headers_upper, "GPP")
    if idx_equipo is None or idx_gaf is None:
        return []

    name_rows = name_table.select("tbody tr")
    if not name_rows:
        name_rows = name_table.select("tr")
    stats_rows = stats_table.select("tbody tr")
    if not stats_rows:
        stats_rows = stats_table.select("tr")

    rows_count = min(len(name_rows), len(stats_rows))
    results: List[Dict[str, Any]] = []

    for i in range(rows_count):
        name_tr = name_rows[i]
        stats_tr = stats_rows[i]

        name_tds = name_tr.find_all("td")
        stats_tds = stats_tr.find_all("td")
        if not name_tds or not stats_tds:
            continue

        # En la tabla de NOMBRE normalmente hay 1 celda con el enlace al jugador.
        name_a = name_tds[0].find("a")
        nombre = _clean_text(name_a.get_text(" ", strip=True)) if name_a else _clean_text(name_tds[0].get_text(" ", strip=True))
        nombre_url = urljoin(base_url, name_a.get("href")) if name_a and name_a.get("href") else None

        # En la tabla de stats, indexamos por encabezados.
        equipo_td = stats_tds[idx_equipo] if idx_equipo is not None and idx_equipo < len(stats_tds) else None
        equipo_a = equipo_td.find("a") if equipo_td else None
        equipo = _clean_text(equipo_a.get_text(" ", strip=True)) if equipo_a else (_clean_text(equipo_td.get_text(" ", strip=True)) if equipo_td else None)
        equipo_url = urljoin(base_url, equipo_a.get("href")) if equipo_a and equipo_a.get("href") else None

        gaf = _try_parse_number(stats_tds[idx_gaf].get_text(" ", strip=True)) if idx_gaf < len(stats_tds) else None
        pj = _try_parse_number(stats_tds[idx_pj].get_text(" ", strip=True)) if idx_pj is not None and idx_pj < len(stats_tds) else None
        gpp = _try_parse_number(stats_tds[idx_gpp].get_text(" ", strip=True)) if idx_gpp is not None and idx_gpp < len(stats_tds) else None

        if nombre and gaf is not None:
            results.append(
                {
                    "nombre": nombre,
                    "nombre_url": nombre_url,
                    "equipo": equipo,
                    "equipo_url": equipo_url,
                    "gaf": gaf,
                    "pj": pj,
                    "gpp": gpp,
                }
            )

    return results


def build_page_url(page: int, base_url: str) -> str:
    if page <= 1:
        return base_url
    return f"{base_url}/pagina/{page}"


def scrape_goleadores(
    max_pages: int,
    sleep_seconds: float,
    user_agent: str,
) -> List[Dict[str, Any]]:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept-Language": "es-ES,es;q=0.9",
        }
    )

    all_rows: List[Dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        url = build_page_url(page, BASE_URL)
        resp = session.get(url, timeout=30)
        resp.raise_for_status()

        rows = _parse_goleadores_table(resp.text, BASE_URL)
        if not rows:
            # Si no hay filas, paramos (útil si no sabes cuántas páginas hay).
            break

        all_rows.extend(rows)
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return all_rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrapea la tabla de goleadores de LaLiga y la devuelve en JSON.")
    parser.add_argument("--max-pages", type=int, default=5, help="Número máximo de páginas a recorrer (default: 5).")
    parser.add_argument("--sleep", type=float, default=0.5, help="Pausa entre requests (default: 0.5s).")
    parser.add_argument("--out", type=str, default="", help="Ruta para guardar el JSON (si no se indica, solo imprime).")
    args = parser.parse_args()

    user_agent = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )

    data = scrape_goleadores(
        max_pages=args.max_pages,
        sleep_seconds=args.sleep,
        user_agent=user_agent,
    )

    payload = {"source_url": BASE_URL, "rows": data, "rows_count": len(data)}
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

