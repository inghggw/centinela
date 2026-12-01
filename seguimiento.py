#!/usr/bin/env python3
"""Reloj de los radicados: qué vence, qué ya venció y qué toca hacer ahora.

  python3 seguimiento.py                      # tablero
  python3 seguimiento.py --radicar nuevo.json # agrega un radicado
  python3 seguimiento.py --vencidos           # solo lo vencido (para la automatización)

La presión jurídica no la da el escrito: la da el término. Una petición sin
respuesta a los 10 días hábiles habilita tutela y falta disciplinaria, y en
peticiones de documentos opera además el silencio positivo del art. 14.1 de la
Ley 1755 de 2015: la solicitud se entiende aceptada y las copias deben
entregarse en los 3 días siguientes. Ese es el momento de volver a escribir, y
se pasa si nadie cuenta los días.

Plazos que aplica, verificados en el texto de la Ley 1755 de 2015:
  documentos/información  10 días hábiles  (art. 14 num. 1)
  petición general        15 días hábiles  (art. 14)
  consulta                30 días hábiles  (art. 14 num. 2)
  insistencia (plazo para interponerla)  10 días hábiles desde la negativa (art. 26)
"""
import argparse
import json
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from festivos import habiles_entre, sumar_habiles  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
LIBRO = os.path.join(BASE, "radicados.json")

# Un anónimo no tiene término exigible, y el tablero debe decirlo en vez de
# inventar una fecha: sin identificación no hay a quién notificar, no opera el
# silencio positivo y no se puede tutelar ni recurrir el archivo. El número que
# se guarda es un recordatorio propio para ir a mirar, no un plazo legal.
SIN_TERMINO = {"denuncia_anonima"}

PLAZOS = {
    "denuncia_anonima": (30, "sin término exigible — recordatorio propio, no plazo legal"),
    "documentos": (10, "Ley 1755/2015 art. 14 num. 1"),
    "informacion": (10, "Ley 1755/2015 art. 14 num. 1"),
    "peticion": (15, "Ley 1755/2015 art. 14"),
    "consulta": (30, "Ley 1755/2015 art. 14 num. 2"),
    "denuncia_fiscal": (15, "Ley 1755/2015 art. 14 (trámite de la denuncia)"),
    "queja_disciplinaria": (15, "Ley 1755/2015 art. 14 (trámite de la queja)"),
    "insistencia": (10, "Ley 1755/2015 art. 26 (decisión del tribunal)"),
    "tutela": (10, "Decreto 2591/1991 art. 29 (fallo de primera instancia)"),
}

# Qué hacer cuando el término se vence sin respuesta. Esto es el motor de la
# escalada: sin una siguiente acción concreta, un radicado vencido no es más
# que una queja archivada.
ESCALADA = {
    "denuncia_anonima": (
        "NO hay escalada jurídica disponible, y eso es el costo del anonimato: un "
        "denunciante anónimo no tiene legitimación para insistir, tutelar ni recurrir el "
        "archivo, y la autoridad no está obligada a informarle nada. Lo que sí se puede "
        "hacer sin exponerse: (1) consultar el estado por los canales públicos de la "
        "entidad de control; (2) verificar en SECOP si el proceso se adjudicó y a quién, "
        "que es dato abierto; (3) si el caso tiene fondo y sigue quieto, llevarlo a una "
        "veeduría inscrita, a un periodista de datos o a una organización con capacidad "
        "jurídica, que sí pueden pedir y recurrir en nombre propio. "
        "Ver plantillas/04-via-anonima.md."
    ),
    "documentos": (
        "Opera el SILENCIO POSITIVO (Ley 1755/2015 art. 14 num. 1): la solicitud se "
        "entiende aceptada y la entidad no puede ya negar los documentos; debe entregarlos "
        "dentro de los 3 días siguientes. Radicar escrito invocando el silencio positivo y "
        "exigiendo las copias. Si no llegan: TUTELA por violación del derecho de petición "
        "(art. 23 C.P.) y queja disciplinaria ante la Procuraduría, porque el art. 31 de "
        "la Ley 1712 de 2014 trata el ocultamiento de información pública como conducta "
        "sancionable."
    ),
    "informacion": (
        "Igual que documentos: invocar el silencio positivo del art. 14 num. 1, exigir "
        "entrega en 3 días y, si no llega, tutela más queja disciplinaria."
    ),
    "peticion": (
        "TUTELA por violación del derecho de petición (art. 23 C.P.; Ley 1755/2015 art. 31 "
        "tipifica la falta disciplinaria). Radicarla ante cualquier juez y pedir, como "
        "medida, que se ordene responder de fondo en 48 horas."
    ),
    "consulta": (
        "Tutela por violación del derecho de petición. Advertir que una consulta no "
        "respondida en 30 días hábiles no admite la excusa de complejidad sin que la "
        "autoridad haya informado antes la prórroga, como exige el parágrafo del art. 14."
    ),
    "denuncia_fiscal": (
        "Solicitar por escrito el número de expediente y el estado del proceso de "
        "responsabilidad fiscal. Si la Contraloría no actúa, poner el caso en conocimiento "
        "de la Contraloría General (control excepcional, art. 267 C.P.) y de la "
        "Procuraduría por omisión del control."
    ),
    "queja_disciplinaria": (
        "Pedir el número de radicado y el reparto. Si se archiva sin motivación, solicitar "
        "la revocatoria y elevarlo a la Procuraduría Delegada competente."
    ),
    "insistencia": (
        "El tribunal o el juez administrativo debía decidir en 10 días (art. 26). Radicar "
        "memorial recordando el término y, si persiste, queja ante el Consejo Superior de "
        "la Judicatura."
    ),
    "tutela": (
        "Si no hay fallo en 10 días, memorial al juzgado recordando el art. 29 del Decreto "
        "2591 de 1991 y queja ante el Consejo Superior de la Judicatura."
    ),
}

