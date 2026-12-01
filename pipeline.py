import csv
import json
from pathlib import Path
from scoring import score_product
from content import make_content
from telegram_report import send_report

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "products.csv"
OUTPUT = ROOT / "output"
SITE = ROOT / "site"

def load_products():
    with INPUT.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    products = []
    for row in rows:
        if not row.get("title") or not row.get("affiliate_url"):
            continue
        if "example.com/your-affiliate-link" in row.get("affiliate_url", ""):
            continue
        row["score"] = score_product(row)
        row["content"] = make_content(row)
        products.append(row)
    return sorted(products, key=lambda x: x["score"], reverse=True)

def build_site(products):
    SITE.mkdir(exist_ok=True)
    cards = []
    for p in products:
        title = p["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        category = p.get("category", "")
        url = p["affiliate_url"]
        image = p.get("image_url", "").strip()
        image_html = f'<img src="{image}" alt="{title}" loading="lazy">' if image.startswith(("https://", "http://")) else ""
        cards.append(
            f'<article class="card">{image_html}<p class="category">{category}</p>'
            f'<h2>{title}</h2><p>{p.get("price","")} {p.get("currency","")}</p>'
            f'<a rel="sponsored nofollow noopener" target="_blank" href="{url}">View product / Voir / شاهد المنتج</a></article>'
        )
    body = "\n".join(cards) or "<p>No approved products yet. Add affiliate products to data/products.csv.</p>"
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Affiliate AI Company</title><meta name="description" content="Curated product discoveries.">
<link rel="stylesheet" href="/style.css"></head><body><header><h1>Affiliate AI Company</h1>
<p>Curated product discoveries | Sélection de produits | اكتشافات مختارة</p></header>
<main><p class="disclosure">Disclosure: Some links are affiliate links. We may earn a commission at no extra cost to you.</p>
<section class="grid">{body}</section></main><footer>Prices and availability may change. Please check the retailer's page.</footer></body></html>"""
    (SITE / "index.html").write_text(html, encoding="utf-8")

def main():
    OUTPUT.mkdir(exist_ok=True)
    products = load_products()
    (OUTPUT / "products.json").write_text(json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8")
    build_site(products)
    summary = f"Affiliate AI Company daily report\\nApproved products: {len(products)}"
    if products:
        summary += "\\nTop products:\\n" + "\\n".join(
            f"- {p['title']} | score {p['score']} | commission {p.get('commission_rate','?')}"
            for p in products[:5]
        )
    print(summary)
    send_report(summary)

if __name__ == "__main__":
    main()
