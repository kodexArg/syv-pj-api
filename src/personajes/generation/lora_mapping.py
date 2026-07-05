"""Static tag -> LoRA mapping for portrait generation (ComfyUI/ZIT stack).

Config-as-data (ADR-006): a plain Python table, not the submodule `resources/`
(ADR-008 pins that to `syv-pj`; this table is local to the workflow assembler,
not part of the SyV lore catalog). Tags without an entry are ignored silently —
this is not a validation gate, just an opportunistic style enrichment.

Source: manual offline inventory of the ComfyUI models directory (kodex's
machine) at the time this table was written; not tracked in this repo.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoraSpec:
    file: str
    trigger: str | None
    strength_model: float
    strength_clip: float = 1.0


# tag -> LoraSpec. Keys are full tags (category/slug), matched verbatim.
TAG_LORA_MAPPING: dict[str, LoraSpec] = {
    "estilo/atmosfera": LoraSpec(
        file="atmosphere_loraholic.safetensors",
        trigger="atmosphere style",
        strength_model=0.6,
    ),
    "estilo/comic": LoraSpec(
        file="ComicT3_V4_Bradhamel.safetensors",
        trigger="Bradhamel art style",
        strength_model=0.75,
    ),
    "estilo/ilustracion": LoraSpec(
        file="IllusT1_v8_coniltralution.safetensors",
        trigger="coniltralution art style",
        strength_model=0.8,
    ),
}


def loras_for_tags(tags: list[str]) -> list[LoraSpec]:
    """Resolve tags to LoRA specs, in tag order. Unmapped tags are ignored (no error)."""
    return [TAG_LORA_MAPPING[tag] for tag in tags if tag in TAG_LORA_MAPPING]
