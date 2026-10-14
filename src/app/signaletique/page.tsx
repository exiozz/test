import { notFound } from "next/navigation";
import { PageMetier } from "@/composants/PageMetier";
import { getMetier } from "@/contenu/source";
import { metierParSlug } from "@/contenu/metiers";
import { metadonnees } from "@/lib/seo";

const slug = "signaletique";
const local = metierParSlug(slug)!;

export const metadata = metadonnees({
  titre: local.titre,
  description: local.description,
  chemin: `/${slug}`,
});

export default async function Page() {
  const metier = await getMetier(slug);
  if (!metier) notFound();
  return <PageMetier metier={metier} />;
}
