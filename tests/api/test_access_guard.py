"""Unit tests for the fail-closed Cloudflare Access JWT guard."""

from __future__ import annotations

import asyncio
import base64
import json

from personajes.api.access_guard import AccessConfig, verify_access_jwt

_NOW = 1_700_000_000.0
_TEAM_DOMAIN = "syv-team.cloudflareaccess.com"
_AUD = "aud-tag-123"
_EMAIL = "gcavedal@gmail.com"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _make_jwt(header: dict, payload: dict, sig: bytes = b"valid-sig") -> str:
    h = _b64url(json.dumps(header).encode("utf-8"))
    p = _b64url(json.dumps(payload).encode("utf-8"))
    s = _b64url(sig)
    return f"{h}.{p}.{s}"


def _valid_header(kid: str = "kid-1") -> dict:
    return {"alg": "RS256", "kid": kid, "typ": "JWT"}


def _valid_payload(
    *,
    iss: str = f"https://{_TEAM_DOMAIN}",
    aud: str | list[str] = _AUD,
    exp: float = _NOW + 300,
    nbf: float | None = _NOW - 10,
    email: str = _EMAIL,
) -> dict:
    body: dict = {"iss": iss, "aud": aud, "exp": exp, "email": email}
    if nbf is not None:
        body["nbf"] = nbf
    return body


def _config(
    allowed_email: str = _EMAIL,
    team_domain: str = _TEAM_DOMAIN,
    aud: str = _AUD,
) -> AccessConfig:
    return AccessConfig(allowed_email=allowed_email, team_domain=team_domain, aud=aud)


def test_unconfigured_fails_closed_with_403():
    for cfg in (
        _config(team_domain=""),
        _config(aud=""),
        _config(allowed_email=""),
    ):
        called = False

        async def fetch_jwks(_url: str) -> dict:
            nonlocal called
            called = True
            return {}

        async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
            return True

        ok, status, _detail = asyncio.run(
            verify_access_jwt(
                "anything",
                cfg,
                fetch_jwks=fetch_jwks,
                verify_rs256=verify_rs256,
                jwks_cache={},
                now=_NOW,
            )
        )
        assert ok is False
        assert status == 403
        assert called is False


def test_missing_header_returns_401():
    async def fetch_jwks(_url: str) -> dict:
        raise AssertionError("should not fetch JWKS")

    async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        raise AssertionError("should not verify signature")

    for token in (None, "", "   "):
        ok, status, _detail = asyncio.run(
            verify_access_jwt(
                token,
                _config(),
                fetch_jwks=fetch_jwks,
                verify_rs256=verify_rs256,
                jwks_cache={},
                now=_NOW,
            )
        )
        assert ok is False
        assert status == 401


def test_malformed_and_wrong_alg_return_403():
    async def fetch_jwks(_url: str) -> dict:
        return {"keys": []}

    async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        return True

    bad_tokens = [
        "not-a-jwt",
        "only.two",
        "!!!.@@@.###",
        _make_jwt({"alg": "HS256", "kid": "kid-1"}, _valid_payload()),
        _make_jwt({"alg": "none", "kid": "kid-1"}, _valid_payload()),
        _make_jwt({"alg": "RS256"}, _valid_payload()),
    ]
    for tok in bad_tokens:
        ok, status, _detail = asyncio.run(
            verify_access_jwt(
                tok,
                _config(),
                fetch_jwks=fetch_jwks,
                verify_rs256=verify_rs256,
                jwks_cache={},
                now=_NOW,
            )
        )
        assert ok is False
        assert status == 403


def test_invalid_claims_and_wrong_email_return_403():
    async def fetch_jwks(_url: str) -> dict:
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        return True

    bad_payloads = [
        _valid_payload(iss="https://evil.cloudflareaccess.com"),
        _valid_payload(aud="wrong-aud"),
        _valid_payload(aud=["other-1", "other-2"]),
        _valid_payload(exp=_NOW - 60),
        _valid_payload(nbf=_NOW + 120),
        _valid_payload(email="other@gmail.com"),
        _valid_payload(email="gcavedal@gmail.com.evil.com"),
    ]
    for payload in bad_payloads:
        tok = _make_jwt(_valid_header(), payload)
        ok, status, _detail = asyncio.run(
            verify_access_jwt(
                tok,
                _config(),
                fetch_jwks=fetch_jwks,
                verify_rs256=verify_rs256,
                jwks_cache={},
                now=_NOW,
            )
        )
        assert ok is False
        assert status == 403


