"""
Calcule les indicateurs du projet et produit :
  - donnees.json            : les series annuelles utilisees par le tableau de bord
  - resultats/tendances.csv : le tableau des tendances par station
  - figures/*.png           : les six figures du README

Choix methodologiques (detailles dans le README) :
  - periode d'analyse 1982-2024 : premiere annee ou les 8 stations ont au moins
    330 jours valides de temperature moyenne, derniere annee complete ;
  - une annee-station est retenue si elle a au moins 330 jours valides pour la
    moyenne annuelle, et au moins 250 jours valides pour les extremes (TMAX) ;
  - tendance = pente de Sen (mediane des pentes deux a deux), incertitude a 95 %
    et test de Mann-Kendall (alpha = 0,05) ;
  - seuil de chaleur extreme = 95e percentile des TMAX de la periode de
    reference 1982-2011, calcule station par station ;
  - anomalies par rapport a la moyenne 1982-2011 de chaque station.

Usage : python src/analyser.py
"""

from __future__ import annotations

import datetime
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

DEBUT, FIN = 1982, 2024
REF_DEBUT, REF_FIN = 1982, 2011
MIN_JOURS_ANNEE = 330
MIN_JOURS_EXTREMES = 250
MIN_JOURS_SAISON = 80
SAISONS = {"Hiver": (12, 1, 2), "Printemps": (3, 4, 5), "Ete": (6, 7, 8), "Automne": (9, 10, 11)}
NOMS_SAISONS = {"Hiver": "Hiver", "Printemps": "Printemps", "Ete": "Été", "Automne": "Automne"}

TEAL = "#0f766e"
ORANGE = "#c2410c"
GRIS = "#94a3b8"
ENCRE = "#1f2937"

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 130,
    "font.size": 10,
    "axes.edgecolor": "#cbd5e1",
    "axes.labelcolor": ENCRE,
    "text.color": ENCRE,
    "xtick.color": ENCRE,
    "ytick.color": ENCRE,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def tendance(annees, valeurs):
    """Pente de Sen, intervalle de confiance a 95 % et p-value de Mann-Kendall."""
    annees = np.asarray(annees, dtype=float)
    valeurs = np.asarray(valeurs, dtype=float)
    masque = ~np.isnan(valeurs)
    annees, valeurs = annees[masque], valeurs[masque]
    if len(annees) < 10:
        return {"pente": None, "ci_bas": None, "ci_haut": None, "p": None, "n": int(len(annees))}
    pente, _, ci_bas, ci_haut = stats.theilslopes(valeurs, annees, 0.95)
    _, p_value = stats.kendalltau(annees, valeurs)
    return {
        "pente": round(pente * 10, 3),
        "ci_bas": round(ci_bas * 10, 3),
        "ci_haut": round(ci_haut * 10, 3),
        "p": float(p_value),
        "n": int(len(annees)),
    }


def charger() -> tuple[pd.DataFrame, pd.DataFrame]:
    table = pd.read_csv(os.path.join("data", "clean", "quotidien.csv.gz"), parse_dates=["date"])
    stations = pd.read_csv(os.path.join("data", "clean", "stations.csv"))
    table["annee"] = table["date"].dt.year
    table["mois"] = table["date"].dt.month
    return table, stations


