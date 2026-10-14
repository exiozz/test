import { notFound } from "next/navigation";
import { PageMetier } from "@/composants/PageMetier";
import { getMetier } from "@/contenu/source";
import { metierParSlug } from "@/contenu/metiers";
import { mediasDuMetier } from "@/lib/medias";
import { metadonnees } from "@/lib/seo";

const slug = "decoration-interieur";
const local = metierParSlug(slug)!;

export const metadata = metadonnees({
  titre: local.titre,
  description: local.description,
  chemin: `/${slug}`,
});

export default async function Page() {
  const metier = await getMetier(slug);
  if (!metier) notFound();
  // L'ancien site n'avait pas de photo de couverture pour ce métier : la
  // première photo de la galerie ouvre la page, le gabarit la retire de la
  // galerie.
  const couverture = mediasDuMetier(slug, "galerie")[0] ?? null;
  return <PageMetier metier={metier} couverture={couverture} />;
}
