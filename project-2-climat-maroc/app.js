/* Tableau de bord climat — logique d'affichage et recalcul des tendances.
   Les statistiques sont recalculées dans le navigateur (pente de Sen et
   Mann-Kendall) pour que la période choisie s'applique partout. */

const SAISONS = ["Hiver", "Printemps", "Ete", "Automne"];
const NOMS_SAISONS = { Hiver: "Hiver", Printemps: "Printemps", Ete: "Été", Automne: "Automne" };
const COULEUR_TEAL = "#0f766e";
const COULEUR_ORANGE = "#c2410c";
const COULEUR_GRIS = "#94a3b8";
const COULEUR_ENCRE = "#14212b";

const etat = {
  donnees: null,
  selection: "national",
  debut: 1982,
  fin: 2024,
  graphiques: {},
  marqueurs: {},
  carte: null,
};

/* ---------- Formatage ---------- */

function nombre(valeur, decimales = 2) {
  if (valeur === null || valeur === undefined || Number.isNaN(valeur)) return "—";
  return valeur.toFixed(decimales).replace(".", ",").replace("-", "−");
}

function signe(valeur, decimales = 2) {
  if (valeur === null || valeur === undefined || Number.isNaN(valeur)) return "—";
  const texte = nombre(Math.abs(valeur), decimales);
  return (valeur > 0 ? "+" : valeur < 0 ? "−" : "") + texte;
}

function formaterP(p) {
  if (p === null || p === undefined || Number.isNaN(p)) return "—";
  if (p < 0.0001) return "< 0,0001";
  return nombre(p, 3);
}

function valeurTendance(ligne) {
  return ligne.moyenne !== undefined && ligne.moyenne !== null ? ligne.moyenne : ligne.anomalie;
}

/* ---------- Statistiques ---------- */

function penteSen(points) {
  const pentes = [];
  for (let i = 0; i < points.length; i += 1) {
    for (let j = i + 1; j < points.length; j += 1) {
      const dx = points[j][0] - points[i][0];
      if (dx !== 0) pentes.push((points[j][1] - points[i][1]) / dx);
    }
  }
  if (!pentes.length) return null;
  pentes.sort((a, b) => a - b);
  const n = pentes.length;
  return n % 2 ? pentes[(n - 1) / 2] : (pentes[n / 2 - 1] + pentes[n / 2]) / 2;
}

function fonctionErreur(x) {
  const signeX = x < 0 ? -1 : 1;
  const a = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * a);
  const y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a);
  return signeX * y;
}

function loiNormale(z) {
  return 0.5 * (1 + fonctionErreur(z / Math.SQRT2));
}

function pValueMannKendall(points) {
  const n = points.length;
  if (n < 10) return null;
  let S = 0;
  for (let i = 0; i < n; i += 1) {
    for (let j = i + 1; j < n; j += 1) S += Math.sign(points[j][1] - points[i][1]);
  }
  const occurrences = new Map();
  points.forEach((p) => occurrences.set(p[1], (occurrences.get(p[1]) || 0) + 1));
  let correction = 0;
  occurrences.forEach((compte) => {
    if (compte > 1) correction += compte * (compte - 1) * (2 * compte + 5);
  });
  const variance = (n * (n - 1) * (2 * n + 5) - correction) / 18;
  if (variance <= 0) return 1;
  const z = S > 0 ? (S - 1) / Math.sqrt(variance) : S < 0 ? (S + 1) / Math.sqrt(variance) : 0;
  return 2 * (1 - loiNormale(Math.abs(z)));
}

function tendance(points) {
  if (points.length < 10) return { pente: null, ciBas: null, ciHaut: null, p: null, n: points.length };
  const pente = penteSen(points);
  const p = pValueMannKendall(points);
  const n = points.length;
  let ciBas = null;
  let ciHaut = null;
  const pentes = [];
  for (let i = 0; i < n; i += 1) {
    for (let j = i + 1; j < n; j += 1) {
      const dx = points[j][0] - points[i][0];
      if (dx !== 0) pentes.push((points[j][1] - points[i][1]) / dx);
    }
  }
  pentes.sort((a, b) => a - b);
  const N = pentes.length;
  const C = 1.96 * Math.sqrt((n * (n - 1) * (2 * n + 5)) / 18);
  const m1 = Math.floor((N - C) / 2);
  const m2 = Math.ceil((N + C) / 2);
  if (N > 2 && m1 >= 0 && m2 < N) {
    ciBas = pentes[m1];
    ciHaut = pentes[m2];
  }
  return { pente, ciBas, ciHaut, p, n };
}

