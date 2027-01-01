# -*- coding: utf-8 -*-
"""Usage : python3 -I injection_aero.py <XML_SIA.xml> <index.html> <copie a fabriquer>
   Test d'injection : trois fausses erreurs dans une COPIE de index.html,
   puis le comparateur doit les retrouver toutes les trois."""
import sys, io, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_aero as compare
xml, src, dst = sys.argv[1:4]
s = io.open(src, encoding='utf-8').read()
INJ = [  # (description, ancien, nouveau)
 ("altitude LFAB 344 -> 354 (fiche)", '"n":"DIEPPE SAINT AUBIN","e":"344"', '"n":"DIEPPE SAINT AUBIN","e":"354"'),
 ("piste LFAD 05/23 -> 04/22 (carte)", '["LFAD","COMPIEGNE",', None),
 ("frequence LFAC AFIS 119.485 -> 119.480 (fiche)", '"r":"CALAIS Information","np":"1","dp":"06/24* (1535m, rev\\xEAtue)","f":"AFIS 119.485', '"r":"CALAIS Information","np":"1","dp":"06/24* (1535m, rev\\xEAtue)","f":"AFIS 119.480'),
]
for d, a, b in INJ:
    if b is None:  # renumerotation dans l'enregistrement AERO de LFAD
        i = s.index(a); j = s.index(']]', i)
        seg = s[i:j]; assert seg.count('"05/23"') == 1
        s = s[:i] + seg.replace('"05/23"', '"04/22"') + s[j:]
    else:
        assert s.count(a) == 1, d
        s = s.replace(a, b)
io.open(dst, 'w', encoding='utf-8').write(s)
ecarts, derog, hors = compare.compare(xml, dst)
base, _, _ = compare.compare(xml, src)
cle = lambda e: (e['oaci'], e['table'], e['champ'])
nouveaux = [e for e in ecarts if cle(e) not in {cle(x) for x in base}]
for e in nouveaux:
    print('  detecte : %s %s %s  app=%s sia=%s' % (e['oaci'], e['table'], e['champ'], e['app'], e['sia']))
attendus = {('LFAB', 'FICHE', 'altitude'), ('LFAD', 'AERO', 'pistes'), ('LFAC', 'FICHE', 'frequence AFIS')}
trouves = {cle(e) for e in nouveaux}
for a in sorted(attendus):
    print('  %-40s %s' % (' '.join(a), 'DETECTE' if a in trouves else 'MANQUE'))
print('resultat : %d/3 detectees, %d ecart(s) parasite(s)' % (len(attendus & trouves), len(trouves - attendus)))
