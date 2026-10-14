import { Conteneur } from "@/composants/Conteneur";
import { Galerie } from "@/composants/Galerie";
import { JsonLd } from "@/composants/JsonLd";
import { Trichromie } from "@/composants/mouvement/Trichromie";
import { metiersAvecPage } from "@/contenu/metiers";
import { filAriane } from "@/lib/jsonld";
import { mediasDuMetier } from "@/lib/medias";
import { metadonnees } from "@/lib/seo";
import Link from "next/link";

export const metadata = metadonnees({
  titre: "Réalisations",
  description:
    "Enseignes, signalétique, covering de véhicules, textiles, impressions et décoration d'intérieur réalisés par Access Pub Com dans le bassin rennais.",
  chemin: "/realisations",
});

/**
 * Toutes les photos de réalisations, par métier. Les clients ne sont pas
 * nommés tant que leur accord écrit n'est pas obtenu.
 */
export default function PageRealisations() {
  const groupes = metiersAvecPage
    .map((m) => ({ metier: m, medias: mediasDuMetier(m.slug) }))
    .filter((g) => g.medias.length > 0);
  const total = groupes.reduce((n, g) => n + g.medias.length, 0);

  return (
    <>
      <JsonLd
        data={filAriane([
          { nom: "Accueil", chemin: "/" },
          { nom: "Réalisations", chemin: "/realisations" },
        ])}
      />

      <Conteneur large className="pt-14 sm:pt-20">
        <h1 className="lettrage text-[2.75rem] sm:text-7xl lg:text-8xl">
          <Trichromie texte="Réalisations" decalage={10} />
        </h1>
        <p className="mt-6 max-w-[44ch] text-xl text-gris sm:text-2xl">
          {total} photos de réalisations, classées par métier.
        </p>
        <nav id="sommaire" aria-label="Métiers" className="mt-10">
          <ul className="flex flex-wrap gap-x-6 gap-y-3">
            {groupes.map((g) => (
              <li key={g.metier.slug}>
                <a href={`#${g.metier.slug}`} className="lien font-bold">
                  {g.metier.nom}
                  <span className="repere ml-2 text-gris">{g.medias.length}</span>
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </Conteneur>

      {groupes.map((g, i) => (
        <section
          key={g.metier.slug}
          id={g.metier.slug}
          aria-labelledby={`titre-${g.metier.slug}`}
          className={i % 2 === 1 ? "bg-noir-2 py-16 sm:py-24" : "py-16 sm:py-24"}
        >
          <Conteneur large>
            <div className="flex flex-wrap items-end justify-between gap-6">
              <h2 id={`titre-${g.metier.slug}`} className="text-4xl font-extrabold sm:text-5xl">
                {g.metier.nom}
              </h2>
              <Link href={`/${g.metier.slug}`} className="lien">
                Le métier en détail
              </Link>
            </div>
            <Galerie medias={g.medias} colonnes={4} className="mt-10" titreAccessible={g.metier.nom} />
            <p className="mt-8 text-sm text-gris">
              <a href="#sommaire" className="lien">
                Retour au sommaire
              </a>
            </p>
          </Conteneur>
        </section>
      ))}
    </>
  );
}
