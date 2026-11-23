"""cl.computrabajo.com — HTML estático. Búsqueda por palabra en Tarapacá."""
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..comun import Oferta, get, limpiar, sesion
from ..filtro import PALABRAS_BUSQUEDA, coincidencias

BASE = "https://cl.computrabajo.com"
MAX_PAGINAS = 3


def scrape() -> list[Oferta]:
    s = sesion()
    ofertas = []
    for palabra in PALABRAS_BUSQUEDA:
        for p in range(1, MAX_PAGINAS + 1):
            slug = palabra.replace(" ", "-")
            url = f"{BASE}/trabajo-de-{slug}-en-tarapaca" + (f"?p={p}" if p > 1 else "")
            soup = BeautifulSoup(get(s, url).text, "lxml")
            cards = soup.select("article.box_offer")
            for c in cards:
                a = c.select_one("h2 a")
                if not a:
                    continue
                ps = c.select("p")
                empresa = c.select_one("a[offer-grid-article-company-url]")
                # <p> 0 = (nota) empresa, 1 = ubicación, fs13 = fecha
                ubic = limpiar(ps[1].get_text()) if len(ps) > 1 else None
                fecha = c.select_one("p.fs13")
                titulo = limpiar(a.get_text())
                ofertas.append(Oferta(
                    sitio="computrabajo",
                    titulo=titulo,
                    url=urljoin(BASE, a["href"].split("#")[0]),
                    empresa=limpiar(empresa.get_text()) if empresa else (limpiar(ps[0].get_text()) if ps else None),
                    ubicacion=ubic,
                    fecha_publicacion=limpiar(fecha.get_text()) if fecha else None,
                    coincidencias=coincidencias(titulo),
                ))
            if len(cards) < 20:
                break
    return ofertas
