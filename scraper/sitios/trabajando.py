"""trabajando.cl — SPA (Nuxt). Se renderiza con Chromium headless, se pulsa
"Ver más empleos" hasta agotar el listado de Tarapacá y se filtra por título."""

from ..comun import Oferta, limpiar, navegador
from ..filtro import coincidencias

URL = "https://www.trabajando.cl/trabajo-empleo/tarapaca"
MAX_CLICS = 120  # 15 avisos por clic

_SELECTOR = 'a[href*="/trabajo-empleo/tarapaca/trabajo/"]'

_EXTRAER = """(sel) => [...document.querySelectorAll(sel)].map(a => {
  let c = a;
  for (let i = 0; i < 5; i++) {
    if (c.parentElement && c.parentElement.innerText.length < 700) c = c.parentElement;
  }
  return {href: a.href, titulo: a.innerText, lineas: c.innerText.split('\\n').map(s => s.trim()).filter(Boolean)};
})"""


_LOCALES = """(sel) => [...document.querySelectorAll(sel)].filter(a => {
  let c = a;
  for (let i = 0; i < 5; i++) {
    if (c.parentElement && c.parentElement.innerText.length < 700) c = c.parentElement;
  }
  return /Tarapac[aá]/i.test(c.innerText);
}).length"""


def _contar(page) -> int:
    return page.locator(_SELECTOR).count()


def scrape() -> list[Oferta]:
    with navegador() as page:
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(_SELECTOR, timeout=30000)
        sin_avance = tandas_ajenas = 0
        locales_antes = page.evaluate(_LOCALES, _SELECTOR)
        for _ in range(MAX_CLICS):
            boton = page.get_by_role("button", name="Ver más empleos")
            if boton.count() == 0:
                # mientras carga, el botón desaparece un momento
                page.wait_for_timeout(int(3 * 1000))
                if page.get_by_role("button", name="Ver más empleos").count() == 0:
                    break
                continue
            antes = _contar(page)
            # clic por JS: el banner de cookies intercepta el clic físico
            boton.first.evaluate("e => e.click()")
            for _ in range(20):
                page.wait_for_timeout(int(1 * 1000))
                if _contar(page) > antes:
                    break
            if _contar(page) > antes:
                sin_avance = 0
                page.wait_for_timeout(int(2 * 1000))  # clics durante la carga se ignoran
                # El listado trae primero Tarapacá y luego otras regiones:
                # se corta tras 2 tandas seguidas sin avisos locales.
                locales = page.evaluate(_LOCALES, _SELECTOR)
                tandas_ajenas = tandas_ajenas + 1 if locales <= locales_antes else 0
                locales_antes = locales
                if tandas_ajenas >= 2:
                    break
            else:
                sin_avance += 1
                if sin_avance >= 3:
                    break
        items = page.evaluate(_EXTRAER, _SELECTOR)

    ofertas, vistos = [], set()
    for it in items:
        url = it["href"].split("?")[0]
        if url in vistos:
            continue
        vistos.add(url)
        titulo = limpiar(it["titulo"])
        lineas = it["lineas"]
        try:
            k = lineas.index(it["titulo"].strip())
        except ValueError:
            k = 0
        fecha = lineas[k - 1] if k > 0 else None
        empresa = lineas[k + 1] if k + 1 < len(lineas) else None
        ubic = lineas[k + 2] if k + 2 < len(lineas) else None
        desc = lineas[k + 3] if k + 3 < len(lineas) else None
        ofertas.append(Oferta(
            sitio="trabajando",
            titulo=titulo,
            url=url,
            empresa=limpiar(empresa),
            ubicacion=limpiar(ubic),
            fecha_publicacion=fecha,
            descripcion=limpiar(desc),
            coincidencias=coincidencias(titulo),
        ))
    return ofertas
