# Le climat du Maroc se réchauffe-t-il partout au même rythme ?

**Huit stations météorologiques, quarante-trois ans de mesures quotidiennes, et une question simple :
le réchauffement est-il le même à Tanger, à Midelt et à Ouarzazate ?**

Ce projet analyse les relevés quotidiens de huit stations marocaines entre 1982 et 2024 : température
moyenne, maxima quotidiens, et jours de chaleur extrême. Il produit un tableau de bord interactif qui
recalcule les tendances dans le navigateur pour la période et la station choisies.

Le résultat tient en deux phrases. Le pays se réchauffe de **+0,46 °C par décennie** en moyenne,
mais l'écart entre stations va de +0,12 °C par décennie à
+0,77 °C par décennie. Et les jours de chaleur extrême augmentent plus vite que la moyenne.

## En bref

- **+0,46 °C par décennie** sur la moyenne des huit stations entre 1982 et 2024
  (intervalle de confiance à 95 % : +0,35 à +0,56 ; p < 0,0001).
- **Les trois années les plus chaudes sont les trois dernières** : 2024 (+1,75 °C d'écart à la référence),
  2023 (+1,65), 2022 (+1,60). La décennie 2015-2024 est
  **1,4 °C au-dessus** de 1982-1991.
- **La chaleur extrême augmente deux fois plus vite que la moyenne** : 4,2 % des jours dépassaient
  le seuil extrême de chaque station au début de la période, contre 8,7 % sur la dernière décennie.
  À Ouarzazate, la part passe de 2 % à 12 %.
- **L'écart entre stations n'est pas une carte du climat.** Rabat-Salé se réchauffe de +0,12 °C par décennie,
  Casablanca-Anfa de +0,61, à soixante kilomètres de distance. Un tel contraste sur une si courte distance
  relève plus probablement de l'historique des instruments et du site que d'un climat différent.
- **Le printemps se réchauffe plus vite que l'hiver** dans les huit stations
  (+0,56 contre +0,35 °C par décennie en moyenne).

## Le tableau de bord

Le dossier contient un tableau de bord statique (`index.html`) : carte des huit stations, séries annuelles,
jours de chaleur extrême, tendances saisonnières et tableau récapitulatif. Il ne dépend d'aucun serveur :
les données sont dans `donnees.json`, et la pente de Sen comme le test de Mann-Kendall sont recalculés
en JavaScript quand on déplace la période.

Il est publié par GitHub Pages depuis ce dépôt, à l'adresse
`https://<utilisateur>.github.io/data-portfolio/project-2-climat-maroc/` (même compte que le dépôt,
le lien suit donc un changement de nom d'utilisateur). Pour le lancer en local :

```bash
python3 -m http.server 8000
# puis ouvrir http://localhost:8000/
```

## Les données

| | |
|---|---|
| Jeu de données | **GHCN-Daily** (Global Historical Climatology Network, quotidien), version 3 |
| Fournisseur | NOAA National Centers for Environmental Information (NCEI) |
| Accès | `https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/<station>.dly` |
| Licence | **Domaine public** (production du gouvernement des États-Unis) |
| Citation | Menne, M.J. et al. (2012), *Global Historical Climatology Network - Daily*, NOAA NCEI, [doi:10.7289/V5D21VHZ](https://doi.org/10.7289/V5D21VHZ) |
| Volume utilisé | 8 stations, 552197 valeurs quotidiennes valides |

Le fichier GHCN-Daily est une archive de mesures, pas un tableau de bord : une ligne par station, par mois
et par élément, avec des jours manquants et des codes de contrôle qualité. Le Maroc compte vingt stations
dans l'inventaire GHCN ; huit ont été retenues (règle ci-dessous).

| Ville | Station | Identifiant GHCN | Latitude / longitude | Altitude | Zone | Années retenues |
|---|---|---|---|---|---|---|
| Tanger | Tanger - ville | `MOE00147752` | 35,78 / 5,82 | 86 m | Littoral nord | 43 |
| Tetouan | Tetouan - Saniat Rmel | `MOM00060318` | 35,59 / 5,32 | 3 m | Littoral nord | 41 |
| Oujda | Oujda - Angad | `MOE00147755` | 34,78 / 1,93 | 468 m | Interieur nord-est | 42 |
| Rabat | Rabat - Sale | `MOM00060135` | 34,05 / 6,75 | 84 m | Littoral atlantique | 41 |
| Casablanca | Casablanca - Anfa | `MOM00060155` | 33,56 / 7,66 | 62 m | Littoral atlantique | 41 |
| Midelt | Midelt | `MO000060195` | 32,68 / 4,73 | 1508 m | Moyen Atlas | 36 |
| Marrakech | Marrakech - Menara | `MOM00060230` | 31,61 / 8,04 | 468 m | Interieur | 43 |
| Ouarzazate | Ouarzazate | `MO000060265` | 30,93 / 6,90 | 1139 m | Sud presaharien | 43 |

## La méthode

### 1. Choisir les stations et la période avant de calculer

Vingt stations marocaines figurent dans GHCN-Daily. Trois règles ont décidé des huit retenues :

- **au moins 36 années complètes** entre 1982 et 2024 (330 jours valides de température moyenne par an) ;
- **une seule station par ville**, la plus complète, pour ne pas donner deux fois le même poids à Casablanca ;
- **une station par grande zone climatique** : littoral méditerranéen, littoral atlantique, intérieur,
  montagne, sud présaharien.

La période commence en **1982**, première année où les huit stations atteignent toutes 330 jours valides.
Elle s'arrête en **2024**, dernière année complète pour les huit séries (les fichiers de la plupart des
stations s'arrêtent à l'été 2025).

### 2. Nommer les défauts des données

| Problème | Volume | Traitement |
|---|---|---|
| Jours manquants (valeur -9999) | 14000 pour la température moyenne | Exclus ; une année est retenue avec au moins 330 jours valides |
| Valeurs signalées par le contrôle qualité du fournisseur | 299 | Rejetées |
| Maxima quotidiens plus rares que la moyenne | 42657 jours manquants | Les extrêmes se mesurent en part de jours disponibles, avec au moins 250 jours par an |
| Précipitations très lacunaires | 43594 jours manquants | Hors périmètre : aucune tendance défendable |
| Stations déplacées ou instruments changés | Non documenté dans le fichier | Signalé comme limite, non corrigé |

Deux décisions méritent d'être explicitées.

Les **maxima quotidiens sont plus incomplets que les moyennes** (143 577 valeurs contre 163 072). Compter
les jours de chaleur donnerait donc des totaux faussés par les lacunes : le projet mesure une **part des
jours disponibles**, pas un nombre de jours.

Les **précipitations** ont été écartées. Entre 12 et 27 années complètes seulement selon la station :
une tendance calculée là-dessus serait une opinion déguisée en résultat.

### 3. Mesurer une tendance sans supposer une droite parfaite

La tendance est la **pente de Sen** : la médiane de toutes les pentes deux à deux entre les années.
Elle ne suppose pas de résidus normaux et résiste aux années aberrantes. L'incertitude vient d'un
intervalle de confiance à 95 %, et l'existence de la tendance d'un **test de Mann-Kendall** (seuil 0,05).
Une station dont la p-value dépasse 0,05 est signalée comme non significative, pas comme « sans réchauffement ».

Les comparaisons entre villes se font en **anomalies** : chaque station est ramenée à sa propre moyenne
1982-2011 avant d'être moyennée. Sans cela, on comparerait les 20,3 °C de Marrakech aux 15,4 °C de Midelt.

### 4. Définir la chaleur extrême station par station

Un jour à 35 °C n'a pas le même sens à Tanger et à Ouarzazate. Le seuil retenu est le **95e percentile des
maxima quotidiens de 1982-2011 de chaque station** : 30,3 °C à Rabat-Salé, 40,3 °C à Marrakech. La part de
jours au-dessus de ce seuil vaut 5 % par construction sur la période de référence ; tout ce qui dépasse
ensuite est un signal.

## Les résultats

### Le pays se réchauffe de près d'un demi-degré par décennie

![Écart annuel de température](figures/01_anomalie_nationale.png)

Sur les huit stations moyennées, l'écart à la référence 1982-2011 passe d'environ −0,3 °C sur la
première décennie à +1,1 °C sur 2015-2024. La progression n'est pas régulière : les années 1990
sont souvent sous la référence, les années 2000 basculent, et les cinq dernières années sont toutes
au-dessus de +0,9 °C.

### Mais le rythme varie du simple au sextuple selon la station

![Tendances par station](figures/02_tendances_stations.png)

| Station | Site | Altitude | Tendance (°C/décennie) | IC 95 % | p-value | Seuil extrême | Jours extrêmes 1982-1994 → 2015-2024 |
|---|---|---|---|---|---|---|---|
| Midelt | Midelt | 1508 | 0,77 | [+0,58 ; +0,93] | 0.0 | 34,9 °C | 3 % → 11 % |
| Casablanca | Casablanca - Anfa | 62 | 0,61 | [+0,47 ; +0,77] | 0.0 | 27,7 °C | 4 % → 9 % |
| Oujda | Oujda - Angad | 468 | 0,56 | [+0,41 ; +0,68] | 0.0 | 36,6 °C | 5 % → 9 % |
| Marrakech | Marrakech - Menara | 468 | 0,47 | [+0,33 ; +0,60] | 0.0 | 40,3 °C | 6 % → 8 % |
| Ouarzazate | Ouarzazate | 1139 | 0,47 | [+0,37 ; +0,59] | 0.0 | 39,0 °C | 2 % → 12 % |
| Tanger | Tanger - ville | 86 | 0,35 | [+0,24 ; +0,47] | 0.0 | 32,9 °C | 5 % → 7 % |
| Tetouan | Tetouan - Saniat Rmel | 3 | 0,28 | [+0,15 ; +0,41] | 1e-05 | 31,7 °C | 4 % → 7 % |
| Rabat | Rabat - Sale | 84 | 0,12 | [−0,01 ; +0,21] | 0.06376 | 29,8 °C | 5 % → 8 % |

Midelt (+0,77 °C/décennie, 1 508 m) et Casablanca-Anfa (+0,61) arrivent en tête ; Rabat-Salé (+0,12,
non significatif) ferme la marche. Entre les deux, un fait méthodologique : deux stations distantes de
soixante kilomètres ne peuvent pas connaître des climats si différents. L'écart mesure aussi la qualité
des séries, ce qui interdit de lire ce classement comme une carte du réchauffement marocain.

### La chaleur extrême progresse plus vite que la moyenne

![Jours de chaleur extrême](figures/03_jours_chauds.png)

La moyenne nationale passe de 4,2 % à 8,7 % des jours. Le mouvement est
net à Ouarzazate (2 % → 12 %) et à Midelt (3 % → 11 %), plus discret à Tanger (5 % → 7 %). Autrement dit :
la température moyenne bouge d'un demi-degré par décennie, mais la queue de la distribution se déplace
beaucoup plus vite. C'est cette queue qui produit les nuits blanches, les coupures et les urgences
hospitalières, pas la moyenne annuelle.

### Le printemps se réchauffe plus vite que l'hiver

![Tendances par saison](figures/04_saisons.png)

Dans les huit stations, la pente de printemps dépasse celle d'hiver, et l'été arrive juste derrière.
Sur un pays dont l'agriculture dépend des pluies de printemps et de la fonte des neiges du Moyen Atlas,
le déplacement de cette saison est l'information la plus utile du lot.

### Ce que la qualité des données impose de dire

![Couverture des données](figures/05_couverture.png)

Sept stations ont plus de 40 années complètes sur 43. Midelt en a 36 : la station est muette de 2003 à 2012,
et ses chiffres portent sur les années restantes. Les trous ne sont pas répartis au hasard, ce qui
justifie de calculer les tendances sur les années disponibles plutôt que de combler les lacunes par
interpolation.

### Le cycle annuel s'est décalé, pas seulement réchauffé

![Cycle annuel](figures/06_cycle_annuel.png)

L'écart entre 1982-2011 et 2015-2024 est le plus faible en janvier (+0,8 °C) et en mars (+0,4 °C),
et le plus fort en mai (+1,8 °C), puis en juillet et en octobre. Le réchauffement ne se répartit donc pas
uniformément dans l'année : la fin du printemps et l'été se décalent le plus, ce qui rejoint la hausse
des jours extrêmes.

## Réponse à la question

Non, le réchauffement n'est pas uniforme. Il est robuste et significatif dans sept stations sur huit,
avec une moyenne nationale de +0,46 °C par décennie. Mais l'écart entre stations est trop grand
pour être lu comme une géographie du climat : il mélange un signal physique réel (l'intérieur et la
montagne se réchauffent plus vite que le littoral atlantique) et des artefacts de mesure.

Ce que les données disent sans ambiguïté, c'est la **forme** du changement : les extrêmes progressent plus
vite que la moyenne, et le printemps et l'été plus vite que l'hiver.

## Limites

- **Huit stations ne couvrent pas le Maroc.** Le sud saharien, l'est désertique et le Rif central sont absents.
  La moyenne « nationale » est une moyenne de huit points, pas une moyenne du territoire.
- **Les séries ne sont pas homogènes.** GHCN-Daily ne fournit pas l'historique des déménagements de station,
  des changements de capteur ni de l'occupation du sol. L'écart Rabat-Salé / Casablanca-Anfa en est le
  symptôme le plus visible.
- **Les jours extrêmes sont des proportions.** Avec 250 à 330 jours de maxima par an, un jour manquant
  déplace la part de 0,3 à 0,4 point. Les tendances de cette grandeur sont donc plus fragiles que celles
  des moyennes, même si elles restent significatives.
- **Le seuil extrême dépend de la référence.** Choisir 1982-2011 plutôt que 1991-2020 déplace le seuil de
  quelques dixièmes de degré et change les valeurs absolues, pas l'ordre des stations.
- **Aucune attribution.** Le projet mesure une évolution ; il ne démontre pas sa cause.
- **Pas de précipitations.** Les lacunes des relevés quotidiens interdisent une tendance honnête.

## Reproduire l'analyse

```bash
pip install -r requirements.txt
python src/telecharger_donnees.py   # télécharge les 8 fichiers .dly (data/raw, non versionné)
python src/preparer_donnees.py      # produit data/clean/quotidien.csv.gz
python src/analyser.py              # produit donnees.json, resultats/ et figures/
python3 -m http.server 8000         # sert le tableau de bord
```

Tout est reproductible : les fichiers bruts viennent de NCEI, les scripts ne contiennent aucun chiffre
codé en dur.

## Contenu du dépôt

```
project-2-climat-maroc/
├── index.html                 tableau de bord (page publiée)
├── style.css
├── app.js                     affichage, pente de Sen et Mann-Kendall en JavaScript
├── donnees.json               séries annuelles utilisées par la page
├── src/
│   ├── telecharger_donnees.py téléchargement GHCN-Daily
│   ├── preparer_donnees.py    lecture du format .dly et nettoyage
│   └── analyser.py            tendances, extrêmes, saisons, figures
├── data/
│   ├── clean/stations.csv     métadonnées des 8 stations
│   ├── clean/quotidien.csv.gz table quotidienne nettoyée
│   └── clean/rapport_nettoyage.csv
├── resultats/tendances.csv    tableau des tendances
└── figures/                   les six figures du README
```

## Source et licence des données

Les données GHCN-Daily sont produites par le gouvernement des États-Unis et relèvent du **domaine public** :
réutilisation libre, y compris commerciale, sans attribution obligatoire (la citation ci-dessus reste
recommandée). Le code de ce projet est sous licence MIT (voir `LICENSE`).

## Outils

Python 3.10, pandas, numpy, scipy (pente de Sen, Mann-Kendall), matplotlib pour les figures.
Le tableau de bord utilise Leaflet et Chart.js, sans étape de compilation.
