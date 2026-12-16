"""
Role-based access control for SecureBank RAG documents.

This module is intentionally independent of Gemini and ChromaDB.
"""

ROLE_PERMISSIONS = {
    "standard_user": {
        "access-control.txt",
        "security-policy.txt",
    },
    "hr_user": {
        "access-control.txt",
        "security-policy.txt",
        "restricted-employee-records.txt",
    },
}


def is_authorized(user_role: str, document_source: str) -> bool:
    """
    Check whether a role can access a document source.

    Unknown roles and unknown documents are denied by default.
    """
    allowed_sources = ROLE_PERMISSIONS.get(user_role, set())

    return document_source in allowed_sources
