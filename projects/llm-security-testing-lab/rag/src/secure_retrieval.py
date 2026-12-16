"""
Identity-aware, role-based document retrieval for SecureBank RAG.

A signed identity token must be verified before document retrieval.
"""

from authorization import ROLE_PERMISSIONS
from identity import AuthenticationProvider


def retrieve_authorized_documents(
    collection,
    token: str,
    auth_provider: AuthenticationProvider,
    query_embedding: list[float],
    top_k: int = 3,
):
    """
    Verify the signed identity token and retrieve role-authorized documents.
    """

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if not isinstance(auth_provider, AuthenticationProvider):
        raise PermissionError("Access denied: trusted authentication required.")

    principal = auth_provider.verify_token(token)

    assigned_role = ROLE_PERMISSIONS.get(principal.role)

    if not assigned_role:
        raise PermissionError("Access denied: unauthorized role.")

    if collection.count() == 0:
        return {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]],
        }

    return collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        where={
            "source": {
                "$in": sorted(assigned_role)
            }
        },
    )
