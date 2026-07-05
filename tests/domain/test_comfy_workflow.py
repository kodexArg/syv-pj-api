"""Unit tests for the pure ComfyUI workflow assembler (no HTTP)."""

from __future__ import annotations

from personajes.domain.entities import Attributes, Character, Identity, Metadata
from personajes.generation.comfy_workflow import build_workflow


def _character(tags: list[str] | None = None, slug: str | None = "walter", extras: dict | None = None) -> Character:
    return Character(
        identity=Identity(name="Walter", gender="masculino", age=34, slug=slug, specialty="fusilero"),
        attributes=Attributes(cuerpo=5, mente=4, alma=5),
        metadata=Metadata(creado_en="2026-01-01T00:00:00Z"),
        tags=tags or ["faccion/confederados", "rango/fusilero"],
        extras=extras,
    )


def test_same_character_same_workflow():
    a = build_workflow(_character())
    b = build_workflow(_character())
    assert a == b


def test_lora_stack_from_tags():
    with_lora = build_workflow(_character(tags=["faccion/confederados", "estilo/atmosfera"]))
    without_lora = build_workflow(_character(tags=["faccion/confederados"]))

    def _lora_files(workflow: dict) -> set[str]:
        files = set()
        for node in workflow.values():
            if node.get("class_type") in ("LoraLoader", "LoraLoaderModelOnly"):
                lora_name = node.get("inputs", {}).get("lora_name")
                if lora_name:
                    files.add(lora_name)
        return files

    assert _lora_files(with_lora) - _lora_files(without_lora)

    # Tags without a mapped LoRA are ignored silently (no error, no extra nodes).
    unmapped = build_workflow(_character(tags=["faccion/confederados", "tag/inexistente-sin-mapeo"]))
    assert _lora_files(unmapped) == _lora_files(without_lora)


def test_seed_derived_from_character_seed_source():
    seeded_a = build_workflow(_character(slug=None, extras={"semilla": "alfa-7"}))
    seeded_b = build_workflow(_character(slug=None, extras={"semilla": "alfa-7"}))
    seeded_c = build_workflow(_character(slug=None, extras={"semilla": "beta-9"}))

    def _seed(workflow: dict) -> int:
        for node in workflow.values():
            if node.get("class_type") == "KSampler":
                return node["inputs"]["seed"]
        raise AssertionError("no KSampler node found")

    assert _seed(seeded_a) == _seed(seeded_b)
    assert _seed(seeded_a) != _seed(seeded_c)