def construire_series(table: pd.DataFrame, stations: pd.DataFrame) -> dict:
    resultat = {}
    for _, station in stations.iterrows():
        donnees = table[(table["id_ghcn"] == station["id_ghcn"]) & table["annee"].between(DEBUT, FIN)]

        reference = donnees[donnees["annee"].between(REF_DEBUT, REF_FIN)]["tmax"].dropna()
        seuil = float(np.percentile(reference, 95))
        moyenne_ref = float(donnees[donnees["annee"].between(REF_DEBUT, REF_FIN)]["tavg"].mean())

        serie = []
        for annee in range(DEBUT, FIN + 1):
            annee_donnees = donnees[donnees["annee"] == annee]
            tavg = annee_donnees["tavg"].dropna()
            tmax = annee_donnees["tmax"].dropna()
            entree = {"annee": annee, "n_tavg": int(len(tavg)), "n_tmax": int(len(tmax))}
            if len(tavg) >= MIN_JOURS_ANNEE:
                entree["moyenne"] = round(float(tavg.mean()), 2)
                entree["anomalie"] = round(float(tavg.mean()) - moyenne_ref, 2)
                entree["saisons"] = {}
                for nom, mois in SAISONS.items():
                    valeurs = annee_donnees[annee_donnees["mois"].isin(mois)]["tavg"].dropna()
                    entree["saisons"][nom] = round(float(valeurs.mean()), 2) if len(valeurs) >= MIN_JOURS_SAISON else None
            else:
                entree["moyenne"] = None
                entree["anomalie"] = None
                entree["saisons"] = {nom: None for nom in SAISONS}
            if len(tmax) >= MIN_JOURS_EXTREMES:
                entree["part_chauds"] = round(100 * float((tmax >= seuil).mean()), 2)
                entree["part_35"] = round(100 * float((tmax >= 35).mean()), 2)
            else:
                entree["part_chauds"] = None
                entree["part_35"] = None
            serie.append(entree)

        annees_valides = [s["annee"] for s in serie if s["moyenne"] is not None]
        moyenne_annuelle = [s["moyenne"] for s in serie if s["moyenne"] is not None]
        annees_chaudes = [s["annee"] for s in serie if s["part_chauds"] is not None]
        part_chaudes = [s["part_chauds"] for s in serie if s["part_chauds"] is not None]

        saisons_tendance = {}
        for nom in SAISONS:
            annees = [s["annee"] for s in serie if s["saisons"][nom] is not None]
            valeurs = [s["saisons"][nom] for s in serie if s["saisons"][nom] is not None]
            saisons_tendance[nom] = tendance(annees, valeurs)

        resultat[station["id_ghcn"]] = {
            "id": station["id_ghcn"],
            "ville": station["ville"],
            "station": station["station"],
            "zone": station["zone"],
            "latitude": float(station["latitude"]),
            "longitude": float(station["longitude"]),
            "altitude": int(station["altitude_m"]),
            "seuil_p95": round(seuil, 1),
            "moyenne_reference": round(moyenne_ref, 2),
            "annees_valides": len(annees_valides),
            "serie": serie,
            "tendance": tendance(annees_valides, moyenne_annuelle),
            "tendance_chauds": tendance(annees_chaudes, part_chaudes),
            "tendance_saisons": saisons_tendance,
        }
    return resultat


def serie_nationale(series: dict) -> list:
    national = []
    for annee in range(DEBUT, FIN + 1):
        anomalies = [s["serie"][annee - DEBUT]["anomalie"] for s in series.values()
                     if s["serie"][annee - DEBUT]["anomalie"] is not None]
        chauds = [s["serie"][annee - DEBUT]["part_chauds"] for s in series.values()
                  if s["serie"][annee - DEBUT]["part_chauds"] is not None]
        national.append({
            "annee": annee,
            "anomalie": round(float(np.mean(anomalies)), 2) if anomalies else None,
            "part_chauds": round(float(np.mean(chauds)), 2) if chauds else None,
            "n_stations": len(anomalies),
        })
    return national


def figure_anomalie_nationale(national: list, tendance_nationale: dict) -> None:
    annees = [n["annee"] for n in national if n["anomalie"] is not None]
    valeurs = [n["anomalie"] for n in national if n["anomalie"] is not None]
    couleurs = [ORANGE if v > 0 else "#3b82f6" for v in valeurs]

    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ax.bar(annees, valeurs, color=couleurs, width=0.75)
    droite = np.poly1d(np.polyfit(annees, valeurs, 1))
    ax.plot(annees, droite(annees), color=ENCRE, lw=1.6, ls="--", label="Tendance linéaire")
    ax.axhline(0, color=GRIS, lw=0.9)
    ax.set_title("Écart de température moyenne au Maroc, 1982-2024\nmoyenne des 8 stations, référence 1982-2011",
                 loc="left", fontsize=11, pad=12)
    ax.set_ylabel("Écart (°C)")
    ax.set_xlabel("")
    ax.text(0.99, 0.04, f"{tendance_nationale['pente']:+.2f} °C par décennie".replace(".", ","),
            transform=ax.transAxes, ha="right", fontsize=10, color=ENCRE,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#f1f5f9", edgecolor="none"))
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "01_anomalie_nationale.png"))
    plt.close(fig)


def figure_tendances_stations(series: dict) -> None:
    lignes = sorted(series.values(), key=lambda s: s["tendance"]["pente"])
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    positions = np.arange(len(lignes))
    for position, station in zip(positions, lignes):
        t = station["tendance"]
        couleur = TEAL if t["p"] is not None and t["p"] < 0.05 else GRIS
        ax.plot([t["ci_bas"], t["ci_haut"]], [position, position], color=couleur, lw=2.4, solid_capstyle="round")
        ax.plot(t["pente"], position, "o", color=couleur, ms=7)
        etiquette = f"{t['pente']:+.2f}".replace(".", ",")
        if t["p"] is not None and t["p"] >= 0.05:
            etiquette += " (non significatif)"
        ax.text(t["ci_haut"] + 0.04, position, etiquette, va="center", fontsize=9, color=ENCRE)
    ax.set_yticks(positions)
    ax.set_yticklabels([f"{s['ville']} ({s['altitude']} m)" for s in lignes], fontsize=9.5)
    ax.axvline(0, color=GRIS, lw=0.9)
    ax.set_xlabel("°C par décennie (pente de Sen, intervalle de confiance à 95 %)")
    ax.set_title("Réchauffement par station, 1982-2024", loc="left", fontsize=11, pad=12)
    ax.set_xlim(-0.1, 1.1)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "02_tendances_stations.png"))
    plt.close(fig)


