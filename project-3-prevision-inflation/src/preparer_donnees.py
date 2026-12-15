"""
Met la série brute au propre : une ligne par mois, avec l'indice, la variation
mensuelle et la variation sur douze mois (l'inflation publiée).

Décisions prises ici, et pourquoi :

1. Fenêtre d'analyse 2000-01 -> 2025-06. La série du FMI commence en 1957, mais
   l'inflation marocaine des années 1980-1990 (5 à 8 % par an, avec des pointes)
   relève d'un autre régime économique : garder ces années ferait apprendre au
   modèle un passé qui ne ressemble plus au présent. La fenêtre retenue est aussi
   celle où la série est la plus fine (aucun mois manquant).

2. L'inflation est calculée sur l'indice complet avant découpage : la variation
   sur douze mois de janvier 2000 a besoin de janvier 1999, qui existe.

3. Aucun mois manquant dans la fenêtre : rien à interpoler. Le script le vérifie
   et s'arrête si ce n'est plus vrai (le fournisseur peut changer).

Sortie : data/clean/ipc_mensuel.csv

Usage : python src/preparer_donnees.py
"""

from __future__ import annotations

import json
import os

import pandas as pd

BRUT = os.path.join("data", "raw", "ipc_maroc_dbnomics.json")
SORTIE = os.path.join("data", "clean", "ipc_mensuel.csv")
DEBUT = "2000-01"
FIN = "2025-06"


def main() -> None:
    with open(BRUT, encoding="utf-8") as fichier:
        document = json.load(fichier)
    serie = document["series"]["docs"][0]

    table = pd.DataFrame({
        "date": pd.to_datetime(serie["period"], format="%Y-%m"),
        "indice": pd.to_numeric(pd.Series(serie["value"]), errors="coerce"),
    }).set_index("date").sort_index()

    if table["indice"].isna().any():
        raise SystemExit("Valeurs manquantes dans la série brute : vérifier la source.")

    table["variation_mensuelle"] = table["indice"].pct_change() * 100
    table["inflation_annuelle"] = table["indice"].pct_change(12) * 100
    table = table.loc[DEBUT:FIN]

    if table["inflation_annuelle"].isna().any():
        raise SystemExit("Inflation annuelle incomplète sur la fenêtre retenue.")

    table.to_csv(SORTIE, date_format="%Y-%m")
    print(f"Fenêtre : {table.index[0]:%Y-%m} -> {table.index[-1]:%Y-%m} ({len(table)} mois)")
    print(f"Inflation annuelle : min {table['inflation_annuelle'].min():.2f} %, "
          f"médiane {table['inflation_annuelle'].median():.2f} %, "
          f"max {table['inflation_annuelle'].max():.2f} %")
    print(f"Écrit : {SORTIE}")


if __name__ == "__main__":
    main()
