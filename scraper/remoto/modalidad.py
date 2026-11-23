"""Clasifica un aviso como remoto / híbrido a partir de su texto.

Busca la evidencia en la etiqueta de modalidad del sitio, el título o la
descripción. En la descripción se exige una frase de modalidad ("trabajo
remoto", "modalidad remota", "100% remoto", "teletrabajo"…) y no basta la
palabra suelta, que aparece en "zonas remotas", "acceso remoto", etc.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from ..comun import Oferta
from ..filtro import coincidencias

_R = r"remot[oa]s?"
_TELE = r"(teletrabajo|home\s*office|trabajo\s+a\s+distancia)"

# 100 % remoto explícito: gana aunque el aviso diga "híbrido" en otra parte.
_REMOTO_TOTAL = re.compile(
    rf"100\s*%\s*({_R}|teletrabajo|online|home\s*office)|({_R}|teletrabajo)\s*100\s*%"
    rf"|full\s*remote|fully\s*remote|(totalmente|completamente)\s+{_R}"
)
_HIBRIDO = re.compile(
    rf"\bhibrid[oa]s?\b|modalidad\s+mixta|\bmixta\s*\(teletrabajo|semi\s*-?\s*presencial"
    rf"|presencial\s*(y|/|-|\+|e)\s*({_R}|teletrabajo)|({_R}|teletrabajo)\s*(y|/|-|\+)\s*presencial"
    rf"|\d\s*(dias?|x\s*\d)\s*(presencial\w*|en\s+(la\s+)?oficina)"
    rf"|(\d|un|uno|dos|tres)\s+dias?\s+(a\s+la\s+semana\s+|al\s+mes\s+|por\s+semana\s+|semanal\w*\s+)?"
    rf"(presencial\w*|en\s+(la\s+)?oficina)"
    rf"|{_R}\s+o\s+presencial|presencial\s+o\s+{_R}"
    rf"|(\d|un|uno|dos|tres|cuatro)\s+dias?\s+(a\s+la\s+semana\s+)?(de\s+)?({_TELE}|{_R})"
    rf"|(viernes|lunes|dia)\s+(de\s+)?{_TELE}"
)
# En el título basta la palabra; en la descripción, una frase de modalidad.
_REMOTO_TITULO = re.compile(rf"\b{_R}\b|{_TELE}|desde\s+(tu|su)\s+(casa|hogar)|\bremote\b|work\s+from\s+home")
_REMOTO_DESCRIPCION = re.compile(
    rf"(trabajo|modalidad|formato|jornada|puesto|cargo|posicion|empleo|rol|oferta|contrato)"
    rf"\s*(:|-|es|de|de\s+trabajo|laboral)?\s*(:)?\s*{_R}"
    rf"|(de|en)\s+(forma|manera|modalidad)\s+{_R}|{_R}\s+(desde|full|total)"
    rf"|\b{_TELE}\b|desde\s+(tu|su)\s+(casa|hogar)|work\s+from\s+home|\bremote\b"
)
# "remoto" que no habla de la modalidad del trabajo.
_FALSO_REMOTO = re.compile(
    rf"(control\w*|operaci\w*|acceso\w*|soporte|asistencia|monitoreo|sensor\w*|camara\w*|equipo\w*"
    rf"|sala\w*|sistema\w*|sitio\w*|estacion\w*|zona\w*|localidad\w*|lugar\w*|area\w*|sector\w*"
    rf"|faena\w*|comunidad\w*|conexion\w*|escritorio\w*|gestion|diagnostico\w*|atencion)\s+(de\s+)?{_R}"
    rf"|centro\s+(integrado\s+)?de\s+operaciones\s+{_R}"
    # beneficios: un bono de home office no dice que el cargo sea remoto
    rf"|(bono|asignacion|aporte|beneficio)\w*\s+(mensual\s+)?(de\s+|por\s+)?({_TELE}|{_R})"
    # tareas hechas a distancia ("operar de forma remota equipos")
    rf"|(oper|monitore|control|gestion|administr|supervis|configur|evalu|entrevist|capacit)\w*"
    rf"(\s+y\s+\w+)?\s+(de|en|via)\s+(forma\s+|manera\s+)?{_R}"
    rf"|(via|en\s+linea\s+o)\s+{_R}"
)
# El aviso dice explícitamente que no es remoto.
_NEGADO = re.compile(
    rf"no\s+(es\s+|se\s+ofrece\s+|considera\s+|hay\s+|corresponde\s+a\s+)?(un\s+)?(trabajo\s+)?(100\s*%\s*)?({_R}|teletrabajo|home\s*office)"
    rf"|sin\s+(teletrabajo|home\s*office)|100\s*%\s*presencial|solo\s+presencial|exclusivamente\s+presencial"
)


def _plano(texto: str) -> str:
    """Minúsculas sin tildes, carácter a carácter (mismos índices que el original)."""
    return "".join(
        (unicodedata.normalize("NFD", c)[0] if c.strip() else " ").lower() for c in texto
    )


def _fragmento(texto: str, m: re.Match, margen: int = 45) -> str:
    a, b = max(0, m.start() - margen), min(len(texto), m.end() + margen)
    frag = " ".join(texto[a:b].split())
    return ("…" if a else "") + frag + ("…" if b < len(texto) else "")


def clasificar(texto: str | None, en_titulo: bool = False) -> tuple[str | None, str | None]:
    """(modalidad, fragmento de evidencia) o (None, None)."""
    if not texto:
        return None, None
    t = _FALSO_REMOTO.sub(lambda m: " " * len(m.group(0)), _plano(texto))
    negado = _NEGADO.search(t)
    if (m := _REMOTO_TOTAL.search(t)) and not negado:
        return "remoto", _fragmento(texto, m)
    if m := _HIBRIDO.search(t):
        return "híbrido", _fragmento(texto, m)
    if negado:
        return None, None
    if m := (_REMOTO_TITULO if en_titulo else _REMOTO_DESCRIPCION).search(t):
        # una descripción que dice "remoto" pero también pide ir presencial
        # (sin decir 100% remoto) se trata como híbrida
        if not en_titulo and (p := _presencial_obligatorio(t)):
            return "híbrido", _fragmento(texto, m) + " / " + _fragmento(texto, p, 30)
        return "remoto", _fragmento(texto, m)
    return None, None


_PRESENCIAL = re.compile(r"\bpresencial\w*")
_SIN_PRESENCIAL = re.compile(r"(sin\s+necesidad|no\s+(se\s+)?requiere|no\s+es|sin\s+ir|no\s+hay\s+que|nunca)\W+(\w+\W+){0,3}$")


def _presencial_obligatorio(t: str) -> re.Match | None:
    """Primer "presencial" que no esté negado ("sin necesidad de ir presencial")."""
    for p in _PRESENCIAL.finditer(t):
        if not _SIN_PRESENCIAL.search(t[max(0, p.start() - 40):p.start()]):
            return p
    return None


def desde_etiqueta(etiqueta: str | None) -> str | None:
    """Etiqueta de modalidad del propio sitio ("Remoto", "Teletrabajo",
    "Presencial y remoto", "Mixta (Teletrabajo + Presencial)", "Híbrido")."""
    t = _plano(etiqueta or "")
    if re.search(r"hibrid|mixta|presencial\s+y\s+remot", t):
        return "híbrido"
    if re.search(r"remot|teletrabajo", t):
        return "remoto"
    return None


@dataclass
class Opciones:
    todas: bool = False       # sin filtro TI
    hibridos: bool = False    # aceptar híbridos además de 100 % remoto

    def interesa(self, titulo: str | None) -> bool:
        """¿Vale la pena abrir el detalle de este aviso para verificar?"""
        return self.todas or bool(coincidencias(titulo))

    def acepta(self, modalidad: str | None) -> bool:
        return modalidad == "remoto" or (self.hibridos and modalidad == "híbrido")


def marcar(o: Oferta, modalidad: str | None, evidencia: str | None, fuente: str) -> Oferta:
    o.modalidad = modalidad
    o.evidencia_remoto = (f"{fuente}: {evidencia}" if evidencia else fuente) if modalidad else None
    return o


def resolver(o: Oferta, etiqueta: str | None = None, *textos: str | None) -> bool:
    """Clasifica con lo que trae el listado (etiqueta, título, extracto).
    True si quedó resuelto y no hace falta abrir el detalle."""
    m_tit, ev_tit = clasificar(o.titulo, en_titulo=True)
    if m := desde_etiqueta(etiqueta):
        # etiqueta híbrida pero el título dice "100% remoto" → remoto
        if m == "híbrido" and m_tit == "remoto" and "100" in (ev_tit or ""):
            marcar(o, "remoto", ev_tit, "título")
        else:
            marcar(o, m, etiqueta.strip(), "etiqueta del sitio")
        return True
    if m_tit:
        marcar(o, m_tit, ev_tit, "título")
        return True
    for t in textos:
        m, ev = clasificar(t)
        if m:
            marcar(o, m, ev, "descripción")
            return True
    return False
