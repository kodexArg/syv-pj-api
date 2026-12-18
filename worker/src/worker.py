"""Cloudflare Python Worker entrypoint for syv-personajes (ADR-005, ADR-009).

The FastAPI engine runs unchanged behind the Pyodide ASGI bridge: `asgi.fetch`
drives the app per request and injects the Worker `env` into the ASGI scope, so
`api/deps.py` can pick the D1 storage adapter (`env.DB`) per request. No uvicorn.

Before hitting FastAPI, every request passes through a fail-closed Cloudflare
Access RS256 JWT guard (`personajes.api.access_guard`) that validates
`Cf-Access-Jwt-Assertion` against `CF_ACCESS_TEAM_DOMAIN`, `CF_ACCESS_AUD`,
and `CF_ACCESS_ALLOWED_EMAIL`, or the Service Token in `CF_ACCESS_SERVICE_CLIENT_ID`.

Two env knobs are set before importing the app:
  - `KDX_RUNTIME=worker` so the lifespan skips the local-SQLite catalog seed
    (D1 is per-request, not available at startup; the /meta routes read the
    catalog straight from the bundled `resources/`).
  - `KDX_RESOURCES_PATH` pointed at the `resources/` bundled next to this file,
    so `FileCatalog` finds the catalog in the Pyodide virtual filesystem.
"""

import json
import os
import time
from pathlib import Path

os.environ["KDX_RUNTIME"] = "worker"
os.environ.setdefault(
    "KDX_RESOURCES_PATH", str(Path(__file__).resolve().parent / "resources")
)

from personajes.api.access_guard import AccessConfig, verify_access_jwt  # noqa: E402
from personajes import telemetry  # noqa: E402
from personajes.api.app import app  # noqa: E402

from workers import Response, WorkerEntrypoint  # noqa: E402


def _warm_catalog() -> None:
    """Parse the bundled catalog at import time, so it lands in the Python snapshot
    (`python_dedicated_snapshot`) instead of being re-parsed by every new isolate."""
    from personajes.api.deps import _catalog

    catalog = _catalog()
    for load in (catalog.reglas, catalog.uniforme, catalog.rangos, catalog.facciones,
                 catalog.subfacciones, catalog.especialidades, catalog.rules_digest, catalog.apellidos):
        load()
    for categoria in ("escuadra", "aspecto", "habilidad", "entrenamiento", "equipo", "rasgo", "ascendencia"):
        catalog.categoria(categoria)
    for genero in ("masculino", "femenino"):
        catalog.nombres(genero)


try:
    _warm_catalog()
except Exception:  # a cold catalog is slower, never fatal
    pass

_JWKS_CACHE: dict = {}


async def _fetch_jwks(url: str) -> dict:
    from workers import fetch

    resp = await fetch(url)
    if resp.status != 200:
        raise RuntimeError(f"JWKS fetch returned HTTP {resp.status}")
    data = await resp.json()
    return data.to_py() if hasattr(data, "to_py") else data


_KEY_CACHE: dict = {}


async def _verify_rs256(jwk: dict, signing_input: bytes, signature: bytes) -> bool:
    from js import Object, crypto
    from pyodide.ffi import to_js

    cache_key = (jwk.get("kid"), jwk.get("n"))
    key = _KEY_CACHE.get(cache_key)
    if key is None:  # importKey once per isolate and signing key
        jwk_js = to_js(jwk, dict_converter=Object.fromEntries)
        alg_js = to_js(
            {"name": "RSASSA-PKCS1-v1_5", "hash": {"name": "SHA-256"}},
            dict_converter=Object.fromEntries,
        )
        key = await crypto.subtle.importKey("jwk", jwk_js, alg_js, False, to_js(["verify"]))
        _KEY_CACHE[cache_key] = key
    return bool(
        await crypto.subtle.verify(
            "RSASSA-PKCS1-v1_5",
            key,
            to_js(signature),
            to_js(signing_input),
        )
    )


def _env_str(env, name: str) -> str:
    val = getattr(env, name, "")
    return val if isinstance(val, str) else ""


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        import asgi

        config = AccessConfig(
            allowed_email=_env_str(self.env, "CF_ACCESS_ALLOWED_EMAIL"),
            team_domain=_env_str(self.env, "CF_ACCESS_TEAM_DOMAIN"),
            aud=_env_str(self.env, "CF_ACCESS_AUD"),
            allowed_service_client_id=_env_str(self.env, "CF_ACCESS_SERVICE_CLIENT_ID"),
        )
        token = request.js_object.headers.get("cf-access-jwt-assertion")
        if not isinstance(token, str):
            token = None

        started = time.perf_counter()
        ok, status, detail = await verify_access_jwt(
            token,
            config,
            fetch_jwks=_fetch_jwks,
            verify_rs256=_verify_rs256,
            jwks_cache=_JWKS_CACHE,
        )
        if not ok:
            return Response(
                json.dumps({"detail": detail}),
                status=status,
                headers={"content-type": "application/json"},
            )

        telemetry.guard_ms.set((time.perf_counter() - started) * 1000)
        return await asgi.fetch(app, request.js_object, self.env)
