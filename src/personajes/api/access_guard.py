"""Fail-closed Cloudflare Access JWT verification guard (RS256 via injected callbacks)."""

from __future__ import annotations

import base64
import binascii
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

_JWKS_TTL_SECONDS = 3600
_CLOCK_SKEW_SECONDS = 30

JwksFetcher = Callable[[str], Awaitable[dict]]
Rs256Verifier = Callable[[dict, bytes, bytes], Awaitable[bool]]


def _normalize_team_domain(raw: str) -> str:
    domain = raw.strip()
    for prefix in ("https://", "http://"):
        if domain.lower().startswith(prefix):
            domain = domain[len(prefix) :]
            break
    return domain.rstrip("/")


@dataclass(frozen=True)
class AccessConfig:
    """Cloudflare Access validation parameters read from Worker env."""

    allowed_email: str
    team_domain: str
    aud: str
    allowed_service_client_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed_email", self.allowed_email.strip().lower())
        object.__setattr__(self, "team_domain", _normalize_team_domain(self.team_domain))
        object.__setattr__(self, "aud", self.aud.strip())
        object.__setattr__(self, "allowed_service_client_id", self.allowed_service_client_id.strip())

    @property
    def is_configured(self) -> bool:
        return bool(self.allowed_email and self.team_domain and self.aud)


def _b64url_decode(segment: str) -> bytes:
    if not segment or len(segment) % 4 == 1:
        raise ValueError("invalid base64url segment length")
    padded = segment + "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _decode_jwt_parts(token: str) -> tuple[dict, dict, bytes, bytes]:
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("JWT must have 3 segments")
    h_b64, p_b64, s_b64 = parts
    header = json.loads(_b64url_decode(h_b64).decode("utf-8"))
    payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    signature = _b64url_decode(s_b64)
    if not isinstance(header, dict) or not isinstance(payload, dict) or not signature:
        raise ValueError("JWT structure invalid")
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    return header, payload, signature, signing_input


def _is_valid_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _index_keys(jwks: dict) -> dict[str, dict]:
    raw_keys = jwks.get("keys")
    if not isinstance(raw_keys, list):
        return {}
    indexed: dict[str, dict] = {}
    for entry in raw_keys:
        if isinstance(entry, dict):
            kid = entry.get("kid")
            if isinstance(kid, str) and kid:
                indexed[kid] = entry
    return indexed


async def verify_access_jwt(
    token: str | None,
    config: AccessConfig,
    *,
    fetch_jwks: JwksFetcher,
    verify_rs256: Rs256Verifier,
    jwks_cache: dict,
    now: float | None = None,
) -> tuple[bool, int, str]:
    """Validate a `Cf-Access-Jwt-Assertion` token fail-closed.

    Accepts the allowed email or, when configured, one Access Service Token
    (its `common_name` is the token's client ID). Returns `(ok, http_status, detail_or_identity)`.
    """
    if not config.is_configured:
        return False, 403, "Cloudflare Access not configured"

    if not token or not token.strip():
        return False, 401, "Missing Cf-Access-Jwt-Assertion header"

    try:
        header, payload, signature, signing_input = _decode_jwt_parts(token)
    except (ValueError, TypeError, UnicodeDecodeError, binascii.Error, json.JSONDecodeError):
        return False, 403, "Malformed Access JWT"

    if header.get("alg") != "RS256":
        return False, 403, "Unsupported Access JWT algorithm"

    kid = header.get("kid")
    if not isinstance(kid, str) or not kid.strip():
        return False, 403, "Missing Access JWT key ID"

    iss = payload.get("iss")
    if not isinstance(iss, str) or iss.rstrip("/") != f"https://{config.team_domain}":
        return False, 403, "Invalid Access JWT issuer"

    aud_claim = payload.get("aud")
    aud_matches = (aud_claim == config.aud) or (
        isinstance(aud_claim, list) and config.aud in aud_claim
    )
    if not aud_matches:
        return False, 403, "Invalid Access JWT audience"

    current = time.time() if now is None else now
    exp = payload.get("exp")
    if not _is_valid_number(exp) or current > exp + _CLOCK_SKEW_SECONDS:
        return False, 403, "Expired Access JWT"

    nbf = payload.get("nbf")
    if nbf is not None and (not _is_valid_number(nbf) or nbf > current + _CLOCK_SKEW_SECONDS):
        return False, 403, "Access JWT not yet valid"

    email = payload.get("email")
    common_name = payload.get("common_name")
    if isinstance(email, str) and email.strip().lower() == config.allowed_email:
        identity = email.strip().lower()
    elif (
        config.allowed_service_client_id
        and isinstance(common_name, str)
        and common_name.strip() == config.allowed_service_client_id
    ):
        identity = config.allowed_service_client_id
    else:
        return False, 403, "Forbidden Access identity"

    certs_url = f"https://{config.team_domain}/cdn-cgi/access/certs"
    cached_keys = jwks_cache.get("keys")
    fetched_at = jwks_cache.get("fetched_at")
    cache_fresh = (
        isinstance(cached_keys, dict)
        and _is_valid_number(fetched_at)
        and (current - fetched_at) < _JWKS_TTL_SECONDS
    )

    refreshed = False
    keys = cached_keys if cache_fresh else {}
    if not cache_fresh:
        try:
            jwks_data = await fetch_jwks(certs_url)
        except Exception:
            return False, 403, "Access signing keys unavailable"
        if not isinstance(jwks_data, dict):
            return False, 403, "Invalid Access JWKS response"
        keys = _index_keys(jwks_data)
        jwks_cache["keys"] = keys
        jwks_cache["fetched_at"] = current
        refreshed = True

    jwk = keys.get(kid)
    if jwk is None and not refreshed:
        try:
            jwks_data = await fetch_jwks(certs_url)
        except Exception:
            return False, 403, "Access signing keys unavailable"
        if not isinstance(jwks_data, dict):
            return False, 403, "Invalid Access JWKS response"
        keys = _index_keys(jwks_data)
        jwks_cache["keys"] = keys
        jwks_cache["fetched_at"] = current
        jwk = keys.get(kid)

    if jwk is None:
        return False, 403, "Unknown Access signing key"

    try:
        verified = await verify_rs256(jwk, signing_input, signature)
    except Exception:
        return False, 403, "Access JWT verification failed"

    if not verified:
        return False, 403, "Invalid Access JWT signature"

    return True, 200, identity
