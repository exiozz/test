import Link from "next/link";
import { BoutonLien } from "./Bouton";
import { Conteneur } from "./Conteneur";
import { Galerie } from "./Galerie";
import { JsonLd } from "./JsonLd";
import { Photo } from "./Photo";
import { Reperes } from "./Reperes";
import { Apparait } from "./mouvement/Apparait";
import { Trichromie } from "./mouvement/Trichromie";
import type { Bloc, Metier } from "@/contenu/types";
import { cn } from "@/lib/cn";
import { filAriane } from "@/lib/jsonld";
import { media, mediasDuMetier, type Media } from "@/lib/medias";
import { getParametres } from "@/contenu/source";

/**
 * Gabarit des six pages métier. La structure reprend celle de l'ancien
 * site — accroche, introduction, blocs, « Nos productions », développement
 * repliable — mais la composition change avec le contenu : une page à cinq
 * types d'enseignes n'a pas la mise en page d'une page à un paragraphe.
 * `avant` et `apres` accueillent les éléments propres à une page.
 */
export async function PageMetier({
  metier,
  avant,
  apres,
  couverture,
}: {
  metier: Metier;
  avant?: React.ReactNode;
  apres?: React.ReactNode;
  /** Photo de tête, à défaut la première « couverture » de l'inventaire. */
  couverture?: Media | null;
}) {
  const e = await getParametres();

  // Une photo n'apparaît qu'une fois par page : celles des blocs sont
  // retirées des couvertures, et tout ce qui est en tête l'est de la galerie.
  const blocs = metier.blocs.map((b) => ({ ...b, photo: b.media ? media(b.media) : null }));
  const photosDesBlocs = new Set(blocs.map((b) => b.photo?.nom).filter(Boolean));
  const couvertures = mediasDuMetier(metier.slug, "couverture").filter((m) => !photosDesBlocs.has(m.nom));
  const tete = couverture ?? couvertures[0] ?? null;
  const secondaire = couvertures.find((m) => m.nom !== tete?.nom) ?? null;
  const galerie = mediasDuMetier(metier.slug, "galerie").filter(
    (m) => m.nom !== tete?.nom && m.nom !== secondaire?.nom && !photosDesBlocs.has(m.nom),
  );

  const blocsIllustres = blocs.some((b) => b.photo);
  // Page courte (un paragraphe, pas de blocs ni de développement) : la
  // galerie devient l'événement principal, en colonnes plus larges.
  const pageCourte = blocs.length === 0 && !metier.entrees && !metier.complement;
  const colonnes = pageCourte ? 3 : galerie.length > 8 ? 4 : 3;
  const numero = String(metier.ordre).padStart(2, "0");

  return (
    <>
      <JsonLd
        data={filAriane([
          { nom: "Accueil", chemin: "/" },
          { nom: metier.nom, chemin: `/${metier.slug}` },
        ])}
      />

      {/* Tête de page : le titre déborde sur la photo. */}
      <section className="relative pt-14 sm:pt-20">
        <Conteneur large>
          <p className="repere text-jaune">
            <span className="sr-only">Métier </span>
            {numero}
          </p>
          <h1 className="lettrage mt-3 max-w-[14ch] text-[2.75rem] sm:text-7xl lg:text-8xl">
            <Trichromie texte={metier.titre} decalage={10} />
          </h1>
          {metier.accroche ? (
            <p className="mt-6 max-w-[40ch] text-xl font-medium leading-snug sm:text-2xl lg:text-3xl">
              {metier.accroche}
            </p>
          ) : null}
        </Conteneur>

        {tete ? (
          <Conteneur large className="mt-10 sm:mt-14">
            <figure className="relative lg:ml-[16%]">
              <Reperes>
                <div
                  className={
                    tete.format === "portrait"
                      ? "relative aspect-[4/5] max-h-[80svh] overflow-hidden sm:aspect-[3/4] lg:aspect-[16/10]"
                      : "relative aspect-[4/3] overflow-hidden lg:aspect-[16/9]"
                  }
                >
                  <Photo media={tete} remplir priorite sizes="(min-width:1024px) 84vw, 100vw" position="50% 40%" />
                </div>
              </Reperes>
            </figure>
          </Conteneur>
        ) : null}
      </section>

      {metier.introduction.length > 0 ? (
        <section className="py-16 sm:py-24">
          <Conteneur large>
            <div className="grid gap-10 lg:grid-cols-12">
              <div className="space-y-6 text-xl leading-relaxed sm:text-2xl lg:col-span-7 lg:col-start-2">
                {metier.introduction.map((p, i) => (
                  <p key={p} className={i === 0 ? "font-medium" : "text-gris"}>
                    {p}
                  </p>
                ))}
              </div>
              {secondaire ? (
                <Apparait effet="apparait" as="figure" className="relative aspect-square overflow-hidden lg:col-span-3 lg:col-start-10 lg:mt-12">
                  <Photo media={secondaire} remplir sizes="(min-width:1024px) 25vw, 100vw" />
                </Apparait>
              ) : null}
            </div>
          </Conteneur>
        </section>
      ) : null}

      {avant}

      {blocs.length > 0 ? (
        <section className="py-16 sm:py-24">
          <Conteneur large>
            {blocsIllustres ? (
              <div className="space-y-16 lg:space-y-0">
                {blocs.map((b, i) => (
                  <BlocIllustre key={b.titre} bloc={b} photo={b.photo} indice={i} reperes={!tete && i === 0} />
                ))}
              </div>
            ) : (
              <div className="grid gap-12 lg:grid-cols-12 lg:gap-x-8">
                {blocs.map((b, i) => (
                  <div key={b.titre} className={quinconce[i % quinconce.length]}>
                    <TexteBloc bloc={b} indice={i} />
                  </div>
                ))}
              </div>
            )}
          </Conteneur>
        </section>
      ) : null}

      {metier.entrees ? (
        <section className="bg-noir-2 py-16 sm:py-24">
          <Conteneur large>
            {metier.entrees.titre ? (
              <h2 className="text-4xl font-extrabold sm:text-5xl">{metier.entrees.titre}</h2>
            ) : null}
            {metier.entrees.chapo ? (
              <p className="mt-5 max-w-[60ch] text-lg leading-relaxed text-gris">{metier.entrees.chapo}</p>
            ) : null}
            <dl className="mt-10 divide-y divide-noir-4 border-y border-noir-4">
              {metier.entrees.liste.map((en, i) => (
                <div key={en.titre} className="grid gap-2 py-6 sm:grid-cols-12 sm:gap-8 sm:py-7">
                  <dt className="flex items-baseline gap-4 sm:col-span-5">
                    <span className="repere text-jaune">{String(i + 1).padStart(2, "0")}</span>
                    <span className="chasse-large text-2xl font-extrabold leading-tight sm:text-3xl">{en.titre}</span>
                  </dt>
                  <dd className="text-lg leading-relaxed text-gris sm:col-span-7 sm:pt-1">{en.texte}</dd>
                </div>
              ))}
            </dl>
            {metier.entrees.conclusion ? (
              <p className="mt-8 text-lg font-medium">{metier.entrees.conclusion}</p>
            ) : null}
          </Conteneur>
        </section>
      ) : null}

      {galerie.length > 0 ? (
        <section aria-labelledby={`productions-${metier.slug}`} className={pageCourte ? "pb-20 pt-8 sm:pb-32 sm:pt-12" : "py-16 sm:py-24"}>
          <Conteneur large>
            <div className="flex flex-wrap items-end justify-between gap-6">
              <h2 id={`productions-${metier.slug}`} className="text-4xl font-extrabold sm:text-5xl">
                Nos productions
              </h2>
              <p className="repere text-gris">
                {galerie.length} photo{galerie.length > 1 ? "s" : ""}
              </p>
            </div>
            <Galerie
              medias={galerie}
              colonnes={colonnes}
              espacee={pageCourte}
              className={pageCourte ? "mt-12 sm:mt-16" : "mt-10"}
              titreAccessible={`Réalisations — ${metier.nom}`}
            />
          </Conteneur>
        </section>
      ) : null}

      {apres}

      {/* Développement long, repliable comme sur l'ancien site */}
      {metier.complement ? (
        <section className="clair py-16 sm:py-24">
          <Conteneur large>
            <details className="group">
              <summary className="flex cursor-pointer list-none items-start justify-between gap-6 [&::-webkit-details-marker]:hidden">
                <h2 className="max-w-[24ch] text-3xl font-extrabold sm:text-4xl">{metier.complement.titre}</h2>
                <span
                  aria-hidden="true"
                  className="chasse-large mt-2 shrink-0 border border-noir px-3 py-1.5 text-[13px] font-bold uppercase transition-colors group-open:bg-noir group-open:text-blanc"
                >
                  <span className="group-open:hidden">Lire</span>
                  <span className="hidden group-open:inline">Replier</span>
                </span>
              </summary>

              <div className="mt-10 grid gap-12 lg:grid-cols-12">
                <div className="space-y-5 text-lg leading-relaxed text-gris-fonce lg:col-span-7">
                  {metier.complement.introduction.map((p) => (
                    <p key={p} className="text-noir">
                      {p}
                    </p>
                  ))}

                  {metier.complement.types.length > 0 ? (
                    <>
                      {metier.complement.titreTypes ? (
                        <h3 className="pt-6 text-2xl font-extrabold text-noir">{metier.complement.titreTypes}</h3>
                      ) : null}
                      <ol className="space-y-8">
                        {metier.complement.types.map((t, i) => (
                          <li key={t.titre}>
                            <h4 className="flex items-baseline gap-3 text-xl font-bold text-noir">
                              <span className="repere text-magenta-fonce">{i + 1}.</span>
                              {t.titre}
                            </h4>
                            <div className="mt-3 space-y-3">
                              {t.paragraphes.map((p) => (
                                <p key={p}>{p}</p>
                              ))}
                            </div>
                          </li>
                        ))}
                      </ol>
                    </>
                  ) : null}

                  {metier.complement.conclusion ? (
                    <p className="border-l-2 border-noir pl-5 text-noir">{metier.complement.conclusion}</p>
                  ) : null}
                </div>

                {metier.complement.avantages.length > 0 ? (
                  <aside className="lg:col-span-4 lg:col-start-9">
                    {metier.complement.titreAvantages ? (
                      <h3 className="text-2xl font-extrabold">{metier.complement.titreAvantages}</h3>
                    ) : null}
                    <dl className="mt-6 space-y-6">
                      {metier.complement.avantages.map((a) => (
                        <div key={a.titre}>
                          <dt className="font-bold">{a.titre}</dt>
                          <dd className="mt-1 text-[15px] leading-relaxed text-gris-fonce">{a.texte}</dd>
                        </div>
                      ))}
                    </dl>
                  </aside>
                ) : null}
              </div>
            </details>
          </Conteneur>
        </section>
      ) : null}

      {metier.lienExterne ? (
        <section className="py-12 sm:py-16">
          <Conteneur large>
            <a href={metier.lienExterne.url} className="lien text-xl font-bold" rel="noopener">
              {metier.lienExterne.libelle}
            </a>
            <p className="mt-2 text-sm text-gris">Catalogue hébergé sur un site extérieur.</p>
          </Conteneur>
        </section>
      ) : null}

      <section className="py-16 sm:py-24">
        <Conteneur large>
          <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h2 className="text-4xl font-extrabold sm:text-5xl">{questions[metier.slug] ?? "Un projet ?"}</h2>
              <p className="mt-4 max-w-[46ch] text-lg text-gris">
                Appelez l’atelier ou écrivez-nous : on vous répond depuis {e.adresse.ville}.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-x-8 gap-y-4">
              <BoutonLien href="/contact">Contactez-nous</BoutonLien>
              <a href={`tel:${e.telephones[0].tel}`} className="lien text-lg font-bold">
                {e.telephones[0].affichage}
              </a>
            </div>
          </div>
          <p className="mt-10 text-sm text-gris">
            <Link href="/realisations" className="lien">
              Voir toutes les réalisations
            </Link>
          </p>
        </Conteneur>
      </section>
    </>
  );
}

