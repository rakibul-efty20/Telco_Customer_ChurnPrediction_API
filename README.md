# Churn Prediction API

FastAPI service around the Random Forest model trained in `churn_prediction.ipynb`.
Takes raw customer attributes, derives the 8 engineered features the model
expects, and returns a churn prediction.

```
churn-api/
├── app/
│   ├── main.py          # FastAPI app, CORS, lifespan model loading, serves frontend/
│   ├── config.py         # Settings (env-driven)
│   ├── schemas.py         # Request/response validation
│   ├── model.py          # Loads the .pkl, raw-input -> feature-row -> prediction
│   └── routers/predict.py # POST /predict, GET /health
├── frontend/              # Static UI (vanilla HTML/CSS/JS), served at "/"
│   ├── index.html
│   ├── style.css
│   └── script.js
├── models/churn_model.pkl # Exported from the notebook (section 6)
├── tests/test_predict.py
├── requirements.txt
├── Dockerfile
└── .env.example
```

## 1. Setup (Windows / PowerShell)

```powershell
# from the churn-api folder
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If activation fails with *"running scripts is disabled on this system"*, PowerShell's
execution policy is blocking it — fix once with:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**macOS/Linux equivalent**, if you ever need it:
```bash
python -m venv venv && source venv/bin/activate && pip install -r requirements.txt
```

`models/churn_model.pkl` is already included — no extra step needed there.

## 2. Run it

```powershell
uvicorn app.main:app --reload
```

`--reload` restarts on code changes — drop it in production. You should see a
`Model loaded from models/churn_model.pkl...` log line; if you instead see a
`ModelLoadError`, the pkl isn't where `MODEL_PATH` expects it (default:
`models/churn_model.pkl`, relative to wherever you run uvicorn from).

Server comes up at `http://127.0.0.1:8000` — open that in a browser for the
actual UI. Interactive API docs (Swagger UI) are at **http://127.0.0.1:8000/docs**.

The frontend calls the API via the `API_BASE_URL` constant at the top of
`frontend/script.js` (defaults to `http://127.0.0.1:8000`) — change that one
line if you ever host the API somewhere else.

## 3. Try it

PowerShell:
```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/predict -Method Post `
  -ContentType "application/json" `
  -Body '{"tenure":2,"MonthlyCharges":95.0,"TotalCharges":190.0,"Contract":"Month-to-month","TechSupport":"No","OnlineSecurity":"No","InternetService":"Fiber optic"}'
```

curl (works in PowerShell too, or WSL/Git Bash):
```bash
curl -X POST http://127.0.0.1:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{"tenure":2,"MonthlyCharges":95.0,"TotalCharges":190.0,"Contract":"Month-to-month","TechSupport":"No","OnlineSecurity":"No","InternetService":"Fiber optic"}'
```

Response:
```json
{"label": "Churn", "churn": true, "churn_probability": 0.9433}
```

## 4. Run the tests

```powershell
pytest tests/ -v
```

4 tests: health check, a valid prediction, and two 422-validation cases
(bad enum value, missing field) — confirms bad input never reaches the model.

## 5. Docker (optional)

```bash
docker build -t churn-api .
docker run -p 8000:8000 churn-api
```

## API reference

### `POST /api/v1/predict`
| field | type | allowed values |
|---|---|---|
| `tenure` | int | 0–100 |
| `MonthlyCharges` | float | ≥ 0 |
| `TotalCharges` | float | ≥ 0 |
| `Contract` | string | `Month-to-month`, `One year`, `Two year` |
| `TechSupport` | string | `Yes`, `No`, `No internet service` |
| `OnlineSecurity` | string | `Yes`, `No`, `No internet service` |
| `InternetService` | string | `DSL`, `Fiber optic`, `No` |

Returns `{ "label": "Churn" | "No Churn", "churn": bool, "churn_probability": float }`.
Invalid values → `422` with a Pydantic error body, before the model ever runs.

### `GET /api/v1/health`
Returns `{ "status": "ok" | "degraded", "model_loaded": bool }` — check this
before wiring up a frontend or a load balancer health check.

## Notes / known limitations

- **Model size**: `churn_model.pkl` is ~50MB (300 trees, unlimited depth). Fine
  to run, but worth knowing if you're pushing this to GitHub (past 50MB, GitHub
  starts warning) or a free-tier host with an image-size cap. Ask if you want
  it shrunk — capping `max_depth` or lowering `n_estimators` in the notebook
  trades a little accuracy for a much smaller file.
- **scikit-learn version pinning matters**: the pkl was built with scikit-learn
  1.8.0 (pinned in `requirements.txt`). Loading a sklearn pickle with a
  different major/minor version can throw warnings or break outright — if you
  retrain locally, keep the installed version matching whatever loads the file.
- **Feature list is coupled to the notebook's top-8**: `model.py`'s
  `_to_feature_row` hardcodes how the 7 raw inputs become the 8 trained
  columns. If the notebook is re-run and a different top-8 comes out (e.g.
  `Contract_One year` instead of `Contract_Two year`), that function and
  `CustomerFeatures` need updating to match — they don't auto-sync with the pkl.
