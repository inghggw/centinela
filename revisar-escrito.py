#!/usr/bin/env python3
"""Audita un borrador de denuncia antes de enviarlo: qué te delata y qué te expone.

  python3 revisar-escrito.py borrador.md
  python3 revisar-escrito.py borrador.txt --tolerante

`anonimizar.py` limpia el envase. Esto revisa el contenido, que es donde está el
riesgo real: un PDF con metadatos impecables y un «como contratista del sector
puedo afirmar que…» adentro no protege a nadie.

Seis revisiones, en orden de gravedad:

  1. IDENTIDAD    cadenas de identidad.local.json en el texto.
  2. DATOS        teléfonos, correos, cédulas y NIT que el texto suelte, incluso
                  los que no estén en tu lista.
  3. PRIMERA PERSONA  «yo», «me consta», «trabajo en». Un anónimo que narra en
                  primera persona describe a su autor sin nombrarlo.
  4. MÉTODO       menciones de herramientas, scripts, códigos de detector o jerga
                  de dataset. No te nombran, pero reducen el universo de autores
                  posibles a quien tenga esa caja de herramientas.
  5. ACUSACIÓN    afirmaciones de responsabilidad en vez de solicitudes de
                  verificación. Doble costo: la autoridad archiva por falta de
                  prueba, y el autor queda expuesto a injuria y calumnia.
  6. FIRMA        bloques de despedida y firma que sobreviven al copiar y pegar.

Salida 0 limpio · 1 advertencias · 2 hallazgos graves (no enviar).

Dos destinos, dos auditorías. Lo anterior describe la vía anónima. Un boletín
público se juzga con otra regla y por eso existe `--publico`:

  python3 revisar-escrito.py boletin.md --publico --repo https://github.com/ORG/centinela

En la vía pública el método **se publica a propósito** —es lo que vuelve los
hallazgos verificables por cualquiera, y con ello inatribuibles— y la URL del
repositorio es obligatoria, no una fuga. Con `--publico` se omite la revisión de
método y se aceptan las URL del proyecto que se declaren en `--repo`; **cualquier
otra** URL ajena a los portales oficiales sigue siendo hallazgo grave, que es lo
que protege de que se cuele un perfil personal. Identidad, datos sueltos,
primera persona y acusación se siguen revisando igual: que el proyecto sea
público no autoriza a imputarle un delito a nadie.
"""
import argparse
import json
import os
import re
import sys
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))

# Narrar en primera persona es el error más frecuente y el más costoso: se
# arrastra de la plantilla con nombre sin darse cuenta.
PRIMERA_PERSONA = [
    r"\byo\b", r"\bme consta\b", r"\bme identifico\b", r"\bmi cédula\b", r"\bmi correo\b",
    r"\bmi dirección\b", r"\bmi nombre\b", r"\bsoy\b", r"\btrabajo en\b", r"\bfui testigo\b",
    r"\bpresencié\b", r"\bsolicito que se me\b", r"\bme fue\b", r"\bsuscribo\b",
    r"\ben mi calidad de\b", r"\bcomo contratista\b", r"\bcomo proveedor\b",
    r"\bmi empresa\b", r"\bnuestra empresa\b", r"\bmi experiencia\b",
]

# Lenguaje que convierte una solicitud de verificación en una imputación.
ACUSACION = [
    r"\bhubo corrupción\b", r"\bes corrupto\b", r"\bson corruptos\b", r"\brobaron\b",
    r"\brobo\b", r"\bse robaron\b", r"\bdelincuentes?\b", r"\bladrones?\b",
    r"\bevidentemente\b", r"\bes claro que\b", r"\bsin duda\b", r"\bobviamente\b",
    r"\bse apropiaron\b", r"\bdesviaron\b", r"\bcoimas?\b", r"\bsoborno\b",
    r"\bmafia\b", r"\bcartel de\b", r"\bamigos del alcalde\b", r"\bcómplices?\b",
    r"\bprobado que\b", r"\bqueda demostrado\b",
]

FIRMA = [
    r"\batentamente\b", r"\bcordialmente\b", r"\bC\.?C\.?\s*N?[°º]?\s*\d", r"\bc\.c\.\b",
    r"\bfirma\b", r"\bcédula de ciudadanía\b", r"\bidentificado con\b",
    r"\bnotificaciones\b", r"\bpara notificaciones\b",
]

