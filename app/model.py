import logging
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from app.config import settings
from app.schemas import CustomerFeatures

logger = logging.getLogger(__name__)


class ModelLoadError(RuntimeError):
    """Raised when the pickled artifact is missing or malformed."""


class ChurnModel:
    """Wraps the fitted RandomForestClassifier exported from the notebook.

    The pickle is a dict: {"model": <fitted estimator>, "features": [...]}.
    `features` is the exact, ordered list of columns the model was trained
    on — everything here is built around reproducing that shape from raw
    API input, rather than hardcoding column order in two places.
    """

    def __init__(self, model_path: str):
        path = Path(model_path)
        if not path.exists():
            raise ModelLoadError(
                f"Model file not found at '{path.resolve()}'. "
                "Copy churn_model.pkl into that location before starting the API."
            )
        try:
            artifact = joblib.load(path)
            self.model = artifact["model"]
            self.feature_order: list[str] = artifact["features"]
        except Exception as exc:  # noqa: BLE001 - surface any load failure clearly
            raise ModelLoadError(f"Failed to load model artifact: {exc}") from exc

        logger.info("Model loaded from %s. Expects features: %s", path, self.feature_order)

    def _to_feature_row(self, payload: CustomerFeatures) -> pd.DataFrame:
        """Derive the 8 engineered columns from raw request fields.

        NOTE: this mapping is coupled to whatever feature set the notebook's
        Random Forest importance step selected. If the notebook is re-run and
        a different top-8 comes out, this function (and CustomerFeatures)
        need updating to match.
        """
        derived = {
            "TotalCharges": payload.TotalCharges,
            "tenure": payload.tenure,
            "MonthlyCharges": payload.MonthlyCharges,
            "Contract_Month-to-month": int(payload.Contract == "Month-to-month"),
            "Contract_Two year": int(payload.Contract == "Two year"),
            "TechSupport_No": int(payload.TechSupport == "No"),
            "OnlineSecurity_No": int(payload.OnlineSecurity == "No"),
            "InternetService_Fiber optic": int(payload.InternetService == "Fiber optic"),
        }

        missing = [f for f in self.feature_order if f not in derived]
        if missing:
            raise KeyError(
                f"Model expects features this endpoint can't derive: {missing}. "
                "Update CustomerFeatures and _to_feature_row to cover them."
            )
        return pd.DataFrame([[derived[f] for f in self.feature_order]], columns=self.feature_order)

    def predict(self, payload: CustomerFeatures) -> dict:
        row = self._to_feature_row(payload)
        proba = float(self.model.predict_proba(row)[0, 1])
        return {
            "label": "Churn" if proba >= 0.5 else "No Churn",
            "churn": proba >= 0.5,
            "churn_probability": round(proba, 4),
        }


@lru_cache
def get_model() -> ChurnModel:
    """FastAPI dependency: loads the model once per process, reused after that.
    lru_cache makes this a singleton without a module-level global, and it's
    trivially overridable in tests via app.dependency_overrides."""
    return ChurnModel(settings.model_path)
