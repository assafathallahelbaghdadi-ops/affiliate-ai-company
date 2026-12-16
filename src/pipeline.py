"""Directeur général : orchestre le cycle quotidien.

    python -m src.pipeline run        # cycle complet (par défaut)
    python -m src.pipeline refresh    # relit seulement le flux produits

Cycle : (1) relire le flux si nécessaire -> (2) choisir les meilleurs produits non
publiés -> (3) rédiger -> (4) envoyer à Make/Pinterest -> (5) rapport Telegram.
"""
import heapq
import itertools
import json
import sys
import time
from datetime import datetime, timezone

from src import Telegram_report, config, content, feed, publisher, scoring

CANDIDATES_FILE = config.DATA_DIR / "candidates.json"
POSTED_FILE = config.DATA_DIR / "posted.json"
LAST_RUN_FILE = config.DATA_DIR / "last_run.json"
REJECTED_FILE = config.DATA_DIR / "rejected.json"
MIN_PARTIAL = 50  # nombre minimal de candidats pour accepter une lecture interrompue


def _load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _save(path, data):
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _now():
    return datetime.now(timezone.utc)


# --- 1) Flux produits -> meilleurs candidats ------------------------------
MIN_PARTIAL_ROWS = 5000  # en dessous : une lecture interrompue est une vraie erreur


def refresh_candidates():
    """Lit le flux en continu et garde les N meilleurs produits.

    Si la connexion est coupée en cours de route (cela arrive avec un gros flux),
    on garde ce qui a déjà été lu à condition d'avoir assez de lignes.
    """
    heap, seen, counter = [], set(), itertools.count()
    total = 0
    warning = ""
    started = time.monotonic()
    try:
        for raw in feed.iter_products(config.FEED_URL):
            total += 1
            if total % 200_000 == 0:
                print(f"[refresh] {total} lignes lues, {len(heap)} candidats, "
                      f"{int(time.monotonic() - started)} s", flush=True)
            if time.monotonic() - started > config.MAX_READ_SECONDS:
                print(f"[refresh] limite de {config.MAX_READ_SECONDS} s atteinte : "
                      "on garde les meilleurs produits déjà vus.", flush=True)
                break
            item = scoring.evaluate(raw)
            if not item or item["id"] in seen:
                continue
            seen.add(item["id"])
            entry = (item["score"], next(counter), item)
            if len(heap) < config.CANDIDATES_TARGET:
                heapq.heappush(heap, entry)
            elif entry[0] > heap[0][0]:
                heapq.heapreplace(heap, entry)
    except Exception as exc:
        if total < MIN_PARTIAL_ROWS or not heap:
            raise
        warning = f"قراءة جزئية للملف ({total} سطراً) بسبب انقطاع الاتصال : {type(exc).__name__}"
        print(f"[refresh] {warning}", flush=True)
    items = [e[2] for e in sorted(heap, key=lambda e: -e[0])]
    data = {
        "generated_at": _now().isoformat(timespec="seconds"),
        "rows_read": total,
        "kept": len(items),
        "warning": warning,
        "items": items,
    }
    _save(CANDIDATES_FILE, data)
    print(f"[refresh] {total} lignes lues, {len(items)} candidats gardés.")
    return data


def _is_stale(data):
    if not data or not data.get("items"):
        return True
    try:
        age = _now() - datetime.fromisoformat(data["generated_at"])
    except (KeyError, ValueError):
        return True
    return age.days >= config.STALE_DAYS


# --- 2) Sélection ------------------------------------------------------------
def choose(candidates, posted_ids, n):
    """Meilleurs produits non publiés, en variant les catégories si possible."""
    pool = [c for c in candidates if c["id"] not in posted_ids]
    picked, used_categories = [], set()
    for item in pool:
        if len(picked) >= n:
            break
        cat = item.get("category") or item["id"]
        if cat in used_categories:
            continue
        picked.append(item)
        used_categories.add(cat)
    for item in pool:  # compléter si les catégories étaient trop peu variées
        if len(picked) >= n:
            break
        if item not in picked:
            picked.append(item)
    return picked