DATOS = {
    "correo": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "teléfono": r"(?<!\d)(?:\+?57[\s-]?)?3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)",
    "cédula/NIT suelto": r"(?<![\d.\-])\d{1,3}(?:\.\d{3}){2,3}(?![\d.])",
    "URL personal": r"https?://(?!(?:www\.)?(?:datos\.gov\.co|community\.secop\.gov\.co|secretariasenado))[^\s)]+",
}

# Una cédula y un monto en pesos tienen el mismo formato: 1.110.517.520 y
# 8.244.439.703 son indistinguibles por patrón. Se resuelve por contexto, porque
# un informe que marca cada cifra del expediente como dato personal deja de
# leerse y entonces no protege nada.
CONTEXTO_DINERO = re.compile(
    r"(?:\$|COP|valor|presupuesto|precio|cuant[ií]a|suma|total|adjudicaci[oó]n|"
    r"millones|pesos)\D{0,15}$",
    re.I,
)


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower()


def _marcadores():
    """Valores que vienen del .ejemplo sin editar, para no reportarlos.

    Se comparan contra el archivo de ejemplo en vez de adivinar por mayúsculas:
    la primera versión descartaba todo lo que fuera `.isupper()` y con eso tiró a
    la basura huellas reales como `C04`, que es exactamente lo que hay que
    detectar.
    """
    ruta = os.path.join(BASE, "identidad.local.json.ejemplo")
    if not os.path.exists(ruta):
        return set()
    d = json.load(open(ruta, encoding="utf-8"))
    return set(d.get("identificadores", []))


def cargar_identidad():
    ruta = os.path.join(BASE, "identidad.local.json")
    if not os.path.exists(ruta):
        return [], [], False
    d = json.load(open(ruta, encoding="utf-8"))
    marcadores = _marcadores()
    def limpia(xs):
        return [s for s in xs
                if s and not s.startswith("_") and s not in marcadores]
    return limpia(d.get("identificadores", [])), limpia(d.get("huellas_de_metodo", [])), True


