# LogNavAK — projets en attente

Pistes gardées de côté, à reprendre plus tard. Ce fichier existe pour que
rien ne se perde entre deux sessions de travail.

---

## Projet SOFIA — NOTAM en français, et recherche par zone

**En attente.** Décidé le 25 août 2026. À évaluer plus tard.

### L'idée

Obtenir les NOTAM **en français** et permettre une **recherche par zone**
(et non plus seulement terrain par terrain), en passant par SOFIA-Briefing,
le service de briefing du SIA.

### Pourquoi c'est possible

Contrairement à ce que j'avais d'abord répondu, il existe bien une source de
NOTAM en français. L'OACI n'impose l'anglais que pour les NOTAM intéressant
la navigation internationale ; un État peut publier en langue nationale ceux
qui ne concernent que son espace. La France le fait largement — treuillage
planeur, parachutage, manifestations aériennes, travaux sur plateformes VFR.
**Le texte français est l'original, pas une traduction.** SOFIA les sert tels
qu'ils ont été émis ; autorouter, agrégateur international alimenté par la
distribution AFTN, retient la variante anglaise.

### Ce qui joue en notre faveur

Le relais `supabase/functions/cartes` **parle déjà à SOFIA** : c'est par lui
qu'il récupère les cartes TEMSI et WINTEM, via le point d'accès applicatif
public `POST /sofia` (`:operation=postTemsi` / `postWintem`), **sans
authentification** — voir `posteSofia()` et `viaSofia()`. Et SOFIA répond aux
requêtes serveur, contrairement aux images d'`aviation.meteo.fr` qui les
refusent (403, « Request forbidden by administrative rules »).

Passer les NOTAM par le même chemin serait donc dans la continuité de ce qui
fonctionne déjà.

### La question ouverte, qui décide de tout

La partie *cartes* de SOFIA est ouverte. La partie *briefing NOTAM* l'est
peut-être moins : elle est probablement derrière un compte SIA.

- si elle est ouverte → une opération de plus dans le relais ;
- si elle est fermée → il faut des identifiants SIA en secrets Supabase,
  comme `AUTOROUTER_ID` / `AUTOROUTER_MDP`.

### Premier pas quand on reprendra

Une **sonde** dans le relais : interroger SOFIA sur un terrain (LFPN) et
rapporter ce qui revient — du JSON de NOTAM, une page de connexion, ou un
refus. Une dizaine de lignes, aucun risque pour l'existant, et cela tranche.

Attention : cette vérification n'est **pas** faisable depuis une session
Claude Code — le proxy réseau bloque `sofia-briefing.aviation-civile.gouv.fr`
(403 sur le tunnel CONNECT). Seul le relais déployé peut l'atteindre.

### Bénéfice collatéral

SOFIA deviendrait une **seconde source** de NOTAM, indépendante d'autorouter
et de son plafond de 20 jetons actifs — celui qui a bloqué le service toute
la journée du 24 août.

### Deuxième volet : recherche par zone

Aujourd'hui les NOTAM sont demandés terrain par terrain (`itemas=[...]`,
40 codes au plus). Une recherche par zone — un rayon autour de la trace, ou
un rectangle — donnerait aussi les NOTAM d'espace qui ne sont rattachés à
aucun aérodrome. À évaluer selon ce que SOFIA accepte.

---

## Projet LOXODROME — six pistes à reprendre

**Retenu le 30 décembre 2026.** Les six pistes sont validées ; on les traite
une par une : calage des cartes VAC (v.732), puis lecteur de NOTAM (v.733, v.735), puis zones des SUP AIP (v.736).

**Ordre retenu le 31 décembre 2026 pour les trois pistes restantes**
(reportées à plus tard, même jour) :
1. piste 6, lecture des données SIA (obstacles, services des terrains) ;
2. piste 2, changement de cycle automatique ;
3. piste 5, contrôle croisé des données.

### La source

