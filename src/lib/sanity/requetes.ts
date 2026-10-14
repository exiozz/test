/** Projections GROQ alignées sur les types de `src/contenu/types.ts`. */

/*
 * Les tableaux sont ramenés à [] : Sanity n'enregistre pas un tableau vidé
 * de ses éléments, il retire le champ, et les composants itèrent sans test.
 */
const champsMetier = `
  "slug": slug.current,
  nom,
  titre,
  accroche,
  description,
  "introduction": coalesce(introduction, []),
  "blocs": coalesce(blocs[]{ titre, paragraphes, media }, []),
  entrees{ titre, chapo, "liste": coalesce(liste[]{ titre, texte }, []), conclusion },
  complement{
    titre,
    "introduction": coalesce(introduction, []),
    titreTypes,
    "types": coalesce(types[]{ titre, paragraphes }, []),
    titreAvantages,
    "avantages": coalesce(avantages[]{ titre, texte }, []),
    conclusion
  },
  lienExterne{ libelle, url },
  ordre
`;

export const requeteMetiers = `*[_type == "metier"] | order(ordre asc) { ${champsMetier} }`;

export const requeteMetier = `*[_type == "metier" && slug.current == $slug][0] { ${champsMetier} }`;

export const requeteParametres = `*[_type == "parametres"][0] {
  horaires[]{ jours, heures },
  reseaux[]{ nom, url },
  telephones[]{ libelle, affichage, tel }
}`;
