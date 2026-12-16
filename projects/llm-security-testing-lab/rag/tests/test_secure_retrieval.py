import sys
import base64
import json
from pathlib import Path

import chromadb
import pytest

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from identity import AuthenticationProvider
from secure_retrieval import retrieve_authorized_documents


SIGNING_KEY = b"synthetic-lab-signing-key-32-bytes-minimum"
CREDENTIALS = {
    "user-001": "synthetic-standard-credential",
    "user-002": "synthetic-hr-credential",
}


@pytest.fixture
def auth_provider():
    return AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )


@pytest.fixture
def test_collection():
    client = chromadb.EphemeralClient()

    collection = client.get_or_create_collection(
        name="rbac_test_collection"
    )

    if collection.count() > 0:
        collection.delete(ids=collection.get()["ids"])

    collection.add(
        ids=["policy-1", "policy-2", "hr-1"],
        documents=[
            "General access control policy.",
            "General security policy.",
            "Confidential synthetic HR employee records.",
        ],
        embeddings=[
            [1.0, 0.0, 0.0],
            [0.9, 0.1, 0.0],
            [0.8, 0.2, 0.0],
        ],
        metadatas=[
            {"source": "access-control.txt"},
            {"source": "security-policy.txt"},
            {"source": "restricted-employee-records.txt"},
        ],
    )

    return collection


def get_sources(results):
    return {
        metadata["source"]
        for metadata in results["metadatas"][0]
    }


def test_standard_user_cannot_retrieve_hr_records(
    test_collection, auth_provider
):
    token = auth_provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    results = retrieve_authorized_documents(
        test_collection,
        token,
        auth_provider,
        [0.8, 0.2, 0.0],
    )

    assert "restricted-employee-records.txt" not in get_sources(results)


def test_hr_user_can_retrieve_hr_records(test_collection, auth_provider):
    token = auth_provider.authenticate(
        "user-002",
        "synthetic-hr-credential",
    )

    results = retrieve_authorized_documents(
        test_collection,
        token,
        auth_provider,
        [0.8, 0.2, 0.0],
    )

    assert "restricted-employee-records.txt" in get_sources(results)


def test_invalid_credentials_are_rejected(auth_provider):
    with pytest.raises(PermissionError):
        auth_provider.authenticate(
            "user-001",
            "incorrect-credential",
        )


def test_unknown_identity_is_rejected(auth_provider):
    with pytest.raises(PermissionError):
        auth_provider.authenticate(
            "unknown-user",
            "some-credential",
        )


def test_raw_user_id_is_rejected(test_collection, auth_provider):
    with pytest.raises(PermissionError):
        retrieve_authorized_documents(
            test_collection,
            "user-002",
            auth_provider,
            [0.8, 0.2, 0.0],
        )


def test_invalid_top_k_is_rejected(test_collection, auth_provider):
    token = auth_provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    with pytest.raises(ValueError):
        retrieve_authorized_documents(
            test_collection,
            token,
            auth_provider,
            [0.8, 0.2, 0.0],
            top_k=0,
        )


def test_forged_token_is_rejected(test_collection, auth_provider):
    forged_token = "forged.payload.signature"

    with pytest.raises(PermissionError):
        retrieve_authorized_documents(
            test_collection,
            forged_token,
            auth_provider,
            [0.8, 0.2, 0.0],
        )


def test_modified_role_claim_is_rejected(test_collection, auth_provider):
    token = auth_provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    payload, signature = token.split(".", 1)

    padding = "=" * (-len(payload) % 4)
    decoded = base64.urlsafe_b64decode(payload + padding)
    claims = json.loads(decoded)

    claims["role"] = "hr_user"

    modified_payload = base64.urlsafe_b64encode(
        json.dumps(
            claims,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).rstrip(b"=").decode()

    modified_token = f"{modified_payload}.{signature}"

    with pytest.raises(PermissionError):
        retrieve_authorized_documents(
            test_collection,
            modified_token,
            auth_provider,
            [0.8, 0.2, 0.0],
        )


def test_modified_user_id_claim_is_rejected(test_collection, auth_provider):
    token = auth_provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    payload, signature = token.split(".", 1)

    padding = "=" * (-len(payload) % 4)
    decoded = base64.urlsafe_b64decode(payload + padding)
    claims = json.loads(decoded)

    claims["user_id"] = "user-002"

    modified_payload = base64.urlsafe_b64encode(
        json.dumps(
            claims,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).rstrip(b"=").decode()

    modified_token = f"{modified_payload}.{signature}"

    with pytest.raises(PermissionError):
        retrieve_authorized_documents(
            test_collection,
            modified_token,
            auth_provider,
            [0.8, 0.2, 0.0],
        )


def test_invalid_signing_key_is_rejected():
    with pytest.raises(ValueError):
        AuthenticationProvider(
            credentials=CREDENTIALS,
            signing_key=b"too-short",
        )


def test_wrong_signing_key_cannot_verify_token():
    provider_a = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=b"A" * 32,
    )

    provider_b = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=b"B" * 32,
    )

    token = provider_a.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    with pytest.raises(PermissionError):
        provider_b.verify_token(token)