/* ---------- Accès aux séries ---------- */

function stationCourante() {
  if (etat.selection === "national") return null;
  return etat.donnees.stations.find((s) => s.id === etat.selection) || null;
}

function serieBrute() {
  const station = stationCourante();
  if (station) return station.serie;
  return etat.donnees.national;
}

function serieFenetre() {
  return serieBrute().filter((ligne) => ligne.annee >= etat.debut && ligne.annee <= etat.fin);
}

function nomSelection() {
  const station = stationCourante();
  return station ? station.ville : "Tout le Maroc";
}

/* ---------- Indicateurs ---------- */

function mettreAJourIndicateurs() {
  const fenetre = serieFenetre();
  const pointsAnomalie = fenetre.filter((l) => valeurTendance(l) !== null).map((l) => [l.annee, valeurTendance(l)]);
  const stats = tendance(pointsAnomalie);

  document.getElementById("kpi-tendance").textContent = stats.pente === null
    ? "—"
    : `${signe(stats.pente * 10, 2)} °C`;
  document.getElementById("kpi-tendance-detail").textContent = stats.pente === null
    ? "Pas assez d'années"
    : `par décennie · IC 95 % [${signe(stats.ciBas * 10, 2)} ; ${signe(stats.ciHaut * 10, 2)}]`;

  const plusChaude = pointsAnomalie.reduce((a, b) => (b[1] > a[1] ? b : a), pointsAnomalie[0] || [null, null]);
  document.getElementById("kpi-annee").textContent = plusChaude[0] || "—";
  document.getElementById("kpi-annee-detail").textContent = plusChaude[0]
    ? `${signe(plusChaude[1], 2)} °C par rapport à 1982-2011`
    : "—";

  const avecChauds = fenetre.filter((l) => l.part_chauds !== null);
  const fin = avecChauds.slice(-10);
  const debut = avecChauds.slice(0, 10);
  const moyenne = (liste) => (liste.length ? liste.reduce((s, l) => s + l.part_chauds, 0) / liste.length : null);
  const mFin = moyenne(fin);
  const mDebut = moyenne(debut);
  document.getElementById("kpi-chauds").textContent = mFin === null ? "—" : `${nombre(mFin, 1)} %`;
  document.getElementById("kpi-chauds-detail").textContent = mFin === null
    ? "—"
    : `des jours, contre ${nombre(mDebut, 1)} % au début de la période`;

  const significatives = etat.donnees.stations.filter((s) => {
    const points = s.serie
      .filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && valeurTendance(l) !== null)
      .map((l) => [l.annee, valeurTendance(l)]);
    const st = tendance(points);
    return st.p !== null && st.p < 0.05;
  }).length;
  document.getElementById("kpi-significatif").textContent = `${significatives} / 8`;
  document.getElementById("kpi-significatif-detail").textContent = "p-value de Mann-Kendall < 0,05";
}

/* ---------- Fiche station ---------- */

function mettreAJourFiche() {
  const station = stationCourante();
  const cible = document.getElementById("fiche-station");
  if (!station) {
    const annees = serieFenetre().filter((l) => l.anomalie !== null).length;
    cible.innerHTML = `
      <p class="nom">Moyenne des huit stations</p>
      <p class="zone">Chaque station est d'abord ramenée à sa propre moyenne 1982-2011, puis les huit sont moyennées à parts égales.</p>
      <p>Années complètes dans la fenêtre : <strong>${annees}</strong></p>`;
    return;
  }
  const annees = station.serie.filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && l.anomalie !== null).length;
  cible.innerHTML = `
    <p class="nom">${station.ville} — ${station.station}</p>
    <p class="zone">${station.zone} · ${station.altitude} m · ${station.latitude.toFixed(2).replace(".", ",")}° N, ${Math.abs(station.longitude).toFixed(2).replace(".", ",")}° O</p>
    <p>Seuil de chaleur extrême (95<sup>e</sup> percentile 1982-2011) : <strong>${nombre(station.seuil_p95, 1)} °C</strong></p>
    <p>Température moyenne de référence : <strong>${nombre(station.moyenne_reference, 1)} °C</strong></p>
    <p>Années complètes dans la fenêtre : <strong>${annees}</strong> sur ${station.annees_valides} disponibles</p>`;
}

