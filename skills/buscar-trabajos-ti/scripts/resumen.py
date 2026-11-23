"""Resume un archivo de ofertas (.txt con JSON) como Markdown legible.

Uso: python3 resumen.py ARCHIVO [--solo-nuevas] [--max N]
Solo usa la biblioteca estándar.
"""
import argparse
import json
import sys


def celda(t, largo=70):
    t = " ".join(str(t or "—").split()).replace("|", "/")
    return t if len(t) <= largo else t[: largo - 1] + "…"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--solo-nuevas", action="store_true")
    ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args()

    with open(a.archivo, encoding="utf-8") as f:
        d = json.load(f)
    ofertas = [o for o in d["ofertas"] if o.get("nueva") or not a.solo_nuevas]
    remoto = any("modalidad" in o for o in d["ofertas"]) or "alcance" in d

    titulo = "Ofertas TI remotas — Chile" if remoto else "Ofertas TI — Región de Tarapacá"
    print(f"## {titulo}\n")
    print(f"Generado: {d['generado']} · Ofertas: {d['total']} · Nuevas: {d['nuevas']}"
          + (f" · Duplicados unidos: {d['duplicados_unidos']}" if d.get("duplicados_unidos") else ""))
    print("\n**Sitios:** " + " · ".join(
        f"{s}: {v.get('ofertas', 0)} ({v['estado']})" for s, v in d["sitios"].items()))
    problemas = {s: v["detalle"] for s, v in d["sitios"].items() if v["estado"] != "ok"}
    for s, det in problemas.items():
        print(f"- ⚠ {s}: {celda(det, 160)}")
    print()

    if not ofertas:
        print("_No hay ofertas" + (" nuevas" if a.solo_nuevas else "") + "._")
        return 0

    cab = "| Fecha | Cargo | Empresa | Ubicación | Sitio |" + (" Evidencia remoto |" if remoto else "")
    print(cab)
    print("|" + "---|" * (cab.count("|") - 1))
    for o in ofertas[: a.max]:
        cargo = f"[{celda(o['titulo'], 60)}]({o['url']})" + (" 🆕" if o.get("nueva") else "")
        fila = f"| {o.get('fecha_publicacion') or '—'} | {cargo} | {celda(o.get('empresa'), 30)} | " \
               f"{celda(o.get('ubicacion'), 30)} | {o['sitio']} |"
        if remoto:
            fila += f" {celda(o.get('evidencia_remoto'), 70)} |"
        print(fila)
    if len(ofertas) > a.max:
        print(f"\n_…y {len(ofertas) - a.max} más en {a.archivo}_")
    return 0


if __name__ == "__main__":
    sys.exit(main())
