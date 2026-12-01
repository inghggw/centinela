#!/bin/bash
# Escaneo semanal de Centinela. Calla si no hay indicios nuevos.
# Semanal y no diario a propósito: la contratación no se mueve tan rápido y la
# primera corrida dejó 194 indicios; un aviso diario se vuelve ruido y se deja
# de leer, que es la forma más común de que un vigilante muera.
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")" || exit 1

# Los valores del operador viven en local.conf, que no se versiona: un chat id
# o un dominio propio dentro de un script publicado identifican al autor con
# solo leer el repositorio.
# shellcheck source=/dev/null
[ -f local.conf ] && . ./local.conf
TARGET=${TARGET:-}
THREAD=${THREAD:-}
TABLERO=${TABLERO:-}
TABLERO_URL=${TABLERO_URL:-}
export CENTINELA_UA="${CENTINELA_UA:-}"

if [ -z "$TARGET" ]; then
  echo "$(date -Is) falta TARGET en local.conf; no hay a donde avisar" >&2
  exit 1
fi

for AMBITO in ambitos/*.json; do
  /usr/bin/python3 -I centinela.py --ambito "$AMBITO" --solo-nuevos >/dev/null 2>&1
done

# Tablero web privado (con clave y noindex; ver README). Se regenera aquí y no
# en su propio cron para que la página no pueda quedar mostrando una corrida
# vieja como si fuera la de hoy.
if [ -n "$TABLERO" ] && [ -d "$TABLERO" ]; then
  if /usr/bin/python3 -I tablero_web.py --destino "$TABLERO" >/dev/null 2>&1; then
    chown -R caddy:caddy "$TABLERO" 2>/dev/null
    chmod 640 "$TABLERO"/* 2>/dev/null
  else
    echo "$(date -Is) tablero_web.py falló; la web quedó en la corrida anterior" >&2
  fi
fi

# El aviso se arma leyendo los cruces, no la lista completa: lo que vale la
# pena mirar un lunes por la mañana es donde coinciden dos detectores.
MSG=$(TABLERO_URL="$TABLERO_URL" /usr/bin/python3 - <<'PY'
import json, glob, os

partes = []
for ruta in sorted(glob.glob("salida/*/cruces.json")):
    slug = os.path.basename(os.path.dirname(ruta))
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception:
        continue
    cruces = d.get("cruces", [])
    if not cruces:
        continue
    partes.append(f"*Centinela · {slug}* — {len(cruces)} cruces de detectores")
    for c in cruces[:5]:
        v = f"${c['valor']:,.0f}".replace(",", ".")
        partes.append(f"• {c['entidad']} — {c['tipo']} `{c['llave']}` → {'+'.join(c['detectores'])} · {v}")
    partes.append("")

if partes:
    url = os.environ.get("TABLERO_URL", "").strip()
    if url:
        partes.append(f"Tablero: {url}")
    partes.append("Informe: `salida/*/informe.md`")
    print("\n".join(partes))
PY
)

if [ -n "$MSG" ]; then
  /usr/bin/openclaw message send --channel telegram --target "$TARGET" \
    --thread-id "$THREAD" --message "$MSG"
fi