/* ---------- Graphiques ---------- */

function detruireGraphique(cle) {
  if (etat.graphiques[cle]) {
    etat.graphiques[cle].destroy();
    delete etat.graphiques[cle];
  }
}

function graphiquePrincipal() {
  const fenetre = serieFenetre();
  const etiquettes = fenetre.map((l) => l.annee);
  const valeurs = fenetre.map((l) => l.anomalie);
  const points = fenetre.filter((l) => valeurTendance(l) !== null).map((l) => [l.annee, valeurTendance(l)]);
  const stats = tendance(points);

  let droite = etiquettes.map(() => null);
  if (stats.pente !== null && points.length > 1) {
    const milieu = points.reduce((s, p) => s + p[0], 0) / points.length;
    const ordonnee = points.reduce((s, p) => s + (p[1] - stats.pente * (p[0] - milieu)), 0) / points.length;
    droite = etiquettes.map((annee) => ordonnee + stats.pente * (annee - milieu));
  }

  document.getElementById("titre-principal").textContent = `Écart annuel de température — ${nomSelection()}`;

  detruireGraphique("principal");
  etat.graphiques.principal = new Chart(document.getElementById("graphique-principal"), {
    type: "bar",
    data: {
      labels: etiquettes,
      datasets: [
        {
          label: "Écart annuel",
          data: valeurs,
          backgroundColor: valeurs.map((v) => (v === null ? COULEUR_GRIS : v >= 0 ? COULEUR_ORANGE : "#3b82f6")),
          borderWidth: 0,
          order: 2,
        },
        {
          type: "line",
          label: "Tendance de Sen",
          data: droite,
          borderColor: COULEUR_ENCRE,
          borderWidth: 2,
          borderDash: [6, 4],
          pointRadius: 0,
          fill: false,
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label} : ${signe(ctx.parsed.y, 2)} °C`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { maxTicksLimit: 12, autoSkip: true },
        },
        y: {
          grid: { color: "#eef2f4" },
          title: { display: true, text: "Écart à la moyenne 1982-2011 (°C)" },
          ticks: { callback: (v) => signe(v, 1) },
        },
      },
    },
  });
}

function graphiqueChauds() {
  const fenetre = serieFenetre().filter((l) => l.part_chauds !== null);
  const etiquettes = fenetre.map((l) => l.annee);
  const valeurs = fenetre.map((l) => l.part_chauds);
  const points = fenetre.map((l) => [l.annee, l.part_chauds]);
  const stats = tendance(points);

  let droite = etiquettes.map(() => null);
  if (stats.pente !== null && points.length > 1) {
    const milieu = points.reduce((s, p) => s + p[0], 0) / points.length;
    const ordonnee = points.reduce((s, p) => s + (p[1] - stats.pente * (p[0] - milieu)), 0) / points.length;
    droite = etiquettes.map((annee) => ordonnee + stats.pente * (annee - milieu));
  }

  detruireGraphique("chauds");
  etat.graphiques.chauds = new Chart(document.getElementById("graphique-chauds"), {
    type: "line",
    data: {
      labels: etiquettes,
      datasets: [
        {
          label: "Part des jours extrêmes",
          data: valeurs,
          borderColor: COULEUR_ORANGE,
          backgroundColor: "rgba(194, 65, 12, 0.12)",
          fill: true,
          tension: 0.25,
          pointRadius: 0,
          borderWidth: 2,
        },
        {
          label: "Tendance de Sen",
          data: droite,
          borderColor: COULEUR_ENCRE,
          borderDash: [6, 4],
          borderWidth: 2,
          pointRadius: 0,
          fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: { label: (ctx) => `${ctx.dataset.label} : ${nombre(ctx.parsed.y, 1)} %` },
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { maxTicksLimit: 8, autoSkip: true } },
        y: {
          beginAtZero: true,
          grid: { color: "#eef2f4" },
          title: { display: true, text: "% des jours de l'année" },
          ticks: { callback: (v) => `${nombre(v, 0)} %` },
        },
      },
    },
  });
}

function graphiqueSaisons() {
  const station = stationCourante();
  const valeurs = SAISONS.map((saison) => {
    if (station) {
      const points = station.serie
        .filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && l.saisons[saison] !== null)
        .map((l) => [l.annee, l.saisons[saison]]);
      const st = tendance(points);
      return st.pente === null ? null : st.pente * 10;
    }
    const pentes = etat.donnees.stations.map((s) => {
      const points = s.serie
        .filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && l.saisons[saison] !== null)
        .map((l) => [l.annee, l.saisons[saison]]);
      const st = tendance(points);
      return st.pente;
    }).filter((v) => v !== null);
    return pentes.length ? (pentes.reduce((a, b) => a + b, 0) / pentes.length) * 10 : null;
  });

  detruireGraphique("saisons");
  etat.graphiques.saisons = new Chart(document.getElementById("graphique-saisons"), {
    type: "bar",
    data: {
      labels: SAISONS.map((s) => NOMS_SAISONS[s]),
      datasets: [
        {
          label: "°C par décennie",
          data: valeurs,
          backgroundColor: valeurs.map((v) => (v === null ? COULEUR_GRIS : v > 0.7 ? "#9a3412" : v > 0.45 ? COULEUR_ORANGE : "#fb923c")),
          borderRadius: 6,
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (ctx) => `${signe(ctx.parsed.y, 2)} °C par décennie` } },
      },
      scales: {
        x: { grid: { display: false } },
        y: {
          grid: { color: "#eef2f4" },
          title: { display: true, text: "°C par décennie" },
          ticks: { callback: (v) => signe(v, 1) },
        },
      },
    },
  });
}

/* ---------- Carte ---------- */

function couleurTendance(valeur, min, max) {
  if (valeur === null) return COULEUR_GRIS;
  const t = Math.max(0, Math.min(1, (valeur - min) / (max - min || 1)));
  const paliers = [
    [253, 230, 138],
    [251, 146, 60],
    [154, 52, 18],
  ];
  const position = t * (paliers.length - 1);
  const i = Math.min(paliers.length - 2, Math.floor(position));
  const f = position - i;
  const melange = paliers[i].map((c, k) => Math.round(c + (paliers[i + 1][k] - c) * f));
  return `rgb(${melange.join(",")})`;
}

function tendancesFenetre() {
  const valeurs = etat.donnees.stations.map((s) => {
    const points = s.serie
      .filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && valeurTendance(l) !== null)
      .map((l) => [l.annee, valeurTendance(l)]);
    return { id: s.id, stats: tendance(points) };
  });
  const pentes = valeurs.map((v) => v.stats.pente).filter((v) => v !== null);
  return { valeurs, min: Math.min(...pentes), max: Math.max(...pentes) };
}

function mettreAJourCarte() {
  const { valeurs, min, max } = tendancesFenetre();
  valeurs.forEach(({ id, stats }) => {
    const marqueur = etat.marqueurs[id];
    if (!marqueur) return;
    const actif = etat.selection === id;
    marqueur.setStyle({
      fillColor: couleurTendance(stats.pente, min, max),
      radius: actif ? 13 : 9,
      color: actif ? COULEUR_ENCRE : "#ffffff",
      weight: actif ? 3 : 2,
    });
    marqueur.setPopupContent(
      `<strong>${etat.donnees.stations.find((s) => s.id === id).ville}</strong><br>`
      + `${signe((stats.pente || 0) * 10, 2)} °C par décennie<br>`
      + `<span style="color:#5b6b78">p = ${formaterP(stats.p)}</span>`
    );
  });
  const legende = document.getElementById("legende-carte");
  legende.innerHTML = `<span>${nombre(min * 10, 2)} °C/décennie</span><span class="echelle-couleurs"></span><span>${nombre(max * 10, 2)} °C/décennie</span>`;
}

function initialiserCarte() {
  const carte = L.map("carte", { scrollWheelZoom: false, attributionControl: true });
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 11,
    attribution: "&copy; OpenStreetMap",
  }).addTo(carte);

  const positions = [];
  etat.donnees.stations.forEach((station) => {
    const marqueur = L.circleMarker([station.latitude, station.longitude], {
      radius: 9,
      color: "#ffffff",
      weight: 2,
      fillColor: COULEUR_ORANGE,
      fillOpacity: 0.95,
    }).addTo(carte);
    marqueur.on("click", () => {
      etat.selection = station.id;
      document.getElementById("selecteur-station").value = station.id;
      rafraichir();
    });
    etat.marqueurs[station.id] = marqueur;
    positions.push([station.latitude, station.longitude]);
  });

  carte.fitBounds([[27.4, -13.4], [36.1, -0.9]], { padding: [8, 8] });
  etat.carte = carte;
}

/* ---------- Tableau ---------- */

function mettreAJourTableau() {
  const { valeurs } = tendancesFenetre();
  const lignes = etat.donnees.stations
    .map((station) => {
      const stats = valeurs.find((v) => v.id === station.id).stats;
      const chauds = station.serie.filter((l) => l.annee >= etat.debut && l.annee <= etat.fin && l.part_chauds !== null);
      const fin = chauds.slice(-10);
      const moyenne = fin.length ? fin.reduce((s, l) => s + l.part_chauds, 0) / fin.length : null;
      return { station, stats, moyenne };
    })
    .sort((a, b) => (b.stats.pente || 0) - (a.stats.pente || 0));

  const corps = document.querySelector("#tableau-stations tbody");
  corps.innerHTML = lignes.map(({ station, stats, moyenne }) => {
    const significatif = stats.p !== null && stats.p < 0.05;
    const actif = etat.selection === station.id ? " class=\"actif\"" : "";
    return `<tr data-id="${station.id}"${actif}>
      <td><span class="pastille${significatif ? "" : " non-significatif"}"></span>${station.ville}</td>
      <td class="num">${station.altitude} m</td>
      <td class="num">${signe(stats.pente * 10, 2)}</td>
      <td class="num">[${signe(stats.ciBas * 10, 2)} ; ${signe(stats.ciHaut * 10, 2)}]</td>
      <td class="num">${formaterP(stats.p)}</td>
      <td class="num">${moyenne === null ? "—" : `${nombre(moyenne, 1)} %`}</td>
    </tr>`;
  }).join("");

  corps.querySelectorAll("tr").forEach((ligne) => {
    ligne.addEventListener("click", () => {
      etat.selection = ligne.dataset.id;
      document.getElementById("selecteur-station").value = etat.selection;
      rafraichir();
    });
  });
}

/* ---------- Coordination ---------- */

function rafraichir() {
  document.getElementById("valeur-debut").textContent = etat.debut;
  document.getElementById("valeur-fin").textContent = etat.fin;
  const annees = etat.fin - etat.debut + 1;
  document.getElementById("note-fenetre").textContent = `${annees} années sélectionnées (${etat.debut}-${etat.fin}).`;
  mettreAJourIndicateurs();
  mettreAJourFiche();
  graphiquePrincipal();
  graphiqueChauds();
  graphiqueSaisons();
  mettreAJourCarte();
  mettreAJourTableau();
}

function initialiserControles() {
  const selecteur = document.getElementById("selecteur-station");
  const options = etat.donnees.stations
    .slice()
    .sort((a, b) => a.ville.localeCompare(b.ville, "fr"))
    .map((s) => `<option value="${s.id}">${s.ville}</option>`)
    .join("");
  selecteur.innerHTML = `<option value="national">Tout le Maroc (moyenne des 8 stations)</option>${options}`;
  selecteur.addEventListener("change", () => {
    etat.selection = selecteur.value;
    rafraichir();
  });

  const debut = document.getElementById("debut");
  const fin = document.getElementById("fin");
  const bornes = etat.donnees.meta.periode;
  [debut, fin].forEach((input) => {
    input.min = bornes[0];
    input.max = bornes[1];
  });
  debut.value = bornes[0];
  fin.value = bornes[1];

  debut.addEventListener("input", () => {
    etat.debut = Math.min(Number(debut.value), etat.fin - 9);
    debut.value = etat.debut;
    rafraichir();
  });
  fin.addEventListener("input", () => {
    etat.fin = Math.max(Number(fin.value), etat.debut + 9);
    fin.value = etat.fin;
    rafraichir();
  });

  document.getElementById("reinitialiser").addEventListener("click", () => {
    etat.debut = bornes[0];
    etat.fin = bornes[1];
    debut.value = etat.debut;
    fin.value = etat.fin;
    rafraichir();
  });
}

async function demarrer() {
  const reponse = await fetch("donnees.json");
  etat.donnees = await reponse.json();
  etat.debut = etat.donnees.meta.periode[0];
  etat.fin = etat.donnees.meta.periode[1];
  initialiserCarte();
  initialiserControles();
  rafraichir();
  setTimeout(() => etat.carte.invalidateSize(), 250);
}

demarrer().catch((erreur) => {
  document.querySelector("main").insertAdjacentHTML(
    "afterbegin",
    `<p style="color:#b91c1c">Impossible de charger les données (${erreur.message}).</p>`
  );
});