Loxodrome (<https://loxodrome.fr>) est une application de préparation et de
suivi de vol, publiée par David du Colombier sous **licence MIT** :
<https://github.com/0intro/loxodrome>. La licence permet de reprendre code et
données, à condition de garder la mention de copyright et le texte de la
licence avec la partie reprise. Le dépôt se lit sans compte (clone anonyme).
Leurs données dérivées du SIA restent sous Licence Ouverte (Etalab).

Loxodrome lit le fichier **AIXM 4.5** du SIA ; nous lisons le **XML-SIA**.
Les deux viennent du même cycle et se recoupent.

### Les six pistes

1. **Calage des cartes VAC** (`cmd/vacgeo`, données `public/data/fr-vacgeo.json`).
   Chaque planche VAC est calée d'après son propre carroyage imprimé, ou à
   défaut sa piste ou son aire hélicoptère : page, rectangle de la carte dans
   la page, six coefficients page → latitude/longitude. **Fait (v.732).**
   **v.737** : quand un terrain a plusieurs cartes (approche, atterrissage,
   roulage — 25 terrains ont les trois), une seule s'affiche. En mode Auto,
   c'est la plus détaillée qui couvre l'écran ; on peut aussi en forcer une,
   ou les afficher toutes comme avant.
2. **Changement de cycle automatique.** L'appli embarque le cycle suivant dès
   sa publication par le SIA (environ un mois à l'avance) et bascule seule à
   la date d'entrée en vigueur, en proposant de recharger si c'est en cours de
   session. Chez nous : dépôt manuel à chaque cycle.
   Chez Loxodrome, chaque relevé existe en deux versions : `fr-*.json` pour
   le cycle en vigueur et `fr-*.next.json` pour le suivant.
3. **Lecteur de NOTAM** (`src/notam`) : dessin des zones des NOTAM, lecture de
   leurs niveaux, et ce qu'ils ferment ou modifient sur un aérodrome.
   **Première partie faite (v.733)** : la forme écrite dans le texte (zones,
   positions, rayons, radiaux ARP) remplace le cercle de la ligne Q.
   **Deuxième partie faite (v.735)** : niveaux F)/G) tels qu'écrits (relais
   7.56), et ce qu'un NOTAM ferme ou change sur un terrain — aérodrome,
   pistes, distances déclarées, carburant, fréquences, services hors
   service — en pastilles, résumé par terrain, badge rouge sur la carte.
   **Pistes possibles ensuite** : appliquer ces changements aux fiches du
   terrain elles-mêmes (fréquences de la carte de vol, carburant), filtrer
   les zones par niveau de croisière.
