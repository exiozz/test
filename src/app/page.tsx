import Link from "next/link";
import { BoutonLien } from "@/composants/Bouton";
import { Conteneur } from "@/composants/Conteneur";
import { Photo } from "@/composants/Photo";
import { Reperes } from "@/composants/Reperes";
import { Apparait } from "@/composants/mouvement/Apparait";
import { Relief } from "@/composants/mouvement/Relief";
import { Trichromie } from "@/composants/mouvement/Trichromie";
import { accueil } from "@/contenu/accueil";
import { getMetiers, getParametres } from "@/contenu/source";
import { media, mediasDuMetier } from "@/lib/medias";
import { metadonnees } from "@/lib/seo";

export const metadata = metadonnees({
  titre: "Access Pub Com — Enseignes, signalétique et covering à Servon-sur-Vilaine",
  description:
    "Enseignes, signalétique, covering et marquage publicitaire, textiles, petite imprimerie, objets publicitaires et décoration d'intérieur. Atelier à Servon-sur-Vilaine, près de Rennes.",
  chemin: "/",
});

export default async function Accueil() {
  const [metiers, e] = await Promise.all([getMetiers(), getParametres()]);
  const gorille = media("gorille");
  const atelier = media("photo-atelier");
  const equipeStudio = media("img_3299");
  const couverture = media("image00019");
  const studio = metiers.find((m) => m.slug === "studio-graphique");
  const apercu = [
    ...mediasDuMetier("covering-marquage-publicitaire", "galerie").slice(0, 3),
    ...mediasDuMetier("enseignes", "galerie").slice(0, 2),
    ...mediasDuMetier("signaletique", "galerie").slice(0, 2),
    ...mediasDuMetier("textiles", "galerie").slice(0, 2),
  ];

  return (
    <>
      {/* Bandeau : la mascotte, et le nom en trichromie */}
      <section aria-labelledby="titre-accueil" className="relative min-h-[88svh] overflow-hidden bg-noir">
        {gorille ? (
          <div className="absolute inset-0 overflow-hidden">
            <div className="parallaxe absolute inset-[-10%_0]">
              <Photo media={gorille} remplir priorite sizes="100vw" position="62% 30%" />
              <Relief media={gorille} profondeur="/medias/gorille-profondeur.jpg" position="62% 30%" className="relief" />
            </div>
            <div
              aria-hidden="true"
              className="absolute inset-0 bg-[linear-gradient(to_top,var(--color-noir)_8%,rgb(12_12_13/0.35)_45%,transparent_75%)]"
            />
          </div>
        ) : null}

        <Conteneur large className="relative flex min-h-[88svh] flex-col justify-end pb-12 pt-32 sm:pb-16">
          <Reperes className="w-fit p-5 sm:p-8">
            <h1 id="titre-accueil" className="lettrage text-[clamp(2.75rem,10.5vw,10rem)]">
              <Trichromie texte={accueil.hero.titre} decalage={18} />
            </h1>
            <p className="mt-5 max-w-[30ch] text-xl font-medium leading-snug sm:text-2xl">
              {accueil.hero.baseline}
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-8 gap-y-4">
              <BoutonLien href="/contact">{accueil.hero.bouton}</BoutonLien>
              <a href={`tel:${e.telephones[0].tel}`} className="lien text-lg font-bold">
                {e.telephones[0].affichage}
              </a>
            </div>
          </Reperes>
        </Conteneur>
      </section>

      {/* Qui sommes nous ? */}
      <section aria-labelledby="titre-qui" className="relative py-20 sm:py-28">
        <Conteneur large>
          <div className="grid gap-12 lg:grid-cols-12 lg:gap-8">
            <div className="lg:col-span-5 lg:pt-10">
              <h2 id="titre-qui" className="text-4xl font-extrabold sm:text-5xl">
                {accueil.quiSommesNous.titre}
              </h2>
              <div className="mt-8 space-y-5 text-lg leading-relaxed text-gris sm:text-xl">
                {accueil.quiSommesNous.paragraphes.map((p) => (
                  <p key={p} className="first:text-blanc">
                    {p}
                  </p>
                ))}
              </div>
              <dl className="mt-10 grid grid-cols-2 gap-6 border-t border-noir-3 pt-8">
                <div>
                  <dt className="repere text-gris">Atelier</dt>
                  <dd className="mt-1.5 font-bold">
                    {e.adresse.ville} ({e.adresse.codePostal.slice(0, 2)})
                  </dd>
                </div>
                <div>
                  <dt className="repere text-gris">Zone d’intervention</dt>
                  <dd className="mt-1.5 font-bold">
                    Le bassin rennais, <span className="text-gris">{e.zone.etendue}</span>
                  </dd>
                </div>
                <div>
                  <dt className="repere text-gris">Depuis</dt>
                  <dd className="mt-1.5 font-bold">{e.dateCreation.slice(0, 4)}</dd>
                </div>
                <div>
                  <dt className="repere text-gris">Équipe</dt>
                  <dd className="mt-1.5 font-bold">{e.equipe.length} personnes</dd>
                </div>
              </dl>
            </div>

            <div className="relative lg:col-span-7">
              {couverture ? (
                <Apparait effet="pose" as="figure" className="relative aspect-[4/3] overflow-hidden lg:ml-12">
                  <Photo media={couverture} remplir sizes="(min-width:1024px) 55vw, 100vw" />
                </Apparait>
              ) : null}
              {atelier ? (
                <Apparait
                  effet="apparait"
                  delai={200}
                  as="figure"
                  className="relative -mt-16 ml-auto w-[62%] sm:-mt-24 sm:w-[48%] lg:-mt-28"
                >
                  <Reperes couleur="jaune">
                    <div className="relative aspect-[4/3] overflow-hidden">
                      <Photo media={atelier} remplir sizes="(min-width:1024px) 28vw, 60vw" />
                    </div>
                  </Reperes>
                  <figcaption className="repere mt-3 text-gris">L’atelier, à Servon-sur-Vilaine</figcaption>
                </Apparait>
              ) : null}
            </div>
          </div>
        </Conteneur>
      </section>

      {/* Index des métiers : une liste, pas une grille de cartes */}
      <section aria-labelledby="titre-metiers" className="py-16 sm:py-24">
        <Conteneur large>
          <div className="flex flex-wrap items-end justify-between gap-6">
            <h2 id="titre-metiers" className="text-4xl font-extrabold sm:text-5xl">
              Sept métiers, un atelier
            </h2>
            <p className="max-w-[38ch] text-gris">
              Graphisme et pose, de la conception à l’installation.
            </p>
          </div>

          <ol className="relative mt-12 lg:mt-16">
            {metiers.map((m, i) => {
              const vignette = media(accueil.vignettes[m.slug]);
              const href = m.slug === "studio-graphique" ? "#studio-graphique" : `/${m.slug}`;
              return (
                <li key={m.slug} className="group border-t border-noir-3 last:border-b">
                  <Link
                    href={href}
                    className="flex items-center gap-5 py-5 transition-colors duration-200 sm:gap-8 sm:py-7 lg:pr-[40%]"
                  >
                    <span
                      aria-hidden="true"
                      className="repere w-8 shrink-0 text-gris transition-colors group-hover:text-jaune"
                    >
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    {vignette ? (
                      <span
                        aria-hidden="true"
                        className="relative block h-16 w-12 shrink-0 overflow-hidden sm:h-20 sm:w-16 lg:hidden"
                      >
                        <Photo media={vignette} remplir sizes="64px" />
                      </span>
                    ) : null}
                    <span className="chasse-large text-2xl font-extrabold leading-none transition-colors duration-200 group-hover:text-jaune sm:text-4xl lg:text-5xl">
                      {m.nom}
                    </span>
                  </Link>
                  {vignette ? (
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute right-0 top-0 hidden h-full w-[36%] opacity-0 transition-opacity duration-300 ease-[var(--ease-pose)] group-hover:opacity-100 group-focus-within:opacity-100 lg:block"
                    >
                      <span className="absolute inset-0 overflow-hidden">
                        <Photo media={vignette} remplir sizes="36vw" />
                      </span>
                    </span>
                  ) : null}
                </li>
              );
            })}
          </ol>
        </Conteneur>
      </section>

      
      {studio ? (
        <section id="studio-graphique" aria-labelledby="titre-studio" className="bg-noir-2 py-20 sm:py-28">
          <Conteneur large>
            <div className="grid gap-12 lg:grid-cols-12 lg:gap-8">
              <div className="relative lg:col-span-6 lg:order-2">
                {equipeStudio ? (
                  <Apparait
                    effet="pose"
                    as="figure"
                    className="relative aspect-[3/4] w-[70%] overflow-hidden sm:w-[56%] lg:w-[52%]"
                  >
                    <Photo media={equipeStudio} remplir sizes="(min-width:1024px) 30vw, 60vw" />
                  </Apparait>
                ) : null}
                {/* L'accroche occupe l'espace libre à droite de la photo, jamais la photo. */}
                <p className="mt-6 text-right text-3xl font-extrabold leading-[1] sm:text-4xl lg:absolute lg:bottom-16 lg:left-[56%] lg:right-0 lg:mt-0 xl:text-[2.5rem]">
                  <Trichromie texte={studio.accroche ?? ""} decalage={8} />
                </p>
              </div>
              <div className="lg:col-span-5 lg:order-1 lg:pt-8">
                <h2 id="titre-studio" className="text-4xl font-extrabold sm:text-5xl">
                  {studio.titre}
                </h2>
                <div className="mt-8 space-y-5 text-lg leading-relaxed text-gris sm:text-xl">
                  {studio.introduction.map((p) => (
                    <p key={p}>{p}</p>
                  ))}
                </div>
                <BoutonLien href="/contact" variante="contour" className="mt-10">
                  Parler d’un projet
                </BoutonLien>
              </div>
            </div>
          </Conteneur>
        </section>
      ) : null}

      {/* Nos devises : trois bandes, en quinconce */}
      <section aria-labelledby="titre-devises" className="py-20 sm:py-28">
        <Conteneur large>
          <h2 id="titre-devises" className="text-4xl font-extrabold sm:text-5xl">
            {accueil.devises.titre}
          </h2>
          <ol className="mt-12 space-y-16 sm:mt-16 sm:space-y-24">
            {accueil.devises.liste.map((d, i) => {
              const photo = media(d.media);
              const inverse = i % 2 === 1;
              return (
                <li key={d.titre} className="grid items-center gap-8 lg:grid-cols-12">
                  <div className={inverse ? "lg:col-span-5 lg:col-start-8" : "lg:col-span-5 lg:col-start-2"}>
                    <p className="repere text-jaune">{String(i + 1).padStart(2, "0")}</p>
                    <h3 className="mt-3 text-3xl font-extrabold sm:text-4xl">{d.titre}</h3>
                    <p className="mt-5 text-lg leading-relaxed text-gris">{d.texte}</p>
                  </div>
                  {photo ? (
                    <Apparait
                      effet="pose"
                      as="figure"
                      className={
                        inverse
                          ? "relative aspect-[3/4] overflow-hidden lg:col-span-4 lg:col-start-2 lg:row-start-1"
                          : "relative aspect-[3/4] overflow-hidden lg:col-span-4 lg:col-start-8"
                      }
                    >
                      <Photo media={photo} remplir sizes="(min-width:1024px) 33vw, 100vw" />
                    </Apparait>
                  ) : null}
                </li>
              );
            })}
          </ol>
        </Conteneur>
      </section>

      {/* Aperçu des réalisations : un ruban */}
      <section aria-labelledby="titre-realisations" className="py-16 sm:py-24">
        <Conteneur large>
          <div className="flex flex-wrap items-end justify-between gap-6">
            <h2 id="titre-realisations" className="text-4xl font-extrabold sm:text-5xl">
              Réalisations
            </h2>
            <Link href="/realisations" className="lien text-lg font-bold">
              Toutes les réalisations
            </Link>
          </div>
        </Conteneur>
        <ul className="mt-10 flex snap-x snap-mandatory gap-3 overflow-x-auto px-5 pb-4 sm:px-8 lg:px-12 [scrollbar-width:thin]">
          {apercu.map((m) => (
            <li key={m.nom} className="relative h-[52vw] max-h-[420px] shrink-0 snap-start overflow-hidden" style={{ aspectRatio: `${m.largeur} / ${m.hauteur}` }}>
              <Photo media={m} remplir sizes="(min-width:1024px) 30vw, 70vw" />
            </li>
          ))}
        </ul>
      </section>

      
      <section aria-labelledby="titre-contact" className="clair py-20 sm:py-28">
        <Conteneur large>
          <div className="grid gap-10 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <h2 id="titre-contact" className="lettrage text-[2.5rem] sm:text-6xl lg:text-7xl">
                Contactez-nous
              </h2>
              <p className="mt-6 max-w-[42ch] text-lg text-gris-fonce sm:text-xl">
                Un projet d’enseigne, de covering ou de vêtements ? Écrivez-nous ou appelez l’atelier.
              </p>
              <BoutonLien href="/contact" variante="contour" className="mt-8">
                Écrire un message
              </BoutonLien>
            </div>
            <dl className="grid gap-6 sm:grid-cols-2 lg:col-span-5">
              <div>
                <dt className="repere text-gris-fonce">Téléphone</dt>
                <dd className="mt-2 space-y-1">
                  {e.telephones.map((t) => (
                    <a key={t.tel} href={`tel:${t.tel}`} className="lien block text-xl font-bold">
                      {t.affichage}
                    </a>
                  ))}
                </dd>
              </div>
              <div>
                <dt className="repere text-gris-fonce">E-mail</dt>
                <dd className="mt-2">
                  <a href={`mailto:${e.email}`} className="lien break-all text-xl font-bold">
                    {e.email}
                  </a>
                </dd>
              </div>
              <div>
                <dt className="repere text-gris-fonce">Atelier</dt>
                <dd className="mt-2 text-lg">
                  {e.adresse.rue}
                  <br />
                  {e.adresse.codePostal} {e.adresse.ville}
                </dd>
              </div>
              {e.horaires ? (
                <div>
                  <dt className="repere text-gris-fonce">Horaires</dt>
                  <dd className="mt-2 text-lg">
                    {e.horaires.map((h) => (
                      <p key={h.jours}>
                        {h.jours}
                        <br />
                        <span className="text-gris-fonce">{h.heures}</span>
                      </p>
                    ))}
                  </dd>
                </div>
              ) : null}
            </dl>
          </div>
        </Conteneur>
      </section>
    </>
  );
}
