"""
Télécharge les données quotidiennes GHCN-Daily (NOAA/NCEI) des huit stations
météorologiques marocaines utilisées dans ce projet.

Source : Global Historical Climatology Network - Daily (GHCN-Daily), version 3.32
         NOAA National Centers for Environmental Information
         https://www.ncei.noaa.gov/pub/data/ghcn/daily/

Chaque station est un fichier au format .dly (une ligne par mois et par élément).
Les fichiers bruts sont écrits dans data/raw/dly/ (non versionné, voir .gitignore).

Usage : python src/telecharger_donnees.py
"""

from __future__ import annotations

import csv
import os
import urllib.request

BASE_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily"

# Identifiant GHCN, ville, nom de la station, latitude, longitude, altitude (m), zone
STATIONS = [
    ("MOE00147752", "Tanger", "Tanger - ville", 35.780, -5.820, 86, "Littoral nord"),
    ("MOM00060318", "Tetouan", "Tetouan - Saniat Rmel", 35.594, -5.320, 3, "Littoral nord"),
    ("MOE00147755", "Oujda", "Oujda - Angad", 34.780, -1.930, 468, "Interieur nord-est"),
    ("MOM00060135", "Rabat", "Rabat - Sale", 34.051, -6.752, 84, "Littoral atlantique"),
    ("MOM00060155", "Casablanca", "Casablanca - Anfa", 33.557, -7.660, 62, "Littoral atlantique"),
    ("MOM00060230", "Marrakech", "Marrakech - Menara", 31.607, -8.036, 468, "Interieur"),
    ("MO000060265", "Ouarzazate", "Ouarzazate", 30.930, -6.900, 1139, "Sud presaharien"),
    ("MO000060195", "Midelt", "Midelt", 32.680, -4.730, 1508, "Moyen Atlas"),
]

RAW_DIR = os.path.join("data", "raw", "dly")
METADATA = os.path.join("data", "clean", "stations.csv")


def telecharger(url: str, chemin: str) -> None:
    if os.path.exists(chemin) and os.path.getsize(chemin) > 0:
        print(f"  deja present : {chemin}")
        return
    with urllib.request.urlopen(url, timeout=120) as reponse:
        contenu = reponse.read()
    with open(chemin, "wb") as fichier:
        fichier.write(contenu)
    print(f"  telecharge : {chemin} ({len(contenu) / 1024:.0f} Ko)")


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(METADATA), exist_ok=True)

    print("Fichiers GHCN-Daily :")
    for identifiant, *_ in STATIONS:
        telecharger(f"{BASE_URL}/all/{identifiant}.dly", os.path.join(RAW_DIR, f"{identifiant}.dly"))

    with open(METADATA, "w", newline="", encoding="utf-8") as fichier:
        writer = csv.writer(fichier)
        writer.writerow(["id_ghcn", "ville", "station", "latitude", "longitude", "altitude_m", "zone"])
        writer.writerows(STATIONS)
    print(f"\nMetadonnees des stations : {METADATA}")


if __name__ == "__main__":
    main()
