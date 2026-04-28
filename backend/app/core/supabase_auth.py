"""
Verifies Supabase-issued JWTs using the project's JWKS endpoint.
Supabase rotated to asymmetric signing keys; we fetch the public key by kid
and verify with python-jose (which already ships with the cryptography backend).
"""
import threading
import time
from typing import Any, Dict, Optional

import requests
from jose import jwt, JWTError, ExpiredSignatureError
from jose.exceptions import JWTClaimsError

from app.core.config import settings

_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_fetched_at: float = 0.0
_jwks_lock = threading.Lock()
_JWKS_TTL = 3600  # refresh public keys every hour


def _get_jwks() -> Dict[str, Any]:
    global _jwks_cache, _jwks_fetched_at
    now = time.monotonic()
    with _jwks_lock:
        if _jwks_cache is None or (now - _jwks_fetched_at) > _JWKS_TTL:
            url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            _jwks_cache = resp.json()
            _jwks_fetched_at = now
        return _jwks_cache


def _find_key(kid: str) -> Optional[Dict[str, Any]]:
    jwks = _get_jwks()
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return key
    return None


def verify_supabase_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify a Supabase access token.
    Returns the claims dict on success, raises ValueError on any failure.
    """
    try:
        headers = jwt.get_unverified_headers(token)
    except JWTError as e:
        raise ValueError(f"Invalid token header: {e}") from e

    kid = headers.get("kid")
    if not kid:
        raise ValueError("Token missing kid header")

    key = _find_key(kid)
    if key is None:
        # Force refresh once in case keys were rotated and retry
        global _jwks_cache
        with _jwks_lock:
            _jwks_cache = None
        key = _find_key(kid)
        if key is None:
            raise ValueError("Unknown signing key")

    algorithm = key.get("alg", headers.get("alg", "RS256"))

    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=[algorithm],
            audience=settings.SUPABASE_JWT_AUD,
        )
    except ExpiredSignatureError:
        raise ValueError("Token has expired")
    except JWTClaimsError as e:
        raise ValueError(f"Token claims invalid: {e}") from e
    except JWTError as e:
        raise ValueError(f"Token verification failed: {e}") from e

    return claims
