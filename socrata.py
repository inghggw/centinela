#!/usr/bin/env python3
"""Cliente Socrata para datos.gov.co con reintentos y congelado de evidencia.

A diferencia de scripts/socrata.py, este devuelve además la URL exacta consultada
y el instante de la consulta, para que un hallazgo pueda defenderse después:
sin la consulta y la fecha, una fila suelta no prueba nada.
"""
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DOMAIN = "https://www.datos.gov.co/resource/"

# El User-Agent por omisión es genérico a propósito.
#
# Un UA propio del estilo "centinela/1.0" se siente correcto —anuncia quién
# consulta— pero es un identificador único que queda en el registro del
# servidor junto a la IP de origen. Si el proyecto se publica con ese mismo
# nombre, el UA enlaza el nombre público con la IP que hizo las consultas, y
# de ahí con quien paga esa IP. Es una cadena de atribución completa que arma
# el propio autor y que no cuesta nada evitar.
#
# Quien opere con cara institucional —una veeduría— sí quiere identificarse:
# para eso está CENTINELA_UA en local.conf. Esto no elude ningún control: la
# API es pública, anónima y sin registro.
UA_GENERICO = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0 Safari/537.36"
)
# .strip() y el `or`: la variable exportada vacía desde local.conf llega como
# cadena vacía, no como ausente, y sin esto se enviaría un User-Agent vacío.
UA = os.environ.get("CENTINELA_UA", "").strip() or UA_GENERICO


def build_url(dataset: str, params: dict) -> str:
    limpio = {k: v for k, v in params.items() if v is not None}
    return DOMAIN + dataset + ".json?" + urllib.parse.urlencode(limpio)


def consultar(dataset: str, params: dict, reintentos: int = 6, timeout: int = 60):
    """Devuelve (filas, metadatos). Lanza RuntimeError si agota los reintentos."""
    url = build_url(dataset, params)
    ultimo = None
    for i in range(reintentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                crudo = r.read()
            filas = json.loads(crudo)
            meta = {
                "url": url,
                "dataset": dataset,
                "consultado_en": datetime.now(timezone.utc).isoformat(),
                "filas": len(filas),
                "sha256_respuesta": hashlib.sha256(crudo).hexdigest(),
                "intentos": i + 1,
            }
            return filas, meta
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(3 + i * 3)
    raise RuntimeError(f"Socrata falló tras {reintentos} intentos: {ultimo}\nURL: {url}")


def soql(where=None, select=None, group=None, having=None, order=None, limit=None, offset=None):
    """Arma el dict de parámetros $ de Socrata sin tener que escribir los $ a mano."""
    return {
        "$where": where,
        "$select": select,
        "$group": group,
        "$having": having,
        "$order": order,
        "$limit": limit,
        "$offset": offset,
    }


# Además de módulo, es ejecutable. El boletín público le dice al lector
# «reproduce este punto con socrata.py», y esa promesa es el eje del método: sin
# este bloque el comando no hacía nada y el boletín pedía un acto de fe.
def _main():
    import sys

    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(
            "Consulta un dataset de datos.gov.co y escribe JSON.\n\n"
            "  socrata.py <dataset> [<clausula where>] [--select=...] [--order=...]\n"
            "                       [--group=...] [--having=...] [--limit=N]\n\n"
            "Ejemplo:\n"
            "  python3 -I socrata.py p6dx-8zbt \"id_del_proceso='CO1.REQ.11398326'\"\n"
        )
        return 0

    dataset, params = args[0], {}
    for a in args[1:]:
        if a.startswith("--"):
            clave, _, val = a[2:].partition("=")
            params["$" + clave] = val
        else:
            params["$where"] = a
    params.setdefault("$limit", "100")

    filas, meta = consultar(dataset, params)
    # La procedencia va por stderr para no contaminar el JSON de stdout: así se
    # puede encadenar con jq y al mismo tiempo queda constancia de qué se pidió.
    print(f"# {meta['filas']} fila(s) · {meta['consultado_en']}", file=sys.stderr)
    print(f"# sha256 {meta['sha256_respuesta']}", file=sys.stderr)
    print(f"# {meta['url']}", file=sys.stderr)
    print(json.dumps(filas, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
