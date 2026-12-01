def score_product(product):
    """Transparent heuristic score (0-100); not a prediction of sales."""
    try:
        commission = max(0.0, min(float(product.get("commission_rate") or 0), 1.0))
    except (TypeError, ValueError):
        commission = 0.0
    try:
        rating = max(0.0, min(float(product.get("rating") or 0), 5.0))
    except (TypeError, ValueError):
        rating = 0.0
    try:
        orders = max(0, int(float(product.get("orders") or 0)))
    except (TypeError, ValueError):
        orders = 0

    commission_points = commission * 100 * 0.40
    rating_points = (rating / 5) * 30
    demand_points = min(orders / 1000, 1) * 20
    link_points = 10 if str(product.get("affiliate_url", "")).startswith(("https://", "http://")) else 0
    return round(commission_points + rating_points + demand_points + link_points, 1)
