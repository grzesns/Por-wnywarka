from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.comparator import find_cheaper_on_amazon
from app.config import settings
from app.models import SearchResponse
from app.scrapers import search_allegro, search_amazon

app = FastAPI(
    title="Porównywarka Amazon vs Allegro",
    description="Wyszukiwarka ofert znacznie tańszych na Amazonie niż na Allegro",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "scrapfly_configured": bool(settings.scrapfly_key),
        "allegro_api_configured": bool(
            settings.allegro_client_id and settings.allegro_client_secret
        ),
    }


@app.get("/api/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=2, max_length=100, description="Fraza wyszukiwania"),
    min_savings: float = Query(
        default=settings.min_savings_percent,
        ge=5,
        le=80,
        description="Minimalna różnica cenowa w procentach",
    ),
    match_threshold: int = Query(
        default=settings.match_threshold,
        ge=30,
        le=95,
        description="Minimalny wynik dopasowania tytułów (0-100)",
    ),
):
    query = q.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Podaj frazę wyszukiwania.")

    warnings: list[str] = []

    try:
        amazon_products = await search_amazon(query)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Nie udało się pobrać danych z Amazon: {exc}",
        ) from exc

    allegro_products, allegro_warnings = await search_allegro(query)
    warnings.extend(allegro_warnings)

    comparisons = find_cheaper_on_amazon(
        amazon_products,
        allegro_products,
        min_savings_percent=min_savings,
        match_threshold=match_threshold,
    )

    return SearchResponse(
        query=query,
        comparisons=comparisons,
        amazon_count=len(amazon_products),
        allegro_count=len(allegro_products),
        min_savings_percent=min_savings,
        warnings=warnings,
    )
