# Code repris de Loxodrome

Loxodrome : <https://github.com/0intro/loxodrome>, licence MIT,
© 2026 David du Colombier. La licence permet la reprise à condition de garder
la mention de copyright et le texte de la licence avec la partie reprise :
les deux blocs générés les portent, ne pas les retirer.

| Bloc dans `index.html` | Ce qu'il contient | Outil |
|---|---|---|
| `VAC_GEO` (v.732) | relevé de calage des planches VAC, un cycle | `outils/sia/maj_vacgeo.py` |
| `LOXO_NOTAM` (v.733, étendu en v.735) | lecteur du texte des NOTAM : géométrie, et ce qu'ils ferment ou changent sur un terrain ; table française des Q-codes | `outils/loxodrome/construire_notam.py` |
| `SUP_GEO` (v.736) | relevé des zones des SUP AIP de métropole (géométrie, niveaux, créneaux, consignes) | `outils/loxodrome/maj_supgeo.py` |
| `LOXO_SUP` (v.736) | lecteur des horaires d'activité des zones SUP AIP | `outils/loxodrome/construire_notam.py` |

## Lecteur de NOTAM — `LOXO_NOTAM`

On compile les modules listés dans `entree_notam.ts` (et ce qu'ils
importent) en un seul bloc, `window.LoxoNotam`,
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

### Ce qu'un NOTAM ferme ou change sur un terrain (v.735)

`ntmFaits` dans `index.html`. Le Q-code dit de quoi parle le NOTAM ; le
texte dit ce qu'il en fait :

| Sujet du Q-code | Lecteur Loxodrome | Pastille |
|---|---|---|
| FA aérodrome | `parseAerodromeClosure` | « AD fermé » (rouge) |
| MR piste | `closedRunwayEnds` | « RWY 07/25 fermée » (rouge) |
| MD distances déclarées | `parseDeclaredDistances` | « RWY 35 : LDA 1565 m » (ambre) |
| FU… carburant, hors service | `parseFuelChange` | « 100LL indisponible » (rouge) ou « restriction » (ambre) |
| CF / ME / CACS fréquence | `parseFreqAssignments`, `allReplacements` | « TWR 118.930 (au lieu de 118.925) » |
| C…, FIS, hors service | `parseServiceClosure` | « 121.250 MHz indisponible » |
| autre sujet hors service | `qcodeFr.subjects` | « Feux à éclats séquentiels : hors service » |

Un lecteur ne conclut que sur une phrase qu'il explique en entier :
« RWY 07/25 CLSD EXC FOR ... » n'est pas une fermeture. Les pastilles
s'ajoutent au texte, elles ne le remplacent pas. Le listing résume chaque
terrain sous son nom ; le badge du terrain sur la carte passe au rouge quand
une fermeture est en vigueur.

### Niveaux F) / G) (v.735)

Le relais `supabase/functions/cartes` (version 7.56) transmet `plancher` et
`plafond`, les items F) et G) tels qu'écrits (SOFIA : `itemF` / `itemG` ;
autorouter : `itemf` / `itemg`). L'application les affiche à la place des
niveaux de vol de la ligne Q. Tant que le relais n'est pas redéployé, elle
garde la ligne Q, comme avant.

## Zones des SUP AIP — `SUP_GEO` et `LOXO_SUP` (v.736)

**Le relevé.** Loxodrome lit les PDF des SUP AIP du SIA avec son outil
`cmd/supaip` et publie le résultat dans `public/data/fr-supaip.json` :
zones (polygones, cercles), limites verticales, créneaux d'activation,
consignes de pénétration, fréquences, gestionnaire, téléphones. On en garde
la métropole, les SUP encore en vigueur à la date du relevé, et ceux qui ont
au moins une zone dessinable. Pour le rafraîchir :

```
git -C /chemin/loxodrome pull
python3 -I outils/loxodrome/maj_supgeo.py /chemin/loxodrome/public/data/fr-supaip.json index.html
python3 -I outils/loxodrome/maj_supgeo.py /chemin/loxodrome/public/data/fr-supaip.json index.html --ecrire
```

La date du relevé vient de `fr-supaip.meta.json`, à côté du fichier. Un SUP
publié après le relevé n'a pas de zone : le listing le garde avec son PDF.
Après 35 jours, la bulle d'une zone signale que le relevé est ancien.

**Le lecteur d'horaires.** `entree_sup.ts` compile `loadSupAip` et
`resolveActivity` de Loxodrome. Il gère les jours fériés, le lever et le
coucher du soleil, et les zones « activables » ou « activables par NOTAM ».
Le module de lecture de fichiers de Loxodrome est remplacé par
`stub_fetch.ts`, puisque le relevé est déjà dans la page. La construction des
règles d'une zone reprend `supaipVolumes` / `zoneStanding`
(`src/lib/nav/alertVolumes.ts`), sans le reste de ce module, qui tire l'état
de l'application Loxodrome.

**Ce que l'application dessine** (`supZonesVol`, `supDessine`) : dans la
couche Notam/SupAIP, les zones à moins d'environ 25 NM de la route, actives
(rouge plein) ou activables (orange tireté) dans la fenêtre des NOTAM. Une
zone que la route traverse en plan a un trait épais et passe en tête du
listing (chapitre « Zones SUP AIP »). On écarte, en le disant avec le compte :
- les zones dont le plancher est au FL195 ou plus haut ;
- celles d'un SUP qui ne figure plus à la liste du SIA, quand le relais la
  fournit (SUP annulé ou remplacé depuis le relevé).
