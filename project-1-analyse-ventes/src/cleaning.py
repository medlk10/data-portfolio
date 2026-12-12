"""
Nettoyage du jeu de données « Online Retail II » (UCI Machine Learning Repository).

Le module expose quatre fonctions :
    charger_brut()          -> lit le fichier brut et renomme les colonnes en français
    diagnostiquer()         -> compte chaque problème de qualité présent dans les données
    rapport_client_inconnu()-> mesure le poids des lignes sans identifiant client
    nettoyer()              -> applique les règles de nettoyage et renvoie les ventes propres

Les règles appliquées sont expliquées dans le README et dans le notebook.
"""

from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paramètres de l'analyse
# ---------------------------------------------------------------------------

# Fenêtre d'analyse : 12 mois pleins, du 10/12/2010 au 09/12/2011 inclus.
# On exclut la première année du fichier (2009-2010) pour ne garder qu'une
# seule saison de Noël complète et des mois comparables entre eux.
FENETRE_DEBUT = pd.Timestamp("2010-12-10")
FENETRE_FIN = pd.Timestamp("2011-12-10")  # borne exclue

# Codes de stock qui ne sont pas des marchandises : frais de port, remises,
# ajustements manuels, frais de plateforme. Les laisser dans la base fausse
# l'analyse produit : le code DOT (frais de port) arrive sinon en tête du
# classement par chiffre d'affaires.
CODES_NON_PRODUIT = {
    "POST", "DOT", "M", "D", "S", "B", "ADJUST", "ADJUST2", "AMAZONFEE",
    "BANK CHARGES", "C2", "CRUK", "PADS", "GIFT", "TEST001", "TEST002",
    "SP1002", "DCGS0003", "DCGSSBOY", "DCGSSGIRL", "DCGSLBOY", "DCGSLGIRL",
}

COLONNES = {
    "Invoice": "facture",
    "StockCode": "code_produit",
    "Description": "description",
    "Quantity": "quantite",
    "InvoiceDate": "date",
    "Price": "prix_unitaire",
    "Customer ID": "client_id",
    "Country": "pays",
}

RACINE = Path(__file__).resolve().parents[1]
FICHIER_BRUT = RACINE / "data" / "raw" / "online_retail_II.csv"


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------

def charger_brut(chemin: Path | str = FICHIER_BRUT) -> pd.DataFrame:
    """Lit le CSV brut produit par src/download_data.py."""
    brut = pd.read_csv(
        chemin,
        dtype={"Invoice": str, "StockCode": str},
        parse_dates=["InvoiceDate"],
    )
    brut = brut.rename(columns=COLONNES)
    brut["facture"] = brut["facture"].astype(str)
    brut["code_produit"] = brut["code_produit"].astype(str)
    brut["montant"] = brut["quantite"] * brut["prix_unitaire"]
    return brut


def dans_fenetre(brut: pd.DataFrame) -> pd.DataFrame:
    """Restreint aux 12 mois analysés."""
    return brut[(brut["date"] >= FENETRE_DEBUT) & (brut["date"] < FENETRE_FIN)].copy()


def _est_annulation(fenetre: pd.DataFrame) -> pd.Series:
    """Une facture qui commence par C est une annulation, pas une vente."""
    return fenetre["facture"].str.upper().str.startswith("C")


# ---------------------------------------------------------------------------
# Diagnostic : nommer chaque problème avant de le traiter
# ---------------------------------------------------------------------------

