#!/usr/bin/env python3
"""Compile les lecteurs repris de Loxodrome et les pose dans index.html.

Loxodrome : https://github.com/0intro/loxodrome, licence MIT,
(c) 2026 David du Colombier. Deux blocs, chacun dans son <script> :
- LOXO_NOTAM (entree_notam.ts) -> window.LoxoNotam : texte des NOTAM ;
- LOXO_SUP (entree_sup.ts) -> window.LoxoSup : lecture du releve des zones
  SUP AIP et etat d'activite d'une zone (v.736). Le module de lecture de
  fichiers de Loxodrome y est remplace par stub_fetch.ts : le releve est
  deja dans la page (bloc SUP_GEO, outils/loxodrome/maj_supgeo.py).

Usage :
    python3 -I outils/loxodrome/construire_notam.py <clone loxodrome> <esbuild> [index.html] [--ecrire]

<esbuild> : chemin de l'executable esbuild (npm install esbuild@0.24).
Le bloc est pose dans son propre <script>, juste avant le module de la carte :
s'il ne se charge pas (navigateur trop ancien), l'application garde les
cercles de la ligne Q, comme avant.
"""
import os
import subprocess
import sys
import tempfile

DEBUT = '<!-- LOXO_NOTAM:debut -->'
FIN = '<!-- LOXO_NOTAM:fin -->'
ANCRE = '<script>\nwindow.__TRACE_MARKUP='

LICENCE = """/* Lecteur de geometrie des NOTAM et de ce qu'ils ferment ou changent sur
   un terrain — compile depuis le projet Loxodrome
   (https://github.com/0intro/loxodrome, src/lib/notam et
   src/lib/i18n/fr/qcode.ts), commit %s.
   Genere par outils/loxodrome/construire_notam.py ; ne pas modifier a la main.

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


BLOCS = [
    # (entree, nom global, debut, fin, alias en plus, titre)
    ('entree_notam.ts', 'LoxoNotam', DEBUT, FIN, [],
     "Lecteur de geometrie des NOTAM et de ce qu'ils ferment ou changent sur\n"
     "   un terrain — compile depuis le projet Loxodrome\n"
     "   (https://github.com/0intro/loxodrome, src/lib/notam et\n"
     "   src/lib/i18n/fr/qcode.ts)"),
    ('entree_sup.ts', 'LoxoSup', '<!-- LOXO_SUP:debut -->', '<!-- LOXO_SUP:fin -->',
     ['$lib/data/fetchData=stub_fetch.ts'],
     "Horaires d'activite des zones SUP AIP — compile depuis le projet Loxodrome\n"
     "   (https://github.com/0intro/loxodrome, src/lib/data/supaip.ts,\n"
     "   activity.ts et ce qu'ils importent)"),
]


def compile_bloc(esbuild, loxo, ici, commit, entree, glob, alias_plus, titre):
    with tempfile.TemporaryDirectory() as tmp:
        sortie = os.path.join(tmp, 'lecteur.js')
        cmd = [esbuild, os.path.join(ici, entree), '--bundle', '--format=iife',
               '--global-name=' + glob, '--target=es2017,safari15', '--minify']
        for a in alias_plus:
            k, v = a.split('=', 1)
            cmd.append('--alias:%s=%s' % (k, os.path.join(ici, v)))
        cmd += ['--alias:$lib=' + os.path.join(loxo, 'src', 'lib'),
                '--define:import.meta.env.DEV=false', '--define:import.meta.env={}',
                '--log-level=error', '--outfile=' + sortie]
        subprocess.run(cmd, check=True)
        js = open(sortie, encoding='utf8').read().strip()
    if '</script' in js.lower():
        raise SystemExit('le bloc compile contient </script : refus')
    entete = LICENCE.replace('Lecteur de geometrie des NOTAM et de ce qu\'ils ferment ou changent sur\n'
                             '   un terrain — compile depuis le projet Loxodrome\n'
                             '   (https://github.com/0intro/loxodrome, src/lib/notam et\n'
                             '   src/lib/i18n/fr/qcode.ts)', titre)
    return (entete % commit) + '\n' + js + '\ntry{window.%s=%s;}catch(e){}' % (glob, glob)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) < 2:
        raise SystemExit(__doc__)
    loxo, esbuild = os.path.abspath(args[0]), args[1]
    idx = args[2] if len(args) > 2 else 'index.html'
    ici = os.path.dirname(os.path.abspath(__file__))
    commit = subprocess.run(['git', '-C', loxo, 'rev-parse', 'HEAD'], capture_output=True,
                            text=True, check=True).stdout.strip()
    s = open(idx, encoding='utf8').read()
    apres = None
    for entree, glob, deb, fin, alias_plus, titre in BLOCS:
        bloc = (deb + '\n<script>\n' + compile_bloc(esbuild, loxo, ici, commit, entree, glob,
                                                    alias_plus, titre)
                + '\n</script>\n' + fin + '\n')
        if deb in s:
            i, j = s.index(deb), s.index(fin) + len(fin) + 1
            s, mode = s[:i] + bloc + s[j:], 'remplace'
        elif apres:
            j = s.index(apres) + len(apres) + 1
            s, mode = s[:j] + bloc + s[j:], 'insere'
        else:
            if s.count(ANCRE) != 1:
                raise SystemExit('ancre introuvable')
            s, mode = s.replace(ANCRE, bloc + ANCRE), 'insere'
        apres = fin
        print('%s %s : %d octets, Loxodrome %s' % (mode, glob, len(bloc.encode('utf8')), commit[:12]))
    if '--ecrire' in sys.argv:
        open(idx, 'w', encoding='utf8').write(s)
        print('ecrit :', idx)
    else:
        print('(essai : rien ecrit — ajouter --ecrire)')


if __name__ == '__main__':
    main()
