"""
Compare des méthodes de prévision de l'inflation marocaine par backtest glissant.

Principe : on se place à une date T, on n'utilise que les données jusqu'à T,
on prévoit l'indice des prix à T+1 ... T+12, on convertit en inflation sur douze
mois, et on compare à ce qui est réellement arrivé. On répète sur 60 origines
(5 ans), ce qui donne 60 prévisions par horizon et par méthode.

Quatre règles simples servent d'étalon : si un modèle ne les bat pas, il ne sert
à rien. Deux modèles statistiques sont testés : Holt-Winters et SARIMA.

Sorties : resultats/erreurs.csv, resultats/previsions_exemples.csv, figures/*.png

Usage : python src/modeliser.py
"""

from __future__ import annotations

import os
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.graphics.tsaplots import plot_acf
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

HORIZONS = (1, 3, 6, 12)
N_ORIGINES = 60
GRILLE_SAISON = [(1, 1, 1), (0, 1, 1), (1, 1, 0), (2, 1, 1)]
GRILLE_ORDRE = [(1, 1, 1), (0, 1, 1)]
ENCRE = "#1f2937"
GRIS = "#94a3b8"
BLEU = "#1d4ed8"
ORANGE = "#c2410c"
TEAL = "#0f766e"

plt.rcParams.update({
    "figure.dpi": 130, "savefig.dpi": 130, "font.size": 10,
    "axes.edgecolor": "#cbd5e1", "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


# ---------------------------------------------------------------- méthodes
def prevoir_naif(indice: pd.Series, h: int) -> np.ndarray:
    return np.repeat(indice.iloc[-1], h)


def prevoir_saisonnier(indice: pd.Series, h: int) -> np.ndarray:
    return np.array([indice.iloc[-12 + pas] for pas in range(h)])


def prevoir_moyenne(indice: pd.Series, h: int) -> np.ndarray:
    return np.repeat(indice.iloc[-12:].mean(), h)


def prevoir_tendance(indice: pd.Series, h: int) -> np.ndarray:
    fenetre = indice.iloc[-24:].to_numpy()
    t = np.arange(len(fenetre))
    pente, ordonnee = np.polyfit(t, fenetre, 1)
    return ordonnee + pente * (len(fenetre) - 1 + np.arange(1, h + 1))


def prevoir_holt(indice: pd.Series, h: int) -> np.ndarray:
    modele = ExponentialSmoothing(
        np.log(indice), trend="add", damped_trend=True,
        seasonal="add", seasonal_periods=12, initialization_method="estimated",
    ).fit()
    return np.exp(modele.forecast(h).to_numpy())


def prevoir_sarima(indice: pd.Series, h: int, ordre: tuple) -> np.ndarray:
    modele = SARIMAX(
        np.log(indice), order=ordre, seasonal_order=(1, 1, 1, 12), trend="n",
        enforce_stationarity=False, enforce_invertibility=False,
    ).fit(disp=False)
    return np.exp(modele.forecast(h).to_numpy())


def prevoir_ar_inflation(inflation: pd.Series, h: int) -> np.ndarray:
    """AR(1) sur l'inflation elle-même : la série revient vers sa moyenne."""
    modele = SARIMAX(inflation.to_numpy(), order=(1, 0, 0), trend="c").fit(disp=False)
    return modele.forecast(h)


def choisir_ordre(indice: pd.Series) -> tuple:
    """Choisit (p,d,q) une seule fois, sur la première fenêtre d'entraînement."""
    meilleur, meilleur_aic = None, np.inf
    for ordre in GRILLE_ORDRE:
        for saison in GRILLE_SAISON:
            try:
                modele = SARIMAX(
                    np.log(indice), order=ordre, seasonal_order=(saison[0], 1, saison[1], 12),
                    trend="n", enforce_stationarity=False, enforce_invertibility=False,
                ).fit(disp=False)
                if modele.aic < meilleur_aic:
                    meilleur, meilleur_aic = ordre, modele.aic
            except Exception:
                continue
    return meilleur


# ---------------------------------------------------------------- backtest
def backtest(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, tuple]:
    indice = table["indice"]
    inflation = table["inflation_annuelle"]

    premiere_origine = len(indice) - 12 - N_ORIGINES
    ordre = choisir_ordre(indice.iloc[:premiere_origine])
    print(f"Ordre SARIMA retenu sur la première fenêtre : {ordre} (0,1,1)x(1,1,1,12)")

    lignes = []
    exemples = []
    for origine in range(premiere_origine, len(indice) - 12):
        entrainement = indice.iloc[:origine + 1]
        date_origine = indice.index[origine]
        reel = inflation.iloc[origine + 1: origine + 13]

        previsions = {
            "Naïf (dernière valeur)": prevoir_naif(entrainement, 12),
            "Saisonnier naïf (même mois, an dernier)": prevoir_saisonnier(entrainement, 12),
            "Moyenne des 12 derniers mois": prevoir_moyenne(entrainement, 12),
            "Tendance linéaire sur 24 mois": prevoir_tendance(entrainement, 12),
            "Holt-Winters (tendance amortie + saisonnalité)": prevoir_holt(entrainement, 12),
            "SARIMA sur l'indice en logarithme": prevoir_sarima(entrainement, 12, ordre),
            "AR(1) sur l'inflation": prevoir_ar_inflation(inflation.iloc[:origine + 1], 12),
        }

        for nom, indice_prevu in previsions.items():
            if nom == "AR(1) sur l'inflation":
                inflation_prevue = np.asarray(indice_prevu, dtype=float)
            else:
                # inflation prévue = indice prévu / indice d'il y a 12 mois - 1
                base = entrainement.iloc[-12:].to_numpy()
                inflation_prevue = (indice_prevu / base - 1) * 100
            for pas in range(1, 13):
                lignes.append({
                    "modele": nom, "origine": date_origine, "mois_cible": reel.index[pas - 1],
                    "horizon": pas, "prevu": inflation_prevue[pas - 1], "reel": reel.iloc[pas - 1],
                })
        if date_origine.month in (12,) and date_origine.year in (2021, 2022, 2023):
            for nom, indice_prevu in previsions.items():
                for pas in range(1, 13):
                    exemples.append({
                        "modele": nom, "origine": date_origine, "mois_cible": reel.index[pas - 1],
                        "horizon": pas, "prevu": (indice_prevu[pas - 1] / entrainement.iloc[-12 + pas - 1] - 1) * 100,
                        "reel": reel.iloc[pas - 1],
                    })

    details = pd.DataFrame(lignes)
    details["erreur"] = details["prevu"] - details["reel"]
    return details, pd.DataFrame(exemples), ordre


def tableau_erreurs(details: pd.DataFrame) -> pd.DataFrame:
    resultat = (
        details.groupby(["modele", "horizon"])
        .agg(MAE=("erreur", lambda e: float(np.mean(np.abs(e)))),
             RMSE=("erreur", lambda e: float(np.sqrt(np.mean(e ** 2)))),
             n=("erreur", "size"))
        .reset_index()
    )
    return resultat


# ---------------------------------------------------------------- figures
def figure_serie(table: pd.DataFrame, premiere_origine) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 4.2))
    ax.plot(table.index, table["inflation_annuelle"], color=ENCRE, lw=1.6)
    ax.axvspan(premiere_origine, table.index[-1], color=TEAL, alpha=0.08)
    ax.text(premiere_origine, table["inflation_annuelle"].max() * 0.95, "  période de test (5 ans)",
            fontsize=9, color=TEAL, va="top")
    pic = table["inflation_annuelle"].idxmax()
    ax.annotate(f"{table.loc[pic, 'inflation_annuelle']:.1f} %\n{pic:%b. %Y}",
                xy=(pic, table.loc[pic, "inflation_annuelle"]), xytext=(10, -6),
                textcoords="offset points", fontsize=9, color=ORANGE)
    ax.axhline(0, color=GRIS, lw=0.8)
    ax.set_ylabel("Inflation sur douze mois (%)")
    ax.set_title("Inflation marocaine, janvier 2000 - juin 2025", loc="left", fontsize=11, pad=12)
    fig.tight_layout()
    fig.savefig("figures/01_serie.png")
    plt.close(fig)


