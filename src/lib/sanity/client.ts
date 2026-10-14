import { createClient, type SanityClient } from "@sanity/client";

const projectId = process.env.NEXT_PUBLIC_SANITY_PROJECT_ID;
const dataset = process.env.NEXT_PUBLIC_SANITY_DATASET ?? "production";
const apiVersion = process.env.NEXT_PUBLIC_SANITY_API_VERSION ?? "2024-10-01";

/**
 * Client Sanity, ou `null` tant que le projet n'est pas configuré.
 * Tant qu'il vaut null, la couche de contenu sert les fichiers de `src/contenu`.
 */
export const sanity: SanityClient | null = projectId
  ? createClient({ projectId, dataset, apiVersion, useCdn: true, perspective: "published" })
  : null;

export const cmsActif = sanity !== null;

/** Exécute une requête GROQ, ou renvoie le repli si le CMS n'est pas branché. */
export async function interroger<T>(
  requete: string,
  repli: T,
  params: Record<string, unknown> = {},
): Promise<T> {
  if (!sanity) return repli;
  try {
    const resultat = await sanity.fetch<T>(requete, params, { next: { revalidate: 3600 } });
    // Une réponse vide côté CMS ne doit pas effacer le contenu déjà en ligne.
    if (resultat === null || resultat === undefined) return repli;
    if (Array.isArray(resultat) && resultat.length === 0) return repli;
    return resultat;
  } catch (e) {
    console.error("[sanity] requête en échec, repli sur le contenu local", e);
    return repli;
  }
}
