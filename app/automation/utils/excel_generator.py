import json
import sys
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import TEST_RESULTS_DIR  # noqa: E402

HEADER_FILL = PatternFill(start_color="1A2F5E", end_color="1A2F5E", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
PASS_FILL = PatternFill(start_color="EAFAF1", end_color="EAFAF1", fill_type="solid")
PASS_FONT = Font(color="1E8449", bold=True)
FAIL_FILL = PatternFill(start_color="FDE8E8", end_color="FDE8E8", fill_type="solid")
FAIL_FONT = Font(color="C0392B", bold=True)
WARN_FILL = PatternFill(start_color="FEF9E7", end_color="FEF9E7", fill_type="solid")
WARN_FONT = Font(color="B7791F", bold=True)

MAIN_COLUMNS = [
    "Test ID",
    "Module",
    "Test Name",
    "Priority",
    "Status",
    "Execution Time",
    "Expected Result",
    "Actual Result",
    "Failure Reason",
]


def style_sheet(ws, headers: list[str], status_col_idx: int | None = None):
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"

    for col_idx, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for col_idx in range(1, len(headers) + 1):
        max_len = len(str(headers[col_idx - 1]))
        for row_idx in range(2, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                max_len = max(max_len, min(len(str(val)), 60))
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(vertical="top", wrap_text=True)
        ws.column_dimensions[get_column_letter(col_idx)].width = max(max_len + 4, 14)

    if status_col_idx and ws.max_row >= 2:
        col_letter = get_column_letter(status_col_idx)
        rng = f"{col_letter}2:{col_letter}{ws.max_row}"
        ws.conditional_formatting.add(
            rng, CellIsRule(operator="equal", formula=['"PASSED"'], fill=PASS_FILL, font=PASS_FONT)
        )
        ws.conditional_formatting.add(
            rng, CellIsRule(operator="equal", formula=['"FAILED"'], fill=FAIL_FILL, font=FAIL_FONT)
        )
        for st in ('"BLOCKED"', '"SKIPPED"', '"NOT_APPLICABLE"'):
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=[st], fill=WARN_FILL, font=WARN_FONT)
            )


def case_to_row(c: dict) -> list:
    return [
        c.get("test_id", ""),
        c.get("module", ""),
        c.get("test_name", ""),
        c.get("priority", ""),
        c.get("status", ""),
        round(float(c.get("duration_sec", 0.0)), 3),
        c.get("expected_result", ""),
        c.get("actual_result", ""),
        c.get("failure_reason", "") or "",
    ]


def write_single_sheet_workbook(out_path: Path, title: str, headers: list[str], rows: list[list], status_col: int | None):
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(headers)
    for r in rows:
        ws.append(r)
    style_sheet(ws, headers, status_col_idx=status_col)
    wb.save(out_path)


