"""Tests for Lab 06 Phase 2 Flask Web UI (app.py)."""

import json
import pytest
from app import app
from src.fet_calc import REFERENCE_PRESETS


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_route(client):
    """GET / should render dashboard with 200 OK and required components."""
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "FET Bias & Q-Point Analyzer" in html
    assert "EE01" in html
    assert "SUPPORTED_TOPOLOGIES" in html
    assert "REFERENCE_PRESETS" in html
    assert "plotTransfer" in html
    assert "plotLoadLine" in html
    assert "circuitSvg" in html


def test_api_analyze_ee02_jfet_self(client):
    """POST /api/analyze with EE02 preset parameters."""
    p = REFERENCE_PRESETS["EE02"]
    payload = {
        "device": p["device"],
        "bias": p["bias"],
        "params": p["params"],
    }
    response = client.post(
        "/api/analyze",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "SATURATION (SAFE)"
    assert data["valid_model"] is True
    assert pytest.approx(data["idq"], 0.001) == 2.0
    assert pytest.approx(data["vgsq"], 0.001) == -2.0
    assert pytest.approx(data["vdsq"], 0.001) == 9.0
    assert "curves" in data
    assert "transfer" in data["curves"]
    assert "bias" in data["curves"]
    assert "load_line" in data["curves"]


def test_api_analyze_ee04_dmosfet_fixed(client):
    """POST /api/analyze with EE04 preset parameters."""
    p = REFERENCE_PRESETS["EE04"]
    payload = {
        "device": p["device"],
        "bias": p["bias"],
        "params": p["params"],
    }
    response = client.post(
        "/api/analyze",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "SATURATION (SAFE)"
    assert data["valid_model"] is True
    assert pytest.approx(data["idq"], 0.001) == 12.5
    assert pytest.approx(data["vgsq"], 0.001) == 1.0
    assert pytest.approx(data["vdsq"], 0.001) == 8.75


def test_api_analyze_ee09_emosfet_feedback(client):
    """POST /api/analyze with EE09 preset parameters."""
    p = REFERENCE_PRESETS["EE09"]
    payload = {
        "device": p["device"],
        "bias": p["bias"],
        "params": p["params"],
    }
    response = client.post(
        "/api/analyze",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "SATURATION (SAFE)"
    assert data["valid_model"] is True
    assert pytest.approx(data["idq"], 0.001) == 4.0
    assert pytest.approx(data["vgsq"], 0.001) == 4.0
    assert pytest.approx(data["vdsq"], 0.001) == 4.0
    assert pytest.approx(data["vg"], 0.001) == data["vd"]


def test_api_analyze_all_reference_presets(client):
    """POST /api/analyze for all EE01–EE09 reference presets."""
    for case_id, p in REFERENCE_PRESETS.items():
        payload = {
            "device": p["device"],
            "bias": p["bias"],
            "params": p["params"],
        }
        res = client.post(
            "/api/analyze",
            data=json.dumps(payload),
            content_type="application/json",
        )
        assert res.status_code == 200, f"Failed for {case_id}"
        data = res.get_json()
        assert data["valid_model"] is True, f"Model invalid for {case_id}"


def test_api_analyze_malformed_requests(client):
    """Malformed requests should return HTTP 400."""
    # Not JSON
    res = client.post("/api/analyze", data="plain text", content_type="text/plain")
    assert res.status_code == 400

    # Missing fields
    res = client.post(
        "/api/analyze",
        data=json.dumps({"device": "jfet"}),
        content_type="application/json",
    )
    assert res.status_code == 400

    # Invalid params type
    res = client.post(
        "/api/analyze",
        data=json.dumps({"device": "jfet", "bias": "fixed", "params": "string"}),
        content_type="application/json",
    )
    assert res.status_code == 400
