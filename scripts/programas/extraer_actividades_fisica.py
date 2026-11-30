"""Extrae actividades, OA, horas e indicadores del programa Física 3° o 4° medio (2021, Formación Diferenciada).

El texto de este PDF tiene otro formato que el de Biología de los Ecosistemas: el título de la actividad va en
las líneas siguientes a «Actividad N», la duración aparece como «Duración Ú N horas.», los indicadores de las
actividades vienen tras «Algunos indicadores para evaluar formativamente esta actividad pueden ser:» con viñetas «•»
y los de la Actividad de evaluación tras «Indicadores de evaluación» con viñetas «Ú».
Uso: python scripts/programas/extraer_actividades_fisica.py programas/4M/fuente/programa.txt salida.json
"""
import re, json, sys

L = [l.rstrip() for l in open(sys.argv[1], encoding='utf-8').read().split('\n')]
PIE = re.compile(r'^(\d+ Programa de Estudio|Física Unidad \d+ \d+$|Física \d+$)')
UNIDADES = {1: 'Cosmos: ¿en qué momento y lugar del universo nos encontramos?',
            2: 'Fuerzas centrales: ¿de qué tratan y cómo se manifiestan en mi vida?',
            3: 'Cambio climático: del saber a la acción sostenible',
            4: 'Física moderna: ¿qué sabemos de lo más pequeño y lo más grande de la naturaleza?'}

# Inicio del cuerpo del programa (después de la visión global): primera «Actividad 1» con título en la línea siguiente
inicio = next(i for i, l in enumerate(L) if l.strip() == 'Actividad 1' and i > 1000)
fin = next(i for i, l in enumerate(L) if i > inicio and l.strip().startswith('Proyecto') and 'Física' in ''.join(L[i-3:i]) or (i > inicio and re.match(r'^P\s*R\s*O\s*Y\s*E\s*C\s*T\s*O', l.strip())))

heads = [i for i in range(inicio, fin) if re.fullmatch(r'Actividad [1-4]|Actividad de evaluación', L[i].strip())]
unidades = []; u = 0
for k, h in enumerate(heads):
    tope = heads[k + 1] if k + 1 < len(heads) else fin
    bloque = [l for l in L[h:tope] if not PIE.match(l.strip())]
    cab = bloque[0].strip()
    if cab == 'Actividad 1':
        u += 1; unidades.append({'n': u, 'nombre': UNIDADES[u], 'actividades': []})
    # título: líneas hasta «Que los estudiantes» o la primera «OA »
    tit = []
    for l in bloque[1:]:
        s = l.strip()
        if s.startswith('Que los estudiantes') or re.match(r'^OA [1-6a-i]\b', s): break
        tit.append(s)
    titulo = re.sub(r'\s+', ' ', ' '.join(tit)).strip()
    oas = []
    for l in bloque:
        if 'Duración' in l: break
        m = re.match(r'^OA ([1-6a-i])\b', l.strip())
        if m and m.group(1) not in oas: oas.append(m.group(1))
    horas = None
    for l in bloque:
        m = re.search(r'Duración\s*Ú?\s*(\d+)\s*horas', l)
        if m: horas = int(m.group(1)); break
    ind = []; buf = None; modo = None
    for l in bloque:
        s = l.strip()
        if cab.startswith('Actividad de'):
            if s.startswith('Indicadores de'): modo = 'ev'; continue
            if modo == 'ev':
                if s.startswith('evaluación'): continue
                if s.startswith('Ú'):
                    if buf: ind.append(buf)
                    buf = s[1:].strip(); continue
                if re.match(r'^OA [1-6a-i]\b', s) or s.startswith('Duración'):
                    if buf: ind.append(buf); buf = None
                    # puede haber más indicadores después de un OA (OA 6 de la evaluación)
                    modo = 'ev_oa'; continue
                if buf is not None and s: buf += ' ' + s
            elif modo == 'ev_oa':
                if s.startswith('Duración'): break
                if s.startswith('Ú'):
                    if buf: ind.append(buf)
                    buf = s[1:].strip(); modo = 'ev'; continue
        else:
            if modo != 'fin' and (s.startswith('Algunos indicadores') or s.startswith('Un indicador')): modo = 'pre'; continue
            if modo == 'pre':
                if s.startswith('•'): modo = 'act'
                else: continue
            if modo == 'act':
                if s.startswith('•'):
                    if buf: ind.append(buf)
                    buf = s[1:].strip()
                elif not s or s.startswith('Ú') or s.isupper() or re.match(r'^(R E|[A-ZÁÉÍÓÚ] [A-ZÁÉÍÓÚ] )', s):
                    if buf: ind.append(buf); buf = None
                    modo = 'fin'
                elif buf is not None: buf += ' ' + s
    if buf: ind.append(buf)
    ind = [re.sub(r'\s+', ' ', re.sub(r'(\w)- (\w)', r'\1\2', x)).strip() for x in ind]
    unidades[-1]['actividades'].append({
        'tipo': 'evaluacion' if cab.startswith('Actividad de') else 'actividad',
        'n': None if cab.startswith('Actividad de') else int(cab[-1]),
        'titulo': titulo, 'oa': oas, 'horas': horas, 'indicadores': ind, 'linea': h + 1})

json.dump(unidades, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for x in unidades:
    print('U', x['n'], x['nombre'])
    for a in x['actividades']:
        print('  ', a['tipo'][:4], a['n'], a['titulo'][:70], '| OA', ','.join(a['oa']), '|', a['horas'], 'h |', len(a['indicadores']), 'ind | l.', a['linea'])
