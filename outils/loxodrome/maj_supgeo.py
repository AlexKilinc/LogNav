#!/usr/bin/env python3
"""Pose dans index.html le releve des zones SUP AIP de Loxodrome (bloc SUP_GEO).

Source : fr-supaip.json du projet Loxodrome (public/data/, regenere par son
outil cmd/supaip a partir des PDF des SUP AIP du SIA). Code de Loxodrome sous
licence MIT (c) 2026 David du Colombier ; donnees du SIA sous Licence Ouverte.

Usage :
    python3 -I outils/loxodrome/maj_supgeo.py <fr-supaip.json> [index.html] [--ecrire]

Le fichier fr-supaip.meta.json, s'il est a cote, donne la date du releve
(generatedAt) et la version de l'analyseur. On ne garde que :
- la metropole ;
- les SUP encore valides a la date du releve (ou sans fin) ;
- les SUP dont au moins une zone a une geometrie.
On vide les champs que l'application n'affiche pas (texte anglais, PDF anglais,
avertissements de l'analyseur). Le bloc est pose dans son propre <script>,
juste avant le bloc LOXO_NOTAM.
"""
import json
import os
import sys

DEBUT = '<!-- SUP_GEO:debut -->'
FIN = '<!-- SUP_GEO:fin -->'
ANCRE = '<!-- LOXO_NOTAM:debut -->'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        raise SystemExit(__doc__)
    src = args[0]
    idx = args[1] if len(args) > 1 else 'index.html'
    d = json.load(open(src, encoding='utf8'))
    meta_p = os.path.join(os.path.dirname(os.path.abspath(src)), 'fr-supaip.meta.json')
    meta = json.load(open(meta_p, encoding='utf8')) if os.path.exists(meta_p) else {}
    releve = str(meta.get('generatedAt', ''))[:10]
    if len(releve) != 10:
        raise SystemExit('date du releve inconnue (fr-supaip.meta.json absent ?)')
    champs = d['fields']
    ix = {k: i for i, k in enumerate(champs)}
    for k in ('id', 'title', 'region', 'validTo', 'zones', 'descriptionEn', 'urlPdfEn', 'warnings'):
        if k not in ix:
            raise SystemExit('champ manquant dans le releve : ' + k)
    rows = []
    for r in d['rows']:
        if r[ix['region']] != 'metropole':
            continue
        vt = r[ix['validTo']]
        if vt and vt < releve:
            continue
        if not any(z.get('geometry') for z in (r[ix['zones']] or [])):
            continue
        r = list(r)
        r[ix['descriptionEn']] = ''
        r[ix['urlPdfEn']] = ''
        r[ix['warnings']] = []
        rows.append(r)
    corps = json.dumps({'releve': releve, 'analyseur': meta.get('parserVersion'),
                        'brut': {'fields': champs, 'rows': rows}},
                       ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    bloc = (DEBUT + '\n<script>\n/* Zones des SUP AIP (metropole) — releve du ' + releve
            + ' par le projet Loxodrome (https://github.com/0intro/loxodrome,\n'
            '   public/data/fr-supaip.json, outil cmd/supaip, licence MIT (c) 2026 David du\n'
            '   Colombier) depuis les PDF des SUP AIP du SIA (Licence Ouverte). Genere par\n'
            '   outils/loxodrome/maj_supgeo.py ; ne pas modifier a la main. */\n'
            'window.__SUP_GEO=' + corps + ';\n</script>\n' + FIN + '\n')
    s = open(idx, encoding='utf8').read()
    if DEBUT in s:
        i, j = s.index(DEBUT), s.index(FIN) + len(FIN) + 1
        s, mode = s[:i] + bloc + s[j:], 'remplace'
    else:
        if s.count(ANCRE) != 1:
            raise SystemExit('ancre LOXO_NOTAM introuvable : poser d\'abord les lecteurs')
        s, mode = s.replace(ANCRE, bloc + ANCRE), 'insere'
    nz = sum(len(r[ix['zones']]) for r in rows)
    print('%s : releve du %s, %d SUP, %d zones, %d octets' % (mode, releve, len(rows), nz,
                                                            len(bloc.encode('utf8'))))
    if '--ecrire' in sys.argv:
        open(idx, 'w', encoding='utf8').write(s)
        print('ecrit :', idx)
    else:
        print('(essai : rien ecrit — ajouter --ecrire)')


if __name__ == '__main__':
    main()
