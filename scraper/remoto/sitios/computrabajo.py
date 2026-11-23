"""cl.computrabajo.com — remotos a nivel nacional.

1. /empleos-en-remoto: sección del sitio con avisos etiquetados "Remoto".
2. /empleos-hibrido (solo con --incluir-hibridos).
3. Búsquedas "remoto", "teletrabajo", "home office": avisos que lo dicen en el
   título o la descripción aunque no tengan la etiqueta. Si la tarjeta no lo
   muestra, se abre el aviso y se lee su descripción.
"""
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ...comun import Oferta, get, limpiar, sesion
from ...filtro import coincidencias
from ..modalidad import Opciones, clasificar, marcar, resolver

BASE = "https://cl.computrabajo.com"
MAX_PAGINAS_SECCION = 40   # 20 avisos por página
MAX_PAGINAS_BUSQUEDA = 5
BUSQUEDAS = ["remoto", "teletrabajo", "home-office"]


def _tarjetas(soup) -> list[tuple[Oferta, str | None]]:
    out = []
    for c in soup.select("article.box_offer"):
        a = c.select_one("h2 a")
        if not a:
            continue
        ps = c.select("p")
        empresa = c.select_one("a[offer-grid-article-company-url]")
        fecha = c.select_one("p.fs13")
        icono = c.select_one("span.i_home_office")
        titulo = limpiar(a.get_text())
        o = Oferta(
            sitio="computrabajo",
            titulo=titulo,
            url=urljoin(BASE, a["href"].split("#")[0]),
            empresa=limpiar(empresa.get_text()) if empresa else (limpiar(ps[0].get_text()) if ps else None),
            ubicacion=limpiar(ps[1].get_text()) if len(ps) > 1 else None,
            fecha_publicacion=limpiar(fecha.get_text()) if fecha else None,
            coincidencias=coincidencias(titulo),
        )
        out.append((o, limpiar(icono.parent.get_text()) if icono else None))
    return out


def _descripcion(s, url: str) -> str:
    soup = BeautifulSoup(get(s, url).text, "lxml")
    partes = [t.get_text(" ", strip=True) for t in soup.select("div.box_detail span.tag")]
    caja = soup.select_one("div.box_detail div.mb40.pb40.bb1")
    if caja:
        for p in caja.select("p.fc_aux"):  # "Palabras clave: …" (SEO)
            p.decompose()
        partes.append(caja.get_text(" ", strip=True))
    return " ".join(partes)


def _recorrer(s, ruta: str, max_paginas: int):
    for p in range(1, max_paginas + 1):
        soup = BeautifulSoup(get(s, f"{BASE}{ruta}" + (f"?p={p}" if p > 1 else "")).text, "lxml")
        tarjetas = _tarjetas(soup)
        yield from tarjetas
        if len(tarjetas) < 20:
            break


def scrape(op: Opciones) -> list[Oferta]:
    s = sesion()
    ofertas: dict[str, Oferta] = {}

    secciones = [("/empleos-en-remoto", "Remoto")]
    if op.hibridos:
        secciones.append(("/empleos-hibrido", "Presencial y remoto"))
    for ruta, etiqueta_seccion in secciones:
        for o, etiqueta in _recorrer(s, ruta, MAX_PAGINAS_SECCION):
            if o.url not in ofertas:
                resolver(o, etiqueta or etiqueta_seccion)
                ofertas[o.url] = o

    for palabra in BUSQUEDAS:
        for o, etiqueta in _recorrer(s, f"/trabajo-de-{palabra}", MAX_PAGINAS_BUSQUEDA):
            if o.url in ofertas:
                continue
            ofertas[o.url] = o
            if resolver(o, etiqueta) or not op.interesa(o.titulo):
                continue
            m, ev = clasificar(_descripcion(s, o.url))
            marcar(o, m, ev, "descripción")
    return list(ofertas.values())
