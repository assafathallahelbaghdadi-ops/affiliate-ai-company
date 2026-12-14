"""Lecture du flux produits Admitad (CSV) en flux continu (streaming).

Le fichier peut être énorme : on ne le charge jamais en mémoire, on le lit
ligne par ligne et on garde seulement ce dont on a besoin.
"""
import csv
import itertools

import requests

csv.field_size_limit(10_000_000)


class FeedError(Exception):
    pass


ALIASES = {
    "name": ["name", "title"],
    "picture": ["picture", "image", "image_link", "image_url"],
    "price": ["price"],
    "oldprice": ["oldprice", "old_price", "price_old"],
    "url": ["url", "link"],
    "description": ["description"],
    "vendor": ["vendor"],
    "category": ["categoryid", "category_id", "category"],
    "currency": ["currencyid", "currency_id", "currency"],
}
REQUIRED = ("name", "picture", "price", "url")


def _raw_lines(source):
    """Renvoie les lignes du flux (URL http(s) ou chemin de fichier local)."""
    if source.startswith(("http://", "https://")):
        headers = {"User-Agent": "affiliate-agents/1.0"}
        with requests.get(source, stream=True, timeout=(20, 180), headers=headers) as r:
            r.raise_for_status()
            for chunk in r.iter_lines():
                yield chunk.decode("utf-8", errors="replace") + "\n"
    else:
        with open(source, encoding="utf-8-sig", newline="") as f:
            for line in f:
                yield line.rstrip("\r\n") + "\n"


def _detect_delimiter(header_line):
    counts = {d: header_line.count(d) for d in (";", ",", "\t", "|")}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def _map_columns(header):
    lowered = [h.strip().lower().lstrip("\ufeff") for h in header]
    mapping = {}
    for key, names in ALIASES.items():
        for name in names:
            if name in lowered:
                mapping[key] = lowered.index(name)
                break
    return mapping


def iter_products(source):
    """Génère des dictionnaires {name, picture, price, url, ...}."""
    if not source:
        raise FeedError("FEED_URL est vide : ajoutez le lien du flux dans les Secrets.")
    lines = _raw_lines(source)
    first = next(lines, None)
    if first is None:
        raise FeedError("Le flux est vide.")
    first = first.lstrip("\ufeff")
    if first.lstrip().startswith("<"):
        raise FeedError(
            "Le flux semble être du XML ou une page web. Utilisez un modèle "
            "d'export Admitad au format CSV (et vérifiez que le lien est correct)."
        )
    delimiter = _detect_delimiter(first)
    reader = csv.reader(itertools.chain([first], lines), delimiter=delimiter)
    header = next(reader)
    idx = _map_columns(header)
    missing = [k for k in REQUIRED if k not in idx]
    if missing:
        raise FeedError(
            f"Colonnes manquantes dans le flux : {missing}. "
            f"Colonnes trouvées : {header}"
        )
    for row in reader:
        if not row:
            continue
        yield {k: (row[i].strip() if i < len(row) else "") for k, i in idx.items()}
