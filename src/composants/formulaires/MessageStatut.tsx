"use client";

import type { Ref } from "react";
import type { EtatFormulaire } from "@/lib/formulaires/etat";

/**
 * Réponse du serveur, annoncée aux lecteurs d'écran. La zone existe dès le
 * départ, vide, pour que son remplissage soit bien annoncé ; le formulaire
 * lui donne le focus quand aucun champ n'est en cause.
 */
export function MessageStatut({ etat, ref }: { etat: EtatFormulaire; ref?: Ref<HTMLDivElement> }) {
  if (etat.statut === "initial") {
    return <div ref={ref} role="status" aria-live="polite" className="sr-only" />;
  }

  const succes = etat.statut === "succes";

  return (
    <div
      ref={ref}
      tabIndex={-1}
      role="status"
      aria-live="polite"
      className={succes ? "bg-noir px-5 py-4 text-blanc" : "border-l-4 border-magenta-fonce bg-blanc-2 px-5 py-4 text-noir"}
    >
      <p className="font-bold">{succes ? "Message envoyé" : "Envoi impossible"}</p>
      <p className={succes ? "mt-1 text-[15px] text-gris" : "mt-1 text-[15px] text-gris-fonce"}>{etat.message}</p>
    </div>
  );
}
