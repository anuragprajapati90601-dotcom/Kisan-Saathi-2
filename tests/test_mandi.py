from app.mandi_service import MandiPrice, build_sell_advice, get_prices


def test_best_market_is_highest_price():
    prices = [MandiPrice("A", 1000), MandiPrice("B", 1200), MandiPrice("C", 800)]
    advice = build_sell_advice(prices)
    assert advice["best_market"] == "B"
    assert advice["average_price"] == 1000
    assert advice["extra_percent"] == 20.0


def test_no_prices_returns_none():
    assert build_sell_advice([]) is None


def test_demo_data_used_without_api_key(monkeypatch):
    monkeypatch.setattr("app.mandi_service.DATA_GOV_API_KEY", "")
    prices, source = get_prices("Wheat")
    assert source == "demo" and prices
