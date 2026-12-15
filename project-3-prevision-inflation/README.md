# Prévoir l'inflation marocaine : ce qu'un modèle simple peut et ne peut pas faire

**Peut-on annoncer l'inflation des douze prochains mois au Maroc mieux qu'en reconduisant le dernier
chiffre connu ?**

Ce projet prend l'indice des prix à la consommation marocain, mensuel, de janvier 2000 à juin 2025
(306 mois). Il compare quatre règles simples et trois modèles statistiques sur un backtest glissant de
soixante origines : à chaque date, on ne connaît que le passé, on prévoit un à douze mois, et on compare
à ce qui est réellement arrivé.

La réponse est nuancée, et c'est justement l'intérêt. À un mois, le meilleur modèle fait **0,47 point
d'erreur** contre 0,49 pour la règle la plus bête : le gain est nul en pratique. À douze mois, en
revanche, un modèle simple d'AR(1) fait **2,60 points contre 3,24**, soit 20 % de moins.
Et sur la période du choc de 2022, toutes les méthodes se trompent de plusieurs points.

## En bref

- **À un mois, aucun modèle ne vaut mieux que « la même chose qu'aujourd'hui ».** Holt-Winters fait
  0,47 point d'erreur absolue moyenne, le naïf 0,49. Un écart de 0,02 point ne justifie pas
  la complexité.
- **À douze mois, la persistance devient une mauvaise stratégie** : l'AR(1), qui ramène l'inflation vers
  sa moyenne, fait 2,60 points contre 3,24 (20 % de mieux). C'est le seul horizon
  où un modèle gagne nettement.
- **Hors du choc de 2022-2023, les erreurs baissent partout** : 0,33 point à un mois au lieu
  de 0,47, et 1,47 points à douze mois au lieu de 2,99. Le modèle n'est pas mauvais, il est
  aveugle aux ruptures.
- **Le « saisonnier naïf » échoue partout** (3,18 points à tous les horizons) :
  l'inflation est persistante, pas saisonnière. C'est le genre de vérification qui évite de raconter
  n'importe quoi sur les « cycles » des prix.

## Les données

| | |
|---|---|
| Série | Indice des prix à la consommation, tous articles, Maroc, mensuel |
| Source | FMI, *International Financial Statistics*, série `M.MA.PCPI_IX`, servie par DBnomics |
| Accès | `https://api.db.nomics.world/v22/series/IMF/IFS/M.MA.PCPI_IX?observations=1` |
| Couverture brute | janvier 1957 à juin 2025, 822 mois |
| Fenêtre retenue | **janvier 2000 à juin 2025, 306 mois**, sans aucun mois manquant |
| Licence | données publiques du FMI, réutilisation avec attribution |

**Pourquoi cette fenêtre.** La série commence en 1957, mais l'inflation marocaine des années 1980 et du
début des années 1990 tourne autour de 5 à 8 % par an, dans un autre régime économique. Un modèle
entraîné là-dessus apprendrait un passé qui ne ressemble plus au présent. Depuis 2000, l'inflation vit
entre -1,57 % et 10,08 %, avec une médiane à 1,63 %.

**Pourquoi l'indice des prix.** C'est la série que tout le monde utilise au Maroc : indexation des loyers,
négociations salariales, contrats. Prévoir son évolution est un problème réel, pas un exercice.

![Inflation marocaine, 2000-2025](figures/01_serie.png)

## La méthode

### 1. Prévoir l'inflation, pas l'indice

L'indice monte avec le temps et porte une saisonnalité marquée : une erreur de 2 points sur l'indice ne
veut rien dire pour un lecteur. La cible est donc **l'inflation sur douze mois**, en pourcentage, celle
qui est publiée et commentée.

### 2. Quatre règles simples d'abord

Sans elles, impossible de savoir si un modèle apporte quelque chose. Le naïf reconduit la dernière
valeur connue. Le saisonnier naïf reprend le même mois de l'année précédente. La moyenne des douze
derniers mois lisse. La tendance linéaire prolonge les vingt-quatre derniers mois.

### 3. Trois modèles ensuite

**Holt-Winters** sur le logarithme de l'indice, avec tendance amortie et saisonnalité additive :
la méthode classique pour une série courte avec saisonnalité. **SARIMA** sur le même logarithme, avec
un ordre (1,1,1)(1,1,1,12) choisi par AIC sur la première fenêtre d'entraînement seulement, puis
réestimé à chaque origine. **AR(1)** sur l'inflation elle-même, qui suppose un retour progressif vers
la moyenne.

