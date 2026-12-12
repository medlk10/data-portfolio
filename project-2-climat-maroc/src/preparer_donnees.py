"""
Transforme les fichiers bruts .dly de GHCN-Daily en une table quotidienne unique.

Format .dly : une ligne par station, mois et element.
  - colonnes 1-11   : identifiant de la station
  - colonnes 12-15  : annee
  - colonnes 16-17  : mois
  - colonnes 18-21  : element (TAVG, TMAX, TMIN, PRCP, ...)
  - puis 31 groupes de 8 caracteres : valeur (5), MFLAG (1), QFLAG (1), SFLAG (1)
  - valeur -9999 = jour manquant ; valeurs en dixiemes de degre Celsius,
    precipitations en dixiemes de millimetre.

Regles de nettoyage appliquees ici :
  - -9999 -> valeur manquante ;
  - QFLAG non vide (valeur signalee par le controle qualite du fournisseur) -> rejetee ;
  - valeurs hors plage physique plausible -> rejetees (comptees dans le rapport).

Sortie : data/clean/quotidien.csv.gz (une ligne par station et par jour).

Usage : python src/preparer_donnees.py
"""

from __future__ import annotations

import collections
import csv
import datetime
import gzip
import os

import pandas as pd

ELEMENTS = {"TAVG": "tavg", "TMAX": "tmax", "TMIN": "tmin", "PRCP": "prcp"}
PLAGES = {"tavg": (-25.0, 55.0), "tmax": (-25.0, 58.0), "tmin": (-35.0, 45.0), "prcp": (0.0, 500.0)}

DOSSIER_BRUT = os.path.join("data", "raw", "dly")
METADATA = os.path.join("data", "clean", "stations.csv")
SORTIE = os.path.join("data", "clean", "quotidien.csv.gz")
RAPPORT = os.path.join("data", "clean", "rapport_nettoyage.csv")


def lire_station(chemin: str, compteurs: collections.Counter) -> dict:
    """Lit un fichier .dly et renvoie {(date): {element: valeur}}."""
    jours: dict = collections.defaultdict(dict)
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            annee = int(ligne[11:15])
            mois = int(ligne[15:17])
            element = ligne[17:21]
            if element not in ELEMENTS:
                continue
            nom = ELEMENTS[element]
            for jour in range(31):
                base = 21 + jour * 8
                valeur = ligne[base:base + 5]
                if valeur.strip() == "-9999":
                    compteurs[f"{nom}_manquant"] += 1
                    continue
                if ligne[base + 6].strip():  # QFLAG
                    compteurs[f"{nom}_rejete_qflag"] += 1
                    continue
                valeur = int(valeur) / 10.0
                mini, maxi = PLAGES[nom]
                if not mini <= valeur <= maxi:
                    compteurs[f"{nom}_rejete_plage"] += 1
                    continue
                try:
                    date = datetime.date(annee, mois, jour + 1)
                except ValueError:
                    continue  # 31e jour d'un mois de 30 jours
                jours[date][nom] = valeur
                compteurs[f"{nom}_valide"] += 1
    return jours


def main() -> None:
    stations = pd.read_csv(METADATA)
    compteurs: collections.Counter = collections.Counter()
    lignes = []

    for _, station in stations.iterrows():
        chemin = os.path.join(DOSSIER_BRUT, f"{station['id_ghcn']}.dly")
        jours = lire_station(chemin, compteurs)
        print(f"{station['ville']:<12} {len(jours):>7} jours lus")
        for date, valeurs in sorted(jours.items()):
            lignes.append({
                "id_ghcn": station["id_ghcn"],
                "ville": station["ville"],
                "date": date.isoformat(),
                **{nom: valeurs.get(nom) for nom in ("tavg", "tmax", "tmin", "prcp")},
            })

    table = pd.DataFrame(lignes).sort_values(["ville", "date"])
    table.to_csv(SORTIE, index=False, compression="gzip")
    print(f"\nTable quotidienne : {len(table):,} lignes -> {SORTIE}".replace(",", " "))

    with open(RAPPORT, "w", newline="", encoding="utf-8") as fichier:
        writer = csv.writer(fichier, delimiter=";")
        writer.writerow(["controle", "nombre_de_jours"])
        for cle, valeur in sorted(compteurs.items()):
            writer.writerow([cle, valeur])
    print(f"Rapport de nettoyage : {RAPPORT}")
    for cle, valeur in sorted(compteurs.items()):
        print(f"  {cle:<22} {valeur:>9,}".replace(",", " "))


if __name__ == "__main__":
    main()
