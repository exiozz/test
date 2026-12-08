"""Description des réglages affichés dans le panel (formulaires générés automatiquement)."""
from __future__ import annotations

from bot.utils.helpers import fmt_duration, parse_duration, slug

# types : bool, int, text, textarea, color, select, channel, voice, category, role, roles, channels, voices, lines, warns, tickettypes
SECTIONS = [
    {"group": "server", "id": "logs", "title": "Journaux", "icon": "file", "desc": "Où le bot écrit ce qui se passe sur le serveur.",
     "groups": [
         {"title": "Salons", "fields": [
             {"path": "logs.enabled", "label": "Activer les journaux", "type": "bool"},
             {"path": "logs.channel", "label": "Salon des journaux", "type": "channel"},
             {"path": "logs.mod_channel", "label": "Salon des sanctions (optionnel)", "type": "channel",
              "help": "Sanctions, sécurité et tickets. Par défaut : le salon des journaux."}]},
         {"title": "Événements suivis", "fields": [
             {"path": "logs.messages", "label": "Messages supprimés / modifiés", "type": "bool"},
             {"path": "logs.members", "label": "Arrivées, départs, pseudos", "type": "bool"},
             {"path": "logs.voice", "label": "Activité vocale", "type": "bool"},
             {"path": "logs.roles", "label": "Changements de rôles", "type": "bool"},
             {"path": "logs.channels", "label": "Création / suppression de salons", "type": "bool"}]}]},

    {"group": "server", "id": "welcome", "title": "Bienvenue", "icon": "sparkles", "desc": "Message d'accueil moderne (composants Discord V2).",
     "actions": [{"id": "welcome_test", "label": "Envoyer un aperçu dans le salon"}],
     "groups": [
         {"title": "Message d'accueil", "fields": [
             {"path": "welcome.enabled", "label": "Activer", "type": "bool"},
             {"path": "welcome.channel", "label": "Salon", "type": "channel"},
             {"path": "welcome.color", "label": "Couleur de la carte", "type": "color"},
             {"path": "welcome.title", "label": "Titre", "type": "text", "help": "Variables : {user} {username} {server} {count}"},
             {"path": "welcome.intro", "label": "Texte à côté de l'avatar", "type": "textarea"},
             {"path": "welcome.body", "label": "Texte principal", "type": "textarea",
              "help": "Écris #nom-du-salon pour mentionner un salon automatiquement."},
             {"path": "welcome.footer", "label": "Petit texte du bas", "type": "text"},
             {"path": "welcome.banner", "label": "Bannière", "type": "select",
              "choices": [("default", "Bannière Os'Studio"), ("custom", "Image personnalisée (URL)"), ("none", "Aucune")]},
             {"path": "welcome.banner_url", "label": "URL de l'image personnalisée", "type": "text"}]},
         {"title": "Arrivée", "fields": [
             {"path": "welcome.autoroles", "label": "Rôles donnés automatiquement", "type": "roles"},
             {"path": "welcome.dm_enabled", "label": "Envoyer aussi un message privé", "type": "bool"},
             {"path": "welcome.dm_text", "label": "Texte du message privé", "type": "textarea"}]},
         {"title": "Départ", "fields": [
             {"path": "welcome.leave_enabled", "label": "Annoncer les départs", "type": "bool"},
             {"path": "welcome.leave_channel", "label": "Salon des départs", "type": "channel"},
             {"path": "welcome.leave_text", "label": "Texte", "type": "text"}]}]},

    {"group": "server", "id": "rules", "title": "Règlement", "icon": "book", "desc": "Écris le règlement et publie-le en un clic (avec bouton d'acceptation optionnel).",
     "actions": [{"id": "rules_publish", "label": "Publier / mettre à jour le règlement"}],
     "groups": [
         {"title": "Message", "fields": [
             {"path": "rules.channel", "label": "Salon du règlement", "type": "channel"},
             {"path": "rules.title", "label": "Titre", "type": "text"},
             {"path": "rules.color", "label": "Couleur de la carte", "type": "color"},
             {"path": "rules.body", "label": "Règles", "type": "textarea", "rows": 18,
              "help": "Mets `---` seul sur une ligne pour séparer deux articles. Mise en forme Discord : **gras**, *italique*, > citation, liens [texte](url)."},
             {"path": "rules.image_url", "label": "Image / bannière (URL, optionnel)", "type": "text"},
             {"path": "rules.footer", "label": "Petit texte du bas", "type": "text"}]},
         {"title": "Bouton d'acceptation", "fields": [
             {"path": "rules.accept_enabled", "label": "Afficher un bouton « J'accepte »", "type": "bool"},
             {"path": "rules.accept_label", "label": "Texte du bouton", "type": "text"},
             {"path": "rules.accept_role", "label": "Rôle donné à l'acceptation", "type": "role",
              "help": "Idéal pour débloquer le reste du serveur."},
             {"path": "rules.remove_role", "label": "Rôle retiré à l'acceptation (optionnel)", "type": "role"}]}]},

    {"group": "server", "id": "moderation", "title": "Modération", "icon": "gavel", "desc": "Avertissements et sanctions automatiques.",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "moderation.dm_users", "label": "Prévenir le membre sanctionné en message privé", "type": "bool"},
         {"path": "moderation.warn_actions", "label": "Sanctions automatiques selon les warns", "type": "warns",
          "help": "Une règle par ligne : `nombre_de_warns action durée`. Ex : `3 timeout 1h`, `5 kick`, `7 ban`."}]},
         {"title": "Appels de sanction", "fields": [
             {"path": "appeals.enabled", "label": "Autoriser les appels", "type": "bool",
              "help": "Le membre sanctionné reçoit un bouton « Faire appel » dans son message privé."},
             {"path": "appeals.channel", "label": "Salon où l'équipe voit les appels", "type": "channel"},
             {"path": "appeals.ping_role", "label": "Rôle à prévenir", "type": "role"},
             {"path": "appeals.cooldown_days", "label": "Délai avant un nouvel appel après un refus (jours)", "type": "int", "min": 0, "max": 365}]}]},

    {"group": "server", "id": "security", "title": "Sécurité", "icon": "shield", "desc": "AutoMod, anti-raid, anti-nuke et vérification.",
     "groups": [
         {"title": "Général", "fields": [
             {"path": "security.whitelist_roles", "label": "Rôles ignorés par la sécurité", "type": "roles"},
             {"path": "security.ignored_channels", "label": "Salons ignorés", "type": "channels"},
             {"path": "security.punish_action", "label": "Sanction des infractions graves", "type": "select",
              "choices": [("timeout", "Timeout"), ("kick", "Expulsion"), ("ban", "Bannissement")]},
             {"path": "security.punish_minutes", "label": "Durée du timeout (minutes)", "type": "int", "min": 1, "max": 40320}]},
         {"title": "Anti-spam", "fields": [
             {"path": "security.antispam.enabled", "label": "Activer", "type": "bool"},
             {"path": "security.antispam.messages", "label": "Messages max", "type": "int", "min": 2, "max": 30},
             {"path": "security.antispam.seconds", "label": "…en combien de secondes", "type": "int", "min": 1, "max": 60},
             {"path": "security.antispam.duplicates", "label": "Messages identiques max", "type": "int", "min": 2, "max": 20}]},
         {"title": "Contenu des messages", "fields": [
             {"path": "security.antiinvite.enabled", "label": "Bloquer les invitations Discord", "type": "bool"},
             {"path": "security.antilink.enabled", "label": "Bloquer les liens (hors liste)", "type": "bool"},
             {"path": "security.antilink.allowed_domains", "label": "Domaines autorisés", "type": "lines", "help": "Un par ligne."},
             {"path": "security.badwords.enabled", "label": "Filtrer les mots interdits", "type": "bool"},
             {"path": "security.badwords.words", "label": "Mots interdits", "type": "lines", "help": "Un par ligne."},
             {"path": "security.mentions.enabled", "label": "Limiter les mentions de masse", "type": "bool"},
             {"path": "security.mentions.max", "label": "Mentions max par message", "type": "int", "min": 2, "max": 50}]},
         {"title": "Anti-raid", "fields": [
             {"path": "security.antiraid.enabled", "label": "Activer", "type": "bool"},
             {"path": "security.antiraid.joins", "label": "Arrivées déclenchant l'alerte", "type": "int", "min": 3, "max": 100},
             {"path": "security.antiraid.seconds", "label": "…en combien de secondes", "type": "int", "min": 2, "max": 120},
             {"path": "security.antiraid.lockdown_minutes", "label": "Durée du mode raid (minutes)", "type": "int", "min": 1, "max": 720},
             {"path": "security.antiraid.alert_role", "label": "Rôle à prévenir", "type": "role"},
             {"path": "security.account_age.enabled", "label": "Refuser les comptes trop récents", "type": "bool"},
             {"path": "security.account_age.min_days", "label": "Âge minimum du compte (jours)", "type": "int", "min": 1, "max": 365}]},
         {"title": "Anti-nuke", "fields": [
             {"path": "security.antinuke.enabled", "label": "Activer", "type": "bool",
              "help": "Retire les rôles dangereux de quiconque supprime/bannit en masse."},
             {"path": "security.antinuke.threshold", "label": "Actions déclenchant la protection", "type": "int", "min": 2, "max": 20},
             {"path": "security.antinuke.seconds", "label": "…en combien de secondes", "type": "int", "min": 5, "max": 300}]},
         {"title": "Anti-arnaque", "fields": [
             {"path": "security.antiscam.enabled", "label": "Activer", "type": "bool",
              "help": "Détecte les faux cadeaux (MrBeast, Nitro, Robux…), les faux sites et les images d'arnaque apprises."},
             {"path": "security.antiscam.action", "label": "Sanction du membre", "type": "select",
              "choices": [("none", "Seulement supprimer le message"), ("timeout", "Timeout"), ("kick", "Expulsion"), ("ban", "Bannissement")]},
             {"path": "security.antiscam.minutes", "label": "Durée du timeout (minutes)", "type": "int", "min": 1, "max": 40320},
             {"path": "security.antiscam.purge", "label": "Effacer aussi ses autres messages récents", "type": "bool"},
             {"path": "security.antiscam.keywords", "label": "Analyser le texte (cadeaux gratuits, faux Nitro…)", "type": "bool"},
             {"path": "security.antiscam.lookalikes", "label": "Repérer les faux sites (discorcl.com, roblox.com.ro…)", "type": "bool"},
             {"path": "security.antiscam.images", "label": "Reconnaître les images d'arnaque apprises", "type": "bool",
              "help": "Apprends une image avec clic droit sur le message → Applications → « Ajouter aux images arnaques »."},
             {"path": "security.antiscam.distance", "label": "Tolérance de ressemblance des images (0 à 40)", "type": "int", "min": 0, "max": 40,
              "help": "16 par défaut. Plus c'est haut, plus il détecte de copies modifiées (mais plus de faux positifs)."},
             {"path": "security.antiscam.extra_domains", "label": "Domaines à toujours bloquer", "type": "lines", "help": "Un par ligne (ex : free-robux.xyz)."},
             {"path": "security.antiscam.extra_words", "label": "Mots / phrases à toujours bloquer", "type": "lines", "help": "Un par ligne."}]},
         {"title": "Vérification", "fields": [
             {"path": "security.verification.enabled", "label": "Activer", "type": "bool", "help": "Publie le panneau avec `/verification` sur Discord."},
             {"path": "security.verification.role", "label": "Rôle donné après vérification", "type": "role"},
             {"path": "security.verification.remove_role", "label": "Rôle retiré après vérification", "type": "role"},
             {"path": "security.verification.captcha", "label": "Demander un code anti-robot", "type": "bool"}]}]},

    {"group": "server", "id": "tickets", "title": "Tickets", "icon": "ticket", "desc": "Tickets en deux phases avec questions et transcriptions.",
     "actions": [{"id": "ticket_panel", "label": "Publier le panneau dans le salon choisi"}],
     "groups": [
         {"title": "Fonctionnement", "fields": [
             {"path": "tickets.enabled", "label": "Activer les tickets", "type": "bool"},
             {"path": "tickets.panel_channel", "label": "Salon du panneau", "type": "channel"},
             {"path": "tickets.pre_category", "label": "Catégorie des pré-tickets", "type": "category"},
             {"path": "tickets.category", "label": "Catégorie des tickets", "type": "category"},
             {"path": "tickets.staff_roles", "label": "Rôles de l'équipe", "type": "roles"},
             {"path": "tickets.transcript_channel", "label": "Salon des transcriptions", "type": "channel"},
             {"path": "tickets.max_open", "label": "Tickets ouverts max par membre", "type": "int", "min": 1, "max": 10},
             {"path": "tickets.pre_timeout", "label": "Expiration d'un pré-ticket (minutes)", "type": "int", "min": 2, "max": 240},
             {"path": "tickets.dm_transcript", "label": "Envoyer la transcription au membre en MP", "type": "bool"}]},
         {"title": "Panneau", "fields": [
             {"path": "tickets.panel_title", "label": "Titre", "type": "text"},
             {"path": "tickets.panel_text", "label": "Texte", "type": "textarea"}]},
         {"title": "Types de tickets et questions", "fields": [
             {"path": "tickets.types", "label": "Types", "type": "tickettypes",
              "help": "Un bloc par type, séparés par une ligne `---`. 1re ligne : `emoji | Nom`. Puis une question par ligne (posées une par une)."}]}]},

    {"group": "server", "id": "voice", "title": "Vocaux temporaires", "icon": "volume", "desc": "« Join to create » : un salon vocal par membre.",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "voice.enabled", "label": "Activer", "type": "bool"},
         {"path": "voice.creators", "label": "Salons « Join to create »", "type": "voices"},
         {"path": "voice.category", "label": "Catégorie des vocaux créés", "type": "category"},
         {"path": "voice.name_template", "label": "Nom des salons", "type": "text", "help": "Variables : {username} {server}"},
         {"path": "voice.user_limit", "label": "Limite de places par défaut (0 = illimité)", "type": "int", "min": 0, "max": 99}]}]},

    {"group": "server", "id": "stats", "title": "Statistiques", "icon": "chart", "desc": "Compteurs affichés dans le nom de salons vocaux.",
     "actions": [{"id": "stats_build", "label": "Créer / mettre à jour les salons"}],
     "groups": [{"title": "Compteurs", "fields": [
         {"path": "stats.enabled", "label": "Activer", "type": "bool"}] + [
         f for k, lbl in (("members", "Membres"), ("humans", "Humains"), ("bots", "Bots"), ("boosts", "Boosts"),
                          ("channels", "Salons"), ("tickets", "Tickets ouverts"), ("players", "Joueurs en jeu (Roblox)"))
         for f in ({"path": f"stats.items.{k}.enabled", "label": f"{lbl} — afficher", "type": "bool"},
                   {"path": f"stats.items.{k}.name", "label": f"{lbl} — texte", "type": "text", "help": "{n} = la valeur"})]}]},

    {"group": "community", "id": "roblox", "title": "Jeux Roblox", "icon": "gamepad",
     "desc": "Stats de tes jeux en direct : joueurs, likes, visites, détection des mises à jour.",
     "actions": [{"id": "roblox_refresh", "label": "Publier / actualiser la carte maintenant"}],
     "groups": [
         {"title": "Jeux suivis", "fields": [
             {"path": "roblox.games", "label": "Jeux (5 maximum)", "type": "lines", "rows": 5,
              "help": "Un lien par ligne, ex : https://www.roblox.com/games/1234567890/Mon-Jeu — l'ID du lieu ou de l'univers marche aussi."}]},
         {"title": "Carte en direct", "fields": [
             {"path": "roblox.enabled", "label": "Afficher la carte des jeux", "type": "bool"},
             {"path": "roblox.channel", "label": "Salon de la carte", "type": "channel"},
             {"path": "roblox.interval", "label": "Fréquence de mise à jour (minutes)", "type": "int", "min": 2, "max": 120},
             {"path": "roblox.color", "label": "Couleur", "type": "color"},
             {"path": "roblox.button_label", "label": "Texte du bouton", "type": "text"}]},
         {"title": "Mises à jour du jeu", "fields": [
             {"path": "roblox.alert_updates", "label": "Prévenir quand un jeu est mis à jour", "type": "bool"},
             {"path": "roblox.alert_channel", "label": "Salon des alertes", "type": "channel"},
             {"path": "roblox.alert_role", "label": "Rôle à mentionner", "type": "role"},
             {"path": "roblox.auto_draft", "label": "Créer un brouillon de devlog automatiquement", "type": "bool",
              "help": "Tu n'as plus qu'à compléter les notes de mise à jour dans « Devlogs »."}]}]},

    {"group": "community", "id": "devlog", "title": "Réglages devlog", "icon": "pen",
     "desc": "Valeurs par défaut des devlogs. L'éditeur est dans le menu « Devlogs ».",
     "groups": [{"title": "Publication", "fields": [
         {"path": "devlog.channel", "label": "Salon des devlogs", "type": "channel"},
         {"path": "devlog.ping_role", "label": "Rôle mentionné par défaut", "type": "role"},
         {"path": "devlog.default_game", "label": "Jeu par défaut", "type": "text"},
         {"path": "devlog.color", "label": "Couleur de la carte", "type": "color"},
         {"path": "devlog.footer", "label": "Petit texte du bas", "type": "text"},
         {"path": "devlog.show_author", "label": "Afficher l'auteur", "type": "bool"},
         {"path": "devlog.thread", "label": "Créer un fil de discussion sous chaque devlog", "type": "bool"}]}]},

    {"group": "community", "id": "levels", "title": "Niveaux & XP", "icon": "trophy",
     "desc": "XP gagnée en discutant et en vocal, récompenses de rôles, classement.",
     "groups": [
         {"title": "Gain d'XP", "fields": [
             {"path": "levels.enabled", "label": "Activer les niveaux", "type": "bool"},
             {"path": "levels.min_xp", "label": "XP minimum par message", "type": "int", "min": 0, "max": 500},
             {"path": "levels.max_xp", "label": "XP maximum par message", "type": "int", "min": 1, "max": 500},
             {"path": "levels.cooldown", "label": "Délai entre deux gains (secondes)", "type": "int", "min": 0, "max": 600},
             {"path": "levels.voice_enabled", "label": "Donner de l'XP en vocal", "type": "bool",
              "help": "Seulement si au moins 2 personnes sont dans le salon et ne sont pas en sourdine."},
             {"path": "levels.voice_xp", "label": "XP par minute en vocal", "type": "int", "min": 0, "max": 200},
             {"path": "levels.ignored_channels", "label": "Salons sans XP", "type": "channels"},
             {"path": "levels.ignored_roles", "label": "Rôles sans XP", "type": "roles"},
             {"path": "levels.boost_roles", "label": "Rôles avec bonus d'XP (boosters, VIP…)", "type": "roles"},
             {"path": "levels.boost_percent", "label": "Bonus d'XP (%)", "type": "int", "min": 0, "max": 500}]},
         {"title": "Annonce de niveau", "fields": [
             {"path": "levels.announce", "label": "Où annoncer", "type": "select",
              "choices": [("same", "Dans le salon du message"), ("channel", "Dans un salon dédié"), ("dm", "En message privé"), ("off", "Nulle part")]},
             {"path": "levels.channel", "label": "Salon dédié", "type": "channel"},
             {"path": "levels.message", "label": "Message", "type": "text", "help": "Variables : {user} {username} {level} {xp}"}]},
         {"title": "Récompenses de rôles", "fields": [
             {"path": "levels.rewards", "label": "Rôle offert à chaque palier", "type": "rewards",
              "help": "Le bot doit avoir un rôle plus haut que ces rôles dans la liste."},
             {"path": "levels.stack_rewards", "label": "Garder aussi les anciens rôles de palier", "type": "bool"}]}]},

    {"group": "community", "id": "starboard", "title": "Starboard", "icon": "star",
     "desc": "Les meilleurs messages sont mis en avant dans un salon dédié.",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "starboard.enabled", "label": "Activer", "type": "bool"},
         {"path": "starboard.channel", "label": "Salon du starboard", "type": "channel"},
         {"path": "starboard.emoji", "label": "Émoji", "type": "text", "help": "⭐ par défaut. Un émoji Unicode (pas un émoji personnalisé)."},
         {"path": "starboard.threshold", "label": "Réactions nécessaires", "type": "int", "min": 1, "max": 50},
         {"path": "starboard.self_star", "label": "Compter la réaction de l'auteur", "type": "bool"},
         {"path": "starboard.ignore_nsfw", "label": "Ignorer les salons NSFW", "type": "bool"},
         {"path": "starboard.ignored_channels", "label": "Salons ignorés", "type": "channels"},
         {"path": "starboard.color", "label": "Couleur", "type": "color"}]}]},

    {"group": "community", "id": "socials", "title": "Réseaux sociaux", "icon": "bell",
     "desc": "Annonces YouTube, Twitch et TikTok. Les chaînes se gèrent dans le menu « Réseaux ».",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "socials.enabled", "label": "Activer les notifications", "type": "bool"},
         {"path": "socials.interval", "label": "Fréquence de vérification (minutes)", "type": "int", "min": 3, "max": 120}]}]},

    {"group": "team", "id": "applications", "title": "Candidatures", "icon": "clipboard",
     "desc": "Staff, testeurs, content creators : questions en privé puis validation par l'équipe.",
     "actions": [{"id": "applications_panel", "label": "Publier le panneau dans le salon choisi"}],
     "groups": [
         {"title": "Fonctionnement", "fields": [
             {"path": "applications.enabled", "label": "Activer", "type": "bool"},
             {"path": "applications.panel_channel", "label": "Salon du panneau", "type": "channel"},
             {"path": "applications.review_channel", "label": "Salon où l'équipe lit les candidatures", "type": "channel"},
             {"path": "applications.category", "label": "Catégorie des salons de candidature", "type": "category"},
             {"path": "applications.reviewer_roles", "label": "Rôles qui peuvent accepter / refuser", "type": "roles"},
             {"path": "applications.cooldown_days", "label": "Délai avant de repostuler après un refus (jours)", "type": "int", "min": 0, "max": 365},
             {"path": "applications.timeout", "label": "Expiration d'une candidature non terminée (minutes)", "type": "int", "min": 5, "max": 720},
             {"path": "applications.dm_result", "label": "Prévenir le candidat en message privé", "type": "bool"}]},
         {"title": "Panneau", "fields": [
             {"path": "applications.panel_title", "label": "Titre", "type": "text"},
             {"path": "applications.panel_text", "label": "Texte", "type": "textarea"}]},
         {"title": "Postes et questions", "fields": [
             {"path": "applications.types", "label": "Postes", "type": "apptypes",
              "help": "Un bloc par poste, séparés par une ligne `---`. 1re ligne : `emoji | Nom | Rôle donné si accepté | ouvert ou fermé` "
                      "(rôle et statut facultatifs). Puis une question par ligne."}]}]},

    {"group": "team", "id": "invites", "title": "Invitations", "icon": "userplus",
     "desc": "Qui a invité qui, classement des recruteurs, détection des faux comptes. Nécessite la permission « Gérer le serveur ».",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "invites.enabled", "label": "Activer le suivi", "type": "bool"},
         {"path": "invites.log", "label": "Écrire dans les journaux à chaque arrivée", "type": "bool"},
         {"path": "invites.fake_days", "label": "Compte « récent » (jours)", "type": "int", "min": 1, "max": 90,
          "help": "Les invités dont le compte est plus jeune ne comptent pas dans le classement."},
         {"path": "invites.leaderboard_size", "label": "Taille du classement Discord", "type": "int", "min": 3, "max": 25}]}]},
]
BY_ID = {s["id"]: s for s in SECTIONS}
GROUPS = [("server", "Serveur"), ("community", "Communauté & jeux"), ("team", "Équipe")]


