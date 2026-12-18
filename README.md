# LabMetrica — BioSpec Analyser

Laboratory chemical safety, formulation, compatibility, and reagent inventory management platform.

This repository contains **both** versions of the application along with full QA automation, baseline load testing, staged stress testing, and GitHub Actions CI/CD:

1. **Original Python Streamlit Application** (root `app.py`, `requirements.txt`, `ingredients.csv`) — preserved intact.
2. **Modernized React + Express Application** (`app/labmetrica-react/`) — React 18 + Vite frontend paired with a Node.js Express REST API.

---

## 1. Project Overview

LabMetrica provides interactive tools for chemical laboratory workflows:
- Allowlisted email authentication, admin role badges, and optional Google OAuth 2.0 integration.
- Master 96-ingredient catalog (`ingredients.csv` / `ingredients.json`) with hazard filtering and detailed safety profiles.
- Formulation Builder, Hazard Analysis, and Safety Report export.
- CSV Batch Dataset Upload & Merge (**Admin**).
- Quick Chemical Profiler, 5-Dimension Risk Heatmap, Reaction Predictor, and Lab Workflow checklists.
- Reagent Stock Manager (**Admin**) with persistent inventory, usage logging, low/critical threshold alerts, and CSV/TXT exports.
- Solubility, Dilution (`C₁V₁ = C₂V₂` & serial dilution), and Buffer (`Henderson–Hasselbalch`) Calculators.

---

## 2. Application Versions & Hosting Distinction

| Component | Location | Runtime / Hosting |
|---|---|---|
| **Original Streamlit App** | `app.py`, `requirements.txt`, `ingredients.csv` | Python / Streamlit (local or Streamlit Community Cloud) |
| **React + Vite Frontend** | `app/labmetrica-react/src/` | Local Vite dev server (`http://localhost:5173/`) or static build on **GitHub Pages** |
| **Express Backend API** | `app/labmetrica-react/server/index.js` | **Local Node.js server** (`http://localhost:3001/`) — *not hosted on GitHub Pages* |

> **Important:** GitHub Pages hosts **only** the static React frontend (`dist/`). The Express backend is **not** production-hosted by GitHub Actions; when `API_BASE_URL` is not configured, the GitHub Pages frontend runs in static offline/demo fallback mode, whereas local full-stack runs connect directly to `http://localhost:3001`.

---

## 3. Technology Stack

- **Original App:** Python, Streamlit (`streamlit[auth]>=1.45`), Authlib (`>=1.3.2`), Pandas, Plotly, NumPy
- **Frontend:** React `18.3.1`, Vite `6`, Lucide React, Hash Routing (`#/overview`, etc.)
- **Backend:** Node.js `22+`, Express `4.21.2`, `cors`, file-backed JSON/CSV persistence
- **Frontend Testing & Lint:** Vitest `2.1`, ESLint `9`
- **E2E Automation:** Python `3.12+`, Selenium WebDriver, Pytest, `pytest-xdist`, `pytest-html`, OpenPyXL
- **Load & Stress Testing:** Locust `2.47+`, `psutil`, Pandas, Matplotlib
- **CI/CD:** GitHub Actions, GitHub Pages

---

## 4. Project Directory Structure

```text
Biospec_Analyser/
├── .github/workflows/deploy-and-test.yml    # Build, test, GitHub Pages deploy & live E2E workflow
├── .gitignore
├── README.md
├── app.py                                   # Original Python Streamlit application (preserved)
├── requirements.txt                         # Original Streamlit dependencies (preserved)
├── ingredients.csv                          # Original 96-ingredient dataset (preserved)
├── convert.py                               # CSV -> JSON converter for ingredients.csv
├── ingredients.json                         # JSON copy of ingredients dataset
├── locustfile.py                            # Locust load script for original Streamlit app
└── app/
    ├── labmetrica-react/                    # React + Express application
    │   ├── .env.example                     # Environment variable template (no secrets)
    │   ├── eslint.config.js
    │   ├── index.html
    │   ├── package.json
    │   ├── package-lock.json
    │   ├── vite.config.js
    │   ├── public/                          # .nojekyll, 404.html (GitHub Pages SPA redirect)
    │   ├── server/
    │   │   ├── index.js                     # Express REST API + optional static dist server
    │   │   └── data/                        # ingredients.csv, ingredients.json
    │   ├── src/                             # Components, pages, charts, services, styles, utils, data
    │   └── tests/                           # Vitest unit & backend API tests
    ├── automation/                          # Selenium + Pytest E2E suite (470 registered cases)
    │   ├── CICD_AND_EXECUTION_GUIDE.md
    │   ├── conftest.py
    │   ├── pytest.ini
    │   ├── requirements.txt
    │   ├── config/settings.py
    │   ├── data/                            # test_case_registry.json, test_users.json, etc.
    │   ├── pages/                           # Page Object Model classes
    │   ├── tests/                           # 15 pytest modules + registry_loader.py
    │   ├── utils/                           # Driver factory, verifier, report/excel/summary/gate
    │   └── Test Results/                    # HTML, Excel, JSON, JUnit, Summary, failure artifacts
    ├── load-testing/                        # 100-VU baseline Locust suite + report & charts
    │   ├── locustfile.py
    │   ├── run_load_test.py
    │   ├── generate_report.py
    │   ├── requirements.txt
    │   ├── LOAD_TEST_REPORT.md
    │   └── *.png
    └── stress-testing/                      # 100->1,000 VU staged stress suite + report & charts
        ├── locustfile.py
        ├── run_stress_test.py
        ├── generate_stress_report.py
        ├── requirements.txt
        ├── STRESS_TEST_REPORT.md
        └── *.png
```

