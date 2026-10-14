import Link from "next/link";
import { Conteneur } from "./Conteneur";
import { Logo } from "./Logo";
import { navigationPrincipale } from "./Navigation";
import { FermerMenu } from "./FermerMenu";

/**
 * En-tête. Le menu mobile est un <details> : il s'ouvre et se ferme sans
 * script. Un petit composant client le referme après une navigation.
 */
export function EnTete() {
  return (
    <header className="sticky top-0 z-50 border-b border-noir-3 bg-noir">
      <Conteneur large>
        <div className="flex h-[76px] items-center justify-between gap-6">
          <Link href="/" className="shrink-0" aria-label="Access Pub Com, accueil">
            <Logo />
          </Link>

          <nav aria-label="Navigation principale" className="hidden xl:block">
            <ul className="flex items-center gap-7">
              {navigationPrincipale.map((lien) => (
                <li key={lien.href}>
                  <Link
                    href={lien.href}
                    className="chasse-large block py-2 text-[13px] font-bold uppercase tracking-[0.02em] text-blanc transition-colors duration-200 hover:text-jaune"
                  >
                    {lien.libelle}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          <div className="flex items-center gap-4">
            <Link
              href="/contact"
              className="bouton bouton-plein hidden !min-h-11 !px-5 !py-3 !text-[13px] sm:inline-flex"
            >
              Contactez-nous
            </Link>

            <details id="menu-mobile" className="group relative xl:hidden">
              <summary className="chasse-large flex cursor-pointer list-none items-center gap-3 border border-blanc px-4 py-2.5 text-[13px] font-bold uppercase text-blanc [&::-webkit-details-marker]:hidden">
                <span className="group-open:hidden">Menu</span>
                <span className="hidden group-open:inline">Fermer</span>
                <span aria-hidden="true" className="flex flex-col gap-[3px]">
                  <span className="block h-[2px] w-4 bg-blanc" />
                  <span className="block h-[2px] w-4 bg-blanc" />
                  <span className="block h-[2px] w-4 bg-blanc" />
                </span>
              </summary>
              <FermerMenu />
              <nav
                aria-label="Navigation mobile"
                className="fixed inset-x-0 top-[76px] z-50 h-[calc(100dvh-76px)] overflow-y-auto border-t border-noir-3 bg-noir"
              >
                <Conteneur large>
                  <ol className="py-4">
                    {[...navigationPrincipale, { href: "/contact", libelle: "Contact", libelleComplet: "Contact" }].map(
                      (lien, i) => (
                        <li key={lien.href} className="border-b border-noir-3 last:border-0">
                          <Link
                            href={lien.href}
                            className="flex items-baseline gap-5 py-4 text-2xl font-bold text-blanc transition-colors hover:text-jaune"
                          >
                            <span aria-hidden="true" className="repere w-8 text-gris">
                              {String(i + 1).padStart(2, "0")}
                            </span>
                            {lien.libelleComplet}
                          </Link>
                        </li>
                      ),
                    )}
                  </ol>
                </Conteneur>
              </nav>
            </details>
          </div>
        </div>
      </Conteneur>
    </header>
  );
}
