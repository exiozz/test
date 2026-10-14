import { defineArrayMember, defineField, defineType } from "sanity";

/*
 * Les adresses des pages sont fixées dans le code du site : un métier dont
 * l'adresse n'est pas dans cette liste n'aurait aucune page pour l'afficher.
 */
const adressesConnues = [
  "enseignes",
  "signaletique",
  "covering-marquage-publicitaire",
  "textiles",
  "imprimerie-objets-publicitaires",
  "decoration-interieur",
  "studio-graphique",
];

/** Un intitulé et une phrase : les différentes enseignes, les techniques textiles, les avantages. */
export const entree = defineType({
  name: "entree",
  title: "Entrée",
  type: "object",
  fields: [
    defineField({
      name: "titre",
      title: "Intitulé",
      type: "string",
      validation: (Rule) => Rule.required(),
    }),
    defineField({
      name: "texte",
      title: "Texte",
      type: "text",
      rows: 3,
      validation: (Rule) => Rule.required(),
    }),
  ],
  preview: { select: { title: "titre", subtitle: "texte" } },
});

/** Un titre suivi d'un ou plusieurs paragraphes. */
export const bloc = defineType({
  name: "bloc",
  title: "Bloc",
  type: "object",
  fields: [
    defineField({
      name: "titre",
      title: "Titre",
      type: "string",
      validation: (Rule) => Rule.required(),
    }),
    defineField({
      name: "paragraphes",
      title: "Paragraphes",
      description: "Un élément par paragraphe.",
      type: "array",
      of: [defineArrayMember({ type: "text", rows: 4 })],
      validation: (Rule) => Rule.required().min(1),
    }),
  ],
  preview: {
    select: { title: "titre", premier: "paragraphes.0" },
    prepare: ({ title, premier }) => ({ title, subtitle: premier }),
  },
});

