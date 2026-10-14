import { existsSync } from "node:fs";
import path from "node:path";
import { descriptions } from "@/contenu/medias-descriptions";
import { inventaire, type EntreeMedia, type RoleMedia } from "@/contenu/medias";
import type { SlugMetier } from "@/contenu/types";

/** Ce dont un composant a besoin pour afficher une photo. */
export type Media = {
  nom: string;
  src: string;
  largeur: number;
  hauteur: number;
  format: EntreeMedia["format"];
  alt: string;
  /** L'image vient-elle du disque (rapatriée) ou de l'ancien site ? */
  locale: boolean;
};

const dossierLocal = path.join(process.cwd(), "public", "medias");

const generiques: Record<EntreeMedia["metier"], string> = {
  accueil: "Réalisation Access Pub Com",
  identite: "Access Pub Com",
  enseignes: "Enseigne réalisée par Access Pub Com",
  signaletique: "Signalétique réalisée par Access Pub Com",
  "covering-marquage-publicitaire": "Covering ou marquage publicitaire réalisé par Access Pub Com",
  textiles: "Textile personnalisé par Access Pub Com",
  "imprimerie-objets-publicitaires": "Impression ou objet publicitaire réalisé par Access Pub Com",
  "decoration-interieur": "Décoration d'intérieur réalisée par Access Pub Com",
  "studio-graphique": "Création du studio graphique Access Pub Com",
};

const parNom = new Map(inventaire.map((e) => [e.nom, e]));

/**
 * Résout une entrée de l'inventaire vers une image affichable.
 * Priorité au fichier rapatrié dans public/medias (voir `npm run medias`),
 * sinon l'original sur l'ancien site, optimisé à la volée par next/image.
 */
export function media(nom: string): Media | null {
  const entree = parNom.get(nom);
  if (!entree) return null;

  const extension = entree.role === "logo" ? "png" : "webp";
  const locale = existsSync(path.join(dossierLocal, `${entree.nom}.${extension}`));
  if (!locale && entree.exclu) return null;

  return {
    nom: entree.nom,
    src: locale ? `/medias/${entree.nom}.${extension}` : entree.source,
    largeur: entree.largeur,
    hauteur: entree.hauteur,
    format: entree.format,
    alt: descriptions[entree.nom] ?? generiques[entree.metier],
    locale,
  };
}

export function medias(noms: string[]): Media[] {
  return noms.map(media).filter((m): m is Media => m !== null);
}

/** Toutes les photos d'un métier pour un rôle donné, dans l'ordre d'origine. */
export function mediasDuMetier(
  metier: SlugMetier | "accueil",
  role?: RoleMedia,
): Media[] {
  return inventaire
    .filter((e) => e.metier === metier && (role ? e.role === role : e.role !== "logo"))
    .sort((a, b) => a.ordre - b.ordre)
    .map((e) => media(e.nom))
    .filter((m): m is Media => m !== null);
}
