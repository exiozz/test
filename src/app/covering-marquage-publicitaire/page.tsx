import { notFound } from "next/navigation";
import { AvantApres } from "@/composants/AvantApres";
import { Conteneur } from "@/composants/Conteneur";
import { PageMetier } from "@/composants/PageMetier";
import { getMetier } from "@/contenu/source";
import { metierParSlug } from "@/contenu/metiers";
import { media } from "@/lib/medias";
import { metadonnees } from "@/lib/seo";

const slug = "covering-marquage-publicitaire";
const local = metierParSlug(slug)!;

export const metadata = metadonnees({
  titre: local.titre,
  description: local.description,
  chemin: `/${slug}`,
});

export default async function Page() {
  const metier = await getMetier(slug);
  if (!metier) notFound();
  const avant = media("img_3862");
  const apres = media("img_3954-1");
  // Sur l'ancien site, la photo de bannière de cette page était celle de la
  // vignette de l'accueil ; l'inventaire ne la range qu'une fois.
  const couverture = media("img_9232");

  return (
    <PageMetier
      metier={metier}
      couverture={couverture}
      avant={
        avant && apres ? (
          <section aria-labelledby="titre-avant-apres" className="bg-noir-2 py-16 sm:py-24">
            <Conteneur large>
              <div className="grid gap-8 lg:grid-cols-12 lg:gap-12">
                <div className="lg:col-span-4">
                  <h2 id="titre-avant-apres" className="text-4xl font-extrabold sm:text-5xl">
                    Avant et après
                  </h2>
                  <p data-sans-script="masquer" className="mt-5 max-w-[32ch] text-lg leading-relaxed text-gris">
                    Glissez le curseur sur la photo, à la souris, au doigt ou avec les flèches du clavier.
                  </p>
                </div>
                <div className="lg:col-span-8">
                  {/* L'ancien site légendait ce comparateur du nom du client ; on s'en
                      tient à « Avant / après » tant que son accord écrit n'est pas obtenu. */}
                  <AvantApres avant={avant} apres={apres} legende="Avant / après" sizes="(min-width:1024px) 60vw, 100vw" />
                </div>
              </div>
            </Conteneur>
          </section>
        ) : null
      }
    />
  );
}
