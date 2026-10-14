/**
 * Rapatrie les photos de l'ancien site dans public/medias/, en WebP de
 * 2 400 px de large au plus (le logo reste en PNG, 1 200 px). Tant que ce
 * script n'a pas tourné, le site sert les originaux à distance.
 *
 *   npm run medias
 *
 * Idempotent : un fichier déjà présent n'est pas retéléchargé.
 */
import { createRequire } from "node:module";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const sharp = require("sharp");

const dossier = path.join(process.cwd(), "public", "medias");
mkdirSync(dossier, { recursive: true });

// L'inventaire est du TypeScript : on extrait les entrées à la regex plutôt
// que d'embarquer un transpileur dans un script de 60 lignes.
const source = await import("node:fs").then((fs) =>
  fs.readFileSync(path.join(process.cwd(), "src", "contenu", "medias.ts"), "utf8"),
);
const entrees = [...source.matchAll(/nom: "([^"]+)", source: "([^"]+)".*?role: "([^"]+)"/g)].map(
  ([, nom, url, role]) => ({ nom, url, role }),
);

let faits = 0;
for (const { nom, url, role } of entrees) {
  const logo = role === "logo";
  const cible = path.join(dossier, `${nom}.${logo ? "png" : "webp"}`);
  if (existsSync(cible)) continue;

  const reponse = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0" } });
  if (!reponse.ok) {
    console.error(`✗ ${nom} : HTTP ${reponse.status}`);
    continue;
  }
  const octets = Buffer.from(await reponse.arrayBuffer());
  const image = sharp(octets, { failOn: "none" }).rotate();
  const sortie = logo
    ? image.resize({ width: 1200, withoutEnlargement: true }).png({ compressionLevel: 9 })
    : image.resize({ width: 2400, height: 2400, fit: "inside", withoutEnlargement: true }).webp({ quality: 82 });
  writeFileSync(cible, await sortie.toBuffer());
  faits++;
  console.log(`✓ ${nom}`);
}
console.log(`${faits} fichier(s) écrit(s) dans public/medias/`);
