# 🌙 Os'Gestion

All-in-one Discord bot for Os'Studio — Python (`discord.py` 2.x), MySQL/MariaDB, and a **web panel** to configure everything from the browser. The bot is **English only**; the web panel has a **FR / EN** switch (top right).

| | |
|---|---|
| 🔨 **Moderation** | `/warn` `/warns` `/unwarn` `/timeout` `/untimeout` `/kick` `/ban` (temporary bans supported) `/unban` `/purge` `/slowmode` `/lock` `/unlock` `/userinfo` — history in the database, automatic sanctions based on the number of warns |
| 🛡️ **Security** | anti-spam, anti-invites, anti-links, banned words, mass mentions, **anti-raid** (+ `/raidmode`), minimum account age, **anti-nuke**, **verification** with anti-robot code (`/verification`) |
| 🎫 **Two-phase tickets** | the member picks a type → a private **pre-ticket** asks the questions **one by one** and **wipes everything** after each answer → the final ticket is created with all answers already filled in. Claim, close, **HTML transcript** (archive channel, DM, panel) |
| 🔊 **Join to create** | one temporary voice channel per member with a full control panel: lock, hide, rename, limit, **channel status**, **blacklist / allowed list**, kick, transfer, audio quality, region, reset. Member preferences (name, limit, blacklist…) are **remembered** and re-applied to their next channel (`/voice-panel` shows the panel again) |
| 👋 **Welcome** | modern message with **Discord V2 components** (card, avatar, banner), auto roles, DM, leave announcements |
| 🎭 **Roles** | panels with **buttons**, **dropdown menu** or **reactions** (dangerous roles are refused) |
| 🎉 **Giveaways** | `/giveaway start/end/reroll/list`, **description**, required role, automatic draw |
| 📊 **Statistics** | counter channels (members, humans, bots, boosts, channels, tickets) + `/serverinfo` |
| 📖 **Rules** | written in the panel, posted as a V2 card (`/rules`), with an "I accept" button that gives a role |
| 📜 **Logs** | messages, joins/leaves, voice, roles, channels, sanctions |
| 🎮 **Roblox games** | **live** board with **one card per game** (players, likes, visits, favorites, player record) updated automatically, `/games`, "players in game" counter for the stats, **alert + automatic devlog draft** when a game is updated |
| 📝 **Devlogs** | editor in the panel with a **live Discord preview**: ✨ New / ⚡ Improvements / 🐛 Fixes / ⚖️ Balance / 🗑️ Removals sections, team note, image, mention, **drafts, scheduling (Paris time)**, publishing, editing the already published message; `/devlog` to publish from Discord; write as many as you want by hand (*Write a devlog*, one button per game) |
| 📣 **Scheduled announcements** | once, every day or every week (panel or `/announce`) |
| 🏆 **Levels & XP** | XP per message **and in voice**, bonus for boosters/VIP, role rewards per milestone, `/rank` `/leaderboard`, leaderboard in the panel |
| ⭐ **Starboard** | messages that get enough ⭐ are highlighted |
| 🔔 **Social networks** | announces **YouTube** videos, **Twitch** lives and **TikTok** (via RSS feeds) — `/notify add` or the panel |
| 📋 **Applications** | staff / tester / content creator (positions and questions are editable): private questions, review card with **Accept / Refuse**, role given automatically, answer by DM |
| ⚖️ **Sanction appeals** | "Appeal" button in the punishment DM → form → card for the team; accepting **automatically lifts** the sanction |
| 📥 **Invites** | who invited whom, `/invites`, `/invites-top`, new-account detection |
| 📊 **Staff stats** | sanctions, tickets claimed/closed, applications and appeals handled (`/staff-stats` + panel) |
| 🎣 **Anti-scam** | fake giveaways (MrBeast, Nitro, Robux…), fake websites (`discorcl.com`…) and **learned scam images** (image fingerprint) |
| 🎭 **Bot profile** | status (online / idle / do not disturb / invisible) and activity (Playing, Watching, Listening, Competing, Streaming, Custom) with **rotating texts** and variables `{servers}` `{members}` `{players}`; turn the activity on/off — bot owners only, in the panel (*Bot profile*) or with `/presence` |
| 🆘 **Support & reports** | when someone writes to the bot **in private**, it answers with a help card (explanations of your server, *Report a member*, *Open a ticket* and *Rules* buttons, your own links). Reports (button, `/report` or right click → Apps → *Report member*) arrive in a **staff channel**, by **DM** (owner + people you choose) and in the panel (*Reports*), with *handled / dismissed* buttons and an optional notice to the reporter |
| 🤖 **AI assistant (Gemini)** | answers in the channels you pick (and when mentioned, or with `/ask`); personality, style, answer length, **memory**, cooldown, **daily limit per member and per server**, allowed / blocked roles, no limits for the team. Needs `GEMINI_API_KEY` in `.env` (free key: aistudio.google.com/apikey). `/ai-status` for the team |
| 🔢 **Counting game** | members count 1, 2, 3… in a channel; a mistake (wrong number, or twice in a row) sends the count back to **0**, the bot posts a message and **pins the message of the best score** (the old pin is removed). `/counting status|reset|set`; panel: channel, rules, messages |
| 📌 **Sticky messages** | a message the bot keeps at the bottom of a channel: after someone writes, it waits a few seconds then posts it again (deleting the old copy, or keeping the old ones). Card or plain text. `/sticky set|remove|list`; panel page *Sticky messages* |
| 🔥 **Daily streak** | one message a day in the chosen channel keeps the streak and gives **XP** (more every day); reaction + milestone messages; `/streak`; **`/leaderboard`** shows the best XP **and** the best streaks (also in the panel, *XP leaderboard*) |
| 🖼️ **Role icons** | 31 ready-made round icons (`bot/assets/role_icons`, editable with `tools/make_role_icons.py`); `/role-icons check` then `/role-icons apply` puts them on the matching roles (Founder, Administrator, Moderator, VIP, Verified, Community Manager, Beta Tester, Designer, Builder, Scripter…; a few aliases like Tester or Co-Founder also work). Needs server Boost level 2; other roles are left untouched |
| 🌐 **Web panel** | FR / EN switch, Discord login, settings of every module, devlogs, announcements, sanctions, tickets + transcripts, applications, appeals, leaderboards, role panels, giveaways |

