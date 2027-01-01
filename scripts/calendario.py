#!/usr/bin/env python3
"""Ubica las semanas de las planificaciones en el calendario escolar.

Lee calendario/<año>.yaml, actualiza `encabezado.mes` de cada unidad (sube
`version` solo si el mes cambia) y escribe calendario/<año>.md.

Uso:
    python scripts/calendario.py 2027            # actualiza
    python scripts/calendario.py 2027 --check    # solo muestra las diferencias
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre "
         "octubre noviembre diciembre").split()
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]


def semanas(desde, hasta, receso):
    """Lista (primer día, último día) de cada semana lectiva del tramo."""
    res, lunes = [], desde - timedelta(days=desde.weekday())
    while lunes <= hasta:
        if not receso["inicio"] <= lunes <= receso["termino"]:
            res.append((max(lunes, desde), min(lunes + timedelta(days=4), hasta)))
        lunes += timedelta(days=7)
    return res


def texto_mes(a, b):
    # si la primera semana cae casi entera en el mes siguiente, cuenta ese mes
    if (a + timedelta(days=2)).month != a.month:
        a += timedelta(days=2)
    i, f = MESES[a.month - 1], MESES[b.month - 1]
    t = i if i == f else f"{i} {'y' if b.month - a.month == 1 else 'a'} {f}"
    return t.capitalize()


def corta(d):
    return f"{d.day} {MESES[d.month - 1][:3]}"


def contar(c, dia, hasta):
    libres, n, d = set(c["feriados"]), 0, c["primer_semestre"]["inicio"]
    s1, s2, r = c["primer_semestre"], c["segundo_semestre"], c["receso_fiestas_patrias"]
    while d <= hasta:
        lectivo = d <= s1["termino"] or d >= s2["inicio"]
        if (d.weekday() == dia and lectivo and d not in libres
                and not r["inicio"] <= d <= r["termino"]):
            n += 1
        d += timedelta(days=1)
    return n


def main(anio, solo_check):
    c = yaml.safe_load((RAIZ / f"calendario/{anio}.yaml").read_text(encoding="utf-8"))
    s1, s2, receso = c["primer_semestre"], c["segundo_semestre"], c["receso_fiestas_patrias"]
    tramo1 = semanas(c["semana_1"], s1["termino"], receso)
    tramo2 = semanas(s2["inicio"], s2["termino"], receso)
    filas, tocados = [], []
    for carpeta in sorted((RAIZ / "cursos").glob(f"*/planificaciones/{anio}")):
        curso = carpeta.parent.parent.name
        cupo = c["semanas_primer_semestre"]
        disp = tramo1[:cupo.get(curso, cupo["defecto"])] + tramo2
        limite = c["cierre_actas_4M"] if curso.startswith("4M") else s2["termino"]
        k = 0
        for ruta in sorted(carpeta.glob("U*.yaml")):
            txt = ruta.read_text(encoding="utf-8")
            plan = yaml.safe_load(txt)
            n = len(plan["semanas"])
            if k + n > len(disp) or disp[k + n - 1][1] > limite:
                sys.exit(f"✗ {curso} {ruta.stem}: no cabe antes del {limite}")
            ini, fin = disp[k][0], disp[k + n - 1][1]
            k += n
            nuevo, viejo = texto_mes(ini, fin), plan["encabezado"]["mes"]
            filas.append(f"| `{curso}` | {ruta.stem.split('-')[0]} | {n} | {corta(ini)} | {corta(fin)} | {nuevo} |")
            if nuevo != viejo:
                tocados.append(ruta.relative_to(RAIZ))
                print(f"{curso} {ruta.stem}: {viejo} → {nuevo}")
                if not solo_check:
                    txt = re.sub(r"(?m)^  mes: .*$", f"  mes: {nuevo}", txt, count=1)
                    txt = re.sub(r"(?m)^version: .*$", f"version: {plan['version'] + 1}", txt, count=1)
                    ruta.write_text(txt, encoding="utf-8")
    md = [f"# Calendario {anio} aplicado a las planificaciones", "",
          f"Generado con `python scripts/calendario.py {anio}` desde `{anio}.yaml`; no editar a mano.", "",
          f"- **Primer semestre:** {corta(s1['inicio'])} a {corta(s1['termino'])}. La semana 1 es la del {corta(c['semana_1'])}.",
          f"- **Segundo semestre:** {corta(s2['inicio'])} a {corta(s2['termino'])}.",
          f"- **Receso de Fiestas Patrias:** {corta(receso['inicio'])} a {corta(receso['termino'])}.",
          f"- **Recuperación (por confirmar):** {corta(c['recuperacion']['inicio'])} a {corta(c['recuperacion']['termino'])}. Queda como margen: ninguna unidad la usa.",
          f"- **Cierre de actas de 4° medio:** {corta(c['cierre_actas_4M'])}.", "",
          "## Clases reales según el día del bloque", "",
          "Un bloque semanal, descontados feriados, jornadas y receso.", "",
          "| Día | Hasta el 3 dic | Con recuperación | 4° medio (hasta el 12 nov) |", "|---|---|---|---|"]
    for i, d in enumerate(DIAS):
        md.append(f"| {d} | {contar(c, i, s2['termino'])} | {contar(c, i, c['recuperacion']['termino'])} | {contar(c, i, c['cierre_actas_4M'])} |")
    md += ["", "## Unidades", "", "| Curso | Unidad | Semanas | Desde | Hasta | Mes |", "|---|---|---|---|---|---|"] + filas
    if not solo_check:
        (RAIZ / f"calendario/{anio}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(tocados)} unidades con mes distinto")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--check"]
    if not args:
        sys.exit(__doc__)
    sys.exit(main(args[0], "--check" in sys.argv))
