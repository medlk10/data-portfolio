# Analyse des ventes d'un distributeur en ligne

**Sur quoi repose le chiffre d'affaires, et quelle part est réellement fragile ?**

Un distributeur britannique de cadeaux et de décoration vend à des particuliers et à des
revendeurs. Ses dirigeants veulent savoir s'ils peuvent compter sur leur portefeuille actuel :
le chiffre d'affaires dépend-il d'un petit nombre de clients, ces clients restent-ils, et
faut-il craindre une fuite ?

L'analyse porte sur **douze mois de transactions réelles**, du 10 décembre 2010 au
9 décembre 2011 : 500 927 lignes de vente, 9,84 M£, 18 943 commandes et 4 261 clients identifiés.

**Deux bases, nommées partout.** Le document n'utilise que deux dénominateurs, et chaque
pourcentage dit duquel il s'agit :

- **part du CA total** : 9 839 595 £, toutes les lignes de vente, y compris celles qui n'ont
  pas d'identifiant client ;
- **part du CA des clients identifiés** : 8 428 926 £, soit 85,7 % du CA total, réalisés par
  4 261 clients sur 377 025 lignes. Les 1 410 670 £ restants (14,3 % du CA total) sont des
  ventes sans compte client : elles sont exclues des analyses par client et mesurées à part.

Le taux d'annulation, lui, se rapporte au **CA brut** de 10 672 211 £ : les ventes
(9 839 595 £) plus les annulations (832 616 £).

## En bref

- **43 clients sur 4 261 font 32 % du CA des clients identifiés.** Les 213 plus gros (5 %) en font la
  moitié. Le client médian dépense 657 £ dans l'année.
- **Le risque n'est pas la fuite des petits clients.** Les clients perdus représentent 18 % du
  portefeuille mais seulement 6 % du CA des clients identifiés. La fragilité vient de la dépendance à
  quelques comptes, pas du renouvellement.
- **Le catalogue, lui, est dispersé.** Il faut 100 références pour atteindre 32,8 % du CA total
  et aucun produit ne dépasse 2 % du CA total. La disparition d'une référence se
  remplace, celle d'un gros compte non.

## Les données

