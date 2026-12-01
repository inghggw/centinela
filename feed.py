#!/usr/bin/env python3
"""Canal público del que los demás jalan: sitio estático + feed Atom + JSON.

  python3 -I boletin.py --salida salida/tolima-2026 --destino /tmp/b.md --json /tmp/b.json
  python3 -I feed.py --boletin /tmp/b.md --json /tmp/b.json \\
      --dominio https://USUARIO.github.io/centinela --repo https://github.com/ORG/centinela

Esta es **la pieza de difusión que sí se puede automatizar sin riesgo**, y la
razón es de arquitectura, no de pereza: aquí la herramienta *publica* y el
destinatario *decide venir*. Nadie recibe nada que no pidió, no se trata ningún
dato personal de ningún periodista, no hay cuenta de correo que un proveedor
pueda cerrar por envío masivo, y un boletín publicado tiene fecha verificable
por terceros (el commit, y el archivo web si se le pasa a archive.org).

Lo que se genera va a `docs/`, que es la carpeta que GitHub Pages sirve sin
configurar nada más (Settings → Pages → Source: main /docs). No hay servidor que
mantener ni costo mensual: el canal de difusión es el mismo repositorio que ya
hace públicos el método y los datos.

El feed Atom es la parte que hace el trabajo callado. Una redacción de datos no
se suscribe a un remitente desconocido, pero sí mete una URL de Atom en su
lector; y una veeduría, un concejal o un contralor pueden seguirlo sin que nadie
sepa que lo siguen. Eso invierte la carga: en vez de que tú persigas a veinte
medios cada semana, el que ya está interesado se queda enterado solo.

**Regla que este script hace cumplir, no recomienda:** no publica si
`revisar-escrito.py` encuentra hallazgos en el boletín. Un canal automático que
pueda publicar texto no revisado es un canal que algún día publicará el nombre
de alguien, el hostname de la máquina o un falso positivo, y de forma
irreversible: lo que entra a un feed queda en los lectores de los suscriptores
aunque después se borre del repo.
"""
import argparse
import html
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<link rel="alternate" type="application/atom+xml" title="{titulo}" href="feed.xml">
<style>
 body{{max-width:46rem;margin:0 auto;padding:1.5rem 1.2rem 4rem;
      font:16px/1.65 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1a1a1a}}
 h1{{font-size:1.5rem;line-height:1.3;margin:0 0 .3rem}}
 .sub{{color:#555;margin:0 0 2rem}}
 .aviso{{border-left:3px solid #c9a227;background:#fdfaf0;padding:.9rem 1rem;margin:0 0 2rem;
        font-size:.94rem}}
 ul{{padding-left:1.1rem}} li{{margin:.35rem 0}}
 a{{color:#0b5aa2}} code{{background:#f3f3f3;padding:.1rem .3rem;border-radius:3px;font-size:.9em}}
 footer{{margin-top:3rem;padding-top:1rem;border-top:1px solid #e3e3e3;color:#666;font-size:.9rem}}
</style>
</head>
<body>
<h1>{titulo}</h1>
<p class="sub">Seguimiento a la contratación pública con datos abiertos oficiales.</p>

<div class="aviso">
<strong>Qué afirma este sitio y qué no.</strong> Cada boletín describe hechos publicados por la
propia entidad contratante en <a href="https://datos.gov.co">datos.gov.co</a>. Ningún punto
afirma que exista una irregularidad, un delito ni responsabilidad de persona alguna. Varias de
las situaciones descritas tienen explicaciones legítimas. Lo único que se afirma es que la
combinación de hechos descrita <strong>amerita verificación por parte de las autoridades
competentes</strong>, y se publica para que esa verificación pueda ocurrir mientras todavía
sirve de algo.
</div>

<h2>Boletines</h2>
<ul>
{lista}
</ul>

<h2>Para seguirlo sin avisarle a nadie</h2>
<ul>
<li><a href="feed.xml">Feed Atom</a> — <code>{dominio}/feed.xml</code></li>
<li><a href="datos/ultimo.json">Último boletín en JSON</a> — <code>{dominio}/datos/ultimo.json</code></li>
</ul>

<h2>Para verificar o corregir</h2>
<p>El método es software libre y cada punto trae el comando que lo reproduce:
<a href="{repo}">{repo}</a>. Si verificaste un punto y todo estaba en orden,
<strong>repórtalo en Issues</strong>: un falso positivo documentado vale tanto como un hallazgo.
Si una entidad considera que un dato es incorrecto, el dato proviene de su propio reporte a
SECOP y puede corregirlo allí; la corrección se refleja en la siguiente consulta.</p>

<footer>
Datos: SECOP II (<code>p6dx-8zbt</code>, <code>jbjy-vk9h</code>), portal oficial de datos
abiertos del Estado colombiano. Actualizado el {actualizado}.
</footer>
</body>
</html>
"""

ENTRADA = """  <entry>
    <title>{titulo}</title>
    <id>tag:{host},{fecha}:boletin</id>
    <updated>{iso}</updated>
    <link rel="alternate" type="text/html" href="{dominio}/boletines/{fecha}.html"/>
    <link rel="alternate" type="application/json" href="{dominio}/datos/{fecha}.json"/>
    <summary>{resumen}</summary>
  </entry>
"""

FEED = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{titulo}</title>
  <subtitle>Hechos de contratación pública que ameritan verificación. No afirma irregularidad.</subtitle>
  <id>{dominio}/feed.xml</id>
  <link rel="self" href="{dominio}/feed.xml"/>
  <link rel="alternate" type="text/html" href="{dominio}/"/>
  <updated>{iso}</updated>
{entradas}</feed>
"""


def revisado(ruta, permitidas):
    """Corre el auditor en modo público. Con hallazgos graves no se publica.

    Modo `--publico` y no `--tolerante`: en la vía pública el método se publica a
    propósito —la URL del repositorio es lo que hace verificable el boletín— pero
    una acusación, una cédula suelta o una URL ajena al proyecto siguen frenando.
    Los avisos se imprimen y dejan pasar: un aviso que bloquea un canal
    automatizado acaba en que alguien agregue `--forzar` al cron y deje de leer
    los graves también.
    """
    rev = os.path.join(BASE, "revisar-escrito.py")
    if not os.path.exists(rev):
        print("falta revisar-escrito.py: no publico a ciegas", file=sys.stderr)
        return False
    cmd = [sys.executable, "-I", rev, ruta, "--publico"]
    for u in permitidas:
        cmd += ["--repo", u]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
    return r.returncode < 2


def md_a_html(md, titulo, dominio):
    """Markdown mínimo a HTML. Suficiente para lo que produce boletin.py.

    No se usa una librería a propósito: el boletín lo genera este mismo
    repositorio con una estructura conocida (encabezados, viñetas, citas,
    bloques de código), y una dependencia más es una superficie más que
    auditar en una herramienta que la gente va a clonar.
    """
    out, en_codigo = [], False
    for linea in md.splitlines():
        if linea.startswith("```"):
            out.append("</pre>" if en_codigo else "<pre>")
            en_codigo = not en_codigo
            continue
        if en_codigo:
            out.append(html.escape(linea))
            continue
        t = html.escape(linea.rstrip())
        # Enlaces, negritas y código en línea, en ese orden.
        import re
        t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
        t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        if not t.strip():
            out.append("")
        elif t.startswith("### "):
            out.append(f"<h3>{t[4:]}</h3>")
        elif t.startswith("## "):
            out.append(f"<h2>{t[3:]}</h2>")
        elif t.startswith("# "):
            out.append(f"<h1>{t[2:]}</h1>")
        elif t.startswith("&gt; "):
            out.append(f"<blockquote>{t[5:]}</blockquote>")
        elif t.startswith("- "):
            out.append(f"<li>{t[2:]}</li>")
        elif t.startswith("---"):
            out.append("<hr>")
        else:
            out.append(f"<p>{t}</p>")
    cuerpo = "\n".join(out).replace("<li>", "<ul><li>").replace("</li>", "</li></ul>")
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{html.escape(titulo)}</title>"
            f'<style>body{{max-width:46rem;margin:0 auto;padding:1.5rem 1.2rem 4rem;'
            f'font:16px/1.65 system-ui,sans-serif;color:#1a1a1a}}'
            f'blockquote{{border-left:3px solid #c9a227;background:#fdfaf0;margin:1rem 0;'
            f'padding:.8rem 1rem}}pre{{background:#f3f3f3;padding:.8rem;overflow-x:auto}}'
            f'code{{background:#f3f3f3;padding:.1rem .3rem;border-radius:3px}}'
            f'a{{color:#0b5aa2}}ul{{padding-left:1.1rem}}</style></head><body>'
            f'{cuerpo}<p><a href="{dominio}/">← Todos los boletines</a></p></body></html>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boletin", required=True, help="boletín en Markdown ya generado")
    ap.add_argument("--json", dest="datos", required=True, help="el mismo boletín en JSON")
    ap.add_argument("--dominio", required=True,
                    help="URL base pública, sin barra final (https://usuario.github.io/centinela)")
    ap.add_argument("--repo", required=True, help="URL del repositorio")
    ap.add_argument("--docs", default=os.path.join(BASE, "docs"))
    ap.add_argument("--titulo-sitio", default="Centinela")
    ap.add_argument("--forzar", action="store_true",
                    help="publicar aunque el auditor encuentre hallazgos (no deberías)")
    a = ap.parse_args()

    dominio = a.dominio.rstrip("/")
    if not revisado(a.boletin, [a.repo, dominio]) and not a.forzar:
        print("\nNo publico: el auditor encontró algo en el boletín.", file=sys.stderr)
        print("Arréglalo y vuelve a correr. Lo que entra a un feed ya está en los lectores",
              file=sys.stderr)
        print("de los suscriptores aunque después se borre del repositorio.", file=sys.stderr)
        return 1

    datos = json.load(open(a.datos, encoding="utf-8"))
    fecha = datos.get("fecha") or datetime.now(BOGOTA).date().isoformat()
    titulo = datos.get("titulo") or a.titulo_sitio

    os.makedirs(os.path.join(a.docs, "boletines"), exist_ok=True)
    os.makedirs(os.path.join(a.docs, "datos"), exist_ok=True)

    shutil.copyfile(a.boletin, os.path.join(a.docs, "boletines", f"{fecha}.md"))
    with open(os.path.join(a.docs, "boletines", f"{fecha}.html"), "w", encoding="utf-8") as fh:
        fh.write(md_a_html(open(a.boletin, encoding="utf-8").read(), titulo, dominio))
    shutil.copyfile(a.datos, os.path.join(a.docs, "datos", f"{fecha}.json"))
    shutil.copyfile(a.datos, os.path.join(a.docs, "datos", "ultimo.json"))

    # El índice se reconstruye leyendo el directorio, no una lista guardada: así
    # un boletín borrado a mano desaparece del feed y no queda un enlace muerto.
    fechas = sorted({f[:-3] for f in os.listdir(os.path.join(a.docs, "boletines"))
                     if f.endswith(".md")}, reverse=True)

    ahora = datetime.now(BOGOTA).isoformat(timespec="seconds")
    host = dominio.split("//")[-1].split("/")[0]
    entradas = []
    for f in fechas[:30]:
        n = 0
        p = os.path.join(a.docs, "datos", f"{f}.json")
        if os.path.exists(p):
            try:
                n = len(json.load(open(p, encoding="utf-8")).get("puntos", []))
            except (OSError, json.JSONDecodeError):
                pass
        entradas.append(ENTRADA.format(
            titulo=html.escape(f"Boletín del {f}"), host=host, fecha=f,
            iso=f"{f}T08:00:00-05:00", dominio=dominio,
            resumen=html.escape(f"{n} hecho(s) de contratación pública que ameritan "
                                "verificación. No afirma irregularidad.")))

    with open(os.path.join(a.docs, "feed.xml"), "w", encoding="utf-8") as fh:
        fh.write(FEED.format(titulo=html.escape(a.titulo_sitio), dominio=dominio,
                             iso=ahora, entradas="".join(entradas)))

    lista = "\n".join(
        f'  <li><a href="boletines/{f}.html">Boletín del {f}</a> '
        f'(<a href="boletines/{f}.md">md</a>, <a href="datos/{f}.json">json</a>)</li>'
        for f in fechas)
    with open(os.path.join(a.docs, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(PAGINA.format(titulo=html.escape(a.titulo_sitio), lista=lista,
                               dominio=dominio, repo=html.escape(a.repo),
                               actualizado=fecha))
    # GitHub Pages pasa el sitio por Jekyll si no se le dice lo contrario, y
    # Jekyll ignora los archivos que empiezan por guion bajo.
    open(os.path.join(a.docs, ".nojekyll"), "w").close()

    print(f"canal público actualizado en {a.docs} ({len(fechas)} boletín/es)", file=sys.stderr)
    print(f"  {dominio}/           {dominio}/feed.xml", file=sys.stderr)
    print("Publicar: git add docs && git commit && git push", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
