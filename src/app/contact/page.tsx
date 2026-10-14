import { Conteneur } from "@/composants/Conteneur";
import { JsonLd } from "@/composants/JsonLd";
import { FormulaireContact } from "@/composants/formulaires/FormulaireContact";
import { getParametres } from "@/contenu/source";
import { filAriane } from "@/lib/jsonld";
import { metadonnees } from "@/lib/seo";

export const metadata = metadonnees({
  titre: "Contactez-nous",
  description:
    "Access Pub Com, 14 La Rue Creuse, 35530 Servon-sur-Vilaine. Téléphone 02 23 07 77 44, contact@accesspubcom.fr. Ouvert du lundi au vendredi.",
  chemin: "/contact",
});

export default async function PageContact() {
  const e = await getParametres();
  const lienCarte = `https://www.google.com/maps/search/?api=1&query=${e.adresse.latitude},${e.adresse.longitude}`;

  return (
    <>
      <JsonLd
        data={filAriane([
          { nom: "Accueil", chemin: "/" },
          { nom: "Contact", chemin: "/contact" },
        ])}
      />

      <Conteneur className="pb-16 pt-14 sm:pt-20">
        <h1 className="lettrage text-[2.75rem] sm:text-7xl">Contactez-nous</h1>
        <div className="mt-10 grid gap-x-16 gap-y-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <dl className="space-y-8">
              <div>
                <dt className="repere text-gris">Téléphone</dt>
                <dd className="mt-2 space-y-1">
                  {e.telephones.map((t) => (
                    <a key={t.tel} href={`tel:${t.tel}`} className="lien block text-2xl font-bold sm:text-3xl">
                      {t.affichage}
                    </a>
                  ))}
                </dd>
              </div>
              <div>
                <dt className="repere text-gris">E-mail</dt>
                <dd className="mt-2">
                  <a href={`mailto:${e.email}`} className="lien break-all text-xl font-bold sm:text-2xl">
                    {e.email}
                  </a>
                </dd>
              </div>
              <div>
                <dt className="repere text-gris">Adresse</dt>
                <dd className="mt-2 text-lg">
                  <address className="not-italic">
                    {e.adresse.rue}
                    <br />
                    {e.adresse.codePostal} {e.adresse.ville}
                  </address>
                  <a href={lienCarte} className="lien mt-2 inline-block text-base" rel="noopener">
                    Voir sur la carte
                  </a>
                </dd>
              </div>
              {e.horaires ? (
                <div>
                  <dt className="repere text-gris">Horaires</dt>
                  <dd className="mt-2 text-lg">
                    {e.horaires.map((h) => (
                      <p key={h.jours}>
                        <span className="font-bold">{h.jours}</span>
                        <br />
                        <span className="text-gris">{h.heures}</span>
                      </p>
                    ))}
                  </dd>
                </div>
              ) : null}
            </dl>
          </div>

          <div className="clair px-5 py-8 sm:px-8 sm:py-10 lg:col-span-7">
            <h2 className="text-2xl font-bold">Votre demande</h2>
            <p className="mt-2 text-[15px] text-gris-fonce">
              Les champs marqués d’un astérisque sont obligatoires.
            </p>
            <div className="mt-8">
              <FormulaireContact />
            </div>
          </div>
        </div>
      </Conteneur>
    </>
  );
}
