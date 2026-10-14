import { cn } from "@/lib/cn";

/**
 * État vide explicite : partout où une donnée n'a pas été communiquée par
 * le client. Ne jamais remplacer par une valeur d'exemple.
 */
export function EtatVide({
  etiquette = "À compléter",
  titre,
  explication,
  className,
}: {
  etiquette?: string;
  titre: string;
  explication: string;
  className?: string;
}) {
  return (
    <div className={cn("border border-dashed border-current/40 px-5 py-5", className)}>
      <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="text-lg font-bold">{titre}</span>
        <span className="repere text-jaune [.clair_&]:text-magenta-fonce">{etiquette}</span>
      </p>
      <p className="mt-1.5 max-w-prose text-[15px] leading-relaxed opacity-80">{explication}</p>
    </div>
  );
}