NEGADA_POR_RESERVA = (
    "La entidad alegó reserva. Dos cosas: (1) la carga de probar la reserva es de ella, "
    "no suya (Ley 1712/2014 art. 29), y debe citar la norma exacta y el daño concreto; "
    "(2) procede el RECURSO DE INSISTENCIA ante el tribunal administrativo, por escrito y "
    "dentro de los 10 días hábiles siguientes a la notificación (Ley 1755/2015 art. 26). "
    "Además, el art. 21 de la Ley 1712 obliga a entregar las partes no reservadas del "
    "documento: una reserva parcial no justifica negar todo."
)


def cargar():
    if not os.path.exists(LIBRO):
        return []
    return json.load(open(LIBRO, encoding="utf-8"))


def guardar(rs):
    with open(LIBRO, "w", encoding="utf-8") as fh:
        json.dump(rs, fh, ensure_ascii=False, indent=1)


def _d(s):
    return datetime.strptime(s[:10], "%Y-%m-%d").date()


def evaluar(r, hoy=None):
    hoy = hoy or date.today()
    dias, norma = PLAZOS.get(r["tipo"], (15, "Ley 1755/2015 art. 14"))
    rad = _d(r["radicado_el"])
    limite = sumar_habiles(rad, dias)
    r = dict(r)
    r["plazo_dias_habiles"] = dias
    r["norma_plazo"] = norma
    r["vence_el"] = limite.isoformat()
    r["habiles_transcurridos"] = habiles_entre(rad, min(hoy, limite)) if hoy > rad else 0
    r["habiles_restantes"] = habiles_entre(hoy, limite) if hoy < limite else 0

    if r["tipo"] in SIN_TERMINO:
        r["vence_el"] = limite.isoformat() + " (recordatorio, no plazo legal)"

    estado = r.get("estado", "pendiente")
    if estado == "respondida":
        r["situacion"] = "cerrada"
        r["accion"] = "Ninguna. Archivar la respuesta en el expediente."
    elif estado == "negada_por_reserva":
        r["situacion"] = "negada"
        r["accion"] = NEGADA_POR_RESERVA
        r["vence_el"] = sumar_habiles(_d(r.get("respondida_el", r["radicado_el"])), 10).isoformat()
    elif hoy > limite:
        r["situacion"] = "VENCIDA"
        r["accion"] = ESCALADA.get(r["tipo"], "Escalar por tutela.")
    elif r["habiles_restantes"] <= 2:
        r["situacion"] = "por vencer"
        r["accion"] = f"Vence en {r['habiles_restantes']} día(s) hábil(es). Preparar la escalada."
    else:
        r["situacion"] = "en término"
        r["accion"] = f"Esperar. Quedan {r['habiles_restantes']} días hábiles."
    return r


def tablero(rs, solo_vencidos=False):
    ev = [evaluar(r) for r in rs]
    orden = {"VENCIDA": 0, "negada": 1, "por vencer": 2, "en término": 3, "cerrada": 4}
    ev.sort(key=lambda r: (orden[r["situacion"]], r["vence_el"]))
    if solo_vencidos:
        ev = [r for r in ev if r["situacion"] in ("VENCIDA", "negada", "por vencer")]

    if not ev:
        return "", ev
    L = [f"# Radicados — {date.today().isoformat()}", ""]
    for r in ev:
        L.append(f"## [{r['situacion']}] {r['id']} — {r['entidad']}")
        L.append("")
        L.append(f"- **Asunto:** {r['asunto']}")
        L.append(
            f"- **Tipo:** {r['tipo']} · plazo {r['plazo_dias_habiles']} días hábiles "
            f"({r['norma_plazo']})"
        )
        L.append(f"- **Radicado el:** {r['radicado_el'][:10]} · **vence:** {r['vence_el']}")
        if r.get("numero_radicado"):
            L.append(f"- **N.º de radicado:** `{r['numero_radicado']}`")
        if r.get("expediente"):
            L.append(f"- **Expediente Centinela:** `{r['expediente']}`")
        L.append(f"- **Qué hacer:** {r['accion']}")
        L.append("")
    return "\n".join(L), ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--radicar", metavar="JSON", help="archivo o cadena JSON con el radicado")
    ap.add_argument("--vencidos", action="store_true")
    a = ap.parse_args()

    rs = cargar()
    if a.radicar:
        nuevo = json.load(open(a.radicar, encoding="utf-8")) if os.path.exists(a.radicar) else json.loads(a.radicar)
        for req in ("id", "tipo", "entidad", "asunto", "radicado_el"):
            if req not in nuevo:
                raise SystemExit(f"falta el campo obligatorio: {req}")
        if nuevo["tipo"] not in PLAZOS:
            raise SystemExit(f"tipo desconocido. Válidos: {', '.join(PLAZOS)}")
        nuevo.setdefault("estado", "pendiente")
        rs = [r for r in rs if r["id"] != nuevo["id"]] + [nuevo]
        guardar(rs)
        print(f"radicado {nuevo['id']} registrado; vence el {evaluar(nuevo)['vence_el']}")
        return 0

    md, ev = tablero(rs, a.vencidos)
    if not ev:
        return 0
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
