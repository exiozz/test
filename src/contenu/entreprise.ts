import type { Horaire, Reseau } from "./types";

/**
 * Identité et coordonnées de l'entreprise.
 *
 * Sources : site accesspubcom.fr (relevé du 17/09/2026), registre national
 * des entreprises (recherche-entreprises.api.gouv.fr, consulté le
 * 17/09/2026) et réponses du client. Rien d'autre.
 */
export const entreprise = {
  nom: "Access Pub Com",
  baseline: "Votre solution en communication visuelle.",
  url: "https://accesspubcom.fr",

  adresse: {
    rue: "14 La Rue Creuse",
    codePostal: "35530",
    ville: "Servon-sur-Vilaine",
    departement: "Ille-et-Vilaine",
    region: "Bretagne",
    pays: "FR",
    /** Coordonnées du marqueur de carte de l'ancien site. */
    latitude: 48.1257967,
    longitude: -1.4660849,
  },

  /*
   * Deux numéros : le fixe est celui du site, le mobile celui de la fiche
   * PagesJaunes. Le client confirme que le fixe bascule sur le mobile sans
   * réponse : on affiche le fixe en premier, le mobile en second.
   */
  telephones: [
    { libelle: "Fixe", affichage: "02 23 07 77 44", tel: "+33223077744" },
    { libelle: "Mobile", affichage: "06 46 91 19 83", tel: "+33646911983" },
  ],
  email: "contact@accesspubcom.fr",

  /** Communiqués par le client (fiche Google). */
  horaires: [
    { jours: "Lundi – vendredi", heures: "9 h – 12 h 30, 13 h 30 – 17 h 30" },
  ] as Horaire[] | null,

  /** « Bassin rennais, et plus sur demande » — formulation du client. */
  zone: {
    principale: "le bassin rennais",
    etendue: "et plus sur demande",
  },

  /*
   * LinkedIn : l'ancien site pointe vers l'espace d'administration de la
   * page (company/105690855/admin/dashboard). L'adresse publique répond
   * mais n'a pas été confirmée par le client : elle n'est pas affichée
   * tant qu'elle ne l'est pas.
   */
  reseaux: [
    { nom: "Facebook", url: "https://www.facebook.com/accesspubcom" },
    { nom: "Instagram", url: "https://www.instagram.com/accesspubcom/" },
  ] as Reseau[],
  linkedinAConfirmer: "https://www.linkedin.com/company/105690855/",

  /** Deux personnes, d'après le client. */
  equipe: [
    { nom: "Salahadine Abdraman", role: "Gérant" },
    { nom: "Nolan Guesdon", role: "Graphiste et poseur" },
  ],

  /*
   * Mentions légales. Registre national des entreprises, consulté le
   * 17/09/2026. Le client a confirmé que c'est la SARL qui édite le site.
   */
  raisonSociale: "ACCESS PUB COM",
  formeJuridique: "Société à responsabilité limitée (SARL)",
  siren: "993 818 293",
  siret: "993 818 293 00017",
  tvaIntracommunautaire: "FR35 993 818 293",
  ape: "73.11Z — Activités des agences de publicité",
  dateCreation: "2025-11-01",
  /** Convention collective des entreprises de publicité. */
  idcc: "0086",
  /** Représentant légal, donc directeur de la publication du site. */
  dirigeant: { nom: "Salahadine Abdraman", qualite: "Gérant" },
  /**
   * Le greffe compétent pour Servon-sur-Vilaine est celui de Rennes et le
   * numéro RCS est le SIREN ; la mention est à confirmer sur le Kbis avant
   * mise en ligne.
   */
  rcs: { valeur: "RCS Rennes 993 818 293", aConfirmer: true },
  /** Absent du registre : figure sur le Kbis ou les statuts. */
  capitalSocial: null as string | null,

  /** Adresse relevée sur les pages légales de netlify.com le 18/09/2026. */
  hebergeur: {
    nom: "Netlify, Inc.",
    adresse: "101 2nd Street, Suite 575, San Francisco, CA 94105, États-Unis",
    url: "https://www.netlify.com",
    confidentialite: "https://www.netlify.com/privacy/",
  },
} as const;

export type Entreprise = typeof entreprise;
