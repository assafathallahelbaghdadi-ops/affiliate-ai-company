"""Configuration centrale.

Tout vient des variables d'environnement (Secrets / Variables GitHub),
jamais du code : aucune clé ni aucun lien privé ne doit apparaître ici.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _get(name, default=""):
    return (os.getenv(name) or default).strip()


def _bool(name, default):
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _int(name, default):
    try:
        return int(_get(name, str(default)))
    except ValueError:
        return default


def _float(name, default):
    try:
        return float(_get(name, str(default)).replace(",", "."))
    except ValueError:
        return default


# --- Secrets -----------------------------------------------------------
FEED_URL = _get("FEED_URL")                    # lien du flux Admitad (CSV)
MAKE_WEBHOOK_URL = _get("MAKE_WEBHOOK_URL")    # webhook Make -> Pinterest
GEMINI_API_KEY = _get("GEMINI_API_KEY")        # facultatif (sinon textes modèles)
TELEGRAM_BOT_TOKEN = _get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = _get("TELEGRAM_CHAT_ID")

# --- Réglages ----------------------------------------------------------
GEMINI_MODEL = _get("GEMINI_MODEL", "gemini-flash-latest")  # alias officiel qui suit le dernier modèle Flash
DRY_RUN = _bool("DRY_RUN", True)               # par sécurité : simulation par défaut
PINS_PER_DAY = _int("PINS_PER_DAY", 2)         # volume modéré (anti-spam)
CANDIDATES_TARGET = _int("CANDIDATES_TARGET", 400)
STALE_DAYS = _int("STALE_DAYS", 7)             # on relit le flux 1 fois / semaine
MIN_PRICE = _float("MIN_PRICE", 4.0)
MAX_PRICE = _float("MAX_PRICE", 150.0)
NICHE_REQUIRED = _bool("NICHE_REQUIRED", True)  # garder seulement maison / déco
PAUSE_SECONDS = _int("PAUSE_SECONDS", 5)       # pause entre deux publications
FORCE_REFRESH = _bool("FORCE_REFRESH", False)
REQUIRE_AI = _bool("REQUIRE_AI", True)           # en mode réel : ne rien publier sans texte français généré par l'IA
MAX_READ_SECONDS = _int("MAX_READ_SECONDS", 600)  # plafond de lecture du flux (le reste est ignoré)