---

## 5. Installation & Setup

### Prerequisites
- **Node.js** `22+` and **npm**
- **Python** `3.12+`
- **Google Chrome** (for headless/headed Selenium execution)

### Install React + Express Dependencies
```bash
cd app/labmetrica-react
npm install
```
*(Optional: copy `app/labmetrica-react/.env.example` to `.env` to customize `PORT`, `CORS_ORIGINS`, `VITE_REQUIRE_BACKEND`, or optional Google OAuth settings.)*

### Install Original Streamlit Dependencies
```bash
pip install -r requirements.txt
```

---

## 6. Running the Applications

### React + Express Application (Recommended Local Full Stack)

**Start Express Backend** (port `3001`):
```powershell
cd app/labmetrica-react
node server/index.js
```

**Start React Frontend** (port `5173`, proxying `/api/*` to `http://localhost:3001`):
```powershell
cd app/labmetrica-react
$env:VITE_REQUIRE_BACKEND = "true"
npm.cmd run dev:client
```

**Or start both together:**
```powershell
cd app/labmetrica-react
$env:VITE_REQUIRE_BACKEND = "true"
npm.cmd run dev
```
*(On Windows PowerShell where `npm.ps1` script execution is restricted, use `npm.cmd`.)*

- **Frontend URL:** `http://localhost:5173/`
- **Backend URL:** `http://localhost:3001/` (`/api/health` returns `{"status":"ok","node":"BIO-01"}`)

**Run Frontend Lint, Unit/API Tests, and Production Build:**
```powershell
cd app/labmetrica-react
npm.cmd run lint
npm.cmd test
npm.cmd run build
```

### Original Python Streamlit Application
```bash
streamlit run app.py
```

---

## 7. Selenium E2E Test Execution (`app/automation/`)

With the Express backend (`http://localhost:3001`) and React frontend (`http://localhost:5173/`) running locally:

```powershell
cd app/automation
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:TEST_ENV = "local"
$env:BASE_URL = "http://localhost:5173/"
$env:API_BASE_URL = "http://localhost:3001"
$env:HEADLESS = "true"
$env:BROWSER = "chrome"

# 1. Verify frontend & backend readiness
python utils/deployment_verifier.py --base-url "$env:BASE_URL" --api-base-url "$env:API_BASE_URL" --allow-localhost --retries 3 --interval 2

# 2. Execute full Selenium suite (4 workers)
python -m pytest -n 4 --html="Test Results/HTML/pytest-raw.html" --self-contained-html --junitxml="Test Results/JSON/junit.xml"

# 3. Generate HTML, JSON, Excel, and Markdown summary reports
python utils/report_generator.py
python utils/excel_generator.py
python utils/summary_generator.py --results "Test Results/JSON/execution-results.json" --diagnostics "Test Results/JSON/deployment-diagnostics.json" --summary-out "Test Results/Summary/github-step-summary.md"
```

### Latest Verified Selenium Execution Results (Local Full Stack)

| Metric | Result |
|---|---:|
| Total Registered | 470 |
| Collected | 470 |
| Executed | 439 |
| Passed | 435 |
| Failed | 4 |
| Blocked | 8 |
| Not Applicable | 23 |
| Executed Pass Rate | **99.09%** |
| Critical Failure Rate | **0.0%** (`0 / 100`) |

**Reports Included in `app/automation/Test Results/`:**
- `HTML/execution-report.html`, `HTML/dashboard.html`, `HTML/pytest-raw.html`
- `Excel/Automation_Test_Report.xlsx`, `Excel/Failed_Test_Cases.xlsx`, `Excel/Passed_Test_Cases.xlsx`, `Excel/Summary_Report.xlsx`
- `JSON/execution-results.json`, `JSON/deployment-diagnostics.json`, `JSON/junit.xml`
- `Summary/summary.md`, `Summary/github-step-summary.md`
- Failure logs and screenshots for the 4 failed cases (`AUTH-031`, `AUTH-032`, `UI-028`, `REG-020`).

---

## Backend API Testing

**Status:** `PASS`

- **Test ID:** API-001
- **Test Name:** Backend Health Check Validation
- **Objective:** Verify that the LabMetrica Express backend is operational and returns the expected health information.
- **Endpoint:** `GET /api/health`
- **Testing Framework:** Pytest + Requests

### Test Results

| Validation | Expected Result | Actual Result |
|---|---|---|
| HTTP Status | 200 | 200 |
| JSON Response | Valid JSON | Valid JSON |
| Health Status | ok | ok |
| Node Identifier | BIO-01 | BIO-01 |
| Overall Result | PASS | PASS |