export const metier = defineType({
  name: "metier",
  title: "Métier",
  type: "document",
  groups: [
    { name: "contenu", title: "Textes de la page", default: true },
    { name: "reglages", title: "Adresse et référencement" },
  ],
  orderings: [
    {
      name: "ordre",
      title: "Ordre du menu",
      by: [{ field: "ordre", direction: "asc" }],
    },
  ],
  fields: [
    defineField({
      name: "nom",
      title: "Nom du métier",
      description: "Tel qu'il apparaît dans le menu et sur la page d'accueil. Court.",
      type: "string",
      group: "contenu",
      validation: (Rule) => Rule.required(),
    }),
    defineField({
      name: "titre",
      title: "Titre de la page",
      description: "Le grand titre en haut de la page.",
      type: "string",
      group: "contenu",
      validation: (Rule) => Rule.required(),
    }),
    defineField({
      name: "accroche",
      title: "Accroche",
      description: "La phrase placée sous le grand titre. Peut rester vide.",
      type: "string",
      group: "contenu",
    }),
    defineField({
      name: "introduction",
      title: "Introduction",
      description: "Les premiers paragraphes de la page, un élément par paragraphe.",
      type: "array",
      group: "contenu",
      of: [defineArrayMember({ type: "text", rows: 4 })],
      initialValue: [],
      validation: (Rule) => Rule.required().min(1),
    }),
    defineField({
      name: "blocs",
      title: "Encadrés",
      description:
        "Les encadrés titrés qui suivent l'introduction, par exemple « Sur toutes les surfaces » ou « Petite imprimerie ». Peut rester vide.",
      type: "array",
      group: "contenu",
      of: [
        defineArrayMember({
          type: "object",
          name: "blocIllustre",
          title: "Encadré",
          fields: [
            ...bloc.fields,
            defineField({
              name: "media",
              title: "Photo",
              description:
                "Nom de la photo dans l'inventaire du site, sans extension (par exemple image00040). Laisser vide s'il n'y a pas de photo.",
              type: "string",
              validation: (Rule) =>
                Rule.regex(/^([a-z0-9._-]+)?$/i).error(
                  "Le nom ne doit contenir ni espace, ni accent, ni extension.",
                ),
            }),
          ],
          preview: bloc.preview,
        }),
      ],
      initialValue: [],
    }),
    defineField({
      name: "entrees",
      title: "Liste courte",
      description:
        "La liste des types ou des techniques, par exemple « Les différentes enseignes » : un intitulé et une phrase par entrée. À laisser vide si la page n'en a pas.",
      type: "object",
      group: "contenu",
      options: { collapsible: true },
      fields: [
        defineField({
          name: "chapo",
          title: "Phrase d'introduction",
          description: "Facultative, affichée sous le titre de la liste.",
          type: "text",
          rows: 2,
        }),
        defineField({
          name: "titre",
          title: "Titre de la liste",
          description: "Peut rester vide : la liste s'affiche alors sans titre.",
          type: "string",
        }),
        defineField({
          name: "liste",
          title: "Entrées",
          type: "array",
          of: [defineArrayMember({ type: "entree" })],
          initialValue: [],
          validation: (Rule) => Rule.required().min(1),
        }),
        defineField({
          name: "conclusion",
          title: "Phrase de conclusion",
          description: "Facultative, affichée sous la liste.",
          type: "text",
          rows: 2,
        }),
      ],
    }),
    defineField({
      name: "complement",
      title: "Plus d'informations",
      description:
        "Le développement long, replié sous « Plus d'informations » en bas de la page. À laisser vide si la page n'en a pas.",
      type: "object",
      group: "contenu",
      options: { collapsible: true, collapsed: true },
      fields: [
        defineField({
          name: "titre",
          title: "Titre du volet",
          description: "Par exemple « Plus d'informations sur nos enseignes et services ».",
          type: "string",
          validation: (Rule) => Rule.required(),
        }),
        defineField({
          name: "introduction",
          title: "Introduction",
          description: "Un élément par paragraphe.",
          type: "array",
          of: [defineArrayMember({ type: "text", rows: 4 })],
          initialValue: [],
        }),
        defineField({
          name: "titreTypes",
          title: "Titre de la partie « types »",
          description: "Par exemple « Types d'Enseignes ». Peut rester vide.",
          type: "string",
        }),
        defineField({
          name: "types",
          title: "Types",
          description: "Un titre et un ou plusieurs paragraphes par type.",
          type: "array",
          of: [defineArrayMember({ type: "bloc" })],
          initialValue: [],
        }),
        defineField({
          name: "titreAvantages",
          title: "Titre de la partie « avantages »",
          description: "Par exemple « Avantages de Nos Enseignes ». Peut rester vide.",
          type: "string",
        }),
        defineField({
          name: "avantages",
          title: "Avantages",
          description: "Un intitulé et une phrase par avantage.",
          type: "array",
          of: [defineArrayMember({ type: "entree" })],
          initialValue: [],
        }),
        defineField({
          name: "conclusion",
          title: "Conclusion",
          description: "Le paragraphe de fin. Peut rester vide.",
          type: "text",
          rows: 4,
        }),
      ],
    }),
    defineField({
      name: "lienExterne",
      title: "Lien vers un autre site",
      description:
        "Un lien cité en bas de page, par exemple vers le catalogue d'objets publicitaires. À laisser vide s'il n'y en a pas.",
      type: "object",
      group: "contenu",
      options: { collapsible: true, collapsed: true },
      fields: [
        defineField({
          name: "libelle",
          title: "Texte du lien",
          type: "string",
          validation: (Rule) => Rule.required(),
        }),
        defineField({
          name: "url",
          title: "Adresse",
          description: "Adresse complète, en commençant par https://",
          type: "url",
          validation: (Rule) => Rule.required().uri({ scheme: ["http", "https"] }),
        }),
      ],
    }),
    defineField({
      name: "slug",
      title: "Adresse de la page",
      description:
        "La fin de l'adresse de la page sur le site (accesspubcom.fr/enseignes, par exemple). Elle est fixée par le site : ne pas la modifier.",
      type: "slug",
      group: "reglages",
      options: { source: "nom", maxLength: 60 },
      validation: (Rule) =>
        Rule.required().custom((valeur?: { current?: string }) => {
          if (!valeur?.current) return true;
          return adressesConnues.includes(valeur.current)
            ? true
            : `Adresse inconnue du site. Adresses possibles : ${adressesConnues.join(", ")}.`;
        }),
    }),
    defineField({
      name: "ordre",
      title: "Ordre",
      description: "Position dans le menu et sur la page d'accueil : 1 pour le premier.",
      type: "number",
      group: "reglages",
      validation: (Rule) => Rule.required().integer().min(1),
    }),
    defineField({
      name: "description",
      title: "Résumé pour les moteurs de recherche",
      description:
        "Une ou deux phrases affichées sous le titre dans les résultats de recherche. 160 caractères au plus.",
      type: "text",
      rows: 3,
      group: "reglages",
      validation: (Rule) => [
        Rule.required(),
        Rule.max(160).warning("Au-delà de 160 caractères, la fin est coupée dans les résultats."),
      ],
    }),
  ],
  preview: {
    select: { title: "nom", ordre: "ordre", adresse: "slug.current" },
    prepare: ({ title, ordre, adresse }) => ({
      title: ordre ? `${ordre}. ${title}` : title,
      subtitle: adresse ? `/${adresse}` : "Adresse manquante",
    }),
  },
});
