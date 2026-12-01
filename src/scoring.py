
def score_product(product):
    """
    Evaluate a product using commission, rating,
    demand and affiliate link availability.
    Returns a score from 0 to 100.
    """

    try:
        commission = float(product.get("commission_rate") or 0)
        commission = max(0, min(commission, 1))
    except (ValueError, TypeError):
        commission = 0

    try:
        rating = float(product.get("rating") or 0)
        rating = max(0, min(rating, 5))
    except (ValueError, TypeError):
        rating = 0

    try:
        orders = int(float(product.get("orders") or 0))
        orders = max(0, orders)
    except (ValueError, TypeError):
        orders = 0

    commission_points = commission * 100 * 0.40
    rating_points = (rating / 5) * 30
    demand_points = min(orders / 1000, 1) * 20

    affiliate_url = str(product.get("affiliate_url", ""))

    link_points = (
        10 if affiliate_url.startswith(("https://", "http://"))
        else 0
    )

    total = (
        commission_points
        + rating_points
        + demand_points
        + link_points
    )

    return round(total, 1)