### 4. Un backtest glissant, sans information future

Soixante origines, de juillet 2020 à juin 2024. À chaque origine, le modèle ne voit que les données
jusqu'à ce mois, prévoit douze mois, et on compare aux chiffres publiés ensuite. Les paramètres sont
réestimés à chaque origine, sinon le modèle travaillerait avec des informations qu'il n'aurait pas eues.

### 5. Deux métriques, et pas de MAPE

L'erreur absolue moyenne (MAE) et l'erreur quadratique moyenne (RMSE), en points d'inflation. Le MAPE
est écarté volontairement : l'inflation passe par zéro et même par des valeurs négatives
(-1,57 % en 2015), donc un pourcentage d'erreur relative exploserait sans rien dire.

### 6. Pas d'apprentissage automatique, et c'est un choix

Une seule série, 306 points mensuels, aucune variable explicative. Un LSTM ou un gradient boosting sur
cette base apprend du bruit et ne se reproduit pas d'une exécution à l'autre. Le bon réflexe sur une
série courte, c'est de commencer par les modèles qui ont une structure explicite.

## Les résultats

![Erreur par horizon](figures/02_erreur_par_horizon.png)

| Méthode | **1 mois** | **3 mois** | **6 mois** | **12 mois** |
|---|---|---|---|---|
| Naïf (dernière valeur) | 0,49 | 1,12 | 1,76 | 3,24 |
| Saisonnier naïf | 3,18 | 3,20 | 3,20 | 3,24 |
| Moyenne des 12 derniers mois | 1,78 | 2,31 | 3,05 | 4,60 |
| Tendance linéaire (24 mois) | 1,19 | 1,64 | 2,35 | 4,04 |
| Holt-Winters | 0,47 | 0,99 | 1,64 | 2,99 |
| SARIMA sur l'indice | 0,50 | 1,07 | 1,65 | 3,06 |
| AR(1) sur l'inflation | 0,68 | 1,36 | 1,90 | 2,60 |

Trois choses se lisent dans ce tableau.

La première : **le naïf est une référence redoutable à court terme**. À un mois, aucune méthode ne fait
beaucoup mieux que de reconduire le dernier chiffre.

La deuxième : **les modèles se détachent à mesure que l'horizon s'allonge**. À douze mois, l'AR(1) gagne
20 % sur le naïf, et Holt-Winters reste devant le naïf. La persistance, elle, devient une
mauvaise idée.

La troisième : **le saisonnier naïf ne marche pas du tout**. Il plafonne à 3,24 points
à tous les horizons, parce que l'inflation ne se répète pas d'une année sur l'autre comme une
température. La saisonnalité existe dans les prix mensuels (voir plus bas), mais elle ne domine pas la
tendance.

### Ce qui se passe pendant un choc

![Trois moments différents](figures/03_exemples.png)

Les trois graphiques montrent la même chose à trois dates. En décembre 2021, tout le monde annonce une
inflation autour de 2 % ; elle monte à 10 % en février 2023. En décembre 2022, les modèles prolongent
la baisse alors que les prix restent hauts. En décembre 2023, ils annoncent une remontée qui n'arrive pas.

Aucune de ces erreurs n'est un défaut d'algorithme : c'est une rupture de régime, et un modèle qui
n'utilise que le passé de la série ne peut pas la voir venir. Le dire clairement vaut mieux que
d'afficher une précision flatteuse.

### La preuve par le retrait du choc

| Méthode | **1 mois** | **3 mois** | **6 mois** | **12 mois** |
|---|---|---|---|---|
| Naïf (dernière valeur) | 0,37 | 0,69 | 0,86 | 1,83 |
| Saisonnier naïf | 0,80 | 0,91 | 1,02 | 1,83 |
| Moyenne des 12 derniers mois | 0,53 | 0,74 | 1,00 | 2,12 |
| Tendance linéaire (24 mois) | 0,70 | 0,75 | 0,98 | 2,08 |
| Holt-Winters | 0,33 | 0,57 | 0,64 | 1,47 |
| SARIMA sur l'indice | 0,43 | 0,76 | 0,69 | 1,69 |
| AR(1) sur l'inflation | 0,56 | 0,84 | 0,67 | 1,25 |

En retirant les origines de juin 2021 à décembre 2023, les erreurs tombent : 0,33 point
à un mois, 0,64 points à six mois. Le classement change aussi : Holt-Winters
redevient le meilleur jusqu'à six mois, l'AR(1) garde l'avantage à douze. Un modèle d'inflation n'est
donc pas « bon » ou « mauvais » dans l'absolu : il est bon dans un régime stable.

