"""Analyste de marché : filtre et note chaque produit (règles claires, sans invention)."""
import hashlib
import random
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from src import config

# Liens raccourcis interdits sur Pinterest (cloaking) : on exige le lien complet.
SHORTENER_HOSTS = {
    "bit.ly", "tinyurl.com", "fas.st", "lite.al", "t.co", "cutt.ly",
    "rebrand.ly", "is.gd", "goo.gl", "ow.ly", "s.click.aliexpress.com",
}

# Produits qu'on ne promeut jamais (sécurité / règles des plateformes).
BLOCKED = {
    "adult", "sex", "sexy", "vibrator", "dildo", "nsfw", "erotic", "bong",
    "gun", "pistol", "rifle", "airsoft", "dagger", "switchblade", "taser",
    "vape", "vaping", "cigarette", "tobacco", "cbd", "viagra", "steroid",
    "supplement", "slimming", "medicine", "drug", "replica", "counterfeit",
    "arme", "couteau", "tabac", "médicament",
}

# Produits saisonniers : on vise un contenu qui reste utile toute l'année.
SEASONAL = {
    "christmas", "xmas", "noel", "noël", "santa", "halloween", "pumpkin", "easter",
    "pâques", "valentine", "valentin", "thanksgiving", "citrouille",
}

# Hors créneau (jouets, loisirs créatifs, auto, animaux, téléphonie...).
OFF_NICHE = {
    "bead", "beads", "toy", "toys", "puzzle", "doll", "plush", "keychain",
    "phone", "car", "pet", "dog", "cat", "jouet", "voiture", "chien", "chat",
    "band", "rock", "festival", "music", "musical", "bar", "pub", "cafe", "café",
    "flag", "flags", "poster", "anime", "gaming", "game", "football", "soccer",
    "sport", "sports", "tattoo", "metal", "logo", "banner",
    "ford", "toyota", "honda", "bmw", "audi", "volkswagen", "benz", "mercedes",
    "vehicle", "auto", "automotive", "rearview", "truck", "motorcycle", "bike",
    "bicycle", "scooter", "welcome",
}

# Créneau : maison et décoration (mots entiers, anglais + français).
NICHE = {
    "home", "house", "decor", "décor", "deco", "déco", "decoration", "décoration",
    "lamp", "lampe", "light", "lights", "lighting", "led", "lumière", "candle",
    "bougie", "vase", "cushion", "coussin", "pillow", "blanket", "couverture",
    "curtain", "rideau", "rug", "carpet", "tapis", "shelf", "étagère", "storage",
    "rangement", "organizer", "organiser", "kitchen", "cuisine", "bathroom",
    "garden", "jardin", "plant", "plante", "wall", "mural", "mirror", "miroir",
    "frame", "cadre", "table", "chair", "chaise", "sofa", "canapé", "towel",
    "serviette", "diffuser", "diffuseur", "clock", "horloge", "basket", "panier",
    "furniture", "meuble", "bedroom", "chambre", "living", "salon", "sticker",
    "wallpaper", "papier", "tableware", "vaisselle", "mug", "tray", "plateau",
}


def to_float(text):
    """'1 234,56' ou '12.90 EUR' -> float (ou None)."""
    if not text:
        return None
    s = re.sub(r"[^\d,.\-]", "", str(text))
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def item_id(item):
    key = (item.get("name", "") + "|" + item.get("picture", "")).encode("utf-8")
    return hashlib.sha1(key).hexdigest()[:12]


def discount_pct(price, old_price):
    if price and old_price and old_price > price > 0:
        return round((old_price - price) / old_price * 100, 1)
    return 0.0


def is_shortened(url):
    host = urlparse(url).netloc.lower().split(":")[0]
    return host in SHORTENER_HOSTS


def with_subid(url, subid):
    """Ajoute (ou remplace) le SubID du lien Admitad, pour suivre chaque épingle."""
    parts = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() != "subid"]
    query.append(("subid", subid))
    return urlunparse(parts._replace(query=urlencode(query)))


def _tokens(text):
    words = re.findall(r"[a-zà-ÿ]+", text.lower())
    out = set(words)
    out.update(w[:-1] for w in words if w.endswith("s") and len(w) > 3)
    return out


def evaluate(item):
    """Renvoie un produit enrichi avec son score, ou None s'il est écarté."""
    name = item.get("name", "")
    url = item.get("url", "")
    picture = item.get("picture", "")
    if len(name) < 12 or not picture.startswith("http") or not url.startswith("http"):
        return None
    if is_shortened(url):
        return None

    price = to_float(item.get("price"))
    old = to_float(item.get("oldprice"))
    if price is None or not (config.MIN_PRICE <= price <= config.MAX_PRICE):
        return None

    tokens = _tokens(name)
    if tokens & BLOCKED or tokens & SEASONAL or tokens & OFF_NICHE:
        return None
    hits = len(tokens & NICHE)
    if config.NICHE_REQUIRED and hits == 0:
        return None

    disc = discount_pct(price, old)
    description = item.get("description", "")
    score = min(disc, 70) * 0.6          # remise réelle (calculée, jamais inventée)
    score += min(hits, 3) * 8            # pertinence du créneau
    score += 10 if 8 <= price <= 60 else 0
    score += 5 if len(description) >= 60 else 0
    score += 3 if 25 <= len(name) <= 140 else 0
    score += random.random() * 2         # un peu de variété

    return {
        "id": item_id(item),
        "name": name,
        "url": url,
        "picture": picture,
        "price": price,
        "oldprice": old if old and old > price else None,
        "currency": item.get("currency") or "EUR",
        "discount": disc,
        "description": description[:600],
        "vendor": item.get("vendor", ""),
        "category": item.get("category", ""),
        "score": round(score, 2),
    }