**Test Summary:**
- Total new test cases: 1
- Passed: 1
- Failed: 0
- Pass rate: 100%

### Execution Instructions

1. Start the Express backend (`node server/index.js` from `app/labmetrica-react`).
2. Navigate to the automation testing directory (`cd app/automation`).
3. Run:
   ```bash
   python -m pytest tests/test_api_health.py -v -s
   ```
4. The backend must be accessible on port `3001` (`http://localhost:3001`), unless `API_BASE_URL` is configured differently.

### Additional Information

- `API-001` is part of the existing pytest automation framework (`app/automation/tests/test_api_health.py`).
- It validates backend availability and the expected JSON health response.
- The test does not modify application functionality.
- GitHub Actions static-only execution may mark this test as blocked when no backend URL (`API_BASE_URL`) is configured.

---

## 8. Baseline Load Testing (`app/load-testing/`)

Simulates **100 concurrent virtual users** (`10 users/s` ramp, `60s` hold) against an isolated local Node.js Express server serving the built React SPA (`dist/`):

```bash
cd app/load-testing
pip install -r requirements.txt
python run_load_test.py
python generate_report.py
```

- **Measured Summary:** `3,104` total requests (`2,783` API requests), `46.78 API req/s` (`52.18` total req/s), `0` failures (`0.00%`), `2 ms` median / `6 ms` P95 latency.
- **Full Report & Charts:** [app/load-testing/LOAD_TEST_REPORT.md](app/load-testing/LOAD_TEST_REPORT.md)

---

## 9. Staged Stress Testing (`app/stress-testing/`)

Escalates concurrency across **100, 200, 300, 500, and 1,000 virtual users** (`2 minutes` hold per stage):

```bash
cd app/stress-testing
pip install -r requirements.txt
python run_stress_test.py
python generate_stress_report.py
```

- **Measured Summary:** Sustained up to `1,000` VUs at `442.31 API req/s` (`489.06` total req/s), `3 ms` P50 / `18 ms` P95 / `49 ms` P99 latency, and `0.00%` failures locally.
- **Full Report & Charts:** [app/stress-testing/STRESS_TEST_REPORT.md](app/stress-testing/STRESS_TEST_REPORT.md)

---

## 10. GitHub Actions CI/CD

[`.github/workflows/deploy-and-test.yml`](.github/workflows/deploy-and-test.yml) runs on pushes/PRs to `main` and manual dispatch:
1. **Build & Static Analysis:** Installs frontend deps (`npm ci`), builds production Vite bundle (`dist/`), validates no hardcoded `localhost` in `dist/`, runs ESLint (`npm run lint`) and Vitest (`npm test`).
2. **Deploy to GitHub Pages:** Publishes `app/labmetrica-react/dist` to GitHub Pages (`main` / `workflow_dispatch`).
3. **Verify & Live Selenium E2E:** Verifies live Pages assets + React mount (and `/api/health` if `vars.API_BASE_URL` is configured), executes parallel Selenium tests, generates HTML/Excel/JSON/Markdown reports, records history to `results-history`, and enforces the quality gate (`>= 95%` pass rate, `<= 5%` critical failure rate).

See [app/automation/CICD_AND_EXECUTION_GUIDE.md](app/automation/CICD_AND_EXECUTION_GUIDE.md) for GitHub Pages setup and optional external backend hosting variables (`BASE_URL`, `API_BASE_URL`, `WORKERS`, `GOOGLE_TEST_USER`, `GOOGLE_TEST_PASSWORD`).

---

## 11. Known Limitations & Blocked Tests

- **Blocked (`8` cases):**
  - `AUTH-026`, `AUTH-029`: Google OAuth redirect & interactive login require real OAuth credentials (`GOOGLE_TEST_USER` / `GOOGLE_TEST_PASSWORD` / configured OAuth app) and cannot bypass Google MFA/anti-bot checks.
  - `CRUD-036..040`, `UPL-019`: Backend CSV/DB merge mutations are blocked by default to avoid mutating shared `ingredients.csv` without an isolated disposable database.
- **Remaining 4 Selenium Failures (Test-Expectation Mismatches):**
  - `AUTH-031`, `AUTH-032`: HTML5 `<input type="email">` natively rejects spaces (`admin' OR '1'='1@evil.com`) and `<`/`>` (`<script>alert(1)</script>@x.com`) before form submission, whereas the test expects `.alert-banner--error`.
  - `UI-028`: Risk Heatmap substring lookup for `"Ethanol"` matches 4 compounds (`20` `.risk-bar-row`s total, `5` per card), whereas the test asserts `== 5` across the entire page.
  - `REG-020`: Both `app.py` and `calculations.js` score Formaldehyde as `66.2` (`Moderate risk`, `50–74.9`), whereas the test asserts `'High risk'`.
- **Static Hosting Scope:** GitHub Pages serves only the React static bundle; full backend persistence requires running Express locally or hosting `app/labmetrica-react/server/index.js` separately.
