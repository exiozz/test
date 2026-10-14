import { defineArrayMember, defineField, defineType } from "sanity";

/**
 * Ce que le client doit pouvoir changer seul : horaires, réseaux, numéros.
 * Le reste des coordonnées (adresse, mentions légales) reste dans le code.
 */
export const parametres = defineType({
  name: "parametres",
  title: "Paramètres du site",
  type: "document",
  fields: [
    defineField({
      name: "horaires",
      title: "Horaires d'ouverture",
      description:
        "Une ligne par plage : les jours, puis les heures. Affichés sur l'accueil, la page de contact et en bas de chaque page.",
      type: "array",
      of: [
        defineArrayMember({
          type: "object",
          name: "horaire",
          title: "Plage horaire",
          fields: [
            defineField({
              name: "jours",
              title: "Jours",
              description: "Par exemple « Lundi – vendredi ».",
              type: "string",
              validation: (Rule) => Rule.required(),
            }),
            defineField({
              name: "heures",
              title: "Heures",
              description: "Par exemple « 9 h – 12 h 30, 13 h 30 – 17 h 30 ».",
              type: "string",
              validation: (Rule) => Rule.required(),
            }),
          ],
          preview: { select: { title: "jours", subtitle: "heures" } },
        }),
      ],
    }),
    defineField({
      name: "reseaux",
      title: "Réseaux sociaux",
      description: "Les liens affichés en bas de chaque page.",
      type: "array",
      of: [
        defineArrayMember({
          type: "object",
          name: "reseau",
          title: "Réseau",
          fields: [
            defineField({
              name: "nom",
              title: "Nom",
              description: "Par exemple « Facebook » ou « Instagram ».",
              type: "string",
              validation: (Rule) => Rule.required(),
            }),
            defineField({
              name: "url",
              title: "Adresse de la page",
              description: "Adresse complète, en commençant par https://",
              type: "url",
              validation: (Rule) => Rule.required().uri({ scheme: ["http", "https"] }),
            }),
          ],
          preview: { select: { title: "nom", subtitle: "url" } },
        }),
      ],
    }),
    defineField({
      name: "telephones",
      title: "Téléphones",
      description:
        "Le premier de la liste est celui mis en avant sur les pages. Les autres suivent en bas de page et sur la page de contact.",
      type: "array",
      of: [
        defineArrayMember({
          type: "object",
          name: "telephone",
          title: "Téléphone",
          fields: [
            defineField({
              name: "libelle",
              title: "Libellé",
              description: "Par exemple « Fixe » ou « Mobile ».",
              type: "string",
              validation: (Rule) => Rule.required(),
            }),
            defineField({
              name: "affichage",
              title: "Numéro tel qu'il s'affiche",
              description: "Par exemple « 02 23 07 77 44 ».",
              type: "string",
              validation: (Rule) => Rule.required(),
            }),
            defineField({
              name: "tel",
              title: "Numéro à composer",
              description:
                "Le même numéro au format international, sans espace : +33 puis le numéro sans le 0 (par exemple +33223077744). C'est lui qu'un téléphone compose quand on touche le numéro.",
              type: "string",
              validation: (Rule) => [
                Rule.required(),
                Rule.regex(/^\+[0-9]{8,15}$/).error(
                  "Format attendu : + suivi des chiffres, sans espace (par exemple +33223077744).",
                ),
              ],
            }),
          ],
          preview: { select: { title: "affichage", subtitle: "libelle" } },
        }),
      ],
    }),
  ],
  preview: { prepare: () => ({ title: "Paramètres du site" }) },
});