def figure_erreurs(erreurs: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    styles = {
        "Naïf (dernière valeur)": (GRIS, "-", "o"),
        "Saisonnier naïf (même mois, an dernier)": ("#64748b", "-", "s"),
        "Moyenne des 12 derniers mois": ("#94a3b8", "--", "^"),
        "Tendance linéaire sur 24 mois": ("#475569", "--", "v"),
        "Holt-Winters (tendance amortie + saisonnalité)": (BLEU, "-", "D"),
        "SARIMA sur l'indice en logarithme": (ORANGE, "-", "P"),
        "AR(1) sur l'inflation": ("#7c3aed", "-", "X"),
    }
    for modele, groupe in erreurs.groupby("modele"):
        couleur, trait, marqueur = styles.get(modele, (ENCRE, "-", "o"))
        ax.plot(groupe["horizon"], groupe["MAE"], trait, marker=marqueur, ms=5,
                color=couleur, lw=1.8, label=modele)
    ax.set_xticks(list(HORIZONS))
    ax.set_xlabel("Horizon de prévision (mois)")
    ax.set_ylabel("Erreur absolue moyenne (points d'inflation)")
    ax.set_title("Erreur de prévision par horizon, backtest sur 60 origines", loc="left", fontsize=11, pad=12)
    ax.legend(frameon=False, fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig("figures/02_erreur_par_horizon.png")
    plt.close(fig)


def figure_exemples(table: pd.DataFrame, exemples: pd.DataFrame) -> None:
    origines = sorted(exemples["origine"].unique())
    fig, axes = plt.subplots(1, len(origines), figsize=(11, 3.8), sharey=True)
    for ax, origine in zip(np.atleast_1d(axes), origines):
        bloc = exemples[exemples["origine"] == origine]
        reel = bloc[bloc["modele"] == bloc["modele"].iloc[0]]
        ax.plot(reel["mois_cible"], reel["reel"], color=ENCRE, lw=2.2, label="Réalisé")
        for modele, couleur in (("Naïf (dernière valeur)", GRIS),
                                ("SARIMA sur l'indice en logarithme", ORANGE)):
            sous = bloc[bloc["modele"] == modele]
            ax.plot(sous["mois_cible"], sous["prevu"], lw=1.6, ls="--", color=couleur,
                    label=modele.split(" (")[0])
        ax.set_title(f"Prévision faite en {origine:%b. %Y}", fontsize=9.5)
        ax.tick_params(axis="x", labelsize=8, rotation=45)
        ax.axhline(0, color=GRIS, lw=0.7)
    np.atleast_1d(axes)[0].set_ylabel("Inflation sur douze mois (%)")
    poignees, etiquettes = np.atleast_1d(axes)[0].get_legend_handles_labels()
    fig.legend(poignees, etiquettes, frameon=False, fontsize=8.5, ncol=3,
               loc="lower center", bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Trois moments différents : avant, pendant et après le choc de 2022",
                 fontsize=11, x=0.01, ha="left", y=0.99)
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    fig.savefig("figures/03_exemples.png")
    plt.close(fig)


def figure_residus(table: pd.DataFrame, ordre: tuple) -> None:
    modele = SARIMAX(np.log(table["indice"]), order=ordre, seasonal_order=(1, 1, 1, 12),
                     trend="n", enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    fig, ax = plt.subplots(figsize=(9.2, 3.4))
    plot_acf(modele.resid[14:], lags=36, ax=ax, color=TEAL, title="")
    ax.set_title("Autocorrélation des résidus du SARIMA", loc="left", fontsize=11, pad=14)
    ax.set_xlabel("Décalage (mois)")
    fig.tight_layout()
    fig.savefig("figures/04_residus.png")
    plt.close(fig)


def figure_saisonnalite(table: pd.DataFrame) -> None:
    profil = table.groupby(table.index.month)["variation_mensuelle"].mean()
    fig, ax = plt.subplots(figsize=(9.2, 3.4))
    ax.bar(profil.index, profil.to_numpy(), color=TEAL, width=0.65)
    ax.axhline(0, color=GRIS, lw=0.8)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"])
    ax.set_ylabel("Variation mensuelle moyenne (%)")
    ax.set_title("Saisonnalité des prix : variation moyenne par mois, 2000-2025", loc="left", fontsize=11, pad=12)
    fig.tight_layout()
    fig.savefig("figures/05_saisonnalite.png")
    plt.close(fig)


# ---------------------------------------------------------------- principal
def main() -> None:
    os.makedirs("figures", exist_ok=True)
    os.makedirs("resultats", exist_ok=True)
    table = pd.read_csv("data/clean/ipc_mensuel.csv", parse_dates=["date"], index_col="date")

    details, exemples, ordre = backtest(table)
    erreurs = tableau_erreurs(details)
    erreurs.to_csv("resultats/erreurs.csv", index=False, sep=";", float_format="%.3f")
    exemples.to_csv("resultats/previsions_exemples.csv", index=False, sep=";", float_format="%.3f")

    pivot = erreurs.pivot(index="modele", columns="horizon", values="MAE").round(2)
    print("\nErreur absolue moyenne (points d'inflation) :")
    print(pivot.to_string())

    simple = ["Naïf (dernière valeur)", "Saisonnier naïf (même mois, an dernier)",
              "Moyenne des 12 derniers mois", "Tendance linéaire sur 24 mois"]
    print("\nMeilleure règle simple par horizon :")
    for horizon in HORIZONS:
        bloc = erreurs[erreurs["horizon"] == horizon]
        meilleure = bloc[bloc["modele"].isin(simple)].sort_values("MAE").iloc[0]
        meilleur = bloc.sort_values("MAE").iloc[0]
        gain = 100 * (1 - meilleur["MAE"] / meilleure["MAE"])
        print(f"  h={horizon:>2} : règle simple {meilleure['modele']} ({meilleure['MAE']:.2f}) | "
              f"meilleur global {meilleur['modele']} ({meilleur['MAE']:.2f}) | gain {gain:+.0f} %")

    # robustesse : mêmes erreurs en retirant les origines du choc 2021-2023
    hors_choc = details[~details["origine"].between("2021-06-01", "2023-12-01")]
    erreurs_hors = tableau_erreurs(hors_choc)
    erreurs_hors.to_csv("resultats/erreurs_hors_choc.csv", index=False, sep=";", float_format="%.3f")
    print("\nHors origines 2021-2023 (erreur absolue moyenne) :")
    print(erreurs_hors.pivot(index="modele", columns="horizon", values="MAE")[list(HORIZONS)].round(2).to_string())

    premiere_origine = table.index[len(table) - 12 - N_ORIGINES]
    figure_serie(table, premiere_origine)
    figure_erreurs(erreurs)
    figure_exemples(table, exemples)
    figure_residus(table, ordre)
    figure_saisonnalite(table)
    print("\nCinq figures écrites dans figures/")


if __name__ == "__main__":
    main()
