import Image from "next/image";
import type { Media } from "@/lib/medias";
import { cn } from "@/lib/cn";

/**
 * Une photo de l'inventaire, via next/image. En mode `remplir`, l'image
 * occupe son conteneur (qui doit être positionné et dimensionné).
 */
export function Photo({
  media,
  sizes,
  className,
  classeImage,
  priorite = false,
  remplir = false,
  position,
}: {
  media: Media;
  sizes: string;
  className?: string;
  classeImage?: string;
  priorite?: boolean;
  remplir?: boolean;
  /** object-position, quand le sujet n'est pas au centre. */
  position?: string;
}) {
  if (remplir) {
    return (
      <Image
        src={media.src}
        alt={media.alt}
        fill
        sizes={sizes}
        priority={priorite}
        fetchPriority={priorite ? "high" : undefined}
        style={position ? { objectPosition: position } : undefined}
        className={cn("object-cover", className, classeImage)}
      />
    );
  }
  return (
    <Image
      src={media.src}
      alt={media.alt}
      width={media.largeur}
      height={media.hauteur}
      sizes={sizes}
      priority={priorite}
      fetchPriority={priorite ? "high" : undefined}
      className={cn("h-auto w-full", className, classeImage)}
    />
  );
}
