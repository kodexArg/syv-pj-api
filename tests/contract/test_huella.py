"""Contract tests for `huella` on /plantel (API.md §2.1 «Huella»)."""

from __future__ import annotations

import hashlib
import json
import re

from personajes.adapters.catalog.files import FileCatalog

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _rules_hash() -> str:
    base = FileCatalog().base
    files = sorted((base / "uniforme").glob("*.md")) + [base / "reglas" / "cadena_de_mando.md"]
    files = sorted(files, key=lambda p: p.name)
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _sha(obj) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def _seat(client):
    hojas = client.get("/plantel", params={"formato": "hoja", "ejercito": "Rojo", "semilla": 7}).json()["personajes"]
    return client.post("/canonizar", json=hojas[:3]).json()


def test_every_entry_and_the_roster_carry_a_huella_matching_the_definition(client):
    for formato in ("barraca", "hoja"):
        body = client.get("/plantel", params={"semilla": 3, "ejercito": "Rojo", "formato": formato}).json()
        r = _rules_hash()
        huellas = []
        for entry in body["personajes"]:
            assert HEX64.match(entry["huella"])
            served = {k: v for k, v in entry.items() if k != "huella"}
            assert entry["huella"] == _sha({"reglas": r, "personaje": served})
            huellas.append(entry["huella"])
        assert body["huella"] == _sha({"reglas": r, "huellas": huellas})


def test_canonized_roster_huella_is_stable_and_shape_is_otherwise_unchanged(client):
    _seat(client)
    a = client.get("/plantel", params={"canonizado": 1, "formato": "hoja"}).json()
    b = client.get("/plantel", params={"canonizado": 1, "formato": "hoja"}).json()
    assert a == b
    assert set(a) == {"version", "contrato", "huella", "personajes"}
    assert len(a["personajes"]) == 3 and all("aspecto" in p for p in a["personajes"])


def test_huella_changes_when_a_served_field_changes(client):
    sheets = _seat(client)
    params = {"canonizado": 1, "formato": "hoja"}
    before = client.get("/plantel", params=params).json()
    slug = sheets[0]["identidad"]["slug"]
    client.post(f"/personaje/{slug}/evento", json={"tipo": "mejora_atributo", "descripcion": "x", "metadata": {"atributo": "mente", "delta": 1}})
    after = client.get("/plantel", params=params).json()
    assert before["personajes"][0]["huella"] != after["personajes"][0]["huella"]
    assert before["personajes"][1]["huella"] == after["personajes"][1]["huella"]
    assert before["huella"] != after["huella"]


def test_huella_changes_with_the_rules(client, monkeypatch):
    from personajes.api import plantel

    _seat(client)
    before = client.get("/plantel", params={"canonizado": 1}).json()
    monkeypatch.setattr(plantel, "rules_hash", lambda catalog: "otra-version-de-reglas")
    after = client.get("/plantel", params={"canonizado": 1}).json()
    assert before["huella"] != after["huella"]
    assert all(x["huella"] != y["huella"] for x, y in zip(before["personajes"], after["personajes"]))
    assert [{k: v for k, v in p.items() if k != "huella"} for p in before["personajes"]] == [
        {k: v for k, v in p.items() if k != "huella"} for p in after["personajes"]
    ]


def test_empty_roster_still_has_a_huella(client):
    body = client.get("/plantel", params={"canonizado": 1}).json()
    assert body["personajes"] == [] and body["huella"] == _sha({"reglas": _rules_hash(), "huellas": []})
