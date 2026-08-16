from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_PAYLOAD = {
    "tenure": 5,
    "MonthlyCharges": 95.0,
    "TotalCharges": 500.0,
    "Contract": "Month-to-month",
    "TechSupport": "No",
    "OnlineSecurity": "No",
    "InternetService": "Fiber optic",
}


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_valid_payload():
    response = client.post("/api/v1/predict", json=VALID_PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert body["label"] in ("Churn", "No Churn")
    assert 0 <= body["churn_probability"] <= 1


def test_predict_rejects_invalid_contract():
    bad_payload = {**VALID_PAYLOAD, "Contract": "Three year"}
    response = client.post("/api/v1/predict", json=bad_payload)
    assert response.status_code == 422  # Pydantic validation, never reaches the model


def test_predict_rejects_missing_field():
    bad_payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "tenure"}
    response = client.post("/api/v1/predict", json=bad_payload)
    assert response.status_code == 422
