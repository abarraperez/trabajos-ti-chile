"""chiletrabajos.cl — HTML estático. Búsqueda por palabra en Iquique."""
from bs4 import BeautifulSoup

from ..comun import Oferta, get, limpiar, sesion
from ..filtro import PALABRAS_BUSQUEDA, coincidencias

URL = "https://www.chiletrabajos.cl/encuentra-un-empleo"


def _titulo_completo(s, url: str) -> str | None:
    """El listado corta los títulos largos con "…"; el detalle trae el completo."""
    h1 = BeautifulSoup(get(s, url).text, "lxml").select_one("h1.titulo-detalle")
    return limpiar(h1.get_text()) if h1 else None


def scrape() -> list[Oferta]:
    s = sesion()
    ofertas: dict[str, Oferta] = {}
    for palabra in PALABRAS_BUSQUEDA:
        # Parámetros del formulario del sitio: 2 = texto, 13 = ciudad.
        soup = BeautifulSoup(get(s, URL, params={"2": palabra, "13": "iquique"}).text, "lxml")
        for item in soup.select("div.job-item"):
            a = item.select_one("h2.title a")
            if not a or a["href"] in ofertas:
                continue
            metas = item.select("h3.meta")
            empresa = ubic = fecha = None
            if metas:
                ciudad = metas[0].find("a")
                ubic = limpiar(ciudad.get_text()) if ciudad else None
                texto = limpiar(metas[0].get_text()) or ""
                empresa = texto.rsplit(",", 1)[0] if "," in texto else texto
            if len(metas) > 1:
                fecha = limpiar(metas[1].get_text())
            desc = item.select_one("p.description")
            titulo = limpiar(a.get_text()) or ""
            coinc = coincidencias(titulo)
            # Un título cortado puede perder justo el término TI ("…y Transformación…"):
            # solo en ese caso se abre el aviso, para no pedir páginas de más.
            if not coinc and "…" in titulo:
                titulo = _titulo_completo(s, a["href"]) or titulo
                coinc = coincidencias(titulo)
            ofertas[a["href"]] = Oferta(
                sitio="chiletrabajos",
                titulo=titulo,
                url=a["href"],
                empresa=empresa,
                ubicacion=ubic,
                fecha_publicacion=fecha,
                descripcion=limpiar(desc.get_text().replace("Ver más", "")) if desc else None,
                coincidencias=coinc,
            )
    return list(ofertas.values())
