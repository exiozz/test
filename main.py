"""Point d'entrée : `python main.py`"""
import logging
import sys

from bot import config
from bot.bot import OsBot


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    if not config.TOKEN:
        print("DISCORD_TOKEN est vide. Remplis le fichier .env (voir .env.example).")
        sys.exit(1)
    OsBot().run(config.TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