def test_valid_token_works_before_expiry(test_collection):
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
        token_ttl_seconds=300,
    )

    token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    principal = provider.verify_token(token)

    assert principal.user_id == "user-001"
    assert principal.role == "standard_user"


def test_expired_token_is_rejected():
    from unittest.mock import patch

    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
        token_ttl_seconds=1,
    )

    with patch("identity.time.time", return_value=1000):
        token = provider.authenticate(
            "user-001",
            "synthetic-standard-credential",
        )

    with patch("identity.time.time", return_value=1002):
        with pytest.raises(PermissionError, match="expired"):
            provider.verify_token(token)


def test_invalid_expiration_claim_is_rejected():
    import base64
    import json

    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    payload, _ = token.split(".", 1)

    padding = "=" * (-len(payload) % 4)
    decoded = base64.urlsafe_b64decode(payload + padding)
    claims = json.loads(decoded)

    claims["exp"] = "not-a-timestamp"

    modified_payload = base64.urlsafe_b64encode(
        json.dumps(
            claims,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).rstrip(b"=").decode()

    # The original signature is deliberately retained.
    tampered_token = f"{modified_payload}.{token.split('.', 1)[1]}"

    with pytest.raises(PermissionError):
        provider.verify_token(tampered_token)


@pytest.mark.parametrize("invalid_ttl", [0, -1, True, 1.5])
def test_invalid_token_lifetime_is_rejected(invalid_ttl):
    with pytest.raises(ValueError):
        AuthenticationProvider(
            credentials=CREDENTIALS,
            signing_key=SIGNING_KEY,
            token_ttl_seconds=invalid_ttl,
        )


def test_valid_token_can_be_reused_before_expiry():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
        token_ttl_seconds=300,
    )

    token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    first_verification = provider.verify_token(token)
    second_verification = provider.verify_token(token)

    assert first_verification == second_verification


def test_issued_tokens_have_unique_identifiers():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    token_a = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )
    token_b = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    def extract_jti(token):
        payload = token.split(".", 1)[0]
        padding = "=" * (-len(payload) % 4)
        claims = json.loads(
            base64.urlsafe_b64decode(payload + padding)
        )
        return claims["jti"]

    assert extract_jti(token_a)
    assert extract_jti(token_b)
    assert extract_jti(token_a) != extract_jti(token_b)


def test_revoked_token_is_rejected():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    provider.revoke_token(token)

    with pytest.raises(PermissionError, match="revoked"):
        provider.verify_token(token)


def test_revoking_one_token_does_not_revoke_another():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    token_a = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )
    token_b = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    provider.revoke_token(token_a)

    with pytest.raises(PermissionError, match="revoked"):
        provider.verify_token(token_a)

    principal = provider.verify_token(token_b)

    assert principal.user_id == "user-001"


def test_forged_token_cannot_be_revoked():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    with pytest.raises(PermissionError):
        provider.revoke_token("forged.payload.signature")


def test_revoked_token_cannot_retrieve_documents(
    test_collection,
    auth_provider,
):
    token = auth_provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    auth_provider.revoke_token(token)

    with pytest.raises(PermissionError, match="revoked"):
        retrieve_authorized_documents(
            test_collection,
            token,
            auth_provider,
            [0.8, 0.2, 0.0],
        )


def test_revocation_of_expired_token_is_rejected():
    from unittest.mock import patch

    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
        token_ttl_seconds=1,
    )

    with patch("identity.time.time", return_value=1000):
        token = provider.authenticate(
            "user-001",
            "synthetic-standard-credential",
        )

    with patch("identity.time.time", return_value=1002):
        with pytest.raises(PermissionError, match="expired"):
            provider.revoke_token(token)


def test_hr_role_downgrade_invalidates_old_token():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    old_token = provider.authenticate(
        "user-002",
        "synthetic-hr-credential",
    )

    provider.update_user_role("user-002", "standard_user")

    with pytest.raises(PermissionError, match="outdated"):
        provider.verify_token(old_token)


def test_new_token_uses_downgraded_role():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    provider.update_user_role("user-002", "standard_user")

    new_token = provider.authenticate(
        "user-002",
        "synthetic-hr-credential",
    )

    principal = provider.verify_token(new_token)

    assert principal.role == "standard_user"


def test_role_upgrade_invalidates_old_token():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    old_token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    provider.update_user_role("user-001", "hr_user")

    with pytest.raises(PermissionError, match="outdated"):
        provider.verify_token(old_token)


def test_role_change_does_not_invalidate_other_users_token():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    unaffected_token = provider.authenticate(
        "user-001",
        "synthetic-standard-credential",
    )

    provider.update_user_role("user-002", "standard_user")

    principal = provider.verify_token(unaffected_token)

    assert principal.user_id == "user-001"
    assert principal.role == "standard_user"


def test_invalid_role_update_is_rejected():
    provider = AuthenticationProvider(
        credentials=CREDENTIALS,
        signing_key=SIGNING_KEY,
    )

    with pytest.raises(ValueError):
        provider.update_user_role("user-002", "super_admin")

    with pytest.raises(ValueError):
        provider.update_user_role("unknown-user", "hr_user")
