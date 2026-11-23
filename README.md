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

`scraper/filtro.py` define las categorías (informática, TI, soporte técnico,
mesa de ayuda, software, desarrollo, sistemas, telecomunicaciones, redes,
ciberseguridad, infraestructura TI, datos, tecnología, web). Se evalúa sobre el
**título** (y el área en Empleos Públicos), no la descripción, para evitar falsos
positivos. Se excluyen cargos comerciales (p. ej. "Ejecutivo de Ventas
Telecomunicaciones") y "redes" de agua/eléctricas/húmedas. Además se descartan
avisos cuya ubicación no sea de Tarapacá (Computrabajo rellena con otras
regiones cuando hay pocos resultados).

## Formato de salida

```json
{
  "generado": "2026-11-23T12:00:00-03:00",
  "region": "Tarapacá (I Región) — Iquique, Alto Hospicio y comunas",
  "rubros": ["informática", "computación", "TI", "..."],
  "filtro_ti": true,
  "total": 42,
  "sitios": {
    "computrabajo": {"estado": "ok", "avisos_revisados": 120, "ofertas": 20, "segundos": 38.5},
    "bne": {"estado": "error", "detalle": "TimeoutError: ...", "segundos": 60.1}
  },
  "ofertas": [
    {
      "sitio": "computrabajo",
      "titulo": "Técnico en Informática",
      "url": "https://cl.computrabajo.com/ofertas-de-trabajo/...",
      "empresa": "…",
      "ubicacion": "Iquique, Tarapacá",
      "fecha_publicacion": "Hace 2 días",
      "descripcion": null,
      "coincidencias": ["informática"]
    }
  ]
}
```

`fecha_publicacion` es el texto tal como lo muestra cada sitio ("Hace 2 días",
"16 de Noviembre de 2026", etc.). Empleos Públicos agrega `extra` con área,
tipo de vacante, renta bruta, fecha de cierre y vacantes.

## Notas

- Pausa de 1 s entre peticiones al mismo sitio.
- Si un sitio cambia su HTML, el resto sigue funcionando; el error queda en `sitios`.
- Los títulos de Chiletrabajos vienen truncados ("…") desde el propio listado.
