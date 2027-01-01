#!/usr/bin/env python3
"""Met a jour, dans index.html, le releve de calage des cartes VAC.

Le releve vient du projet Loxodrome (https://github.com/0intro/loxodrome,
licence MIT, (c) 2026 David du Colombier) : son fichier
public/data/fr-vacgeo.json dit, pour chaque planche de l'Atlas VAC du SIA,
quelle page porte une carte, le rectangle de cette carte dans la page (en
points PDF, origine en bas a gauche) et les six coefficients qui changent un
point de ce rectangle en position :

    lon = A*x + C*y + E
    lat = B*x + D*y + F

On ne garde que les aerodromes (section 2, code OACI a quatre lettres) : les
helistations (section 3) ne sont pas dans LogNavAK.

Usage :
    python3 -I outils/sia/maj_vacgeo.py <fr-vacgeo.json> [index.html] [--ecrire]

Sans --ecrire, le script dit seulement ce qu'il ferait. Le releve doit etre
celui du cycle en vigueur dans l'application (window.__AIRAC_DATE) : sinon
les planches telechargees ne seraient pas celles qui ont ete mesurees, et le
script refuse.
"""
import json
import re
import sys

DEBUT = '/* VAC_GEO:debut */'
FIN = '/* VAC_GEO:fin */'
ANCRE = '/* ===== Cartes VAC g\u00e9or\u00e9f\u00e9renc\u00e9es \u2014 calage par la piste ===== */'
METHODES = {'graticule': 'g', 'runway': 'r', 'override': 'm', 'helipad': 'h'}
ORDRE = {'APP': 0, 'ATT': 1, 'GMC': 2}

LICENCE = """/* Releve de calage des cartes VAC — tire du projet Loxodrome
   (https://github.com/0intro/loxodrome, public/data/fr-vacgeo.json),
   d'apres les planches de l'Atlas VAC du SIA (Licence Ouverte).
   Genere par outils/sia/maj_vacgeo.py ; ne pas modifier a la main.

   MIT License

   Copyright (c) 2026 David du Colombier

   Permission is hereby granted, free of charge, to any person obtaining a copy
   of this software and associated documentation files (the "Software"), to deal
   in the Software without restriction, including without limitation the rights
   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
   copies of the Software, and to permit persons to whom the Software is
   furnished to do so, subject to the following conditions:

   The above copyright notice and this permission notice shall be included in all
   copies or substantial portions of the Software.

   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
   SOFTWARE. */"""


def nombre(x):
    """Ecriture courte et exacte : 0.000694976 et non 6.94976e-04."""
    if x == 0:
        return '0'
    t = repr(float(x))
    if 'e' in t:
        t = ('%.12f' % x).rstrip('0').rstrip('.')
    if t.endswith('.0'):
        t = t[:-2]
    return t


def releve(chemin):
    with open(chemin, encoding='utf8') as f:
        d = json.load(f)
    ix = {k: i for i, k in enumerate(d['fields'])}
    for k in ('ident', 'section', 'page', 'kind', 'clip', 'aff', 'quality'):
        if k not in ix:
            raise SystemExit('colonne absente du releve : ' + k)
    ad = {}
    for r in d['rows']:
        code = str(r[ix['ident']]).upper()
        if r[ix['section']] != 2 or not re.fullmatch(r'[A-Z]{4}', code):
            continue
        clip, aff = r[ix['clip']], r[ix['aff']]
        if len(clip) != 4 or len(aff) != 6:
            continue
        q = r[ix['quality']] or {}
        ad.setdefault(code, []).append(
            (r[ix['page']], r[ix['kind']], clip, aff, METHODES.get(q.get('method'), '?')))
    for code in ad:
        ad[code].sort(key=lambda t: (ORDRE.get(t[1], 9), t[0]))
    return ad


def bloc(ad, cycle, lib, source):
    lignes = []
    for code in sorted(ad):
        rs = ','.join('[%d,"%s",[%s],[%s],"%s"]' % (
            p, k, ','.join(nombre(v) for v in c), ','.join(nombre(v) for v in a), m)
            for p, k, c, a, m in ad[code])
        lignes.append('"%s":[%s]' % (code, rs))
    return (DEBUT + '\n' + LICENCE + '\nwindow.__VAC_GEO={cycle:"%s",lib:"%s",src:"%s",ad:{\n%s\n}};\n' % (
        cycle, lib, source, ',\n'.join(lignes)) + FIN)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ecrire = '--ecrire' in sys.argv
    if not args:
        raise SystemExit(__doc__)
    src = args[0]
    idx = args[1] if len(args) > 1 else 'index.html'
    meta_chemin = re.sub(r'\.json$', '.meta.json', src)
    try:
        with open(meta_chemin, encoding='utf8') as f:
            meta = json.load(f)
    except OSError:
        raise SystemExit('fichier meta absent : ' + meta_chemin)
    cycle = meta.get('effective', '')
    with open(idx, encoding='utf8') as f:
        s = f.read()
    m = re.search(r"window\.__AIRAC_DATE='(\d{4}-\d{2}-\d{2})'", s)
    m2 = re.search(r"window\.__AIRAC_CYCLE='([0-9/]+)'", s)
    if not m or not m2:
        raise SystemExit('cycle AIRAC introuvable dans ' + idx)
    if m.group(1) != cycle:
        raise SystemExit('releve du %s, application au cycle du %s : refus' % (cycle, m.group(1)))
    ad = releve(src)
    n = sum(len(v) for v in ad.values())
    source = 'Loxodrome fr-vacgeo, analyseur %s' % meta.get('parserVersion', '?')
    neuf = bloc(ad, cycle, m2.group(1), source)
    if DEBUT in s:
        i, j = s.index(DEBUT), s.index(FIN) + len(FIN)
        s2 = s[:i] + neuf + s[j:]
        mode = 'remplace'
    else:
        if s.count(ANCRE) != 1:
            raise SystemExit('ancre du module de calage introuvable')
        s2 = s.replace(ANCRE, neuf + '\n' + ANCRE)
        mode = 'insere'
    print('%s : %d aerodromes, %d cartes, cycle %s (%s), %d octets' % (
        mode, len(ad), n, cycle, m2.group(1), len(neuf.encode('utf8'))))
    if ecrire:
        with open(idx, 'w', encoding='utf8') as f:
            f.write(s2)
        print('ecrit :', idx)
    else:
        print('(essai : rien ecrit — ajouter --ecrire)')


if __name__ == '__main__':
    main()
