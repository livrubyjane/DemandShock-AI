"""API tests (FastAPI TestClient against the real trained artifacts). Skipped if artifacts are missing."""
import pytest
from fastapi.testclient import TestClient
from ml.config import MODELS, PROCESSED

pytestmark = pytest.mark.skipif(not (MODELS / "xgb_demand.json").exists() or not (PROCESSED / "features.parquet").exists(),
                                reason="trained artifacts not built")


@pytest.fixture(scope="module")
def client():
    from backend.main import app
    with TestClient(app) as c:
        yield c


def test_health_and_metadata(client):
    h = client.get("/health").json()
    assert h["status"] == "ok" and h["model_loaded"] and h["latest_data_date"] == "2025-12-30"
    m = client.get("/metadata").json()
    assert len(m["products"]) == 500 and len(m["stores"]) == 10 and m["supported_horizons"] == [1]
    assert m["products"][0]["item_id"] == "1" and m["data_is_simulated"] is True


def test_predict_backtest_and_future(client):
    r = client.post("/predict", json={"item_id": "1", "store_id": "1", "target_date": "2025-11-15"})
    assert r.status_code == 200
    j = r.json()
    assert j["is_backtest"] and j["data_split"] == "test" and j["actual_units"] is not None
    assert j["shock_label"] in {"NORMAL", "MODERATE_SPIKE", "HIGH_SPIKE", "MODERATE_DROP", "HIGH_DROP"}
    assert abs(j["deviation_units"] - (j["predicted_units"] - j["baseline_units"])) < 0.02
    f = client.post("/predict", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-31"}).json()
    assert f["is_backtest"] is False and f["actual_units"] is None and f["data_split"] == "future"


@pytest.mark.parametrize("body,code", [
    ({"item_id": "9999", "store_id": "1", "target_date": "2025-12-31"}, 404),
    ({"item_id": "1", "store_id": "99", "target_date": "2025-12-31"}, 404),
    ({"item_id": "1", "store_id": "1", "target_date": "2026-03-01"}, 404),      # beyond horizon
    ({"item_id": "1", "store_id": "1", "target_date": "2024-01-05"}, 404),      # < 28 days history
    ({"item_id": "1", "store_id": "1", "target_date": "not-a-date"}, 422),
    ({"item_id": "", "store_id": "1", "target_date": "2025-12-31"}, 422),
])
def test_predict_validation(client, body, code):
    r = client.post("/predict", json=body)
    assert r.status_code == code and "detail" in r.json()


def test_explain_is_additive_and_matches_predict(client):
    body = {"item_id": "3", "store_id": "2", "target_date": "2025-10-20"}
    e = client.post("/explain", json=body).json()
    p = client.post("/predict", json=body).json()
    total = e["base_value"] + sum(f["shap_value"] for f in e["features"])
    assert abs(total - e["prediction"]) < 0.05
    assert abs(e["prediction"] - p["predicted_units"]) < 0.05
    assert "causal" in e["explanation_note"].lower()
    import math
    assert abs(e["base_value_log"] + sum(f["shap_log_value"] for f in e["features"]) - math.log(e["prediction"])) < 0.01


def test_global_importance(client):
    g = client.get("/explain/global?top_k=5").json()
    assert len(g["features"]) == 5 and g["features"][0]["mean_abs_shap"] >= g["features"][1]["mean_abs_shap"]


def test_alerts_filters_and_order(client):
    a = client.get("/alerts?target_date=2025-12-31&limit=20").json()
    assert 0 < len(a["items"]) <= 20 and all(i["shock_label"] != "NORMAL" for i in a["items"])
    zs = [abs(i["z_score"]) for i in a["items"]]; assert zs == sorted(zs, reverse=True)
    s = client.get("/alerts?target_date=2025-12-31&store_id=3&limit=50").json()
    assert all(i["store_id"] == "3" for i in s["items"])
    hs = client.get("/alerts?target_date=2025-12-31&shock_label=HIGH_SPIKE&limit=50").json()
    assert all(i["shock_label"] == "HIGH_SPIKE" for i in hs["items"])
    assert client.get("/alerts?category=Electronics&target_date=2025-12-31").status_code == 200
    assert client.get("/alerts?category=Nope&target_date=2025-12-31").status_code == 422
    assert client.get("/alerts?shock_label=BAD").status_code == 422


def test_history(client):
    h = client.get("/history?item_id=1&store_id=1&start_date=2025-12-20&end_date=2025-12-31").json()["points"]
    assert len(h) == 12 and h[-1]["actual_units"] is None and h[-1]["predicted_units"] is not None
    assert all(p["actual_units"] is not None for p in h[:-1])
    assert client.get("/history?item_id=1&store_id=1&start_date=2025-12-31&end_date=2025-12-01").status_code == 422


def test_what_if_labelled_as_scenario(client):
    r = client.post("/what-if", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-31",
                                      "overrides": {"discount_pct": 20}}).json()
    assert "not a causal" in r["scenario_note"].lower()
    assert abs(r["delta_units"] - (r["scenario_prediction"] - r["baseline_prediction"])) < 0.02
    none = client.post("/what-if", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-31", "overrides": {}}).json()
    assert none["delta_units"] == 0
    bad = client.post("/what-if", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-31",
                                        "overrides": {"discount_pct": 99}})
    assert bad.status_code == 422
    assert client.post("/what-if", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-31",
                                         "overrides": {"snap_day": 1}}).status_code == 422


