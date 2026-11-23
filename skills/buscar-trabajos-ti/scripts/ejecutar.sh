#!/usr/bin/env bash
# Corre uno de los scrapers y deja el resultado en una carpeta de salida.
#
#   ejecutar.sh tarapaca [opciones…]   → ofertas TI en la Región de Tarapacá
#   ejecutar.sh remoto   [opciones…]   → ofertas TI 100 % remotas en todo Chile
#
# Opciones (se pasan tal cual al scraper): --solo-nuevas, --todas,
# --sitios computrabajo,laborum, --incluir-hibridos (solo remoto).
#
# La primera vez crea un entorno de Python e instala dependencias y Chromium
# (tarda unos minutos). Variables opcionales:
#   TRABAJOS_TI_SALIDA  carpeta donde guardar los resultados
#   CLAUDE_PLUGIN_DATA  (la define Claude Code al instalarse como plugin)
set -euo pipefail

PERFIL="${1:-}"
shift || true
case "$PERFIL" in
  tarapaca) MODULO="scraper" ;;
  remoto)   MODULO="scraper.remoto" ;;
  *) echo "Uso: $0 tarapaca|remoto [opciones]" >&2; exit 2 ;;
esac

# Raíz del repo (resuelve enlaces simbólicos: el skill puede venir enlazado
# desde .claude/skills/).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"

# Entorno de Python: en los datos del plugin si está instalado como plugin,
# si no, el .venv del repo.
if [[ -n "${CLAUDE_PLUGIN_DATA:-}" ]]; then
  VENV="$CLAUDE_PLUGIN_DATA/venv"
else
  VENV="$REPO/.venv"
fi
LISTO="$VENV/.instalado"
if [[ ! -f "$LISTO" || "$REPO/requirements.txt" -nt "$LISTO" ]]; then
  echo "Preparando entorno (solo la primera vez)…" >&2
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q -r "$REPO/requirements.txt" >&2
  "$VENV/bin/python" -m playwright install chromium >&2
  touch "$LISTO"
fi

# Carpeta de salida: la del repo si se corre desde el repo; si no, ./ofertas-ti
if [[ -n "${TRABAJOS_TI_SALIDA:-}" ]]; then
  BASE="$TRABAJOS_TI_SALIDA"
elif [[ "$(pwd -P)" == "$REPO" ]]; then
  BASE="$REPO/salida"
else
  BASE="$(pwd -P)/ofertas-ti"
fi
if [[ "$PERFIL" == "remoto" ]]; then SALIDA="$BASE/remoto"; else SALIDA="$BASE"; fi
mkdir -p "$SALIDA"

cd "$REPO"
"$VENV/bin/python" -m "$MODULO" --salida "$SALIDA" "$@"

# Último archivo generado (para resumen.py)
ARCHIVO="$(ls -t "$SALIDA"/ofertas_*.txt | head -1)"
echo "ARCHIVO=$ARCHIVO"
