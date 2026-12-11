import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import DATA_DIR  # noqa: E402


def make_case(
    test_id: str,
    category: str,
    module: str,
    test_name: str,
    priority: str,
    preconditions: str,
    steps: list[str],
    expected_result: str,
    default_status: str | None = None,
    unsupported_reason: str = "",
    params: dict | None = None,
) -> dict:
    return {
        "test_id": test_id,
        "category": category,
        "module": module,
        "test_name": test_name,
        "priority": priority,
        "preconditions": preconditions,
        "test_steps": steps,
        "expected_result": expected_result,
        "default_status": default_status,
        "unsupported_reason": unsupported_reason,
        "params": params or {},
    }


def build_registry() -> list[dict]:
    cases: list[dict] = []

    # 1. Authentication — 40 cases (AUTH-001..AUTH-040)
    auth_specs = [
        ("Login page renders Labmetrica branding and email input", "Critical", "login_render", {}),
        ("Login page displays Sign in submit button", "Critical", "login_submit_btn", {}),
        ("Login page displays allowlisted quick sign-in chips", "High", "login_chips", {}),
        ("Login page rejects empty email submission via HTML5 required", "High", "login_empty_email", {}),
        ("Login page rejects malformed email without @", "High", "login_malformed_email", {"email": "invalid-email"}),
        ("Login with allowlisted standard user vishyakr@gmail.com succeeds", "Critical", "login_valid", {"email": "vishyakr@gmail.com"}),
        ("Login with allowlisted admin user vishalk0062.sse@saveetha.com succeeds", "Critical", "login_valid", {"email": "vishalk0062.sse@saveetha.com"}),
        ("Login trims leading and trailing whitespace on valid email", "Medium", "login_valid", {"email": "  vishyakr@gmail.com  "}),
        ("Login is case-insensitive for allowlisted email", "Medium", "login_valid", {"email": "VISHYAKR@GMAIL.COM"}),
        ("Quick chip sign-in authenticates standard user immediately", "High", "login_chip_click", {"email": "vishyakr@gmail.com"}),
        ("Quick chip sign-in authenticates admin user immediately", "High", "login_chip_click", {"email": "vishalk0062.sse@saveetha.com"}),
        ("Unauthorized email displays access denied error banner", "Critical", "login_denied", {"email": "unauthorized@example.com"}),
        ("Unauthorized guest email cannot bypass login gate", "Critical", "login_denied", {"email": "guest@domain.org"}),
        ("Unauthorized domain email shows exact error text", "High", "login_denied", {"email": "tester@evil.com"}),
        ("Logout button signs user out and returns to Login page", "Critical", "logout_flow", {}),
        ("Session persists across browser page refresh after login", "Critical", "session_refresh", {}),
        ("Session remains cleared after logout and page refresh", "Critical", "logout_refresh", {}),
        ("Auth error query param ?auth_error=unauthorized displays error", "High", "auth_error_query", {}),
        ("Google OAuth button appears only when backend OAuth is configured", "Medium", "oauth_btn_visibility", {}),
        ("API GET /api/auth/config returns valid JSON config when backend configured", "High", "api_auth_config", {"requires_backend": True}),
        ("API GET /api/auth/session returns authenticated=false before login", "High", "api_auth_anon", {"requires_backend": True}),
        ("API POST /api/auth/login returns 400 when email is omitted", "High", "api_auth_missing_email", {"requires_backend": True}),
        ("API POST /api/auth/login returns 403 for non-allowlisted email", "Critical", "api_auth_forbidden", {"requires_backend": True}),
        ("API POST /api/auth/login sets HttpOnly cookie for valid user", "Critical", "api_auth_cookie", {"requires_backend": True}),
        ("API POST /api/auth/logout clears session cookie cleanly", "High", "api_auth_logout", {"requires_backend": True}),
        ("Google OAuth redirect initiates accounts.google.com flow when configured", "Medium", "oauth_redirect", {"requires_oauth": True}),
        ("Google OAuth callback rejects missing state parameter with 400", "High", "oauth_bad_state", {"requires_backend": True}),
        ("Google OAuth callback rejects forged state token", "High", "oauth_forged_state", {"requires_backend": True}),
        ("Google OAuth interactive credential flow (cannot bypass Google MFA/anti-bot)", "Medium", "oauth_interactive", {"default_status": "BLOCKED", "reason": "Google OAuth interactive login cannot bypass Google security controls without dedicated test OAuth bypass."}),
        ("Login error banner clears on subsequent valid email attempt", "Medium", "login_error_recovery", {}),
        ("Login form prevents SQL-injection string in email input", "High", "login_denied", {"email": "admin' OR '1'='1@evil.com"}),
        ("Login form prevents XSS payload in email input", "High", "login_denied", {"email": "<script>alert(1)</script>@x.com"}),
        ("Authenticated user email appears in sidebar footer", "Medium", "sidebar_user_email", {}),
        ("Sidebar status shows ONLINE when backend connected or LOCAL MODE otherwise", "Medium", "sidebar_status", {}),
        ("Self-service user registration is not supported in LabMetrica", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "LabMetrica restricts access to an allowlist / Google OAuth; no self-registration feature exists."}),
        ("Password reset flow is not applicable (passwordless email/OAuth)", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "No password-based authentication or reset workflow exists in LabMetrica."}),
        ("Forgot password link check is not applicable", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "Authentication does not use local passwords."}),
        ("Two-factor TOTP enrollment is not applicable (managed by Google OAuth)", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "MFA is delegated to Google OAuth provider."}),
        ("Remember-me checkbox persistence is not applicable", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "No remember-me checkbox exists on LoginPage."}),
        ("Account deletion self-service is not applicable", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "Users cannot self-delete accounts in LabMetrica."}),
    ]
    for i, (name, prio, kind, params) in enumerate(auth_specs, 1):
        cases.append(make_case(
            f"AUTH-{i:03d}", "Authentication", "Authentication", name, prio,
            "Live BASE_URL accessible", [f"Execute authentication check '{kind}'"],
            name, params.get("default_status"), params.get("reason", ""), {"kind": kind, **params}
        ))

    # 2. Authorization — 40 cases (AUTHZ-001..AUTHZ-040)
    admin_pages = ["Overview", "Ingredients", "Formulation Builder", "Analysis", "Datasets", "Quick Profiler", "Risk Heatmap", "Reaction Predictor", "Lab Workflow", "Stock Manager", "Solubility Calculator", "Dilution Calculator", "Buffer Calculator"]
    for i in range(1, 41):
        if i <= 13:
            page = admin_pages[i - 1]
            cases.append(make_case(
                f"AUTHZ-{i:03d}", "Authorization", "Authorization",
                f"Allowlisted standard user can access {page}", "High",
                "Signed in as vishyakr@gmail.com", [f"Navigate to {page}"],
                f"{page} renders cleanly for allowlisted user", params={"kind": "std_page", "page": page}
            ))
        elif i <= 26:
            page = admin_pages[i - 14]
            cases.append(make_case(
                f"AUTHZ-{i:03d}", "Authorization", "Authorization",
                f"Allowlisted admin user can access {page}", "High",
                "Signed in as vishalk0062.sse@saveetha.com", [f"Navigate to {page}"],
                f"{page} renders cleanly for admin user", params={"kind": "admin_page", "page": page}
            ))
        elif i == 27:
            cases.append(make_case(
                "AUTHZ-027", "Authorization", "Authorization",
                "Admin user sees ADMIN badge on Stock Manager nav item", "Critical",
                "Signed in as admin", ["Inspect sidebar nav item Stock Manager"],
                "ADMIN badge visible on Stock Manager", params={"kind": "admin_badge", "page": "Stock Manager"}
            ))
        elif i == 28:
            cases.append(make_case(
                "AUTHZ-028", "Authorization", "Authorization",
                "Admin user sees ADMIN badge on Datasets nav item", "Critical",
                "Signed in as admin", ["Inspect sidebar nav item Datasets"],
                "ADMIN badge visible on Datasets", params={"kind": "admin_badge", "page": "Datasets"}
            ))
        elif i == 29:
            cases.append(make_case(
                "AUTHZ-029", "Authorization", "Authorization",
                "Standard user does not see ADMIN badge on Stock Manager", "Critical",
                "Signed in as vishyakr@gmail.com", ["Inspect sidebar nav item Stock Manager"],
                "No ADMIN badge rendered for non-admin user", params={"kind": "no_admin_badge", "page": "Stock Manager"}
            ))
        elif i == 30:
            cases.append(make_case(
                "AUTHZ-030", "Authorization", "Authorization",
                "Standard user does not see ADMIN badge on Datasets", "Critical",
                "Signed in as vishyakr@gmail.com", ["Inspect sidebar nav item Datasets"],
                "No ADMIN badge rendered for non-admin user", params={"kind": "no_admin_badge", "page": "Datasets"}
            ))
        elif i <= 35:
            unauth_emails = ["rogue@evil.com", "anon@test.org", "blocked@domain.net", "fake@gmail.com", "null@user.io"]
            em = unauth_emails[i - 31]
            cases.append(make_case(
                f"AUTHZ-{i:03d}", "Authorization", "Authorization",
                f"Non-allowlisted email {em} is denied application access", "Critical",
                "On Login page", [f"Submit {em}"],
                "Access denied error displayed and main app remains hidden",
                params={"kind": "deny_email", "email": em}
            ))
        else:
            na_reasons = [
                "Custom RBAC role creation UI does not exist (roles are fixed ADMINS set).",
                "Multi-tenant organization switching does not exist in LabMetrica.",
                "Per-ingredient ACL editing is not implemented in LabMetrica.",
                "API bearer token / API key generation page does not exist.",
                "Audit trail user impersonation feature does not exist.",
            ]
            cases.append(make_case(
                f"AUTHZ-{i:03d}", "Authorization", "Authorization",
                f"Unsupported authorization check #{i - 35}", "Low",
                "N/A", ["Check feature presence"], "Marked NOT_APPLICABLE",
                default_status="NOT_APPLICABLE", unsupported_reason=na_reasons[i - 36], params={"kind": "na"}
            ))

    # 3. Navigation — 30 cases (NAV-001..NAV-030)
    for i, page in enumerate(admin_pages, 1):
        slug = page.lower().replace(" ", "-")
        cases.append(make_case(
            f"NAV-{i:03d}", "Navigation", page,
            f"Sidebar click navigates to {page} and marks active state", "Critical",
            "Authenticated", [f"Click sidebar '{page}'"], f"Active nav is '{page}' and hash is #/{slug}",
            params={"kind": "sidebar_nav", "page": page, "slug": slug}
        ))
    for idx, page in enumerate(admin_pages[:10], 14):
        slug = page.lower().replace(" ", "-")
        cases.append(make_case(
            f"NAV-{idx:03d}", "Navigation", page,
            f"Direct hash route #/{slug} loads {page} and survives refresh", "High",
            "Authenticated", [f"Open #/{slug}", "Refresh browser"], f"{page} stays active after refresh",
            params={"kind": "direct_hash_refresh", "page": page, "slug": slug}
        ))
    extra_nav = [
        ("NAV-024", "Browser Back button returns from Buffer Calculator to Overview", "High", "back_forward", {}),
        ("NAV-025", "Browser Forward button restores Buffer Calculator after Back", "High", "back_forward_fwd", {}),
        ("NAV-026", "Unknown hash route #/nonexistent displays Page Not Found view", "High", "unknown_route", {"slug": "nonexistent-route"}),
        ("NAV-027", "Return to Overview button recovers from Page Not Found", "Medium", "recover_unknown", {}),
        ("NAV-028", "Unknown subpath /missing-page redirects cleanly via 404.html", "Medium", "subpath_404", {}),
        ("NAV-029", "Sidebar quick action 'Add ingredient' displays coming soon banner", "Medium", "quick_action", {}),
        ("NAV-030", "Sidebar shows LABMETRICA ANALYSER V0.1 header and NODE BIO-01", "Low", "sidebar_meta", {}),
    ]
    for tid, name, prio, kind, prms in extra_nav:
        cases.append(make_case(
            tid, "Navigation", "Navigation", name, prio, "Authenticated", [name], name,
            params={"kind": kind, **prms}
        ))

    # 4. UI Validation — 50 cases (UI-001..UI-050)
    ui_specs = [
        ("Overview displays Labmetrica heading and search bar", "Overview", "Critical", "overview_basics", {}),
        ("Overview displays 6 hazard filter buttons (ALL..UNKNOWN)", "Overview", "High", "overview_filters", {}),
        ("Overview displays 4 KPI metric cards", "Overview", "High", "overview_metrics", {}),
        ("Overview renders 3 SVG distribution charts", "Overview", "High", "overview_charts", {}),
        ("Overview displays 96 ingredient rows by default", "Overview", "Critical", "overview_table_96", {}),
        ("Overview hazard filter DANGER filters table rows accurately", "Overview", "High", "overview_filter_danger", {}),
        ("Overview hazard filter SAFE filters table rows accurately", "Overview", "High", "overview_filter_safe", {}),
        ("Overview hazard filter WARNING filters table rows accurately", "Overview", "Medium", "overview_filter_warning", {}),
        ("Overview hazard filter INFO filters table rows accurately", "Overview", "Medium", "overview_filter_info", {}),
        ("Overview hazard filter ALL restores all 96 rows", "Overview", "High", "overview_filter_all", {}),
        ("Ingredients page renders heading, search, and select dropdown", "Ingredients", "High", "ing_basics", {}),
        ("Ingredients page renders formula code block and hazard badge", "Ingredients", "High", "ing_hero", {}),
        ("Ingredients page displays 5 metric cards (MW, pH, Qty, Purity, CAS)", "Ingredients", "High", "ing_metrics", {}),
        ("Ingredients page displays Safety Notes list and BioSpec caption", "Ingredients", "Medium", "ing_notes", {}),
        ("Formulation Builder renders selector, amount, unit, and Add button", "Formulation Builder", "High", "form_ui", {}),
        ("Formulation Builder displays empty info banner before items added", "Formulation Builder", "Medium", "form_empty", {}),
        ("Formulation Builder renders summary metrics and risk banner after add", "Formulation Builder", "High", "form_populated", {}),
        ("Analysis page renders hazard multiselect and ingredient multiselect", "Analysis", "High", "analysis_ui", {}),
        ("Analysis page displays 3 summary metrics and CSV/TXT download buttons", "Analysis", "High", "analysis_summary", {}),
        ("Datasets page renders required CSV schema code block and template button", "Datasets", "High", "datasets_ui", {}),
        ("Datasets page renders CSV file drop zone", "Datasets", "Medium", "datasets_dropzone", {}),
        ("Quick Profiler renders empty hero prompt before search", "Quick Profiler", "Medium", "profiler_empty", {}),
        ("Quick Profiler renders styled safety card on matching query", "Quick Profiler", "High", "profiler_card", {}),
        ("Quick Profiler renders error banner and tip when no ingredient matches", "Quick Profiler", "Medium", "profiler_no_match", {}),
        ("Risk Heatmap renders Full Heatmap and Ingredient Lookup tabs", "Risk Heatmap", "High", "heatmap_tabs", {}),
        ("Risk Heatmap renders 5-dimension heatmap table and colorbar legend", "Risk Heatmap", "High", "heatmap_table", {}),
        ("Risk Heatmap Top N slider defaults to 30 rows", "Risk Heatmap", "Medium", "heatmap_topn", {}),
        ("Risk Heatmap Lookup tab renders 5 horizontal progress bars per match", "Risk Heatmap", "High", "heatmap_lookup_bars", {}),
        ("Reaction Predictor renders empty prompt when fewer than 2 selected", "Reaction Predictor", "Medium", "rxn_empty", {}),
        ("Reaction Predictor renders Combined Hazard Level banner for 2+ selected", "Reaction Predictor", "High", "rxn_banner", {}),
        ("Reaction Predictor renders Known Reactions card with equation and warning", "Reaction Predictor", "High", "rxn_card", {}),
        ("Reaction Predictor renders Compatibility Notes for unreactive pairs", "Reaction Predictor", "Medium", "rxn_compat", {}),
        ("Lab Workflow renders empty prompt before ingredient selection", "Lab Workflow", "Medium", "wf_empty", {}),
        ("Lab Workflow renders PPE alert and 6 interactive checklist checkboxes", "Lab Workflow", "High", "wf_checklist", {}),
        ("Lab Workflow renders numbered Safe Handling Order cards", "Lab Workflow", "High", "wf_order", {}),
        ("Lab Workflow renders Equipment Needed and Disposal Guidelines cards", "Lab Workflow", "High", "wf_eq_disp", {}),
        ("Stock Manager renders 4 KPI cards and status alert banner", "Stock Manager", "High", "stock_kpis", {}),
        ("Stock Manager renders 5 tabs (Inventory, Add/Edit, Log Usage, Usage Log, Export)", "Stock Manager", "High", "stock_tabs", {}),
        ("Stock Manager Inventory tab renders Stock Level Visualisation SVG chart", "Stock Manager", "High", "stock_chart", {}),
        ("Stock Manager Usage Log tab shows info message when log is empty", "Stock Manager", "Medium", "stock_empty_log", {}),
        ("Solubility Calculator renders library toggle, MW, purity, conc, vol inputs", "Solubility Calculator", "High", "sol_ui", {}),
        ("Solubility Calculator renders 3 result metrics and solubility status banner", "Solubility Calculator", "High", "sol_results", {}),
        ("Solubility Calculator renders Preparation note for molar units", "Solubility Calculator", "Medium", "sol_prep_note", {}),
        ("Dilution Calculator renders Simple and Serial mode tabs", "Dilution Calculator", "High", "dil_tabs", {}),
        ("Dilution Calculator Simple mode renders Stock and Working subpanels", "Dilution Calculator", "Medium", "dil_panels", {}),
        ("Dilution Calculator Serial mode renders table and log-scale SVG chart", "Dilution Calculator", "High", "dil_serial_ui", {}),
        ("Buffer Calculator renders system dropdown, pH slider, conc, vol inputs", "Buffer Calculator", "High", "buf_ui", {}),
        ("Buffer Calculator renders Acid and Base component cards", "Buffer Calculator", "High", "buf_cards", {}),
        ("Buffer Calculator renders 6-step Preparation Protocol and pH curve SVG", "Buffer Calculator", "High", "buf_curve", {}),
        ("Document page title is 'Labmetrica — BioSpec Analyser'", "Overview", "Low", "doc_title", {}),
    ]
    for i, (name, mod, prio, kind, prms) in enumerate(ui_specs, 1):
        cases.append(make_case(
            f"UI-{i:03d}", "UI Validation", mod, name, prio, "Authenticated", [f"Verify UI on {mod}"], name,
            params={"kind": kind, **prms}
        ))

    # 5. Forms — 50 cases (FORM-001..FORM-050)
    form_specs = [
        ("Overview search filters by ingredient name 'Ethanol'", "Overview", "High", "ov_search", {"q": "Ethanol", "min_rows": 1}),
        ("Overview search filters by formula 'CHCl3'", "Overview", "High", "ov_search", {"q": "CHCl3", "min_rows": 1}),
        ("Overview search filters by CAS '26628-22-8'", "Overview", "High", "ov_search", {"q": "26628-22-8", "min_rows": 1}),
        ("Overview search combined with SAFE filter narrows results", "Overview", "Medium", "ov_search_haz", {"q": "Glucose", "haz": "SAFE"}),
        ("Ingredients search filters dropdown options by CAS '64-17-5'", "Ingredients", "High", "ing_search", {"q": "64-17-5", "expected": "Ethanol"}),
        ("Ingredients dropdown selection updates detail profile to Sodium Azide", "Ingredients", "High", "ing_select", {"name": "Sodium Azide"}),
        ("Ingredients dropdown selection updates detail profile to BSA", "Ingredients", "Medium", "ing_select", {"name": "Bovine Serum Albumin"}),
        ("Formulation Builder submits Ethanol 50 ml", "Formulation Builder", "Critical", "form_add", {"name": "Ethanol", "amt": 50, "unit": "ml"}),
        ("Formulation Builder submits Tris Buffer 1.2 g", "Formulation Builder", "High", "form_add", {"name": "Tris Buffer", "amt": 1.2, "unit": "g"}),
        ("Formulation Builder supports unit mg", "Formulation Builder", "Medium", "form_add", {"name": "Glycerol", "amt": 250, "unit": "mg"}),
        ("Formulation Builder supports unit µl", "Formulation Builder", "Medium", "form_add", {"name": "Triton X-100", "amt": 100, "unit": "µl"}),
        ("Formulation Builder supports unit %w/v", "Formulation Builder", "Medium", "form_add", {"name": "Sucrose", "amt": 10, "unit": "%w/v"}),
        ("Analysis picking specific ingredient narrows preview row count to 1", "Analysis", "High", "analysis_pick", {"name": "Ethanol"}),
        ("Analysis picking two ingredients narrows preview row count to 2", "Analysis", "Medium", "analysis_pick2", {"names": ["Ethanol", "Glycerol"]}),
        ("Quick Profiler searches 'Sodium' and returns multiple cards", "Quick Profiler", "High", "prof_search", {"q": "Sodium", "min_cards": 5}),
        ("Quick Profiler searches 'Chloroform' and displays DANGER badge", "Quick Profiler", "High", "prof_search_exact", {"q": "Chloroform"}),
        ("Risk Heatmap Lookup searches 'Hydrochloric Acid'", "Risk Heatmap", "High", "hm_lookup", {"q": "Hydrochloric Acid"}),
        ("Risk Heatmap Top N slider updates displayed heatmap rows to 10", "Risk Heatmap", "High", "hm_topn", {"n": 10}),
        ("Reaction Predictor selects Hydrochloric Acid + Sodium Hydroxide", "Reaction Predictor", "Critical", "rxn_pair", {"a": "Hydrochloric Acid", "b": "Sodium Hydroxide"}),
        ("Reaction Predictor selects Citric Acid + Sodium Bicarbonate", "Reaction Predictor", "High", "rxn_pair", {"a": "Citric Acid", "b": "Sodium Bicarbonate"}),
        ("Lab Workflow selects Ethanol + Chloroform and checks first item", "Lab Workflow", "High", "wf_select", {"names": ["Ethanol", "Chloroform"]}),
        ("Stock Manager form pre-fills Reagent name when picked from library", "Stock Manager", "High", "sm_prefill", {"name": "Glucose"}),
        ("Stock Manager form clears pre-fill when switched back to manual", "Stock Manager", "Medium", "sm_manual", {}),
        ("Solubility Calculator auto-fills MW & purity on Sodium Chloride pick", "Solubility Calculator", "Critical", "sol_pick", {"name": "Sodium Chloride", "mw": "58.44"}),
        ("Solubility Calculator auto-fills MW & purity on Sucrose pick", "Solubility Calculator", "High", "sol_pick", {"name": "Sucrose", "mw": "342.3"}),
        ("Solubility Calculator manual mode resets MW=180.16 and Purity=100", "Solubility Calculator", "High", "sol_manual", {}),
        ("Solubility Calculator computes mM unit properly", "Solubility Calculator", "High", "sol_unit", {"unit": "mM"}),
        ("Solubility Calculator computes µM unit properly", "Solubility Calculator", "Medium", "sol_unit", {"unit": "µM"}),
        ("Solubility Calculator computes nM unit properly", "Solubility Calculator", "Medium", "sol_unit", {"unit": "nM"}),
        ("Solubility Calculator computes mg/mL unit properly", "Solubility Calculator", "High", "sol_unit", {"unit": "mg/mL"}),
        ("Solubility Calculator computes µg/mL unit properly", "Solubility Calculator", "Medium", "sol_unit", {"unit": "µg/mL"}),
        ("Solubility Calculator computes %w/v unit properly", "Solubility Calculator", "High", "sol_unit", {"unit": "%w/v"}),
        ("Solubility Calculator supports volume unit L", "Solubility Calculator", "Medium", "sol_vol_unit", {"unit": "L"}),
        ("Solubility Calculator supports volume unit µL", "Solubility Calculator", "Medium", "sol_vol_unit", {"unit": "µL"}),
        ("Dilution Simple mode solves V1 for M to mM conversion", "Dilution Calculator", "Critical", "dil_solve", {"c1": 10, "c1u": "M", "c2": 1, "c2u": "mM", "v2": 100}),
        ("Dilution Simple mode solves V1 for mg/mL to µg/mL conversion", "Dilution Calculator", "High", "dil_solve", {"c1": 10, "c1u": "mg/mL", "c2": 100, "c2u": "µg/mL", "v2": 50}),
        ("Dilution Simple mode verification mode triggers when V1 > 0", "Dilution Calculator", "High", "dil_verify", {}),
        ("Dilution Serial mode switches factor to 1:10 and updates table", "Dilution Calculator", "High", "dil_serial_factor", {"factor": "1:10", "steps": 5}),
        ("Dilution Serial mode supports Custom factor 2.5", "Dilution Calculator", "High", "dil_serial_custom", {"custom": 2.5, "steps": 4}),
        ("Dilution Serial mode slider updates rows from 2 to 12", "Dilution Calculator", "Medium", "dil_serial_steps", {"steps": 10}),
        ("Buffer Calculator selects Acetate system and updates pKa to 4.76", "Buffer Calculator", "Critical", "buf_sys", {"sys": "Acetate (pH 3.6 – 5.6)", "pka": "4.76"}),
        ("Buffer Calculator selects Phosphate system and updates pKa to 7.20", "Buffer Calculator", "High", "buf_sys", {"sys": "Phosphate (pH 5.8 – 8.0)", "pka": "7.20"}),
        ("Buffer Calculator selects Citrate system and updates pKa to 3.13", "Buffer Calculator", "Medium", "buf_sys", {"sys": "Citrate (pH 3.0 – 6.2)", "pka": "3.13"}),
        ("Buffer Calculator selects Tris-HCl system and updates pKa to 8.06", "Buffer Calculator", "High", "buf_sys", {"sys": "Tris-HCl (pH 7.0 – 9.0)", "pka": "8.06"}),
        ("Buffer Calculator selects Carbonate system and updates pKa to 10.33", "Buffer Calculator", "Medium", "buf_sys", {"sys": "Carbonate (pH 9.2 – 10.8)", "pka": "10.33"}),
        ("Buffer Calculator selects Borate system and updates pKa to 9.24", "Buffer Calculator", "Medium", "buf_sys", {"sys": "Borate (pH 8.5 – 10.0)", "pka": "9.24"}),
        ("Buffer Calculator selects HEPES system and updates pKa to 7.55", "Buffer Calculator", "High", "buf_sys", {"sys": "HEPES (pH 6.8 – 8.2)", "pka": "7.55"}),
        ("Buffer Calculator selects MES system and updates pKa to 6.15", "Buffer Calculator", "Medium", "buf_sys", {"sys": "MES (pH 5.5 – 6.7)", "pka": "6.15"}),
        ("Buffer Calculator selects MOPS system and updates pKa to 7.20", "Buffer Calculator", "Medium", "buf_sys", {"sys": "MOPS (pH 6.5 – 7.9)", "pka": "7.20"}),
        ("Buffer Calculator updates component masses when concentration & volume double", "Buffer Calculator", "High", "buf_scale", {}),
    ]
    for i, (name, mod, prio, kind, prms) in enumerate(form_specs, 1):
        cases.append(make_case(
            f"FORM-{i:03d}", "Forms", mod, name, prio, "Authenticated", [f"Interact with form on {mod}"], name,
            params={"kind": kind, **prms}
        ))

    # 6. CRUD Operations — 50 cases (CRUD-001..CRUD-050)
    for i in range(1, 51):
        if i <= 10:
            item_names = ["Ethanol", "Glycerol", "Tris Buffer", "Glucose", "Sucrose", "Mannitol", "HEPES", "EDTA", "Urea", "Acetone"]
            nm = item_names[i - 1]
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "Formulation Builder",
                f"Create formulation row with {nm} and read summary", "High",
                "On Formulation Builder", [f"Add {nm}", "Verify table row and summary metrics"],
                f"{nm} row appears in Formulation table", params={"kind": "form_create", "name": nm}
            ))
        elif i <= 15:
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "Formulation Builder",
                f"Clear formulation deletes all added items (batch #{i - 10})", "High",
                "Formulation has items", ["Click Clear formulation"], "Formulation list becomes empty",
                params={"kind": "form_clear", "count": i - 10}
            ))
        elif i <= 25:
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "Stock Manager",
                f"Backend Stock Manager create/read reagent test #{i - 15}", "Critical",
                "Live API_BASE_URL configured", ["Create isolated E2E test reagent", "Verify inventory row", "Cleanup test reagent"],
                "Test reagent created, verified, and removed cleanly",
                params={"kind": "stock_create_cleanup", "suffix": i - 15, "requires_backend": True}
            ))
        elif i <= 35:
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "Stock Manager",
                f"Backend Stock Manager deduct usage & verify Usage Log #{i - 25}", "Critical",
                "Live API_BASE_URL configured", ["Create test reagent", "Log usage deduction", "Verify remaining stock & log", "Cleanup"],
                "Stock deducted and usage log recorded accurately",
                params={"kind": "stock_usage_cleanup", "suffix": i - 25, "requires_backend": True}
            ))
        elif i <= 40:
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "Datasets",
                f"Backend Datasets CSV merge deduplication check #{i - 35}", "High",
                "Live API_BASE_URL configured & non-destructive test isolation", ["Attempt duplicate merge check"],
                "Blocked when no isolated disposable backend DB is configured to protect production data",
                default_status="BLOCKED",
                unsupported_reason="Merging into main ingredients DB mutates shared server files; requires isolated test DB environment.",
                params={"kind": "blocked_db_mutation"}
            ))
        else:
            na_crud = [
                "Inline edit of master ingredient MW/pH on Overview is not supported.",
                "Deleting master ingredients from Overview table is not supported.",
                "Inline edit of single Formulation Builder row quantity is not supported (only Add & Clear all).",
                "Deleting individual rows from Formulation Builder table is not supported.",
                "Editing existing Stock Manager reagent lot/expiry/threshold after creation is not supported in UI.",
                "Deleting individual rows from Stock Manager Usage Log is not supported (only Clear usage log).",
                "Renaming an existing Stock Manager reagent is not supported.",
                "Creating custom buffer systems in Buffer Calculator is not supported.",
                "Editing Reaction Predictor database entries via UI is not supported.",
                "Editing Quick Profiler usage descriptions via UI is not supported.",
            ]
            cases.append(make_case(
                f"CRUD-{i:03d}", "CRUD Operations", "CRUD Operations",
                f"Unsupported CRUD behavior #{i - 40}", "Low",
                "N/A", ["Inspect module capabilities"], "Marked NOT_APPLICABLE",
                default_status="NOT_APPLICABLE", unsupported_reason=na_crud[i - 41], params={"kind": "na"}
            ))

    # 7. Input Validation — 40 cases (VAL-001..VAL-040)
    val_specs = [
        ("Formulation amount clamps negative input to >= 0.1", "Formulation Builder", "High", "form_min", {"val": "-5"}),
        ("Formulation amount clamps zero input to >= 0.1", "Formulation Builder", "High", "form_min", {"val": "0"}),
        ("Solubility MW clamps zero/negative input to >= 1", "Solubility Calculator", "High", "sol_mw_clamp", {"val": "0"}),
        ("Solubility MW handles very large protein MW (120000)", "Solubility Calculator", "Medium", "sol_mw_large", {"val": "120000"}),
        ("Solubility Purity clamps > 100 down to 100", "Solubility Calculator", "High", "sol_purity_max", {"val": "150"}),
        ("Solubility Purity clamps <= 0 up to 1", "Solubility Calculator", "High", "sol_purity_min", {"val": "-10"}),
        ("Solubility Concentration clamps <= 0 up to 0.0001", "Solubility Calculator", "High", "sol_conc_min", {"val": "0"}),
        ("Solubility Volume clamps <= 0 up to 0.001", "Solubility Calculator", "High", "sol_vol_min", {"val": "0"}),
        ("Solubility handles decimal precision 0.0005 M accurately", "Solubility Calculator", "Medium", "sol_decimal", {"val": "0.0005"}),
        ("Dilution C1 clamps negative value to 0", "Dilution Calculator", "High", "dil_c1_neg", {"val": "-5"}),
        ("Dilution C2 > C1 displays concentration error banner", "Dilution Calculator", "Critical", "dil_c2_gt_c1", {}),
        ("Dilution V1=0 with C1=0 shows guidance prompt instead of NaN", "Dilution Calculator", "High", "dil_zero_c1", {}),
        ("Dilution V2=0 shows guidance prompt without dividing by zero", "Dilution Calculator", "Critical", "dil_zero_v2", {}),
        ("Dilution Serial steps clamps below 2", "Dilution Calculator", "Medium", "dil_steps_min", {"val": "1"}),
        ("Dilution Serial steps clamps above 12", "Dilution Calculator", "Medium", "dil_steps_max", {"val": "20"}),
        ("Dilution Serial volume per tube clamps <= 0 to 0.01", "Dilution Calculator", "High", "dil_vol_min", {"val": "0"}),
        ("Dilution Serial Custom factor clamps <= 1 to 1.01", "Dilution Calculator", "High", "dil_custom_min", {"val": "0.5"}),
        ("Buffer conc clamps < 1 mM up to 1", "Buffer Calculator", "High", "buf_conc_min", {"val": "0"}),
        ("Buffer conc clamps > 2000 mM down to 2000", "Buffer Calculator", "High", "buf_conc_max", {"val": "5000"}),
        ("Buffer volume clamps < 1 mL up to 1", "Buffer Calculator", "High", "buf_vol_min", {"val": "0"}),
        ("Buffer volume clamps > 5000 mL down to 5000", "Buffer Calculator", "High", "buf_vol_max", {"val": "99999"}),
        ("Buffer pH outside pKa +/- 1 displays low capacity warning", "Buffer Calculator", "Critical", "buf_low_cap", {}),
        ("Buffer pH within pKa +/- 1 displays good capacity success", "Buffer Calculator", "Critical", "buf_good_cap", {}),
        ("Stock Manager Add blank reagent name shows required error", "Stock Manager", "Critical", "sm_blank_name", {}),
        ("Stock Manager Add negative quantity clamps to 0", "Stock Manager", "High", "sm_neg_stock", {}),
        ("Stock Manager Add negative threshold clamps to 0", "Stock Manager", "High", "sm_neg_thresh", {}),
        ("Stock Manager Log Usage amount <= 0 clamps to 0.01", "Stock Manager", "High", "sm_usage_min", {}),
        ("Stock Manager Log Usage exceeding available stock shows error", "Stock Manager", "Critical", "sm_over_deduct", {"requires_backend": True}),
        ("Overview search with special regex characters 'C2H5OH(' does not crash", "Overview", "High", "ov_special_chars", {"q": "C2H5OH("}),
        ("Overview search with whitespace-only query returns all 96 rows", "Overview", "Medium", "ov_spaces", {"q": "   "}),
        ("Overview search with unknown string returns 0 rows cleanly", "Overview", "Medium", "ov_no_match", {"q": "ZZZ_NONEXISTENT_999"}),
        ("Ingredients search with unknown CAS displays no ingredients warning", "Ingredients", "High", "ing_no_match", {"q": "000-00-0"}),
        ("Quick Profiler search with special characters does not throw JS error", "Quick Profiler", "High", "prof_special", {"q": "[test]*?"}),
        ("Risk Heatmap selecting 0 hazards displays adjust filters warning", "Risk Heatmap", "High", "hm_empty_filter", {}),
        ("Risk Heatmap lookup unknown compound displays error banner", "Risk Heatmap", "Medium", "hm_unknown_lookup", {"q": "Unobtainium"}),
        ("Reaction Predictor selecting only 1 ingredient keeps empty prompt", "Reaction Predictor", "High", "rxn_one_only", {}),
        ("Reaction Predictor unreactive pair displays no direct reaction info", "Reaction Predictor", "High", "rxn_unreactive", {}),
        ("Solubility handles extreme volume 100000 L without NaN", "Solubility Calculator", "Medium", "sol_large_vol", {"val": "100000"}),
        ("Dilution handles extremely small concentration 1 nM accurately", "Dilution Calculator", "Medium", "dil_nanomolar", {}),
        ("Formulation Builder handles decimal amount 0.15 accurately", "Formulation Builder", "Medium", "form_decimal", {"val": "0.15"}),
    ]
    for i, (name, mod, prio, kind, prms) in enumerate(val_specs, 1):
        cases.append(make_case(
            f"VAL-{i:03d}", "Input Validation", mod, name, prio, "Authenticated", [f"Test input validation on {mod}"], name,
            params={"kind": kind, **prms}
        ))

    # 8. Error Handling — 20 cases (ERR-001..ERR-020)
    err_specs = [
        ("Login error banner shown for unauthorized email", "Authentication", "Critical", "err_unauth_login"),
        ("Overview gracefully shows empty table on zero search results", "Overview", "High", "err_ov_empty"),
        ("Ingredients shows warning banner when search yields no rows", "Ingredients", "High", "err_ing_empty"),
        ("Quick Profiler shows error alert and tip on unmatched ingredient", "Quick Profiler", "High", "err_prof_empty"),
        ("Risk Heatmap shows warning when all hazard filters deselected", "Risk Heatmap", "High", "err_hm_empty"),
        ("Risk Heatmap Lookup shows error alert on unmatched ingredient", "Risk Heatmap", "Medium", "err_hm_lookup_empty"),
        ("Reaction Predictor shows safe-verify info alert when no known reaction", "Reaction Predictor", "High", "err_rxn_none"),
        ("Dilution Simple shows error banner when target conc exceeds stock", "Dilution Calculator", "Critical", "err_dil_high_c2"),
        ("Solubility shows error alert when solubility limit exceeded", "Solubility Calculator", "Critical", "err_sol_exceeded"),
        ("Stock Manager Add shows error when reagent name is blank", "Stock Manager", "High", "err_sm_blank"),
        ("App loads bundled ingredients gracefully when backend API unreachable", "Overview", "Critical", "err_backend_fallback"),
        ("Datasets upload rejects CSV missing required columns", "Datasets", "Critical", "err_csv_missing_cols"),
        ("Datasets upload handles empty CSV file with error message", "Datasets", "High", "err_csv_empty"),
        ("Datasets upload handles header-only CSV with 0 rows cleanly", "Datasets", "Medium", "err_csv_header_only"),
        ("API GET /api/nonexistent returns 404 or SPA fallback cleanly", "Error Handling", "Medium", "err_api_404", True),
        ("API POST /api/ingredients/merge with empty array returns 400", "Datasets", "High", "err_merge_empty", True),
        ("API POST /api/stock with duplicate name returns 409 conflict", "Stock Manager", "High", "err_stock_dup", True),
        ("API POST /api/stock/usage with nonexistent reagent returns 404", "Stock Manager", "High", "err_usage_missing", True),
        ("API POST /api/stock/usage with invalid negative amount returns 400", "Stock Manager", "High", "err_usage_neg", True),
        ("App recovers from broken hash route #/broken via Return to Overview", "Navigation", "High", "err_route_recover"),
    ]
    for i, item in enumerate(err_specs, 1):
        name, mod, prio, kind = item[:4]
        req_b = item[4] if len(item) > 4 else False
        cases.append(make_case(
            f"ERR-{i:03d}", "Error Handling", mod, name, prio, "Authenticated", [f"Trigger error state '{kind}'"], name,
            params={"kind": kind, "requires_backend": req_b}
        ))

    # 9. Session Management — 20 cases (SESS-001..SESS-020)
    sess_specs = [
        ("Session persists on Overview after full page reload", "Critical", "sess_persist_page", {"page": "Overview"}),
        ("Session persists on Formulation Builder after full page reload", "High", "sess_persist_page", {"page": "Formulation Builder"}),
        ("Session persists on Buffer Calculator after full page reload", "High", "sess_persist_page", {"page": "Buffer Calculator"}),
        ("Session persists on Solubility Calculator after reload", "Medium", "sess_persist_page", {"page": "Solubility Calculator"}),
        ("Session persists on Dilution Calculator after reload", "Medium", "sess_persist_page", {"page": "Dilution Calculator"}),
        ("Logout removes user session from browser and shows Login page", "Critical", "sess_logout", {}),
        ("After logout, refreshing page keeps user on Login page", "Critical", "sess_logout_refresh", {}),
        ("After logout, visiting deep hash #/stock-manager stays gated at Login", "Critical", "sess_logout_deeplink", {}),
        ("Switching from standard user to admin user updates ADMIN badges", "High", "sess_switch_user", {}),
        ("Switching from admin user to standard user removes ADMIN badges", "High", "sess_switch_user_back", {}),
        ("Opening second tab shares authenticated session cleanly", "High", "sess_multi_tab", {}),
        ("Logging out in tab 1 and refreshing tab 2 enforces logged-out state", "High", "sess_multi_tab_logout", {}),
        ("Authenticated user email matches signed-in account in sidebar", "Medium", "sess_email_display", {}),
        ("Cleared localStorage and cookies forces re-authentication on reload", "Critical", "sess_cleared_storage", {}),
        ("Backend /api/auth/session matches authenticated state when API configured", "High", "sess_api_check", {"requires_backend": True}),
        ("Backend /api/auth/session returns 200 authenticated=false after logout", "High", "sess_api_logout", {"requires_backend": True}),
        ("Corrupted labmetrica_user localStorage value does not crash app startup", "High", "sess_corrupt_storage", {}),
        ("Repeated logout click does not throw console errors", "Medium", "sess_clean_logout", {}),
        ("Configurable session timeout expiration check (no fixed idle TTL in app)", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "Server sessions Map currently has no configurable idle TTL expiration."}),
        ("Multi-device session revocation UI is not applicable", "Low", "na", {"default_status": "NOT_APPLICABLE", "reason": "No active-devices session management UI exists."}),
    ]
    for i, (name, prio, kind, prms) in enumerate(sess_specs, 1):
        cases.append(make_case(
            f"SESS-{i:03d}", "Session Management", "Session Management", name, prio,
            "Live BASE_URL accessible", [name], name,
            prms.get("default_status"), prms.get("reason", ""), {"kind": kind, **prms}
        ))

    # 10. File Upload — 20 cases (UPL-001..UPL-020)
    upl_specs = [
        ("Datasets page exposes CSV file input element", "Critical", "upl_input_exists", {}),
        ("Upload valid 1-row CSV shows success banner and 1 total", "Critical", "upl_valid_1", {}),
        ("Upload valid 3-row CSV shows total=3 and Danger count=1", "High", "upl_valid_3", {}),
        ("Upload valid CSV computes Avg MW and Avg pH metrics accurately", "High", "upl_metrics", {}),
        ("Upload valid CSV renders Hazard Breakdown SVG chart", "High", "upl_chart", {}),
        ("Upload valid CSV renders Uploaded Ingredients table rows", "High", "upl_table", {}),
        ("Upload valid CSV displays Merge into main database button", "High", "upl_merge_btn", {}),
        ("Upload CSV with quoted commas in compound name parses accurately", "High", "upl_quoted_comma", {}),
        ("Upload CSV with UTF-8 BOM parses header cleanly", "Medium", "upl_utf8_bom", {}),
        ("Upload CSV missing 'hazard' column displays Missing columns error", "Critical", "upl_missing_col", {"missing": "hazard"}),
        ("Upload CSV missing multiple columns lists all missing columns", "High", "upl_missing_multi", {}),
        ("Upload empty 0-byte CSV file displays readable error", "High", "upl_empty_file", {}),
        ("Upload header-only CSV loads 0 ingredients cleanly", "Medium", "upl_header_only", {}),
        ("Upload CSV with CRLF line endings parses cleanly", "Medium", "upl_crlf", {}),
        ("Upload CSV with extra whitespace around headers trims headers", "Medium", "upl_whitespace_hdr", {}),
        ("Upload valid CSV followed by invalid CSV clears previous valid state", "High", "upl_replace_invalid", {}),
        ("Download template CSV button triggers download without errors", "Medium", "upl_template_dl", {}),
        ("Uploaded table displays styled hazard badge per row", "Medium", "upl_badges", {}),
        ("Merge uploaded CSV into backend DB persists via /api/ingredients/merge", "High", "upl_backend_merge", {"default_status": "BLOCKED", "reason": "Requires isolated disposable API backend to avoid mutating shared ingredients.csv during CI."}),
        ("Upload non-CSV binary file triggers parse/column validation error", "Medium", "upl_non_csv", {}),
    ]
    for i, (name, prio, kind, prms) in enumerate(upl_specs, 1):
        cases.append(make_case(
            f"UPL-{i:03d}", "File Upload", "Datasets", name, prio,
            "Authenticated on Datasets page", [name], name,
            prms.get("default_status"), prms.get("reason", ""), {"kind": kind, **prms}
        ))

    # 11. Accessibility — 20 cases (A11Y-001..A11Y-020)
    a11y_specs = [
        ("HTML root element declares lang='en' attribute", "High", "a11y_lang"),
        ("Document has non-empty descriptive <title>", "High", "a11y_title"),
        ("Login email input has associated <label for='login-email'>", "High", "a11y_login_label"),
        ("Primary sidebar navigation uses semantic <nav aria-label='Primary Navigation'>", "High", "a11y_nav_landmark"),
        ("Active sidebar nav button sets aria-current='page'", "High", "a11y_aria_current"),
        ("Main content area uses semantic <main> landmark", "High", "a11y_main_landmark"),
        ("Each of 13 pages renders single primary <h1> heading", "High", "a11y_h1"),
        ("Overview filter group sets role='group' and aria-label", "Medium", "a11y_filter_role"),
        ("Ingredients inputs have matching <label for=...> attributes", "High", "a11y_ing_labels"),
        ("Formulation Builder inputs have matching <label for=...> attributes", "High", "a11y_form_labels"),
        ("Solubility Calculator inputs have matching <label for=...> attributes", "High", "a11y_sol_labels"),
        ("Dilution Calculator inputs have matching <label for=...> attributes", "High", "a11y_dil_labels"),
        ("Buffer Calculator inputs have matching <label for=...> attributes", "High", "a11y_buf_labels"),
        ("Stock Manager Add inputs have matching <label for=...> attributes", "High", "a11y_sm_labels"),
        ("Quick Profiler search card images include non-empty alt attributes", "Medium", "a11y_img_alt"),
        ("SVG charts include role='img' accessibility attribute", "Medium", "a11y_svg_role"),
        ("Keyboard Tab navigation moves focus across Login controls", "High", "a11y_keyboard_login"),
        ("Keyboard Tab navigation moves focus across sidebar nav buttons", "High", "a11y_keyboard_nav"),
        ("Primary text color vs surface background achieves >= 4.5:1 contrast", "High", "a11y_contrast"),
        ("Interactive buttons have visible non-zero bounding boxes and text", "Medium", "a11y_buttons_visible"),
    ]
    for i, (name, prio, kind) in enumerate(a11y_specs, 1):
        cases.append(make_case(
            f"A11Y-{i:03d}", "Accessibility", "Accessibility", name, prio,
            "Live BASE_URL loaded", [name], name, params={"kind": kind}
        ))

    # 12. Responsive Design — 20 cases (RESP-001..RESP-020)
    viewports = [("desktop", 1920, 1080), ("laptop", 1366, 768), ("tablet", 768, 1024), ("mobile", 390, 844)]
    resp_pages = ["Overview", "Formulation Builder", "Risk Heatmap", "Stock Manager", "Buffer Calculator"]
    idx = 1
    for vp_name, w, h in viewports:
        for pg in resp_pages:
            cases.append(make_case(
                f"RESP-{idx:03d}", "Responsive Design", pg,
                f"{pg} renders without horizontal overflow on {vp_name} ({w}x{h})",
                "High" if vp_name in {"desktop", "mobile"} else "Medium",
                f"Viewport {w}x{h}", [f"Resize to {w}x{h}", f"Open {pg}", "Check overflow & layout"],
                f"No horizontal overflow; mobile topbar shown when width <= 820",
                params={"kind": "viewport_check", "viewport": vp_name, "width": w, "height": h, "page": pg}
            ))
            idx += 1

    # 13. Performance Smoke Tests — 20 cases (PERF-001..PERF-020)
    for i, pg in enumerate(admin_pages, 1):
        cases.append(make_case(
            f"PERF-{i:03d}", "Performance Smoke Tests", pg,
            f"Page navigation and render of {pg} completes within smoke threshold", "High",
            "Authenticated", [f"Navigate to {pg}", "Measure render duration"],
            "Navigation & DOM render completes within PERF_NAV_THRESHOLD_MS with 0 JS errors",
            params={"kind": "page_perf", "page": pg}
        ))
    extra_perf = [
        ("PERF-014", "Initial live page load document.readyState completes within threshold", "Critical", "initial_load", {}),
        ("PERF-015", "Zero SEVERE browser console JS errors during Overview interaction", "Critical", "console_clean", {}),
        ("PERF-016", "All static JS and CSS assets return HTTP 200 without failed network logs", "Critical", "assets_perf", {}),
        ("PERF-017", "Overview filtering 96 ingredients completes under 500 ms", "High", "filter_perf", {}),
        ("PERF-018", "Risk Heatmap rendering 30 rows completes under 1000 ms", "Medium", "heatmap_perf", {}),
        ("PERF-019", "Buffer Calculator pH curve update completes under 500 ms", "Medium", "buffer_perf", {}),
        ("PERF-020", "Backend /api/health responds under PERF_API_THRESHOLD_MS", "High", "api_health_perf", {"requires_backend": True}),
    ]
    for tid, name, prio, kind, prms in extra_perf:
        cases.append(make_case(
            tid, "Performance Smoke Tests", "Performance", name, prio,
            "Live BASE_URL accessible", [name], name, params={"kind": kind, **prms}
        ))

    # 14. Regression — 50 cases (REG-001..REG-050)
    reg_specs = [
        ("Overview displays exact total 96 ingredients on initial load", "Overview", "Critical", "reg_total_96", {}),
        ("Overview DANGER filter count matches expected hazardous reagents", "Overview", "High", "reg_danger_count", {}),
        ("Overview AVG MOL. WEIGHT metric is formatted with g/mol", "Overview", "High", "reg_avg_mw", {}),
        ("Overview AVG pH metric displays numeric 2-decimal pH", "Overview", "High", "reg_avg_ph", {}),
        ("Overview DANGER RATIO displays percentage", "Overview", "Medium", "reg_danger_ratio", {}),
        ("Ingredients Ethanol detail shows formula C2H5OH and SAFE", "Ingredients", "Critical", "reg_ing_ethanol", {}),
        ("Ingredients Sodium Azide detail shows CAS 26628-22-8 and DANGER", "Ingredients", "Critical", "reg_ing_azide", {}),
        ("Ingredients Hydrochloric Acid shows pH 1 and DANGER safety notes", "Ingredients", "High", "reg_ing_hcl", {}),
        ("Formulation LOW risk banner shown for Ethanol + Glycerol", "Formulation Builder", "Critical", "reg_form_low", {}),
        ("Formulation MEDIUM risk banner shown for 1 DANGER ingredient", "Formulation Builder", "Critical", "reg_form_med", {}),
        ("Formulation HIGH risk banner shown for 3 DANGER ingredients", "Formulation Builder", "Critical", "reg_form_high", {}),
        ("Formulation computes exact Avg pH and Avg MW across added items", "Formulation Builder", "High", "reg_form_avg", {}),
        ("Analysis default filter includes all 96 ingredients", "Analysis", "High", "reg_analysis_all", {}),
        ("Analysis Danger entries metric matches filtered danger count", "Analysis", "High", "reg_analysis_danger", {}),
        ("Analysis picking Ethanol + Sodium Azide updates Total=2 and Danger=1", "Analysis", "High", "reg_analysis_pick", {}),
        ("Quick Profiler Ethanol card displays usage description and SAFE pill", "Quick Profiler", "Critical", "reg_prof_ethanol", {}),
        ("Quick Profiler Sodium Azide card displays azide preservative usage", "Quick Profiler", "High", "reg_prof_azide", {}),
        ("Quick Profiler Beta-Mercaptoethanol card displays reducing agent tip", "Quick Profiler", "Medium", "reg_prof_bme", {}),
        ("Risk Heatmap Hydrochloric Acid Overall Risk equals 74.6 (rounded 75)", "Risk Heatmap", "Critical", "reg_hm_hcl", {}),
        ("Risk Heatmap Formaldehyde Overall Risk appears in High risk band", "Risk Heatmap", "High", "reg_hm_formaldehyde", {}),
        ("Risk Heatmap Ethanol scores Low risk interpretation", "Risk Heatmap", "High", "reg_hm_ethanol", {}),
        ("Reaction Predictor HCl + NaOH predicts Acid-Base Neutralisation", "Reaction Predictor", "Critical", "reg_rxn_hcl_naoh", {}),
        ("Reaction Predictor NaN3 + HCl predicts Acid-Azide EXTREME DANGER", "Reaction Predictor", "Critical", "reg_rxn_azide_hcl", {}),
        ("Reaction Predictor NaClO + HCl predicts Chlorine Gas Generation", "Reaction Predictor", "Critical", "reg_rxn_bleach_hcl", {}),
        ("Reaction Predictor Acetonitrile + MgSO4 predicts QuEChERS extraction", "Reaction Predictor", "High", "reg_rxn_quechers", {}),
        ("Reaction Predictor HgCl2 + NaOH predicts Mercury(II) Oxide", "Reaction Predictor", "High", "reg_rxn_hg_naoh", {}),
        ("Reaction Predictor 3-ingredient selection evaluates all 3 pairs", "Reaction Predictor", "High", "reg_rxn_3_items", {}),
        ("Lab Workflow sorts SAFE Ethanol before DANGER Chloroform", "Lab Workflow", "Critical", "reg_wf_sort", {}),
        ("Lab Workflow includes Centrifuge for high-MW Bovine Serum Albumin", "Lab Workflow", "High", "reg_wf_bsa_eq", {}),
        ("Lab Workflow includes Acid cabinet for Hydrochloric Acid", "Lab Workflow", "High", "reg_wf_acid_eq", {}),
        ("Lab Workflow classifies Chloroform under Organic / halogenated waste", "Lab Workflow", "High", "reg_wf_disp_org", {}),
        ("Lab Workflow classifies Mercury Chloride under Heavy metal waste", "Lab Workflow", "High", "reg_wf_disp_metal", {}),
        ("Lab Workflow classifies BSA under Biological waste", "Lab Workflow", "High", "reg_wf_disp_bio", {}),
        ("Stock Manager initializes default 6 reagents with OK status", "Stock Manager", "Critical", "reg_stock_default", {}),
        ("Stock Manager KPIs show Total=6, OK=6, Low=0, Critical=0 on default", "Stock Manager", "High", "reg_stock_kpis", {}),
        ("Solubility NaCl 1M 100mL computes 5844 mg pure and passes solubility", "Solubility Calculator", "Critical", "reg_sol_nacl", {}),
        ("Solubility Ethanol 10%w/v 100mL reports miscible with water", "Solubility Calculator", "High", "reg_sol_etoh", {}),
        ("Solubility Folic Acid 1M 100mL exceeds solubility limit", "Solubility Calculator", "High", "reg_sol_folic", {}),
        ("Solubility 100% purity makes pure mass equal purity-corrected mass", "Solubility Calculator", "High", "reg_sol_pure100", {}),
        ("Dilution 10M to 1mM in 100mL solves V1=0.0100 mL and 1:10000", "Dilution Calculator", "Critical", "reg_dil_solve", {}),
        ("Dilution 10M to 1M in 100mL solves V1=10.0000 mL and 1:10", "Dilution Calculator", "High", "reg_dil_1_10", {}),
        ("Dilution Serial 1:2 6 steps ends at Tube 6 dilution 1:32", "Dilution Calculator", "Critical", "reg_dil_serial_32", {}),
        ("Dilution Serial 1:10 4 steps ends at Tube 4 dilution 1:1000", "Dilution Calculator", "High", "reg_dil_serial_1000", {}),
        ("Buffer Acetate at pH 4.8 produces ~52.3% base / ~47.7% acid ratio", "Buffer Calculator", "Critical", "reg_buf_acetate", {}),
        ("Buffer Phosphate at pH 7.2 (equals pKa) gives [Base]/[Acid]=1.000", "Buffer Calculator", "Critical", "reg_buf_phos_pka", {}),
        ("Buffer HEPES at pH 7.6 reports Good buffer capacity", "Buffer Calculator", "High", "reg_buf_hepes", {}),
        ("Buffer Tris-HCl at pH 7.0 reports Poor capacity (>1 unit from pKa 8.06)", "Buffer Calculator", "High", "reg_buf_tris_poor", {}),
        ("Buffer Citrate at pH 6.2 reports Poor capacity (>1 unit from pKa 3.13)", "Buffer Calculator", "High", "reg_buf_cit_poor", {}),
        ("Buffer doubling volume from 100 mL to 200 mL doubles component masses", "Buffer Calculator", "High", "reg_buf_double_vol", {}),
        ("Datasets template CSV download button remains enabled", "Datasets", "Medium", "reg_datasets_tpl", {}),
    ]
    for i, (name, mod, prio, kind, prms) in enumerate(reg_specs, 1):
        cases.append(make_case(
            f"REG-{i:03d}", "Regression", mod, name, prio, "Authenticated", [f"Verify regression behavior on {mod}"], name,
            params={"kind": kind, **prms}
        ))

    return cases


def main():
    cases = build_registry()
    from collections import Counter
    counts = Counter(c["category"] for c in cases)
    print("Registry count by category:", dict(counts))
    print("Total test cases:", len(cases))
    out = DATA_DIR / "test_case_registry.json"
    out.write_text(json.dumps(cases, indent=2), encoding="utf-8")
    print("Wrote", out)


if __name__ == "__main__":
    main()
