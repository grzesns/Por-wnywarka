import re
import unicodedata

from rapidfuzz import fuzz

from app.config import settings
from app.models import ComparisonResult, Product


def _normalize_title(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title.lower())
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def _extract_tokens(title: str) -> set[str]:
    stop_words = {
        "i", "w", "z", "na", "do", "od", "dla", "the", "and", "or", "with",
        "nowy", "nowa", "nowe", "uzywany", "uzywana", "uzywane",
        "smartfon", "telefon", "laptop", "komputer",
    }
    tokens = set(_normalize_title(title).split())
    return {t for t in tokens if len(t) > 2 and t not in stop_words}


def _match_score(amazon_title: str, allegro_title: str) -> float:
    norm_a = _normalize_title(amazon_title)
    norm_b = _normalize_title(allegro_title)

    ratio = fuzz.token_sort_ratio(norm_a, norm_b)
    partial = fuzz.partial_ratio(norm_a, norm_b)
    token_set = fuzz.token_set_ratio(norm_a, norm_b)

    tokens_a = _extract_tokens(amazon_title)
    tokens_b = _extract_tokens(allegro_title)
    if tokens_a and tokens_b:
        overlap = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
    else:
        overlap = 0.0

    return ratio * 0.35 + partial * 0.25 + token_set * 0.25 + overlap * 100 * 0.15


def find_cheaper_on_amazon(
    amazon_products: list[Product],
    allegro_products: list[Product],
    min_savings_percent: float | None = None,
    match_threshold: int | None = None,
) -> list[ComparisonResult]:
    min_savings_percent = min_savings_percent or settings.min_savings_percent
    match_threshold = match_threshold or settings.match_threshold

    results: list[ComparisonResult] = []
    used_allegro: set[str] = set()

    for amazon_product in amazon_products:
        best_match: Product | None = None
        best_score = 0.0

        for allegro_product in allegro_products:
            if allegro_product.id in used_allegro:
                continue

            score = _match_score(amazon_product.title, allegro_product.title)
            if score > best_score:
                best_score = score
                best_match = allegro_product

        if best_match is None or best_score < match_threshold:
            continue

        if amazon_product.price >= best_match.price:
            continue

        savings_amount = best_match.price - amazon_product.price
        savings_percent = (savings_amount / best_match.price) * 100

        if savings_percent < min_savings_percent:
            continue

        used_allegro.add(best_match.id)
        results.append(
            ComparisonResult(
                amazon=amazon_product,
                allegro=best_match,
                savings_amount=round(savings_amount, 2),
                savings_percent=round(savings_percent, 1),
                match_score=round(best_score, 1),
            )
        )

    results.sort(key=lambda item: item.savings_percent, reverse=True)
    return results
