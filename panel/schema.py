"""Description des réglages affichés dans le panel (formulaires générés automatiquement)."""
from __future__ import annotations

from bot.utils.helpers import fmt_duration, parse_duration, slug

# types : bool, int, text, textarea, color, select, channel, voice, category, role, roles, channels, voices, lines, warns, tickettypes
SECTIONS = [
    {"id": "logs", "title": "Journaux", "icon": "file", "desc": "Où le bot écrit ce qui se passe sur le serveur.",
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

    {"id": "welcome", "title": "Bienvenue", "icon": "sparkles", "desc": "Message d'accueil moderne (composants Discord V2).",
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

    {"id": "rules", "title": "Règlement", "icon": "book", "desc": "Écris le règlement et publie-le en un clic (avec bouton d'acceptation optionnel).",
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

    {"id": "moderation", "title": "Modération", "icon": "gavel", "desc": "Avertissements et sanctions automatiques.",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "moderation.dm_users", "label": "Prévenir le membre sanctionné en message privé", "type": "bool"},
         {"path": "moderation.warn_actions", "label": "Sanctions automatiques selon les warns", "type": "warns",
          "help": "Une règle par ligne : `nombre_de_warns action durée`. Ex : `3 timeout 1h`, `5 kick`, `7 ban`."}]}]},

    {"id": "security", "title": "Sécurité", "icon": "shield", "desc": "AutoMod, anti-raid, anti-nuke et vérification.",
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
         {"title": "Vérification", "fields": [
             {"path": "security.verification.enabled", "label": "Activer", "type": "bool", "help": "Publie le panneau avec `/verification` sur Discord."},
             {"path": "security.verification.role", "label": "Rôle donné après vérification", "type": "role"},
             {"path": "security.verification.remove_role", "label": "Rôle retiré après vérification", "type": "role"},
             {"path": "security.verification.captcha", "label": "Demander un code anti-robot", "type": "bool"}]}]},

    {"id": "tickets", "title": "Tickets", "icon": "ticket", "desc": "Tickets en deux phases avec questions et transcriptions.",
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

    {"id": "voice", "title": "Vocaux temporaires", "icon": "volume", "desc": "« Join to create » : un salon vocal par membre.",
     "groups": [{"title": "Réglages", "fields": [
         {"path": "voice.enabled", "label": "Activer", "type": "bool"},
         {"path": "voice.creators", "label": "Salons « Join to create »", "type": "voices"},
         {"path": "voice.category", "label": "Catégorie des vocaux créés", "type": "category"},
         {"path": "voice.name_template", "label": "Nom des salons", "type": "text", "help": "Variables : {username} {server}"},
         {"path": "voice.user_limit", "label": "Limite de places par défaut (0 = illimité)", "type": "int", "min": 0, "max": 99}]}]},

    {"id": "stats", "title": "Statistiques", "icon": "chart", "desc": "Compteurs affichés dans le nom de salons vocaux.",
     "actions": [{"id": "stats_build", "label": "Créer / mettre à jour les salons"}],
     "groups": [{"title": "Compteurs", "fields": [
         {"path": "stats.enabled", "label": "Activer", "type": "bool"}] + [
         f for k, lbl in (("members", "Membres"), ("humans", "Humains"), ("bots", "Bots"), ("boosts", "Boosts"),
                          ("channels", "Salons"), ("tickets", "Tickets ouverts"))
         for f in ({"path": f"stats.items.{k}.enabled", "label": f"{lbl} — afficher", "type": "bool"},
                   {"path": f"stats.items.{k}.name", "label": f"{lbl} — texte", "type": "text", "help": "{n} = la valeur"})]}]},
]
BY_ID = {s["id"]: s for s in SECTIONS}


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
