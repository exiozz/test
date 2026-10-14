import { metiersAvecPage } from "@/contenu/metiers";

/**
 * Libellés courts pour la barre de navigation : les intitulés complets
 * (« Petite imprimerie & Objets publicitaires ») tiennent sur deux lignes
 * et sont réservés aux titres de page et au pied de page.
 */
const nomsCourts: Record<string, string> = {
  enseignes: "Enseignes",
  signaletique: "Signalétique",
  "covering-marquage-publicitaire": "Covering",
  textiles: "Textiles",
  "imprimerie-objets-publicitaires": "Imprimerie",
  "decoration-interieur": "Décoration",
};

export const navigationMetiers = metiersAvecPage.map((m) => ({
  href: `/${m.slug}`,
  libelle: nomsCourts[m.slug] ?? m.nom,
  libelleComplet: m.nom,
}));

export const navigationPrincipale = [
  ...navigationMetiers,
  { href: "/realisations", libelle: "Réalisations", libelleComplet: "Réalisations" },
];

export const navigationLegale = [
  { href: "/mentions-legales", libelle: "Mentions légales" },
  { href: "/politique-de-confidentialite", libelle: "Politique de confidentialité" },
];
