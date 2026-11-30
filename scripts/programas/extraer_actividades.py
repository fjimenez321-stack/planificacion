"""Extrae unidades, actividades, OA declarados, horas e indicadores de un programa 2021 (3° y 4° medio).

Estos programas no traen tablas OA | indicadores: los indicadores aparecen en cada actividad
("Algunos indicadores para evaluar formativamente...") y en la "Actividad de Evaluación".
Uso: python scripts/programas/extraer_actividades.py programas/3M/fuente/programa.txt salida.json
"""
import re, json, sys
raw = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\n')
HDR = re.compile(r'^(Programa de Estudio .+ [34]° (o|y) [34]° medio|Unidad de Currículum y Evaluación \d+|Ministerio de Educación, febrero 2021)')
L = [l.rstrip() for l in raw if not HDR.match(l.strip())]
txt = L
units = []; cur_u = None; cur_a = None; mode = None; buf = None
def flush():
    global buf
    if buf is not None and cur_a is not None:
        s = re.sub(r'\s+', ' ', buf).strip()
        if s: cur_a['indicadores'].append(s)
    buf = None
for i, l in enumerate(txt):
    s = l.strip()
    m = re.match(r'^Unidad ([1-4])\. (.+)', s)
    if m and '....' not in s and (not cur_u or int(m.group(1)) != cur_u['n']):
        flush(); nombre = m.group(2)
        nxt = txt[i+1].strip()
        if nxt and not nxt.startswith('Propósito'): nombre += ' ' + nxt
        cur_u = {'n': int(m.group(1)), 'nombre': nombre.strip().rstrip('.'), 'actividades': []}; units.append(cur_u); cur_a = None; mode = None; continue
    m = re.match(r'^Actividad (\d)\. (.+)|^Actividad de Evaluación[: ]*(.*)', s)
    if m and '....' not in s and cur_u:
        flush()
        titulo = (m.group(2) or m.group(3) or '').strip()
        nxt = txt[i+1].strip()
        if nxt and not nxt.isupper() and not nxt.startswith('OBJETIVOS'): titulo += ' ' + nxt
        cur_a = {'tipo': 'evaluacion' if m.group(3) is not None else 'actividad', 'n': int(m.group(1)) if m.group(1) else None,
                 'titulo': titulo.strip(' “”"').strip(), 'oa': [], 'horas': None, 'indicadores': []}
        cur_u['actividades'].append(cur_a); mode = 'oa'; continue
    if not cur_a: continue
    if mode == 'oa':
        for c in re.findall(r'^OA ([1-5a-i])[.:]', s): 
            if c not in cur_a['oa']: cur_a['oa'].append(c)
        if s.upper().startswith('INDICADORES DE EVALUACI'): mode = 'ind_eval'; continue
        if s.upper().startswith('DURACI'): mode = 'dur'; continue
    elif mode == 'dur':
        h = re.search(r'(\d+)\s*horas', s, re.I)
        if h: cur_a['horas'] = int(h.group(1)); mode = 'body'
        continue
    elif mode == 'ind_eval':
        if s.upper().startswith('DURACI'): flush(); mode = 'dur'; continue
        if s.startswith('•'): flush(); buf = s[1:]
        elif buf is not None and s: buf += ' ' + s
        continue
    if mode == 'body' and re.match(r'^(Algunos indicadores|Un indicador) para evaluar formativamente', s):
        mode = 'ind_act'; continue
    if mode == 'ind_act':
        if re.match(r'^[-−–] ', s): flush(); buf = s[2:]
        elif s.startswith('•') or s.startswith('Conexión') or not s: flush(); mode = 'body'
        elif buf is not None: buf += ' ' + s
        else: mode = 'body'
flush()
json.dump(units, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for u in units:
    print('U', u['n'], u['nombre'])
    for a in u['actividades']:
        print('  ', a['tipo'][:4], a['n'], a['titulo'][:60], '| OA', ','.join(a['oa']), '|', a['horas'], 'h |', len(a['indicadores']), 'ind')