### Les résidus sont propres

![Autocorrélation des résidus](figures/04_residus.png)

L'autocorrélation des résidus du SARIMA reste dans les bandes de confiance au-delà du premier décalage :
le modèle a absorbé l'essentiel de la structure de la série. Ce n'est pas une preuve de qualité des
prévisions, seulement la preuve que le modèle est bien spécifié pour cette série.

### La saisonnalité des prix existe, mais elle est petite

![Saisonnalité](figures/05_saisonnalite.png)

En moyenne sur 2000-2025, les prix montent de 0,6 % en août et en septembre, et reculent légèrement en
juin, juillet, novembre et décembre. Cette saisonnalité explique pourquoi Holt-Winters, qui la modélise,
bat le naïf ; elle explique aussi pourquoi le saisonnier naïf échoue, car il la suppose constante d'une
année sur l'autre alors qu'elle se combine à une tendance.

## Réponse à la question

**Oui, mais seulement dans certaines conditions.** À un mois, la réponse est non : le gain d'un modèle
sur la reconduction du dernier chiffre est négligeable. À douze mois, la réponse est oui, avec un gain
d'environ 20 % d'erreur en moins, à condition d'accepter une erreur de l'ordre de 2,60 points.

**Et non pendant une rupture.** Sur 2022, aucune méthode ne tient : l'inflation est passée de 2 à 10 %
en quatorze mois, ce qui ne se déduit pas des prix des mois précédents. La conclusion utile pour un
employeur n'est pas « mon modèle atteint 0,5 point d'erreur », c'est « je sais quand mon modèle ne sert
plus à rien, et voici comment je le mesure ».

## Limites

- **La série s'arrête en juin 2025**, à cause du délai de compilation du FMI, alors que le HCP publie
  chaque mois. Un outil en production serait branché sur la publication du HCP, pas sur IFS.
- **Aucune variable explicative.** Prix alimentaires, carburants, taux de change, salaires : rien de tout
  cela n'entre dans le modèle, qui ne peut donc pas anticiper un choc, seulement le suivre.
- **Les soixante origines se chevauchent** (elles se suivent d'un mois), donc les erreurs sont corrélées
  et les écarts entre méthodes ne sont pas testés statistiquement. Les classements à 0,05 point près ne
  veulent rien dire.
- **Un seul pays, une seule série.** Rien ne garantit que le classement des méthodes tienne ailleurs.
- **Le choix de commencer en 2000 est un jugement**, pas une évidence : commencer en 1990 changerait les
  chiffres et probablement le classement.
- **Pas d'intervalle de prévision.** La prochaine étape serait d'en produire par bootstrap des résidus,
  parce qu'une prévision ponctuelle sans incertitude est trompeuse.
- **Prévoir n'est pas expliquer.** Ce travail mesure la qualité d'une prévision, il ne dit pas pourquoi
  les prix montent.

## Reproduire l'analyse

```bash
pip install -r requirements.txt
python src/telecharger_donnees.py   # télécharge la série depuis DBnomics (data/raw, non versionné)
python src/preparer_donnees.py      # produit data/clean/ipc_mensuel.csv
python src/modeliser.py             # backtest, resultats/*.csv et figures/*.png (environ 40 s)
```

Tous les chiffres du README sortent de ces trois scripts. Aucun nombre n'est saisi à la main.

## Contenu du dépôt

```
project-3-prevision-inflation/
├── src/
│   ├── telecharger_donnees.py  téléchargement de la série FMI via DBnomics
│   ├── preparer_donnees.py     mise au propre, fenêtre d'analyse, inflation sur douze mois
│   └── modeliser.py            sept méthodes, backtest glissant, métriques, figures
├── data/
│   ├── clean/ipc_mensuel.csv   table mensuelle nettoyée
│   └── raw/                    réponse brute de l'API (non versionné)
├── resultats/
│   ├── erreurs.csv             MAE et RMSE par méthode et par horizon
│   ├── erreurs_hors_choc.csv   les mêmes, sans les origines de 2021-2023
│   └── previsions_exemples.csv trois origines détaillées
└── figures/                    les cinq figures du README
```

## Source et licence des données

Les données sont publiées par le Fonds monétaire international (*International Financial Statistics*) et
rediffusées par DBnomics. Réutilisation libre avec attribution. Le code de ce projet est sous licence MIT
(voir `LICENSE`).

## Outils

Python 3.10, pandas, numpy, statsmodels (Holt-Winters, SARIMA, ACF), matplotlib.
