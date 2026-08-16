// Point this at wherever the FastAPI backend is running. Same value works
// whether this page is opened directly (file://) or served by anything else,
// as long as the API's CORS settings allow this page's origin (the backend
// ships with allow_origins=["*"], so both work out of the box).
const API_BASE_URL = "http://127.0.0.1:8000";

const GAUGE_RADIUS = 85;
const GAUGE_CIRCUMFERENCE = 2 * Math.PI * GAUGE_RADIUS;

const els = {
  statusPill: document.getElementById("statusPill"),
  statusText: document.getElementById("statusText"),
  form: document.getElementById("predictForm"),
  btn: document.getElementById("predictBtn"),
  btnLabel: document.querySelector("#predictBtn .btn-label"),
  resultEmpty: document.getElementById("resultEmpty"),
  resultLoading: document.getElementById("resultLoading"),
  resultError: document.getElementById("resultError"),
  resultReady: document.getElementById("resultReady"),
  errorDetail: document.getElementById("errorDetail"),
  gaugeFill: document.getElementById("gaugeFill"),
  gaugeValue: document.getElementById("gaugeValue"),
  resultLabel: document.getElementById("resultLabel"),
  apiBaseFooter: document.getElementById("apiBaseFooter"),
};

const RESULT_STATES = [els.resultEmpty, els.resultLoading, els.resultError, els.resultReady];

function showResultState(target) {
  RESULT_STATES.forEach((el) => el.classList.toggle("is-visible", el === target));
}

function setStatus(state, label) {
  els.statusPill.dataset.state = state;
  els.statusText.textContent = label;
}

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/health`, { method: "GET" });
    if (!res.ok) throw new Error("unhealthy");
    const body = await res.json();
    setStatus(body.model_loaded ? "online" : "offline", body.model_loaded ? "API connected" : "Model not loaded");
  } catch {
    setStatus("offline", "API offline");
  }
}

function buildPayload() {
  return {
    tenure: Number(document.getElementById("tenure").value),
    MonthlyCharges: Number(document.getElementById("monthlyCharges").value),
    TotalCharges: Number(document.getElementById("totalCharges").value),
    Contract: document.getElementById("contract").value,
    TechSupport: document.getElementById("techSupport").value,
    OnlineSecurity: document.getElementById("onlineSecurity").value,
    InternetService: document.getElementById("internetService").value,
  };
}

function describeApiError(body) {
  if (!body || !body.detail) return "The API rejected the request.";
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) {
    return body.detail
      .map((e) => `${(e.loc || []).slice(-1)[0] ?? "field"}: ${e.msg}`)
      .join("; ");
  }
  return "The API rejected the request.";
}

function renderPrediction(result) {
  const pct = Math.round(result.churn_probability * 100);
  const isRisk = result.churn === true;

  showResultState(els.resultReady);

  // Reset to empty, force a reflow, then animate to the real value —
  // otherwise the browser can skip straight to the end state with no transition.
  els.gaugeFill.style.strokeDasharray = `${GAUGE_CIRCUMFERENCE} ${GAUGE_CIRCUMFERENCE}`;
  els.gaugeFill.style.strokeDashoffset = `${GAUGE_CIRCUMFERENCE}`;
  els.gaugeFill.classList.toggle("is-risk", isRisk);
  // eslint-disable-next-line no-unused-expressions
  els.gaugeFill.getBoundingClientRect(); // force reflow
  requestAnimationFrame(() => {
    const offset = GAUGE_CIRCUMFERENCE * (1 - result.churn_probability);
    els.gaugeFill.style.strokeDashoffset = `${offset}`;
  });

  els.gaugeValue.textContent = `${pct}%`;
  els.resultLabel.textContent = isRisk ? "Likely to churn" : "Likely to stay";
  els.resultLabel.classList.toggle("is-risk", isRisk);
  els.resultLabel.classList.toggle("is-safe", !isRisk);
}

async function handleSubmit(event) {
  event.preventDefault();

  els.btn.disabled = true;
  els.btn.classList.add("is-loading");
  els.btnLabel.textContent = "Predicting\u2026";
  showResultState(els.resultLoading);

  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });

    const body = await res.json().catch(() => null);

    if (!res.ok) {
      els.errorDetail.textContent = describeApiError(body);
      showResultState(els.resultError);
    } else {
      renderPrediction(body);
      setStatus("online", "API connected");
    }
  } catch {
    els.errorDetail.textContent = `Couldn't reach ${API_BASE_URL}. Make sure the FastAPI server is running (uvicorn app.main:app --reload).`;
    showResultState(els.resultError);
    setStatus("offline", "API offline");
  } finally {
    els.btn.disabled = false;
    els.btn.classList.remove("is-loading");
    els.btnLabel.textContent = "Predict risk";
  }
}

els.form.addEventListener("submit", handleSubmit);
els.apiBaseFooter.textContent = API_BASE_URL;
checkHealth();
