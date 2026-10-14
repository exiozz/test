import { Conteneur } from "./Conteneur";
import { JsonLd } from "./JsonLd";
import { filAriane } from "@/lib/jsonld";

export function PageLegale({
  titre,
  chemin,
  miseAJour,
  children,
}: {
  titre: string;
  chemin: string;
  miseAJour: string;
  children: React.ReactNode;
}) {
  return (
    <div className="clair">
      <JsonLd
        data={filAriane([
          { nom: "Accueil", chemin: "/" },
          { nom: titre, chemin },
        ])}
      />
      <Conteneur className="py-14 sm:py-20">
        <h1 className="lettrage text-[2.5rem] sm:text-6xl">{titre}</h1>
        <p className="repere mt-4 text-gris-fonce">Mis à jour le {miseAJour}</p>
        <div className="mt-12 max-w-[68ch] space-y-10 text-[17px] leading-relaxed text-gris-fonce [&_h2]:text-2xl [&_h2]:font-extrabold [&_h2]:text-noir [&_h3]:mt-6 [&_h3]:text-lg [&_h3]:font-bold [&_h3]:text-noir [&_p]:mt-4 [&_ul]:mt-4 [&_ul]:list-disc [&_ul]:space-y-1.5 [&_ul]:pl-5 [&_dl]:mt-4 [&_dt]:font-bold [&_dt]:text-noir [&_dd]:mb-3 [&_a]:font-semibold [&_a]:text-noir [&_a]:underline [&_a]:decoration-noir [&_a]:decoration-[1.5px] [&_a]:underline-offset-[0.25em] [&_a:hover]:text-magenta-fonce [&_a:hover]:decoration-magenta-fonce">
          {children}
        </div>
      </Conteneur>
    </div>
  );
}
