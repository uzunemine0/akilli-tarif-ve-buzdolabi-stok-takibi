def calculate_s_score(i: float, m: float, t: float, h: float) -> float:
    """
    Tarif S Skoru hesaplar (0.0 - 1.0 arası).
    I: İsraf Kurtarma (%40)
    M: Evdeki Malzeme Uyumu (%25)
    T: Diyet Tercihi (%20)
    H: Hazırlama Süresi (%15)
    """
    for value in (i, m, t, h):
        if not 0.0 <= value <= 1.0:
            raise ValueError("Tüm kriter puanları 0.0 ile 1.0 arasında olmalıdır.")

    score = (0.40 * i) + (0.25 * m) + (0.20 * t) + (0.15 * h)
    return round(score, 4)


def rank_recipes(recipes: list[dict]) -> list[dict]:
    """Tarif listesini S skoruna göre büyükten küçüğe sıralar."""
    scored_recipes = []
    for recipe in recipes:
        s_score = calculate_s_score(
            i=recipe["I"],
            m=recipe["M"],
            t=recipe["T"],
            h=recipe["H"],
        )
        scored_recipes.append({**recipe, "s_score": s_score})

    return sorted(scored_recipes, key=lambda x: x["s_score"], reverse=True)