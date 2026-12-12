"""
Produit le fichier de ventes nettoyées utilisé par l'analyse.

Usage :
    python src/prepare_data.py

Entrée  : data/raw/online_retail_II.csv  (voir src/download_data.py)
Sortie  : data/clean/ventes_2011.csv.gz

Le nettoyage lui-même est décrit dans src/cleaning.py et détaillé dans le notebook.
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from src.cleaning import charger_brut, diagnostiquer, nettoyer  # noqa: E402

SORTIE = RACINE / "data" / "clean" / "ventes_2011.csv.gz"


def nombre(x: float) -> str:
    """Sépare les milliers par une espace, à la française : 500 927."""
    return f"{x:,.0f}".replace(",", " ")


def main() -> None:
    brut = charger_brut()
    ventes, annulations, chiffres = nettoyer(brut)

    print(diagnostiquer(brut).to_string(index=False))
    print()
    print(f"Lignes de ventes      : {nombre(chiffres['lignes_ventes'])}")
    print(f"Chiffre d'affaires    : {nombre(chiffres['ca_total'])} £")
    print(f"Commandes             : {nombre(chiffres['commandes'])}")
    print(f"Clients identifiés    : {nombre(chiffres['clients_identifies'])}")
    print(f"Annulations           : {nombre(-chiffres['annulations_montant'])} £")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    ventes.to_csv(SORTIE, index=False, compression="gzip")
    print(f"\nFichier écrit : {SORTIE}")


if __name__ == "__main__":
    main()
