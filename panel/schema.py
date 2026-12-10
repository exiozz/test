"""Description of the settings shown in the panel (auto-generated forms)."""
from __future__ import annotations

from bot.utils.helpers import fmt_duration, parse_duration, slug

# types : bool, int, text, textarea, color, select, channel, voice, category, role, roles, channels, voices, lines, warns, tickettypes
SECTIONS = [
    {"group": "server", "id": "logs", "title": "Logs", "icon": "file", "desc": "Where the bot writes what happens on the server.",
     "groups": [
         {"title": "Channels", "fields": [
             {"path": "logs.enabled", "label": "Enable logs", "type": "bool"},
             {"path": "logs.channel", "label": "Logs channel", "type": "channel"},
             {"path": "logs.mod_channel", "label": "Sanctions channel (optional)", "type": "channel",
              "help": "Sanctions, security and tickets. Defaults to the logs channel."}]},
         {"title": "Tracked events", "fields": [
             {"path": "logs.messages", "label": "Deleted / edited messages", "type": "bool"},
             {"path": "logs.members", "label": "Joins, leaves, nicknames", "type": "bool"},
             {"path": "logs.voice", "label": "Voice activity", "type": "bool"},
             {"path": "logs.roles", "label": "Role changes", "type": "bool"},
             {"path": "logs.channels", "label": "Channel creation / deletion", "type": "bool"}]}]},

    {"group": "server", "id": "welcome", "title": "Welcome", "icon": "sparkles", "desc": "Modern welcome message (Discord V2 components).",
     "actions": [{"id": "welcome_test", "label": "Send a preview in the channel"}],
     "groups": [
         {"title": "Welcome message", "fields": [
             {"path": "welcome.enabled", "label": "Enable", "type": "bool"},
             {"path": "welcome.channel", "label": "Channel", "type": "channel"},
             {"path": "welcome.silent", "label": "Send in silent mode (@silent)", "type": "bool",
              "help": "No notification or ping sound for members when the message arrives."},
             {"path": "welcome.color", "label": "Card color", "type": "color"},
             {"path": "welcome.title", "label": "Title", "type": "text", "help": "Variables: {user} {username} {server} {count}"},
             {"path": "welcome.intro", "label": "Text next to the avatar", "type": "textarea"},
             {"path": "welcome.body", "label": "Main text", "type": "textarea",
              "help": "Write #channel-name to mention a channel automatically."},
             {"path": "welcome.footer", "label": "Small footer text", "type": "text"},
             {"path": "welcome.banner", "label": "Banner", "type": "select",
              "choices": [("default", "Os'Studio banner"), ("custom", "Custom image (URL)"), ("none", "None")]},
             {"path": "welcome.banner_url", "label": "Custom image URL", "type": "text"}]},
         {"title": "On join", "fields": [
             {"path": "welcome.autoroles", "label": "Roles given automatically", "type": "roles"},
             {"path": "welcome.dm_enabled", "label": "Also send a direct message", "type": "bool"},
             {"path": "welcome.dm_text", "label": "Direct message text", "type": "textarea"}]},
         {"title": "On leave", "fields": [
             {"path": "welcome.leave_enabled", "label": "Announce departures", "type": "bool"},
             {"path": "welcome.leave_channel", "label": "Departures channel", "type": "channel"},
             {"path": "welcome.leave_text", "label": "Text", "type": "text"}]}]},

    {"group": "server", "id": "rules", "title": "Rules", "icon": "book", "desc": "Write the rules and post them in one click (with an optional accept button).",
     "actions": [{"id": "rules_publish", "label": "Post / update the rules"}],
     "groups": [
         {"title": "Message", "fields": [
             {"path": "rules.channel", "label": "Rules channel", "type": "channel"},
             {"path": "rules.title", "label": "Title", "type": "text"},
             {"path": "rules.color", "label": "Card color", "type": "color"},
             {"path": "rules.body", "label": "Rules", "type": "textarea", "rows": 18,
              "help": "Put `---` alone on a line to separate two articles. Discord formatting: **bold**, *italic*, > quote, links [text](url)."},
             {"path": "rules.image_url", "label": "Image / banner (URL, optional)", "type": "text"},
             {"path": "rules.footer", "label": "Small footer text", "type": "text"}]},
         {"title": "Accept button", "fields": [
             {"path": "rules.accept_enabled", "label": "Show an \"I accept\" button", "type": "bool"},
             {"path": "rules.accept_label", "label": "Button text", "type": "text"},
             {"path": "rules.accept_role", "label": "Role given on acceptance", "type": "role",
              "help": "Ideal to unlock the rest of the server."},
             {"path": "rules.remove_role", "label": "Role removed on acceptance (optional)", "type": "role"}]}]},

    {"group": "server", "id": "moderation", "title": "Moderation", "icon": "gavel", "desc": "Warnings and automatic sanctions.",
     "groups": [{"title": "Settings", "fields": [
         {"path": "moderation.dm_users", "label": "Notify the sanctioned member by direct message", "type": "bool"},
         {"path": "moderation.warn_actions", "label": "Automatic sanctions based on warns", "type": "warns",
          "help": "One rule per line: `number_of_warns action duration`. E.g. `3 timeout 1h`, `5 kick`, `7 ban`."}]},
         {"title": "Sanction appeals", "fields": [
             {"path": "appeals.enabled", "label": "Allow appeals", "type": "bool",
              "help": "The sanctioned member receives an \"Appeal\" button in their direct message."},
             {"path": "appeals.channel", "label": "Channel where the team sees appeals", "type": "channel"},
             {"path": "appeals.ping_role", "label": "Role to notify", "type": "role"},
             {"path": "appeals.cooldown_days", "label": "Delay before a new appeal after a refusal (days)", "type": "int", "min": 0, "max": 365}]}]},

    {"group": "server", "id": "security", "title": "Security", "icon": "shield", "desc": "AutoMod, anti-raid, anti-nuke and verification.",
     "groups": [
         {"title": "General", "fields": [
             {"path": "security.whitelist_roles", "label": "Roles ignored by security", "type": "roles"},
             {"path": "security.ignored_channels", "label": "Ignored channels", "type": "channels"},
             {"path": "security.punish_action", "label": "Sanction for serious violations", "type": "select",
              "choices": [("timeout", "Timeout"), ("kick", "Kick"), ("ban", "Ban")]},
             {"path": "security.punish_minutes", "label": "Timeout duration (minutes)", "type": "int", "min": 1, "max": 40320}]},
         {"title": "Anti-spam", "fields": [
             {"path": "security.antispam.enabled", "label": "Enable", "type": "bool"},
             {"path": "security.antispam.messages", "label": "Max messages", "type": "int", "min": 2, "max": 30},
             {"path": "security.antispam.seconds", "label": "…within how many seconds", "type": "int", "min": 1, "max": 60},
             {"path": "security.antispam.duplicates", "label": "Max identical messages", "type": "int", "min": 2, "max": 20}]},
         {"title": "Message content", "fields": [
             {"path": "security.antiinvite.enabled", "label": "Block Discord invites", "type": "bool"},
             {"path": "security.antilink.enabled", "label": "Block links (except allowed list)", "type": "bool"},
             {"path": "security.antilink.allowed_domains", "label": "Allowed domains", "type": "lines", "help": "One per line."},
             {"path": "security.badwords.enabled", "label": "Filter banned words", "type": "bool"},
             {"path": "security.badwords.words", "label": "Banned words", "type": "lines", "help": "One per line."},
             {"path": "security.mentions.enabled", "label": "Limit mass mentions", "type": "bool"},
             {"path": "security.mentions.max", "label": "Max mentions per message", "type": "int", "min": 2, "max": 50}]},
         {"title": "Anti-raid", "fields": [
             {"path": "security.antiraid.enabled", "label": "Enable", "type": "bool"},
             {"path": "security.antiraid.joins", "label": "Joins that trigger the alert", "type": "int", "min": 3, "max": 100},
             {"path": "security.antiraid.seconds", "label": "…within how many seconds", "type": "int", "min": 2, "max": 120},
             {"path": "security.antiraid.lockdown_minutes", "label": "Raid mode duration (minutes)", "type": "int", "min": 1, "max": 720},
             {"path": "security.antiraid.alert_role", "label": "Role to notify", "type": "role"},
             {"path": "security.account_age.enabled", "label": "Reject accounts that are too new", "type": "bool"},
             {"path": "security.account_age.min_days", "label": "Minimum account age (days)", "type": "int", "min": 1, "max": 365}]},
         {"title": "Anti-nuke", "fields": [
             {"path": "security.antinuke.enabled", "label": "Enable", "type": "bool",
              "help": "Removes dangerous roles from anyone who mass-deletes / mass-bans."},
             {"path": "security.antinuke.threshold", "label": "Actions that trigger the protection", "type": "int", "min": 2, "max": 20},
             {"path": "security.antinuke.seconds", "label": "…within how many seconds", "type": "int", "min": 5, "max": 300}]},
         {"title": "Anti-scam", "fields": [
             {"path": "security.antiscam.enabled", "label": "Enable", "type": "bool",
              "help": "Detects fake giveaways (MrBeast, Nitro, Robux…), fake websites and learned scam images."},
             {"path": "security.antiscam.action", "label": "Sanction for the member", "type": "select",
              "choices": [("none", "Only delete the message"), ("timeout", "Timeout"), ("kick", "Kick"), ("ban", "Ban")]},
             {"path": "security.antiscam.minutes", "label": "Timeout duration (minutes)", "type": "int", "min": 1, "max": 40320},
             {"path": "security.antiscam.purge", "label": "Also delete their other recent messages", "type": "bool"},
             {"path": "security.antiscam.keywords", "label": "Analyze text (free gifts, fake Nitro…)", "type": "bool"},
             {"path": "security.antiscam.lookalikes", "label": "Spot fake websites (discorcl.com, roblox.com.ro…)", "type": "bool"},
             {"path": "security.antiscam.images", "label": "Recognize learned scam images", "type": "bool",
              "help": "Teach an image with right click on the message → Apps → \"Add to scam images\"."},
             {"path": "security.antiscam.distance", "label": "Image similarity tolerance (0 to 40)", "type": "int", "min": 0, "max": 40,
              "help": "16 by default. The higher it is, the more edited copies are caught (but also more false positives)."},
             {"path": "security.antiscam.extra_domains", "label": "Domains to always block", "type": "lines", "help": "One per line (e.g. free-robux.xyz)."},
             {"path": "security.antiscam.extra_words", "label": "Words / phrases to always block", "type": "lines", "help": "One per line."}]},
         {"title": "Verification", "fields": [
             {"path": "security.verification.enabled", "label": "Enable", "type": "bool", "help": "Post the panel with `/verification` on Discord."},
             {"path": "security.verification.role", "label": "Role given after verification", "type": "role"},
             {"path": "security.verification.remove_role", "label": "Role removed after verification", "type": "role"},
             {"path": "security.verification.captcha", "label": "Ask for an anti-robot code", "type": "bool"}]}]},

    {"group": "server", "id": "tickets", "title": "Tickets", "icon": "ticket", "desc": "Two-phase tickets with questions and transcripts.",
     "actions": [{"id": "ticket_panel", "label": "Post the panel in the chosen channel"}],
     "groups": [
         {"title": "How it works", "fields": [
             {"path": "tickets.enabled", "label": "Enable tickets", "type": "bool"},
             {"path": "tickets.panel_channel", "label": "Panel channel", "type": "channel"},
             {"path": "tickets.pre_category", "label": "Pre-ticket category", "type": "category"},
             {"path": "tickets.category", "label": "Ticket category", "type": "category"},
             {"path": "tickets.staff_roles", "label": "Team roles", "type": "roles"},
             {"path": "tickets.transcript_channel", "label": "Transcripts channel", "type": "channel"},
             {"path": "tickets.max_open", "label": "Max open tickets per member", "type": "int", "min": 1, "max": 10},
             {"path": "tickets.pre_timeout", "label": "Pre-ticket expiry (minutes)", "type": "int", "min": 2, "max": 240},
             {"path": "tickets.dm_transcript", "label": "Send the transcript to the member by DM", "type": "bool"},
             {"path": "tickets.rename_on_claim", "label": "Rename the channel when a staff member takes the ticket", "type": "bool",
              "help": "Discord allows only 2 renames per 10 minutes per channel."},
             {"path": "tickets.claim_name", "label": "Channel name once taken", "type": "text",
              "help": "Variables: {number} (e.g. 0007), {type} (e.g. bug-in-game), {claimer} (username of the staff member). Default: {number}-{type}-{claimer}"}]},
         {"title": "Automatic help", "fields": [
             {"path": "tickets.auto_help", "label": "Let the bot help before the ticket", "type": "bool",
              "help": "Before the questions, the member can describe the problem and the bot answers from your FAQ. If it is not enough, the member types /humain (or presses the button) and the team takes over. Never used for the types marked `human`."},
             {"path": "tickets.auto_faq", "label": "Automatic answers (FAQ)", "type": "textarea", "rows": 8,
              "help": "One per line: `question | answer`. The FAQ of the \"Dashboard access\" page is used too. With no FAQ at all, the bot does not offer automatic help."},
             {"path": "tickets.auto_ai", "label": "Use the AI to understand questions", "type": "bool",
              "help": "Uses the Gemini key of the AI assistant. The AI only answers from your FAQ. Without it, the bot matches keywords."},
             {"path": "tickets.auto_max", "label": "Max automatic answers per request", "type": "int", "min": 1, "max": 20}]},
         {"title": "Panel", "fields": [
             {"path": "tickets.panel_title", "label": "Title", "type": "text"},
             {"path": "tickets.panel_text", "label": "Text", "type": "textarea"}]},
         {"title": "Ticket types and questions", "fields": [
             {"path": "tickets.types", "label": "Types", "type": "tickettypes",
              "help": "One block per type, separated by a `---` line. 1st line: `emoji | Name`. Add `| human` (`emoji | Name | human`) so the bot never tries to help first, e.g. for recruitment. Then one question per line (asked one by one)."}]}]},

    {"group": "server", "id": "voice", "title": "Temporary voice", "icon": "volume", "desc": "\"Join to create\": one voice channel per member.",
     "groups": [{"title": "Settings", "fields": [
         {"path": "voice.enabled", "label": "Enable", "type": "bool"},
         {"path": "voice.creators", "label": "\"Join to create\" channels", "type": "voices"},
         {"path": "voice.category", "label": "Category of created channels", "type": "category"},
         {"path": "voice.name_template", "label": "Channel names", "type": "text", "help": "Variables: {username} {server}"},
         {"path": "voice.user_limit", "label": "Default user limit (0 = unlimited)", "type": "int", "min": 0, "max": 99}]}]},

    {"group": "server", "id": "stats", "title": "Statistics", "icon": "chart", "desc": "Counters shown in voice channel names.",
     "actions": [{"id": "stats_build", "label": "Create / update the channels"}],
     "groups": [{"title": "Counters", "fields": [
         {"path": "stats.enabled", "label": "Enable", "type": "bool"}] + [
         f for k, lbl in (("members", "Members"), ("humans", "Humans"), ("bots", "Bots"), ("boosts", "Boosts"),
                          ("channels", "Channels"), ("tickets", "Open tickets"), ("players", "Players in game (Roblox)"),
                          ("voice", "People in voice"), ("lune", "Last person who took care of Lune"))
         for f in ({"path": f"stats.items.{k}.enabled", "label": f"{lbl} — show", "type": "bool"},
                   {"path": f"stats.items.{k}.name", "label": f"{lbl} — text", "type": "text", "help": "{n} = the value"})]}]},

    {"group": "community", "id": "music", "title": "Music", "icon": "volume",
     "desc": "Music player in voice channels (YouTube, SoundCloud...). Members use /music or the Music page of this panel.",
     "groups": [{"title": "Player", "fields": [
         {"path": "music.enabled", "label": "Enable music", "type": "bool"},
         {"path": "music.max_duration_min", "label": "Longest track allowed (minutes, 0 = no limit)", "type": "int", "min": 0, "max": 600},
         {"path": "music.max_queue", "label": "Max tracks in the queue", "type": "int", "min": 5, "max": 500},
         {"path": "music.default_volume", "label": "Starting volume (%)", "type": "int", "min": 1, "max": 100},
         {"path": "music.max_volume", "label": "Highest volume members can set (%)", "type": "int", "min": 10, "max": 200},
         {"path": "music.idle_leave_min", "label": "Leave the voice channel after this many idle minutes", "type": "int", "min": 1, "max": 120},
         {"path": "music.alone_leave_min", "label": "Leave when alone for this many minutes", "type": "int", "min": 1, "max": 60},
         {"path": "music.announce", "label": "Post a \"now playing\" message with buttons", "type": "bool"},
         {"path": "music.channel", "label": "Channel for those messages when music is started from the panel", "type": "channel"}]}]},

    {"group": "community", "id": "roblox", "title": "Roblox games", "icon": "gamepad",
     "desc": "Live stats of your games: players, likes, visits, update detection.",
     "actions": [{"id": "roblox_refresh", "label": "Post / refresh the board now"}],
     "groups": [
         {"title": "Followed games", "fields": [
             {"path": "roblox.games", "label": "Games (5 maximum)", "type": "lines", "rows": 5,
              "help": "One link per line, e.g. https://www.roblox.com/games/1234567890/My-Game — the place or universe ID works too."}]},
         {"title": "Live board", "fields": [
             {"path": "roblox.enabled", "label": "Show the games board", "type": "bool"},
             {"path": "roblox.channel", "label": "Board channel", "type": "channel"},
             {"path": "roblox.interval", "label": "Update frequency (minutes)", "type": "int", "min": 2, "max": 120},
             {"path": "roblox.color", "label": "Color", "type": "color"},
             {"path": "roblox.button_label", "label": "Button text", "type": "text"}]},
         {"title": "Game updates", "fields": [
             {"path": "roblox.alert_updates", "label": "Notify when a game is updated", "type": "bool"},
             {"path": "roblox.alert_channel", "label": "Alerts channel", "type": "channel"},
             {"path": "roblox.alert_role", "label": "Role to mention", "type": "role"},
             {"path": "roblox.auto_draft", "label": "Create a devlog draft automatically", "type": "bool",
              "help": "You only have to fill in the update notes in \"Devlogs\"."}]}]},

    {"group": "community", "id": "devlog", "title": "Devlog settings", "icon": "pen",
     "desc": "Default values for devlogs. You can write as many devlogs as you want: each one is created and listed in the \"Devlogs\" menu.",
     "groups": [{"title": "Publishing", "fields": [
         {"path": "devlog.channel", "label": "Devlog channel", "type": "channel"},
         {"path": "devlog.ping_role", "label": "Role mentioned by default", "type": "role"},
         {"path": "devlog.default_game", "label": "Default game", "type": "text",
          "help": "Optional. Only pre-fills the \"Game\" box of a new devlog. Leave it empty if you have several games: you pick the game on each devlog."},
         {"path": "devlog.color", "label": "Card color", "type": "color"},
         {"path": "devlog.footer", "label": "Small footer text", "type": "text"},
         {"path": "devlog.show_author", "label": "Show the author", "type": "bool"},
         {"path": "devlog.thread", "label": "Create a thread under each devlog", "type": "bool"}]}]},

    {"group": "community", "id": "support", "title": "Support & reports", "icon": "bell",
     "desc": "Help card sent when someone writes to the bot in private, and member reports for your team.",
     "actions": [{"id": "support_test", "label": "Send me the help card in DM"}],
     "groups": [
         {"title": "Help card (private messages)", "fields": [
             {"path": "support.enabled", "label": "Answer private messages with the help card", "type": "bool"},
             {"path": "support.title", "label": "Title", "type": "text"},
             {"path": "support.text", "label": "Text", "type": "textarea",
              "help": "Explain your server: how to get help, rules, games... {server} = the server name. Discord formatting works (**bold**)."},
             {"path": "support.show_ticket", "label": "\"Open a ticket\" button", "type": "bool",
              "help": "Needs a ticket panel channel (Tickets menu)."},
             {"path": "support.show_rules", "label": "\"Server rules\" button", "type": "bool",
              "help": "Needs a rules channel (Rules menu)."},
             {"path": "support.links", "label": "Extra link buttons (3 maximum)", "type": "lines", "rows": 3,
              "help": "One per line: `Text | https://link`. E.g. `Our Discord | https://discord.gg/xxxx`."},
             {"path": "support.cooldown_min", "label": "Minutes before the card is sent again to the same person", "type": "int", "min": 1, "max": 1440}]},
         {"title": "Member reports", "fields": [
             {"path": "support.report_enabled", "label": "Allow reports", "type": "bool",
              "help": "Members use the \"Report a member\" button of the help card, `/report` or a right click on a member → Apps → Report member."},
             {"path": "support.report_channel", "label": "Channel where the team receives reports", "type": "channel",
              "help": "Pick a private staff channel."},
             {"path": "support.report_ping_role", "label": "Role to notify", "type": "role"},
             {"path": "support.report_dm_owner", "label": "Also send each report to the server owner by DM", "type": "bool"},
             {"path": "support.report_dm_users", "label": "Also send each report by DM to these people", "type": "lines", "rows": 3,
              "help": "One Discord user ID per line (right click a profile → Copy User ID, with developer mode on)."},
             {"path": "support.report_max_per_day", "label": "Reports per member per day (anti-abuse)", "type": "int", "min": 1, "max": 50},
             {"path": "support.report_confirm_dm", "label": "Tell the reporter when the team has handled the report", "type": "bool"}]}]},

    {"group": "community", "id": "ai", "title": "AI assistant", "icon": "sparkles",
     "desc": "A Gemini-powered assistant that answers in the channels you choose, with limits. Needs GEMINI_API_KEY in the bot's .env file (free key on aistudio.google.com/apikey).",
     "actions": [{"id": "ai_test", "label": "Test the AI connection"}],
     "groups": [
         {"title": "Assistant", "fields": [
             {"path": "ai.enabled", "label": "Turn the AI on", "type": "bool"},
             {"path": "ai.channels", "label": "AI channels", "type": "channels",
              "help": "The AI answers every message sent in these channels (and in their threads)."},
             {"path": "ai.reply_on_mention", "label": "Also answer when someone mentions the bot, in any channel", "type": "bool",
              "help": "Members can also use the /ask command."},
             {"path": "ai.persona", "label": "Personality and knowledge", "type": "textarea",
              "help": "Who the AI is and what it knows about your server and games. The more precise, the better the answers."},
             {"path": "ai.tone", "label": "Style", "type": "select",
              "choices": [("precise", "Precise and serious"), ("balanced", "Balanced"), ("creative", "Creative and playful")]},
             {"path": "ai.max_chars", "label": "Maximum answer length (characters)", "type": "int", "min": 100, "max": 1900},
             {"path": "ai.memory_turns", "label": "Messages remembered per member", "type": "int", "min": 0, "max": 10,
              "help": "0 = every question is independent. The memory is forgotten after 30 minutes."},
             {"path": "ai.model", "label": "Gemini model", "type": "text",
              "help": "E.g. gemini-3.5-flash-lite (fast, high free limits) or gemini-3.8-flash (smarter)."},
             {"path": "ai.fallback_model", "label": "Backup model", "type": "text",
              "help": "Used automatically when the main model is overloaded (Google error 503). Leave empty to disable."}]},
         {"title": "Limits", "fields": [
             {"path": "ai.user_cooldown", "label": "Seconds between two questions of the same member", "type": "int", "min": 0, "max": 600},
             {"path": "ai.daily_limit", "label": "Questions per member per day", "type": "int", "min": 0, "max": 1000,
              "help": "0 = unlimited. The day ends at midnight (Paris time)."},
             {"path": "ai.server_daily_limit", "label": "Questions per day for the whole server", "type": "int", "min": 0, "max": 100000,
              "help": "0 = unlimited. Protects your free quota."},
             {"path": "ai.max_input_chars", "label": "Maximum length of a question (characters)", "type": "int", "min": 50, "max": 2000},
             {"path": "ai.staff_unlimited", "label": "No limits for the team (Manage Server permission)", "type": "bool"},
             {"path": "ai.allowed_roles", "label": "Only these roles can use the AI", "type": "roles", "help": "Leave empty to allow everyone."},
             {"path": "ai.blocked_roles", "label": "These roles cannot use the AI", "type": "roles"},
             {"path": "ai.limit_message", "label": "Message when the daily limit is reached", "type": "text", "help": "{limit} = the daily limit."}]}]},

    {"group": "community", "id": "translate", "title": "Translation", "icon": "sparkles",
     "desc": "Members react with a flag under a message and the bot translates it (French / English). Uses the Gemini key of the AI assistant.",
     "groups": [
         {"title": "Flag reactions", "fields": [
             {"path": "translate.enabled", "label": "Turn translation on", "type": "bool",
              "help": "React with 🇫🇷 to get the message in French, 🇬🇧 (or 🇺🇸) to get it in English. Needs GEMINI_API_KEY in the bot's .env file."},
             {"path": "translate.fr", "label": "Allow 🇫🇷 (translate to French)", "type": "bool"},
             {"path": "translate.en", "label": "Allow 🇬🇧 / 🇺🇸 (translate to English)", "type": "bool"},
             {"path": "translate.delete_after", "label": "Delete the translation after (seconds)", "type": "int", "min": 0, "max": 3600,
              "help": "0 = keep it. A short delay keeps the channels clean."},
             {"path": "translate.blocked_channels", "label": "Channels where translation is off", "type": "channels"}]},
         {"title": "Limits", "fields": [
             {"path": "translate.cooldown", "label": "Seconds between two translations of the same member", "type": "int", "min": 0, "max": 600},
             {"path": "translate.daily_limit", "label": "Translations per member per day", "type": "int", "min": 0, "max": 1000, "help": "0 = unlimited."},
             {"path": "translate.staff_unlimited", "label": "No limits for the team (Manage Messages permission)", "type": "bool"}]}]},

    {"group": "community", "id": "counting", "title": "Counting game", "icon": "chart",
     "desc": "Members count 1, 2, 3... one after the other. A mistake sends the count back to 0 and the message of the best score is pinned.",
     "actions": [{"id": "counting_reset", "label": "Send the count back to 0"}],
     "groups": [{"title": "Game", "fields": [
         {"path": "counting.enabled", "label": "Turn the game on", "type": "bool"},
         {"path": "counting.channel", "label": "Counting channel", "type": "channel",
          "help": "The bot needs Manage Messages in this channel to pin the best score."},
         {"path": "counting.allow_same_user", "label": "A member can count twice in a row", "type": "bool"},
         {"path": "counting.react", "label": "React with ✅ to each correct number", "type": "bool"},
         {"path": "counting.strict", "label": "Delete messages that are not numbers", "type": "bool",
          "help": "Keeps the channel clean. The team (Manage Messages) is never deleted."},
         {"path": "counting.pin_record", "label": "Pin the message of the best score", "type": "bool"},
         {"path": "counting.silent", "label": "Send the bot's messages in silent mode (@silent)", "type": "bool"},
         {"path": "counting.fail_message", "label": "Message when someone makes a mistake", "type": "textarea",
          "help": "{user} = the member, {reason}, {count} = number reached, {number} = the wrong number, {record} = best score."}]}]},

    {"group": "community", "id": "streak", "title": "Daily streak", "icon": "trophy",
     "desc": "Members send a message every day to keep a streak and earn XP. Shown in /leaderboard and /streak.",
     "groups": [{"title": "Streak", "fields": [
         {"path": "streak.enabled", "label": "Turn streaks on", "type": "bool"},
         {"path": "streak.silent", "label": "Send milestone messages in silent mode (@silent)", "type": "bool"},
         {"path": "streak.channel", "label": "Channel where messages count", "type": "channel",
          "help": "E.g. #general. Leave empty to count messages in every channel."},
         {"path": "streak.min_chars", "label": "Minimum message length (characters)", "type": "int", "min": 1, "max": 100},
         {"path": "streak.xp_base", "label": "XP for the first message of the day", "type": "int", "min": 0, "max": 1000},
         {"path": "streak.xp_per_day", "label": "Extra XP per day of streak", "type": "int", "min": 0, "max": 200,
          "help": "Day 1 = base XP, day 2 = base + this, day 3 = base + 2 × this..."},
         {"path": "streak.xp_max_bonus", "label": "Maximum extra XP", "type": "int", "min": 0, "max": 2000},
         {"path": "streak.react", "label": "React to the first message of the day", "type": "bool"},
         {"path": "streak.emoji", "label": "Reaction emoji", "type": "text"},
         {"path": "streak.milestone_every", "label": "Congratulate every N days of streak", "type": "int", "min": 0, "max": 365,
          "help": "0 = never. E.g. 7 = a message at 7, 14, 21 days..."}]}]},

    {"group": "community", "id": "levels", "title": "Levels & XP", "icon": "trophy",
     "desc": "XP earned by chatting and in voice, role rewards, leaderboard.",
     "groups": [
         {"title": "XP gain", "fields": [
             {"path": "levels.enabled", "label": "Enable levels", "type": "bool"},
             {"path": "levels.min_xp", "label": "Minimum XP per message", "type": "int", "min": 0, "max": 500},
             {"path": "levels.max_xp", "label": "Maximum XP per message", "type": "int", "min": 1, "max": 500},
             {"path": "levels.cooldown", "label": "Delay between two gains (seconds)", "type": "int", "min": 0, "max": 600},
             {"path": "levels.voice_enabled", "label": "Give XP in voice", "type": "bool",
              "help": "Only if at least 2 people are in the channel and not muted."},
             {"path": "levels.voice_xp", "label": "XP per minute in voice", "type": "int", "min": 0, "max": 200},
             {"path": "levels.ignored_channels", "label": "Channels without XP", "type": "channels"},
             {"path": "levels.ignored_roles", "label": "Roles without XP", "type": "roles"},
             {"path": "levels.boost_roles", "label": "Roles with XP bonus (boosters, VIP…)", "type": "roles"},
             {"path": "levels.boost_percent", "label": "XP bonus (%)", "type": "int", "min": 0, "max": 500}]},
         {"title": "Level-up announcement", "fields": [
             {"path": "levels.announce", "label": "Where to announce", "type": "select",
              "choices": [("same", "In the message's channel"), ("channel", "In a dedicated channel"), ("dm", "By direct message"), ("off", "Nowhere")]},
             {"path": "levels.channel", "label": "Dedicated channel", "type": "channel"},
             {"path": "levels.silent", "label": "Send in silent mode (@silent)", "type": "bool",
              "help": "The announcement does not notify anyone."},
             {"path": "levels.message", "label": "Message", "type": "text", "help": "Variables: {user} {username} {level} {xp}"}]},
         {"title": "Role rewards", "fields": [
             {"path": "levels.rewards", "label": "Role given at each milestone", "type": "rewards",
              "help": "The bot must have a role higher than these roles in the list."},
             {"path": "levels.stack_rewards", "label": "Also keep previous milestone roles", "type": "bool"}]}]},

    {"group": "community", "id": "starboard", "title": "Starboard", "icon": "star",
     "desc": "The best messages are highlighted in a dedicated channel.",
     "groups": [{"title": "Settings", "fields": [
         {"path": "starboard.enabled", "label": "Enable", "type": "bool"},
         {"path": "starboard.channel", "label": "Starboard channel", "type": "channel"},
         {"path": "starboard.emoji", "label": "Emoji", "type": "text", "help": "⭐ by default. A Unicode emoji (not a custom emoji)."},
         {"path": "starboard.threshold", "label": "Reactions needed", "type": "int", "min": 1, "max": 50},
         {"path": "starboard.self_star", "label": "Count the author's reaction", "type": "bool"},
         {"path": "starboard.ignore_nsfw", "label": "Ignore NSFW channels", "type": "bool"},
         {"path": "starboard.ignored_channels", "label": "Ignored channels", "type": "channels"},
         {"path": "starboard.silent", "label": "Send in silent mode (@silent)", "type": "bool"},
         {"path": "starboard.color", "label": "Color", "type": "color"}]}]},

    {"group": "community", "id": "giveaways", "title": "Giveaways", "icon": "gift",
     "desc": "Settings for giveaways. Start them from the \"Giveaways\" menu or with /giveaway start.",
     "groups": [{"title": "Announcement", "fields": [
         {"path": "giveaways.ping_role", "label": "Role mentioned for each giveaway (@giveaway)", "type": "role",
          "help": "Members who want to be warned take this role (for example with a role panel)."},
         {"path": "giveaways.ping_on_start", "label": "Mention this role when a giveaway starts", "type": "bool"},
         {"path": "giveaways.silent", "label": "Send the giveaway messages in silent mode (@silent)", "type": "bool",
          "help": "Does not apply to the role mention, which is the whole point of the role."}]}]},

    {"group": "community", "id": "socials", "title": "Social networks", "icon": "bell",
     "desc": "YouTube, Twitch and TikTok announcements. Channels are managed in the \"Followed channels\" menu.",
     "groups": [{"title": "Settings", "fields": [
         {"path": "socials.enabled", "label": "Enable notifications", "type": "bool"},
         {"path": "socials.interval", "label": "Check frequency (minutes)", "type": "int", "min": 3, "max": 120}]}]},

    {"group": "community", "id": "site", "title": "Website", "icon": "bell",
     "desc": "What the Os'Studio website shows automatically: news, team and applications.",
     "groups": [{"title": "Website connection", "fields": [
         {"path": "site.enabled", "label": "Enable the website connection", "type": "bool"},
         {"path": "site.use_devlogs", "label": "Show published devlogs as news", "type": "bool"},
         {"path": "site.news_channel", "label": "Announcement channel shown as news", "type": "channel",
          "help": "Optional. The latest messages of this channel appear on the site, next to the devlogs."},
         {"path": "site.news_limit", "label": "Number of news shown", "type": "int", "min": 1, "max": 12},
         {"path": "site.team_roles", "label": "Roles shown in the Team section", "type": "roles",
          "help": "Members with one of these roles appear on the site, grouped by role (highest role first). Applications use the Applications menu."}]}]},

    {"group": "team", "id": "dashboard", "title": "Dashboard access", "icon": "shield",
     "desc": "Who can open this dashboard and what they can see: founders, staff and members.",
     "groups": [{"title": "Access levels", "fields": [
         {"path": "dashboard.staff_roles", "label": "Staff roles", "type": "roles",
          "help": "Members with one of these roles can open the dashboard and handle tickets, sanctions, applications, reports, appeals and invites. They never see the settings. Founders (server owner, administrators) can always see and change everything."},
         {"path": "dashboard.member_access", "label": "Let members open the dashboard", "type": "bool",
          "help": "Members only see their own profile (level, XP, rank), their tickets and applications, the leaderboard and the assistant."}]},
         {"title": "AI assistant of the dashboard", "fields": [
         {"path": "dashboard.assistant_enabled", "label": "Enable the assistant", "type": "bool",
          "help": "Needs the Gemini key already used by the AI assistant of the bot. Actions (send a message or an embed, create a draft...) are only proposed to founders and staff and always need a click on Confirm."},
         {"path": "dashboard.assistant_member_daily", "label": "Questions per day for members", "type": "int", "min": 0, "max": 200},
         {"path": "dashboard.assistant_staff_daily", "label": "Questions per day for staff and founders", "type": "int", "min": 0, "max": 1000}]},
         {"title": "Personalities", "fields": [
         {"path": "dashboard.p_assistant", "label": "Assistant (general help)", "type": "bool", "help": "Everybody can pick it with the small button of the assistant."},
         {"path": "dashboard.p_moderator", "label": "Moderator (helps the moderation)", "type": "bool", "help": "Only offered to staff and founders."},
         {"path": "dashboard.p_support", "label": "Support (frequent questions)", "type": "bool", "help": "Answers from the frequent questions written below."},
         {"path": "dashboard.faq", "label": "Frequent questions", "type": "textarea",
          "help": "One per line, written as: question | answer. The Support personality answers from this list and says when it does not know."}]},
         {"title": "Features of the assistant", "fields": [
         {"path": "dashboard.f_memory", "label": "Conversation memory", "type": "bool", "help": "Keeps the context of the last messages of the conversation."},
         {"path": "dashboard.f_summary", "label": "Summaries", "type": "bool", "help": "Summarize a text or a discussion pasted in the chat, and the open tickets (staff)."},
         {"path": "dashboard.f_translate", "label": "Translation", "type": "bool", "help": "Translate a message into another language."},
         {"path": "dashboard.f_content", "label": "Content generation", "type": "bool", "help": "Write announcements and create devlog drafts (founders)."},
         {"path": "dashboard.f_embeds", "label": "Embed generation", "type": "bool", "help": "Create an announcement embed from a simple request and send it after a confirmation (founders)."},
         {"path": "dashboard.f_moderation", "label": "Moderation helper", "type": "bool", "help": "Analyze suspicious messages and suggest what to do (staff). Can remove a warning after a confirmation."},
         {"path": "dashboard.f_faq", "label": "Smart FAQ", "type": "bool", "help": "Answer frequent questions from the list above."}]}]},

    {"group": "team", "id": "applications", "title": "Applications", "icon": "clipboard",
     "desc": "Staff, testers, content creators: private questions, then review by the team.",
     "actions": [{"id": "applications_panel", "label": "Post the panel in the chosen channel"}],
     "groups": [
         {"title": "How it works", "fields": [
             {"path": "applications.enabled", "label": "Enable", "type": "bool"},
             {"path": "applications.panel_channel", "label": "Panel channel", "type": "channel"},
             {"path": "applications.review_channel", "label": "Channel where the team reads applications", "type": "channel"},
             {"path": "applications.category", "label": "Category of application channels", "type": "category"},
             {"path": "applications.reviewer_roles", "label": "Roles that can accept / refuse", "type": "roles"},
             {"path": "applications.apply_roles", "label": "Roles allowed to apply", "type": "roles",
              "help": "Only members with at least one of these roles can start an application. Empty = everyone can apply."},
             {"path": "applications.cooldown_days", "label": "Delay before re-applying after a refusal (days)", "type": "int", "min": 0, "max": 365},
             {"path": "applications.timeout", "label": "Expiry of an unfinished application (minutes)", "type": "int", "min": 5, "max": 720},
             {"path": "applications.dm_result", "label": "Notify the applicant by direct message", "type": "bool"}]},
         {"title": "Panel", "fields": [
             {"path": "applications.panel_title", "label": "Title", "type": "text"},
             {"path": "applications.panel_text", "label": "Text", "type": "textarea"}]},
         {"title": "Positions and questions", "fields": [
             {"path": "applications.types", "label": "Positions", "type": "apptypes",
              "help": "One block per position, separated by a `---` line. 1st line: `emoji | Name | Role given if accepted | open or closed` "
                      "(role and status optional). Then one question per line."}]}]},

    {"group": "server", "id": "maintenance", "title": "Maintenance", "icon": "alert",
     "desc": "Announce a planned stop, lock some channels and show a maintenance status. Start it with /maintenance or from the Maintenance page.",
     "groups": [{"title": "What happens during a maintenance", "fields": [
         {"path": "maintenance.announce_channels", "label": "Channels where the announcements are posted", "type": "channels"},
         {"path": "maintenance.ping_role", "label": "Role to notify when it starts (optional)", "type": "role"},
         {"path": "maintenance.lock", "label": "Lock the channels below during the maintenance", "type": "bool"},
         {"path": "maintenance.lock_channels", "label": "Channels to lock", "type": "channels",
          "help": "E.g. the AI channel and the counting channel. Members can't write there until the maintenance ends. I need Manage Channels / Manage Permissions."},
         {"path": "maintenance.pause_invites", "label": "Pause the server invites during the maintenance (anti-raid)", "type": "bool",
          "help": "Nobody can join with an invite link until the maintenance ends. Members already in the server are not affected. I need Manage Server."},
         {"path": "maintenance.set_status", "label": "Show \"Maintenance\" as the bot status", "type": "bool"},
         {"path": "maintenance.start_message", "label": "Start message", "type": "textarea", "help": "{reason} = why, {until} = when it ends."},
         {"path": "maintenance.end_message", "label": "End message", "type": "textarea"}]}]},

    {"group": "server", "id": "resilience", "title": "Downtime recovery", "icon": "shield",
     "desc": "After a stop (host maintenance, crash, restart), the bot catches up what it missed and tells the team how long it was away.",
     "groups": [{"title": "After a downtime", "fields": [
         {"path": "resilience.enabled", "label": "Turn recovery on", "type": "bool"},
         {"path": "resilience.min_gap", "label": "Only if the bot was away for more than (seconds)", "type": "int", "min": 30, "max": 86400},
         {"path": "resilience.counting", "label": "Catch up the counting game", "type": "bool",
          "help": "Numbers typed while the bot was away are replayed: the count keeps going and nobody is punished."},
         {"path": "resilience.welcome", "label": "Welcome and give roles to members who joined meanwhile", "type": "bool"},
         {"path": "resilience.report", "label": "Write a \"Back online\" report in the logs", "type": "bool"}]}]},

    {"group": "team", "id": "invites", "title": "Invites", "icon": "userplus",
     "desc": "Who invited whom, recruiter leaderboard, fake account detection. Requires the \"Manage Server\" permission.",
     "groups": [{"title": "Settings", "fields": [
         {"path": "invites.enabled", "label": "Enable tracking", "type": "bool"},
         {"path": "invites.log", "label": "Write to the logs on every join", "type": "bool"},
         {"path": "invites.fake_days", "label": "\"New\" account (days)", "type": "int", "min": 1, "max": 90,
          "help": "Invitees whose account is younger do not count in the leaderboard."},
         {"path": "invites.leaderboard_size", "label": "Discord leaderboard size", "type": "int", "min": 3, "max": 25}]}]},
]
BY_ID = {s["id"]: s for s in SECTIONS}
GROUPS = [("server", "Server"), ("community", "Community & games"), ("team", "Team")]


