#!/bin/bash
# Reloj diario de los radicados. Avisa solo si algo venció o está por vencer.
# Este es el que de verdad sostiene la presión jurídica: un término que se
# vence sin que nadie lo note convierte una petición en nada.
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")" || exit 1

# Valores del operador en local.conf, fuera del control de versiones.
# shellcheck source=/dev/null
[ -f local.conf ] && . ./local.conf
TARGET=${TARGET:-}
THREAD=${THREAD:-}

if [ -z "$TARGET" ]; then
  echo "$(date -Is) falta TARGET en local.conf; no hay a donde avisar" >&2
  exit 1
fi

[ -s radicados.json ] || exit 0

OUT=$(/usr/bin/python3 seguimiento.py --vencidos 2>/dev/null)

if [ -n "$OUT" ]; then
  /usr/bin/openclaw message send --channel telegram --target "$TARGET" \
    --thread-id "$THREAD" --message "$OUT"
fi
