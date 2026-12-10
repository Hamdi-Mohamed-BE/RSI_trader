"""Strategy Health page (2026-12-09): engine rules, routes and the step-3 hand-off to the prop simulator."""
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.strategy_health import classify, evaluate, load_board

client = TestClient(app)


def test_engine_is_deterministic_and_flags_a_collapse():
    rng = np.random.default_rng(1)
    hist = list(rng.choice([2.0, -1.0], size=400, p=[0.45, 0.55]))
    good = evaluate(hist + list(rng.choice([2.0, -1.0], size=100, p=[0.45, 0.55])), seed=7)
    again = evaluate(hist + list(rng.choice([2.0, -1.0], size=100, p=[0.45, 0.55])), seed=7)
    assert good["status"] in {"good", "warning"}
    bad = evaluate(hist + [-1.0] * 100, seed=7)
    assert bad["status"] == "critical"
    assert evaluate(hist[:30], seed=7)["status"] == "insufficient"
    r = list(np.random.default_rng(3).choice([2.0, -1.0], size=500, p=[0.45, 0.55]))
    assert evaluate(r, seed=11)["windows"] == evaluate(r, seed=11)["windows"]


def test_page_api_and_nav():
    page = client.get("/strategy-health")
    assert page.status_code == 200 and "strategy-health.js" in page.text and 'href="/strategy-health"' in page.text
    board = load_board()
    if board is None:
        assert client.get("/api/strategy-health").status_code == 503
        return
    data = client.get("/api/strategy-health").json()
    assert data["strategies"] and {r["status"] for r in data["strategies"]} <= {"good", "warning", "critical", "insufficient", "no-ledger"}
    slug = next(r["slug"] for r in data["strategies"] if r["status"] in {"good", "warning", "critical"})
    detail = client.get(f"/api/strategy-health/{slug}").json()
    assert detail["fan"]["bands"] and len(detail["recent"]) <= 100
    assert client.get("/api/strategy-health/not-a-strategy").status_code == 404


def test_prop_simulator_stays_reachable_as_step_three():
    page = client.get("/prop-simulator?healthy=ema3&risk=0.5")
    assert page.status_code == 200 and "step 3" in page.text
