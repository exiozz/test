/**
 * Modèle de contenu. Ces types sont la frontière avec le CMS : la couche
 * `src/contenu/*` est aujourd'hui alimentée par des fichiers TypeScript et
 * sera remplacée par des requêtes Sanity sans changer les composants.
 */

export type SlugMetier =
  | "enseignes"
  | "signaletique"
  | "covering-marquage-publicitaire"
  | "textiles"
  | "imprimerie-objets-publicitaires"
  | "decoration-interieur"
  | "studio-graphique";

/** Un bloc titré, tel qu'il figure sur l'ancien site. */
export type Bloc = {
  titre: string;
  paragraphes: string[];
  /** Nom (sans extension) de la photo qui accompagnait le bloc sur l'ancien site. */
  media?: string;
};

/** Entrée « Type de… » ou « Avantage » : un intitulé et un texte. */
export type Entree = {
  titre: string;
  texte: string;
};

/**
 * Le développement long placé sous « Plus d'informations » sur l'ancien
 * site (bloc repliable). Conservé tel quel, repliable aussi ici.
 */
export type Complement = {
  titre: string;
  introduction: string[];
  titreTypes: string | null;
  types: Bloc[];
  titreAvantages: string | null;
  avantages: Entree[];
  conclusion: string | null;
};

export type Metier = {
  slug: SlugMetier;
  /** Libellé du menu, verbatim de l'ancien site. */
  nom: string;
  /** Titre de page (H1), verbatim. */
  titre: string;
  /** Phrase d'accroche sous le titre, verbatim. Null si l'ancienne page n'en avait pas. */
  accroche: string | null;
  introduction: string[];
  blocs: Bloc[];
  /** Entrées courtes « Les différentes enseignes », techniques textiles… */
  entrees: { titre: string | null; chapo?: string; liste: Entree[]; conclusion?: string } | null;
  complement: Complement | null;
  /** Lien externe cité dans le texte (catalogue d'objets publicitaires). */
  lienExterne: { libelle: string; url: string } | null;
  /** Numéro d'ordre dans la navigation et l'index de l'accueil. */
  ordre: number;
  /** Méta-description rédigée pour la refonte (pas un texte du client). */
  description: string;
};

export type Horaire = { jours: string; heures: string };

export type Reseau = { nom: string; url: string };
