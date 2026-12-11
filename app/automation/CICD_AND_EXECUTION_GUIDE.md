# LabMetrica CI/CD, GitHub Configuration, Local Execution & Troubleshooting Guide

## 1. GitHub Repository Configuration

### A. GitHub Pages Setup
1. Open your repository on GitHub (`https://github.com/vishyakr/Biospec_Analyser`).
2. Go to **Settings → Pages**.
3. Under **Build and deployment → Source**, select **GitHub Actions**.
4. Under **Settings → Environments**, ensure the **`github-pages`** environment exists and allows deployments from branch `main`.

### B. GitHub Actions Permissions
Configured in [`.github/workflows/deploy-and-test.yml`](../../.github/workflows/deploy-and-test.yml):
- Repository-level default: `contents: read`, `pages: write`, `id-token: write`, `actions: read`.
- `verify-and-e2e` job elevates `contents: write` only to push `history.json` to the dedicated `results-history` orphan branch (never executed on pull requests or forks).

### C. Variables & Secrets (**Settings → Secrets and variables → Actions**)
**Variables (non-sensitive):**
- `BASE_URL`: `https://vishyakr.github.io/Biospec_Analyser/`
- `API_BASE_URL`: URL of your separately hosted Express backend (e.g., `https://labmetrica-api.onrender.com`). Leave empty for static-only mode (backend-dependent E2E tests will report `BLOCKED` cleanly rather than falsely passing).
- `WORKERS`: `4` (parallel `pytest-xdist` workers)

**Secrets (only if an approved OAuth test mechanism is configured):**
- `GOOGLE_TEST_USER`
- `GOOGLE_TEST_PASSWORD`

---

## 2. Separate Backend Hosting Requirement (Express API)

GitHub Pages only serves static files (`dist/`). The React app depends on `labmetrica-react/server/index.js` for:
- `/api/health`
- `/api/auth/config`, `/api/auth/session`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/google`
- `/api/ingredients`, `/api/ingredients/merge`
- `/api/stock`, `/api/stock/usage`

Deploy `labmetrica-react/server/index.js` on a Node.js host (Render, Railway, Fly.io, or Azure App Service) with:
- `PORT=3001` (or host-assigned `$PORT`)
- `FRONTEND_URL=https://vishyakr.github.io/Biospec_Analyser/`
- `CROSS_SITE_COOKIES=true` (enables `SameSite=None; Secure` for cross-origin session cookies from GitHub Pages over HTTPS)
- Optional: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`

---

## 3. Local Execution Guide (Windows PowerShell — Live URL Only)

> **Never target localhost or start a local dev server for Selenium E2E execution.**

### Prerequisites
- Python 3.12+ (`py --version`)
- Google Chrome (or Edge with `BROWSER=edge`)

### Setup & Run
```powershell
cd app/automation
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:BASE_URL = "https://vishyakr.github.io/Biospec_Analyser/"
$env:API_BASE_URL = ""   # Optional: set to live Express backend URL
$env:HEADLESS = "true"
$env:BROWSER = "chrome"  # or "edge" if Chrome is not installed locally
$env:WORKERS = "4"

# 1. Verify live deployment before Selenium
python utils/deployment_verifier.py --base-url "$env:BASE_URL" --api-base-url "$env:API_BASE_URL" --retries 3 --interval 5

# 2. Execute 470-case Selenium E2E suite in parallel
pytest -n $env:WORKERS --html="Test Results/HTML/pytest-raw.html" --self-contained-html

# 3. Generate JSON, HTML, Markdown, and Excel reports
python utils/report_generator.py
python utils/excel_generator.py
python utils/summary_generator.py
```

---

## 4. CI/CD Quality Gate Policy

Implemented in [`utils/quality_gate.py`](utils/quality_gate.py):
- Workflow **fails** if:
  1. Production build fails (`BUILD_STATUS=FAILED`).
  2. GitHub Pages deploy fails (`DEPLOY_STATUS=FAILED`).
  3. Live deployment verification fails (`VERIFY_STATUS=FAILED`).
  4. Zero tests were executed (`executed == 0`).
  5. Critical-priority failure rate exceeds **5.0%**.
  6. Overall executed pass percentage falls below **95.0%** (even if critical failures are <= 5.0%, the gate exits non-zero to enforce the 95% overall floor).
- `SKIPPED`, `BLOCKED`, and `NOT_APPLICABLE` tests are **excluded** from the executed denominator and reported separately.

---

## 5. Troubleshooting Guide

1. **GitHub Pages deployment failure:** Confirm **Settings → Pages → Source** is set to **GitHub Actions** and the `github-pages` environment has no branch protection rule blocking `main`.
2. **Incorrect Vite base path:** Ensure `VITE_BASE_PATH` matches `/<repo-name>/` (e.g., `/Biospec_Analyser/`). Wrong paths cause 404s on `dist/assets/*.js`.
3. **React routing 404 on refresh:** LabMetrica uses hash routes (`#/overview`, etc.) plus `public/404.html` redirection; confirm `dist/404.html` and `dist/.nojekyll` exist in the Pages artifact.
4. **Backend API unavailable:** Verify `API_BASE_URL` is set in Repository Variables and `/api/health` returns HTTP 200. Without it, backend-dependent tests are marked `BLOCKED`.
5. **CORS / cookie issues:** Ensure `server/index.js` is running with `CROSS_SITE_COOKIES=true` over HTTPS and `FRONTEND_URL` matches the GitHub Pages origin.
6. **Missing environment variables:** `validate_live_base_url()` fails immediately if `BASE_URL` is empty or points to `localhost`/`127.0.0.1`.
7. **Selenium browser startup failures / ChromeDriver issues:** Confirm `google-chrome` is installed (`browser-actions/setup-chrome@v1` in CI; locally use `BROWSER=edge` if only Edge is installed). Selenium 4.27+ manages matching drivers via Selenium Manager automatically.
8. **OAuth automation limitations:** Real Google OAuth login with MFA/anti-bot checks cannot be automated; `AUTH-029` marks this `BLOCKED` while allowlisted session and API auth contracts are verified cleanly.
9. **Element-not-found / Timeout errors:** Check `Test Results/Screenshots/` and `Test Results/Logs/` for exact DOM state and browser console errors at failure time.
10. **Test data contamination:** Destructive DB merge tests (`CRUD-036..040`, `UPL-019`) are marked `BLOCKED` unless an isolated disposable backend DB is provided; Stock Manager CRUD tests create uniquely timestamped reagents and clean them up in `finally`.
11. **Excel / Artifact upload failures:** Ensure `openpyxl` is installed and `actions/upload-artifact@v4` runs with `if: always()`.
12. **Historical results conflicts:** `history_manager.py` uses an isolated `results-history` orphan branch with `git pull --rebase` retries + job `concurrency` serialization.
