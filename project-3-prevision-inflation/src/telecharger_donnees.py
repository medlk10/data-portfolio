"""
Télécharge l'indice des prix à la consommation marocain (mensuel) depuis DBnomics.

Série : IMF / International Financial Statistics (IFS) / M.MA.PCPI_IX
        « Monthly – Morocco – Prices, Consumer Price Index, All items, Index »

DBnomics est un service public qui republie les séries du FMI en JSON, sans clé d'accès :
    https://api.db.nomics.world/v22/series/IMF/IFS/M.MA.PCPI_IX?observations=1

Le fichier brut est écrit dans data/raw/ (non versionné, voir .gitignore).

Usage : python src/telecharger_donnees.py
"""

from __future__ import annotations

import json
import os
import urllib.request

SERIE = "IMF/IFS/M.MA.PCPI_IX"
URL = f"https://api.db.nomics.world/v22/series/{SERIE}?observations=1"
SORTIE = os.path.join("data", "raw", "ipc_maroc_dbnomics.json")


def main() -> None:
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    with urllib.request.urlopen(URL, timeout=120) as reponse:
        contenu = reponse.read()
    with open(SORTIE, "wb") as fichier:
        fichier.write(contenu)
    document = json.loads(contenu)
    serie = document["series"]["docs"][0]
    print(f"Série   : {serie['series_name']}")
    print(f"Périodes: {serie['period'][0]} -> {serie['period'][-1]} ({len(serie['period'])} mois)")
    print(f"Fichier : {SORTIE} ({len(contenu) / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
