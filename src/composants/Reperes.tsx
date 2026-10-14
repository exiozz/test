import { cn } from "@/lib/cn";

/**
 * Cadre à repères de coupe. Le second élément vide porte les deux équerres
 * du bas (un seul élément n'a que deux pseudo-éléments).
 */
export function Reperes({
  children,
  className,
  couleur,
}: {
  children: React.ReactNode;
  className?: string;
  couleur?: "blanc" | "noir" | "jaune";
}) {
  const teinte =
    couleur === "noir"
      ? "var(--color-noir)"
      : couleur === "jaune"
        ? "var(--color-jaune)"
        : "var(--color-blanc)";
  return (
    <div className={cn("reperes", className)} style={{ ["--repere-couleur" as string]: teinte }}>
      {children}
      <span aria-hidden="true" className="repere-bas absolute inset-0 pointer-events-none" />
    </div>
  );
}
