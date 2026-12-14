# AGENTS.md

Guía para agentes de IA (Claude Code, Codex, Cursor…) que trabajan en este
repositorio. Para el uso y el formato de salida, ver [README.md](README.md).

## Qué es

Scrapers de ofertas de trabajo TI (informática, telecomunicaciones, soporte,
software) en 6 bolsas de empleo chilenas: laborum.cl, trabajando.cl,
chiletrabajos.cl, cl.computrabajo.com, bne.gob.cl y empleospublicos.cl.

- **Tarapacá** — `python -m scraper`: ofertas en la Región de Tarapacá.
- **Remoto** — `python -m scraper.remoto`: ofertas 100 % remotas en todo Chile.
- **Skill / plugin de Claude Code** — `skills/buscar-trabajos-ti/` envuelve
  ambos scrapers para usarlos conversando con Claude.

Salida: un `.txt` con JSON por corrida, más `historial.json` para marcar
ofertas nuevas. Todo el proyecto (código, comentarios, mensajes, docs) está en
**español**; mantenlo así.

## Estructura

```
scraper/
  __main__.py        perfil Tarapacá (CLI)
  ejecutar.py        corrida común: sitios → fechas → filtro → duplicados → historial → .txt
  comun.py           Oferta (dataclass), sesión HTTP con pausa, navegador Playwright
  filtro.py          TERMINOS TI, PALABRAS_BUSQUEDA, EXCLUIR (ventas), es_tarapaca()
  fechas.py          "hace 2 días", "13 de noviembre"… → AAAA-MM-DD
  historial.py       id = hash(título + fecha), unir_duplicados(), Historial
  sitios/            un módulo por sitio (perfil Tarapacá); scrape() -> list[Oferta]
  remoto/
    __main__.py      perfil remoto (CLI), es_chile()
    modalidad.py     clasificar(): remoto / híbrido / None + evidencia
    sitios/          un módulo por sitio; scrape(op: Opciones) -> list[Oferta]
skills/buscar-trabajos-ti/   SKILL.md + scripts/ejecutar.sh + scripts/resumen.py
.claude/skills/buscar-trabajos-ti -> ../../skills/buscar-trabajos-ti  (enlace para uso local)
.claude-plugin/      plugin.json + marketplace.json (el repo es su propio marketplace)
salida/              resultados e historial (no se versiona)
```

## Comandos

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium

