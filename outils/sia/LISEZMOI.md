# Mise à jour du texte des espaces aériens, à chaque cycle AIRAC

`ASP_TXT.js` porte, pour chaque espace aérien, ses **horaires**, son
**activité** et ses **conditions** (gestionnaire, téléphone, CAG/CAM…).
C'est ce que la fiche d'espace affiche quand on clique une zone dans la
pile de la carte. Le fichier est **fabriqué**, jamais écrit à la main.

## La marche à suivre

1. Récupérer l'archive du cycle sur le site du SIA : *export_xml_bd_sia
   `<cycle>`*. Elle contient `XML_SIA_<cycle>.xml` (≈ 27 Mo).

2. Fabriquer le fichier :

   ```
   python3 -I outils/sia/gen_asp_txt.py \
       XML_SIA_2026-12-24.xml index.html ASP_TXT.js 2026-12-24
   ```

   Le script affiche ce qu'il a trouvé : nombre d'espaces décrits, dont
   les zones réglementées, la liste de ceux que le SIA ne décrit pas, et
   le poids du fichier. **Lire ce relevé** : une chute brutale de la
   couverture veut dire que le SIA a changé sa structure ou sa manière
   de nommer, pas que les zones ont disparu.

3. Reporter le cycle à **deux** endroits, qui servent de clé de cache :

   - `index.html` → `window.__AIRAC_DATE='<cycle>'`, juste au-dessus des
     chargements tardifs. C'est lui que `tardif('ASPT', …)` concatène, et
     la **seule** ligne à changer côté application ;
   - `sw.js` → la même adresse dans `PRECACHE`.

   Les deux doivent être identiques, sinon le service worker précharge
   une adresse que l'application ne demande jamais. Le banc `test_v656`
   le vérifie.

4. Changer, juste au-dessus, le **libellé du cycle** :

   ```js
   window.__AIRAC_CYCLE='11/26';
   ```

   Les **deux** badges s'en servent : celui du bandeau du log et celui du
   bandeau de la carte. Ils étaient écrits chacun de leur côté, et la
   carte a annoncé pendant un cycle entier une base qu'elle n'avait plus
   (`XML AIRAC 10/26` sur une base 11/26). Il n'y a plus qu'une source ;
   `test_v661` vérifie que les deux badges disent la même chose.

5. Relancer le banc :

   ```
   node test_v656.js && node test_v661.js
   ```

6. Téléverser sur `main` : `index.html`, `ASP_TXT.js`, `sw.js`.

## Ce que ce script NE fait PAS

Il ne touche qu'au **texte**. Le tracé des espaces, leurs limites et
leur classe vivent dans `window.__ASP` (index.html) ; la base des
aérodromes et des fréquences vit dans `AERO`. Ces deux-là se mettent à
jour séparément : les fréquences des espaces par `maj_frequences.py`, la
base des aérodromes par les outils ci-dessous. Le tracé des espaces
n'est pas outillé.

# Mise à jour de la base des aérodromes (depuis v.729)

Deux tables portent les aérodromes et **doivent rester d'accord** :
`AERO` (carte et log, 507 terrains) et `FR_AERO_MAP` (fiche AIRAC et
Recherche, 434 terrains). Les outils lisent `XML_SIA_<cycle>.xml` (jamais
le fichier AIXM) avec la bibliothèque standard seule (`sia_xml.py`).

```
python3 -I outils/sia/compare_aero.py    XML_SIA_<cycle>.xml index.html
python3 -I outils/sia/injection_aero.py  XML_SIA_<cycle>.xml index.html /tmp/copie.html
python3 -I outils/sia/maj_aero.py        XML_SIA_<cycle>.xml index.html index.html
python3 -I outils/sia/compare_aero.py    XML_SIA_<cycle>.xml index.html
```

1. **Comparer** : chaque champ affiché (nom, statut, altitude, situation,
   indicatif radio, jeu de pistes, longueur, revêtement, piste
   principale, nombre de pistes, fréquences et horaires) est confronté au
   SIA. Une piste à sens unique (« 32 ») est une piste : aucun filtre sur
   `\d{2}/\d{2}`.
2. **Éprouver le comparateur** : trois fausses erreurs (altitude, piste
   renumérotée, fréquence) dans une copie, il doit les trouver toutes.
3. **Appliquer** : seuls les enregistrements en écart sont réécrits,
   chacun par remplacement de son texte exact, vérifié unique.
4. **Recomparer** : il ne doit rester que la dérogation LFOX.

Règles que les outils tiennent d'eux-mêmes :

- **LFOX A/A 119.055** : le SIA publie 119.050, c'est une erreur AIRAC.
  Dérogation déclarée, hors compte, jamais « corrigée ».
