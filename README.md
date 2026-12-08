# 🌙 Os'Bot

Bot Discord **tout-en-un** pour Os'Studio — Python (`discord.py` 2.x), MySQL/MariaDB, et un **panel web** pour tout configurer depuis le navigateur.

| | |
|---|---|
| 🔨 **Modération** | `/warn` `/warns` `/unwarn` `/timeout` `/kick` `/ban` (temporaire possible) `/unban` `/purge` `/slowmode` `/lock` `/userinfo` — historique en base, sanctions automatiques selon le nombre de warns |
| 🛡️ **Sécurité** | anti-spam, anti-invitations, anti-liens, mots interdits, mentions de masse, **anti-raid** (+ `/raidmode`), âge minimum des comptes, **anti-nuke**, **vérification** avec code anti-robot (`/verification`) |
| 🎫 **Tickets en 2 phases** | le membre choisit un type → un **pré-ticket** privé pose les questions **une par une** et **efface tout** après chaque réponse → le ticket final est créé avec toutes les réponses déjà rangées. Prise en charge, fermeture, **transcription HTML** (salon d'archives, MP, panel) |
| 🔊 **Join to create** | un salon vocal temporaire par membre, avec un panneau complet : verrouiller, masquer, renommer, limite, **statut du salon**, **blacklist / liste d'autorisés**, expulser, transférer, qualité audio, région, réinitialiser. Les réglages du membre (nom, limite, blacklist…) **sont mémorisés** et réappliqués à son prochain salon (`/vocal-panneau` pour réafficher le panneau) |
| 👋 **Bienvenue** | message moderne en **composants Discord V2** (carte, avatar, bannière), rôles automatiques, MP, annonce des départs |
| 🎭 **Rôles** | panneaux par **boutons**, **menu déroulant** ou **réactions** (les rôles dangereux sont refusés) |
| 🎉 **Concours** | `/giveaway start/end/reroll/list`, rôle requis, tirage automatique |
| 📊 **Statistiques** | salons-compteurs (membres, humains, bots, boosts, salons, tickets) + `/serverinfo` |
| 📖 **Règlement** | rédigé dans le panel, publié en carte V2 (`/reglement`), avec bouton « J'accepte » qui donne un rôle |
| 📜 **Journaux** | messages, arrivées/départs, vocal, rôles, salons, sanctions |
| 🎮 **Jeux Roblox** | carte **en direct** (joueurs, likes, visites, favoris, record de joueurs) mise à jour toute seule, `/jeux`, compteur « joueurs en jeu » pour les stats, **alerte + brouillon de devlog automatique** quand un jeu est mis à jour |
| 📝 **Devlogs** | éditeur dans le panel avec **aperçu Discord en direct** : sections ✨ Nouveautés / ⚡ Améliorations / 🐛 Corrections / ⚖️ Équilibrage / 🗑️ Retraits, note d'équipe, image, mention, **brouillons, programmation (heure de Paris)**, publication, modification du message déjà publié ; `/devlog` pour publier depuis Discord |
| 📣 **Annonces programmées** | une fois, tous les jours ou toutes les semaines (panel ou `/annonce`) |
| 🏆 **Niveaux & XP** | XP par message **et en vocal**, bonus pour boosters/VIP, récompenses de rôles par palier, `/rank` `/leaderboard`, classement dans le panel |
| ⭐ **Starboard** | les messages qui reçoivent assez de ⭐ sont mis en avant |
| 🔔 **Réseaux** | annonce des vidéos **YouTube**, des lives **Twitch** et de **TikTok** (via flux RSS) — `/notif ajouter` ou panel |
| 📋 **Candidatures** | staff / testeur / content creator (postes et questions modifiables) : questions en privé, carte de revue avec **Accepter / Refuser**, rôle donné automatiquement, réponse en MP |
| ⚖️ **Appels de sanction** | bouton « Faire appel » dans le MP de sanction → formulaire → carte pour l'équipe ; accepter **lève automatiquement** la sanction |
| 📥 **Invitations** | qui a invité qui, `/invites`, `/invites-top`, détection des comptes récents |
| 📊 **Stats du staff** | sanctions, tickets pris/fermés, candidatures et appels traités (`/staff-stats` + panel) |
| 🎣 **Anti-arnaque** | faux cadeaux (MrBeast, Nitro, Robux…), faux sites (`discorcl.com`…) et **images d'arnaque apprises** (empreinte d'image) |
| 🌐 **Panel web** | connexion Discord, réglages de chaque module, devlogs, annonces, sanctions, tickets + transcriptions, candidatures, appels, classements, panneaux de rôles, concours |

