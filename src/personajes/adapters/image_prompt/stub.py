"""Deterministic placeholder adapter for `ImagePromptProvider` — no LLM.

Implements the three character-specific sub-blocks (2.a presentacion, 2.b LoRAs,
2.c vestimenta) as short, deterministic sentences derived from the context fields.
Mirrors `adapters/prose/stub.py`'s intent (TDD without a model) but stays far
below the ~450-600 token budget for the combined image prompt (ADR: api-plan),
since this text is only one of three parrafos concatenated into the final
CLIPTextEncode prompt.

"""

from __future__ import annotations

from ...ports.image_prompt import ImagePromptContext, ImagePromptSections


class StubImagePromptProvider:
    """An `ImagePromptProvider` that fabricates short deterministic prose."""

    async def write(self, context: ImagePromptContext) -> ImagePromptSections:
        presentacion = self._presentacion(context)
        loras = self._loras(context)
        vestimenta = self._vestimenta(context)
        return ImagePromptSections(
            presentacion=presentacion, loras=loras, vestimenta=vestimenta
        )

    def _presentacion(self, context: ImagePromptContext) -> str:
        rango = f"{context.rol or context.rango} " if (context.rol or context.rango) else ""
        faccion = f" de {context.faccion}" if context.faccion else ""
        return (
            f"{rango}{context.nombre}, {context.genero} de {context.edad} años"
            f"{faccion}, mirada firme, retrato bust-up 3/4."
        )

    def _loras(self, context: ImagePromptContext) -> str:
        if not context.lora_triggers:
            return "Sin referencias LoRA especificas para este personaje."
        triggers = ", ".join(context.lora_triggers)
        return f"Estilo reforzado con las referencias LoRA: {triggers}."

    def _vestimenta(self, context: ImagePromptContext) -> str:
        partes = []
        if context.tags:
            rasgos = ", ".join(tag.split(".")[-1] for tag in context.tags)
            partes.append(
                f"Vestimenta y porte acordes a sus rasgos ({rasgos}), "
                "equipo consistente con su rango y facción."
            )
        else:
            partes.append("Vestimenta sobria acorde a su rango y facción.")
        for parrafo in (context.rostro, context.figura, context.presencia):
            if parrafo:
                partes.append(parrafo)
        return " ".join(partes)
