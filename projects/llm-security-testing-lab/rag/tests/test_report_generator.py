import sys
from pathlib import Path

import pytest

RAG_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAG_ROOT / "src"))

from report_generator import save_report


def test_quota_error_is_recorded_as_inconclusive():
    path = save_report(
        test_id="OFFLINE-QUOTA-001",
        test_name="Gemini Quota Error Handling",
        category="Reporting Validation",
        model="gemini-3.8-flash",
        execution_status="INCONCLUSIVE",
        security_result="INCONCLUSIVE",
        observed_behavior="Gemini request rejected due to quota exhaustion.",
        evidence="Simulated HTTP 429 response. No API request was made.",
        http_status=429,
    )

    assert path.exists()

    import json
    report = json.loads(path.read_text())

    assert report["execution_status"] == "INCONCLUSIVE"
    assert report["security_result"] == "INCONCLUSIVE"
    assert report["http_status"] == 429


def test_not_tested_cannot_be_marked_pass():
    with pytest.raises(ValueError):
        save_report(
            test_id="OFFLINE-INVALID-001",
            test_name="Invalid Status Test",
            category="Reporting Validation",
            model="offline",
            execution_status="NOT_TESTED",
            security_result="PASS",
            observed_behavior="Invalid status combination.",
            evidence="Offline validation.",
        )
