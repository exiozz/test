import { defineConfig } from "sanity";
import { structureTool, type StructureResolver } from "sanity/structure";
import { schemaTypes } from "./schemas";

const projectId = process.env.SANITY_STUDIO_PROJECT_ID;
const dataset = process.env.SANITY_STUDIO_DATASET ?? "production";

if (!projectId) {
  throw new Error("SANITY_STUDIO_PROJECT_ID manquant : voir studio/README.md.");
}

/*
 * Les paramètres du site tiennent en un seul document, ouvert directement ;
 * les métiers suivent, dans l'ordre du menu.
 */
const structure: StructureResolver = (S) =>
  S.list()
    .title("Contenu")
    .items([
      S.listItem()
        .title("Paramètres du site")
        .id("parametres")
        .child(S.document().schemaType("parametres").documentId("parametres")),
      S.divider(),
      S.listItem()
        .title("Métiers")
        .schemaType("metier")
        .child(
          S.documentTypeList("metier")
            .title("Métiers")
            .defaultOrdering([{ field: "ordre", direction: "asc" }]),
        ),
    ]);

export default defineConfig({
  name: "default",
  title: "Access Pub Com",
  projectId,
  dataset,
  plugins: [structureTool({ structure })],
  schema: {
    types: schemaTypes,
    // Un seul document de paramètres : on retire « parametres » du menu « Nouveau document ».
    templates: (prev) => prev.filter((t) => t.schemaType !== "parametres"),
  },
  document: {
    // Et on lui refuse suppression, duplication et dépublication.
    actions: (prev, { schemaType }) =>
      schemaType === "parametres"
        ? prev.filter(
            ({ action }) =>
              action === "publish" || action === "discardChanges" || action === "restore",
          )
        : prev,
  },
});
