# Scraper de goleadores LaLiga

Proyecto simple en Python que scrapea la tabla de goleadores desde:
`https://www.laliga.com/estadisticas/laliga-easports/goleadores`

El resultado se devuelve en JSON (y opcionalmente se guarda en un fichero).

## Estructura actual

- `scrape_laliga_goleadores.py`: scraper principal.
- `goleadores_test.json`: ejemplo de salida (generado ejecutando el scraper con `--max-pages 1`).

## Requisitos

- Python 3
- Paquetes:
  - `requests`
  - `beautifulsoup4`

Instalacion (Windows):

```powershell
py -m pip install requests beautifulsoup4
```

## Uso

Ejecutar y mostrar el JSON en consola (por defecto: hasta 5 paginas):

```powershell
py scrape_laliga_goleadores.py
```

Ejemplo guardando a fichero:

```powershell
py scrape_laliga_goleadores.py --max-pages 5 --sleep 0.5 --out goleadores.json
```

Opciones:

- `--max-pages`: numero maximo de paginas a recorrer (default `5`).
- `--sleep`: pausa (segundos) entre requests (default `0.5`).
- `--out`: ruta del fichero de salida; si no se indica, imprime por pantalla.

## Formato del JSON

El JSON tiene esta forma:

```json
{
  "source_url": "https://www.laliga.com/estadisticas/laliga-easports/goleadores",
  "rows": [
    {
      "nombre": "Mbappé",
      "nombre_url": "https://www.laliga.com/jugador/kylian-mbappe-lottin",
      "equipo": "RMA",
      "equipo_url": "https://www.laliga.com/clubes/real-madrid/estadisticas",
      "gaf": 23,
      "pj": 24,
      "gpp": 0.96
    }
  ],
  "rows_count": 20
}
```

Campos de cada fila:

- `nombre`: jugador
- `nombre_url`: URL del jugador en LaLiga
- `equipo`: codigo del equipo
- `equipo_url`: URL del equipo en LaLiga
- `gaf`: goles a favor (GAF)
- `pj`: partidos jugados (PJ)
- `gpp`: goles por partido (GPP)

## Notas

- La web pagina la tabla; el scraper recorre `/pagina/{n}` hasta llegar a `--max-pages` o hasta que no detecta filas.
- El scraper usa `BeautifulSoup` para localizar las tablas por encabezados y unir `NOMBRE` con `EQUIPO/GAF/PJ/GPP` por posicion.

