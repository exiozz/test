import { notFound } from "next/navigation";
import { PageMetier } from "@/composants/PageMetier";
import { getMetier } from "@/contenu/source";
import { metierParSlug } from "@/contenu/metiers";
import { mediasDuMetier } from "@/lib/medias";
import { metadonnees } from "@/lib/seo";

const slug = "imprimerie-objets-publicitaires";
const local = metierParSlug(slug)!;

export const metadata = metadonnees({
  titre: local.titre,
  description: local.description,
  chemin: `/${slug}`,
});

export default async function Page() {
  const metier = await getMetier(slug);
  if (!metier) notFound();
  // Les deux photos de couverture de l'ancienne page illustrent désormais
  // leurs blocs : la première photo de galerie ouvre la page.
  const couverture = mediasDuMetier(slug, "galerie")[0] ?? null;
  return <PageMetier metier={metier} couverture={couverture} />;
}
