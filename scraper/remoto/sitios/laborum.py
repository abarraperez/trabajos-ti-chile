"""laborum.cl — remotos a nivel nacional (Chromium headless).

1. /empleos-modalidad-remoto.html: avisos con modalidad "Remoto".
2. /empleos-modalidad-hibrido.html (solo con --incluir-hibridos).
3. Búsquedas "remoto" y "teletrabajo": avisos que lo dicen en el título o la
   descripción (la tarjeta de Laborum trae buena parte de la descripción).
"""
from ...comun import Oferta, limpiar, navegador
from ...filtro import coincidencias
from ...sitios.laborum import _EXTRAER, _parsear
from ..modalidad import Opciones, resolver

BASE = "https://www.laborum.cl"
MAX_PAGINAS_SECCION = 60   # 20 avisos por página
MAX_PAGINAS_BUSQUEDA = 10
MODALIDADES = {"remoto", "híbrido", "hibrido", "presencial"}


def _recorrer(page, ruta: str, max_paginas: int):
    vistos = set()
    for p in range(1, max_paginas + 1):
        page.goto(f"{BASE}{ruta}" + (f"?page={p}" if p > 1 else ""),
                  wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_selector('a[href*="/empleos/"]', timeout=20000)
        except Exception:
            return
        if "/404" in page.url:
            return
        nuevos = 0
        for item in page.evaluate(_EXTRAER):
            url = item["href"].split("?")[0]
            if url in vistos:
                continue
            vistos.add(url)
            nuevos += 1
            yield url, item["lineas"]
        if nuevos == 0:
            return
        page.wait_for_timeout(1000)


def _oferta(url: str, lineas: list[str]) -> tuple[Oferta, str | None, str]:
    d = _parsear(lineas)
    titulo = limpiar(d["titulo"])
    etiqueta = next((l for l in lineas if l.strip().lower() in MODALIDADES), None)
    texto = " ".join(lineas)
    o = Oferta(
        sitio="laborum", titulo=titulo, url=url,
        empresa=limpiar(d["empresa"]), ubicacion=limpiar(d["ubicacion"]),
        fecha_publicacion=d["fecha"], descripcion=limpiar(d["descripcion"]),
        coincidencias=coincidencias(titulo),
    )
    return o, etiqueta, texto


def scrape(op: Opciones) -> list[Oferta]:
    ofertas: dict[str, Oferta] = {}
    rutas = [("/empleos-modalidad-remoto.html", MAX_PAGINAS_SECCION)]
    if op.hibridos:
        rutas.append(("/empleos-modalidad-hibrido.html", MAX_PAGINAS_SECCION))
    rutas += [("/empleos-busqueda-remoto.html", MAX_PAGINAS_BUSQUEDA),
              ("/empleos-busqueda-teletrabajo.html", MAX_PAGINAS_BUSQUEDA)]
    with navegador() as page:
        for ruta, max_p in rutas:
            for url, lineas in _recorrer(page, ruta, max_p):
                if url in ofertas:
                    continue
                o, etiqueta, texto = _oferta(url, lineas)
                # la etiqueta "Presencial" no decide: el texto puede decir remoto
                if etiqueta and etiqueta.strip().lower() == "presencial":
                    etiqueta = None
                resolver(o, etiqueta, texto)
                ofertas[url] = o
    return list(ofertas.values())
