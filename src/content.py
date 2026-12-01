
def make_content(product):
    title = product.get("title", "Featured product")
    category = product.get("category", "Shopping")
    url = product.get("affiliate_url", "")
    price = product.get("price", "")
    currency = product.get("currency", "USD")

    content = {
        "en": {
            "title": title,
            "text": (
                f"Discover this {category.lower()} find. "
                f"Check the current details and price before buying. "
                f"{price} {currency}"
            ),
            "cta": "View product",
            "url": url
        },

        "fr": {
            "title": title,
            "text": (
                f"Découvrez ce produit dans la catégorie {category}. "
                f"Vérifiez le prix et les détails actuels avant l'achat. "
                f"{price} {currency}"
            ),
            "cta": "Voir le produit",
            "url": url
        },

        "ar": {
            "title": title,
            "text": (
                f"اكتشف هذا المنتج ضمن فئة {category}. "
                f"تحقق من السعر والتفاصيل الحالية قبل الشراء. "
                f"{price} {currency}"
            ),
            "cta": "شاهد المنتج",
            "url": url
        }
    }

    return content
