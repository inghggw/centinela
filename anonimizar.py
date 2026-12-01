#!/usr/bin/env python3
"""Limpia metadatos de un archivo antes de enviarlo, y verifica que quedó limpio.

  python3 anonimizar.py denuncia.pdf
  python3 anonimizar.py denuncia.docx --buscar "cadena" --buscar "otra"

Sin --buscar lee las cadenas de identidad.local.json (ver identidad.local.json.ejemplo).
Los identificadores no van escritos aquí a propósito: un kit para no dejar rastro que
lleve dentro el nombre que oculta delata a quien protege con solo leerlo.

El riesgo real no es que alguien descifre nada: es que el PDF lleve el nombre de
usuario del sistema en /Author, o que el .docx traiga el autor y el tiempo total
de edición en docProps/core.xml. Eso identifica a quien escribió el documento sin
ningún esfuerzo, y pasa por omisión en Word y en LibreOffice.

Dos cosas que hace y que no se consiguen con un «guardar como»:

  1. Reescribe el archivo quitando los metadatos (PDF vía ghostscript + barrido
     del diccionario /Info; DOCX reescribiendo el zip sin docProps; JPEG/PNG
     quitando segmentos y chunks auxiliares).
  2. **Verifica después**, buscando cadenas identificadoras en los bytes del
     resultado. Esta es la parte que importa: un archivo «limpio» que todavía
     tiene el nombre en el texto visible no sirve de nada, y es el error que
     nadie detecta porque se confía en la herramienta.

No hay exiftool ni qpdf en esta máquina; esto usa ghostscript y la librería
estándar, nada más.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile

# Lo que casi siempre delata, aparte de un nombre propio.
PISTAS_GENERICAS = [
    rb"/Author", rb"/Creator", rb"/Producer", rb"/Company",
    rb"xmp:CreatorTool", rb"dc:creator", rb"cp:lastModifiedBy",
    rb"C:\\Users\\", rb"/home/", rb"/Users/",
    rb"Microsoft Word", rb"LibreOffice", rb"OpenOffice",
]


def limpiar_pdf(origen, destino):
    gs = shutil.which("gs")
    if not gs:
        return False, "ghostscript no está instalado"
    # Los tres flags de omisión son obligatorios y se comprobaron uno por uno.
    # Ghostscript a secas **no borra los metadatos: los migra al paquete XMP**,
    # así que el PDF "limpio" sigue trayendo el nombre en dc:creator y la
    # herramienta de edición en xmp:CreatorTool. Probado con gs 10.06.0:
    # -dOmitInfo, -dOmitInfoDate y -dOmitID por separado dejan el nombre dentro;
    # solo -dOmitXMP lo quita. Se usan los tres juntos para no dejar ni el /Info
    # ni el identificador del archivo, que correlaciona copias entre sí.
    cmd = [
        gs, "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.7",
        "-dNOPAUSE", "-dBATCH", "-dQUIET", "-dSAFER",
        "-dDetectDuplicateImages=true",
        "-dOmitXMP", "-dOmitInfo", "-dOmitID",
        f"-sOutputFile={destino}", origen,
    ]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not os.path.exists(destino):
        return False, f"ghostscript falló: {r.stderr.decode('utf-8', 'replace')[:300]}"

    # Ghostscript escribe su propio /Producer y /CreationDate. El Producer dice
    # solo la versión de gs, que no identifica a nadie, pero la fecha de creación
    # sí acota el momento: se neutraliza.
    datos = open(destino, "rb").read()
    datos = re.sub(rb"/CreationDate\s*\(D:[^)]*\)", b"/CreationDate (D:00000101000000Z)", datos)
    datos = re.sub(rb"/ModDate\s*\(D:[^)]*\)", b"/ModDate (D:00000101000000Z)", datos)
    open(destino, "wb").write(datos)
    return True, (
        "reconstruido con ghostscript (-dOmitXMP -dOmitInfo -dOmitID); "
        "/Info, XMP e ID del archivo descartados, fechas neutralizadas"
    )


def limpiar_docx(origen, destino):
    """Reescribe el zip sin docProps. Word regenera lo mínimo al abrirlo."""
    descartar = ("docProps/core.xml", "docProps/app.xml", "docProps/custom.xml")
    quitados = []
    with zipfile.ZipFile(origen) as zin, zipfile.ZipFile(
        destino, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            if item.filename in descartar:
                quitados.append(item.filename)
                continue
            datos = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                # Si se deja la declaración de un docProps que ya no existe, Word
                # avisa que el archivo está dañado y el destinatario sospecha.
                for p in ("core-properties", "extended-properties", "custom-properties"):
                    datos = re.sub(
                        rb"<Override[^>]*" + p.encode() + rb"[^>]*/>", b"", datos
                    )
            # Fecha fija: el zip guarda la hora de modificación de cada entrada.
            nuevo = zipfile.ZipInfo(item.filename, date_time=(1980, 1, 1, 0, 0, 0))
            nuevo.compress_type = zipfile.ZIP_DEFLATED
            nuevo.external_attr = item.external_attr
            zout.writestr(nuevo, datos)
    return True, f"docProps eliminados ({', '.join(quitados) or 'no había'}); fechas del zip fijadas"


def limpiar_jpeg(origen, destino):
    """Quita los segmentos APPn (EXIF, GPS, miniatura, perfil) y los comentarios."""
    d = open(origen, "rb").read()
    if d[:2] != b"\xff\xd8":
        return False, "no parece un JPEG"
    salida, i, quitados = bytearray(d[:2]), 2, 0
    while i < len(d) - 1:
        if d[i] != 0xFF:
            salida.extend(d[i:])
            break
        marca = d[i + 1]
        if marca == 0xDA:  # inicio del escaneo: desde aquí van los datos de imagen
            salida.extend(d[i:])
            break
        if i + 4 > len(d):
            salida.extend(d[i:])
            break
        largo = int.from_bytes(d[i + 2 : i + 4], "big")
        # APP0..APP15 (0xE0-0xEF) y COM (0xFE). APP0/JFIF se conserva porque
        # algunos visores lo esperan y no contiene nada identificador.
        es_app = 0xE1 <= marca <= 0xEF
        if es_app or marca == 0xFE:
            quitados += 1
        else:
            salida.extend(d[i : i + 2 + largo])
        i += 2 + largo
    open(destino, "wb").write(bytes(salida))
    return True, f"{quitados} segmento(s) APPn/comentario eliminados (EXIF y GPS incluidos)"


def limpiar_png(origen, destino):
    """Conserva solo los chunks necesarios para renderizar."""
    d = open(origen, "rb").read()
    firma = b"\x89PNG\r\n\x1a\n"
    if not d.startswith(firma):
        return False, "no parece un PNG"
    conservar = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS"}
    salida, i, quitados = bytearray(firma), len(firma), []
    while i < len(d):
        largo = int.from_bytes(d[i : i + 4], "big")
        tipo = d[i + 4 : i + 8]
        total = 12 + largo
        if tipo in conservar:
            salida.extend(d[i : i + total])
        else:
            quitados.append(tipo.decode("ascii", "replace"))
        i += total
        if tipo == b"IEND":
            break
    open(destino, "wb").write(bytes(salida))
    return True, f"chunks eliminados: {', '.join(quitados) or 'ninguno'}"


LIMPIADORES = {
    ".pdf": limpiar_pdf,
    ".docx": limpiar_docx,
    ".xlsx": limpiar_docx,
    ".pptx": limpiar_docx,
    ".jpg": limpiar_jpeg,
    ".jpeg": limpiar_jpeg,
    ".png": limpiar_png,
}


def verificar(ruta, buscar):
    """Busca cadenas identificadoras en los bytes del resultado.

    Se buscan en varias codificaciones porque un .docx guarda el texto en UTF-8
    dentro del zip comprimido, y un PDF puede guardarlo en UTF-16BE. Para el zip
    se descomprime cada entrada antes de buscar.
    """
    crudo = open(ruta, "rb").read()
    cuerpos = [crudo]
    if zipfile.is_zipfile(ruta):
        with zipfile.ZipFile(ruta) as z:
            for n in z.namelist():
                try:
                    cuerpos.append(z.read(n))
                except Exception:  # noqa: BLE001
                    pass

    hallazgos = []
    for aguja in buscar:
        variantes = [
            aguja.encode("utf-8"),
            aguja.encode("utf-16-be"),
            aguja.encode("utf-16-le"),
            aguja.lower().encode("utf-8"),
        ]
        for cuerpo in cuerpos:
            bajo = cuerpo.lower()
            if any(v in cuerpo or v.lower() in bajo for v in variantes):
                hallazgos.append(aguja)
                break
    genericos = [p.decode("ascii", "replace") for p in PISTAS_GENERICAS
                 if any(p in c for c in cuerpos)]
    return hallazgos, genericos


def cargar_identidad():
    """Cadenas a vigilar, desde identidad.local.json si existe."""
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "identidad.local.json")
    if not os.path.exists(ruta):
        return [], False
    import json
    ejemplo = os.path.join(os.path.dirname(ruta), "identidad.local.json.ejemplo")
    # Se descartan solo los valores que siguen siendo los del .ejemplo. Filtrar
    # por mayúsculas, como hacía la primera versión, tiraba huellas reales
    # cortas como "C04".
    marcadores = set()
    if os.path.exists(ejemplo):
        marcadores = set(json.load(open(ejemplo, encoding="utf-8")).get("identificadores", []))
    d = json.load(open(ruta, encoding="utf-8"))
    agujas = [s for s in d.get("identificadores", []) + d.get("huellas_de_metodo", [])
              if s and not s.startswith("_") and s not in marcadores]
    return agujas, True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--salida", help="por omisión, <nombre>-limpio.<ext>")
    ap.add_argument("--buscar", action="append", default=[],
                    help="cadena que NO debe aparecer en el resultado (repetible)")
    a = ap.parse_args()

    if not a.buscar:
        a.buscar, hay = cargar_identidad()
        if hay:
            print(f"     usando {len(a.buscar)} cadenas de identidad.local.json")

    if not os.path.exists(a.archivo):
        raise SystemExit(f"no existe: {a.archivo}")
    raiz, ext = os.path.splitext(a.archivo)
    ext = ext.lower()
    if ext not in LIMPIADORES:
        raise SystemExit(
            f"no sé limpiar '{ext}'. Soportados: {', '.join(sorted(LIMPIADORES))}.\n"
            "Para otros formatos: convertir a PDF y limpiar el PDF."
        )
    destino = a.salida or f"{raiz}-limpio{ext}"

    ok, detalle = LIMPIADORES[ext](a.archivo, destino)
    print(f"{'OK ' if ok else 'FALLÓ'} {a.archivo} -> {destino}")
    print(f"     {detalle}")
    if not ok:
        return 1

    antes, despues = os.path.getsize(a.archivo), os.path.getsize(destino)
    print(f"     tamaño: {antes:,} -> {despues:,} bytes")

    hallazgos, genericos = verificar(destino, a.buscar)
    if genericos:
        print(f"     rastros genéricos que quedan: {', '.join(genericos)}")
        print("     (normal en PDF: ghostscript escribe su propio /Producer, que no identifica a nadie)")
    if hallazgos:
        print()
        print("  ⚠️  EL ARCHIVO TODAVÍA CONTIENE: " + ", ".join(hallazgos))
        print("  Quitar metadatos no borra lo que está escrito en el texto visible.")
        print("  Revisar el contenido del documento, no solo sus propiedades.")
        return 2
    if a.buscar:
        print(f"     verificado: ninguna de las {len(a.buscar)} cadenas buscadas aparece")
    else:
        print("     NO SE VERIFICÓ NADA. Crear identidad.local.json a partir del .ejemplo,")
        print("     o pasar --buscar. Limpiar sin verificar da una falsa sensación de limpio.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