Type `/help` on Discord for the full command list.

---

## 1. Create the Discord application

1. <https://discord.com/developers/applications> → **New Application** (name: *Os'Gestion*, avatar: the logo in `assets/logo.png`).
2. **Bot** tab → **Reset Token** (copy it) then enable the 2 privileged intents:
   **Server Members Intent** and **Message Content Intent**.
3. **OAuth2** tab → copy the **Client ID** and the **Client Secret**, then in **Redirects** add:
   `PANEL_URL/callback` (e.g. `http://141.11.237.74:30027/callback` or `https://your-subdomain.example/callback`).
4. Invite the bot with the "Invite the bot" button of the panel (or `OAuth2 → URL Generator`, scopes `bot` + `applications.commands`).
5. **In your server**: put the bot's role **at the very top** of the role list (otherwise it cannot punish or give roles).

## 2. Hosting

1. **Files**: upload the content of this repository to the root of the server.
2. **Database**: create a database, note the host, port, user and password.
   `DATABASE_URL=mysql://USER:PASSWORD@HOST:3306/DATABASE` (if the password contains `@ : / #`, encode them: `@`→`%40`, `:`→`%3A`, `/`→`%2F`, `#`→`%23`). Tables are created automatically.
3. **Network**: the allocated port (e.g. `30027`) is the one of the web panel. Put it in `PANEL_URL`: `http://141.11.237.74:30027`.
4. **Configuration**: copy `.env.example` to `.env` and fill it in (`DISCORD_TOKEN`, `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `OWNER_IDS`, `DATABASE_URL`, `PANEL_URL`, `SESSION_SECRET` = a long random phrase).
5. **Startup**: file `main.py`, requirements file `requirements.txt`. Otherwise: `pip install -r requirements.txt` then `python main.py`.

Useful variable while testing: `DEV_GUILD_ID=YOUR_SERVER_ID` → commands appear instantly.

## 3. First steps

1. Open the panel (`/panel` on Discord or your `PANEL_URL`) → Discord login → pick your server.
2. **Logs**: pick a channel. **Security**: check the default values.
3. **Tickets**: categories, team roles, transcripts channel, questions → *Save* → **Post the panel**.
4. **Welcome**: channel + text → *Send a preview*.
5. Voice: `/voice-setup`. Statistics: `/stats-setup`. Verification: `/verification`.

### Customize tickets

In *Tickets → Ticket types and questions*, one block per type separated by `---`:

```
🚨 | Report
What is the **ID or username** of the person concerned?
**What happened?**
---
🤝 | Partnership
What is the name of your project?
```

Attachments sent during the pre-ticket are kept in memory and re-sent in the final ticket.

## Quick guide

- **Permission**: for invite tracking, the bot needs the **Manage Server** permission.
- **Roblox games**: panel → *Roblox games* → paste the link of each game → pick a channel → *Post / refresh the board* (one message per game).
- **Devlogs**: panel → *Devlogs* → *Write a devlog* (blank, or one button per Roblox game). Automatic drafts only appear when a *new* Roblox update is detected. Pick the default channel in *Devlog settings*.
- **Applications**: *Applications* → pick the panel channel + the review channel → *Post the panel*. Position format: `🛡️ | Staff | RoleName | open` then one question per line.
- **Appeals**: *Moderation → Sanction appeals* → enable and pick the channel where the team sees appeals.
- **Twitch**: create an application on <https://dev.twitch.tv/console> and put `TWITCH_CLIENT_ID` / `TWITCH_CLIENT_SECRET` in the `.env`.
- **TikTok**: TikTok has no public API. The bot reads an **RSSHub** feed (`RSSHUB_URL`, `https://rsshub.app` by default, sometimes rate-limited). You can also paste any RSS feed URL.
- **Support & reports**: panel → *Support & reports* → write the help text, pick the **staff channel** for reports, add the user IDs that must receive reports by DM → *Save*. Use *Send me the help card in DM* to preview it. Reports are listed in *Reports* (Management menu).
- **AI assistant**: get a free key on https://aistudio.google.com/apikey, add the line `GEMINI_API_KEY=your_key` to the `.env` file, restart the bot. Panel → *AI assistant*: turn it on, pick the channels, set the limits, then *Test the AI connection*.
- **Counting game**: panel → *Counting game* → pick the channel (the bot needs *Manage Messages* there to pin) → turn it on.
- **Daily streak**: panel → *Daily streak* → pick the channel (e.g. #general) and the XP → turn it on. Needs *Levels & XP* turned on to give levels.
- **Bot profile**: add your Discord ID to `OWNER_IDS`, then panel → *Bot profile*. Discord only lets bots show a status and one activity line: the extras of a real Rich Presence (buttons, large images, timers) are not available to bots.
- **Anti-scam**: it recognizes the images **you teach it** (right click on a scam message → *Apps* → **Add to scam images**, or `/antiscam add-image`). This is **not** face recognition: it compares the image fingerprint, so a heavily cropped or edited copy may slip through; text and links are analyzed as well.

### Upgrading from the French version

Texts that were saved in the panel while the bot was still French (ticket types, rules, welcome message, application positions, level-up message, counters names…) are **automatically replaced by their English default** the first time the server's settings are loaded, as long as you had not customized them. Texts you rewrote yourself are never touched. Slash commands are re-synced on startup (`/reglement` → `/rules`, `/jeux` → `/games`, `/annonce` → `/announce`, `/notif` → `/notify`, `/vocal-setup` → `/voice-setup`…).

## Structure

```
main.py            entry point
bot/               bot.py (interaction router) · db.py · settings.py · ui.py (V2 components)
bot/cogs/          one file per module (moderation, security, tickets, voice, levels, devlog…)
panel/             app.py (aiohttp + OAuth2) · schema.py (forms) · i18n_fr.py (French translations of the panel) · templates/ · static/
assets/            logo, banner, "OS Studio Display" font
```

## Panel security

Discord login (OAuth2), access limited to members with *Manage Server* (or `OWNER_IDS`), encrypted session cookie, CSRF token on every form, transcripts served in a sandbox (CSP `sandbox`). Use HTTPS whenever possible.

## Troubleshooting

- **Commands do not appear**: wait a few minutes or set `DEV_GUILD_ID`.
- **"Missing Access / Permissions"**: the bot's role must be above the roles it manages and have *Manage Channels / Roles*, *Moderate Members*, *Ban/Kick Members*, *View Audit Log*.
- **Panel unreachable**: check that the port in the `.env` matches the allocation and that `PANEL_URL` is identical to the address used in the Discord portal.
- The console logs say exactly which module is at fault.

## Web panel design
**Floating-card theme**: light by default (soft cards, pill header, gradient KPI cards, glowing "To handle" ring) with a **dark mode**; the sun/moon button in the top bar switches and the choice is remembered in the browser. Colours are CSS variables in `panel/static/theme.css`; charts (`panel/charts.py`) follow the theme automatically.

**Notification bell** (staff and above): the bell polls `/guild/{id}/notifs.json` every 20 s and lists open tickets, pending applications, open reports and pending appeals; new items also pop up as a card (`panel/static/notif.js`).

Modern glass UI with an animated aurora background, a **welcome animation** (once per browser session; click *Skip* or press Esc to skip it, add `?intro=1` to the URL to replay it), collapsible sidebar groups with a filter box, a **command palette** (`Ctrl+K` or `/`), toast notifications, animated counters and a mobile drawer menu. Animations are disabled automatically if the system asks for reduced motion. Files: `panel/static/ui.css`, `panel/static/ui.js`.

## Dashboard: access levels and AI assistant

- **Founders** (bot owners, server owner, administrators / Manage Server) see and change everything.
- **Staff** (roles chosen in *Dashboard access*) handle tickets, sanctions, applications, reports, appeals and invites. They never see the settings.
- **Members** only get their profile (level, XP, rank), their own tickets and applications, the leaderboard and the assistant.
- **Assistant "Lune"**: three personalities (Assistant, Moderator for staff only, Support from the FAQ written in the panel) chosen with the small button. Founders turn each feature on or off in *Dashboard access*. Actions (send a message / embed, create a devlog draft, remove a warning) are only proposed to the right level and always need a click on **Confirm**. Uses the existing `GEMINI_API_KEY`.

## Automatic ticket help and `/humain`

In **Tickets → Automatic help**, write a FAQ (one `question | answer` per line; the FAQ of "Dashboard access" is used too).
When a member opens a request, the bot first invites them to describe the problem and answers from the FAQ
(with Gemini if the key is set, otherwise by keyword matching). The member can press **Solved**, or **Talk to a human**
(or type `/humain`): the bot then asks the usual questions and the team is pinged when the ticket is created, with the
automatic conversation attached as answer 1.
`/humain` inside an open ticket pings the staff roles (or the member who claimed it), once every 5 minutes.
Recruitment/application types never use automatic help (add `| human` to a type's first line to do the same for any type).

## Translation, advanced statistics and monitoring

- **Translation** (panel → Translation): react with 🇫🇷 or 🇬🇧 (🇺🇸 too) under a message and the bot replies with the translation
  (Gemini, same key as the AI assistant). Cooldown, daily limit and auto-delete are configurable.
- **Server activity** (dashboard, staff and founders; `/serverstats` in Discord): messages per day, active members, voice hours,
  most active members and member growth over 7, 30 or 90 days. Counters are saved once a minute (new tables `activity_days` and
  `server_days`, created automatically). Days follow Paris time.
- **Monitoring** (dashboard, founders only): CPU, memory, Discord latency, database time and bot delay, measured every minute
  and kept for 3 days (table `monitor_samples`). No extra package needed.

## Ticket channel name when taken

In **Tickets → How it works**: "Rename the channel when a staff member takes the ticket" (on by default) and "Channel name once taken"
(default `{number}-{type}-{claimer}`, e.g. `0007-bug-in-game-moddy`). Variables: `{number}` `{type}` `{claimer}` (the staff member's username).
Discord allows only 2 renames per 10 minutes per channel; if it is blocked, the bot says so and nothing else changes.


## Publish a message (`/say`, `/embed`, dashboard)
The bot can carry any message for you; **nothing is stored**.
- **`/say channel text [pings]`** sends a plain message (use `\n` for a new line).
- **`/embed channel [text] [thumbnail] [pings]`** opens a form (title, text, colour, big image, footer) and posts an announcement box.
- **Dashboard → Content → Publish a message** (founders only): full editor with a live Discord-style preview (title link, author, footer, big image, thumbnail, up to 5 fields, timestamp).
Both commands need *Manage Messages*, and you must be able to write in the target channel yourself. The bot needs *View Channel*, *Send Messages* and *Embed Links* there. @everyone / role pings are off unless you tick the option **and** you have the *Mention everyone* right. Images and links must start with `https://`.

## Maintenance mode, downtime recovery and Os'Guardian

- **`/maintenance start|end|status`** (Manage Server) and the dashboard page **Maintenance** (founders/admins): locks the channels chosen in
  *Settings → Maintenance* for `@everyone`, posts a notice in them, announces the start/end (in the general log channel, not in the sanctions log), and shows the bot as "Do not disturb –
  Maintenance in progress". Invites are also **paused** during the maintenance (anti-raid, option in *Settings → Maintenance*, needs Manage Server) and reopened at the end. Duration is optional (`30m`, `2h`, `1d`); the bot ends it by itself. Previous permissions are saved in the
  database (table `maintenance_state`) and restored exactly at the end. Channels that were already locked are left alone.
- **Downtime recovery** (*Settings → Downtime recovery*): the bot saves a heartbeat every 30 s (table `bot_state`). After a gap of
  more than 2 minutes it **replays the counting channel** (numbers sent while it was away are counted, wrong ones are ignored without
  punishment), welcomes / gives auto-roles to members who joined meanwhile, and posts a "Back online" report in the log channel.
- **`/health`** (public, no login): `{"status": "ok" | "maintenance" | "starting", "ready": …, "guilds": …, "latency_ms": …}`.
  Example: `http://osstudio.aclclouds.online:30027/health`.
- **Os'Guardian** (separate bot, to host on a *different* provider than the main bot, e.g. bot-hosting.net): polls `/health`, and when
  the main bot stops answering it warns the staff, locks channels like `os-ia` and `comptage` and pauses the server invites (anti-raid); it reopens them when the bot is back.
  See the README of Os'Guardian.


## Discord Activity "Lune vit" (shared pet)
A real Discord Activity (Embedded App SDK) shown in a voice channel: Lune lives there, and everyone in the call can feed her, play, cuddle or put her to bed. Her state is shared per server and lives in the bot database (tables `lune_state`, `lune_events`, `lune_carers`, created automatically). Logic: `bot/utils/lune.py`; API: `panel/lune_api.py` (`/api/lune/config|auth|state|act`, signed with `SITE_API_KEY`, only server members accepted).

The front end is static and lives in the site repo (`activity/`, relay `api/lune.js`). Setup in the Developer Portal: *Activities → Settings* enabled; *URL Mappings*: prefix `/`, target `osstudio-phi.vercel.app/activity`; OAuth2 redirect `https://127.0.0.1` as a placeholder. The bot needs `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `SITE_API_KEY`, `SITE_GUILD_ID` in `.env`. Without Discord, `/activity?demo=1` shows a preview.
Note: an unverified Activity can only be launched by the app owner / team members and only in servers under 25 members.

## Music (`/music`, panel page "Music")
Plays music in a voice channel with **yt-dlp** + **ffmpeg** (links and searches from YouTube, SoundCloud, Bandcamp, Vimeo, Twitch, Mixcloud). Code: `bot/cogs/music.py` (player, commands), `bot/utils/music.py` (queue, yt-dlp), `bot/utils/musicdb.py` (likes, playlists), `panel/music_web.py` + `panel/templates/music.html` (web page).

- **Members**: `/music play <name or link>` or the panel page *Music* (search, add, queue, volume, loop, shuffle...). Anyone in a voice channel can add music and the bot joins them if it is free. Controls (pause, skip, stop, volume, remove...) need the member to be in the **same voice channel as the bot**. The panel shows what is playing and the queue **only** to people in that channel (and to managers).
- **Likes and playlists** (stored in the database, per member): the heart button / `/music like`, `/music likes`, and playlists made in the panel (up to 10 playlists of 100 tracks, 300 likes), played with `/music playlist` or the panel.
- **Owners / managers** (`OWNER_IDS`, server owner, Administrator, Manage Server; panel level Admin+): can always control the music, and **force the bot to join or leave** a voice channel (`/music forcejoin`, `/music leave`, or the *Owner controls* card in the panel, which also shows what is missing on the host).
- **Settings** (panel → Settings → Music): on/off, max length per song, max queue, default and max volume, auto-leave when alone or idle, announcements and their channel.

- **Host needs**: packages `yt-dlp`, `PyNaCl` 1.5.x (not 1.6), `davey` 0.1.x (Discord voice encryption; **0.2 does not work yet** with discord.py 2.7.1) and `imageio-ffmpeg` (bundled ffmpeg; a system `ffmpeg` is used first if present), and the bot permissions *View Channel, Connect, Speak*. Optional: `YTDLP_COOKIES=/path/cookies.txt` in `.env` when YouTube answers "confirm you are not a bot" (often the case from data-center IPs).
- **Limits to know**: the queue lives in memory (lost on restart; likes and playlists are kept); streaming YouTube may go against its terms of service; some hosts block the UDP traffic that Discord voice needs; yt-dlp must be updated regularly (`pip install -U yt-dlp`) because YouTube changes often.
