"""trabajando.cl — remotos a nivel nacional (Chromium headless).

1. Filtro "Teletrabajo" (jornadas=9).
2. Filtro "Mixta (Teletrabajo + Presencial)" (jornadas=11, solo con
   --incluir-hibridos).
3. Búsqueda "remoto": avisos que lo dicen en el título o la descripción.

Las tarjetas del listado nacional no traen enlace: para obtener la URL del
aviso hay que abrirlo (clic), lo que además muestra la descripción completa.
Por eso solo se abren los avisos que interesan (filtro TI, salvo --todas).
"""
from ...comun import Oferta, limpiar, navegador
from ...filtro import coincidencias
from ..modalidad import Opciones, clasificar, marcar, resolver

BASE = "https://www.trabajando.cl/trabajo-empleo"
MAX_CLICS_MAS = 40   # 15 avisos por "Ver más empleos"

_TARJETAS = """() => [...document.querySelectorAll('.result-box-container')].map((c, i) => ({
  i,
  titulo: c.querySelector('h2 a')?.innerText?.trim() || '',
  empresa: c.querySelector('.type')?.innerText?.trim() || null,
  ubicacion: c.querySelector('.location')?.innerText?.trim() || null,
  fecha: c.querySelector('.date')?.innerText?.trim() || null,
  descripcion: c.querySelector('p.description')?.innerText?.trim() || null,
}))"""


def _cargar_todo(page) -> None:
    for _ in range(MAX_CLICS_MAS):
        boton = page.get_by_role("button", name="Ver más empleos")
        if boton.count() == 0:
            page.wait_for_timeout(3000)
            if page.get_by_role("button", name="Ver más empleos").count() == 0:
                return
            continue
        antes = page.locator(".result-box-container").count()
        boton.first.evaluate("e => e.click()")
        for _ in range(20):
            page.wait_for_timeout(1000)
            if page.locator(".result-box-container").count() > antes:
                break
        else:
            return
        page.wait_for_timeout(2000)


def _abrir(page, i: int, canon_antes: str | None) -> tuple[str | None, str]:
    """Abre la tarjeta i; devuelve (URL canónica del aviso, texto del detalle)."""
    page.locator(".result-box-container h2 a").nth(i).evaluate("e => e.click()")
    canon = None
    for _ in range(15):
        page.wait_for_timeout(700)
        canon = page.evaluate("() => document.querySelector('link[rel=canonical]')?.href")
        if canon and canon != canon_antes and "/trabajo/" in canon:
            break
    else:
        return None, ""
    texto = page.evaluate("() => document.querySelector('.detalleOferta')?.innerText || ''")
    return canon, texto


def scrape(op: Opciones) -> list[Oferta]:
    listados = [("?jornadas=9", "Teletrabajo")]
    if op.hibridos:
        listados.append(("?jornadas=11", "Mixta (Teletrabajo + Presencial)"))
    listados.append(("?palabraClave=remoto", None))

    ofertas: dict[str, Oferta] = {}
    with navegador() as page:
        for query, etiqueta in listados:
            page.goto(BASE + query, wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_selector(".result-box-container h2 a", timeout=30000)
            except Exception:
                continue
            page.wait_for_timeout(2000)
            _cargar_todo(page)
            canon = page.evaluate("() => document.querySelector('link[rel=canonical]')?.href")
            for t in page.evaluate(_TARJETAS):
                titulo = limpiar(t["titulo"])
                if not op.interesa(titulo):
                    continue
                url, texto = _abrir(page, t["i"], canon)
                if not url or url in ofertas:
                    continue
                canon = url
                o = Oferta(
                    sitio="trabajando", titulo=titulo, url=url,
                    empresa=limpiar(t["empresa"]), ubicacion=limpiar(t["ubicacion"]),
                    fecha_publicacion=t["fecha"], descripcion=limpiar(t["descripcion"]),
                    coincidencias=coincidencias(titulo),
                )
                # el extracto de la tarjeta viene cortado: se usa el detalle completo
                if not resolver(o, etiqueta):
                    m, ev = clasificar(texto)
                    marcar(o, m, ev, "descripción")
                ofertas[url] = o
    return list(ofertas.values())