# ---------------------------------------------------------------- formats personnalisés
def warns_to_text(rules: list[dict]) -> str:
    out = []
    for r in rules:
        d = f" {fmt_duration(r['duration']).replace(' ', '')}" if r.get("duration") else ""
        out.append(f"{r['warns']} {r['action']}{d}")
    return "\n".join(out)


def text_to_warns(text: str) -> list[dict]:
    rules = []
    for line in text.splitlines():
        p = line.split()
        if len(p) < 2 or not p[0].isdigit() or p[1].lower() not in ("timeout", "kick", "ban"):
            continue
        dur = parse_duration(p[2]) if len(p) > 2 else 0
        rules.append({"warns": int(p[0]), "action": p[1].lower(), "duration": dur or 0})
    return sorted(rules, key=lambda r: r["warns"])[:10]


def types_to_text(types: list[dict]) -> str:
    return "\n---\n".join(f"{t.get('emoji', '')} | {t['label']}\n" + "\n".join(t["questions"]) for t in types)


def text_to_types(text: str) -> list[dict]:
    out, seen = [], set()
    for block in text.replace("\r", "").split("\n---"):
        lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
        if not lines or "|" not in lines[0]:
            continue
        emoji, label = (x.strip() for x in lines[0].split("|", 1))
        key = slug(label)[:40]
        if not label or key in seen or len(lines) < 2:
            continue
        seen.add(key)
        out.append({"key": key, "label": label[:100], "emoji": emoji or None, "questions": [q[:400] for q in lines[1:11]]})
    return out[:25]


