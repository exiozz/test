import type { MetadataRoute } from "next";
import { metiersAvecPage } from "@/contenu/metiers";
import { urlAbsolue } from "@/lib/seo";

type Frequence = MetadataRoute.Sitemap[number]["changeFrequency"];

const pages: { chemin: string; priorite: number; frequence: Frequence }[] = [
  { chemin: "/", priorite: 1, frequence: "monthly" },
  ...metiersAvecPage.map((m) => ({ chemin: `/${m.slug}`, priorite: 0.9, frequence: "monthly" as Frequence })),
  { chemin: "/realisations", priorite: 0.8, frequence: "monthly" },
  { chemin: "/contact", priorite: 0.7, frequence: "yearly" },
  { chemin: "/mentions-legales", priorite: 0.2, frequence: "yearly" },
  { chemin: "/politique-de-confidentialite", priorite: 0.2, frequence: "yearly" },
];

export default function sitemap(): MetadataRoute.Sitemap {
  return pages.map((p) => ({
    url: urlAbsolue(p.chemin),
    changeFrequency: p.frequence,
    priority: p.priorite,
  }));
}
