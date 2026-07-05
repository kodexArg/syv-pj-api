"""Contract tests for GET /personaje/{slug}/workflow (see api-plan.md proposal, ADR-003)."""

from __future__ import annotations


def _canonizar(client) -> dict:
    efimero = client.get("/personaje", params={"faccion": "confederados", "rango": "fusilero"}).json()
    return client.post("/canonizar", json=efimero).json()


def test_workflow_404_unknown_slug(client):
    resp = client.get("/personaje/no-existe/workflow")
    assert resp.status_code == 404


def test_workflow_200_shape(client):
    canonico = _canonizar(client)
    slug = canonico["identidad"]["slug"]

    resp = client.get(f"/personaje/{slug}/workflow")
    assert resp.status_code == 200
    body = resp.json()

    class_types = {node["class_type"] for node in body.values()}
    assert "KSampler" in class_types
    assert "CLIPTextEncode" in class_types
    assert "SaveImage" in class_types


def test_workflow_seed_matches_character_seed(client):
    canonico = _canonizar(client)
    slug = canonico["identidad"]["slug"]

    a = client.get(f"/personaje/{slug}/workflow").json()
    b = client.get(f"/personaje/{slug}/workflow").json()

    def _seed(workflow: dict) -> int:
        for node in workflow.values():
            if node["class_type"] == "KSampler":
                return node["inputs"]["seed"]
        raise AssertionError("no KSampler node found")

    assert _seed(a) == _seed(b)