def test_key_rotation_refreshes_jwks_once():
    cache = {
        "keys": {"kid-old": {"kid": "kid-old", "kty": "RSA"}},
        "fetched_at": _NOW - 60,
    }
    fetch_calls: list[str] = []

    async def fetch_jwks(url: str) -> dict:
        fetch_calls.append(url)
        return {"keys": [{"kid": "kid-2", "kty": "RSA"}]}

    async def verify_rs256(jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        return jwk.get("kid") == "kid-2"

    tok_rotated = _make_jwt(_valid_header("kid-2"), _valid_payload())
    ok, status, detail = asyncio.run(
        verify_access_jwt(
            tok_rotated,
            _config(),
            fetch_jwks=fetch_jwks,
            verify_rs256=verify_rs256,
            jwks_cache=cache,
            now=_NOW,
        )
    )
    assert (ok, status, detail) == (True, 200, _EMAIL)
    assert fetch_calls == [f"https://{_TEAM_DOMAIN}/cdn-cgi/access/certs"]

    # Missing kid even after refresh must fail closed with 403 (and not loop).
    stale_cache = {
        "keys": {"kid-1": {"kid": "kid-1", "kty": "RSA"}},
        "fetched_at": _NOW - 10,
    }
    tok_unknown = _make_jwt(_valid_header("kid-missing"), _valid_payload())
    ok2, status2, _detail2 = asyncio.run(
        verify_access_jwt(
            tok_unknown,
            _config(),
            fetch_jwks=fetch_jwks,
            verify_rs256=verify_rs256,
            jwks_cache=stale_cache,
            now=_NOW,
        )
    )
    assert ok2 is False
    assert status2 == 403
    assert len(fetch_calls) == 2


def test_invalid_signature_returns_403():
    async def fetch_jwks(_url: str) -> dict:
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        return False

    tok = _make_jwt(_valid_header(), _valid_payload())
    ok, status, _detail = asyncio.run(
        verify_access_jwt(
            tok,
            _config(),
            fetch_jwks=fetch_jwks,
            verify_rs256=verify_rs256,
            jwks_cache={},
            now=_NOW,
        )
    )
    assert ok is False
    assert status == 403


def test_valid_jwt_normalizes_case_and_supports_aud_list():
    captured: list[tuple[dict, bytes, bytes]] = []

    async def fetch_jwks(_url: str) -> dict:
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    async def verify_rs256(jwk: dict, msg: bytes, sig: bytes) -> bool:
        captured.append((jwk, msg, sig))
        return True

    cfg = AccessConfig(
        allowed_email="  GCavedal@gmail.com ",
        team_domain=f"https://{_TEAM_DOMAIN}/",
        aud=f" {_AUD} ",
    )
    tok = _make_jwt(
        _valid_header(),
        _valid_payload(aud=["other-aud", _AUD], email="GCavedal@Gmail.com"),
        sig=b"rs256-bytes",
    )
    ok, status, email = asyncio.run(
        verify_access_jwt(
            tok,
            cfg,
            fetch_jwks=fetch_jwks,
            verify_rs256=verify_rs256,
            jwks_cache={},
            now=_NOW,
        )
    )
    assert (ok, status, email) == (True, 200, "gcavedal@gmail.com")
    assert len(captured) == 1
    assert captured[0][2] == b"rs256-bytes"


def _service_payload(common_name: str) -> dict:
    body = _valid_payload()
    del body["email"]
    body["common_name"] = common_name
    body["sub"] = ""
    return body


def _run(tok: str, cfg: AccessConfig) -> tuple[bool, int, str]:
    async def fetch_jwks(_url: str) -> dict:
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    async def verify_rs256(_jwk: dict, _msg: bytes, _sig: bytes) -> bool:
        return True

    return asyncio.run(
        verify_access_jwt(
            tok, cfg, fetch_jwks=fetch_jwks, verify_rs256=verify_rs256, jwks_cache={}, now=_NOW
        )
    )


def test_configured_service_token_is_accepted():
    cfg = AccessConfig(
        allowed_email=_EMAIL, team_domain=_TEAM_DOMAIN, aud=_AUD,
        allowed_service_client_id="abc123.access",
    )
    tok = _make_jwt(_valid_header(), _service_payload("abc123.access"))
    assert _run(tok, cfg) == (True, 200, "abc123.access")


def test_service_token_rejected_when_unconfigured_or_unknown():
    tok = _make_jwt(_valid_header(), _service_payload("abc123.access"))
    assert _run(tok, _config())[:2] == (False, 403)
    other = AccessConfig(
        allowed_email=_EMAIL, team_domain=_TEAM_DOMAIN, aud=_AUD,
        allowed_service_client_id="zzz999.access",
    )
    assert _run(tok, other)[:2] == (False, 403)
    empty = _make_jwt(_valid_header(), _service_payload(""))
    blank = AccessConfig(allowed_email=_EMAIL, team_domain=_TEAM_DOMAIN, aud=_AUD, allowed_service_client_id="  ")
    assert _run(empty, blank)[:2] == (False, 403)