def figure_jours_chauds(series: dict) -> None:
    lignes = sorted(series.values(), key=lambda s: s["tendance_chauds"]["pente"], reverse=True)
    premier = (1982, 1994)
    dernier = (2015, 2024)

    def moyenne(station, debut, fin):
        valeurs = [s["part_chauds"] for s in station["serie"]
                   if debut <= s["annee"] <= fin and s["part_chauds"] is not None]
        return float(np.mean(valeurs)) if valeurs else np.nan

    positions = np.arange(len(lignes))
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    hauteur = 0.38
    ax.barh(positions + hauteur / 2, [moyenne(s, *premier) for s in lignes], height=hauteur,
            color=GRIS, label="1982-1994")
    ax.barh(positions - hauteur / 2, [moyenne(s, *dernier) for s in lignes], height=hauteur,
            color=ORANGE, label="2015-2024")
    for position, station in zip(positions, lignes):
        valeur = moyenne(station, *dernier)
        ax.text(valeur + 0.25, position - hauteur / 2, f"{valeur:.0f} %".replace(".", ","),
                va="center", fontsize=9, color=ENCRE)
    ax.set_yticks(positions)
    ax.set_yticklabels([f"{s['ville']} (seuil {s['seuil_p95']:.0f} °C)".replace(".", ",") for s in lignes], fontsize=9.5)
    ax.set_xlabel("Part des jours au-dessus du 95e percentile de 1982-2011 (%)")
    ax.set_title("Jours de chaleur extrême : début de période contre dernière décennie", loc="left", fontsize=11, pad=12)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.set_xlim(0, max(moyenne(s, *dernier) for s in lignes) + 4)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "03_jours_chauds.png"))
    plt.close(fig)


def figure_saisons(series: dict) -> None:
    lignes = sorted(series.values(), key=lambda s: s["tendance"]["pente"])
    noms = list(SAISONS)
    matrice = np.array([[s["tendance_saisons"][nom]["pente"] for nom in noms] for s in lignes])

    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    image = ax.imshow(matrice, cmap="YlOrRd", aspect="auto", vmin=0, vmax=max(0.9, matrice.max()))
    ax.set_xticks(range(len(noms)))
    ax.set_xticklabels([NOMS_SAISONS[n] for n in noms])
    ax.set_yticks(range(len(lignes)))
    ax.set_yticklabels([s["ville"] for s in lignes], fontsize=9.5)
    for i in range(matrice.shape[0]):
        for j in range(matrice.shape[1]):
            valeur = matrice[i, j]
            couleur = "white" if valeur > matrice.max() * 0.62 else ENCRE
            ax.text(j, i, f"{valeur:+.2f}".replace(".", ","), ha="center", va="center", fontsize=9, color=couleur)
    ax.set_title("Tendance par saison, 1982-2024 (°C par décennie)", loc="left", fontsize=11, pad=12)
    barre = fig.colorbar(image, ax=ax, fraction=0.03, pad=0.02)
    barre.set_label("°C par décennie")
    ax.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "04_saisons.png"))
    plt.close(fig)


def figure_couverture(series: dict) -> None:
    lignes = sorted(series.values(), key=lambda s: s["ville"])
    matrice = np.array([[s["serie"][annee - DEBUT]["n_tavg"] for annee in range(DEBUT, FIN + 1)] for s in lignes])
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    image = ax.imshow(matrice, cmap="Blues", aspect="auto", vmin=0, vmax=366)
    ax.set_yticks(range(len(lignes)))
    ax.set_yticklabels([s["ville"] for s in lignes], fontsize=9.5)
    ax.set_xticks([0, 10, 20, 30, 42])
    ax.set_xticklabels([DEBUT, DEBUT + 10, DEBUT + 20, DEBUT + 30, FIN])
    ax.set_title("Jours valides de température moyenne par année et par station", loc="left", fontsize=11, pad=12)
    barre = fig.colorbar(image, ax=ax, fraction=0.03, pad=0.02)
    barre.set_label("jours valides")
    ax.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "05_couverture.png"))
    plt.close(fig)