def test_forecast_range_and_accuracy(client):
    r = client.post("/predict", json={"item_id": "1", "store_id": "1", "target_date": "2025-12-20"}).json()
    assert r["lower_units"] is not None and r["upper_units"] is not None
    assert 0 <= r["lower_units"] <= r["predicted_units"] <= r["upper_units"]
    h = client.get("/history", params={"item_id": "1", "store_id": "1", "start_date": "2025-12-01", "end_date": "2025-12-10"}).json()
    ok = [p for p in h["points"] if p["predicted_units"] is not None]
    assert ok and all(p["lower_units"] <= p["predicted_units"] <= p["upper_units"] for p in ok)
    acc = client.get("/metadata").json()["accuracy"]
    assert 70 <= acc["range_coverage_pct"] <= 90
    assert acc["wape_pct"]["network_day"] < acc["wape_pct"]["product_city_day"]


def test_highlights(client):
    h = client.get("/highlights").json()
    assert h["last_date"] == "2025-12-30" and h["forecast_date"] == "2025-12-31"
    assert h["last_day_units"] > 0 and 0 <= h["low_stock_count"] <= h["series_count"]
    assert h["top_category"]


def test_aggregate_totals(client):
    r = client.get("/aggregate", params={"start_date": "2025-12-01", "end_date": "2025-12-30"})
    assert r.status_code == 200
    j = r.json()
    assert j["series_count"] == 5000 and len(j["points"]) == 30 and j["wape_pct"] < 10
    one = client.get("/aggregate", params={"store_id": "1", "domain": "Grocery & FMCG", "start_date": "2025-12-01", "end_date": "2025-12-30"}).json()
    assert one["series_count"] < 5000 and "Grocery" in one["scope"]
    assert client.get("/aggregate", params={"store_id": "99"}).status_code == 404
    assert client.get("/aggregate", params={"domain": "Nope"}).status_code == 422
    assert client.get("/aggregate", params={"start_date": "2025-01-01", "end_date": "2025-12-30"}).status_code == 422


def test_analysis_text_is_specific(client):
    a = client.post("/predict", json={"item_id": "345", "store_id": "7", "target_date": "2025-12-31"}).json()["analysis"]
    assert "Nike Revolution 6" in a["headline"]
    assert a["headline"] and a["points"] and a["range_note"] and a["actual_note"] is None
    b = client.post("/predict", json={"item_id": "345", "store_id": "7", "target_date": "2025-12-20"}).json()["analysis"]
    assert b["actual_note"] and "actually sold" in b["actual_note"]
    e = client.post("/explain", json={"item_id": "345", "store_id": "7", "target_date": "2025-12-31"}).json()
    assert e["analysis"]["headline"] == a["headline"]
