"""bne.gob.cl — remotos a nivel nacional (Chromium headless).

BNE no tiene filtro de modalidad y a nivel nacional publica miles de avisos,
así que se usa su buscador con "remoto" y "teletrabajo" y se verifica en el
título o el extracto de cada tarjeta. BNE limita las peticiones seguidas: si
deja de responder, se informa como parcial.
"""
from ...comun import Oferta, limpiar, navegador
from ...filtro import coincidencias
from ...sitios.bne import _CARD, _EXTRAER, _hrefs, _siguiente, _total
from ..modalidad import Opciones, resolver

URL = "https://bne.gob.cl/buscar-empleo"
BUSQUEDAS = ["teletrabajo", "remoto"]
MAX_PAGINAS = 10  # 10 avisos por página


def _buscar(page, palabra: str) -> bool:
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector(_CARD, timeout=60000)
    antes = _hrefs(page)
    page.get_by_placeholder("Profesión, empresa o palabra clave").fill(palabra)
    page.get_by_role("button", name="Buscar").first.evaluate("e => e.click()")
    for _ in range(40):
        page.wait_for_timeout(1000)
        ahora = _hrefs(page)
        if ahora and ahora != antes:
            return True
    return False


def scrape(op: Opciones):
    ofertas: dict[str, Oferta] = {}
    notas = []
    with navegador() as page:
        for palabra in BUSQUEDAS:
            if not _buscar(page, palabra):
                notas.append(f"la búsqueda '{palabra}' no respondió")
                continue
            total = _total(page)
            for _ in range(MAX_PAGINAS):
                page.wait_for_timeout(3000)  # pausa entre páginas
                for it in page.evaluate(_EXTRAER, _CARD):
                    url = (it["href"] or "").split("?")[0]
                    if not url or url in ofertas:
                        continue
                    titulo = limpiar(it["titulo"]) or ""
                    meta = it["meta"] or []
                    o = Oferta(
                        sitio="bne", titulo=titulo, url=url,
                        empresa=limpiar(it["empresa"]),
                        ubicacion=limpiar(meta[0]) if meta else None,
                        fecha_publicacion=limpiar(it["fecha"]),
                        descripcion=(limpiar(it["snippet"]) or "")[:400] or None,
                        coincidencias=coincidencias(titulo),
                    )
                    resolver(o, None, it["snippet"])
                    ofertas[url] = o
                sig = page.get_by_role("button", name="Siguiente")
                if sig.count() == 0 or sig.first.is_disabled() or not _siguiente(page):
                    break
            if total and total > MAX_PAGINAS * 10:
                notas.append(f"'{palabra}': se revisaron {MAX_PAGINAS * 10} de {total}")
    lista = list(ofertas.values())
    return (lista, "parcial: " + "; ".join(notas)) if notas else lista
