"""The image-prompt port — the async I/O boundary for the portrait's prose.

Mirrors `ports/prose.py` (ADR-006). The workflow builder (`generation/`, Frente A)
composes the ComfyUI graph with deterministic placeholder text; this port is where
an AI-generated replacement for the character-specific paragraph (2.a/2.b/2.c) will
plug in without touching the domain or the workflow assembler.

"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class ImagePromptContext:
    """Everything needed to write the character-specific portrait paragraph.

    Mirrors the level-2 inputs of `hoja-personaje.md` §2.6: 2.a (presentación)
    reads identidad + atributos + tags; 2.c (vestimenta y espíritu) reads
    equipo (tags) + `apariencia.{rostro,figura,presencia}`.

    `lora_triggers` arrives already resolved (tag -> trigger word), so this port
    never depends on `generation/lora_mapping.py` — that mapping is Frente A's
    concern. `metadatos` carries optional extra anchors, same convention as
    `ProseContext`.
    """

    nombre: str
    genero: str
    edad: int
    faccion: str | None
    rango: str | None
    rol: str | None = None
    cuerpo: int | None = None
    mente: int | None = None
    alma: int | None = None
    rostro: str | None = None
    figura: str | None = None
    presencia: str | None = None
    tags: list[str] = field(default_factory=list)
    lora_triggers: list[str] = field(default_factory=list)
    metadatos: dict = field(default_factory=dict)



# Word-count proxy for the ~450-600 token budget (Qwen3-4B tokenizer averages
# roughly 1.3 tokens/word for Spanish/English prose); 450 words stays safely
# under even the conservative 450-token cap end of that range. This is a port
# invariant, not just a property of the stub: every `ImagePromptProvider`
# (stub today, an LLM adapter tomorrow) must produce sections that fit.
WORD_BUDGET = 450


@dataclass
class ImagePromptSections:
    """The three sub-blocks of the character paragraph (2.a/2.b/2.c)."""

    presentacion: str
    loras: str
    vestimenta: str

    def __post_init__(self) -> None:
        total_words = (
            len(self.presentacion.split())
            + len(self.loras.split())
            + len(self.vestimenta.split())
        )
        if total_words > WORD_BUDGET:
            raise ValueError(
                f"combined image-prompt sections exceed the {WORD_BUDGET}-word "
                f"budget: {total_words} words"
            )


@runtime_checkable
class ImagePromptProvider(Protocol):
    """Writes the three character-specific sub-blocks of the image prompt."""

    async def write(self, context: ImagePromptContext) -> ImagePromptSections: ...
