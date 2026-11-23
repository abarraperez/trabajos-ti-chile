"""empleospublicos.cl — usa el mismo listado JSON público que carga su portada."""
import html

from ..comun import Oferta, get, limpiar, sesion
from ..filtro import coincidencias, es_tarapaca

API = "https://www.empleospublicos.cl/apiConvocatorias.ashx"
PAGE_SIZE = 12  # el mismo tamaño que pide la portada


def scrape() -> list[Oferta]:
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
            region = f.get("Región") or ""
            ciudad = f.get("Ciudad") or ""
            if not es_tarapaca(f"{region} {ciudad}"):
                continue
            titulo = limpiar(f.get("Cargo"))
            area = f.get("Área de Trabajo")
            ofertas.append(Oferta(
                sitio="empleospublicos",
                titulo=titulo,
                url=f.get("url"),
                empresa=limpiar(html.unescape(f.get("Institución / Entidad") or "").strip(" /")),
                ubicacion=limpiar(f"{ciudad}, {region}"),
                fecha_publicacion=f.get("Fecha Inicio"),
                coincidencias=coincidencias(titulo, area),
                extra={
                    "area": area,
                    "tipo_vacante": f.get("Tipo de Vacante"),
                    "renta_bruta": f.get("Renta Bruta"),
                    "cierre": f.get("Fecha Cierre Convocatoria"),
                    "vacantes": f.get("Nº de Vacantes"),
                },
            ))
        pagina += 1
    return ofertas