def generate_excel_reports(results_json_path: Path | None = None) -> list[str]:
    results_path = results_json_path or (TEST_RESULTS_DIR / "JSON" / "execution-results.json")
    data = json.loads(results_path.read_text(encoding="utf-8"))
    metrics = data["metrics"]
    cases = data["cases"]

    excel_dir = TEST_RESULTS_DIR / "Excel"
    excel_dir.mkdir(parents=True, exist_ok=True)

    executed = [c for c in cases if c.get("status") in {"PASSED", "FAILED"}]
    passed = [c for c in cases if c.get("status") == "PASSED"]
    failed = [c for c in cases if c.get("status") == "FAILED"]
    skipped_or_blocked = [
        c for c in cases if c.get("status") in {"SKIPPED", "BLOCKED", "NOT_APPLICABLE"}
    ]

    wb = Workbook()

    # Sheet 1 — Executed Test Cases
    ws_exec = wb.active
    ws_exec.title = "Executed Test Cases"
    ws_exec.append(MAIN_COLUMNS)
    for c in (executed if executed else cases):
        ws_exec.append(case_to_row(c))
    style_sheet(ws_exec, MAIN_COLUMNS, status_col_idx=5)

    # Sheet 2 — Passed Tests
    ws_pass = wb.create_sheet("Passed Tests")
    ws_pass.append(MAIN_COLUMNS)
    for c in passed:
        ws_pass.append(case_to_row(c))
    style_sheet(ws_pass, MAIN_COLUMNS, status_col_idx=5)

    # Sheet 3 — Failed Tests
    ws_fail = wb.create_sheet("Failed Tests")
    ws_fail.append(MAIN_COLUMNS)
    for c in failed:
        ws_fail.append(case_to_row(c))
    style_sheet(ws_fail, MAIN_COLUMNS, status_col_idx=5)

    # Sheet 4 — Skipped Tests
    ws_skip = wb.create_sheet("Skipped Tests")
    ws_skip.append(MAIN_COLUMNS)
    for c in skipped_or_blocked:
        ws_skip.append(case_to_row(c))
    style_sheet(ws_skip, MAIN_COLUMNS, status_col_idx=5)

    # Sheet 5 — Execution Metrics
    ws_metrics = wb.create_sheet("Execution Metrics")
    ws_metrics.append(["Metric", "Value"])
    metric_rows = [
        ["Execution ID", data["metadata"].get("execution_id", "")],
        ["Execution Timestamp", data["metadata"].get("timestamp", "")],
        ["Target URL", data["metadata"].get("base_url", "")],
        ["Backend API URL", data["metadata"].get("api_base_url", "") or "Not configured"],
        ["Total Registered Tests", metrics["total_registered"]],
        ["Executed Tests", metrics["executed"]],
        ["Passed Tests", metrics["passed"]],
        ["Failed Tests", metrics["failed"]],
        ["Skipped Tests", metrics["skipped"]],
        ["Blocked Tests", metrics["blocked"]],
        ["Not-Applicable Tests", metrics["not_applicable"]],
        ["Pass Percentage (%)", metrics["pass_percentage"]],
        ["Failure Percentage (%)", metrics["failure_percentage"]],
        ["Total Duration (s)", metrics["total_duration_sec"]],
        ["Average Execution Time (s)", metrics["avg_duration_sec"]],
        ["Build Status", data["pipeline"].get("build_status", "UNKNOWN")],
        ["Deployment Status", data["pipeline"].get("deploy_status", "UNKNOWN")],
        ["Deployment Verification", data["pipeline"].get("verify_status", "UNKNOWN")],
    ]
    for mr in metric_rows:
        ws_metrics.append(mr)
    style_sheet(ws_metrics, ["Metric", "Value"])

    # Sheet 6 — Defect Summary
    ws_def = wb.create_sheet("Defect Summary")
    def_headers = ["Module", "Priority", "Failure Category", "Error Type", "Count"]
    ws_def.append(def_headers)
    defect_counter = Counter(
        (
            c.get("module", "Unknown"),
            c.get("priority", "Medium"),
            c.get("category", "General"),
            c.get("error_type", "Assertion/Runtime"),
        )
        for c in failed
    )
    for (mod, prio, cat, err_t), cnt in defect_counter.items():
        ws_def.append([mod, prio, cat, err_t, cnt])
    style_sheet(ws_def, def_headers)

    main_xlsx = excel_dir / "Automation_Test_Report.xlsx"
    wb.save(main_xlsx)

    fail_xlsx = excel_dir / "Failed_Test_Cases.xlsx"
    write_single_sheet_workbook(
        fail_xlsx, "Failed Test Cases", MAIN_COLUMNS, [case_to_row(c) for c in failed], 5
    )

    pass_xlsx = excel_dir / "Passed_Test_Cases.xlsx"
    write_single_sheet_workbook(
        pass_xlsx, "Passed Test Cases", MAIN_COLUMNS, [case_to_row(c) for c in passed], 5
    )

    summary_xlsx = excel_dir / "Summary_Report.xlsx"
    write_single_sheet_workbook(summary_xlsx, "Execution Summary", ["Metric", "Value"], metric_rows, None)

    return [str(main_xlsx), str(fail_xlsx), str(pass_xlsx), str(summary_xlsx)]


if __name__ == "__main__":
    paths = generate_excel_reports()
    print("Generated Excel reports:", paths)
