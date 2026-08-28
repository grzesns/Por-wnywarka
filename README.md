# Porównywarka Amazon vs Allegro

Wyszukiwarka ofert, które na **Amazon.pl** są znacznie tańsze niż na **Allegro.pl**.

## Funkcje

- Wyszukiwanie produktów po frazie (np. „iPhone 15”, „Samsung Galaxy S24”)
- Pobieranie cen z Amazon.pl i Allegro.pl
- Inteligentne dopasowywanie podobnych produktów po tytule
- Filtrowanie ofert tańszych na Amazonie (domyślnie min. 15% oszczędności)
- Nowoczesny interfejs w języku polskim

## Wymagania

- Python 3.11+
- Klucz **Scrapfly** do pobierania danych z Allegro (Allegro blokuje zapytania serwerowe przez DataDome)

## Instalacja

```bash
pip install -r requirements.txt
cp .env.example .env
# Uzupełnij SCRAPFLY_KEY w pliku .env
```

## Uruchomienie

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Otwórz [http://localhost:8000](http://localhost:8000) w przeglądarce.

## Konfiguracja

| Zmienna | Opis |
|---------|------|
| `SCRAPFLY_KEY` | Klucz API Scrapfly do pobierania ofert z Allegro ([scrapfly.io](https://scrapfly.io)) |
| `ALLEGRO_CLIENT_ID` | Opcjonalnie: Client ID Allegro API (wymaga zweryfikowanej aplikacji) |
| `ALLEGRO_CLIENT_SECRET` | Opcjonalnie: Client Secret Allegro API |

> **Uwaga:** Oficjalne API Allegro (`GET /offers/listing`) wymaga weryfikacji aplikacji, która obecnie nie jest przyznawana nowym deweloperom. Zalecane jest użycie Scrapfly.

## API

### `GET /api/search`

Parametry:
- `q` — fraza wyszukiwania (wymagane)
- `min_savings` — minimalna oszczędność w % (domyślnie 15)
- `match_threshold` — próg dopasowania tytułów 0–100 (domyślnie 55)

Przykład:
```
GET /api/search?q=airpods+pro&min_savings=20
```

## Testy

```bash
pytest tests/ -v
```

## Jak to działa

1. **Amazon** — dane pobierane bezpośrednio ze strony wyników wyszukiwania amazon.pl
2. **Allegro** — dane pobierane przez Scrapfly (omija ochronę DataDome) i parsowane z osadzonego JSON
3. **Porównanie** — algorytm fuzzy matching dopasowuje podobne produkty i wybiera te, gdzie Amazon jest tańszy o zadaną wartość procentową

## Licencja

MIT