4. **SUP AIP** (`cmd/supaip`) : zones des suppléments temporaires et horaires
   d'activation, extraits des PDF du SIA. **Fait (v.736)** : relevé SUP_GEO
   et lecteur d'horaires LOXO_SUP. Les zones près de la route, actives ou
   activables, sont dessinées dans la couche Notam/SupAIP ; celles que la
   route traverse sont signalées ; un chapitre « Zones SUP AIP » est ajouté
   au listing. **Ensuite possible** : confirmer les zones « activables par
   NOTAM » avec les NOTAM chargés ; tenir compte de l'altitude du vol
   (aujourd'hui, seul le plan compte) ; ajouter les zones au dossier
   imprimé.
5. **Contrôle croisé des données** (`cmd/aipdiff`). Correction du
   31/12/2026 : il ne compare pas deux cycles. Il confronte deux lectures
   indépendantes d'un même cycle, l'eAIP en pages web et l'export AIXM du
   SIA, et rend la liste des écarts. Chez nous, l'équivalent serait de
   confronter notre base, tirée du XML-SIA, au relevé AIXM publié par
   Loxodrome (`fr-airports.json`), pour trouver nos propres erreurs
   d'extraction. C'est le prolongement de `outils/sia/compare_aero.py`.
6. **Lecture des données SIA** (`cmd/fr`) : aérodromes, espaces, balises,
   obstacles, services des aérodromes (carburant, horaires, téléphones) —
   à recouper avec nos outils `outils/sia/`. Loxodrome publie ces relevés
   prêts à l'emploi (`public/data/fr-*.json`). Les obstacles et les
   services des terrains sont ce qui manque le plus à LogNavAK.

### Cartes aéronautiques de Loxodrome (relevé du 31/12/2026)

Loxodrome n'embarque aucune carte. Il les affiche en tuiles servies par son
propre serveur, `https://charts.loxodrome.fr/<couche>/tiles/{z}/{x}/{y}.webp`,
avec une archive PMTiles entière par couche (`/<couche>/archive`) pour le
hors-ligne. Ce serveur et l'outil qui fabrique les tuiles sont dans un dépôt
**privé** (« oaci »), hors de la licence MIT. Leurs relais filtrent
l'origine des appels ; le serveur de cartes le fait probablement aussi.

| Couche | Échelle | Couverture | Édition |
|---|---|---|---|
| fr1000 | 1/1 000 000 | France + Corse | 26/11/2026 |
| fr500 | 1/500 000 | France, Corse, outre-mer | 2026 |
| fr250 | 1/250 000 | Paris, Lyon, Marseille, Nice, Strasbourg, Toulouse | 26/11/2026 |
| frvv500 | 1/500 000 | Alpes vol à voile | 2026 |
| frheli100 | 1/100 000 | Itinéraires hélicoptères (Paris) | 2025 |
| frenr61 / frenr62 | 1/2 000 000 | Croisière espace inférieur / supérieur | 26/11/2026 |

Le contenu est du SIA, sous Licence Ouverte : réutilisation permise en
citant le SIA et l'édition.

Chez nous : 1/500 000 par l'IGN (SCAN-OACI, clé publique bridée, licence
non libre), 1/250 000 Paris seulement (fichier PMTiles du dépôt),
1/1 000 000 (fichier). Ce qui manque surtout : le 1/250 000 hors de Paris,
et un 1/500 000 sous Licence Ouverte qui ne dépende pas de l'IGN.
Deux voies : demander à l'auteur de Loxodrome l'accès à ses archives
PMTiles, ou fabriquer nous-mêmes les feuilles depuis les PDF du SIA, comme
pour Paris.

**Choix du 31/12/2026 : fabriquer nous-mêmes les feuilles depuis les
fichiers du SIA.** Reporté à plus tard.

Correction, même jour : le SIA ne publie pas ces cartes en PDF mais en
**`.mbtiles`**. Il suffit de les convertir en `.pmtiles`
(`pmtiles convert`), de les déposer sur Cloudflare R2 et de changer une
ligne de `cartes.json`. La procédure complète est dans
`docs/maj-cartes.html`.

**1/250 000 Paris : nouvelle édition du SIA en avril 2027.** À faire ce
jour-là, sans toucher à `index.html`, car l'adresse de `cartes.json`
(ligne `oaci250`) l'emporte sur le nom écrit dans le code :
1. `pmtiles convert` du `.mbtiles` du SIA vers
   `SIA_Paris_250k_2027-1.pmtiles` (nom daté, jamais réutilisé) ;
2. `pmtiles show` : type d'image png, jpeg ou webp, emprise, `clustered` ;
3. dépôt sur R2, puis contrôle des en-têtes `Content-Range` et
   `Access-Control-Allow-Origin` ;
4. remplacer l'adresse `oaci250` dans `cartes.json` ;
5. dans l'application, vérifier le nom du fichier dans le bouton
   information. Supprimer puis retélécharger la copie hors-ligne.

À surveiller : l'emprise est écrite en dur dans le code
(`SIA250_BOUNDS`, 47,96–49,81° N, 0,66–4,17° E). Si la nouvelle feuille
déborde, il faudra la corriger dans `index.html`. Profiter de ce
passage pour retirer du dépôt `SIA_Paris_250k_2026-1_FULL.pmtiles` et
`_light`, qui ne servent plus depuis le passage à R2.

**Autres régions au 1/250 000** (Lyon, Marseille, Nice, Strasbourg,
Toulouse) : même chemin, si le SIA publie aussi leurs `.mbtiles`. Il
faudra une emprise par feuille dans le code (aujourd'hui, une seule pour
Paris) et une adresse par feuille dans `cartes.json`.
