"""Éditeur : envoie une épingle à Make.com (qui la publie sur Pinterest)."""
import requests

from src import config


def publish(payload):
    """Envoie l'épingle au webhook Make. Renvoie (succès, message)."""
    if not config.MAKE_WEBHOOK_URL:
        return False, "MAKE_WEBHOOK_URL manquant"
    try:
        r = requests.post(config.MAKE_WEBHOOK_URL, json=payload, timeout=30)
    except requests.RequestException as exc:
        return False, f"erreur réseau : {exc}"
    if r.status_code // 100 == 2:
        return True, "envoyé à Make"
    return False, f"Make a répondu {r.status_code}"
