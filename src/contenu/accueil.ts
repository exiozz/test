/**
 * Textes de la page d'accueil, repris mot pour mot de l'ancien site
 * (relevé du 17/09/2026).
 */
export const accueil = {
  hero: {
    titre: "ACCESS PUB COM",
    baseline: "Votre solution en communication visuelle.",
    bouton: "Contactez-nous",
  },
  quiSommesNous: {
    titre: "Qui sommes nous ?",
    paragraphes: [
      "Chez Access Pub Com, nous sommes spécialisés dans la création et la réalisation de votre communication visuelle !",
      "Basée à Servon-sur-Vilaine (35), nos bureaux et atelier vous accueillent pour concrétiser vos projets.",
      "Notre équipe passionnée et expérimentée collabore étroitement avec vous pour donner vie à vos idées et valoriser votre entreprise.",
    ],
  },
  devises: {
    titre: "Nos devises",
    liste: [
      {
        titre: "Excellence",
        texte:
          "Chez Access Pub Com, nous visons l’excellence à chaque projet, offrant des solutions de communication visuelle de qualité supérieure. Notre passion pour l’innovation garantit des rendus qui surpassent les attentes.",
        media: "img_7895",
      },
      {
        titre: "Professionnalisme",
        texte:
          "Le professionnalisme est notre priorité. Nous assurons une communication claire et un respect rigoureux des délais, bâtissant des relations de confiance avec nos clients tout au long du processus.",
        media: "img_8253",
      },
      {
        titre: "Expertise",
        texte:
          "Avec une vaste expérience dans la communication visuelle, Access Pub Com propose des solutions sur mesure en enseignes, signalétiques… Notre expertise nous permet de rester à la pointe des tendances pour des créations percutantes.",
        media: "img_3919",
      },
    ],
  },
  /** Vignette de chaque métier sur l'ancien accueil, par nom de fichier. */
  vignettes: {
    enseignes: "image00007-edited",
    signaletique: "image00040",
    "covering-marquage-publicitaire": "img_9232",
    textiles: "image00031-edited",
    "imprimerie-objets-publicitaires": "img_0623-2-edited",
    "decoration-interieur": "image00055-edited",
    "studio-graphique": "img_3299",
  } as Record<string, string>,
};
