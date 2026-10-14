"use client";

import { useEffect, useRef } from "react";
import { cn } from "@/lib/cn";

/**
 * Déclenche un effet d'entrée quand l'élément arrive à l'écran.
 * `apparait` : fondu et légère montée. `pose` : révélation en biais, comme
 * un adhésif marouflé de gauche à droite. Sans JavaScript, le contenu est
 * visible d'emblée (voir globals.css) ; sous prefers-reduced-motion aussi.
 *
 * L'état visible est posé directement sur le DOM : pas de nouveau rendu
 * React pour un attribut que seule la feuille de style lit. Un élément déjà
 * à l'écran à l'hydratation est révélé tout de suite ; les autres attendent
 * l'observateur, avec un filet sur le défilement pour ceux qu'on aurait
 * dépassés entre-temps.
 */
export function Apparait({
  children,
  className,
  effet = "apparait",
  delai = 0,
  as: Tag = "div",
}: {
  children: React.ReactNode;
  className?: string;
  effet?: "apparait" | "pose";
  delai?: number;
  as?: "div" | "section" | "li" | "article" | "figure";
}) {
  const ref = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    document.documentElement.dataset.pret = "1";

    const reveler = () => {
      el.dataset.visible = "true";
    };

    if (el.getBoundingClientRect().top < window.innerHeight * 0.9) {
      reveler();
      return;
    }
    if (typeof IntersectionObserver === "undefined") {
      reveler();
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting || entry.boundingClientRect.bottom < 0) {
            reveler();
            arreter();
          }
        }
      },
      { rootMargin: "0px 0px -10% 0px", threshold: 0.05 },
    );
    const surDefilement = () => {
      if (el.getBoundingClientRect().top < window.innerHeight * 0.9) {
        reveler();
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
    <Tag
      ref={ref as never}
      data-visible="false"
      style={delai ? { transitionDelay: `${delai}ms` } : undefined}
      className={cn(effet, className)}
    >
      {children}
    </Tag>
  );
}
