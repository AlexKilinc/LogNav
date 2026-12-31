# Code repris de Loxodrome

Loxodrome : <https://github.com/0intro/loxodrome>, licence MIT,
© 2026 David du Colombier. La licence permet la reprise à condition de garder
la mention de copyright et le texte de la licence avec la partie reprise :
les deux blocs générés les portent, ne pas les retirer.

| Bloc dans `index.html` | Ce qu'il contient | Outil |
|---|---|---|
| `VAC_GEO` (v.732) | relevé de calage des planches VAC, un cycle | `outils/sia/maj_vacgeo.py` |
| `LOXO_NOTAM` (v.733) | lecteur de la géométrie écrite dans le texte des NOTAM | `outils/loxodrome/construire_notam.py` |

## Lecteur de NOTAM — `LOXO_NOTAM`

On compile `src/lib/notam/parser.ts` et `geometry.ts` (et ce qu'ils
importent) en un seul bloc, `window.LoxoNotam = { parseNotams, notamShapes }`,
posé dans son propre `<script>` juste avant le module de la carte. S'il ne se
charge pas (navigateur trop ancien : il faut iOS 16.4 ou plus pour certaines
expressions régulières), l'application garde les cercles de la ligne Q.

Pour le refaire (nouvelle version de Loxodrome) :

```
git clone --depth 1 https://github.com/0intro/loxodrome /chemin/loxodrome
npm install esbuild@0.24          # dans un dossier de travail
python3 -I outils/loxodrome/construire_notam.py /chemin/loxodrome <dossier>/node_modules/.bin/esbuild index.html
python3 -I outils/loxodrome/construire_notam.py /chemin/loxodrome <dossier>/node_modules/.bin/esbuild index.html --ecrire
```

Le commit de Loxodrome utilisé est écrit dans l'en-tête du bloc. Après
reconstruction, relancer le banc NOTAM : la lecture des zones, des positions,
des rayons et des radiaux « RDL .../... ARP » doit rester identique.

Ce que l'application en fait (`ntmGeo` dans `index.html`) : elle lit le texte
**original** (anglais) de chaque NOTAM. Une zone, un cercle ou un point lu
remplace le cercle de la ligne Q. Une forme invraisemblable est écartée : hors
d'Europe de l'Ouest, démesurée, ou à plus de 60 km au-delà du rayon de sa
propre ligne Q.
