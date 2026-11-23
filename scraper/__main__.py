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

from .fechas import a_iso
from .filtro import PALABRAS_BUSQUEDA, TERMINOS, es_tarapaca
from .historial import Historial, id_oferta, unir_duplicados
from .sitios import SITIOS


def main() -> int:
    ap = argparse.ArgumentParser(description="Ofertas TI/telecom en la Región de Tarapacá")
    ap.add_argument("--sitios", default=",".join(SITIOS), help="lista separada por comas")
    ap.add_argument("--todas", action="store_true",
                    help="incluir también avisos que no calzan con el filtro TI")
    ap.add_argument("--salida", default="salida", help="carpeta de salida")
    ap.add_argument("--solo-nuevas", action="store_true",
                    help="escribir solo las ofertas que no estaban en corridas anteriores")
    args = ap.parse_args()

    elegidos = [s.strip() for s in args.sitios.split(",") if s.strip()]
    desconocidos = [s for s in elegidos if s not in SITIOS]
    if desconocidos:
        ap.error(f"sitios desconocidos: {desconocidos}. Opciones: {list(SITIOS)}")

    ofertas, resumen = [], {}
    inicio = datetime.now()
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
            for o in unicas:  # fecha unificada AAAA-MM-DD; se guarda el texto original
                o.fecha_texto = o.fecha_publicacion
                o.fecha_publicacion = a_iso(o.fecha_texto, inicio)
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

    # id = hash(título + fecha); mismo id en esta corrida = mismo aviso
    for o in ofertas:
        o.id = id_oferta(o)
    total_bruto = len(ofertas)
    ofertas = unir_duplicados(ofertas)

    # nuevas vs. ya vistas en corridas anteriores
    carpeta = Path(args.salida)
    historial = Historial(carpeta / "historial.json")
    hoy = inicio.date().isoformat()
    for o in ofertas:
        historial.marcar(o, hoy)
    if not args.todas:  # el historial guarda solo ofertas TI
        historial.guardar()
    nuevas = sum(1 for o in ofertas if o.nueva)
    if args.solo_nuevas:
        ofertas = [o for o in ofertas if o.nueva]

    # más recientes primero; las sin fecha al final
    ofertas.sort(key=lambda o: o.fecha_publicacion or "", reverse=True)

    ahora = datetime.now().astimezone()
    salida = {
        "generado": ahora.isoformat(timespec="seconds"),
        "region": "Tarapacá (I Región) — Iquique, Alto Hospicio y comunas",
        "filtro_ti": not args.todas,
        "solo_nuevas": args.solo_nuevas,
        "terminos": TERMINOS,
        "palabras_busqueda": PALABRAS_BUSQUEDA,
        "total": len(ofertas),
        "nuevas": nuevas,
        "duplicados_unidos": total_bruto - len(ofertas) if not args.solo_nuevas else None,
        "sitios": resumen,
        "ofertas": [o.dict() for o in ofertas],
    }
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / f"ofertas_tarapaca_{ahora:%Y%m%d_%H%M}.txt"
    archivo.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(ofertas)} ofertas ({nuevas} nuevas) → {archivo}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
