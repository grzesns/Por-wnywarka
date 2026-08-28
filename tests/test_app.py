import pytest
from app.comparator import find_cheaper_on_amazon
from app.models import Product
from app.scrapers import _parse_allegro_listing_json, _parse_amazon_html


SAMPLE_ALLEGRO_JSON = """
<script>
{
  "__listing_StoreState": {
    "items": {
      "elements": [
        {
          "id": "1",
          "alt": "Apple iPhone 15 128GB niebieski",
          "context": "BUY_NOW",
          "price": {"mainPrice": {"amount": "3200.00", "currency": "PLN"}},
          "eventData": {"offer_id": "12345"},
          "mainThumbnail": "https://example.com/img.jpg",
          "seller": {"login": "sklep-test"}
        },
        {
          "id": "2",
          "alt": "Etui na telefon",
          "context": "BUY_NOW",
          "price": {"mainPrice": {"amount": "29.99", "currency": "PLN"}},
          "eventData": {"offer_id": "99999"},
          "seller": {"login": "etui-pl"}
        }
      ]
    }
  }
}
</script>
"""


def test_parse_amazon_html():
    with open("/tmp/amazon.html") as f:
        html = f.read()
    products = _parse_amazon_html(html)
    assert len(products) > 0
    assert all(p.platform == "amazon" for p in products)
    assert all(p.price > 0 for p in products)


def test_parse_allegro_listing_json():
    products = _parse_allegro_listing_json(SAMPLE_ALLEGRO_JSON)
    assert len(products) == 2
    assert products[0].title == "Apple iPhone 15 128GB niebieski"
    assert products[0].price == 3200.0
    assert products[0].seller == "sklep-test"


def test_find_cheaper_on_amazon():
    amazon = [
        Product(
            id="a1",
            title="Apple iPhone 15 128GB niebieski",
            price=2800.0,
            url="https://amazon.pl/dp/a1",
            platform="amazon",
        )
    ]
    allegro = [
        Product(
            id="b1",
            title="Apple iPhone 15 128GB niebieski",
            price=3200.0,
            url="https://allegro.pl/oferta/1",
            platform="allegro",
        ),
        Product(
            id="b2",
            title="Etui silikonowe",
            price=30.0,
            url="https://allegro.pl/oferta/2",
            platform="allegro",
        ),
    ]

    results = find_cheaper_on_amazon(amazon, allegro, min_savings_percent=10, match_threshold=50)
    assert len(results) == 1
    assert results[0].savings_amount == 400.0
    assert results[0].savings_percent == 12.5


def test_no_deals_when_amazon_more_expensive():
    amazon = [
        Product(id="a1", title="Produkt testowy", price=500.0, url="", platform="amazon")
    ]
    allegro = [
        Product(id="b1", title="Produkt testowy", price=400.0, url="", platform="allegro")
    ]
    results = find_cheaper_on_amazon(amazon, allegro)
    assert len(results) == 0
