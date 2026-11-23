"""Uso:  python -m scraper [--sitios laborum,bne] [--todas] [--salida DIR]

Escribe un .txt con JSON en salida/ofertas_tarapaca_<fecha>.txt
"""
import argparse
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

from .filtro import PATRONES, es_tarapaca
from .sitios import SITIOS


def main() -> int:
    ap = argparse.ArgumentParser(description="Ofertas TI/telecom en la Región de Tarapacá")
    ap.add_argument("--sitios", default=",".join(SITIOS), help="lista separada por comas")
    ap.add_argument("--todas", action="store_true",
                    help="incluir también avisos que no calzan con el filtro TI")
    ap.add_argument("--salida", default="salida", help="carpeta de salida")
    args = ap.parse_args()

    elegidos = [s.strip() for s in args.sitios.split(",") if s.strip()]
    desconocidos = [s for s in elegidos if s not in SITIOS]
    if desconocidos:
        ap.error(f"sitios desconocidos: {desconocidos}. Opciones: {list(SITIOS)}")

    ofertas, resumen = [], {}
    for nombre in elegidos:
        t0 = time.time()
        print(f"[{nombre}] scrapeando…", file=sys.stderr, flush=True)
        try:
            brutas, nota = SITIOS[nombre](), None
            if isinstance(brutas, tuple):  # (ofertas, nota) = resultado parcial
                brutas, nota = brutas
            vistas, unicas = set(), []
            for o in brutas:
                if o.url not in vistas:
                    vistas.add(o.url)
                    unicas.append(o)
            # Algunos sitios rellenan con avisos de otras regiones cuando hay
            # pocos locales: se descartan si la ubicación no es de Tarapacá.
            unicas = [o for o in unicas if not o.ubicacion or es_tarapaca(o.ubicacion)]
            filtradas = unicas if args.todas else [o for o in unicas if o.coincidencias]
            ofertas.extend(filtradas)
            resumen[nombre] = {"estado": "parcial" if nota else "ok", "avisos_revisados": len(unicas),
                               "ofertas": len(filtradas), "segundos": round(time.time() - t0, 1)}
            if nota:
                resumen[nombre]["detalle"] = nota
        except Exception as e:  # un sitio caído no detiene a los demás
            traceback.print_exc(file=sys.stderr)
            resumen[nombre] = {"estado": "error", "detalle": f"{type(e).__name__}: {e}",
                               "segundos": round(time.time() - t0, 1)}
        print(f"[{nombre}] {resumen[nombre]}", file=sys.stderr, flush=True)

    ahora = datetime.now().astimezone()
    salida = {
        "generado": ahora.isoformat(timespec="seconds"),
        "region": "Tarapacá (I Región) — Iquique, Alto Hospicio y comunas",
        "rubros": list(PATRONES),
        "filtro_ti": not args.todas,
        "total": len(ofertas),
        "sitios": resumen,
        "ofertas": [o.dict() for o in ofertas],
    }
    carpeta = Path(args.salida)
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / f"ofertas_tarapaca_{ahora:%Y%m%d_%H%M}.txt"
    archivo.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(ofertas)} ofertas → {archivo}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
