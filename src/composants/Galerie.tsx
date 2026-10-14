import { Photo } from "./Photo";
import type { Media } from "@/lib/medias";
import { cn } from "@/lib/cn";

/**
 * Mosaïque en colonnes CSS : les portraits et les carrés du stock s'y
 * empilent sans recadrage. Aucun script. Chaque cadre porte le rapport de
 * sa photo, la mosaïque est donc en place avant le chargement des images.
 */
export function Galerie({
  medias,
  colonnes = 3,
  espacee = false,
  className,
  titreAccessible,
}: {
  medias: Media[];
  colonnes?: 2 | 3 | 4;
  /** Plus d'air entre les photos, quand la galerie est le sujet de la page. */
  espacee?: boolean;
  className?: string;
  titreAccessible?: string;
}) {
  if (medias.length === 0) return null;
  const classesColonnes =
    colonnes === 4
      ? "columns-2 md:columns-3 xl:columns-4"
      : colonnes === 2
        ? "columns-1 sm:columns-2"
        : "columns-2 lg:columns-3";
  const sizes =
    colonnes === 4
      ? "(min-width:1280px) 25vw, (min-width:768px) 33vw, 50vw"
      : colonnes === 2
        ? "(min-width:640px) 50vw, 100vw"
        : "(min-width:1024px) 33vw, 50vw";
  return (
    <ul aria-label={titreAccessible} className={cn(classesColonnes, espacee ? "gap-5 sm:gap-8" : "gap-3 sm:gap-4", className)}>
      {medias.map((m) => (
        <li key={m.nom} className={cn("break-inside-avoid", espacee ? "mb-5 sm:mb-8" : "mb-3 sm:mb-4")}>
          <div className="relative overflow-hidden bg-noir-2" style={{ aspectRatio: `${m.largeur} / ${m.hauteur}` }}>
            <Photo media={m} remplir sizes={sizes} />
          </div>
        </li>
      ))}
    </ul>
  );
}
