import Image from "next/image";
import { media } from "@/lib/medias";
import { cn } from "@/lib/cn";

/**
 * Le logo du client : « access » et « Pub Com » en blanc, le P en cyan,
 * magenta et jaune. Il n'existe qu'en PNG (12 463 px de large) tant que le
 * fichier vectoriel n'a pas été fourni ; next/image en sert une version
 * réduite. Sur fond clair, les lettres blanches disparaîtraient : on
 * bascule sur un logotype typographique.
 */
export function Logo({ className, clair = false }: { className?: string; clair?: boolean }) {
  const logo = media("logo-apc-png-v2");

  if (clair || !logo) {
    return (
      <span className={cn("inline-flex items-baseline gap-2", className)}>
        <span className="chasse-large text-xl font-extrabold uppercase leading-none">
          Access
        </span>
        <span className="text-xl font-extrabold italic leading-none">Pub Com</span>
      </span>
    );
  }

  return (
    <Image
      src={logo.src}
      alt="Access Pub Com"
      width={logo.largeur}
      height={logo.hauteur}
      priority
      sizes="140px"
      className={cn("h-11 w-auto sm:h-12", className)}
    />
  );
}
