"""Scraper 2 — ofertas remotas a nivel nacional (Chile).

Uso:  python -m scraper.remoto [--todas] [--incluir-hibridos] [--solo-nuevas]
                               [--sitios laborum,computrabajo] [--salida DIR]

Busca avisos 100 % remotos: con la etiqueta de modalidad del sitio, o que
dicen "remoto", "100% remoto", "teletrabajo", "home office"… en el título o la
descripción. Por defecto solo cargos TI (mismos TERMINOS que el scraper de
Tarapacá); --todas trae todos los remotos.
Escribe salida/remoto/ofertas_remoto_<fecha>.txt
"""
import argparse
import re
import sys

from ..ejecutar import argumentos_comunes, ejecutar
from ..filtro import TERMINOS, normalizar
from .modalidad import Opciones
from .sitios import SITIOS

# Avisos de otros países (solo se aceptan ofertas en Chile).
_EXTRANJERO = re.compile(
    r"\b(argentina|peru|colombia|mexico|espana|uruguay|paraguay|bolivia|ecuador|venezuela"
    r"|brasil|brazil|estados unidos|usa|costa rica|panama|guatemala|republica dominicana)\b"
)


def es_chile(ubicacion: str) -> bool:
    return not _EXTRANJERO.search(normalizar(ubicacion))


def main() -> int:
    ap = argparse.ArgumentParser(description="Ofertas remotas a nivel nacional (Chile)")
    argumentos_comunes(ap, SITIOS, "salida/remoto")
    ap.add_argument("--incluir-hibridos", action="store_true",
                    help="aceptar también avisos híbridos (presencial + remoto)")
    args = ap.parse_args()
    op = Opciones(todas=args.todas, hibridos=args.incluir_hibridos)
    return ejecutar(
        ap, args, SITIOS,
        prefijo="ofertas_remoto",
        cabecera={
            "alcance": "Chile (nacional), modalidad remota",
            "incluye_hibridos": op.hibridos,
            "terminos": TERMINOS,
        },
        ubicacion_valida=es_chile,
        pasa_filtro=lambda o: op.acepta(o.modalidad) and (op.todas or bool(o.coincidencias)),
        llamar=lambda fn: fn(op),
    )


if __name__ == "__main__":
    sys.exit(main())
