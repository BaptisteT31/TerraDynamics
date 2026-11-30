const fr = {
  explorer: "Explorateur climatique", local: "Données locales", title: "Température de l’air",
  intro: "Moyennes mensuelles à 2 m du sol", annualIntro: "Moyennes annuelles à 2 m du sol", projection: "Projection CMIP6", dataset: "Jeu de données",
  experiment: "Scénario climatique", period: "Fréquence",
  annual: "Annuel", monthlyPeriod: "Mensuel", annualMean: "Moyenne annuelle",
  annualSeries: "Série annuelle", timelineAnnual: "Année de projection",
  annualMethod: "La moyenne annuelle pondère les douze mois par leur durée.",
  globe: "Globe 3D", flat: "Carte 2D", outline: "Côtes", loading: "Chargement de la carte…",
  loadingData: "Chargement des données…", loadingSeries: "Lecture de la maille…",
  failed: "Le produit climatique est indisponible. Préparez les données, puis relancez TerraDynamics.",
  mapUnavailable: "Le globe 3D est indisponible sur cet appareil. La carte 2D est active.",
  flatUnavailable: "La carte locale n’a pas pu être chargée.", seriesFailed: "Lecture de la série impossible.",
  enterCoordinates: "Saisir les coordonnées", showCoordinates: "Afficher",
  mapLabel: "Température mondiale. Cliquez sur la carte pour interroger une maille.",
  help: "Cliquez sur la carte pour interroger une maille", selected: "Point sélectionné",
  outsideGrid: "Point hors des limites de la grille publiée", coverage: "Couverture de la grille",
  native: "Centre de la maille native", location: "La Rochelle–La Pallice",
  global: "Moyenne mondiale", globalCovered: "Moyenne sur la grille", monthly: "Série mensuelle", source: "Données et méthode",
  model: "Modèle", grid: "Grille native", nominal: "Résolution nominale",
  member: "Membre", calendar: "Calendrier", version: "Version source", license: "Licence CMIP6",
  image: "Résolution de l’image", download: "Télécharger le manifeste",
  method: "Le point renvoie la valeur de la maille qui le contient. La moyenne mondiale pondère les mailles par leur aire.",
  legend: "Température de l’air (°C)", timeline: "Mois de projection", play: "Lire", pause: "Mettre en pause",
  zoomIn: "Zoom avant", zoomOut: "Zoom arrière", reset: "Recentrer",
  literature: "Publication du modèle",
};

const en: typeof fr = {
  explorer: "Climate explorer", local: "Local data", title: "Air temperature",
  intro: "Monthly means 2 m above the surface", annualIntro: "Annual means 2 m above the surface", projection: "CMIP6 projection", dataset: "Dataset",
  experiment: "Climate scenario", period: "Frequency",
  annual: "Annual", monthlyPeriod: "Monthly", annualMean: "Annual mean",
  annualSeries: "Annual series", timelineAnnual: "Projection year",
  annualMethod: "The annual mean weights the twelve months by their duration.",
  globe: "3D globe", flat: "2D map", outline: "Coastlines", loading: "Loading the map…",
  loadingData: "Loading the data…", loadingSeries: "Reading the grid cell…",
  failed: "The climate product is unavailable. Prepare the data and restart TerraDynamics.",
  mapUnavailable: "The 3D globe is unavailable on this device. The 2D map is active.",
  flatUnavailable: "The local map could not be loaded.", seriesFailed: "Could not read the time series.",
  enterCoordinates: "Enter coordinates", showCoordinates: "Show",
  mapLabel: "Global temperature. Click the map to inspect a grid cell.",
  help: "Click the map to inspect a grid cell", selected: "Selected point",
  outsideGrid: "Point outside the published grid bounds", coverage: "Grid coverage",
  native: "Native grid cell centre", location: "La Rochelle–La Pallice",
  global: "Global mean", globalCovered: "Mean over grid", monthly: "Monthly series", source: "Data and method",
  model: "Model", grid: "Native grid", nominal: "Nominal resolution",
  member: "Member", calendar: "Calendar", version: "Source version", license: "CMIP6 licence",
  image: "Image resolution", download: "Download manifest",
  method: "A point returns the value of its containing grid cell. The global mean is weighted by cell area.",
  legend: "Air temperature (°C)", timeline: "Projection month", play: "Play", pause: "Pause",
  zoomIn: "Zoom in", zoomOut: "Zoom out", reset: "Recenter",
  literature: "Model publication",
};

export type Language = "fr" | "en";
export const copy = { fr, en };

export function monthLabel(id: string, language: Language, format: "short" | "long" = "long") {
  return new Intl.DateTimeFormat(language, { month: format, timeZone: "UTC" })
    .format(new Date(id + "-01T00:00:00Z"));
}
