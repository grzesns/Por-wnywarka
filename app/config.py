from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    scrapfly_key: str = ""
    allegro_client_id: str = ""
    allegro_client_secret: str = ""

    min_savings_percent: float = 15.0
    match_threshold: int = 55
    max_results_per_platform: int = 30
    request_timeout: float = 30.0

    amazon_base_url: str = "https://www.amazon.pl"
    allegro_base_url: str = "https://allegro.pl"

    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/121.0.0.0 Safari/537.36"
    )


settings = Settings()
