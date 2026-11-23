"""chiletrabajos.cl — remotos a nivel nacional.

El sitio no tiene filtro de modalidad: se busca "remoto", "teletrabajo" y
"home office" en todo Chile. Si el título o el extracto no lo dicen, se abre
el aviso (descripción + beneficios, que suelen traer "Trabajo 100% remoto").
"""
from bs4 import BeautifulSoup

from ...comun import Oferta, get, limpiar, sesion
from ...filtro import coincidencias
from ..modalidad import Opciones, clasificar, marcar, resolver

URL = "https://www.chiletrabajos.cl/encuentra-un-empleo"
BUSQUEDAS = ["remoto", "teletrabajo", "home office", "100% remoto"]
POR_PAGINA = 30
MAX_PAGINAS = 10


def _detalle(s, url: str) -> tuple[str | None, str]:
    """(título completo, texto del aviso)."""
    soup = BeautifulSoup(get(s, url).text, "lxml")
    h1 = soup.select_one("h1.titulo-detalle")
    caja = soup.select_one("#detalle-oferta div.job-item.detalle")
    return (limpiar(h1.get_text()) if h1 else None), (caja.get_text(" ", strip=True) if caja else "")


def scrape(op: Opciones) -> list[Oferta]:
    s = sesion()
    ofertas: dict[str, Oferta] = {}
    for palabra in BUSQUEDAS:
        for p in range(MAX_PAGINAS):
            url = URL + (f"/{p * POR_PAGINA}" if p else "")
            soup = BeautifulSoup(get(s, url, params={"2": palabra}).text, "lxml")
            items = soup.select("div.job-item")
            nuevos = 0
            for item in items:
                a = item.select_one("h2.title a")
                if not a or a["href"] in ofertas:
                    continue
                nuevos += 1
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
                descripcion = limpiar(desc.get_text().replace("Ver más", "")) if desc else None
                titulo = limpiar(a.get_text())
                o = Oferta(
                    sitio="chiletrabajos", titulo=titulo, url=a["href"], empresa=empresa,
                    ubicacion=ubic, fecha_publicacion=fecha, descripcion=descripcion,
                    coincidencias=coincidencias(titulo),
                )
                ofertas[o.url] = o
                resuelto = resolver(o, None, descripcion)
                truncado = "…" in (titulo or "")
                if resuelto and not truncado:
                    continue
                if not op.interesa(titulo):
                    continue
                completo, texto = _detalle(s, o.url)
                if completo:  # el listado corta los títulos con "…"
                    o.titulo = completo
                    o.coincidencias = coincidencias(completo)
                # se reclasifica con el título completo y el aviso entero
                if not resolver(o, None, descripcion):
                    m, ev = clasificar(texto)
                    marcar(o, m, ev, "descripción")
            # se sigue mientras la página traiga avisos (no se exige que venga llena)
            if not items or (nuevos == 0 and p > 0):
                break
    return list(ofertas.values())