- **Tours de piste** (`tdp`, saisis à la main) : jamais réécrits ;
  `maj_aero.py` s'arrête s'il en toucherait un.
- **Coordonnées, QFU des pistes existantes, résistances, gestionnaires,
  adresses** : hors comparaison.
- Une tour rattachée par le SIA à une **CTR** plutôt qu'à l'aérodrome
  (« TWR MERIGNAC Tour », « TWR BLAGNAC Tour ») est ramenée au terrain
  qui porte le même indicatif de lieu.
- PAR, SRE, UDF et D-ATIS ne sont pas portés par l'application.
- Terrains absents du SIA (LF02, LFXQ) : conservés, signalés.

Puis reporter le cycle : `__AIRAC_CYCLE`, `__AIRAC_DATE`, le commentaire
au-dessus de `const AERO=`, et `sw.js`.

# Fréquences en route — `FR_ENROUTE` (depuis v.730)

La recherche de fréquences (FIR, ACC, SIV, CTA, TMA, CTR, RMZ, TMZ) lit
`FR_ENROUTE`, une entrée par fréquence avec ses limites et son horaire.

```
python3 -I outils/sia/maj_enroute.py XML_SIA_<cycle>.xml index.html            # relevé
python3 -I outils/sia/maj_enroute.py XML_SIA_<cycle>.xml index.html --ecrire   # application
```

Chaque groupe (espace, service, indicatif) est comparé aux services que
le SIA rattache à cet espace. Une fréquence disparue avec une voisine à
10 kHz au plus est recanalisée sur place (limites gardées), une
fréquence disparue sans voisine est retirée, une fréquence apparue est
ajoutée. Un groupe que le SIA ne rattache à aucun espace est conservé et
signalé. Relancer sans `--ecrire` : il doit rester 0 écart.

## Conventions du SIA

Relevées sur le cycle 2026-10-01, à revérifier si la couverture chute :

- `#` sépare les lignes ;
- `\\` sépare le français de sa traduction anglaise — seule la version
  française est gardée. Quelques fiches gardent leur anglais parce que
  le SIA ne l'a pas marqué ainsi ; mieux vaut cela que de couper du
  français au jugé ;
- un même espace a souvent plusieurs volumes portant le même texte : il
  n'est gardé qu'une fois ;
- le nom d'un espace est reconstruit comme l'application le nomme :
  `TypeEspace` + `Nom`, suivi du `NomPartie` quand il n'est pas « . ».
  Au cycle 2026-10-01, 1602 des 1612 entrées de l'application tombaient
  juste de cette façon.

# Calage automatique des cartes VAC — `VAC_GEO` (depuis v.732)

L'application pose une planche VAC sur la carte d'un seul geste, d'après le
relevé du projet **Loxodrome** (<https://github.com/0intro/loxodrome>, licence
MIT, © 2026 David du Colombier). Ce relevé dit, pour chaque planche de l'Atlas
VAC du SIA, quelle page porte une carte, le rectangle de cette carte dans la
page et les six coefficients qui changent un point de la page en position. Il
est mesuré sur le carroyage imprimé de la planche elle-même, ou à défaut sur
sa piste.

**Le relevé vaut pour UN cycle.** L'application refuse de s'en servir hors de
ce cycle (28 jours à partir de sa date) : il faut donc le renouveler à chaque
mise à jour AIRAC, avec le reste.

1. Récupérer le dépôt Loxodrome à jour, à un commit dont
   `public/data/fr-vacgeo.meta.json` porte la date du nouveau cycle
   (`"effective"`). Loxodrome le publie en général le jour où le SIA met le
   cycle en ligne.
2. Essai, puis écriture :

   ```
   python3 -I outils/sia/maj_vacgeo.py <loxodrome>/public/data/fr-vacgeo.json index.html
   python3 -I outils/sia/maj_vacgeo.py <loxodrome>/public/data/fr-vacgeo.json index.html --ecrire
   ```

   Le script refuse si la date du relevé n'est pas celle de
   `window.__AIRAC_DATE` : mettez d'abord à jour les étiquettes de cycle.
   Il remplace le bloc compris entre `/* VAC_GEO:debut */` et
   `/* VAC_GEO:fin */`, licence MIT comprise. Ne pas retirer cette licence.
3. Seuls les aérodromes (section 2, code OACI) sont gardés ; les
   hélistations (section 3) ne sont pas dans LogNavAK.

Garde-fous dans l'application : une planche rangée avant la date du cycle
est rapatriée de nouveau ; le rectangle relevé doit tenir dans la page ; la
position de l'aérodrome tirée de notre base SIA doit tomber dans la carte.