def diagnostiquer(brut: pd.DataFrame) -> pd.DataFrame:
    """Compte chaque problème de qualité, dans l'ordre où les règles s'appliquent.

    Les étapes sont séquentielles : les lignes retirées à une étape sont
    comptées sur ce qui reste de l'étape précédente. Le tableau s'additionne
    donc, et se termine sur le nombre exact de lignes de ventes conservées.
    """
    fenetre = dans_fenetre(brut.drop_duplicates())
    total = len(fenetre)

    reste = fenetre
    etapes = []

    def retirer(masque, probleme, traitement):
        nonlocal reste
        etapes.append((probleme, int(masque.sum()), traitement))
        reste = reste[~masque]

    retirer(_est_annulation(reste), "Annulations (facture commençant par C)",
            "Isolées : servent à mesurer le taux d'annulation")
    retirer(reste["quantite"] <= 0, "Quantités négatives hors annulation",
            "Supprimées : ajustements de stock, avaries")
    retirer(reste["prix_unitaire"] <= 0, "Prix unitaire nul ou négatif",
            "Supprimés : échantillons, erreurs de saisie")
    retirer(reste["code_produit"].str.upper().isin(CODES_NON_PRODUIT),
            "Codes non-produits (frais de port, remises, ajustements)",
            "Exclus du chiffre d'affaires marchandises")

    rapport = pd.DataFrame(etapes, columns=["Problème", "Lignes", "Traitement"])
    rapport["% de la période"] = (rapport["Lignes"] / total * 100).round(2)
    rapport.loc[len(rapport)] = [
        "Lignes conservées pour l'analyse", len(reste), "Base de ventes", 100.0,
    ]
    return rapport


def rapport_client_inconnu(ventes: pd.DataFrame) -> pd.DataFrame:
    """Le client manquant n'est pas une ligne à supprimer : on mesure son poids."""
    inconnu = ventes["client_id"].isna()
    part = ventes.loc[inconnu, "montant"].sum() / ventes["montant"].sum() * 100
    return pd.DataFrame(
        [("Client non identifié", int(inconnu.sum()), f"{part:.1f} % du CA",
          "Exclus des analyses par client, quantifiés à part")],
        columns=["Problème", "Lignes", "% de la période", "Traitement"],
    )


# ---------------------------------------------------------------------------
# Nettoyage
# ---------------------------------------------------------------------------

def nettoyer(brut: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Applique les règles de nettoyage.

    Renvoie (ventes, annulations, chiffres) :
        ventes      : une ligne par produit vendu, prête pour l'analyse
        annulations : les lignes d'annulation, conservées séparément
        chiffres    : les volumes mesurés, pour le reporting
    """
    sans_doublon = brut.drop_duplicates().copy()
    fenetre = dans_fenetre(sans_doublon)

    annulation = _est_annulation(fenetre)
    non_produit = fenetre["code_produit"].str.upper().isin(CODES_NON_PRODUIT)

    annulations = fenetre[annulation].copy()

    ventes = fenetre[
        ~annulation
        & ~non_produit
        & (fenetre["quantite"] > 0)
        & (fenetre["prix_unitaire"] > 0)
    ].copy()

    # Récupère les descriptions manquantes quand le code produit en a une ailleurs.
    manquantes = ventes["description"].isna()
    if manquantes.any():
        reference = (
            ventes.dropna(subset=["description"])
            .groupby("code_produit")["description"]
            .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else None)
        )
        ventes.loc[manquantes, "description"] = ventes.loc[manquantes, "code_produit"].map(reference)

    ventes["annee_mois"] = ventes["date"].dt.to_period("M")
    ventes["client_id"] = ventes["client_id"].astype("Int64")

    chiffres = {
        "lignes_brutes": len(brut),
        "doublons_supprimes": int(brut.duplicated().sum()),
        "lignes_periode": len(fenetre),
        "annulations_lignes": len(annulations),
        "annulations_montant": float(annulations["montant"].sum()),
        "lignes_ventes": len(ventes),
        "ca_total": float(ventes["montant"].sum()),
        "commandes": int(ventes["facture"].nunique()),
        "clients_identifies": int(ventes["client_id"].nunique()),
        "part_ca_client_inconnu": float(
            ventes.loc[ventes["client_id"].isna(), "montant"].sum() / ventes["montant"].sum()
        ),
        "part_lignes_client_inconnu": float(ventes["client_id"].isna().mean()),
    }
    return ventes, annulations, chiffres