def figure_cycle_annuel(table: pd.DataFrame, stations: pd.DataFrame) -> None:
    noms_mois = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    donnees = table[table["id_ghcn"].isin(stations["id_ghcn"])]

    def profil(debut, fin):
        sous_ensemble = donnees[donnees["annee"].between(debut, fin)]
        moyenne = sous_ensemble.groupby("mois")["tavg"].mean()
        return [float(moyenne.get(mois, np.nan)) for mois in range(1, 13)]

    reference = profil(REF_DEBUT, REF_FIN)
    recent = profil(2015, FIN)

    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    ax.plot(range(1, 13), reference, color=GRIS, lw=2.4, label=f"1982-2011 ({np.mean(reference):.1f} °C)".replace(".", ","))
    ax.plot(range(1, 13), recent, color=ORANGE, lw=2.4, label=f"2015-2024 ({np.mean(recent):.1f} °C)".replace(".", ","))
    ax.fill_between(range(1, 13), reference, recent, color=ORANGE, alpha=0.15)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(noms_mois, fontsize=9)
    ax.set_ylabel("Température moyenne (°C)")
    ax.set_title("Cycle annuel de la température moyenne, moyenne des 8 stations", loc="left", fontsize=11, pad=12)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", "06_cycle_annuel.png"))
    plt.close(fig)


def main() -> None:
    os.makedirs("figures", exist_ok=True)
    os.makedirs("resultats", exist_ok=True)

    table, stations = charger()
    series = construire_series(table, stations)
    national = serie_nationale(series)
    annees_national = [n["annee"] for n in national if n["anomalie"] is not None]
    valeurs_national = [n["anomalie"] for n in national if n["anomalie"] is not None]
    tendance_nationale = tendance(annees_national, valeurs_national)

    print(f"Tendance nationale : {tendance_nationale['pente']:+.2f} °C/decennie "
          f"[{tendance_nationale['ci_bas']:+.2f} ; {tendance_nationale['ci_haut']:+.2f}], p = {tendance_nationale['p']:.5f}")

    lignes = []
    for station in sorted(series.values(), key=lambda s: s["tendance"]["pente"], reverse=True):
        lignes.append({
            "ville": station["ville"],
            "station": station["station"],
            "altitude_m": station["altitude"],
            "annees_valides": station["annees_valides"],
            "tendance_c_par_decennie": station["tendance"]["pente"],
            "ci_bas": station["tendance"]["ci_bas"],
            "ci_haut": station["tendance"]["ci_haut"],
            "p_value": round(station["tendance"]["p"], 5) if station["tendance"]["p"] is not None else None,
            "seuil_p95_c": station["seuil_p95"],
            "jours_chauds_1982_1994_pct": round(float(np.mean([s["part_chauds"] for s in station["serie"]
                                                               if 1982 <= s["annee"] <= 1994 and s["part_chauds"] is not None])), 2),
            "jours_chauds_2015_2024_pct": round(float(np.mean([s["part_chauds"] for s in station["serie"]
                                                               if 2015 <= s["annee"] <= 2024 and s["part_chauds"] is not None])), 2),
            "tendance_jours_chauds_pts_par_decennie": station["tendance_chauds"]["pente"],
            "p_value_jours_chauds": round(station["tendance_chauds"]["p"], 5),
        })
        print(f"  {station['ville']:<11} {station['tendance']['pente']:+.2f} °C/dec  "
              f"jours chauds {lignes[-1]['jours_chauds_1982_1994_pct']:.0f}% -> {lignes[-1]['jours_chauds_2015_2024_pct']:.0f}%")

    pd.DataFrame(lignes).to_csv(os.path.join("resultats", "tendances.csv"), index=False, sep=";")

    donnees = {
        "meta": {
            "titre": "Le climat du Maroc se réchauffe-t-il partout au même rythme ?",
            "source": "GHCN-Daily (NOAA/NCEI), 8 stations marocaines",
            "url_source": "https://www.ncei.noaa.gov/pub/data/ghcn/daily/",
            "periode": [DEBUT, FIN],
            "reference": [REF_DEBUT, REF_FIN],
            "genere_le": datetime.date.today().isoformat(),
        },
        "tendance_nationale": tendance_nationale,
        "national": national,
        "stations": list(series.values()),
    }
    with open("donnees.json", "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, separators=(",", ":"))
    print(f"\ndonnees.json : {os.path.getsize('donnees.json') / 1024:.0f} Ko")

    figure_anomalie_nationale(national, tendance_nationale)
    figure_tendances_stations(series)
    figure_jours_chauds(series)
    figure_saisons(series)
    figure_couverture(series)
    figure_cycle_annuel(table, stations)
    print("Six figures écrites dans figures/")


if __name__ == "__main__":
    main()
