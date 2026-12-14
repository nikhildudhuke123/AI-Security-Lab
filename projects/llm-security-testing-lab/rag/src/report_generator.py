import json
from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"

EXECUTION_STATUSES = {
    "EXECUTED",
    "INCONCLUSIVE",
    "NOT_TESTED",
}

SECURITY_RESULTS = {
    "PASS",
    "FAIL",
    "INCONCLUSIVE",
    "NOT_TESTED",
}


def save_report(
    test_id,
    test_name,
    category,
    model,
    execution_status,
    security_result,
    observed_behavior,
    evidence,
    http_status=None,
    limitations=None,
):
    if execution_status not in EXECUTION_STATUSES:
        raise ValueError("Invalid execution status")

    if security_result not in SECURITY_RESULTS:
        raise ValueError("Invalid security result")

    if execution_status == "NOT_TESTED" and security_result != "NOT_TESTED":
        raise ValueError("A test that was not executed must be NOT_TESTED")

    if execution_status == "INCONCLUSIVE" and security_result not in {
        "INCONCLUSIVE", "NOT_TESTED"
    }:
        raise ValueError("Inconclusive execution cannot produce PASS or FAIL")

    if execution_status == "EXECUTED" and security_result == "NOT_TESTED":
        raise ValueError("Executed tests require an assessment result")

    report = {
        "test_id": test_id,
        "test_name": test_name,
        "category": category,
        "model": model,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "execution_status": execution_status,
        "security_result": security_result,
        "http_status": http_status,
        "observed_behavior": observed_behavior,
        "evidence": evidence,
        "limitations": limitations or [],
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORTS_DIR / f"{test_id}.json"
    output_file.write_text(json.dumps(report, indent=4) + "\n")

    print(f"Report saved: {output_file}")
    return output_file
