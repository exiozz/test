/**
 * Point d'accès unique au contenu.
 *
 * Chaque fonction interroge Sanity si le projet est configuré, et sert sinon
 * les fichiers de `src/contenu`. Les pages n'ont donc rien à changer le jour
 * du branchement : il suffit de renseigner NEXT_PUBLIC_SANITY_PROJECT_ID.
 */
import { interroger } from "@/lib/sanity/client";
import { requeteMetier, requeteMetiers, requeteParametres } from "@/lib/sanity/requetes";
import { entreprise } from "./entreprise";
import { metiers as metiersLocaux } from "./metiers";
import type { Horaire, Metier, Reseau } from "./types";

export async function getMetiers(): Promise<Metier[]> {
  return interroger<Metier[]>(requeteMetiers, metiersLocaux);
}

export async function getMetier(slug: string): Promise<Metier | undefined> {
  const repli = metiersLocaux.find((m) => m.slug === slug);
  const resultat = await interroger<Metier | null>(requeteMetier, repli ?? null, { slug });
  return resultat ?? undefined;
}

type Parametres = {
  horaires: Horaire[] | null;
  reseaux: Reseau[];
  telephones: { libelle: string; affichage: string; tel: string }[];
};

const parametresLocaux: Parametres = {
  horaires: entreprise.horaires,
  reseaux: [...entreprise.reseaux],
  telephones: [...entreprise.telephones],
};

/**
 * Coordonnées : la partie stable vient de `entreprise.ts`, la partie que le
 * client doit pouvoir modifier seul (horaires, réseaux, numéros) du CMS.
 */
export async function getParametres() {
  const depuisCms = await interroger<Parametres | null>(requeteParametres, parametresLocaux);
  const p = depuisCms ?? parametresLocaux;
  return {
    ...entreprise,
    horaires: p.horaires ?? entreprise.horaires,
    reseaux: p.reseaux?.length ? p.reseaux : entreprise.reseaux,
    telephones: p.telephones?.length ? p.telephones : entreprise.telephones,
  };
}
