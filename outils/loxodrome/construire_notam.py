#!/usr/bin/env python3
"""Compile le lecteur de NOTAM de Loxodrome et le pose dans index.html.

Loxodrome : https://github.com/0intro/loxodrome, licence MIT,
(c) 2026 David du Colombier. On compile src/lib/notam/parser.ts et
geometry.ts (et ce qu'ils importent) en un seul bloc, expose sous
window.LoxoNotam = { parseNotams, notamShapes }.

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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) < 2:
        raise SystemExit(__doc__)
    loxo, esbuild = os.path.abspath(args[0]), args[1]
    idx = args[2] if len(args) > 2 else 'index.html'
    entree = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'entree_notam.ts')
    commit = subprocess.run(['git', '-C', loxo, 'rev-parse', 'HEAD'], capture_output=True,
                            text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        sortie = os.path.join(tmp, 'lecteur.js')
        subprocess.run([esbuild, entree, '--bundle', '--format=iife', '--global-name=LoxoNotam',
                        '--target=es2017,safari15', '--minify',
                        '--alias:$lib=' + os.path.join(loxo, 'src', 'lib'),
                        '--define:import.meta.env.DEV=false', '--define:import.meta.env={}',
                        '--log-level=error', '--outfile=' + sortie], check=True)
        js = open(sortie, encoding='utf8').read().strip()
    if '</script' in js.lower():
        raise SystemExit('le bloc compile contient </script : refus')
    bloc = (DEBUT + '\n<script>\n' + (LICENCE % commit) + '\n' + js
            + '\ntry{window.LoxoNotam=LoxoNotam;}catch(e){}\n</script>\n' + FIN + '\n')
    s = open(idx, encoding='utf8').read()
    if DEBUT in s:
        i, j = s.index(DEBUT), s.index(FIN) + len(FIN) + 1
        s2, mode = s[:i] + bloc + s[j:], 'remplace'
    else:
        if s.count(ANCRE) != 1:
            raise SystemExit('ancre introuvable')
        s2, mode = s.replace(ANCRE, bloc + ANCRE), 'insere'
    print('%s : %d octets, Loxodrome %s' % (mode, len(bloc.encode('utf8')), commit[:12]))
    if '--ecrire' in sys.argv:
        open(idx, 'w', encoding='utf8').write(s2)
        print('ecrit :', idx)
    else:
        print('(essai : rien ecrit — ajouter --ecrire)')


if __name__ == '__main__':
    main()
