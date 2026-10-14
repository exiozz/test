import { EtatVide } from "@/composants/EtatVide";
import { PageLegale } from "@/composants/PageLegale";
import { entreprise as e } from "@/contenu/entreprise";
import { metadonnees } from "@/lib/seo";

export const metadata = metadonnees({
  titre: "Mentions légales",
  description: "Mentions légales du site accesspubcom.fr, édité par la SARL Access Pub Com à Servon-sur-Vilaine.",
  chemin: "/mentions-legales",
  indexable: false,
});

export default function PageMentionsLegales() {
  return (
    <PageLegale titre="Mentions légales" chemin="/mentions-legales" miseAJour="17 septembre 2026">
      <section>
        <h2>Éditeur du site</h2>
        <dl>
          <dt>Raison sociale</dt>
          <dd>
            {e.raisonSociale} — {e.formeJuridique}
          </dd>
          <dt>Siège social</dt>
          <dd>
            {e.adresse.rue}, {e.adresse.codePostal} {e.adresse.ville}
          </dd>
          <dt>SIREN / SIRET</dt>
          <dd>
            {e.siren} / {e.siret}
          </dd>
          <dt>Immatriculation</dt>
          <dd>{e.rcs.valeur}</dd>
          <dt>TVA intracommunautaire</dt>
          <dd>{e.tvaIntracommunautaire}</dd>
          <dt>Code APE</dt>
          <dd>{e.ape}</dd>
          <dt>Téléphone</dt>
          <dd>{e.telephones.map((t) => t.affichage).join(" · ")}</dd>
          <dt>E-mail</dt>
          <dd>
            <a href={`mailto:${e.email}`}>{e.email}</a>
          </dd>
        </dl>
        {e.capitalSocial ? (
          <p>Capital social : {e.capitalSocial}.</p>
        ) : (
          <EtatVide
            className="mt-6"
            etiquette="À compléter avant mise en ligne"
            titre="Capital social"
            explication="Le montant du capital social ne figure pas au registre national des entreprises ; il est indiqué sur le Kbis ou dans les statuts de la société."
          />
        )}
        {e.rcs.aConfirmer ? (
          <EtatVide
            className="mt-4"
            etiquette="À confirmer sur le Kbis"
            titre="Numéro RCS et greffe"
            explication="Le greffe compétent pour Servon-sur-Vilaine est celui de Rennes et le numéro d'immatriculation reprend le SIREN. La mention exacte est à vérifier sur l'extrait Kbis."
          />
        ) : null}
      </section>

      <section>
        <h2>Directeur de la publication</h2>
        <p>
          {e.dirigeant.nom}, {e.dirigeant.qualite.toLowerCase()}.
        </p>
      </section>

      <section>
        <h2>Hébergement</h2>
        <p>
          {e.hebergeur.nom}, {e.hebergeur.adresse} —{" "}
          <a href={e.hebergeur.url} rel="noopener">
            {e.hebergeur.url.replace("https://", "")}
          </a>
          .
        </p>
      </section>

      <section>
        <h2>Propriété intellectuelle</h2>
        <p>
          Les textes, photographies de réalisations et éléments graphiques de ce site ne peuvent
          être reproduits sans l’accord écrit préalable d’{e.nom}. Les enseignes, véhicules et
          vitrines photographiés restent la propriété de leurs titulaires.
        </p>
      </section>

      <section>
        <h2>Données personnelles et cookies</h2>
        <p>
          Le traitement des données transmises par le formulaire de contact est décrit dans la{" "}
          <a href="/politique-de-confidentialite">politique de confidentialité</a>. Le site ne dépose
          aucun cookie et n’utilise aucun outil de mesure d’audience.
        </p>
      </section>
    </PageLegale>
  );
}
