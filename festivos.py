#!/usr/bin/env python3
"""Días hábiles colombianos: festivos de ley, incluida la Ley Emiliani.

Por qué esto importa y no es un detalle: los plazos del derecho de petición
corren en días hábiles. Contar en días corridos hace que uno reclame antes de
tiempo —y queda mal parado— o que deje vencer el término para insistir. Un
error de tres días en abril basta para perder el recurso del art. 26.

Reglas:
  - Fijos: 1 ene, 1 may, 20 jul, 7 ago, 8 dic, 25 dic.
  - Ley 51 de 1983 (Emiliani): se trasladan al lunes siguiente el 6 ene,
    19 mar, 29 jun, 15 ago, 12 oct, 1 nov y 11 nov.
  - Móviles de Pascua: Jueves y Viernes Santo (no se trasladan); Ascensión
    (+43 días), Corpus Christi (+64) y Sagrado Corazón (+71), todos contados
    desde el Domingo de Pascua y ya caídos en lunes por construcción.
"""
from datetime import date, timedelta


def pascua(anio: int) -> date:
    """Domingo de Pascua por el algoritmo de Butcher (calendario gregoriano)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(anio, mes, dia + 1)


def _al_lunes(d: date) -> date:
    """Traslada al lunes siguiente. Si ya es lunes, se queda."""
    return d + timedelta(days=(7 - d.weekday()) % 7)


def festivos(anio: int) -> set:
    p = pascua(anio)
    fijos = [(1, 1), (5, 1), (7, 20), (8, 7), (12, 8), (12, 25)]
    emiliani = [(1, 6), (3, 19), (6, 29), (8, 15), (10, 12), (11, 1), (11, 11)]
    f = {date(anio, m, d) for m, d in fijos}
    f |= {_al_lunes(date(anio, m, d)) for m, d in emiliani}
    f |= {
        p - timedelta(days=3),   # Jueves Santo
        p - timedelta(days=2),   # Viernes Santo
        p + timedelta(days=43),  # Ascensión
        p + timedelta(days=64),  # Corpus Christi
        p + timedelta(days=71),  # Sagrado Corazón
    }
    return f


_cache = {}


def es_habil(d: date) -> bool:
    if d.weekday() >= 5:
        return False
    if d.year not in _cache:
        _cache[d.year] = festivos(d.year)
    return d not in _cache[d.year]


def sumar_habiles(inicio: date, n: int) -> date:
    """Día hábil número n contado desde el día siguiente al de radicación.

    Los términos del CPACA se cuentan a partir del día siguiente a la recepción,
    no desde el mismo día.
    """
    d, contados = inicio, 0
    while contados < n:
        d += timedelta(days=1)
        if es_habil(d):
            contados += 1
    return d


def habiles_entre(desde: date, hasta: date) -> int:
    """Días hábiles transcurridos, excluyendo el día de radicación."""
    n, d = 0, desde
    while d < hasta:
        d += timedelta(days=1)
        if es_habil(d):
            n += 1
    return n


if __name__ == "__main__":
    import sys

    for anio in (int(a) for a in (sys.argv[1:] or ["2026", "2027"])):
        print(f"\nFestivos {anio} ({len(festivos(anio))}):")
        for d in sorted(festivos(anio)):
            print("  ", d.isoformat(), d.strftime("%a"))
