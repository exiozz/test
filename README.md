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
| 🌐 **Panel web** | connexion Discord, réglages de chaque module, sanctions, tickets + transcriptions, panneaux de rôles, concours |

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
