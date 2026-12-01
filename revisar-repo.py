#!/usr/bin/env python3
"""Audita un repositorio git antes del primer push: qué identidad filtra.

  python3 revisar-repo.py .
  python3 revisar-repo.py /ruta/al/repo --esperado "Proyecto Centinela" --esperado "contacto@dominio"

Por qué existe: es un caso real, no hipotético. Dos repositorios públicos
escritos antes de esta herramienta filtran en la línea de committer un correo
del tipo `root@srv1234567.ejemplo.cloud` — el hostname del servidor donde se
hicieron los commits, atado a una factura con nombre y cédula, publicado para
siempre en el historial. No lo filtró una herramienta mal configurada: lo filtró
el valor por omisión de git al hacer commit como root sin `user.email`.

Un push es irreversible en la práctica. GitHub conserva objetos alcanzables por
referencias incluso después de reescribir el historial, y los espejos de
terceros copian en minutos. Así que esto se revisa ANTES, no después.

Qué revisa:
  1. IDENTIDAD    nombres y correos de author y committer en todo el historial.
  2. HOSTNAME     correos tipo usuario@maquina que delatan el servidor.
  3. HUSO         si todos los commits caen en un solo huso, revela dónde vives;
                  y la distribución horaria revela tu jornada.
  4. CONTENIDO    cadenas de identidad.local.json en los archivos rastreados.
  5. CONFIG       si falta user.email, el próximo commit volverá a filtrar.
  6. RESTOS       archivos que no deberían viajar (.env, claves, salida, libro
                  de radicados) y que no estén en .gitignore.

Salida 0 limpio · 1 avisos · 2 filtraciones (no publicar).
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

# Correos que git inventa solo y que nombran la máquina.
RE_HOST = re.compile(r"^[^@]+@(?:[\w-]+\.)*(?:local|localdomain|lan|internal|"
                     r"hstgr\.cloud|compute\.amazonaws\.com|[\w-]+\.cloud)$", re.I)

PELIGROSOS = [
    ".env", ".env.local", "id_rsa", "id_ed25519", "credentials.json",
    "identidad.local.json", "radicados.json", ".netrc",
]
DIRS_PELIGROSOS = ["salida/", "expedientes/", "__pycache__/", "node_modules/"]


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def cargar_identidad():
    ruta = os.path.join(BASE, "identidad.local.json")
    if not os.path.exists(ruta):
        return []
    ej = os.path.join(BASE, "identidad.local.json.ejemplo")
    marcadores = set()
    if os.path.exists(ej):
        marcadores = set(json.load(open(ej, encoding="utf-8")).get("identificadores", []))
    d = json.load(open(ruta, encoding="utf-8"))
    return [s for s in d.get("identificadores", [])
            if s and not s.startswith("_") and s not in marcadores]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--esperado", action="append", default=[],
                    help="identidad que SÍ debe aparecer (repetible). Todo lo demás se reporta.")
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    if not os.path.isdir(os.path.join(repo, ".git")):
        raise SystemExit(f"no es un repositorio git: {repo}")

    fugas, avisos = [], []
    print(f"Auditando {repo}\n")

    # --- 1 y 2: identidades del historial
    crudo = git(repo, "log", "--format=%an|%ae|%cn|%ce|%ad", "--date=format:%z %H")
    if not crudo:
        avisos.append(("HISTORIAL", "sin commits todavía",
                       "se audita la configuración; repetir después del primer commit"))
        identidades, husos, horas = set(), collections.Counter(), collections.Counter()
    else:
        identidades, husos, horas = set(), collections.Counter(), collections.Counter()
        for linea in crudo.splitlines():
            partes = linea.split("|")
            if len(partes) < 5:
                continue
            an, ae, cn, ce, fecha = partes[:5]
            identidades.add((an, ae))
            identidades.add((cn, ce))
            tz, _, hora = fecha.partition(" ")
            husos[tz] += 1
            if hora.isdigit():
                horas[int(hora)] += 1

        esperados = [e.lower() for e in a.esperado]
        for nombre, correo in sorted(identidades):
            texto = f"{nombre} <{correo}>"
            if esperados and any(e in texto.lower() for e in esperados):
                continue
            if RE_HOST.match(correo):
                fugas.append(("HOSTNAME", texto,
                              "ese correo nombra la máquina; git lo inventa cuando falta user.email"))
            elif esperados:
                fugas.append(("IDENTIDAD", texto, "no está en la lista de identidades esperadas"))
            else:
                avisos.append(("IDENTIDAD", texto, "pasar --esperado para distinguir fuga de lo correcto"))

    # --- 3: huso y jornada
    if len(husos) == 1 and sum(husos.values()) > 2:
        tz = next(iter(husos))
        avisos.append(("HUSO", f"los {sum(husos.values())} commits en {tz}",
                       "revela la región. No es grave por sí solo; sí lo es combinado con el resto"))
    if horas:
        pico = ", ".join(f"{h:02d}h" for h, _ in horas.most_common(3))
        avisos.append(("JORNADA", f"horas más frecuentes: {pico}",
                       "el patrón horario es una huella; commitear a toda hora la diluye"))

    # --- 4: identidad dentro de los archivos rastreados
    agujas = cargar_identidad()
    if not agujas:
        avisos.append(("CONTENIDO", "no hay identidad.local.json",
                       "sin eso no se puede buscar el nombre dentro de los archivos"))
    else:
        rastreados = [f for f in git(repo, "ls-files").splitlines() if f]
        for f in rastreados:
            ruta = os.path.join(repo, f)
            try:
                txt = open(ruta, encoding="utf-8", errors="replace").read()
            except (OSError, IsADirectoryError):
                continue
            hits = [s for s in agujas if s.lower() in txt.lower()]
            if not hits:
                continue
            # Un LICENSE o un AUTHORS con el nombre del titular del copyright no
            # es una fuga: es el dato que debe estar. Solo cuenta como fuga lo
            # que no corresponde a una identidad declarada como esperada.
            esperado_ok = [h for h in hits
                           if any(h.lower() in e.lower() or e.lower() in h.lower()
                                  for e in [x.lower() for x in a.esperado])]
            inesperados = [h for h in hits if h not in esperado_ok]
            if inesperados:
                fugas.append(("CONTENIDO", f"{f}: {', '.join(inesperados)}",
                              "archivo rastreado que contiene identidad no declarada"))
            else:
                avisos.append(("CONTENIDO", f"{f}: {', '.join(hits)}",
                               "identidad esperada; correcto en LICENSE o AUTHORS, revisar si no"))

    # --- 5: configuración del próximo commit
    for clave in ("user.name", "user.email"):
        val = git(repo, "config", clave)
        if not val:
            fugas.append(("CONFIG", f"{clave} sin definir",
                          "el próximo commit usará el valor por omisión y volverá a filtrar la máquina"))
        else:
            print(f"  config {clave} = {val}")
    if git(repo, "config", "user.email"):
        print()

    # --- 6: restos que no deberían viajar
    gitignore = ""
    gi = os.path.join(repo, ".gitignore")
    if os.path.exists(gi):
        gitignore = open(gi, encoding="utf-8").read()
    rastreados = set(git(repo, "ls-files").splitlines())
    for p in PELIGROSOS:
        if any(r == p or r.endswith("/" + p) for r in rastreados):
            fugas.append(("RESTOS", p, "archivo sensible rastreado por git"))
        elif p not in gitignore:
            avisos.append(("RESTOS", f"{p} no está en .gitignore",
                           "hoy no existe, pero nada impide que entre en un commit futuro"))
    for d in DIRS_PELIGROSOS:
        if any(r.startswith(d) for r in rastreados):
            fugas.append(("RESTOS", d, "directorio rastreado que no debería publicarse"))

    for etiqueta, lista in (("FUGA — no publicar así", fugas), ("AVISO", avisos)):
        if not lista:
            continue
        print(f"=== {etiqueta} ({len(lista)}) ===")
        for cat, qué, por_qué in lista:
            print(f"  [{cat}] {qué}")
            print(f"      {por_qué}")
        print()

    if fugas:
        print(f"Resumen: {len(fugas)} fuga(s), {len(avisos)} aviso(s).")
        print("Corregir antes del primer push. Si ya se publicó, reescribir el historial")
        print("NO basta: GitHub conserva los objetos y los espejos ya copiaron.")
        return 2
    if avisos:
        print(f"Resumen: sin fugas, {len(avisos)} aviso(s).")
        return 1
    print("Sin hallazgos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
