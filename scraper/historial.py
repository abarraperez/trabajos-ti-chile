"""Identificador de oferta y memoria entre corridas.

- `id_oferta`: hash corto del título normalizado + fecha de publicación.
  Sirve para reconocer el mismo aviso en otra corrida o en otro sitio.
- Historial (`salida/historial.json`): ids y URLs ya vistos, con la fecha
  en que aparecieron por primera vez. Una oferta es "nueva" si ni su id ni
  su URL estaban en el historial. Se revisa también la URL porque las
  fechas aproximadas ("hace más de 15 días") se mueven de una corrida a otra
  y cambiarían el id.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

from .comun import Oferta
from .filtro import normalizar


def titulo_clave(titulo: str | None) -> str:
    """Título sin tildes, mayúsculas, puntuación ni "…" final."""
    t = normalizar(titulo or "").replace("…", " ").replace("...", " ")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return " ".join(t.split())


def id_oferta(o: Oferta) -> str:
    base = f"{titulo_clave(o.titulo)}|{o.fecha_publicacion or ''}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:12]


MAX_DIAS = 45  # cada sitio muestra la fecha distinta ("hace 1 mes", fecha exacta…)


def _mismo_aviso(a: Oferta, b: Oferta) -> bool:
    if a.id == b.id:
        return True
    ta, tb = titulo_clave(a.titulo), titulo_clave(b.titulo)
    truncado = "…" in (a.titulo or "") + (b.titulo or "")
    mismo_titulo = ta == tb or (truncado and min(len(ta), len(tb)) >= 15
                                and (ta.startswith(tb) or tb.startswith(ta)))
    if not mismo_titulo:
        return False
    if not a.fecha_publicacion or not b.fecha_publicacion:
        return True
    fa, fb = date.fromisoformat(a.fecha_publicacion), date.fromisoformat(b.fecha_publicacion)
    return abs((fa - fb).days) <= MAX_DIAS


def unir_duplicados(ofertas: list[Oferta]) -> list[Oferta]:
    """Une el mismo aviso repetido en la corrida (en otro sitio o dos veces):
    mismo id, o mismo título (admite truncado con "…") con fechas a menos de
    MAX_DIAS. Se deja el de título más largo y los demás van a
    `extra.tambien_en`."""
    unicos: list[Oferta] = []
    for o in ofertas:
        base = next((u for u in unicos if _mismo_aviso(u, o)), None)
        if base is None:
            unicos.append(o)
            continue
        if len(o.titulo or "") > len(base.titulo or ""):  # el título completo gana
            o.extra.setdefault("tambien_en", []).extend(base.extra.pop("tambien_en", []))
            o.extra["tambien_en"].append({"sitio": base.sitio, "url": base.url})
            unicos[unicos.index(base)] = o
        else:
            base.extra.setdefault("tambien_en", []).append({"sitio": o.sitio, "url": o.url})
    return unicos


class Historial:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        self.ids: dict[str, dict] = datos.get("ids", {})
        self.urls: dict[str, str] = datos.get("urls", {})  # url -> id

    def marcar(self, o: Oferta, hoy: str) -> None:
        """Fija o.nueva / o.visto_desde y registra la oferta."""
        urls = [o.url] + [x["url"] for x in o.extra.get("tambien_en", [])]
        id_previo = o.id if o.id in self.ids else next(
            (self.urls[u] for u in urls if self.urls.get(u) in self.ids), None)
        previo = self.ids.get(id_previo) if id_previo else None
        if previo:
            # el id se conserva desde la primera vez que se vio, aunque la
            # fecha aproximada o el sitio "principal" cambien entre corridas
            o.id = id_previo
        o.nueva = previo is None
        o.visto_desde = previo["primera_vez"] if previo else hoy
        registro = self.ids.setdefault(o.id, {"primera_vez": o.visto_desde, "titulo": o.titulo})
        registro["ultima_vez"] = hoy
        self.urls[o.url] = o.id
        for extra in o.extra.get("tambien_en", []):
            self.urls[extra["url"]] = o.id

    def guardar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(
            json.dumps({"ids": self.ids, "urls": self.urls}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