---

## 1. Créer l'application Discord

1. <https://discord.com/developers/applications> → **New Application** (nom : *Os'Bot*, avatar : le logo dans `assets/logo.png`).
2. Onglet **Bot** → **Reset Token** (copie-le) puis active les 2 intents privilégiés :
   **Server Members Intent** et **Message Content Intent**.
3. Onglet **OAuth2** → copie le **Client ID** et le **Client Secret**, puis dans **Redirects** ajoute :
   `PANEL_URL/callback` (ex. `http://141.11.237.74:30027/callback` ou `https://ton-sous-domaine.exemple/callback`).
4. Invite le bot avec le bouton « Inviter le bot » du panel (ou `OAuth2 → URL Generator`, scopes `bot` + `applications.commands`).
5. **Dans ton serveur** : place le rôle du bot **tout en haut** de la liste des rôles (sinon il ne pourra pas sanctionner ni donner de rôles).

## 2. Hébergement (Pterodactyl)

1. **Fichiers** : envoie le contenu de ce dépôt à la racine du serveur.
2. **Base de données** : onglet *Databases* → crée une base, note l'hôte, le port, l'utilisateur, le mot de passe.
   `DATABASE_URL=mysql://UTILISATEUR:MOTDEPASSE@HOTE:3306/NOMDELABASE` (si le mot de passe contient `@ : / #`, encode-les : `@`→`%40`, `:`→`%3A`, `/`→`%2F`, `#`→`%23`). Les tables se créent toutes seules.
3. **Réseau** : le port alloué (ex. `30027`) est celui du panel web. Mets-le dans `PANEL_URL` : `http://141.11.237.74:30027`.
   Avec l'onglet *Domains* (sous-domaine gratuit + SSL auto) : `PANEL_URL=https://ton-sous-domaine…` et pointe-le vers ce port.