/** Titre de l'appel à contact, propre à chaque métier : l'élision ne se calcule pas. */
const questions: Record<string, string> = {
  enseignes: "Un projet d’enseigne ?",
  signaletique: "Un projet de signalétique ?",
  "covering-marquage-publicitaire": "Un projet de covering ou de marquage ?",
  textiles: "Un projet textile ?",
  "imprimerie-objets-publicitaires": "Un projet d’impression ou d’objets publicitaires ?",
  "decoration-interieur": "Un projet de décoration d’intérieur ?",
};

/** Blocs sans photo : en quinconce sur douze colonnes, largeurs inégales. */
const quinconce = ["lg:col-span-6 lg:col-start-1", "lg:col-span-5 lg:col-start-8 lg:pt-32", "lg:col-span-6 lg:col-start-3"];

function TexteBloc({ bloc, indice }: { bloc: Bloc; indice: number }) {
  return (
    <>
      <p className="repere text-gris">{String(indice + 1).padStart(2, "0")}</p>
      <h2 className="mt-3 text-3xl font-extrabold sm:text-4xl">{bloc.titre}</h2>
      <div className="mt-5 space-y-4 text-lg leading-relaxed text-gris">
        {bloc.paragraphes.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </div>
    </>
  );
}

/**
 * Bloc avec sa photo : la photo d'un côté, le texte de l'autre, en
 * alternance. Le texte, plus court que la photo, est centré sur elle ; sur
 * grand écran chaque rangée remonte un peu sur la précédente, et la photo
 * déborde de la marge du conteneur.
 */
function BlocIllustre({
  bloc,
  photo,
  indice,
  reperes,
}: {
  bloc: Bloc;
  photo: Media | null;
  indice: number;
  reperes: boolean;
}) {
  const gauche = indice % 2 === 0;
  const premier = indice === 0;
  const cadre = (
    <div
      className={cn(
        "relative overflow-hidden bg-noir-2",
        photo?.format === "carre" ? "aspect-square" : photo?.format === "paysage" ? "aspect-[4/3]" : "aspect-[3/4]",
      )}
    >
      {photo ? <Photo media={photo} remplir sizes="(min-width:1024px) 40vw, (min-width:640px) 480px, 100vw" /> : null}
    </div>
  );

  return (
    <div className={cn("grid gap-6 lg:grid-cols-12 lg:items-center lg:gap-x-8", !premier && "xl:-mt-16")}>
      {photo ? (
        <Apparait
          effet="apparait"
          as="figure"
          className={cn(
            "w-full max-w-[480px] lg:row-start-1 lg:max-w-none",
            photo.format === "carre" ? "lg:col-span-5" : "lg:col-span-4",
            gauche
              ? "lg:col-start-1 lg:-ml-12 lg:w-[calc(100%+3rem)]"
              : cn("lg:-mr-12 lg:w-[calc(100%+3rem)]", photo.format === "carre" ? "lg:col-start-8" : "lg:col-start-9"),
          )}
        >
          {reperes ? <Reperes>{cadre}</Reperes> : cadre}
        </Apparait>
      ) : null}
      <div className={cn("lg:row-start-1 lg:col-span-6", gauche ? "lg:col-start-7" : "lg:col-start-1")}>
        <TexteBloc bloc={bloc} indice={indice} />
      </div>
    </div>
  );
}
