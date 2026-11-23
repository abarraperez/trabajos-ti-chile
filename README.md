# Ofertas TI — Tarapacá y remotas

Dos scrapers de ofertas laborales de **informática, telecomunicaciones, soporte
y software** sobre los mismos 6 sitios (laborum, trabajando, chiletrabajos,
computrabajo, bne, empleospublicos). La salida es un archivo `.txt` con JSON.

1. **Tarapacá** (`python -m scraper`): ofertas en la Región de Tarapacá
   (I Región: Iquique, Alto Hospicio y comunas).
2. **Remoto** (`python -m scraper.remoto`): ofertas 100 % remotas en todo Chile.
   Ver [Scraper remoto](#scraper-remoto).

Ambos comparten el filtro TI, las fechas, los duplicados y el historial.
También se puede usar como **skill de Claude Code**: ver
[Usarlo con Claude](#usarlo-con-claude-skill).

## Instalación

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

## Uso (Tarapacá)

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

## Scraper remoto

```bash
.venv/bin/python -m scraper.remoto                       # remotos TI en todo Chile
.venv/bin/python -m scraper.remoto --solo-nuevas
.venv/bin/python -m scraper.remoto --incluir-hibridos    # también presencial + remoto
.venv/bin/python -m scraper.remoto --todas               # todos los remotos, sin filtro TI
```

Genera `salida/remoto/ofertas_remoto_AAAAMMDD_HHMM.txt`, con su propio
`salida/remoto/historial.json`.

**Cómo se reconoce un remoto** (`scraper/remoto/modalidad.py`), en este orden:

1. **Etiqueta de modalidad del sitio**: "Remoto" en Computrabajo y Laborum,
   "Teletrabajo" en Trabajando.
2. **Título**: "remoto", "100% remoto", "teletrabajo", "home office", "remote"…
3. **Descripción**: frase de modalidad ("trabajo remoto", "modalidad remota",
   "de forma remota", "100% remoto", "teletrabajo"…). La palabra suelta no basta
   en la descripción porque aparece en "zonas remotas", "acceso remoto",
   "control remoto", etc. Si la tarjeta del listado no lo muestra, se abre el
   aviso para leer la descripción (solo los que pasan el filtro TI, salvo
   `--todas`).

Se marca como **híbrido** (y queda fuera, salvo `--incluir-hibridos`) lo que
dice "híbrido", "mixta", "presencial y remoto", "2 días de teletrabajo",
"viernes de home office", etc. "100% remoto" gana sobre "híbrido". Se descartan
los avisos que dicen "no es remoto" o "100% presencial", y los ubicados en otros
países.

Cada oferta agrega:

```json
"modalidad": "remoto",
"evidencia_remoto": "descripción: …Modalidad de trabajo 100% remota, desde cualquier región…"
```

`evidencia_remoto` dice de dónde salió (etiqueta del sitio, título, descripción
o ficha) y el fragmento de texto, para verificarlo de un vistazo.

| Sitio | Dónde busca |
|---|---|
| Computrabajo | sección `/empleos-en-remoto` + búsquedas "remoto", "teletrabajo", "home office" |
| Laborum | `/empleos-modalidad-remoto.html` + búsquedas "remoto", "teletrabajo" |
| Trabajando | filtro Teletrabajo (`jornadas=9`) + búsqueda "remoto"; hay que abrir cada aviso para obtener su URL |
| Chiletrabajos | búsquedas "remoto", "teletrabajo", "home office", "100% remoto" |
| BNE | buscador con "teletrabajo" y "remoto" (hasta 10 páginas c/u) |
| Empleos Públicos | todas las convocatorias abiertas; se abre la ficha de las TI |

## Usarlo con Claude (skill)

El repositorio es también un plugin de Claude Code con el skill
`buscar-trabajos-ti`. Con él basta con pedirle a Claude, por ejemplo, *"busca
trabajos de informática en Iquique"* o *"¿hay ofertas remotas nuevas de
programador?"*: Claude corre el scraper que corresponda y muestra una tabla con
las ofertas.

Instalación (en Claude Code; repositorio `abarraperez/trabajos-ti-chile`):

```bash
claude plugin marketplace add abarraperez/trabajos-ti-chile
claude plugin install trabajos-ti-chile@trabajos-ti-chile
```

o dentro de una sesión: `/plugin install trabajos-ti-chile --marketplace abarraperez/trabajos-ti-chile`.

- La primera vez el skill instala Python, las dependencias y Chromium (unos
  minutos). Requiere `python3` en el equipo.
- Los resultados quedan en `./ofertas-ti/` de la carpeta donde se use (o en
  `TRABAJOS_TI_SALIDA`).
- Si clonas el repo, el skill ya está disponible dentro de él
  (`.claude/skills/buscar-trabajos-ti`).
- Necesita acceso a internet y un navegador headless, así que está pensado para
  Claude Code; en claude.ai el entorno de ejecución podría no llegar a estos sitios.

## Notas

- Pausa de 1 s entre peticiones al mismo sitio.
- Si un sitio cambia su HTML, el resto sigue funcionando; el error queda en `sitios`.
- Los títulos de Chiletrabajos vienen truncados ("…") desde el propio listado.

## Licencia

[GNU GPL v3](LICENSE). Puedes usar, modificar y redistribuir este código; si
distribuyes una versión modificada, debe publicarse también bajo GPL v3.
