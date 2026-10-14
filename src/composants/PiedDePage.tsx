import Link from "next/link";
import { Conteneur } from "./Conteneur";
import { Logo } from "./Logo";
import { navigationLegale, navigationPrincipale } from "./Navigation";
import { getParametres } from "@/contenu/source";

/**
 * Pied de page. Les trois carrés cyan, magenta, jaune reprennent la gamme de
 * contrôle d'une feuille d'impression — le seul ornement du site.
 */
export async function PiedDePage() {
  const e = await getParametres();

  return (
    <footer className="border-t border-noir-3 bg-noir text-blanc">
      <Conteneur large className="py-14 sm:py-20">
        <div className="grid gap-12 lg:grid-cols-12 lg:gap-8">
          <div className="lg:col-span-5">
            <Logo />
            <p className="mt-6 max-w-[34ch] text-lg leading-snug text-gris">{e.baseline}</p>

            <address className="mt-8 not-italic">
              <p className="text-xl font-bold leading-tight sm:text-2xl">
                {e.adresse.rue}
                <br />
                {e.adresse.codePostal} {e.adresse.ville}
              </p>
              <ul className="mt-6 space-y-2 text-lg">
                {e.telephones.map((t) => (
                  <li key={t.tel}>
                    <a href={`tel:${t.tel}`} className="lien">
                      {t.affichage}
                    </a>
                  </li>
                ))}
                <li>
                  <a href={`mailto:${e.email}`} className="lien break-all">
                    {e.email}
                  </a>
                </li>
              </ul>
            </address>
          </div>

          <div className="lg:col-span-3">
            <h2 className="repere text-gris">Horaires</h2>
            {e.horaires ? (
              <ul className="mt-4 space-y-2 text-[15px] leading-relaxed">
                {e.horaires.map((h) => (
                  <li key={h.jours}>
                    <span className="font-bold">{h.jours}</span>
                    <br />
                    <span className="text-gris">{h.heures}</span>
                  </li>
                ))}
              </ul>
            ) : null}

            <h2 className="repere mt-10 text-gris">Réseaux</h2>
            <ul className="mt-4 space-y-2 text-[15px]">
              {e.reseaux.map((r) => (
                <li key={r.url}>
                  <a href={r.url} className="lien" rel="noopener">
                    {r.nom}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          <nav aria-label="Pied de page" className="lg:col-span-4">
            <h2 className="repere text-gris">Pages</h2>
            <ul className="mt-4 columns-2 gap-8 space-y-2 text-[15px]">
              {[...navigationPrincipale, { href: "/contact", libelle: "Contact", libelleComplet: "Contact" }].map(
                (lien) => (
                  <li key={lien.href} className="break-inside-avoid">
                    <Link href={lien.href} className="lien">
                      {lien.libelleComplet}
                    </Link>
                  </li>
                ),
              )}
            </ul>
          </nav>
        </div>

        <div className="mt-14 flex flex-col gap-6 border-t border-noir-3 pt-8 md:flex-row md:items-center md:justify-between">
          <div className="flex items-center gap-4">
            <span aria-hidden="true" className="flex gap-1">
              <span className="block h-3 w-3 bg-cyan" />
              <span className="block h-3 w-3 bg-magenta" />
              <span className="block h-3 w-3 bg-jaune" />
            </span>
            <p className="text-sm text-gris">
              © 2026 {e.raisonSociale} · SIRET {e.siret}
            </p>
          </div>
          <ul className="flex flex-wrap gap-x-6 gap-y-2">
            {navigationLegale.map((lien) => (
              <li key={lien.href}>
                <Link href={lien.href} className="lien text-sm text-gris">
                  {lien.libelle}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </Conteneur>
    </footer>
  );
}
