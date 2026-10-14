"use client";

import { Conteneur } from "@/composants/Conteneur";
import { Bouton } from "@/composants/Bouton";
import { entreprise } from "@/contenu/entreprise";

export default function Erreur({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <Conteneur className="py-24 sm:py-32">
      <h1 className="lettrage text-5xl sm:text-7xl">Un problème est survenu</h1>
      <p className="mt-6 max-w-[50ch] text-lg text-gris">
        La page n’a pas pu s’afficher. Réessayez, ou appelez-nous au {entreprise.telephones[0].affichage}.
      </p>
      <Bouton className="mt-10" onClick={() => reset()}>
        Réessayer
      </Bouton>
    </Conteneur>
  );
}