| | |
|---|---|
| Jeu de données | **Online Retail II** |
| Source | UCI Machine Learning Repository, [dataset 502](https://archive.ics.uci.edu/dataset/502/online+retail+ii) |
| Auteur | Daqing Chen, 2012. DOI : [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D) |
| Licence | **CC BY 4.0** (réutilisation libre, attribution obligatoire) |
| Volume | 1 067 371 lignes brutes, deux années de transactions, 8 colonnes |

Chaque ligne est un produit sur une facture : numéro de facture, code et description du
produit, quantité, date et heure, prix unitaire, identifiant client, pays de livraison.
Le fichier est une extraction brute de système de caisse, pas un tableau de bord.

**Période retenue.** Le fichier couvre deux ans, mais la première année est incomplète en
début de période et la seconde s'arrête le 9 décembre. L'analyse porte sur les douze mois du
**10 décembre 2010 au 9 décembre 2011** : une seule saison de Noël complète, des mois
comparables entre eux, et un dernier mois qui n'est pas artificiellement écrasé.

## La méthode

### 1. Nommer les problèmes avant de les traiter

Le fichier contient six défauts qu'il faut traiter séparément, et le choix de traitement
change les résultats. Tous sont comptés et justifiés dans le notebook.

| Problème | Lignes | Traitement |
|---|---|---|
| Annulations (facture commençant par C) | 8 922 | Isolées : servent à mesurer le taux d'annulation |
| Codes non-produits (frais de port, remises, ajustements) | 2 256 | Exclus du chiffre d'affaires marchandises |
| Quantités négatives hors annulation | 1 272 | Supprimées : ajustements de stock, avaries |
| Prix unitaire nul ou négatif | 1 063 | Supprimés : échantillons, erreurs de saisie |
| Client non identifié | 123 902 lignes | Exclues des analyses par client, 14,3 % du CA total quantifié à part |
| Doublons exacts | 12 133 | Supprimés |

Deux décisions méritent d'être soulignées.

Les **codes non-produits** (POST, DOT, M, AMAZONFEE) sont de vraies recettes, mais ce ne sont
pas des marchandises. Les garder fait passer les frais de port en tête du classement des
produits, ce qui n'a aucun sens économique.

Les lignes **sans identifiant client** représentent un quart des lignes et 14,3 % du CA total. Les supprimer reviendrait à effacer une part réelle de l'activité. Elles sont donc
retirées des analyses par client, et leur poids est mesuré séparément.

Au total, 2,6 % des lignes sont écartées. La base de travail contient 500 927 lignes de vente.

![Lignes écartées par motif](figures/06_qualite_donnees.png)

### 2. Décrire, puis expliquer

L'analyse avance en quatre temps : vue d'ensemble de l'activité, concentration du chiffre
d'affaires par client, segmentation **RFM** (récence, fréquence, montant), puis concentration
par produit. La segmentation RFM résume chaque client par trois chiffres et le classe dans un
segment par des règles explicites : un client qui a commandé au moins quatre fois et qui n'a
rien acheté depuis plus de 90 jours est un client installé qui s'éloigne, donc une priorité
commerciale.

## Les résultats

### Une activité très saisonnière

![Chiffre d'affaires mensuel](figures/01_ca_mensuel.png)

Septembre, octobre et novembre portent 36 % du CA total de l'année, avec un pic en
novembre à 1,45 M£, soit 14,8 % du CA total à lui seul. C'est un distributeur de cadeaux : la
période de Noël concentre les commandes de réassort. Une rupture de stock en octobre coûte donc
beaucoup plus cher qu'en février.

Le panier moyen est de 519 £, mais le panier médian n'est que de 303 £ : quelques très grosses
commandes tirent la moyenne. Une commande contient en médiane 16 lignes différentes, ce qui
confirme une clientèle de revendeurs plutôt que de particuliers.

### Le chiffre d'affaires tient à quelques dizaines de comptes

![Concentration du chiffre d'affaires par client](figures/02_concentration_clients.png)

| Tranche de clients | Nombre | Part du CA des clients identifiés |
|---|---|---|
| 1 % les plus gros | 43 | 32,1 % |
| 5 % | 213 | 50,3 % |
| 10 % | 426 | 61,2 % |
| 20 % | 852 | 74,4 % |

La courbe s'écarte fortement de la diagonale. Les parts ci-dessus rapportent le CA de ces
43 à 852 clients au CA des 4 261 clients identifiés (8 428 926 £) ; ramenées au CA total
de 9 839 595 £, les mêmes tranches valent 27,5 %, 43,1 %, 52,4 % et 63,8 %. La perte d'un seul très gros compte se verrait
immédiatement dans les résultats, alors qu'il faudrait des centaines de petits clients pour
compenser.

### Les champions portent l'activité, les perdus ne pèsent presque rien

![Segments de clients](figures/03_segments_rfm.png)

| Segment | Clients | Part des 4 261 clients identifiés | CA | Part du CA des clients identifiés | CA moyen |
|---|---|---|---|---|---|
| Champions | 955 | 22,4 % | 5 319 889 £ | 63,1 % | 5 571 £ |
| Nouveaux à développer | 1 563 | 36,7 % | 1 203 961 £ | 14,3 % | 770 £ |
| Fidèles | 367 | 8,6 % | 950 413 £ | 11,3 % | 2 590 £ |
| Perdus | 763 | 17,9 % | 470 841 £ | 5,6 % | 617 £ |
| Hibernants | 490 | 11,5 % | 279 745 £ | 3,3 % | 571 £ |
| À risque | 123 | 2,9 % | 204 077 £ | 2,4 % | 1 659 £ |

Les **champions** sont 22 % des clients identifiés et 63 % de leur chiffre d'affaires, avec
5 571 £ par client en moyenne. C'est la population à suivre individuellement.

Les clients **à risque** sont peu nombreux (123, soit 3 % du portefeuille) et ne pèsent que
2,4 % du CA des clients identifiés, mais leur panier moyen de 1 659 £ vaut deux fois et demie celui
du client médian (657 £) : ce sont d'anciens bons clients qui se sont arrêtés. Les rappeler coûte peu.

Les clients **perdus** sont 18 % des clients identifiés pour 6 % de leur CA. C'est
contre-intuitif et c'est une bonne nouvelle : le portefeuille ne saigne pas par les petits
clients. Relancer cette population coûterait cher pour peu de retour.

### Le catalogue est un atout, pas un risque

![Meilleures références](figures/04_top_produits.png)

3 866 références sont vendues dans l'année. Les dix meilleures font 9,5 % du CA total, les cent meilleures 32,8 %. Aucun produit ne
dépasse 2 % du CA total. Le contraste avec les clients est net : 5 % des clients identifiés
suffisent à faire la moitié de leur CA, alors qu'il faut 100 références pour faire un tiers du
CA total.

Une remarque sur le classement : la première référence, « Paper Craft, Little Birdie », vient
d'une **seule commande de 80 995 unités** passée le 9 décembre 2011, qui pèse 1,7 % du CA total à elle seule. Elle est conservée, c'est une vraie vente, mais un classement qui la
présenterait comme un best-seller régulier serait faux.

### Le premier achat ne dit presque rien de la valeur d'un client

![Fréquence de commande](figures/05_repetition_commandes.png)

Un client sur trois n'a commandé qu'une fois dans l'année, et ces clients ne font que 7,5 % du CA des
clients identifiés. À l'opposé, les 86 clients qui commandent plus de vingt fois représentent
2 % des clients identifiés et 30 % de leur CA. Tout se joue sur la transformation du
premier achat en commande régulière.

## Réponse à la question

Le chiffre d'affaires de ce distributeur tient à quelques dizaines de comptes. La priorité
n'est pas d'aller chercher de nouveaux clients mais de sécuriser et de développer les gros
comptes existants, en particulier les 123 clients installés qui ont arrêté de commander.

| Constat | Chiffre | Ce que ça implique |
|---|---|---|
| Concentration clients | 43 clients (1 %) font 32 % du CA des clients identifiés, 213 (5 %) en font 50 % | Un compte perdu se voit tout de suite dans les résultats |
| Poids des champions | 22 % des clients identifiés, 63 % de leur CA, 5 571 £ par client | Population à suivre individuellement |
| Clients à risque | 123 clients, 2,4 % du CA des clients identifiés, panier moyen 1 659 £ | Petits en volume, gros en valeur unitaire : à rappeler |
| Clients perdus | 18 % des clients identifiés, 6 % de leur CA | Le portefeuille ne saigne pas par les petits clients |
| Concentration produits | 100 références pour 32,8 % du CA total, aucun produit au-dessus de 2 % | Risque produit faible, le catalogue est un atout |
| Saisonnalité | 36 % du CA total de septembre à novembre, 43 % avec décembre | Le stock se joue au troisième trimestre |
| Annulations | 832 616 £, soit 7,8 % d'un CA brut de 10 672 211 £ | Un point de marge à travailler |

## Limites

**Pas de marge.** Le fichier ne contient que le chiffre d'affaires, pas le coût des
marchandises. Un client qui achète beaucoup à prix cassé peut rapporter moins qu'un client
moyen au prix plein. Toutes les conclusions portent sur le chiffre d'affaires, jamais sur la
rentabilité. C'est la limite la plus importante de cette analyse.

**14,3 % du CA total sans identifiant client.** Ces ventes sont exclues des analyses
par client. Si elles correspondent à quelques gros comptes non enregistrés, la concentration
réelle est encore plus forte que ce qui est mesuré.

**Un seul pays domine.** Le Royaume-Uni représente l'essentiel du chiffre d'affaires. Les
conclusions décrivent un distributeur britannique, pas un marché international.

**Une période, une saison.** Douze mois et une seule saison de Noël : impossible de dire si
novembre 2011 était exceptionnel ou normal.

**Des seuils choisis, pas testés.** Les bornes de la segmentation RFM (30, 90, 180 jours,
4 commandes) viennent de la distribution observée et du bon sens commercial. Elles sont
défendables, mais un autre découpage donnerait d'autres tailles de segments. Les conclusions
robustes sont celles qui ne dépendent pas du seuil : la concentration, elle, se lit sur la
courbe entière.

**Ce que ferait une analyse plus complète.** Les coûts d'abord, pour passer du chiffre
d'affaires à la marge, ce qui changerait la priorisation des comptes. Les motifs d'annulation
ensuite, pour comprendre les 7,8 % de CA brut annulé. Et trois ans d'historique pour
distinguer une vraie saisonnalité d'une année particulière, puis un modèle de probabilité de
réachat par client pour cibler les relances au lieu de les décider à la main.

## Reproduire l'analyse

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/download_data.py     # télécharge le fichier brut (150 Mo) et le convertit en CSV
python src/prepare_data.py      # applique le nettoyage, écrit data/clean/ventes_2011.csv.gz
jupyter lab analysis.ipynb      # ouvre le notebook
```

`src/download_data.py` vérifie l'empreinte SHA-256 de l'archive avant de l'utiliser : si l'UCI
publie une nouvelle version du fichier, le script s'arrête au lieu de produire une analyse sur
des données différentes sans le dire.

Le fichier brut n'est pas versionné (150 Mo). La base nettoyée l'est, dans
`data/clean/ventes_2011.csv.gz`.

## Contenu du dépôt

```
.
├── README.md
├── analysis.ipynb              analyse complète, exécutée, commentée en français
├── requirements.txt
├── data/
│   ├── raw/                    fichier brut, non versionné (téléchargé par le script)
│   └── clean/
│       └── ventes_2011.csv.gz  base nettoyée prête pour l'analyse
├── figures/                    les six graphiques du README
└── src/
    ├── download_data.py        téléchargement et conversion du fichier source
    ├── cleaning.py             règles de nettoyage, réutilisables
    └── prepare_data.py         produit la base nettoyée en ligne de commande
```

## Source et licence des données

Jeu de données **Online Retail II**, UCI Machine Learning Repository, dataset 502.
Auteur : Daqing Chen, 2012. DOI : 10.24432/C5CG6D.
Distribué sous licence [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/),
qui autorise la réutilisation, y compris commerciale, à condition de citer la source.
Le code de ce dépôt est proposé sous licence MIT.

## Outils

Python 3.10, pandas, NumPy, Matplotlib. Analyse et graphiques produits dans un notebook
Jupyter, sans outil de BI.
