# Ofertas TI — Región de Tarapacá

Scraper de ofertas laborales de **informática, telecomunicaciones, soporte y
software** en la Región de Tarapacá (I Región: Iquique, Alto Hospicio y comunas).
La salida es un archivo `.txt` que contiene JSON.

## Instalación

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

## Uso

```bash
.venv/bin/python -m scraper                              # los 6 sitios
.venv/bin/python -m scraper --sitios computrabajo,laborum
.venv/bin/python -m scraper --todas                      # sin filtro TI (todos los avisos de la región)
.venv/bin/python -m scraper --solo-nuevas                # solo las que no salieron en corridas anteriores
.venv/bin/python -m scraper --salida otra/carpeta
```

Genera `salida/ofertas_tarapaca_AAAAMMDD_HHMM.txt`. El progreso se imprime en stderr.

## Sitios

| Sitio | Cómo se obtiene | Alcance |
|---|---|---|
| laborum.cl | Chromium headless (SPA) | Todo el listado `en-region-i`, filtrado por título |
| trabajando.cl | Chromium headless (SPA), pulsa "Ver más empleos" | Todo el listado `tarapaca`, filtrado por título |
| chiletrabajos.cl | HTML estático | Búsqueda por cada palabra clave en Iquique |
| cl.computrabajo.com | HTML estático | Búsqueda por cada palabra clave en Tarapacá (hasta 3 páginas) |
| bne.gob.cl | Chromium headless (SPA), pulsa "Siguiente" | Todo el listado `idRegion=376`, filtrado por título |
| empleospublicos.cl | JSON público que carga su propia portada | Convocatorias abiertas, filtradas por región/ciudad |

Cada sitio queda en `sitios` con `"estado"`: `ok`, `parcial` (se leyó solo una
parte, con `detalle`) o `error` (cambio de HTML, caída, bloqueo). Un sitio
caído no detiene a los demás.

**BNE limita peticiones seguidas:** tras varias corridas en pocos minutos deja
de entregar el listado (ni en un navegador normal) por un rato. El scraper usa
una sola sesión con pausas de 3 s entre páginas y, si la paginación se corta,
entrega lo leído como `parcial` en vez de insistir. Conviene no correrlo más de
una vez cada ~30 min.

En los sitios con Playwright las esperas usan `page.wait_for_timeout` (no
`time.sleep`): con `time.sleep` el navegador no procesa eventos y BNE queda
cargando indefinidamente.

## Filtro

`scraper/filtro.py` tiene la lista `TERMINOS`: términos escritos tal como se
leen, agrupados por categoría (informática, computación, TI, soporte, mesa de
ayuda, software, programación, sistemas, telecomunicaciones, redes,
ciberseguridad, infraestructura, datos, tecnología, web y QA). Ejemplos:
"ingeniero informático", "técnico en informática", "programador", "analista
programador", "desarrollador", "soporte TI", "mesa de ayuda", "fibra óptica".

- Se comparan contra el **título** (y el área en Empleos Públicos), no la
  descripción, para evitar falsos positivos.
- Se ignoran mayúsculas y tildes, y cada palabra acepta género y plural:
  "ingeniero informático" calza con "Ingeniera Informática".
- Se excluyen cargos comerciales (p. ej. "Ejecutivo de Ventas
  Telecomunicaciones") y "redes" de agua, eléctricas, húmedas, etc.
- Se descartan avisos cuya ubicación no sea de Tarapacá (Computrabajo rellena
  con otras regiones cuando hay pocos resultados).
- `coincidencias` muestra qué términos calzaron (el más específico).

Para agregar un término basta con sumarlo a `TERMINOS`. `PALABRAS_BUSQUEDA` son
las búsquedas que se hacen en Computrabajo y Chiletrabajos; los demás sitios
recorren todo el listado de la región.

## Formato de salida

Las ofertas vienen ordenadas de la más reciente a la más antigua.

```json
{
  "generado": "2026-11-23T12:00:00-03:00",
  "region": "Tarapacá (I Región) — Iquique, Alto Hospicio y comunas",
  "filtro_ti": true,
  "terminos": {"informática": ["informática", "ingeniero informático", "..."], "...": []},
  "palabras_busqueda": ["informatica", "ingeniero informatico", "..."],
  "total": 42,
  "nuevas": 5,
  "duplicados_unidos": 3,
  "sitios": {
    "computrabajo": {"estado": "ok", "avisos_revisados": 120, "ofertas": 20, "segundos": 38.5},
    "bne": {"estado": "parcial", "detalle": "parcial: 70 de 133 avisos (BNE dejó de paginar)", "...": "..."}
  },
  "ofertas": [
    {
      "id": "350dc812e455",
      "nueva": true,
      "visto_desde": "2026-11-23",
      "sitio": "computrabajo",
      "titulo": "Técnico en Informática",
      "url": "https://cl.computrabajo.com/ofertas-de-trabajo/...",
      "empresa": "…",
      "ubicacion": "Iquique, Tarapacá",
      "fecha_publicacion": "2026-11-21",
      "fecha_texto": "Hace 2 días",
      "descripcion": null,
      "coincidencias": ["técnico en informática"]
    }
  ]
}
```

`fecha_publicacion` es siempre `AAAA-MM-DD` (o `null` si el sitio no la
muestra). Las fechas relativas ("Hace 2 días", "Ayer", "Publicada hace 1 mes")
se calculan desde el momento de la corrida; "hace 1 mes" y "hace más de 15 días"
son aproximadas. `fecha_texto` guarda el texto original del sitio. Empleos
Públicos agrega `extra` con área, tipo de vacante, renta bruta, fecha de cierre
y vacantes.

## Duplicados y ofertas nuevas

Cada corrida es una foto completa de lo publicado en ese momento, así que
repite lo que siga vigente. Para distinguirlo:

- **`id`**: hash corto (12 caracteres) del título normalizado (sin tildes,
  mayúsculas ni puntuación) + `fecha_publicacion`. Si la oferta ya estaba en
  el historial (por id o por cualquiera de sus URLs), conserva el id de la
  primera vez, aunque su fecha aproximada o el sitio principal cambien.
- **Duplicados en la misma corrida** (el mismo aviso en dos sitios, o
  repetido): se unen si tienen el mismo `id`, o el mismo título (admite el
  truncado "…" de Chiletrabajos) con fechas a menos de 45 días, porque cada
  sitio muestra la fecha distinta ("hace 1 mes" vs. fecha exacta). Queda el de
  título más completo y los demás van en `extra.tambien_en`. El total unido se
  informa en `duplicados_unidos`.
- **Historial** (`salida/historial.json`): ids y URLs ya vistos. Cada oferta
  trae `nueva` (true si no estaba en ninguna corrida anterior) y `visto_desde`
  (fecha de la primera corrida en que apareció). Se revisa también la URL porque
  las fechas aproximadas ("hace más de 15 días") se mueven entre corridas y
  cambian el `id`. Para empezar de cero basta con borrar el archivo. Las
  corridas con `--todas` no lo modifican.

## Notas

- Pausa de 1 s entre peticiones al mismo sitio.
- Si un sitio cambia su HTML, el resto sigue funcionando; el error queda en `sitios`.
- Los títulos de Chiletrabajos vienen truncados ("…") desde el propio listado.
