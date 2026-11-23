"""laborum.cl — SPA (React). Se renderiza con Chromium headless y se recorre
todo el listado de la Región I (la búsqueda por palabra con región casi
nunca devuelve resultados), filtrando luego por título."""
import re

from ..comun import Oferta, limpiar, navegador
from ..filtro import coincidencias

URL = "https://www.laborum.cl/en-region-i/empleos.html"
MAX_PAGINAS = 40

_EXTRAER = """() => [...document.querySelectorAll('a[href*="/empleos/"]')]
  .filter(a => /-\\d+\\.html$/.test(a.pathname))
  .map(a => ({href: a.href, lineas: a.innerText.split('\\n').map(s => s.trim()).filter(Boolean)}))"""

_FECHA = re.compile(r"^(Publicado|Actualizado)\b", re.I)
_UBIC = re.compile(r",\s*Regi[oó]n\b", re.I)


def _parsear(lineas: list[str]) -> dict:
    i = next((k for k, l in enumerate(lineas) if _FECHA.match(l)), -1)
    titulo = lineas[i + 1] if i + 1 < len(lineas) else (lineas[0] if lineas else "")
    empresa = lineas[i + 2] if i + 2 < len(lineas) else None
    ubic = next((l for l in lineas if _UBIC.search(l)), None)
    desc = next((l for l in lineas[i + 3:] if len(l) > 80), None)
    return {
        "titulo": titulo,
        "empresa": empresa,
        "ubicacion": ubic,
        "fecha": lineas[i] if i >= 0 else None,
        "descripcion": desc[:400] if desc else None,
    }


def scrape() -> list[Oferta]:
    ofertas, vistos = [], set()
    with navegador() as page:
        for p in range(1, MAX_PAGINAS + 1):
            page.goto(URL + (f"?page={p}" if p > 1 else ""), wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_selector('a[href*="/empleos/"]', timeout=20000)
            except Exception:
                break
            if "/404" in page.url:
                break
            nuevos = 0
            for item in page.evaluate(_EXTRAER):
                url = item["href"].split("?")[0]
                if url in vistos:
                    continue
                vistos.add(url)
                nuevos += 1
                d = _parsear(item["lineas"])
                titulo = limpiar(d["titulo"])
                ofertas.append(Oferta(
                    sitio="laborum",
                    titulo=titulo,
                    url=url,
                    empresa=limpiar(d["empresa"]),
                    ubicacion=limpiar(d["ubicacion"]),
                    fecha_publicacion=d["fecha"],
                    descripcion=limpiar(d["descripcion"]),
                    coincidencias=coincidencias(titulo),
                ))
            if nuevos == 0:
                break
            page.wait_for_timeout(int(1 * 1000))
    return ofertas
