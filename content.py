def make_content(product):
    title = product.get("title", "Featured product")
    category = product.get("category", "Shopping")
    url = product.get("affiliate_url", "")
    price = product.get("price", "")
    currency = product.get("currency", "USD")
    return {
        "en": {
            "title": title,
            "text": f"Discover this {category.lower()} find. Check the current details and price before buying. {price} {currency}".strip(),
            "cta": "View product",
            "url": url
        },
        "fr": {
            "title": title,
            "text": f"Découvrez ce produit dans la catégorie {category}. Vérifiez le prix et les détails actuels avant l'achat. {price} {currency}".strip(),
            "cta": "Voir le produit",
            "url": url
        },
        "ar": {
            "title": title,
            "text": f"اكتشف هذا المنتج ضمن فئة {category}. تحقق من السعر والتفاصيل الحالية قبل الشراء. {price} {currency}".strip(),
            "cta": "شاهد المنتج",
            "url": url
        }
    }
