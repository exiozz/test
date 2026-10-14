import { EtatVide } from "@/composants/EtatVide";
import { PageLegale } from "@/composants/PageLegale";
import { entreprise as e } from "@/contenu/entreprise";
import { metadonnees } from "@/lib/seo";

export const metadata = metadonnees({
  titre: "Politique de confidentialité",
  description: "Données collectées par le formulaire de contact d'accesspubcom.fr, destinataires, durée de conservation et droits des personnes.",
  chemin: "/politique-de-confidentialite",
  indexable: false,
});

export default function PagePolitiqueConfidentialite() {
  return (
    <PageLegale titre="Politique de confidentialité" chemin="/politique-de-confidentialite" miseAJour="17 septembre 2026">
      <section>
        <h2>Responsable du traitement</h2>
        <p>
          {e.raisonSociale}, {e.formeJuridique.toLowerCase()}, {e.adresse.rue}, {e.adresse.codePostal}{" "}
          {e.adresse.ville}, représentée par son {e.dirigeant.qualite.toLowerCase()},{" "}
          {e.dirigeant.nom}. Contact : <a href={`mailto:${e.email}`}>{e.email}</a>.
        </p>
      </section>

      <section>
        <h2>Ce que le site collecte</h2>
        <p>
          Le site ne collecte des données personnelles que lorsque vous remplissez le formulaire de
          contact : nom de l’entreprise, nom du contact, adresse e-mail, numéro de téléphone, objet de
          la demande et message éventuel. Ces informations servent uniquement à répondre à votre
          demande.
        </p>
        <p>
          La base légale de ce traitement est votre consentement, donné en cochant la case prévue à
          cet effet, et l’intérêt légitime d’{e.nom} à répondre aux sollicitations qui lui sont
          adressées.
        </p>
      </section>

      <section>
        <h2>Destinataires et sous-traitants</h2>
        <p>
          Les messages sont adressés à la boîte {e.email}, hébergée chez IONOS SE (Montabaur,
          Allemagne). L’envoi depuis le site est assuré par Resend, Inc. (San Francisco, États-Unis),
          service d’acheminement de courriels ; les données transitent par ses serveurs le temps de
          l’expédition. Le site lui-même est hébergé par {e.hebergeur.nom}. Aucune donnée n’est cédée
          ni vendue à des tiers.
        </p>
        <h3>Transferts hors de l’Union européenne</h3>
        <p>
          Resend et Netlify sont des sociétés établies aux États-Unis : les données qui transitent par
          le formulaire peuvent donc être traitées hors de l’Union européenne. Chacun de ces
          prestataires décrit dans sa propre politique de confidentialité le cadre juridique qu’il
          applique à ces transferts :{" "}
          <a href="https://resend.com/legal/privacy-policy" rel="noopener">
            politique de confidentialité de Resend
          </a>{" "}
          et{" "}
          <a href={e.hebergeur.confidentialite} rel="noopener">
            politique de confidentialité de Netlify
          </a>
          . La boîte de réception, elle, est hébergée par IONOS dans l’Union européenne (
          <a href="https://www.ionos.fr/terms-gtc/clause-de-confidentialite/" rel="noopener">
            politique de confidentialité d’IONOS
          </a>
          ).
        </p>
      </section>

      <section>
        <h2>Durée de conservation</h2>
        <p>
          Les messages reçus sont conservés le temps nécessaire au traitement de la demande, et au
          plus douze mois après le dernier échange, sauf relation commerciale engagée — les données
          relèvent alors de la gestion des devis et de la facturation.
        </p>
        <EtatVide
          className="mt-6"
          etiquette="À confirmer avant mise en ligne"
          titre="Durée de conservation"
          explication="Les douze mois ci-dessus sont une proposition ; la durée réelle est à fixer par Access Pub Com."
        />
      </section>

      <section>
        <h2>Vos droits</h2>
        <p>
          Vous disposez d’un droit d’accès, de rectification, d’effacement et d’opposition sur vos
          données, ainsi que du droit de retirer votre consentement à tout moment. Écrivez à{" "}
          <a href={`mailto:${e.email}`}>{e.email}</a> ou par courrier à l’adresse du siège. Vous
          pouvez également saisir la CNIL (<a href="https://www.cnil.fr" rel="noopener">cnil.fr</a>).
        </p>
      </section>

      <section>
        <h2>Cookies et mesure d’audience</h2>
        <p>
          Le site ne dépose aucun cookie, ni de suivi, ni de mesure d’audience, ni publicitaire. Il
          ne charge aucune ressource depuis des services tiers au moment de la consultation — les
          polices de caractères sont servies depuis le site lui-même. Aucun bandeau de consentement
          n’est donc nécessaire. Les liens vers Facebook, Instagram ou le plan d’accès ouvrent des
          sites qui ont leur propre politique.
        </p>
      </section>
    </PageLegale>
  );
}
