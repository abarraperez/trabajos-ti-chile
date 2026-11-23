"""bne.gob.cl (Bolsa Nacional de Empleo) — SPA (Next.js).

Se abre la búsqueda pública de la Región de Tarapacá (idRegion=376) en
Chromium headless, se leen las tarjetas y se avanza con "Siguiente" hasta
recorrer todo el listado; luego se filtra por título.
"""

from ..comun import Oferta, limpiar, navegador
from ..filtro import coincidencias

URL = "https://bne.gob.cl/buscar-empleo?idRegion=376"
MAX_PAGINAS = 40
_CARD = "article.bne-ofertas-card"

_EXTRAER = """(sel) => [...document.querySelectorAll(sel)].map(c => {
  const q = s => c.querySelector(s)?.innerText?.trim() || null;
  const meta = [...c.querySelectorAll('.bne-ofertas-card__meta li')].map(li => li.innerText.trim());
  const a = c.querySelector('a[href*="/ofertas/"]');
  return {
    href: a ? a.href : null,
    titulo: q('.bne-ofertas-card__titulo'),
    empresa: q('.bne-ofertas-card__empresa'),
    meta,
    fecha: q('.bne-ofertas-card__fecha'),
    snippet: q('.bne-ofertas-card__snippet'),
  };
})"""


def _hrefs(page) -> list[str]:
    return [it["href"] for it in page.evaluate(_EXTRAER, _CARD)]


def _total(page) -> int | None:
    m = page.evaluate("() => document.body.innerText.match(/([\\d.]+)\\s+ofertas de empleo/)?.[1]")
    return int(m.replace(".", "")) if m else None


def _recorrer(page, ofertas: dict) -> int | None:
    """Recorre las páginas de una sesión; devuelve el total que informa el sitio."""
    # El listado a veces tarda o no carga a la primera: hasta 3 intentos.
    for intento in range(3):
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_selector(_CARD, timeout=45000)
            break
        except Exception:
            if intento == 2:
                raise
            page.wait_for_timeout(5000)
    total = _total(page)
    for _ in range(MAX_PAGINAS):
        page.wait_for_timeout(3000)  # pausa entre páginas
        for it in page.evaluate(_EXTRAER, _CARD):
            url = (it["href"] or "").split("?")[0]
            if not url or url in ofertas:
                continue
            titulo = limpiar(it["titulo"]) or ""
            meta = it["meta"] or []
            ofertas[url] = Oferta(
                sitio="bne",
                titulo=titulo,
                url=url,
                empresa=limpiar(it["empresa"]),
                ubicacion=limpiar(meta[0]) if meta else None,
                fecha_publicacion=limpiar(it["fecha"]),
                descripcion=(limpiar(it["snippet"]) or "")[:400] or None,
                coincidencias=coincidencias(titulo),
                extra={"jornada": meta[1]} if len(meta) > 1 else {},
            )
        if total and len(ofertas) >= total:
            break
        sig = page.get_by_role("button", name="Siguiente")
        if sig.count() == 0 or sig.first.is_disabled() or not _siguiente(page):
            break
    return total


def scrape():
    """Una sola sesión, con pausas: BNE limita las peticiones seguidas y,
    si se insiste, deja de entregar el listado. Si la paginación se corta,
    devuelve lo leído con una nota de resultado parcial."""
    ofertas: dict[str, Oferta] = {}
    with navegador() as page:
        total = _recorrer(page, ofertas)
    lista = list(ofertas.values())
    if total and len(lista) < total - 5:
        return lista, f"parcial: {len(lista)} de {total} avisos (BNE dejó de paginar)"
    return lista


def _siguiente(page) -> bool:
    """Pulsa "Siguiente" (hasta 3 intentos) y espera a que cambien las tarjetas."""
    antes = _hrefs(page)
    for _ in range(3):
        boton = page.get_by_role("button", name="Siguiente")
        if boton.count():  # desaparece mientras la página carga
            boton.first.evaluate("e => e.click()")
        for _ in range(40):
            page.wait_for_timeout(1000)
            ahora = _hrefs(page)  # vacío mientras muestra el skeleton
            if ahora and ahora != antes:
                return True
    return False
