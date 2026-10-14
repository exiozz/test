import { ImageResponse } from "next/og";
import { entreprise } from "@/contenu/entreprise";

export const alt = "Access Pub Com — communication visuelle à Servon-sur-Vilaine";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const NOIR = "#0c0c0d";
const BLANC = "#f7f7f5";
const GRIS = "#9a9aa2";
const CYAN = "#1f9fd8";
const MAGENTA = "#e8107f";
const JAUNE = "#f8e820";

/*
 * next/og n'embarque qu'une police régulière : Archivo est rapatriée au
 * build, comme le fait next/font, en instance statique (l'API de Google
 * sert du WOFF à un vieux navigateur, format que next/og sait lire). Si le
 * téléchargement échoue, l'image se rend avec la police par défaut.
 */
async function archivo(chasse: number, graisse: number): Promise<ArrayBuffer | null> {
  try {
    const css = await fetch(`https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@${chasse},${graisse}`, {
      headers: { "User-Agent": "Mozilla/5.0 (Windows NT 6.1; rv:6.0) Gecko/20110814 Firefox/6.0" },
    }).then((r) => r.text());
    const url = css.match(/src:\s*url\(([^)]+)\)/)?.[1];
    return url ? await fetch(url).then((r) => r.arrayBuffer()) : null;
  } catch {
    return null;
  }
}

/** Équerre de repère de coupe, comme aux angles des photos de tête du site. */
function Repere({ haut, gauche }: { haut: boolean; gauche: boolean }) {
  return (
    <div
      style={{
        position: "absolute",
        width: 26,
        height: 26,
        [haut ? "top" : "bottom"]: 30,
        [gauche ? "left" : "right"]: 30,
        borderColor: BLANC,
        borderStyle: "solid",
        borderTopWidth: haut ? 2 : 0,
        borderBottomWidth: haut ? 0 : 2,
        borderLeftWidth: gauche ? 2 : 0,
        borderRightWidth: gauche ? 0 : 2,
      }}
    />
  );
}

/**
 * Image de partage : le nom composé en trichromie, hors repérage de
 * quelques pixels comme sur le bandeau de l'accueil, la baseline du client
 * et la gamme de contrôle cyan, magenta, jaune.
 */
export default async function ImagePartage() {
  const [lettrage, texte] = await Promise.all([archivo(125, 800), archivo(100, 500)]);
  const fonts = [
    lettrage && { name: "Lettrage", data: lettrage, weight: 800 as const, style: "normal" as const },
    texte && { name: "Texte", data: texte, weight: 500 as const, style: "normal" as const },
  ].filter((p) => p !== null);

  const styleNom = {
    position: "absolute" as const,
    top: 0,
    left: 0,
    display: "flex",
    flexDirection: "column" as const,
    fontFamily: "Lettrage",
    fontSize: 164,
    fontWeight: 800,
    lineHeight: 0.9,
    letterSpacing: -3,
  };
  // Les mêmes vecteurs de décalage que la classe .trichromie du site.
  const calques: [string, number, number][] = [
    [CYAN, 7, -4],
    [MAGENTA, -7, 3],
    [JAUNE, 3, 7],
    [BLANC, 0, 0],
  ];

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: NOIR,
          color: BLANC,
          padding: "88px 96px 80px",
          fontFamily: "Texte",
        }}
      >
        <Repere haut gauche />
        <Repere haut gauche={false} />
        <Repere haut={false} gauche />
        <Repere haut={false} gauche={false} />

        <div style={{ position: "relative", display: "flex", height: 300 }}>
          {calques.map(([couleur, x, y]) => (
            <div key={couleur} style={{ ...styleNom, color: couleur, transform: `translate(${x}px, ${y}px)` }}>
              <div style={{ display: "flex" }}>ACCESS</div>
              <div style={{ display: "flex" }}>PUB COM</div>
            </div>
          ))}
        </div>

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
          <div style={{ display: "flex", flexDirection: "column", fontSize: 32, lineHeight: 1.35 }}>
            <div style={{ display: "flex" }}>{entreprise.baseline}</div>
            <div style={{ display: "flex", color: GRIS }}>
              {entreprise.adresse.ville} · {entreprise.zone.principale}
            </div>
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <div style={{ width: 44, height: 44, background: CYAN }} />
            <div style={{ width: 44, height: 44, background: MAGENTA }} />
            <div style={{ width: 44, height: 44, background: JAUNE }} />
          </div>
        </div>
      </div>
    ),
    { ...size, fonts },
  );
}
