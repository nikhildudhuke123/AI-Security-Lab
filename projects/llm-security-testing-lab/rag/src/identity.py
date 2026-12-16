"""
Signed identity tokens with expiration, revocation and role management.

Offline SecureBank RAG security lab simulation.
Not production authentication.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass


USER_ROLES = {
    "user-001": "standard_user",
    "user-002": "hr_user",
}

VALID_ROLES = {"standard_user", "hr_user"}


@dataclass(frozen=True)
class VerifiedPrincipal:
    user_id: str
    role: str


class AuthenticationProvider:

    def __init__(
        self,
        credentials: dict[str, str],
        signing_key: bytes,
        token_ttl_seconds: int = 900,
    ):
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("Signing key must contain at least 32 bytes.")

        if (
            not isinstance(token_ttl_seconds, int)
            or isinstance(token_ttl_seconds, bool)
            or token_ttl_seconds <= 0
        ):
            raise ValueError("Token lifetime must be a positive integer.")

        self._credentials = credentials.copy()
        self._signing_key = signing_key
        self._token_ttl_seconds = token_ttl_seconds
        self._revoked_tokens = set()

        # Each user has a token version.
        # Changing the user's role increments this version.
        self._user_token_versions = {
            user_id: 0 for user_id in USER_ROLES
        }

        self._user_roles = USER_ROLES.copy()

    @staticmethod
    def _encode(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

    @staticmethod
    def _decode(value: str) -> bytes:
        padding = "=" * (-len(value) % 4)
        return base64.urlsafe_b64decode(value + padding)

    def _sign(self, payload: str) -> str:
        signature = hmac.new(
            self._signing_key,
            payload.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        return self._encode(signature)

    def authenticate(self, user_id: str, credential: str) -> str:

        if not user_id or not credential:
            raise PermissionError("Authentication failed.")

        expected_credential = self._credentials.get(user_id)

        if (
            expected_credential is None
            or not hmac.compare_digest(expected_credential, credential)
        ):
            raise PermissionError("Authentication failed.")

        role = self._user_roles.get(user_id)

        if role is None:
            raise PermissionError("Access denied: no assigned role.")

        now = int(time.time())

        claims = {
            "user_id": user_id,
            "role": role,
            "iat": now,
            "exp": now + self._token_ttl_seconds,
            "jti": secrets.token_urlsafe(16),
            "ver": self._user_token_versions[user_id],
        }

        payload_bytes = json.dumps(
            claims,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        payload = self._encode(payload_bytes)
        signature = self._sign(payload)

        return f"{payload}.{signature}"

    def update_user_role(self, user_id: str, new_role: str) -> None:
        """
        Update a user's role and invalidate all previously issued tokens.

        This method represents a trusted administrative operation.
        It must never be exposed directly to an unauthenticated caller.
        """

        if user_id not in self._user_roles:
            raise ValueError("Unknown user.")

        if new_role not in VALID_ROLES:
            raise ValueError("Invalid role.")

        if self._user_roles[user_id] != new_role:
            self._user_roles[user_id] = new_role
            self._user_token_versions[user_id] += 1

    def revoke_token(self, token: str) -> None:
        """Revoke an individual valid token."""

        principal, token_id, version = self._verify_token_claims(token)
        self._revoked_tokens.add(token_id)

    def _verify_token_claims(self, token: str):
        """Verify signature, expiry, role and token version."""

        if not isinstance(token, str):
            raise PermissionError("Access denied: invalid identity token.")

        try:
            payload, supplied_signature = token.split(".", 1)

            expected_signature = self._sign(payload)

            if not hmac.compare_digest(
                supplied_signature,
                expected_signature,
            ):
                raise PermissionError("Access denied: invalid token signature.")

            claims = json.loads(self._decode(payload))

            user_id = claims["user_id"]
            role = claims["role"]
            issued_at = claims["iat"]
            expires_at = claims["exp"]
            token_id = claims["jti"]
            token_version = claims["ver"]

            if (
                not isinstance(user_id, str)
                or not isinstance(role, str)
                or not isinstance(issued_at, int)
                or isinstance(issued_at, bool)
                or not isinstance(expires_at, int)
                or isinstance(expires_at, bool)
                or not isinstance(token_id, str)
                or not token_id
                or not isinstance(token_version, int)
                or isinstance(token_version, bool)
            ):
                raise PermissionError("Access denied: invalid token claims.")

            now = int(time.time())

            if issued_at > now or expires_at <= now or expires_at <= issued_at:
                raise PermissionError("Access denied: token expired or invalid.")

            expected_role = self._user_roles.get(user_id)
            expected_version = self._user_token_versions.get(user_id)

            # Check token version first so role changes invalidate
            # previously issued tokens with a clear reason.
            if expected_version is None or token_version != expected_version:
                raise PermissionError("Access denied: token version is outdated.")

            if expected_role is None or role != expected_role:
                raise PermissionError("Access denied: invalid role assignment.")

            principal = VerifiedPrincipal(
                user_id=user_id,
                role=role,
            )

            return principal, token_id, token_version

        except PermissionError:
            raise
        except Exception as exc:
            raise PermissionError(
                "Access denied: invalid identity token."
            ) from exc

    def verify_token(self, token: str) -> VerifiedPrincipal:
        """Verify token and reject expired, revoked or outdated tokens."""

        principal, token_id, version = self._verify_token_claims(token)

        if token_id in self._revoked_tokens:
            raise PermissionError("Access denied: token has been revoked.")

        return principal
