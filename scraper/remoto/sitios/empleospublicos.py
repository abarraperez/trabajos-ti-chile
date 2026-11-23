"""empleospublicos.cl — remotos a nivel nacional.

Convocatorias abiertas de todo Chile (el mismo listado JSON público que usa la
portada). La modalidad casi nunca está en el título, así que para las que
interesan se abre la ficha y se busca teletrabajo/remoto en su texto.
"""
import html

from bs4 import BeautifulSoup

from ...comun import Oferta, get, limpiar, sesion
from ...filtro import coincidencias
from ..modalidad import Opciones, clasificar, marcar, resolver

API = "https://www.empleospublicos.cl/apiConvocatorias.ashx"
PAGE_SIZE = 12


def _ficha(s, url: str) -> str:
    soup = BeautifulSoup(get(s, url).text, "lxml")
    return " ".join(m.get_text(" ", strip=True) for m in soup.select(".detail-template__module"))


def scrape(op: Opciones) -> list[Oferta]:
    s = sesion()
    s.headers["Referer"] = "https://www.empleospublicos.cl/"
    ofertas, pagina, total = [], 1, None
    while total is None or (pagina - 1) * PAGE_SIZE < total:
        data = get(s, API, params={
            "page": pagina, "pageSize": PAGE_SIZE, "status": "Abierta", "sort": "recent",
        }).json()
        total = data.get("total", 0)
        filas = data.get("data") or []
        if not filas:
            break
        for f in filas:
            titulo = limpiar(f.get("Cargo"))
            area = f.get("Área de Trabajo")
            o = Oferta(
                sitio="empleospublicos",
                titulo=titulo,
                url=f.get("url"),
                empresa=limpiar(html.unescape(f.get("Institución / Entidad") or "").strip(" /")),
                ubicacion=limpiar(f"{f.get('Ciudad') or ''}, {f.get('Región') or ''}".strip(", ")),
                fecha_publicacion=f.get("Fecha Inicio"),
                coincidencias=coincidencias(titulo, area),
                extra={
                    "area": area,
                    "tipo_vacante": f.get("Tipo de Vacante"),
                    "renta_bruta": f.get("Renta Bruta"),
                    "cierre": f.get("Fecha Cierre Convocatoria"),
                },
            )
            ofertas.append(o)
            if resolver(o) or not (op.todas or o.coincidencias):
                continue
            try:
                m, ev = clasificar(_ficha(s, o.url))
            except Exception:
                continue  # ficha caída: queda sin modalidad
            marcar(o, m, ev, "ficha")
        pagina += 1
    return ofertas
