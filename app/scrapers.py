import json
import re
import urllib.parse
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.models import Product

HEADERS = {
    "User-Agent": settings.user_agent,
    "Accept-Language": "pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def _parse_price(text: str) -> float | None:
    cleaned = text.replace("\xa0", "").replace(" ", "").replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if not match:
        return None
    return float(match.group(1))


def _parse_amazon_html(html: str) -> list[Product]:
    soup = BeautifulSoup(html, "lxml")
    products: list[Product] = []

    for div in soup.select('div[data-component-type="s-search-result"]'):
        asin = div.get("data-asin", "")
        if not asin:
            continue

        title_el = div.select_one("h2 a span, h2 span")
        title = title_el.get_text(strip=True) if title_el else ""
        if not title:
            continue

        price = None
        price_whole = div.select_one(".a-price .a-price-whole")
        price_frac = div.select_one(".a-price .a-price-fraction")
        if price_whole:
            price_str = price_whole.get_text(strip=True)
            if price_frac:
                price_str += price_frac.get_text(strip=True)
            price = _parse_price(price_str)

        if price is None:
            offscreen = div.select_one(".a-price .a-offscreen")
            if offscreen:
                price = _parse_price(offscreen.get_text(strip=True))

        if price is None or price <= 0:
            continue

        img_el = div.select_one("img.s-image")
        image = img_el.get("src") if img_el else None

        link_el = div.select_one("h2 a")
        if link_el and link_el.get("href"):
            href = link_el["href"]
            url = href if href.startswith("http") else f"{settings.amazon_base_url}{href.split('?')[0]}"
        else:
            url = f"{settings.amazon_base_url}/dp/{asin}"

        products.append(
            Product(
                id=asin,
                title=title,
                price=price,
                currency="PLN",
                url=url,
                image=image,
                platform="amazon",
            )
        )

    return products


async def search_amazon(query: str, limit: int | None = None) -> list[Product]:
    limit = limit or settings.max_results_per_platform
    encoded = urllib.parse.quote_plus(query)
    url = f"{settings.amazon_base_url}/s?k={encoded}"

    async with httpx.AsyncClient(
        headers=HEADERS,
        timeout=settings.request_timeout,
        follow_redirects=True,
    ) as client:
        response = await client.get(url)
        response.raise_for_status()

    products = _parse_amazon_html(response.text)
    return products[:limit]


def _parse_allegro_listing_json(html: str) -> list[Product]:
    soup = BeautifulSoup(html, "lxml")
    listing_json = None

    for script in soup.find_all("script"):
        text = script.string or script.get_text()
        if text and "__listing_StoreState" in text:
            listing_json = text
            break

    if not listing_json:
        return []

    data = json.loads(listing_json)
    elements: list[dict[str, Any]] = (
        data.get("__listing_StoreState", {}).get("items", {}).get("elements", [])
    )

    products: list[Product] = []
    for item in elements:
        if item.get("context") == "PROMOTED":
            continue

        title = item.get("alt") or item.get("title") or ""
        if not title:
            continue

        price_data = item.get("price", {}).get("mainPrice", {})
        amount = price_data.get("amount")
        if amount is None:
            continue

        price = float(str(amount).replace(",", ".").replace(" ", ""))
        if price <= 0:
            continue

        offer_id = item.get("eventData", {}).get("offer_id") or item.get("id", "")
        slug = item.get("url") or ""
        if slug.startswith("http"):
            product_url = slug
        elif slug:
            product_url = f"{settings.allegro_base_url}{slug}"
        elif offer_id:
            product_url = f"{settings.allegro_base_url}/oferta/{offer_id}"
        else:
            continue

        products.append(
            Product(
                id=str(offer_id or item.get("id", "")),
                title=title,
                price=price,
                currency=price_data.get("currency", "PLN"),
                url=product_url,
                image=item.get("mainThumbnail"),
                platform="allegro",
                seller=(item.get("seller") or {}).get("login"),
            )
        )

    return products


async def _fetch_allegro_via_scrapfly(query: str) -> str:
    from scrapfly import ScrapeConfig, ScrapflyClient

    client = ScrapflyClient(key=settings.scrapfly_key)
    url = f"{settings.allegro_base_url}/listing?string={urllib.parse.quote(query)}"
    config = ScrapeConfig(
        url=url,
        asp=True,
        proxy_pool="public_residential_pool",
        render_js=True,
        retry=True,
        country="PL",
    )
    result = await client.async_scrape(config)
    return result.content


async def _fetch_allegro_via_api(query: str) -> list[Product]:
    if not settings.allegro_client_id or not settings.allegro_client_secret:
        return []

    auth = (settings.allegro_client_id, settings.allegro_client_secret)
    headers = {
        "Accept": "application/vnd.allegro.public.v1+json",
    }

    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        token_resp = await client.post(
            "https://allegro.pl/auth/oauth/token",
            data={"grant_type": "client_credentials"},
            auth=auth,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        token_resp.raise_for_status()
        token = token_resp.json()["access_token"]

        listing_resp = await client.get(
            "https://api.allegro.pl/offers/listing",
            params={
                "phrase": query,
                "marketplaceId": "allegro-pl",
                "limit": settings.max_results_per_platform,
                "sort": "price",
            },
            headers={
                **headers,
                "Authorization": f"Bearer {token}",
            },
        )
        listing_resp.raise_for_status()
        data = listing_resp.json()

    products: list[Product] = []
    for item in data.get("items", []):
        selling_mode = item.get("sellingMode", {})
        price_info = selling_mode.get("price", {})
        amount = price_info.get("amount")
        if amount is None:
            continue

        price = float(amount)
        if price <= 0:
            continue

        offer_id = item.get("id", "")
        products.append(
            Product(
                id=str(offer_id),
                title=item.get("name", ""),
                price=price,
                currency=price_info.get("currency", "PLN"),
                url=item.get("url") or f"{settings.allegro_base_url}/oferta/{offer_id}",
                image=(item.get("images") or [{}])[0].get("url"),
                platform="allegro",
                seller=(item.get("seller") or {}).get("login"),
            )
        )

    return products


async def search_allegro(query: str, limit: int | None = None) -> tuple[list[Product], list[str]]:
    limit = limit or settings.max_results_per_platform
    warnings: list[str] = []

    if settings.allegro_client_id and settings.allegro_client_secret:
        try:
            products = await _fetch_allegro_via_api(query)
            if products:
                return products[:limit], warnings
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 403:
                warnings.append(
                    "Allegro API: brak dostępu do wyszukiwania ofert (wymagana weryfikacja aplikacji)."
                )
            else:
                warnings.append(f"Allegro API: błąd {exc.response.status_code}.")

    if settings.scrapfly_key:
        try:
            html = await _fetch_allegro_via_scrapfly(query)
            products = _parse_allegro_listing_json(html)
            if products:
                return products[:limit], warnings
            warnings.append("Scrapfly: nie udało się sparsować wyników Allegro.")
        except Exception as exc:
            warnings.append(f"Scrapfly: {exc}")

    warnings.append(
        "Allegro blokuje automatyczne zapytania (DataDome). "
        "Ustaw SCRAPFLY_KEY w pliku .env lub podaj zweryfikowane dane ALLEGRO_CLIENT_ID/SECRET."
    )
    return [], warnings