def buscar(texto, patrones, bandera=re.I):
    vistos = []
    for p in patrones:
        for m in re.finditer(p, texto, bandera):
            frag = texto[max(0, m.start() - 55):m.end() + 55].replace("\n", " ")
            vistos.append((m.group(0), re.sub(r"\s+", " ", frag).strip()))
            break
    return vistos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--tolerante", action="store_true",
                    help="método y acusación como advertencia y no como hallazgo grave")
    ap.add_argument("--publico", action="store_true",
                    help="documento de la vía pública: el método se publica a propósito")
    ap.add_argument("--repo", action="append", default=[],
                    help="URL del proyecto que sí puede aparecer (repetible); solo con --publico")
    ap.add_argument("--permitir-identidad", action="append", default=[],
                    help="cadena de identidad.local.json que este documento lleva a "
                         "propósito (repetible); solo con --publico. Existe por un caso "
                         "concreto: cuando lo que se vigila es el municipio donde uno "
                         "vive, el nombre del municipio es el objeto del documento y "
                         "viene dentro del nombre de las entidades contratantes. Sin esto "
                         "el auditor marca como fuga algo que no se puede quitar, falla "
                         "siempre, y un auditor que falla siempre se termina saltando "
                         "entero — que es justo cuando deja de atrapar el nombre y el "
                         "correo, que sí importan. Coincidencia exacta y hay que nombrar "
                         "cada cadena: no silencia la categoría completa.")
    ap.add_argument("--permitir", action="append", default=[],
                    help="dato de contacto que el documento debe llevar (repetible). "
                         "Un escrito a autoridad está obligado a dar dirección de "
                         "notificaciones (Ley 1755/2015 art. 16 num. 3): sin esto el "
                         "auditor marcaría como fuga lo que la ley exige. Coincidencia "
                         "exacta, nunca por prefijo: no sirve para tapar un correo propio "
                         "parecido.")
    a = ap.parse_args()
    if a.repo and not a.publico:
        ap.error("--repo solo tiene sentido con --publico")
    if a.permitir_identidad and not a.publico:
        ap.error("--permitir-identidad solo tiene sentido con --publico")

    texto = open(a.archivo, encoding="utf-8", errors="replace").read()
    plano = sin_tildes(texto)
    ident, metodo, hay_ident = cargar_identidad()

    graves, avisos = [], []
    print(f"Revisando {a.archivo} ({len(texto):,} caracteres)\n")

    # 1. identidad
    if not hay_ident:
        avisos.append(("IDENTIDAD", "no hay identidad.local.json",
                       "copiar identidad.local.json.ejemplo y poner tus datos; "
                       "sin eso esta revisión no puede buscar tu nombre"))
    else:
        # Lo declarado con --permitir-identidad se compara contra la cadena de
        # identidad.local.json, no contra el texto: así se declara «el municipio
        # que vigilo» y no se abre la puerta a tapar un correo parecido.
        declaradas = {s.strip().lower() for s in a.permitir_identidad if s and s.strip()}
        hits = [s for s in ident if sin_tildes(s) in plano]
        esperados = [s for s in hits if s.strip().lower() in declaradas]
        hits = [s for s in hits if s.strip().lower() not in declaradas]
        if hits:
            graves.append(("IDENTIDAD", f"{len(hits)} cadena(s) tuyas en el texto",
                           ", ".join(hits)))
        if esperados:
            avisos.append(("IDENTIDAD", f"{len(esperados)} cadena(s) tuyas declaradas como "
                                        "esperadas en este documento",
                           ", ".join(esperados) + " — van a propósito; revisar que sigan "
                           "siendo el objeto del documento y no un descuido"))

    # 2. datos sueltos
    permitidas = tuple(u.rstrip("/") for u in a.repo)
    esperados = {s.strip().lower() for s in a.permitir if s and s.strip()}
    for nombre, pat in DATOS.items():
        for m in re.finditer(pat, texto, re.I):
            if nombre.startswith("cédula") and CONTEXTO_DINERO.search(texto[max(0, m.start() - 30):m.start()]):
                continue  # es una cifra de dinero, no un documento de identidad
            if m.group(0).strip().lower() in esperados:
                continue  # declarado con --permitir: va en el documento a propósito
            if nombre == "URL personal" and permitidas:
                # Prefijo exacto declarado con --repo, no "contiene github": si
                # mañana se cuela github.com/su-usuario-real, tiene que saltar.
                if m.group(0).rstrip("/,.").startswith(permitidas):
                    continue
            frag = re.sub(r"\s+", " ", texto[max(0, m.start() - 55):m.end() + 55]).strip()
            graves.append(("DATOS", f"{nombre}: {m.group(0)}", frag))

    # 3. primera persona
    pp = buscar(texto, PRIMERA_PERSONA)
    for valor, frag in pp:
        graves.append(("1a PERSONA", valor, frag))

    # 4. método — se omite en la vía pública, donde publicarlo es el objetivo
    if hay_ident and not a.publico:
        hm = [s for s in metodo if sin_tildes(s) in plano]
        dest = avisos if a.tolerante else graves
        for s in hm:
            dest.append(("MÉTODO", s, "reduce el universo de autores posibles a quien use esa herramienta"))

    # 5. acusación
    ac = buscar(texto, ACUSACION)
    dest = avisos if a.tolerante else graves
    for valor, frag in ac:
        dest.append(("ACUSACIÓN", valor, frag))

    # 6. firma
    for valor, frag in buscar(texto, FIRMA):
        avisos.append(("FIRMA", valor, frag))

    for etiqueta, lista in (("GRAVE  — no enviar así", graves), ("AVISO", avisos)):
        if not lista:
            continue
        print(f"=== {etiqueta} ({len(lista)}) ===")
        for cat, qué, ctx in lista:
            print(f"  [{cat}] {qué}")
            if ctx:
                print(f"      …{ctx[:150]}…" if len(ctx) > 150 else f"      {ctx}")
        print()

    if not graves and not avisos:
        print("Sin hallazgos. Revisar a ojo igual: esto no entiende lo que dice el texto,")
        print("solo busca patrones. Un dato que te identifique sin estar en la lista pasa.")
        return 0

    print(f"Resumen: {len(graves)} grave(s), {len(avisos)} aviso(s).")
    if graves:
        print("No enviar hasta resolver los graves.")
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