.venv/bin/python -m scraper --sitios computrabajo            # prueba rápida (~45 s)
.venv/bin/python -m scraper.remoto --sitios computrabajo     # prueba rápida remoto
.venv/bin/python -m scraper                                  # completo (~5 min)
.venv/bin/python -m scraper.remoto                           # completo (~10 min)
claude plugin validate .                                     # tras tocar el plugin o el skill
```

No hay suite de tests. Para verificar un cambio:
- Funciones puras (`filtro`, `fechas`, `modalidad`, `historial`): prueba casos
  con `.venv/bin/python -c "…"` antes de correr scrapers.
- Scrapers: corre solo el sitio tocado con `--sitios` y una `--salida` temporal
  (fuera de `salida/`, para no ensuciar el historial real), y revisa
  `avisos_revisados`, `ofertas` y algunos títulos del resultado.
- Las corridas completas tardan: lánzalas en segundo plano.

## Reglas al tocar sitios

- **Sé amable con los sitios.** Respeta las pausas (`PAUSA` en `comun.py`,
  `wait_for_timeout` entre páginas). No bajes pausas ni subas límites de páginas
  sin motivo.
- **BNE limita peticiones seguidas** y luego deja de responder un rato (ni en un
  navegador normal). No lo corras repetidamente para depurar; si falla, que
  quede `parcial` o `error` con el detalle. **Nunca** intentes saltar el
  reCAPTCHA ni ningún límite o bloqueo.
- Usa solo páginas públicas o el mismo JSON público que carga la portada del
  sitio (Empleos Públicos). No llames APIs internas con cabeceras falsificadas.
- **Playwright:** espera con `page.wait_for_timeout(ms)`, nunca `time.sleep`
  (bloquea los eventos del navegador y BNE queda cargando para siempre). Para
  clics, `locator.evaluate("e => e.click()")`: el banner de cookies de
  Trabajando intercepta el clic físico.
- Un sitio que falla no debe tumbar la corrida: deja que la excepción suba a
  `ejecutar.py`, que la registra como `error`. Para resultados incompletos,
  devuelve `(ofertas, "parcial: …")`.
- Si cambias cómo se identifica una oferta (URL, título), piensa en el
  historial: `id` y URL deben seguir siendo estables entre corridas.

## Particularidades de cada sitio (aprendidas a la mala)

- **Computrabajo:** HTML estático. Rellena con avisos de otras regiones cuando
  hay pocos locales (por eso se filtra la ubicación). En la tarjeta, `<p>` 0 es
  empresa (a veces con nota "4,1"), `<p>` 1 es ubicación. Remotos:
  `/empleos-en-remoto`; filtro por palabra: `/trabajo-de-<palabra>-en-remoto`.
- **Chiletrabajos:** HTML estático, 30 por página (`/encuentra-un-empleo/30?2=…`);
  los títulos del listado vienen truncados con "…" (el detalle trae el completo;
  en Tarapacá se abre el aviso si el título cortado no pasa el filtro TI, porque
  el corte puede comerse justo el término: "…y Transformación…").
  No cortar la paginación por recibir menos de 30: seguir mientras haya avisos nuevos.
- **Laborum:** SPA. Región: `/en-region-i/empleos.html?page=N`; remotos:
  `/empleos-modalidad-remoto.html`. La búsqueda por palabra + región casi nunca
  devuelve resultados: se recorre el listado y se filtra.
- **Trabajando:** SPA. El listado `tarapaca` trae primero los avisos locales y
  luego de otras regiones (se corta al acabar los locales). En el listado
  nacional las tarjetas **no traen enlace**: hay que hacer clic y leer
  `link[rel=canonical]` (`/trabajo/<id>-<slug>`); el detalle está en `.detalleOferta`.
  Filtros: `jornadas=9` Teletrabajo, `jornadas=11` Mixta.
- **BNE:** SPA, 10 por página, paginación con botón "Siguiente". Al cambiar de
  página la lista queda vacía un momento (skeleton): esperar a que haya tarjetas
  *y* sean distintas.
- **Empleos Públicos:** `apiConvocatorias.ashx` (JSON público de la portada);
  la ficha del cargo está en `.detail-template__module`.

## Filtro TI y modalidad remota

- `TERMINOS` en `filtro.py` se escriben como se leen ("ingeniero informático");
  cada palabra acepta género y plural. Se evalúan sobre el **título** (y el área
  en Empleos Públicos), no la descripción. `EXCLUIR` saca cargos comerciales.
- `remoto/modalidad.py`: en el título basta la palabra "remoto"; en la
  descripción se exige una frase de modalidad. `_FALSO_REMOTO` descarta "zonas
  remotas", "acceso remoto", "bono home office", "operar de forma remota"…
  Cada ajuste aquí debe venir con casos de prueba, positivos y negativos.
- Al cambiar el filtro o el clasificador, revisa a mano las ofertas cuya
  evidencia es "descripción": ahí aparecen los falsos positivos.

## Convenciones

- Python 3.12+ (se usa con 3.14), tipado ligero, sin dependencias nuevas sin motivo.
- `Oferta.dict()` define el orden de campos del JSON; los campos nuevos opcionales
  se omiten cuando son `None` si solo aplican a un perfil.
- Si cambias el formato de salida, las opciones de la CLI o el comportamiento de
  un sitio, actualiza el README (y el SKILL.md si afecta su uso).
- `salida/` y `.venv/` no se versionan.
- Mensajes de commit en español, estilo `feat:` / `fix:` / `docs:`.