# ---------------------------------------------------------------- custom formats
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
    return "\n---\n".join(f"{t.get('emoji', '')} | {t['label']}{' | human' if t.get('auto') is False else ''}\n" + "\n".join(t["questions"]) for t in types)


def text_to_types(text: str) -> list[dict]:
    out, seen = [], set()
    for block in text.replace("\r", "").split("\n---"):
        lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
        if not lines or "|" not in lines[0]:
            continue
        head = [x.strip() for x in lines[0].split("|")]
        emoji, label = head[0], head[1] if len(head) > 1 else ""
        human = any(x.lower() in ("human", "humain", "no-auto") for x in head[2:])
        key = slug(label)[:40]
        if not label or key in seen or len(lines) < 2:
            continue
        seen.add(key)
        t = {"key": key, "label": label[:100], "emoji": emoji or None, "questions": [q[:400] for q in lines[1:11]]}
        if human:
            t["auto"] = False
        out.append(t)
    return out[:25]


# ---------------------------------------------------------------- applications
def apptypes_to_text(types: list[dict], guild=None) -> str:
    out = []
    for t in types:
        role = guild.get_role(t["role_id"]) if guild and t.get("role_id") else None
        head = f"{t.get('emoji') or ''} | {t['label']} | {role.name if role else ''} | {'open' if t.get('open', True) else 'closed'}"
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
        status = parts[3].lower() if len(parts) > 3 else "open"
        key = slug(label)[:40]
        if not label or key in seen or len(lines) < 2:
            continue
        seen.add(key)
        role_id = None
        if role_txt:
            role_id = int(role_txt) if role_txt.isdigit() else by_name.get(role_txt.lower().lstrip("@"))
        out.append({"key": key, "label": label[:100], "emoji": emoji or None, "role_id": role_id,
                    "open": not status.startswith(("ferm", "close", "no")), "questions": [q[:400] for q in lines[1:11]]})
    return out[:25]


# ---------------------------------------------------------------- level rewards
REWARD_ROWS = 10
