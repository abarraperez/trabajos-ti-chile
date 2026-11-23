"""Convierte las fechas que muestra cada sitio a AAAA-MM-DD.

Formatos vistos: "Hace 2 días", "Publicada hace 1 mes", "Ayer", "Hoy",
"Hace 55 minutos", "Hace 16 horas", "Actualizado hace más de 15 días",
"13 de noviembre", "04 de Noviembre de 2026", "10/11/2026 0:00:00".
Las fechas relativas se calculan desde el momento de la corrida.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from .filtro import normalizar

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
_UNIDAD_DIAS = {"dia": 1, "semana": 7, "mes": 30, "ano": 365}

_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_TEXTO = re.compile(r"(\d{1,2})\s+de\s+([a-z]+)(?:\s+(?:de|del)\s+(\d{4}))?")
_RELATIVA = re.compile(
    r"(?:hace\s+(?:mas\s+de\s+)?|^\s*mas\s+de\s+)(un|una|\d+)\s+(minuto|hora|dia|semana|mes|ano)"
)


def a_iso(texto: str | None, ahora: datetime | None = None) -> str | None:
    """Devuelve 'AAAA-MM-DD' o None si no se reconoce el formato."""
    if not texto:
        return None
    ahora = ahora or datetime.now()
    hoy = ahora.date()
    t = normalizar(texto)

    if m := _ISO.search(t):
        return m.group(0)
    if m := _DMY.search(t):
        d, mth, y = map(int, m.groups())
        return date(y, mth, d).isoformat()
    if m := _TEXTO.search(t):
        d, mes, y = int(m.group(1)), MESES.get(m.group(2)), m.group(3)
        if mes:
            f = date(int(y) if y else hoy.year, mes, d)
            if not y and f > hoy:  # "20 de diciembre" visto en enero = año anterior
                f = f.replace(year=f.year - 1)
            return f.isoformat()
    if "anteayer" in t:
        return (hoy - timedelta(days=2)).isoformat()
    if "ayer" in t:
        return (hoy - timedelta(days=1)).isoformat()
    if "hoy" in t or "recien" in t or "instante" in t:
        return hoy.isoformat()
    if m := _RELATIVA.search(t):
        n = 1 if m.group(1) in ("un", "una") else int(m.group(1))
        unidad = m.group(2)
        if unidad == "minuto":
            return (ahora - timedelta(minutes=n)).date().isoformat()
        if unidad == "hora":
            return (ahora - timedelta(hours=n)).date().isoformat()
        return (hoy - timedelta(days=n * _UNIDAD_DIAS[unidad])).isoformat()
    return None
