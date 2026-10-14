import type { Metadata } from "next";
import Link from "next/link";
import { Conteneur } from "@/composants/Conteneur";
import { BoutonLien } from "@/composants/Bouton";
import { navigationPrincipale } from "@/composants/Navigation";

export const metadata: Metadata = { title: "Page introuvable" };

export default function PageIntrouvable() {
  return (
    <Conteneur className="py-24 sm:py-32">
      <h1 className="lettrage text-5xl sm:text-7xl">Page introuvable</h1>
      <p className="repere mt-4 text-jaune">Erreur 404</p>
      <p className="mt-6 max-w-[50ch] text-lg text-gris">
        Cette adresse ne correspond à aucune page du site. Les anciennes adresses ont été
        redirigées ; si vous êtes arrivé ici depuis un lien, il est probablement périmé.
      </p>
      <ul className="mt-10 flex flex-wrap gap-x-6 gap-y-3">
        {navigationPrincipale.map((l) => (
          <li key={l.href}>
            <Link href={l.href} className="lien text-lg">
              {l.libelleComplet}
            </Link>
          </li>
        ))}
      </ul>
      <BoutonLien href="/" className="mt-12">
        Retour à l’accueil
      </BoutonLien>
    </Conteneur>
  );
}
