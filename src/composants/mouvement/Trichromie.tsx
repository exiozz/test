"use client";

import { useEffect, useRef } from "react";
import { cn } from "@/lib/cn";

/**
 * Mot composé en trichromie : trois calques cyan, magenta et jaune en mode
 * écran, qui partent hors repérage et se recalent sur le blanc quand
 * l'élément entre à l'écran. Le texte réel reste dans le flux, transparent ;
 * les calques sont des pseudo-éléments (voir globals.css), le document ne
 * contient donc le titre qu'une fois.
 *
 * Rendu serveur : déjà en repérage (blanc), donc lisible sans script. Le
 * décalage n'est appliqué qu'une fois le script chargé, sur le DOM, et
 * seulement si l'élément n'a pas déjà été dépassé.
 */
export function Trichromie({
  texte,
  className,
  decalage = 14,
}: {
  texte: string;
  className?: string;
  decalage?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    document.documentElement.dataset.pret = "1";
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const rect = el.getBoundingClientRect();
    if (rect.bottom < 0) return;

    const recaler = () => {
      el.dataset.repere = "true";
    };

    el.dataset.repere = "false";

    if (rect.top < window.innerHeight * 0.9 || typeof IntersectionObserver === "undefined") {
      // Déjà à l'écran : on force le calcul du style décalé avant de
      // recaler, pour que la transition parte bien de là.
      void el.offsetWidth;
      recaler();
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting || entry.boundingClientRect.bottom < 0) {
            recaler();
            arreter();
          }
        }
      },
      { threshold: 0.2 },
    );
    const surDefilement = () => {
      if (el.getBoundingClientRect().top < window.innerHeight * 0.9) {
        recaler();
        arreter();
      }
    };
    const arreter = () => {
      observer.disconnect();
      window.removeEventListener("scroll", surDefilement);
    };
    observer.observe(el);
    window.addEventListener("scroll", surDefilement, { passive: true });
    return arreter;
  }, []);

  return (
    <span
      ref={ref}
      className={cn("trichromie", className)}
      data-repere="true"
      data-texte={texte}
      style={{ ["--decalage" as string]: `${decalage}px` }}
    >
      {texte}
      <i aria-hidden="true" data-texte={texte} />
    </span>
  );
}
