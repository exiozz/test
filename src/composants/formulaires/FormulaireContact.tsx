"use client";

import { useActionState, useEffect, useRef } from "react";
import { envoyerContact } from "@/lib/formulaires/actions";
import { etatInitial, objets } from "@/lib/formulaires/etat";
import { Bouton } from "@/composants/Bouton";
import { ChampListe, ChampPiege, ChampTexte, ChampZone, Consentement } from "./Champs";
import { MessageStatut } from "./MessageStatut";

export function FormulaireContact() {
  const [etat, action, enCours] = useActionState(envoyerContact, etatInitial);
  const formulaire = useRef<HTMLFormElement>(null);
  const statut = useRef<HTMLDivElement>(null);
  const e = etat.erreurs ?? {};
  const v = etat.valeurs ?? {};

  // À la réponse du serveur, le focus va au premier champ en erreur, sinon au
  // message, pour que le retour ne passe pas inaperçu.
  useEffect(() => {
    if (etat.statut === "initial") return;
    const champ = formulaire.current?.querySelector<HTMLElement>('[aria-invalid="true"]');
    (champ ?? statut.current)?.focus();
  }, [etat]);

  return (
    <form ref={formulaire} action={action} noValidate className="relative space-y-7">
      <ChampPiege />

      <div className="grid gap-7 sm:grid-cols-2">
        <ChampTexte
          nom="entreprise"
          libelle="Nom de l’entreprise"
          autoComplete="organization"
          defaultValue={v.entreprise}
          erreurs={e.entreprise}
        />
        <ChampTexte nom="nom" libelle="Nom du contact" autoComplete="name" defaultValue={v.nom} erreurs={e.nom} />
        <ChampTexte
          nom="email"
          libelle="E-mail"
          type="email"
          autoComplete="email"
          defaultValue={v.email}
          erreurs={e.email}
        />
        <ChampTexte
          nom="telephone"
          libelle="Téléphone"
          type="tel"
          autoComplete="tel"
          defaultValue={v.telephone}
          erreurs={e.telephone}
        />
      </div>

      <ChampListe nom="objet" libelle="Objet" defaultValue={v.objet} erreurs={e.objet} options={objets} />

      <ChampZone nom="message" libelle="Message" requis={false} defaultValue={v.message} erreurs={e.message} />

      <Consentement coche={v.consentement === "on"} erreurs={e.consentement} />

      <MessageStatut ref={statut} etat={etat} />

      <Bouton type="submit" disabled={enCours} className="w-full sm:w-auto">
        {enCours ? "Envoi en cours…" : "Envoyer"}
      </Bouton>
    </form>
  );
}
