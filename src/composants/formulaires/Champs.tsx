"use client";

import Link from "next/link";
import { useId } from "react";
import { cn } from "@/lib/cn";

const styleControle =
  "w-full border border-filet bg-white px-4 py-3.5 text-[16px] text-noir transition-colors duration-200 placeholder:text-gris-fonce/60 hover:border-gris-fonce focus:border-noir focus:outline-none";

function Erreur({ id, erreurs }: { id: string; erreurs?: string[] }) {
  if (!erreurs?.length) return null;
  return (
    <p id={id} className="mt-2 flex gap-2 text-sm font-semibold text-magenta-fonce">
      <span aria-hidden="true" className="mt-[5px] block h-2.5 w-2.5 shrink-0 bg-magenta-fonce" />
      {erreurs[0]}
    </p>
  );
}

function Libelle({ htmlFor, children, requis }: { htmlFor: string; children: React.ReactNode; requis?: boolean }) {
  return (
    <label htmlFor={htmlFor} className="block text-sm font-bold text-noir">
      {children}
      {requis ? (
        <span className="ml-1 text-gris-fonce" aria-hidden="true">
          *
        </span>
      ) : (
        <span className="ml-2 text-xs font-normal text-gris-fonce">(facultatif)</span>
      )}
    </label>
  );
}

type BaseProps = {
  nom: string;
  libelle: string;
  erreurs?: string[];
  requis?: boolean;
  className?: string;
};

function describedBy(idErreur: string, erreurs?: string[]) {
  return erreurs?.length ? idErreur : undefined;
}

export function ChampTexte({
  nom,
  libelle,
  erreurs,
  requis = true,
  className,
  type = "text",
  ...props
}: BaseProps & React.InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  const idErreur = `${id}-erreur`;
  return (
    <div className={className}>
      <Libelle htmlFor={id} requis={requis}>
        {libelle}
      </Libelle>
      <input
        {...props}
        id={id}
        name={nom}
        type={type}
        required={requis}
        aria-invalid={erreurs?.length ? true : undefined}
        aria-describedby={describedBy(idErreur, erreurs)}
        className={cn(styleControle, "mt-2", erreurs?.length && "border-magenta-fonce")}
      />
      <Erreur id={idErreur} erreurs={erreurs} />
    </div>
  );
}

export function ChampZone({
  nom,
  libelle,
  erreurs,
  requis = true,
  className,
  ...props
}: BaseProps & React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const id = useId();
  const idErreur = `${id}-erreur`;
  return (
    <div className={className}>
      <Libelle htmlFor={id} requis={requis}>
        {libelle}
      </Libelle>
      <textarea
        {...props}
        id={id}
        name={nom}
        rows={props.rows ?? 6}
        required={requis}
        aria-invalid={erreurs?.length ? true : undefined}
        aria-describedby={describedBy(idErreur, erreurs)}
        className={cn(styleControle, "mt-2 resize-y", erreurs?.length && "border-magenta-fonce")}
      />
      <Erreur id={idErreur} erreurs={erreurs} />
    </div>
  );
}

export function ChampListe({
  nom,
  libelle,
  erreurs,
  requis = true,
  className,
  options,
  defaultValue,
  ...props
}: BaseProps & React.SelectHTMLAttributes<HTMLSelectElement> & { options: readonly { valeur: string; libelle: string }[] }) {
  const id = useId();
  const idErreur = `${id}-erreur`;
  return (
    <div className={className}>
      <Libelle htmlFor={id} requis={requis}>
        {libelle}
      </Libelle>
      {/* React n'applique defaultValue à un <select> qu'au montage : la clé
          force un nouveau montage pour que le choix survive à la remise à zéro
          du formulaire après l'action, comme les autres champs. */}
      <select
        {...props}
        key={String(defaultValue ?? "")}
        id={id}
        name={nom}
        required={requis}
        defaultValue={defaultValue ?? ""}
        aria-invalid={erreurs?.length ? true : undefined}
        aria-describedby={describedBy(idErreur, erreurs)}
        className={cn(styleControle, "mt-2", erreurs?.length && "border-magenta-fonce")}
      >
        <option value="" disabled>
          Sélectionnez une option
        </option>
        {options.map((o) => (
          <option key={o.valeur} value={o.valeur}>
            {o.libelle}
          </option>
        ))}
      </select>
      <Erreur id={idErreur} erreurs={erreurs} />
    </div>
  );
}

/** Champ piège, invisible à l'écran et retiré de l'ordre de tabulation. */
export function ChampPiege() {
  return (
    <div aria-hidden="true" className="absolute left-[-9999px] top-auto h-px w-px overflow-hidden">
      <label htmlFor="piege-site">Ne remplissez pas ce champ</label>
      <input id="piege-site" type="text" name="piege" tabIndex={-1} autoComplete="off" defaultValue="" />
    </div>
  );
}

export function Consentement({ coche, erreurs }: { coche?: boolean; erreurs?: string[] }) {
  const id = useId();
  const idErreur = `${id}-erreur`;
  return (
    <div>
      <div className="flex gap-3">
        <input
          id={id}
          name="consentement"
          type="checkbox"
          required
          defaultChecked={coche}
          aria-invalid={erreurs?.length ? true : undefined}
          aria-describedby={erreurs?.length ? idErreur : undefined}
          className="mt-0.5 h-5 w-5 shrink-0 accent-noir"
        />
        <label htmlFor={id} className="text-sm leading-relaxed text-gris-fonce">
          J’accepte que les informations transmises soient utilisées par Access Pub Com pour
          traiter ma demande. Elles ne sont ni cédées ni revendues. Voir la{" "}
          <Link href="/politique-de-confidentialite" className="lien">
            politique de confidentialité
          </Link>
          .
        </label>
      </div>
      <Erreur id={idErreur} erreurs={erreurs} />
    </div>
  );
}