# --- Cycle complet --------------------------------------------------------------
def run():
    today = _now().strftime("%Y-%m-%d")
    errors = []

    data = _load(CANDIDATES_FILE, None)
    refreshed_now = False
    if config.FORCE_REFRESH or _is_stale(data):
        try:
            data = refresh_candidates()
            refreshed_now = True
            if data.get("partial"):
                errors.append("قراءة الملف انقطعت قبل نهايتها؛ استُخدم ما قُرئ حتى الآن.")
        except Exception as exc:  # flux illisible : on continue avec l'ancien fichier
            errors.append(f"Lecture du flux impossible : {exc}")
            data = data or {"items": [], "generated_at": "jamais"}

    posted = _load(POSTED_FILE, [])
    rejected = _load(REJECTED_FILE, [])
    excluded = {p["id"] for p in posted} | {r["id"] for r in rejected}
    items = data.get("items", [])
    remaining = [c for c in items if c["id"] not in excluded]

    # Plus assez de candidats ? on relit le flux une fois.
    if len(remaining) < config.PINS_PER_DAY and config.FEED_URL and not refreshed_now:
        try:
            data = refresh_candidates()
            items = data["items"]
        except Exception as exc:
            errors.append(f"Relecture du flux impossible : {exc}")

    # On prend plus de candidats que nécessaire : l'IA peut écarter ceux hors créneau.
    picks = choose(items, excluded, config.PINS_PER_DAY * 4)
    if not picks:
        errors.append("Aucun produit à publier (flux vide ou tous déjà publiés).")

    results, rejected_now = [], []
    for item in picks:
        if len(results) >= config.PINS_PER_DAY:
            break
        i = len(results) + 1
        subid = f"pin-{today.replace('-', '')}-{i}-{item['id'][:6]}"
        link = scoring.with_subid(item["url"], subid)
        text = content.generate(item)
        if text.get("relevant") is False:  # jugé hors créneau « maison » par l'IA
            rejected_now.append({"id": item["id"], "title": item["name"][:80], "date": today})
            continue
        payload = {
            "title": text["title"],
            "description": text["description"],
            "alt_text": text["alt_text"],
            "link": link,
            "image_url": item["picture"],
            "subid": subid,
            "price": item["price"],
        }
        if config.DRY_RUN:
            ok, info = True, "simulation (rien n'a été envoyé)"
        elif config.REQUIRE_AI and text["source"] != "gemini":
            ok, info = False, "non publié : texte français IA indisponible (clé Gemini requise)"
        else:
            ok, info = publisher.publish(payload)
        results.append({"id": item["id"], "ok": ok, "info": info, "title": text["title"],
                        "subid": subid, "text_source": text["source"], "ai_error": text["ai_error"],
                        "payload": payload})
        if ok and not config.DRY_RUN:
            posted.append({"id": item["id"], "date": today, "subid": subid, "title": text["title"]})
        if not ok:
            errors.append(f"{text['title'][:40]} : {info}")
        if not config.DRY_RUN and len(results) < config.PINS_PER_DAY:
            time.sleep(config.PAUSE_SECONDS)

    if not config.DRY_RUN:
        _save(POSTED_FILE, posted)
    if rejected_now:
        _save(REJECTED_FILE, rejected + rejected_now)
    _save(LAST_RUN_FILE, {"date": today, "dry_run": config.DRY_RUN, "pins": results,
                          "rejected": rejected_now, "errors": errors})

    stats = {
        "date": today,
        "dry_run": config.DRY_RUN,
        "available": len([c for c in items if c["id"] not in excluded]) - len(rejected_now),
        "refreshed": str(data.get("generated_at", "?"))[:10],
        "pins": results,
        "rejected": len(rejected_now),
        "ok": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
        "errors": errors,
    }
    Telegram_report.send(Telegram_report.build_report(stats))
    print(f"[run] terminé : {stats['ok']} ok, {stats['failed']} échec(s), "
          f"{stats['rejected']} écarté(s) par l'IA, dry_run={config.DRY_RUN}")
    if (not results) or (stats["ok"] == 0 and not config.DRY_RUN):
        return 1
    return 0


def main(argv):
    command = argv[1] if len(argv) > 1 else "run"
    if command == "refresh":
        refresh_candidates()
        return 0
    if command == "run":
        return run()
    print("Commandes : run | refresh")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