4. **Configuration** : copie `.env.example` en `.env` et remplis-le (`DISCORD_TOKEN`, `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `OWNER_IDS`, `DATABASE_URL`, `PANEL_URL`, `SESSION_SECRET` = une longue phrase aléatoire).
5. **Démarrage** : dans *Startup*, fichier `main.py` et fichier de dépendances `requirements.txt` (egg Python). Sinon : `pip install -r requirements.txt` puis `python main.py`.

Variable utile pendant les tests : `DEV_GUILD_ID=ID_DE_TON_SERVEUR` → les commandes apparaissent instantanément.

## 3. Premiers pas

1. Ouvre le panel (`/panel` sur Discord ou ton `PANEL_URL`) → connexion Discord → choisis ton serveur.
2. **Journaux** : choisis un salon. **Sécurité** : vérifie les valeurs par défaut.
3. **Tickets** : catégories, rôles de l'équipe, salon de transcriptions, questions → *Enregistrer* → **Publier le panneau**.
4. **Bienvenue** : salon + texte → *Envoyer un aperçu*.
5. Vocaux : `/vocal-setup`. Statistiques : `/stats-setup`. Vérification : `/verification`.

### Personnaliser les tickets

Dans *Tickets → Types de tickets et questions*, un bloc par type séparé par `---` :

```
🚨 | Signalement
Quel est l'**ID ou le pseudo** de la personne concernée ?
**Que s'est-il passé ?**
---
🤝 | Partenariat
Quel est le nom de ton projet ?
```

Les pièces jointes envoyées pendant le pré-ticket sont gardées en mémoire puis ré-envoyées dans le ticket final.

## Nouveautés : mode d'emploi rapide

- **Permission** : pour le suivi des invitations, le bot doit avoir la permission **Gérer le serveur**.
- **Jeux Roblox** : panel → *Jeux Roblox* → colle le lien de chaque jeu → choisis un salon → *Publier / actualiser la carte*.
- **Devlogs** : panel → *Devlogs* → *Nouveau devlog*. Choisis le salon par défaut dans *Réglages devlog*.
- **Type de ticket « Bug in-game »** : ajouté aux valeurs par défaut. Si tu as déjà enregistré tes types de tickets dans le panel, copie le bloc dans *Tickets → Types de tickets* (voir ci-dessous).
- **Candidatures** : *Candidatures* → choisis le salon du panneau + le salon de revue → *Publier le panneau*. Format d'un poste : `🛡️ | Staff | NomDuRôle | ouvert` puis une question par ligne.
- **Appels** : *Modération → Appels de sanction* → active et choisis le salon où l'équipe voit les appels.
- **Twitch** : crée une application sur <https://dev.twitch.tv/console> et mets `TWITCH_CLIENT_ID` / `TWITCH_CLIENT_SECRET` dans le `.env`.
- **TikTok** : TikTok n'a pas d'API publique. Le bot lit un flux **RSSHub** (`RSSHUB_URL`, `https://rsshub.app` par défaut, parfois limité). Tu peux aussi coller n'importe quelle URL de flux RSS.
- **Anti-arnaque** : il reconnaît les images **que tu lui apprends** (clic droit sur un message d'arnaque → *Applications* → **Ajouter aux images arnaques**, ou `/antiscam ajouter-image`). Ce n'est **pas** de la reconnaissance de visage : il compare l'empreinte de l'image, donc une copie recadrée ou fortement retouchée peut passer ; le texte et les liens sont analysés en plus.

Bloc à coller pour le ticket « Bug in-game » :

```
🐛 | Bug in-game
Sur **quel jeu** as-tu rencontré le bug ?
**Que s'est-il passé ?** Décris le bug avec précision.
**Comment le reproduire ?** Étapes à suivre pour que ça arrive à nouveau.
Tu joues sur **PC, mobile ou console** ?
Quel est ton **pseudo Roblox** ?
As-tu une **capture d'écran ou une vidéo** (lien) ? Sinon écris `non`.
---
```

## Structure

```
main.py            point d'entrée
bot/               bot.py (routeur d'interactions) · db.py · settings.py · ui.py (composants V2)
bot/cogs/          core logs moderation security welcome tickets voice roles giveaways stats
panel/             app.py (aiohttp + OAuth2) · schema.py (formulaires) · templates/ · static/
assets/            logo, bannière, police « OS Studio Display »
```

## Sécurité du panel

Connexion Discord (OAuth2), accès réservé aux membres avec *Gérer le serveur* (ou `OWNER_IDS`), cookie de session chiffré, jeton CSRF sur chaque formulaire, transcriptions servies dans un bac à sable (CSP `sandbox`). Utilise HTTPS dès que possible.

## Dépannage

- **Les commandes n'apparaissent pas** : attends quelques minutes ou renseigne `DEV_GUILD_ID`.
- **« Missing Access / Permissions »** : le rôle du bot doit être au-dessus des rôles qu'il gère et avoir *Gérer les salons / rôles*, *Modérer les membres*, *Bannir/Expulser*, *Voir les journaux d'audit*.
- **Panel injoignable** : vérifie que le port du `.env` correspond à l'allocation et que `PANEL_URL` est identique à l'adresse utilisée dans le portail Discord.
- Les logs de la console indiquent précisément le module en cause.
