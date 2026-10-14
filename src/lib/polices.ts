import { Archivo } from "next/font/google";

/**
 * Archivo, une seule famille pour tout le site, en variable sur deux axes :
 * la graisse (100–900) et la chasse (62–125). C'est la chasse qui fait la
 * direction typographique — étroite pour les repères techniques, large et
 * grasse pour les titres, à la manière d'un lettrage d'enseigne.
 *
 * Servie depuis notre origine (next/font la rapatrie au build) : aucune
 * requête vers Google au chargement.
 */
export const archivo = Archivo({
  subsets: ["latin"],
  weight: "variable",
  style: ["normal", "italic"],
  axes: ["wdth"],
  variable: "--police-archivo",
  display: "swap",
  preload: true,
  fallback: ["Helvetica Neue", "Arial", "sans-serif"],
  adjustFontFallback: true,
});