# ---------------------------------------------------------------- candidatures
def apptypes_to_text(types: list[dict], guild=None) -> str:
    out = []
    for t in types:
        role = guild.get_role(t["role_id"]) if guild and t.get("role_id") else None
        head = f"{t.get('emoji') or ''} | {t['label']} | {role.name if role else ''} | {'ouvert' if t.get('open', True) else 'fermé'}"
        out.append(head + "\n" + "\n".join(t["questions"]))
    return "\n---\n".join(out)


def text_to_apptypes(text: str, guild=None) -> list[dict]:
    by_name = {r.name.lower(): r.id for r in guild.roles} if guild else {}
    out, seen = [], set()
    for block in text.replace("\r", "").split("\n---"):
        lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
        if not lines or "|" not in lines[0]:
            continue
        parts = [p.strip() for p in lines[0].split("|")]
        emoji, label = parts[0], parts[1] if len(parts) > 1 else ""
        role_txt = parts[2] if len(parts) > 2 else ""
        status = parts[3].lower() if len(parts) > 3 else "ouvert"
        key = slug(label)[:40]
        if not label or key in seen or len(lines) < 2:
            continue
        seen.add(key)
        role_id = None
        if role_txt:
            role_id = int(role_txt) if role_txt.isdigit() else by_name.get(role_txt.lower().lstrip("@"))
        out.append({"key": key, "label": label[:100], "emoji": emoji or None, "role_id": role_id,
                    "open": not status.startswith(("ferm", "close", "non")), "questions": [q[:400] for q in lines[1:11]]})
    return out[:25]


# ---------------------------------------------------------------- récompenses de niveau
REWARD_ROWS = 10
