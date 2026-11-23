"""Scraper 1 — ofertas TI en la Región de Tarapacá.

Uso:  python -m scraper [--sitios laborum,bne] [--todas] [--solo-nuevas] [--salida DIR]
Escribe un .txt con JSON en salida/ofertas_tarapaca_<fecha>.txt
(El scraper de ofertas remotas nacionales es `python -m scraper.remoto`.)
"""
import argparse
import sys

from .ejecutar import argumentos_comunes, ejecutar
from .filtro import PALABRAS_BUSQUEDA, TERMINOS, es_tarapaca
from .sitios import SITIOS


def main() -> int:
    ap = argparse.ArgumentParser(description="Ofertas TI/telecom en la Región de Tarapacá")
    argumentos_comunes(ap, SITIOS, "salida")
    args = ap.parse_args()
    return ejecutar(
        ap, args, SITIOS,
        prefijo="ofertas_tarapaca",
        cabecera={
            "region": "Tarapacá (I Región) — Iquique, Alto Hospicio y comunas",
            "terminos": TERMINOS,
            "palabras_busqueda": PALABRAS_BUSQUEDA,
        },
        # Algunos sitios rellenan con avisos de otras regiones cuando hay
        # pocos locales: se descartan si la ubicación no es de Tarapacá.
        ubicacion_valida=es_tarapaca,
        pasa_filtro=lambda o: args.todas or bool(o.coincidencias),
    )


if __name__ == "__main__":
    sys.exit(main())
