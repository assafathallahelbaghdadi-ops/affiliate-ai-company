"""Créateur de contenu : titre et description Pinterest en français.

- Avec GEMINI_API_KEY : texte original généré à partir des SEULES données du produit.
- Sans clé (ou en cas d'erreur) : texte modèle sûr, sans aucune invention.
Dans les deux cas, l'avertissement d'affiliation est ajouté par le code (pas par l'IA).
"""
import json
import re
import time

import requests

from src import config

DISCLOSURE = "Lien affilié : je peux percevoir une commission, sans surcoût pour vous."
TITLE_MAX = 100
DESC_MAX = 500


def _cut(text, limit):
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:- ") + "…"


def _facts(item):
    lines = [f"Nom du produit : {item['name']}"]
    lines.append(f"Prix actuel : {item['price']:.2f} {item['currency']}")
    if item.get("description"):
        lines.append(f"Description du vendeur : {_cut(item['description'], 400)}")
    return "\n".join(lines)


def _prompt(item):
    return (
        "Tu rédiges une épingle Pinterest en FRANÇAIS pour une page maison et décoration.\n"
        "RÈGLES STRICTES :\n"
        "- Utilise UNIQUEMENT les informations ci-dessous. N'invente ni caractéristique, "
        "ni avis, ni note, ni promesse de qualité, ni autre remise.\n"
        "- Ne dis pas que tu as testé le produit. Ne mentionne AUCUNE remise, promotion ni ancien prix.\n"
        "- Le nom du produit peut être en anglais : traduis-le et reformule-le en bon français.\n"
        "- Ton naturel et utile, quelques mots-clés de recherche (ex. déco, maison), "
        "pas de majuscules criardes, 2 émojis maximum.\n"
        "- Réponds uniquement avec un JSON : "
        '{"relevant": true, "title": "...", "description": "...", "alt_text": "..."}\n'
        "- relevant : true UNIQUEMENT si c'est un objet pour la maison (décoration, mobilier, rangement, "
        "cuisine, jardin, linge de maison, éclairage d'intérieur). false pour tout le reste (voiture, moto, "
        "vêtements, électronique, jouets, outils, animaux, fêtes...). Si false, laisse les autres champs vides.\n"
        f"- title : {TITLE_MAX - 10} caractères maximum. description : 300 caractères maximum "
        "(sans mention d'affiliation, elle est ajoutée ailleurs). alt_text : 150 caractères maximum, "
        "décrit l'image.\n\n"
        f"INFORMATIONS :\n{_facts(item)}\n"
    )


def _gemini_model(item, model):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    body = {
        "contents": [{"parts": [{"text": _prompt(item)}]}],
        "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"},
    }
    r = requests.post(url, headers={"x-goog-api-key": config.GEMINI_API_KEY}, json=body, timeout=90)
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    data = json.loads(text)
    if data.get("relevant") is False:
        return {"relevant": False}
    for key in ("title", "description", "alt_text"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"champ manquant : {key}")
    return data


def _short_error(exc):
    """Résumé court et sans secret de l'erreur (pour le rapport)."""
    response = getattr(exc, "response", None)
    if response is not None:
        try:
            message = response.json()["error"]["message"]
        except Exception:
            message = ""
        return f"HTTP {response.status_code} {message}".strip()[:150]
    return type(exc).__name__


def _gemini(item):
    """Essaie le modèle choisi puis l'alias « latest » (les noms de modèles changent vite)."""
    models = []
    for m in (config.GEMINI_MODEL, "gemini-flash-latest"):
        if m and m not in models:
            models.append(m)
    last = None
    for model in models:
        for attempt in range(3):
            try:
                return _gemini_model(item, model)
            except Exception as exc:
                last = exc
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status in (400, 401, 403, 404):  # inutile de réessayer ce modèle
                    break
                time.sleep(4 * (attempt + 1))      # surcharge / délai dépassé : on patiente
    raise last


def _template(item):
    price = f"{item['price']:.2f} {item['currency']}".replace(".", ",")
    desc = f"Idée maison et déco : {_cut(item['name'], 160)}. Prix constaté à la publication : {price}."
    return {
        "title": _cut(item["name"], TITLE_MAX),
        "description": desc,
        "alt_text": _cut(item["name"], 150),
    }


def generate(item):
    """Renvoie {title, description, alt_text, source} prêts à publier."""
    source = "modèle"
    ai_error = "" if config.GEMINI_API_KEY else "GEMINI_API_KEY vide"
    data = None
    if config.GEMINI_API_KEY:
        try:
            data = _gemini(item)
            source = "gemini"
        except Exception as exc:  # on ne bloque jamais la publication pour ça
            ai_error = _short_error(exc)
            print(f"[content] Gemini indisponible ({ai_error}); texte modèle utilisé.")
    if data is None:
        data = _template(item)
    if data.get("relevant") is False:
        return {"relevant": False, "title": "", "description": "", "alt_text": "",
                "source": "gemini", "ai_error": ""}
    description = _cut(data["description"], DESC_MAX - len(DISCLOSURE) - 1)
    return {
        "relevant": True,
        "title": _cut(data["title"], TITLE_MAX),
        "description": f"{DISCLOSURE} {description}",
        "alt_text": _cut(data["alt_text"], 150),
        "source": source,
        "ai_error": ai_error,
    }
