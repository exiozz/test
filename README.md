# Access Pub Com — site

Refonte du site de l'atelier de communication visuelle Access Pub Com
(Servon-sur-Vilaine, 35), en remplacement du site WordPress.com existant.

Next.js 16 (App Router) · TypeScript · Tailwind 4 · Sanity · Resend.
Toutes les pages sont rendues statiquement.

## Démarrer

```bash
npm install
cp .env.example .env.local
npm run dev
```

Le site tourne sur http://localhost:3000. Sans variables d'environnement, il
fonctionne : le contenu vient des fichiers de `src/contenu/`, les photos sont
servies depuis l'ancien site, et les envois de formulaire sont tracés dans la
console au lieu d'être expédiés.

```bash
npm run build    # build de production
npm run lint     # ESLint
npm run types    # vérification des types
npm run medias   # rapatrie les photos de l'ancien site dans public/medias/
```

## Organisation

```
src/
  app/            une page par route, plus sitemap.ts, robots.ts et l'image de partage
  composants/     composants d'interface ; formulaires/ et mouvement/ à part
  contenu/        contenu de référence en TypeScript + source.ts, l'accès unique
  lib/            polices, SEO, JSON-LD, médias, formulaires (Zod + Server Actions)
scripts/          import des médias
studio/           espace de rédaction Sanity (dépendances séparées)
```

**Règle de contenu.** Aucune valeur n'est inventée. Les textes viennent de
l'ancien site, repris mot pour mot ; les mentions légales du registre
national des entreprises ; horaires, numéros et équipe des réponses du
client. Là où l'information manque — capital social, accord des clients
photographiés — le site affiche un état vide explicite (`EtatVide`) plutôt
qu'un exemple.

## Médias

L'inventaire (`src/contenu/medias.ts`) recense les 99 fichiers de l'ancien
site avec leurs dimensions, leur métier et leur rôle. `src/lib/medias.ts` les
résout vers `public/medias/<nom>.webp` si le fichier a été rapatrié, sinon
vers l'original distant, optimisé à la volée par `next/image`. Les textes
alternatifs sont dans `medias-descriptions.ts` ; une entrée absente donne un
texte générique par métier.

Les clients identifiables sur les photos ne sont pas nommés tant que leur
accord écrit n'est pas obtenu.

## Brancher le CMS

Le site lit son contenu via `src/contenu/source.ts`. Chaque fonction
interroge Sanity si le projet est configuré, et sert sinon les fichiers
locaux. Renseigner `NEXT_PUBLIC_SANITY_PROJECT_ID` dans `.env.local` suffit à
basculer ; si une requête échoue ou renvoie une liste vide, le site sert le
contenu local plutôt qu'une page vide.

## Formulaire de contact

Server Action dans `src/lib/formulaires/actions.ts` : validation Zod côté
serveur, champ piège invisible, limitation à 5 envois par 10 minutes et par
adresse, puis expédition. Voie retenue : **Resend** (le site ne détient
qu'une clé d'API révocable) ; voie de repli : SMTP. Sans configuration, le
message est écrit dans les journaux plutôt que perdu en silence. Le champ
« Répondre à » porte l'adresse du visiteur.

Le formulaire fonctionne sans JavaScript (envoi classique du formulaire) et
les messages d'erreur sont rattachés à leur champ.

## Redirections

Les adresses de l'ancien site renvoient en **301** (`next.config.ts`) :
`/contactez-nous/` → `/contact`, `/nos-autres-offres/` →
`/imprimerie-objets-publicitaires`, `/decoration-dinterieur/` →
`/decoration-interieur`, l'article de blog → `/realisations`. Les slugs
conservés perdent leur barre oblique finale, en 301 également.

## Accessibilité et performance

Cible WCAG 2.1 AA. Lien d'évitement, navigation clavier complète, un seul
`h1` par page, `lang="fr"`, contenu lisible sans JavaScript (menu mobile en
`<details>`, révélations visibles d'emblée), animations neutralisées sous
`prefers-reduced-motion`. Aucun script tiers, aucune police externe, aucun
cookie : rien à consentir.

## Parti pris graphique

Le site est lui-même l'échantillon du savoir-faire. Noir profond, comme le
site actuel et comme le fond sur lequel le logo est dessiné ; **cyan,
magenta, jaune** relevés au pixel sur le logo — la trichromie de
l'imprimeur, et rien d'autre.

- **Typographie** : Archivo, une seule famille variable sur deux axes. La
  chasse fait la hiérarchie : étroite pour les repères techniques, large et
  grasse pour les titres, comme un lettrage d'enseigne.
- **Trichromie** : les titres principaux sont composés trois fois, en cyan,
  magenta et jaune en mode écran, et se recalent sur le blanc à l'arrivée à
  l'écran — la mise en repérage d'une impression.
- **Pose** : les photos mises en avant se révèlent en biais, comme un
  adhésif marouflé. Parallaxe native (`animation-timeline`), sans script.
- **Repères de coupe** aux angles des photos de tête, une fois par page.
- **Relief** : sur l'accueil, la mascotte prend de la profondeur sous le
  pointeur grâce à une carte de profondeur et un shader WebGL de dix lignes
  (`src/composants/mouvement/Relief.tsx`) ; l'image statique reste seule
  sans script ou sous `prefers-reduced-motion`.

| Token | Valeur | Emploi |
|---|---|---|
| `--color-noir` | `#0C0C0D` | fond de page |
| `--color-noir-2` | `#151517` | sections encaissées |
| `--color-noir-3` | `#202024` | filets sur noir |
| `--color-blanc` | `#F7F7F5` | texte principal, sections claires |
| `--color-gris` | `#9A9AA2` | texte secondaire sur noir — 6,1:1 |
| `--color-gris-fonce` | `#55555D` | texte secondaire sur clair — 6,9:1 |
| `--color-cyan` | `#1F9FD8` | accent sur noir — 6,4:1 |
| `--color-magenta` | `#E8107F` | gros caractères et aplats sur noir — 4,4:1 |
| `--color-jaune` | `#F8E820` | accent, liens, focus sur noir — 15:1 |
| `--color-cyan-fonce` | `#0A6D99` | cyan lisible sur clair — 5,1:1 |
| `--color-magenta-fonce` | `#A8095B` | magenta lisible sur clair — 6,0:1 |

Le jaune n'est jamais utilisé pour du texte sur fond clair ; le magenta
d'origine n'est jamais utilisé en petit corps.
