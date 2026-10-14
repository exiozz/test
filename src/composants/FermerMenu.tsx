"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

/** Referme le menu mobile (<details>) après un changement de page ou sur Échap. */
export function FermerMenu() {
  const chemin = usePathname();

  useEffect(() => {
    const menu = document.getElementById("menu-mobile") as HTMLDetailsElement | null;
    if (menu) menu.open = false;
  }, [chemin]);

  useEffect(() => {
    const menu = document.getElementById("menu-mobile") as HTMLDetailsElement | null;
    if (!menu) return;
    // Un lien vers la page courante ne change pas l'adresse : on referme au clic.
    function surClic(e: MouseEvent) {
      if ((e.target as HTMLElement).closest("a")) menu!.open = false;
    }
    menu.addEventListener("click", surClic);
    return () => menu.removeEventListener("click", surClic);
  }, []);

  useEffect(() => {
    function surTouche(e: KeyboardEvent) {
      if (e.key !== "Escape") return;
      const menu = document.getElementById("menu-mobile") as HTMLDetailsElement | null;
      if (menu?.open) {
        menu.open = false;
        menu.querySelector("summary")?.focus();
      }
    }
    document.addEventListener("keydown", surTouche);
    return () => document.removeEventListener("keydown", surTouche);
  }, []);

  return null;
}
