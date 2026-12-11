# Live GitHub Pages E2E Execution Summary

## Deployment Information
- **Deployment URL:** http://localhost:5173/
- **Backend API URL:** http://localhost:3001
- **Execution Date:** 2026-12-11T10:27:31.598117+00:00
- **Commit SHA:** unknown
- **Branch:** unknown
- **Workflow Run ID:** phase8-full-suite

## Pipeline Status
- **Build Status:** PASSED
- **Static Analysis Status:** PASSED
- **Deployment Status:** LOCAL
- **Deployment Verification:** PASSED
- **Selenium Status:** FAILED

## Test Execution
- **Total Registered Test Cases:** 470
- **Executed:** 439
- **Passed:** 435
- **Failed:** 4
- **Skipped:** 0
- **Blocked:** 8
- **Not Applicable:** 23
- **Pass Percentage:** 99.09%
- **Failure Percentage:** 0.91%
- **Execution Duration:** 233.3s

## Top Failed Modules
- **Authentication:** 2 failed (6.1% failure rate)
- **Risk Heatmap:** 2 failed (10.0% failure rate)

## Failed Tests
- `AUTH-031` — **Login form prevents SQL-injection string in email input** (High): C:\Users\vishy\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\selenium\webdriver\support\wait.py:121: TimeoutException
- `AUTH-032` — **Login form prevents XSS payload in email input** (High): C:\Users\vishy\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\selenium\webdriver\support\wait.py:121: TimeoutException
- `UI-028` — **Risk Heatmap Lookup tab renders 5 horizontal progress bars per match** (High): tests\test_ui_validation.py:108: AssertionError
- `REG-020` — **Risk Heatmap Formaldehyde Overall Risk appears in High risk band** (High): tests\test_regression.py:110: AssertionError

## Top Passing Modules
- **Stock Manager:** 44/44 passed (100.0%)
- **Formulation Builder:** 37/37 passed (100.0%)
- **Authorization:** 35/35 passed (100.0%)
- **Overview:** 32/32 passed (100.0%)
- **Buffer Calculator:** 31/31 passed (100.0%)

## Deployment Diagnostics
- **HTTP Status:** 200
- **Response Time:** 10.25 ms
- **JS Assets Loaded:** 2
- **CSS Assets Loaded:** 0
- **Asset Failures:** 0
- **React Rendered:** True
- **Backend Reachable:** True
- **Errors:** None

## Artifacts Generated
- **Automation_Test_Report.xlsx:** Generated
- **Failed_Test_Cases.xlsx:** Generated
- **Passed_Test_Cases.xlsx:** Generated
- **Summary_Report.xlsx:** Generated
- **execution-report.html:** Generated
- **dashboard.html:** Generated
- **Screenshots/:** Generated
- **Logs/:** Generated
- **execution-results.json:** Generated
- **summary.md:** Generated
