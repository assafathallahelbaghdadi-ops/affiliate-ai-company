
import csv
import json
import html
from pathlib import Path

from scoring import score_product
from content import make_content
from telegram_report import send_report


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data" / "products.csv"
OUTPUT_DIR = ROOT / "output"
SITE_DIR = ROOT / "site"


def load_products():
    products = []

    if not INPUT_FILE.exists():
        print("Products CSV file not found.")
        return products

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            title = row.get("title", "").strip()
            affiliate_url = row.get("affiliate_url", "").strip()

            if not title or not affiliate_url:
                continue

            if not affiliate_url.startswith("https://"):
                continue

            row["score"] = score_product(row)
            row["content"] = make_content(row)

            products.append(row)

    products.sort(
        key=lambda product: product["score"],
        reverse=True
    )

    return products


def save_products(products):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / "products.json"

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            products,
            file,
            ensure_ascii=False,
            indent=2
        )


def build_website(products):
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    cards = []

    for product in products:

        title = html.escape(product.get("title", ""))
        category = html.escape(product.get("category", ""))
        price = html.escape(product.get("price", ""))
        currency = html.escape(product.get("currency", ""))

        affiliate_url = html.escape(
            product.get("affiliate_url", ""),
            quote=True
        )

        image_url = product.get("image_url", "").strip()

        image_html = ""

        if image_url.startswith("https://"):
            safe_image = html.escape(image_url, quote=True)

            image_html = (
                f'<img src="{safe_image}" '
                f'alt="{title}" loading="lazy">'
            )

        card = f"""
        <article class="card">
            {image_html}
            <p class="category">{category}</p>
            <h2>{title}</h2>
            <p>{price} {currency}</p>
            <a href="{affiliate_url}"
               target="_blank"
               rel="sponsored nofollow noopener">
               View product / Voir / شاهد المنتج
            </a>
        </article>
        """

        cards.append(card)

    if cards:
        products_html = "\n".join(cards)
    else:
        products_html = (
            "<p>No approved products available yet.</p>"
        )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Affiliate AI Company</title>
<link rel="stylesheet" href="/style.css">
</head>

<body>

<header>
<h1>Affiliate AI Company</h1>
<p>Discover useful products from around the world.</p>
</header>

<main>

<p class="disclosure">
Some links are affiliate links. We may earn a commission
if you purchase through them, at no extra cost to you.
</p>

<section class="grid">
{products_html}
</section>

</main>

<footer>
<p>Prices and availability may change. Check the seller's page.</p>
</footer>

</body>
</html>
"""

    (SITE_DIR / "index.html").write_text(
        page,
        encoding="utf-8"
    )


def main():

    print("Starting Affiliate AI Company...")

    products = load_products()

    save_products(products)

    build_website(products)

    report = (
        "Affiliate AI Company - Daily Report\n"
        f"Products found: {len(products)}"
    )

    for product in products[:5]:

        report += (
            "\n\n"
            f"Product: {product['title']}\n"
            f"Score: {product['score']}/100\n"
            f"Commission: {product.get('commission_rate', 'Unknown')}"
        )

    print(report)

    send_report(report)

    print("Pipeline completed.")


if __name__ == "__main__":
    main()
