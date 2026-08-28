from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str
    title: str
    price: float
    currency: str = "PLN"
    url: str
    image: str | None = None
    platform: str
    seller: str | None = None


class ComparisonResult(BaseModel):
    amazon: Product
    allegro: Product
    savings_amount: float
    savings_percent: float
    match_score: float


class SearchResponse(BaseModel):
    query: str
    comparisons: list[ComparisonResult]
    amazon_count: int
    allegro_count: int
    min_savings_percent: float
    warnings: list[str] = Field(default_factory=list)
