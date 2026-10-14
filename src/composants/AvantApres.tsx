"use client";

import { useId, useRef, useState } from "react";
import { Photo } from "./Photo";
import type { Media } from "@/lib/medias";
import { cn } from "@/lib/cn";

/**
 * Comparateur avant / après : les deux photos sont superposées et la seconde
 * se révèle de gauche à droite jusqu'au curseur. Le pointeur est suivi sur
 * le cadre, en continu ; le champ `range`, invisible, porte le clavier et la
 * valeur annoncée aux lecteurs d'écran. Sans JavaScript (classe js absente
 * sur <html>), le cadre est masqué et les deux photos s'affichent côte à côte.
 */
export function AvantApres({
  avant,
  apres,
  legende,
  sizes = "100vw",
  className,
}: {
  avant: Media;
  apres: Media;
  legende: string;
  sizes?: string;
  className?: string;
}) {
  const [position, setPosition] = useState(50);
  const cadre = useRef<HTMLDivElement>(null);
  const champ = useRef<HTMLInputElement>(null);
  const id = useId();
  const arrondie = Math.round(position);

  const placer = (clientX: number) => {
    const el = cadre.current;
    if (!el) return;
    const { left, width } = el.getBoundingClientRect();
    setPosition(Math.min(100, Math.max(0, ((clientX - left) / width) * 100)));
  };

  return (
    <figure className={className}>
      <div
        ref={cadre}
        data-sans-script="masquer"
        className="group relative cursor-ew-resize select-none bg-noir [touch-action:pan-y_pinch-zoom]"
        style={{ aspectRatio: `${avant.largeur} / ${avant.hauteur}` }}
        onPointerDown={(e) => {
          if (e.button !== 0) return;
          e.preventDefault();
          e.currentTarget.setPointerCapture(e.pointerId);
          // Au doigt, un simple appui ne déplace pas le curseur : celui qui
          // touche la photo pour faire défiler la page ne doit rien voir bouger.
          if (e.pointerType !== "touch") placer(e.clientX);
          champ.current?.focus({ preventScroll: true });
        }}
        onPointerMove={(e) => {
          if (e.currentTarget.hasPointerCapture(e.pointerId)) placer(e.clientX);
        }}
        onDragStart={(e) => e.preventDefault()}
      >
        <div className="absolute inset-0">
          <Photo media={avant} remplir sizes={sizes} />
          <span aria-hidden="true" className="repere absolute right-3 top-3 bg-noir px-2.5 py-1.5 text-blanc">
            Avant
          </span>
        </div>
        <div className="absolute inset-0" style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}>
          <Photo media={apres} remplir sizes={sizes} />
          <span aria-hidden="true" className="repere absolute left-3 top-3 bg-noir px-2.5 py-1.5 text-blanc">
            Après
          </span>
        </div>

        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 bg-blanc shadow-[0_0_0_1px_var(--color-noir)]"
          style={{ left: `${position}%` }}
        >
          <span
            className={cn(
              "absolute left-1/2 top-1/2 flex h-11 w-11 -translate-x-1/2 -translate-y-1/2 items-center justify-center gap-1.5 bg-jaune",
              "group-has-focus-visible:outline-3 group-has-focus-visible:outline-offset-3 group-has-focus-visible:outline-blanc",
            )}
          >
            <span className="h-4 w-0.5 bg-noir" />
            <span className="h-4 w-0.5 bg-noir" />
          </span>
        </div>

        <label htmlFor={id} className="sr-only">
          Comparer avant et après
        </label>
        <input
          ref={champ}
          id={id}
          type="range"
          min={0}
          max={100}
          step={1}
          value={arrondie}
          aria-valuetext={texteValeur(arrondie)}
          onChange={(e) => setPosition(Number(e.target.value))}
          className="pointer-events-none absolute inset-0 h-full w-full opacity-0"
        />
      </div>

      <div className="hidden gap-3 sm:grid-cols-2 sm:gap-4 [html:not(.js)_&]:grid">
        <div>
          <Photo media={avant} sizes="(min-width:640px) 50vw, 100vw" className="block bg-noir" />
          <p className="repere mt-2 text-gris">Avant</p>
        </div>
        <div>
          <Photo media={apres} sizes="(min-width:640px) 50vw, 100vw" className="block bg-noir" />
          <p className="repere mt-2 text-gris">Après</p>
        </div>
      </div>

      <figcaption className="repere mt-3 text-gris">{legende}</figcaption>
    </figure>
  );
}

function texteValeur(position: number): string {
  if (position <= 0) return "Avant";
  if (position >= 100) return "Après";
  return `Après ${position} %, avant ${100 - position} %`;
}
