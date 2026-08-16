from typing import Literal

from pydantic import BaseModel, Field


class CustomerFeatures(BaseModel):
    """Raw customer attributes the caller supplies. These map to the 8
    engineered features the model was actually trained on (see app/model.py)."""

    tenure: int = Field(..., ge=0, le=100, description="Months as a customer")
    MonthlyCharges: float = Field(..., ge=0, description="Current monthly charge, USD")
    TotalCharges: float = Field(..., ge=0, description="Total amount billed to date, USD")
    Contract: Literal["Month-to-month", "One year", "Two year"]
    TechSupport: Literal["Yes", "No", "No internet service"]
    OnlineSecurity: Literal["Yes", "No", "No internet service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]

    model_config = {
        "json_schema_extra": {
            "example": {
                "tenure": 5,
                "MonthlyCharges": 95.0,
                "TotalCharges": 500.0,
                "Contract": "Month-to-month",
                "TechSupport": "No",
                "OnlineSecurity": "No",
                "InternetService": "Fiber optic",
            }
        }
    }


class PredictionResponse(BaseModel):
    label: Literal["Churn", "No Churn"]
    churn: bool
    churn_probability: float = Field(..., ge=0, le=1)


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
