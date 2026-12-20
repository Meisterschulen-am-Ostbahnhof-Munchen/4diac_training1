#!/usr/bin/env python3
"""Nachbau der 4diac-IDE-Kollisionspruefung ("Collision between A and B").

Aufruf:
  python3 collision_check.py [--ws WORKSPACE] [--wc 47] [--struct] DATEI.SUB [...]

WORKSPACE = 4diacIDE-workspace (enthaelt .lib/ und die Projekte); Default: Umgebungsvariable
DIAC_WS oder das aktuelle Verzeichnis. --wc = Zeichenbreite in IEC-Einheiten (IDE liegt bei
ca. 46.5-49, mit 46.5/47/48 pruefen). --struct = STRUCT_MUX/DEMUX mit Schaetzgroesse mitpruefen
(Standard: ignoriert, Pins dynamisch aus dem StructuredType).
Ausgabe: je Kollision eine Zeile "DATEI A B". Exit-Code 1 bei Kollisionen.
"""
import argparse, glob, os, sys
import xml.etree.ElementTree as ET

S = 100 / 19.0            # 19 px Zeilenhoehe = 100 IEC-Einheiten
def sc(px): return px * S
HADJ = sc(7)              # Hoehenzuschlag HEIGHT_ADJUST (7 px)

def load_index(ws):
    idx = {}
    files = []
    for pat in ('.lib/*/typelib/**/*', 'test_*/**/*'):
        files += glob.glob(os.path.join(ws, pat), recursive=True)
    for f in files:
        if not f.endswith(('.fbt', '.SUB', '.adp', '.fct')) or '/elf/' in f:
            continue
        try:
            root = ET.parse(f).getroot()
        except Exception:
            continue
        cp = root.find('CompilerInfo')
        pk = cp.get('packageName') if cp is not None else ''
        il = root.find('InterfaceList')
        if il is None:
            il = root.find('SubAppInterfaceList')
        d = {'evin': [], 'evout': [], 'in': [], 'out': [], 'inout': [], 'plug': [], 'sock': []}
        if il is not None:
            for tag, k in (('EventInputs', 'evin'), ('SubAppEventInputs', 'evin'),
                           ('EventOutputs', 'evout'), ('SubAppEventOutputs', 'evout'),
                           ('InputVars', 'in'), ('OutputVars', 'out'), ('InOutVars', 'inout'),
                           ('Plugs', 'plug'), ('Sockets', 'sock')):
                e = il.find(tag)
                if e is not None:
                    d[k] += [x.get('Name') or '' for x in e]
        idx[(pk + '::' if pk else '') + root.get('Name')] = d
    return idx

def dims(idx, typ, name, wc, hidden=(), full=False):
    d = idx.get(typ)
    if d is None:
        return None
    d = {k: [n for n in v if n not in hidden] for k, v in d.items()}   # versteckte Pins zaehlen nicht
    L = lambda n: max(0, min(len(n), 60))
    lines = (max(len(d['evin']), len(d['evout'])) + 2 + max(len(d['in']), len(d['out']))
             + len(d['inout']) + max(len(d['plug']), len(d['sock'])))
    h = lines * 100 + HADJ
    name_w = len(name) * wc + sc(5)
    tname = typ if full else typ.split('::')[-1]   # Standard: Kurzname (voller Name gibt massenhaft Fehlalarme)
    type_w = min(len(tname), 121) * wc + sc(47)
    ev_in = max([L(n) * wc + sc(12) for n in d['evin']], default=0)
    ev_out = max([L(n) * wc + sc(12) for n in d['evout']], default=0)
    d_in = max([L(n) * wc + sc(12) for n in d['in']] + [L(n) * wc + sc(18) for n in d['inout']]
               + [L(n) * wc + sc(17) for n in d['sock']], default=0)
    d_out = max([L(n) * wc + sc(12) for n in d['out']] + [L(n) * wc + sc(18) for n in d['inout']]
                + [L(n) * wc + sc(17) for n in d['plug']], default=0)
    return max(name_w, type_w, ev_in + ev_out, d_in + d_out), h

def elements(idx, path, wc, full=False):
    root = ET.parse(path).getroot()
    net = root.find('SubAppNetwork')
    if net is None:
        net = root.find('FBNetwork')
    out = []
    if net is None:
        return out
    hid = {}
    for x in net:
        if x.tag in ('FB', 'SubApp'):
            hid[x.get('Name')] = {p.get('Name') for p in x.findall('Parameter')
                                  for a in p.findall('Attribute')
                                  if a.get('Name') == 'Visible' and a.get('Value') == 'false'}
    for x in net:
        if x.tag not in ('FB', 'SubApp'):
            continue
        t = x.get('Type') or ''
        n = x.get('Name') or ''
        try:
            X, Y = float(x.get('x')), float(x.get('y'))
        except Exception:
            continue
        if 'STRUCT_MUX' in t or 'STRUCT_DEMUX' in t:
            dm = (3500, 1900)       # Schaetzung, Pins haengen am StructuredType
        else:
            dm = dims(idx, t, n, wc, hid.get(n, ()), full)
        if dm is not None:
            out.append((n, X, Y, dm[0], dm[1], t))
    return out

def collisions(idx, path, wc, struct=False, full=False):
    els = elements(idx, path, wc, full)
    res = []
    for i in range(len(els)):
        for j in range(i + 1, len(els)):
            a, b = els[i], els[j]
            if not struct and ('STRUCT_' in a[5] or 'STRUCT_' in b[5]):
                continue
            ax1, ay1 = round(a[1]), round(a[2])
            ax2, ay2 = ax1 + round(a[3]), ay1 + round(a[4])
            bx1, by1 = round(b[1]), round(b[2])
            bx2, by2 = bx1 + round(b[3]), by1 + round(b[4])
            if ax1 < bx2 and bx1 < ax2 and ay1 < by2 and by1 < ay2:   # Margins = 0, Beruehren zaehlt nicht
                res.append((a[0], b[0]))
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ws', default=os.environ.get('DIAC_WS', '.'))
    ap.add_argument('--wc', type=float, default=47.0)
    ap.add_argument('--struct', action='store_true')
    ap.add_argument('--full', action='store_true', help='Typname inkl. Paket zaehlen (nur zum Experimentieren; ueberzaehlt stark)')
    ap.add_argument('files', nargs='+')
    a = ap.parse_args()
    idx = load_index(a.ws)
    n = 0
    for f in a.files:
        for x, y in collisions(idx, f, a.wc, a.struct, a.full):
            print(os.path.basename(f), x, y)
            n += 1
    sys.exit(1 if n else 0)

if __name__ == '__main__':
    main()
