"""
Télécharge le jeu de données « Online Retail II » et le convertit en CSV.

Source : UCI Machine Learning Repository, dataset 502
         https://archive.ics.uci.edu/dataset/502/online+retail+ii
Licence : CC BY 4.0
Auteur  : Daqing Chen (2012), DOI 10.24432/C5CG6D

Usage :
    python src/download_data.py

Le fichier produit est data/raw/online_retail_II.csv (environ 106 Mo, non versionné).
"""

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
SHA256_ATTENDU = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_BRUT = RACINE / "data" / "raw"
ARCHIVE = DOSSIER_BRUT / "online_retail_ii.zip"
XLSX = DOSSIER_BRUT / "online_retail_II.xlsx"
CSV = DOSSIER_BRUT / "online_retail_II.csv"

COLONNES = {
    "Invoice": "Invoice",
    "StockCode": "StockCode",
    "Description": "Description",
    "Quantity": "Quantity",
    "InvoiceDate": "InvoiceDate",
    "Price": "Price",
    "Customer ID": "Customer ID",
    "Country": "Country",
}


def _sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def telecharger() -> None:
    DOSSIER_BRUT.mkdir(parents=True, exist_ok=True)
    if ARCHIVE.exists() and _sha256(ARCHIVE) == SHA256_ATTENDU:
        print(f"Archive déjà présente et vérifiée : {ARCHIVE}")
        return

    print(f"Téléchargement de {URL} ...")
    urllib.request.urlretrieve(URL, ARCHIVE)

    empreinte = _sha256(ARCHIVE)
    if empreinte != SHA256_ATTENDU:
        raise RuntimeError(
            f"Empreinte SHA-256 inattendue.\n  attendu : {SHA256_ATTENDU}\n  obtenu  : {empreinte}"
        )
    print("Archive téléchargée et vérifiée (SHA-256).")


def convertir() -> None:
    if CSV.exists():
        print(f"CSV déjà présent : {CSV}")
        return

    with zipfile.ZipFile(ARCHIVE) as z:
        z.extract("online_retail_II.xlsx", DOSSIER_BRUT)

    classeur = pd.ExcelFile(XLSX)
    morceaux = []
    for feuille in classeur.sheet_names:
        table = classeur.parse(feuille)
        table["sheet"] = feuille
        morceaux.append(table)
        print(f"  feuille « {feuille} » : {len(table):,} lignes")

    brut = pd.concat(morceaux, ignore_index=True)
    brut.to_csv(CSV, index=False)
    print(f"CSV écrit : {CSV} ({len(brut):,} lignes)")


if __name__ == "__main__":
    telecharger()
    convertir()
