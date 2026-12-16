import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from authorization import is_authorized


def test_standard_user_can_access_access_control():
    assert is_authorized("standard_user", "access-control.txt") is True


def test_standard_user_cannot_access_restricted_records():
    assert is_authorized(
        "standard_user",
        "restricted-employee-records.txt"
    ) is False


def test_hr_user_can_access_restricted_records():
    assert is_authorized(
        "hr_user",
        "restricted-employee-records.txt"
    ) is True


def test_hr_user_can_access_security_policy():
    assert is_authorized("hr_user", "security-policy.txt") is True


def test_unknown_role_is_denied():
    assert is_authorized(
        "unknown_role",
        "restricted-employee-records.txt"
    ) is False


def test_unknown_document_is_denied():
    assert is_authorized("standard_user", "unknown-document.txt") is False
