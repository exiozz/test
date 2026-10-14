# Espace de rédaction

Studio Sanity du site Access Pub Com : deux types de documents, « Paramètres
du site » (horaires, réseaux, téléphones) et « Métiers » (les sept pages
métier). Les champs reflètent `src/contenu/types.ts` et les projections de
`src/lib/sanity/requetes.ts` ; un champ renommé d'un côté doit l'être de
l'autre.

Le Studio a ses propres dépendances : il est exclu du lint et du `tsconfig`
du site.

## Lancer en local

```bash
cd studio
npm install
cp .env.example .env
# renseigner SANITY_STUDIO_PROJECT_ID dans .env, ou le passer à la main :
SANITY_STUDIO_PROJECT_ID=<id> npx sanity dev
```

Le Studio s'ouvre sur http://localhost:3333. L'identifiant du projet se lit
sur le tableau de bord sanity.io ; le jeu de données par défaut est
`production`. La première connexion demande un compte Sanity.

## Contenu de départ

`contenu-initial.ndjson` reprend les textes de `src/contenu/metiers.ts` et
les coordonnées de `src/contenu/entreprise.ts`, tels quels. À importer une
fois, avant de brancher le site, pour ne pas partir d'un jeu de données vide :

```bash
cd studio
npx sanity login          # une fois, si la commande suivante le demande
npx sanity dataset import contenu-initial.ndjson production
```

Le site ne reprend un métier depuis Sanity que si le document existe : avec un
jeu de données incomplet, le menu ne montrerait que les métiers saisis.

## Déployer

```bash
cd studio
npx sanity deploy
```

Au premier déploiement, la commande demande un nom d'hôte : le Studio est
ensuite servi sur `https://<nom>.sanity.studio`. Chaque déploiement suivant
remplace le précédent.

## Comment le site bascule

Le site lit son contenu via `src/contenu/source.ts`. Tant que
`NEXT_PUBLIC_SANITY_PROJECT_ID` est vide, il sert les fichiers de
`src/contenu/`. Renseigner cette variable (dans `.env.local` en local, dans
les variables d'environnement de l'hébergeur en production) suffit à lire
Sanity ; `NEXT_PUBLIC_SANITY_DATASET` vaut `production` par défaut.

Le jeu de données doit rester public en lecture (réglage par défaut) : le site
lit sans jeton, par le CDN de Sanity, et garde chaque réponse une heure. Si
une requête échoue ou revient vide, le site sert le contenu local plutôt
qu'une page vide.
