#!/usr/bin/env python3
"""Tablero privado de alertas: convierte salida/<slug>/ en HTML para leer en el teléfono.

    python3 -I tablero_web.py --destino /var/www/privado/centinela

Esto **no** es el canal público. `feed.py` es el canal público: anonimiza, pasa
por el auditor y publica para que terceros vengan a leer. Este script es lo
contrario y a propósito: vuelca el informe *sin anonimizar*, con nombres de
representantes legales y NIT, porque su único lector es quien tiene que decidir
qué verificar antes de denunciar, y para eso necesita los nombres.

De ahí la única regla que hace cumplir: escribe un `robots.txt` que prohíbe todo
y marca cada página con `noindex`. La protección real es la contraseña del
servidor, no esto; pero si algún día alguien mueve estos archivos al webroot
público por error, el buscador todavía no los indexa.

Nada que se genere aquí debe copiarse a `docs/` ni servirse sin autenticación.
Un indicio con nombre propio y falsos positivos ALTOS no es material publicable.
"""
import argparse
import glob
import html
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))

CSS = """
*{box-sizing:border-box}
body{max-width:52rem;margin:0 auto;padding:1.2rem 1rem 4rem;
     font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
     color:#161616;background:#fff}
h1{font-size:1.4rem;line-height:1.25;margin:0 0 .2rem}
h2{font-size:1.1rem;margin:2.2rem 0 .6rem;padding-bottom:.3rem;border-bottom:1px solid #e3e3e3}
h3{font-size:1rem;margin:1.6rem 0 .4rem}
.sub{color:#5a5a5a;margin:0 0 1.4rem;font-size:.92rem}
.privado{border-left:3px solid #a33;background:#fdf4f4;padding:.8rem .9rem;
         margin:0 0 1.6rem;font-size:.9rem}
.aviso{border-left:3px solid #c9a227;background:#fdfaf0;padding:.8rem .9rem;
       margin:1rem 0;font-size:.9rem}
.metricas{display:flex;flex-wrap:wrap;gap:.6rem;margin:0 0 1.4rem;padding:0;list-style:none}
.metricas li{flex:1 1 7rem;border:1px solid #e3e3e3;border-radius:6px;padding:.6rem .7rem}
.metricas .n{display:block;font-size:1.35rem;font-weight:600;line-height:1.1}
.metricas .et{display:block;color:#5a5a5a;font-size:.78rem;text-transform:uppercase;
              letter-spacing:.03em;margin-top:.15rem}
.cruce{border:1px solid #e3e3e3;border-left:3px solid #0b5aa2;border-radius:6px;
       padding:.7rem .8rem;margin:.6rem 0}
.cruce .ent{font-weight:600}
.cruce .meta{color:#5a5a5a;font-size:.88rem;margin-top:.2rem}
.cruce .val{font-variant-numeric:tabular-nums;font-weight:600}
table{border-collapse:collapse;width:100%;min-width:34rem;margin:.8rem 0;font-size:.9rem}
th,td{border:1px solid #e3e3e3;padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:#f7f7f7;font-weight:600}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
code{background:#f3f3f3;padding:.1rem .3rem;border-radius:3px;font-size:.88em;
     word-break:break-all}
/* Un NIT partido en columna de dígitos no se puede leer ni comparar. */
td code,th code{word-break:normal;white-space:nowrap}
td:first-child{min-width:11rem}
a{color:#0b5aa2}
.det{display:inline-block;background:#eef3f8;color:#0b5aa2;border-radius:3px;
     padding:0 .25rem;font-size:.82rem;font-weight:600;margin-right:.15rem}
footer{margin-top:3rem;padding-top:1rem;border-top:1px solid #e3e3e3;
       color:#5a5a5a;font-size:.85rem}
.vacio{color:#5a5a5a;font-style:italic}
.tabla-scroll{overflow-x:auto}
@media (prefers-color-scheme:dark){
 body{background:#141414;color:#e6e6e6}
 h2,h3{border-color:#2e2e2e}
 .sub,.metricas .et,.cruce .meta,footer{color:#a0a0a0}
 .metricas li,.cruce,th,td{border-color:#2e2e2e}
 th{background:#1d1d1d} code{background:#222}
 .privado{background:#2a1a1a;border-color:#a33}
 .aviso{background:#2a2518;border-color:#c9a227}
 .det{background:#16293a;color:#7db4e8}
 a{color:#7db4e8}
}
"""

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<title>{titulo}</title>
<style>{css}</style>
</head>
<body>
{cuerpo}
<footer>
Tablero privado · generado {generado} (Bogotá)<br>
Origen: <code>{origen}</code>
</footer>
</body>
</html>
"""


def pesos(valor):
    """$1.234.567 — separador de miles con punto, como se lee en Colombia."""
    try:
        return "$" + f"{float(valor):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def fecha_legible(valor):
    """2026-11-30T08:01:06.136700-05:00 -> 2026-11-30 08:01.

    El ISO crudo ocupa media línea en un teléfono y nadie lee los microsegundos.
    """
    if not valor:
        return "—"
    try:
        return datetime.fromisoformat(str(valor)).astimezone(BOGOTA).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return str(valor)


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def detectores_html(lista):
    return "".join(f'<span class="det">{html.escape(str(d))}</span>' for d in lista or [])


def informe_a_html(ruta):
    """Renderiza el informe con pandoc; si no está, cae a texto preformateado.

    No se usa un conversor propio porque el informe trae tablas de Markdown, y
    media conversión que se coma una tabla es peor que mostrar el texto crudo.
    """
    try:
        with open(ruta, encoding="utf-8") as fh:
            md = fh.read()
    except OSError:
        return '<p class="vacio">No se encontró el informe.</p>'
    if shutil.which("pandoc"):
        try:
            salida = subprocess.run(
                ["pandoc", "--from=gfm", "--to=html5", "--no-highlight"],
                input=md, capture_output=True, text=True, timeout=120, check=True,
            ).stdout
            # Las columnas de plata quedan a la derecha; pandoc no hereda el
            # alineado de gfm de forma consistente entre versiones.
            return salida.replace('<td style="text-align: right;">', '<td class="n">') \
                         .replace('<th style="text-align: right;">', '<th class="n">')
        except (subprocess.SubprocessError, OSError):
            pass
    return "<pre>" + html.escape(md) + "</pre>"


def bloque_ambito(slug, datos, estado, enlace_informe):
    cruces = datos.get("cruces") or []
    ranking = datos.get("ranking") or []
    partes = [f"<h2>{html.escape(slug)}</h2>"]

    corrida = fecha_legible(estado.get("ultima_corrida"))
    total_ind = sum(int(r.get("indicios") or 0) for r in ranking)
    fallos = estado.get("fallos") or []
    partes.append(
        '<ul class="metricas">'
        f'<li><span class="n">{len(cruces)}</span><span class="et">cruces</span></li>'
        f'<li><span class="n">{len(ranking)}</span><span class="et">entidades</span></li>'
        f'<li><span class="n">{total_ind}</span><span class="et">indicios</span></li>'
        f'<li><span class="n">{len(fallos)}</span><span class="et">fallos</span></li>'
        "</ul>"
        f'<p class="sub">Última corrida: {html.escape(str(corrida))} · '
        f'<a href="{html.escape(enlace_informe)}">informe completo</a></p>'
    )

    if fallos:
        detalle = ", ".join(html.escape(str(f)) for f in fallos[:8])
        partes.append(
            f'<div class="aviso"><strong>{len(fallos)} detector(es) falló en la última '
            f"corrida.</strong> Lo que no corrió no aparece abajo: {detalle}</div>"
        )

    partes.append("<h3>Donde coinciden dos detectores</h3>")
    if cruces:
        for c in cruces:
            partes.append(
                '<div class="cruce">'
                f'<div class="ent">{html.escape(str(c.get("entidad", "—")))}</div>'
                f'<div class="meta">{html.escape(str(c.get("tipo", "")))} '
                f'<code>{html.escape(str(c.get("llave", "")))}</code> → '
                f'{detectores_html(c.get("detectores"))}</div>'
                f'<div class="meta val">{pesos(c.get("valor"))}</div>'
                "</div>"
            )
    else:
        partes.append('<p class="vacio">Ningún proceso ni proveedor fue señalado por dos '
                      "detectores distintos en esta corrida.</p>")

    if ranking:
        partes.append("<h3>Entidades por número de detectores distintos</h3>"
                      '<div class="tabla-scroll"><table><thead><tr>'
                      "<th>Entidad</th><th>NIT</th><th>Detectores</th>"
                      '<th class="n">Indicios</th><th class="n">Valor expuesto</th>'
                      "</tr></thead><tbody>")
        for r in ranking:
            partes.append(
                "<tr>"
                f'<td>{html.escape(str(r.get("entidad", "—")))}</td>'
                f'<td><code>{html.escape(str(r.get("nit", "—")))}</code></td>'
                f'<td>{detectores_html(r.get("detectores"))}</td>'
                f'<td class="n">{int(r.get("indicios") or 0)}</td>'
                f'<td class="n">{pesos(r.get("valor_expuesto"))}</td>'
                "</tr>"
            )
        partes.append("</tbody></table></div>"
                      "<p class=\"sub\">El valor expuesto es la suma de lo señalado por los "
                      "detectores, no plata perdida: un mismo contrato puede contarse en dos "
                      "filas y la mayoría de los indicios se caen al verificarlos. Sirve para "
                      "priorizar, no para titular.</p>")
    return "\n".join(partes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=os.path.join(BASE, "salida"),
                    help="carpeta que contiene salida/<slug>/")
    ap.add_argument("--destino", required=True, help="carpeta donde escribir el HTML")
    ap.add_argument("--titulo", default="Centinela — alertas")
    args = ap.parse_args()

    ambitos = sorted(d for d in glob.glob(os.path.join(args.salida, "*"))
                     if os.path.isdir(d))
    if not ambitos:
        print(f"sin ámbitos en {args.salida}", file=sys.stderr)
        return 1

    os.makedirs(args.destino, exist_ok=True)
    generado = datetime.now(BOGOTA).strftime("%Y-%m-%d %H:%M")
    escritos = []

    cuerpo = [
        f"<h1>{html.escape(args.titulo)}</h1>",
        '<div class="privado"><strong>Documento privado.</strong> Trae nombres de personas '
        "naturales y NIT sin anonimizar, y los detectores tienen falsos positivos altos. "
        "Cada línea es un indicio reproducible, no una acusación: antes de usar cualquiera "
        "hay que leer su expediente y pedir el documento que falta. No publicar ni reenviar "
        "tal cual.</div>",
    ]

    for carpeta in ambitos:
        slug = os.path.basename(carpeta)
        datos = leer_json(os.path.join(carpeta, "cruces.json"))
        estado = leer_json(os.path.join(carpeta, "estado.json"))
        ruta_informe = os.path.join(carpeta, "informe.md")

        nombre = f"informe-{slug}.html"
        pagina_informe = PAGINA.format(
            titulo=f"{args.titulo} · {slug}", css=CSS, generado=generado,
            origen=html.escape(ruta_informe),
            cuerpo=(f'<h1>{html.escape(slug)}</h1>'
                    '<p class="sub"><a href="index.html">← volver al tablero</a></p>'
                    '<div class="privado"><strong>Documento privado.</strong> Sin anonimizar. '
                    "No publicar ni reenviar tal cual.</div>"
                    + informe_a_html(ruta_informe)),
        )
        ruta_out = os.path.join(args.destino, nombre)
        with open(ruta_out, "w", encoding="utf-8") as fh:
            fh.write(pagina_informe)
        escritos.append(ruta_out)

        cuerpo.append(bloque_ambito(slug, datos, estado, nombre))

    ruta_index = os.path.join(args.destino, "index.html")
    with open(ruta_index, "w", encoding="utf-8") as fh:
        fh.write(PAGINA.format(titulo=args.titulo, css=CSS, generado=generado,
                               origen=html.escape(args.salida),
                               cuerpo="\n".join(cuerpo)))
    escritos.append(ruta_index)

    # Cinturón por si estos archivos terminan algún día en un webroot público.
    ruta_robots = os.path.join(args.destino, "robots.txt")
    with open(ruta_robots, "w", encoding="utf-8") as fh:
        fh.write("User-agent: *\nDisallow: /\n")
    escritos.append(ruta_robots)

    for r in escritos:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
