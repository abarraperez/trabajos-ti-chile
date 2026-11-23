"""Utilidades compartidas: sesión HTTP, navegador headless y modelo de oferta."""
from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field

import requests

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)
PAUSA = 1.0  # segundos entre peticiones al mismo sitio


@dataclass
class Oferta:
    sitio: str
    titulo: str
    url: str
    empresa: str | None = None
    ubicacion: str | None = None
    fecha_publicacion: str | None = None  # AAAA-MM-DD (se normaliza en __main__)
    fecha_texto: str | None = None        # texto original del sitio
    descripcion: str | None = None
    coincidencias: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)
    id: str | None = None             # hash título + fecha (historial.py)
    nueva: bool | None = None         # no estaba en corridas anteriores
    visto_desde: str | None = None    # primera corrida en que apareció
    modalidad: str | None = None      # scraper remoto: "remoto" / "híbrido"
    evidencia_remoto: str | None = None  # dónde y qué texto lo indica

    def dict(self) -> dict:
        d = asdict(self)
        if not d["extra"]:
            d.pop("extra")
        for k in ("modalidad", "evidencia_remoto"):  # solo en el perfil remoto
            if d[k] is None:
                d.pop(k)
        # id y estado primero, para leer el archivo más fácil
        return {k: d.pop(k) for k in ("id", "nueva", "visto_desde")} | d


def sesion() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "es-CL,es;q=0.9"})
    return s


def get(s: requests.Session, url: str, **kw) -> requests.Response:
    time.sleep(PAUSA)
    r = s.get(url, timeout=30, **kw)
    r.raise_for_status()
    return r


@contextmanager
def navegador():
    """Página de Chromium headless para sitios que renderizan con JavaScript."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(user_agent=UA, locale="es-CL")
        page = ctx.new_page()
        try:
            yield page
        finally:
            browser.close()


def limpiar(t: str | None) -> str | None:
    if t is None:
        return None
    t = " ".join(t.split())
    return t or None
