"""Pure assembler: `Character` -> ComfyUI API-JSON workflow graph (ADR-006).

100% deterministic: no randomness beyond `PortableRng`, seeded from the
character's own seed source. No network call, no ComfyUI server contact — this
only builds the JSON payload that a caller could later `POST` to `/prompt`.

Stack confirmed against a live ComfyUI server (2026-07-11, smoke run):
Z-Image Turbo GGUF sampled fine, but decoding requires the `ae.safetensors`
VAE with an SD3-style latent — `qwen_image_vae` passes `/object_info`
validation yet crashes at VAEDecode (it expects a 5-dim latent while
`EmptyLatentImage` emits 4-dim). These values mirror the proven canonical
template in `syv-image-generation/workflows/`.
"""

from __future__ import annotations

from ..domain.entities import Character
from .lora_mapping import LoraSpec, loras_for_tags
from .rng import PortableRng

UNET_FILENAME = "zimageTurboByStable_2602Q8.gguf"
TEXT_ENCODER_FILENAME = "qwen_3_4b.safetensors"
TEXT_ENCODER_TYPE = "lumina2"
VAE_FILENAME = "ae.safetensors"

IMAGE_WIDTH = 704
IMAGE_HEIGHT = 960

SAMPLER_STEPS = 8
SAMPLER_CFG = 1
SAMPLER_NAME = "res_multistep"
SAMPLER_SCHEDULER = "simple"
AURAFLOW_SHIFT = 3.0

_ESTILO_COMUN = (
    "cinematic portrait photograph, chiaroscuro lighting, tenebrism, "
    "razor-sharp focal subject"
)
_CIERRE_COMUN = (
    "extremely blurred hazy background, oppressive darkness, single dramatic "
    "light spot on the subject, bust-up composition, three-quarter view"
)


def _character_seed_source(character: Character) -> str:
    """Same policy as canonization idempotency (services.py): prefer the stored
    `semilla`, fall back to the slug, so ephemerals without either still get a
    stable-per-call seed derived from identity."""
    extras = character.extras or {}
    semilla = extras.get("semilla")
    if semilla:
        return str(semilla)
    if character.identity.slug:
        return character.identity.slug
    return character.identity.name


def _compose_prompt(character: Character, lora_specs: list[LoraSpec]) -> str:
    """Placeholder deterministic body (f-strings, no AI) per mesa/api-plan.md:
    estilo comun + cuerpo (identidad + LoRAs + vestimenta) + cierre comun."""
    identity = character.identity
    presentacion = (
        f"{identity.name}, {identity.gender}, {identity.age} years old"
        + (f", {identity.specialty}" if identity.specialty else "")
    )
    triggers = ", ".join(spec.trigger for spec in lora_specs if spec.trigger)
    loras_block = f"art style: {triggers}" if triggers else ""
    vestimenta = "wearing standard field gear"

    body = ", ".join(part for part in (presentacion, loras_block, vestimenta) if part)
    return ", ".join(part for part in (_ESTILO_COMUN, body, _CIERRE_COMUN) if part)


def build_workflow(character: Character) -> dict:
    """Assemble the ComfyUI API-JSON graph for this character's portrait."""
    rng = PortableRng(_character_seed_source(character))
    seed = rng.randint(0, 2**32 - 1)

    lora_specs = loras_for_tags(character.tags)
    prompt = _compose_prompt(character, lora_specs)

    nodes: dict[str, dict] = {
        "1": {
            "class_type": "UnetLoaderGGUF",
            "inputs": {"unet_name": UNET_FILENAME},
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": TEXT_ENCODER_FILENAME, "type": TEXT_ENCODER_TYPE},
        },
        "3": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": VAE_FILENAME},
        },
    }

    model_link: list = ["1", 0]
    clip_link: list = ["2", 0]
    next_id = 4
    for spec in lora_specs:
        node_id = str(next_id)
        nodes[node_id] = {
            "class_type": "LoraLoader",
            "inputs": {
                "lora_name": spec.file,
                "strength_model": spec.strength_model,
                "strength_clip": spec.strength_clip,
                "model": model_link,
                "clip": clip_link,
            },
        }
        model_link = [node_id, 0]
        clip_link = [node_id, 1]
        next_id += 1

    sampling_id = str(next_id)
    nodes[sampling_id] = {
        "class_type": "ModelSamplingAuraFlow",
        "inputs": {"shift": AURAFLOW_SHIFT, "model": model_link},
    }
    model_link = [sampling_id, 0]
    next_id += 1

    positive_id = str(next_id)
    nodes[positive_id] = {
        "class_type": "CLIPTextEncode",
        "inputs": {"text": prompt, "clip": clip_link},
    }
    next_id += 1

    negative_id = str(next_id)
    nodes[negative_id] = {
        "class_type": "CLIPTextEncode",
        "inputs": {"text": "", "clip": clip_link},
    }
    next_id += 1

    latent_id = str(next_id)
    nodes[latent_id] = {
        "class_type": "EmptySD3LatentImage",
        "inputs": {"width": IMAGE_WIDTH, "height": IMAGE_HEIGHT, "batch_size": 1},
    }
    next_id += 1

    sampler_id = str(next_id)
    nodes[sampler_id] = {
        "class_type": "KSampler",
        "inputs": {
            "seed": seed,
            "steps": SAMPLER_STEPS,
            "cfg": SAMPLER_CFG,
            "sampler_name": SAMPLER_NAME,
            "scheduler": SAMPLER_SCHEDULER,
            "denoise": 1.0,
            "model": model_link,
            "positive": [positive_id, 0],
            "negative": [negative_id, 0],
            "latent_image": [latent_id, 0],
        },
    }
    next_id += 1

    decode_id = str(next_id)
    nodes[decode_id] = {
        "class_type": "VAEDecode",
        "inputs": {"samples": [sampler_id, 0], "vae": ["3", 0]},
    }
    next_id += 1

    save_id = str(next_id)
    nodes[save_id] = {
        "class_type": "SaveImage",
        "inputs": {"filename_prefix": "syv_retrato", "images": [decode_id, 0]},
    }

    return nodes
