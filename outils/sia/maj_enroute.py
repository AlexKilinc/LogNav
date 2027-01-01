# -*- coding: utf-8 -*-
"""Met a jour FR_ENROUTE (frequences en route : FIR, ACC, SIV, CTA, TMA,
   CTR, RMZ, TMZ — la recherche de frequences) depuis le XML-SIA du cycle.

Usage :
    python3 -I maj_enroute.py <XML_SIA.xml> <index.html> [--ecrire]
Sans --ecrire, le script ne fait que comparer et rendre compte.

LA TABLE. Une entree par frequence : type et nom d'espace (t, z), service
(sv), indicatif (r), frequence (f), limites (lo, hi), horaire (h). Un
GROUPE est l'ensemble des entrees de meme (t, z, sv, r).

LE RATTACHEMENT. Le SIA rattache un service a un espace (balise Espace du
Service) : un groupe est compare a la reunion des frequences des services
de meme type et meme indicatif rattaches a l'espace « TypeEspace Nom ».
Un groupe que le SIA ne rattache a aucun espace est CONSERVE tel quel et
signale (au cycle 2026-12-24 : SIV CHEVREUSE, porte par LFPN, et RAIZET).

CE QUI EST ECRIT, groupe par groupe, quand l'ensemble differe :
  - une frequence disparue dont une voisine a 10 kHz au plus est apparue
    est REMPLACEE sur place (recanalisation 8,33) : limites gardees ;
  - une frequence disparue sans voisine est RETIREE ;
  - une frequence apparue est AJOUTEE apres le groupe, avec les limites
    de sa premiere entree ;
  - l'horaire (HO, H24, HX) des entrees ecrites est celui du SIA.
Rien d'autre ne bouge : ni les autres groupes, ni les limites, ni l'ordre.
"""
import sys, io, re, json, collections, xml.etree.ElementTree as ET

if len(sys.argv) < 3:
    print(__doc__); sys.exit(2)
xml, app = sys.argv[1], sys.argv[2]
ecrire = '--ecrire' in sys.argv[3:]


def T(e, b):
    x = e.find(b)
    return (x.text or '').strip() if x is not None else ''


sit = ET.parse(xml).getroot().find('Situation')
esp = {e.get('pk'): (T(e, 'TypeEspace'), T(e, 'Nom')) for e in sit.find('EspaceS')}
srv = {}
for s_ in sit.find('ServiceS'):
    pe = s_.find('Espace')
    if pe is None or pe.get('pk') not in esp:
        continue
    ind = (T(s_, 'IndicLieu') + ' ' + T(s_, 'IndicService')).strip()
    if ind.endswith(' .'):
        ind = ind[:-2]
    srv[s_.get('pk')] = {'esp': esp[pe.get('pk')], 't': T(s_, 'Service'), 'ind': ind, 'f': []}
for f in sit.find('FrequenceS'):
    ps = f.find('Service')
    o = srv.get(ps.get('pk')) if ps is not None else None
    v = T(f, 'Frequence')
    if o is not None and v and v not in [x for x, _ in o['f']]:
        o['f'].append((v, T(f, 'HorCode')))
sia = collections.defaultdict(list)          # (t, z, sv, r) -> [(f, h)]
for o in srv.values():
    cle = (o['esp'][0], o['esp'][1], o['t'], o['ind'])
    for p in o['f']:
        if p[0] not in [x for x, _ in sia[cle]]:
            sia[cle].append(p)


def js_str(t):
    o = ['"']
    for ch in t:
        c = ord(ch)
        if ch == '"': o.append('\\"')
        elif ch == '\\': o.append('\\\\')
        elif c < 0x20: o.append('\\u%04x' % c)
        elif c < 0x80: o.append(ch)
        elif c < 0x100: o.append('\\x%02X' % c)
        else: o.append('\\u%04x' % c)
    return ''.join(o) + '"'


def js_arr(a):
    return '[' + ','.join('{' + ','.join(js_str(k) + ':' + js_str(v) for k, v in e.items()) + '}'
                          for e in a) + ']'


s = io.open(app, encoding='utf-8').read()
DEB = 'const FR_ENROUTE='
i = s.index(DEB) + len(DEB)
j = s.index('];let _EN_ARR=', i) + 1
brut = s[i:j]
arr = json.loads(re.sub(r'\\x([0-9A-Fa-f]{2})', lambda m: '\\u00' + m.group(1), brut))
assert js_arr(arr) == brut, 'serialisation non fidele : arret'

cle = lambda e: (e['t'], e['z'], e['sv'], e['r'])
grp = collections.OrderedDict()
for e in arr:
    grp.setdefault(cle(e), []).append(e)

neuf, ecarts, orphelins = [], [], []
fait = set()
for e in arr:
    k = cle(e)
    if k in fait:
        continue
    fait.add(k)
    l = grp[k]
    if k not in sia:
        orphelins.append(k); neuf.extend(l); continue
    src = sia[k]
    sf = [x for x, _ in src]; sh = dict(src)
    af = [x['f'] for x in l]
    if set(af) == set(sf):
        neuf.extend(l); continue
    dispar = [x for x in af if x not in sf]
    apparu = [x for x in sf if x not in af]
    rempl = {}
    for x in dispar:
        voisins = [y for y in apparu if y not in rempl.values()
                   and abs(float(y) - float(x)) <= 0.0101]
        if voisins:
            rempl[x] = min(voisins, key=lambda y: abs(float(y) - float(x)))
    sortie = []
    for x in l:
        if x['f'] in sf:
            sortie.append(x)
        elif x['f'] in rempl:
            y = dict(x); y['f'] = rempl[x['f']]; y['h'] = sh[y['f']] or x['h']
            sortie.append(y)
    base = l[0]
    for y in apparu:
        if y not in rempl.values():
            sortie.append({'t': base['t'], 'z': base['z'], 'sv': base['sv'], 'r': base['r'],
                           'f': y, 'lo': base['lo'], 'hi': base['hi'], 'h': sh[y] or base['h']})
    ecarts.append((k, af, [x['f'] for x in sortie], rempl,
                   [x for x in dispar if x not in rempl],
                   [y for y in apparu if y not in rempl.values()]))
    neuf.extend(sortie)

print('entrees : %d -> %d ; groupes : %d ; en ecart avec le SIA : %d'
      % (len(arr), len(neuf), len(grp), len(ecarts)))
for k, af, nf, rempl, ret, ajo in ecarts:
    det = []
    if rempl: det.append('recanalise ' + ', '.join('%s->%s' % p for p in rempl.items()))
    if ret: det.append('retire ' + ', '.join(ret))
    if ajo: det.append('ajoute ' + ', '.join(ajo))
    print('  %-4s %-20s %-26s %s' % (k[0], k[1], k[3], ' ; '.join(det)))
if orphelins:
    print('sans rattachement au SIA, CONSERVES : ' +
          ' · '.join('%s %s (%s)' % (k[0], k[1], k[3]) for k in orphelins))
if ecrire and ecarts:
    io.open(app, 'w', encoding='utf-8').write(s[:i] + js_arr(neuf) + s[j:])
    print('index.html reecrit (FR_ENROUTE seulement).')
elif not ecrire:
    print('(releve seul — relancer avec --ecrire pour appliquer)')
