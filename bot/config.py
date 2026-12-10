"""Configuration read from environment variables (.env)."""
import hashlib
import os

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int = 0) -> int:
    try:
        return int(os.getenv(name) or default)
    except ValueError:
        return default


def _bool(name: str, default: bool = True) -> bool:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    return v.strip().lower() in ("1", "true", "yes", "oui", "on")


def normalize_db_url(url: str) -> str:
    if not url:
        return "sqlite+aiosqlite:///data/osbot.db"
    for old, new in (
        ("mysql+pymysql://", "mysql+aiomysql://"),
        ("mysql://", "mysql+aiomysql://"),
        ("mariadb://", "mysql+aiomysql://"),
        ("sqlite://", "sqlite+aiosqlite://"),
    ):
        if url.startswith(old):
            url = new + url[len(old):]
            break
    if url.startswith("mysql+aiomysql://") and "charset=" not in url:
        url += ("&" if "?" in url else "?") + "charset=utf8mb4"
    return url


TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET", "").strip()
DATABASE_URL = normalize_db_url(os.getenv("DATABASE_URL", "").strip())
DEV_GUILD_ID = _int("DEV_GUILD_ID")
OWNER_IDS = {int(x) for x in os.getenv("OWNER_IDS", "").replace(" ", "").split(",") if x.isdigit()}

PANEL_ENABLED = _bool("PANEL_ENABLED", True)
PANEL_HOST = "0.0.0.0"
PANEL_PORT = _int("PANEL_PORT") or _int("SERVER_PORT") or 8080
PANEL_URL = (os.getenv("PANEL_URL") or f"http://localhost:{PANEL_PORT}").strip().rstrip("/")

_secret = os.getenv("SESSION_SECRET") or TOKEN or "osbot-default-secret"
SESSION_KEY = hashlib.sha256(_secret.encode()).digest()  # 32 bytes for aiohttp-session

BRAND_NAME = "Os'Studio"

# Website connection (Vercel site <-> bot). SITE_API_KEY = shared secret used to sign requests.
SITE_API_KEY = os.getenv("SITE_API_KEY", "").strip()
SITE_GUILD_ID = _int("SITE_GUILD_ID")
SITE_URL = (os.getenv("SITE_URL") or "https://osstudio-phi.vercel.app").strip().rstrip("/")

# Optional: Twitch notifications (https://dev.twitch.tv/console -> create an application)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID", "").strip()
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET", "").strip()
# Optional: RSSHub instance to follow TikTok (ex. https://rsshub.app)
RSSHUB_URL = (os.getenv("RSSHUB_URL") or "https://rsshub.app").strip().rstrip("/")
