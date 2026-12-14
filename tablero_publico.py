#!/usr/bin/env python3
"""Publica el boletín como página web: la vista que sí se le puede enviar a alguien.

    python3 -I tablero_publico.py --salida salida/tolima-2026 \
        --destino /var/www/publico/contratacion

Por qué no es `tablero_web.py` sin contraseña. Son tres documentos distintos y
la diferencia no es cosmética:

- `informe.md` y el tablero privado traen hipótesis, severidades, códigos de
  detector y nombres de personas naturales. Es la vista de trabajo de quien
  decide qué verificar. **No se publica nunca**: difundir una valoración propia
  sobre entidades identificadas es exactamente la línea que separa señalar un
  hecho de acusar a alguien.
- El boletín de `boletin.py` publica solo campos del dataset oficial, con lista
  blanca, sin severidades ni hipótesis, con la consulta que reproduce cada
  punto y un encabezado que dice expresamente que nada ahí afirma
  irregularidad. Esa es la pieza publicable, y ya pasa por `revisar-escrito.py`.
- Esto es lo único que falta: ese mismo boletín servido como página, para poder
  mandar un enlace a quien ejerce control político en vez de un archivo adjunto
  que nadie abre.

Así que este programa no decide qué publicar. `boletin.py` ya lo decidió, y aquí
solo se renderiza. Lo que sí hace, y es la razón de que exista en vez de un
`pandoc` suelto en el cron:

1. **Audita antes de escribir.** Compara el HTML final contra los expedientes y
   aborta si aparece el nombre o el documento de cualquier persona natural. Una
   página abierta es irrevocable en la práctica: para cuando alguien avisa, ya
   está copiada. La verificación va antes de publicar, no después.
2. **Corre el auditor de escritos** (`revisar-escrito.py --publico`) y aborta si
   falla. El mismo filtro que se aplica a lo que se manda por correo.
3. **Fecha visible.** La página dice de qué corrida es. Una página abierta que
   muestra datos viejos sin decirlo es una afirmación falsa frente a terceros.
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))

RE_NIT_EMPRESA = re.compile(r"[89]\d{8,9}")

CSS = """
*{box-sizing:border-box}
body{max-width:52rem;margin:0 auto;padding:1.2rem 1rem 4rem;
     font:16px/1.65 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
     color:#161616;background:#fff}
h1{font-size:1.55rem;line-height:1.25;margin:0 0 .4rem}
h2{font-size:1.15rem;margin:2.4rem 0 .6rem;padding-bottom:.3rem;border-bottom:2px solid #0b5aa2}
h3{font-size:1rem;margin:1.8rem 0 .4rem;line-height:1.35}
p{margin:.7rem 0}
blockquote{border-left:3px solid #0b5aa2;background:#f5f9fc;margin:1.4rem 0;
           padding:.9rem 1.1rem;font-size:.93rem;border-radius:0 6px 6px 0}
blockquote p:first-child{margin-top:0}
blockquote p:last-child{margin-bottom:0}
ul{padding-left:1.2rem}
li{margin:.3rem 0}
hr{border:0;border-top:1px solid #e3e3e3;margin:2.4rem 0}
code{background:#f3f3f3;padding:.1rem .3rem;border-radius:3px;font-size:.86em;
     word-break:break-all}
pre{background:#f7f7f7;border:1px solid #e3e3e3;border-radius:6px;padding:.8rem;
    overflow-x:auto;font-size:.85rem}
pre code{background:none;padding:0;word-break:normal}
a{color:#0b5aa2}
.corrida{color:#5a5a5a;font-size:.9rem;margin:0 0 1.2rem}
.aviso{border-left:3px solid #c9a227;background:#fdfaf0;padding:.8rem .9rem;
       margin:1.2rem 0;font-size:.9rem;border-radius:0 6px 6px 0}
footer{margin-top:3rem;padding-top:1rem;border-top:1px solid #e3e3e3;
       color:#5a5a5a;font-size:.85rem}
@media (prefers-color-scheme:dark){
 body{background:#141414;color:#e6e6e6}
 h2{border-color:#2f6fa8}
 .corrida,footer{color:#a0a0a0}
 hr{border-color:#2e2e2e}
 blockquote{background:#16222c;border-color:#2f6fa8}
 code{background:#222} pre{background:#1b1b1b;border-color:#2e2e2e}
 .aviso{background:#2a2518;border-color:#c9a227}
 a{color:#7db4e8}
}
"""

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="{robots}">
<meta name="referrer" content="no-referrer">
<meta name="description" content="Alertas de riesgo en la contratación pública, a partir de los datos abiertos del SECOP. Un riesgo es la posibilidad de que algo ocurra, no el hecho de que haya ocurrido: ninguna alerta afirma irregularidad.">
<title>{titulo}</title>
<style>{css}</style>
</head>
<body>
<p class="corrida">Datos de la corrida del {corrida} (hora de Bogotá). Esta página se
regenera con cada escaneo; si la fecha es vieja, el escaneo falló.</p>
{cuerpo}
<footer>
{pie}
</footer>
</body>
</html>
"""


def es_documento_empresa(doc):
    return bool(RE_NIT_EMPRESA.fullmatch(str(doc or "").strip().rstrip(".")))


def fecha_legible(valor):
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


def datos_personales(ruta_salida):
    """Nombres y documentos de persona natural presentes en los expedientes.

    Es la lista contra la que se audita el HTML. Sale de los expedientes y no de
    una lista escrita a mano: lo que hay que comprobar es que no se publique lo
    que esta corrida encontró, no lo que se recordó al escribir el programa.
    """
    docs, nombres = set(), set()
    for ruta in glob.glob(os.path.join(ruta_salida, "expedientes", "*.json")):
        datos = (leer_json(ruta) or {}).get("datos") or {}
        for kdoc, knom in (("documento_proveedor", "proveedor_adjudicado"),
                           ("identificaci_n_representante_legal", "nombre_representante_legal")):
            doc = str(datos.get(kdoc) or "").strip().rstrip(".")
            if not doc or es_documento_empresa(doc):
                continue
            docs.add(doc)
            nombre = str(datos.get(knom) or "").strip()
            if len(nombre) > 6:
                nombres.add(nombre)
    return docs, nombres


def auditar(texto, ruta_salida):
    """-> lista de fugas. Vacía = se puede publicar."""
    arriba = texto.upper()
    docs, nombres = datos_personales(ruta_salida)
    fugas = [f"documento de identidad {d}" for d in sorted(docs) if d in arriba]
    fugas += [f"nombre de persona natural «{n}»" for n in sorted(nombres)
              if n.upper() in arriba]
    return fugas


def generar_boletin(ruta_salida, destino_md, destino_json, titulo, repo):
    cmd = [sys.executable, "-I", os.path.join(BASE, "boletin.py"),
           "--salida", ruta_salida, "--destino", destino_md, "--json", destino_json]
    if titulo:
        cmd += ["--titulo", titulo]
    if repo:
        cmd += ["--repo", repo]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=BASE)
    if proc.returncode != 0:
        raise RuntimeError(f"boletin.py falló: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def revisar_escrito(ruta_md, repo, identidad_esperada=()):
    """Pasa el boletín por el auditor del propio proyecto. Devuelve (ok, salida).

    Códigos de `revisar-escrito.py`: 0 limpio, 1 solo avisos, 2 hay graves.
    Solo el 2 aborta. Un aviso se imprime y se publica igual, porque pide
    criterio humano y no describe una fuga; tratarlo como bloqueo haría que la
    página nunca se regenere sola y terminaría mostrando datos viejos, que es su
    propia forma de mentir.

    Si el auditor no está o no corre, se trata como fallo y no como permiso: un
    auditor que no se ejecuta no es un auditor que aprobó.
    """
    guion = os.path.join(BASE, "revisar-escrito.py")
    if not os.path.exists(guion):
        return False, "revisar-escrito.py no está en el proyecto"
    cmd = [sys.executable, "-I", guion, ruta_md, "--publico"]
    if repo:
        cmd += ["--repo", repo]
    # El ámbito de vigilancia es público por diseño y el municipio vigilado
    # aparece dentro del nombre de las entidades contratantes. Se declara cadena
    # por cadena, no se silencia la categoría: nombre, correo y teléfono siguen
    # siendo hallazgo grave y abortan la publicación.
    for cadena in identidad_esperada:
        cmd += ["--permitir-identidad", cadena]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=BASE)
    except (subprocess.SubprocessError, OSError) as exc:
        return False, f"no se pudo ejecutar el auditor: {exc}"
    return proc.returncode in (0, 1), (proc.stdout + proc.stderr).strip()


def markdown_a_html(md):
    if not shutil.which("pandoc"):
        raise RuntimeError("falta pandoc: la página quedaría como texto plano y el boletín "
                           "trae tablas y enlaces que se perderían")
    salida = subprocess.run(
        ["pandoc", "--from=gfm", "--to=html5", "--no-highlight"],
        input=md, capture_output=True, text=True, timeout=120, check=True,
    ).stdout
    return (salida.replace('<td style="text-align: right;">', '<td class="n">')
                  .replace('<th style="text-align: right;">', '<th class="n">'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=None,
                    help="carpeta salida/<slug>; por omisión, la única que haya")
    ap.add_argument("--destino", required=True)
    ap.add_argument("--titulo",
                    default="Alertas de riesgo en la contratación pública del Tolima")
    ap.add_argument("--repo", default=os.environ.get("REPO_PUBLICO", "").strip() or None)
    ap.add_argument("--contacto", default=os.environ.get("CONTACTO_PUBLICO", "").strip(),
                    help="correo para derecho de réplica; sin él no se ofrece corrección")
    ap.add_argument("--indexable", action="store_true",
                    help="permitir que los buscadores indexen la página (por omisión, no)")
    ap.add_argument("--identidad-esperada", default=os.environ.get("IDENTIDAD_ESPERADA", ""),
                    help="cadenas de identidad.local.json que este documento lleva a "
                         "propósito, separadas por coma (normalmente el municipio "
                         "vigilado). Se pasan una por una al auditor.")
    ap.add_argument("--saltar-auditor", action="store_true",
                    help="no correr revisar-escrito.py (la auditoría de datos personales "
                         "se hace igual y no es opcional)")
    args = ap.parse_args()

    identidad_esperada = [s.strip() for s in str(args.identidad_esperada).split(",")
                          if s.strip()]

    if args.salida:
        ruta_salida = args.salida
    else:
        candidatos = sorted(d for d in glob.glob(os.path.join(BASE, "salida", "*"))
                            if os.path.isdir(d))
        if len(candidatos) != 1:
            print(f"hay {len(candidatos)} ámbitos en salida/; pasar --salida", file=sys.stderr)
            return 1
        ruta_salida = candidatos[0]

    if not os.path.isdir(ruta_salida):
        print(f"no existe {ruta_salida}", file=sys.stderr)
        return 1

    os.makedirs(args.destino, exist_ok=True)
    tmp_md = os.path.join(args.destino, ".boletin.md")
    tmp_json = os.path.join(args.destino, ".boletin.json")

    try:
        generar_boletin(ruta_salida, tmp_md, tmp_json, args.titulo, args.repo)
        with open(tmp_md, encoding="utf-8") as fh:
            md = fh.read()

        if not args.saltar_auditor:
            ok, detalle = revisar_escrito(tmp_md, args.repo, identidad_esperada)
            if not ok:
                print("el auditor de escritos rechazó el boletín; no se publica nada:",
                      file=sys.stderr)
                print(detalle, file=sys.stderr)
                return 2
            if detalle and "Sin hallazgos" not in detalle:
                print("avisos del auditor (se publica igual, revisar):", file=sys.stderr)
                print(detalle, file=sys.stderr)

        cuerpo = markdown_a_html(md)
    finally:
        for t in (tmp_md, tmp_json):
            if os.path.exists(t):
                os.remove(t)

    estado = leer_json(os.path.join(ruta_salida, "estado.json"))
    corrida = fecha_legible(estado.get("ultima_corrida"))
    generado = datetime.now(BOGOTA).strftime("%Y-%m-%d %H:%M")

    fallos = estado.get("fallos") or []
    if fallos:
        detalle = ", ".join(html.escape(str(f)) for f in fallos[:8])
        cuerpo = (f'<div class="aviso"><strong>Aviso: {len(fallos)} de las consultas falló en '
                  f"esta corrida.</strong> Lo que no corrió no aparece abajo, y esa ausencia "
                  f"no significa que no haya nada: {detalle}</div>\n") + cuerpo

    pie = ("Página generada automáticamente a partir de los datos abiertos de contratación "
           "publicados por las propias entidades en "
           '<a href="https://www.datos.gov.co" rel="noopener">datos.gov.co</a> '
           f"(SECOP I y SECOP II). Renderizada el {generado} sobre la corrida del "
           f"{html.escape(str(corrida))}.<br>"
           "No se publican nombres ni documentos de identidad de personas naturales. "
           "Esta página no imputa responsabilidad a nadie.")
    if args.contacto:
        pie += (" Si considera que un dato aparece aquí indebidamente, o que un punto tiene "
                "explicación documentada, escriba a "
                f'<a href="mailto:{html.escape(args.contacto)}">{html.escape(args.contacto)}</a>'
                " y se corrige o se retira.")

    pagina = PAGINA.format(
        titulo=args.titulo, css=CSS, cuerpo=cuerpo, pie=pie,
        corrida=html.escape(str(corrida)),
        robots="index, follow" if args.indexable else "noindex, nofollow, noarchive")

    fugas = auditar(pagina, ruta_salida)
    if fugas:
        print("ABORTADO: la página contendría datos personales y no se escribió nada.",
              file=sys.stderr)
        for f in fugas:
            print(f"  - {f}", file=sys.stderr)
        return 3

    ruta_index = os.path.join(args.destino, "index.html")
    with open(ruta_index, "w", encoding="utf-8") as fh:
        fh.write(pagina)
    ruta_robots = os.path.join(args.destino, "robots.txt")
    with open(ruta_robots, "w", encoding="utf-8") as fh:
        fh.write("User-agent: *\nAllow: /\n" if args.indexable
                 else "User-agent: *\nDisallow: /\n")

    print(ruta_index)
    print(ruta_robots)
    return 0


if __name__ == "__main__":
    sys.exit(main())
