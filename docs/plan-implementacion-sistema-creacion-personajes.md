---
title: IMPLEMENTACIÓN DEL SISTEMA DE CREACIÓN DE PERSONAJES
folder: syv-pj-api/docs
description: Plan maestro por fases para que el creador de personajes funcione end-to-end en desarrollo — datos deterministas/filtrados, historia por LLM gratuito y retrato por ComfyUI, persistido y visible en el frontend.
---

# IMPLEMENTACIÓN DEL SISTEMA DE CREACIÓN DE PERSONAJES

**Definición de terminado:** en desarrollo local, un usuario crea un personaje y obtiene
(a) **datos deterministas** (reproducibles por semilla) **y/o filtrados** (facción/rango/tags),
(b) una **historia de 120–200 palabras generada por un LLM gratuito**, y
(c) un **retrato generado por ComfyUI** — todo **persistido** y **visible en el frontend**.

Alcance: entorno de desarrollo. La producción (Workers/D1/R2) queda anotada como "twin" donde corresponde, nunca como bloqueo.

---

## 0 · Estado de partida (auditado 2026-07-11)

| Capa | Estado | Detalle |
|---|---|---|
| Datos procedurales | ✅ Completo | 8 fases con semilla reproducible; filtros `faccion/rango/tag[]` con 409 en combos inviables; `POST /canonizar` idempotente; 306 tests verdes. |
| Historia (descripción) | ❌ Stub | `StubProseProvider` (lorem ipsum) tras el puerto `ProseProvider`; no existe ningún adapter LLM ni cliente HTTP runtime (`httpx` es solo dev). |
| Retrato | ❌ A medias | `GET /personaje/{slug}/workflow` arma el JSON de ComfyUI y ahí termina: nada lo ejecuta, nada persiste imagen. El puerto `ImagePromptProvider` está cableado pero **nadie lo consume**; la cadena de LoRAs es **siempre vacía** (el mapping usa claves `estilo/*` que el pipeline nunca emite). |
| Frontend | ❌ Scaffold | Astro 7 + Svelte 5 + Tailwind 4 + shadcn-svelte configurado con **cero componentes instalados**; una sola card (facciones) vía proxy `/api` → `127.0.0.1:8010`. |
| ComfyUI local | ⚠️ Harness listo, servidor apagado | `comfyctl` + `run_workflow.py` + plantilla ZIT canónica; stack Z-Image Turbo completo en disco (GGUF Q8, qwen_3_4b, ae.safetensors, sliders); **cero nodos de identidad** instalados. |
| Contrato | ⚠️ Gobernanza | `API.md` es symlink de solo lectura al SSOT en `syv-pj` (ADR-003): todo delta pasa por PR a `syv-pj` con aprobación de kodex. `docs/prompt-imagen.md` está referenciado por la spec pero **no existe**. |

### Pipeline objetivo

```mermaid
flowchart LR
    FE[Frontend<br/>formulario + ficha] -->|GET /generar<br/>faccion·rango·tags·semilla| API[syv-pj-api]
    API --> DET[Datos deterministas<br/>8 fases + semilla]
    DET --> LLM[ProseProvider<br/>LLM gratuito → historia]
    FE -->|POST /canonizar| DB[(SQLite dev)]
    FE -->|POST /personaje/slug/retrato| PG[Puerto PortraitGenerator]
    PG -->|POST /prompt · poll /history · GET /view| COMFY[ComfyUI local<br/>Perfil de Retrato v1]
    COMFY --> IMG[PNG → var/retratos/]
    IMG -->|GET /personaje/slug/retrato| FE
```

---

## Mapa de fases

| Fase | Produce | Depende de |
|---|---|---|
| **F0** Entorno en pie | 3 procesos vivos + baseline manual | — |
| **F1** Cierre de contrato de datos | 1 PR única a `syv-pj` con todos los deltas | F0 |
| **F2** Historia por LLM gratuito | `ProseProvider` real + bake-off | F0 |
| **F3** I+D ComfyUI | **Perfil de Retrato v1** congelado | F0 |
| **F4** Integración API ↔ ComfyUI | generar/persistir/servir retrato | F3 (perfil) · F1 (contrato) |
| **F5** Frontend | flujo completo clickeable | F0 (5.1–5.2) · F4 (5.3) |
| **F6** Validación E2E | guión de humo aprobado | todas |

```mermaid
flowchart LR
    F0 --> F1 & F2 & F3 & F51[F5.1-5.2 creador]
    F3 --> F4
    F1 --> F4
    F4 --> F53[F5.3-5.4 retrato + listado]
    F2 & F51 & F53 --> F6
```

Tras F0, **F2, F3 y F5.1–5.2 corren en paralelo**. F3 es el camino crítico.

---

## Fase 0 — Entorno de desarrollo en pie

**0.1 API** — `cd ~/SyV/syv-pj-api && git submodule update --init --recursive && uv sync`, luego
`KDX_RUNTIME=local uv run uvicorn personajes.api.app:app --host 127.0.0.1 --port 8010`
(el proxy del frontend apunta a 8010). Verificar: `uv run python -m pytest` → 306 passed.

**0.2 Frontend** — `cd ~/SyV/syv-pj-frontend && bun install && bun run dev` → `localhost:4321` muestra las facciones a través de `/api` (bun siempre, nunca npm).

**0.3 ComfyUI** — `comfyctl start --listen 0.0.0.0 --port 8188 --enable-manager`; verificar `curl 127.0.0.1:8188/system_stats`. Higiene pendiente de confirmación de kodex: borrar `ernieErnieTurboGGUF_ernieImage.gguf` (0 bytes) y el HTML extraviado en `models/checkpoints/`.

**0.4 Humo del eslabón existente** — canonizar un personaje → `GET /personaje/{slug}/workflow` → `run_workflow.py` → ¿sale un PNG? Este paso valida los TODO de `comfy_workflow.py` (nombre del UNET, dimensiones) contra `/object_info` y expone la **discrepancia de stacks** (ver F3.1). Si el JSON del API no corre tal cual, el delta se documenta — es insumo de F3, no bloqueo.

**Salida:** API + frontend + ComfyUI vivos; baseline generado a mano o delta documentado.

---

## Fase 1 — Datos deterministas y filtrados: cierre de contrato

La capa de datos ya está completa; lo que falta es **contrato**, no código.

- **1.1 Retención de semilla** — resolver la contradicción de la spec: `/workflow` exige la semilla, pero la canonización la "descarta" (hoy sobrevive de facto en `extras.semilla`). Propuesta: retenerla en `extras`, no expuesta por defecto.
- **1.2 Listado** — `GET /personajes` (hoy solo existe `GET /personaje/{slug}`; el frontend no puede navegar lo persistido).
- **1.3 Apariencia** — exponer el bloque `apariencia` (rostro/figura/presencia) en el contrato Pydantic; `MODEL.md` ya lo marca "pendiente downstream".
- **1.4 Una sola PR de contrato a `syv-pj`** (ADR-003) empaquetando **todos** los deltas del plan: 1.1 + 1.2 + 1.3 + endpoints de retrato (F4) + `docs/prompt-imagen.md` (F3). kodex aprueba una vez, no cinco.

**Salida:** PR de contrato aprobada y mergeada.

---

## Fase 2 — Historia por LLM gratuito (`ProseProvider` real)

- **2.1 Arquitectura** — un único adapter **OpenAI-compatible** con `base_url` conmutable: el proveedor pasa a ser configuración, no código. Ranking verificado (jul-2026):
  1. **Cloudflare Workers AI** (default recomendado): 10.000 neuronas/día gratis ≈ ~700 req/día en clase 8B; REST para dev local y binding nativo `env.AI` como twin de producción — un solo vendor con la plataforma ya usada.
  2. **Groq** (fallback): `llama-3.3-70b-versatile` 1.000 req/día sin tarjeta; el mejor límite duro a calidad real.
  3. **Gemini Flash**: la mejor prosa castellana, pero free tier volátil (Pro salió del free en abr-2026; cuotas recortadas 50–80 % en dic-2025) — opcional.
  4. OpenRouter `:free`: descartado (50 req/día).
- **2.2 Implementación** — `adapters/prose/openai_compat.py` con `httpx` (pasa a dependencia runtime); knobs `KDX_LLM_PROVIDER / KDX_LLM_MODEL / KDX_LLM_API_KEY` siguiendo el patrón de `deps.py`; plantilla de prompt como **archivo de datos** (MD/YAML, regla del repo): voseo rioplatense, 120–200 palabras, `ProseContext` completo, tono SyV. El stub queda para tests.
- **2.3 Bake-off de castellano** — mismas ~5 `ProseContext` contra Workers AI (GLM-4.7-Flash / Llama 3.3 70B / gpt-oss-120b), Groq 70B y Gemini Flash; kodex lee y elige el default. Media hora, una sola vez.
- **2.4 Cableado** — `deps.py:_prose()` conmuta por env; `GET /generar` devuelve historia real en dev. Twin de producción (binding `ai` en `wrangler.jsonc`) anotado, fuera de alcance.

**Salida:** historia real, en tono, a costo cero.

---

## Fase 3 — I+D ComfyUI: del baseline al Perfil de Retrato v1 ← el corazón

Loop experimental con **gate humano**: converge cuando kodex aprueba contra criterios escritos, no cuando "compila".

- **3.0 Brief estético — definir qué quiero** — sesión corta con `syv-design-system-agnostic-version` cargado; se escriben **criterios de aceptación medibles**: encuadre (bust-up 3/4), luz (tenebrismo: fondo oscuro + spot), fidelidad a la ficha (género/edad/facción/equipo legibles), calidad técnica (manos/ojos), consistencia intra-slug (misma semilla ⇒ mismo retrato). Deliverable: `docs/criterios-retrato.md` firmado por kodex. **Sin esto no arranca ningún experimento.**
- **3.1 Reconciliar el baseline técnico** — hoy conviven DOS stacks ZIT divergentes:
  `comfy_workflow.py` (CLIPLoader `qwen_image`, VAE `qwen_image_vae`, 832×1216, `heunpp2`) vs plantilla canónica del harness (`lumina2`, `ae.safetensors`, 704×960, `res_multistep` + ModelSamplingAuraFlow shift 3.0 — la probada en la práctica). Validar contra `/object_info` con servidor vivo, elegir **uno**, versionarlo en `syv-image-generation/workflows/` y corregir `comfy_workflow.py`.
- **3.2 Matriz de experimentos** — rondas cortas, lotes de 6–10 imágenes, semillas fijas para comparar:
  - **Track A · Prompt system**: (1) compilador determinista de 3 bloques N1/N2/N3 (`hoja-personaje.md` §2.6) vs (2) párrafo subjetivo v7 (`sheet_to_comfy.py`) vs (3) **híbrido**: esqueleto determinista + cuerpo escrito por LLM vía `ImagePromptProvider` — revive el puerto muerto; su presupuesto de 450 palabras ya está especificado. El ganador define `docs/prompt-imagen.md`.
  - **Track B · Apariencia**: ninguna fase genera rostro/figura/presencia hoy; decidir si el LLM la genera al crear (alimenta N2) o queda `null` en v1.
  - **Track C · LoRAs**: sliders ZIT (edad/figura/musculatura, ya en disco y probados por v7) + estilo (probar los style-LoRAs ZIT del inventario); **arreglar `TAG_LORA_MAPPING`** para que use claves que el pipeline realmente emite.
  - **Track D · Configs**: steps/cfg/shift/resolución/sampler alrededor del baseline.
  - **Track E · Identidad (opcional, decisión de kodex)**: consistencia de cara entre regeneraciones ⇒ el único camino compatible con Z-Image Turbo es **ReActor como post-proceso** (checkpoint-agnóstico, v0.7.0 activo; ninguno de IPAdapter/InstantID/PuLID soporta ZIT y hoy hay cero nodos de identidad instalados). **Recomendación: diferir a v1.1** — semilla determinista + prompt lockeado ya da consistencia fuerte para el mismo slug.
  - **Método por ronda**: generar lote (`run_workflow.py`) → entregar a `~/SyV/syv-image-generation/prompts/inbox/<experimento>/` + Telegram (`kdx-comfyui-telegram`) → kodex puntúa contra criterios → registrar en `syv-image-generation/experimentos.md` (ronda, hipótesis, configs, veredicto) → ajustar.
  - **Convergencia**: kodex aprueba ≥ 8/10 retratos sobre 10 fichas diversas (o el umbral que fije en 3.0).
- **3.3 Congelar el Perfil de Retrato v1** — workflow JSON lockeado y versionado; escribir `docs/prompt-imagen.md` (entra en la PR de contrato F1.4); actualizar `comfy_workflow.py` + `lora_mapping.py` para emitir exactamente el perfil; tests de regresión del JSON.

**Salida:** Perfil de Retrato v1 congelado y reproducible por cualquier agente.

---

## Fase 4 — Integración API ↔ ComfyUI (ejecutar, persistir, servir)

- **4.1 Puerto nuevo `PortraitGenerator`** (`async generate(Character) → RetratoResult`) + adapter `ComfyUILocal` con `httpx`: `POST /prompt` → poll de `/history/{id}` con backoff y timeout duro → `GET /view`. Misma semántica probada de `run_workflow.py`; ojo: un history "terminado" puede contener un nodo fallido — chequear `error` **dentro** del record. Stub para tests. Todo `async def` (regla workerd).
- **4.2 Persistencia y servido** — PNG a `$KDX_PJ_MEDIA` (default `./var/retratos/<slug>.png`); referencia en `Character.extras["retrato"] = {archivo, prompt_id, perfil, generado_en}` — cero migración de schema y contrato-legal (`hoja-personaje.md` §7). Ruta `GET /personaje/{slug}/retrato` → `FileResponse` | 404. Twin de producción (R2, patrón fetch-and-push del lado del servicio) anotado, fuera de alcance dev.
- **4.3 Disparo** — `POST /personaje/{slug}/retrato` → 202 `{estado}` con generación en background; `GET` sirve la imagen cuando existe; 409 si ya hay una en curso. ZIT a 8 steps tarda ~10–30 s, pero el 202 evita colgar al cliente.
- **4.4 Tests** — contract tests con stub; integración marcada `@live_comfy` (se salta sin servidor).

**Salida:** `canonizar → POST retrato → GET retrato` devuelve el PNG por curl.

---

## Fase 5 — Frontend (crear, ver, retrato)

- **5.1 Cimientos** — `src/lib/api.ts` (cliente tipado espejo de `PersonajeOut`) + `bunx shadcn-svelte@latest add button select card input badge skeleton` (los que hagan falta).
- **5.2 Creador** — formulario facción/rango/tags/semilla alimentado por `GET /meta/*` → `GET /generar` → ficha efímera (identidad, atributos, tags, **historia**) con acciones regenerar / canonizar. Patrón `Saludo.svelte`: runes, `/api` relativo, estados loading/error.
- **5.3 Ficha persistida** — página `/personaje/[slug]`: datos + historia + panel de retrato (botón generar → `POST` → poll → mostrar PNG).
- **5.4 Navegación** — listado de canonizados sobre `GET /personajes` (F1.2).

**Salida:** flujo completo clickeable en `localhost:4321`.

---

## Fase 6 — Validación end-to-end y cierre

- **6.1 Guión de humo repetible** — misma semilla dos veces ⇒ datos idénticos · filtro inviable ⇒ 409 · canonizar ⇒ slug patente · historia no-lorem de 120–200 palabras · retrato generado y visible en la UI · regeneración con la misma semilla ⇒ mismo retrato.
- **6.2 Cierre** — reindexar el grafo de código (`detect_changes` / `index_repository`), CHANGELOG por repo, registrar docs nuevas, PR de contrato mergeada.

**Salida:** kodex corre el guión y pasa.

---

## Decisiones que quedan en manos de kodex

1. **PR de contrato única** a `syv-pj` (F1.4) — alcance y redacción.
2. **Criterios estéticos y umbral** (F3.0) y el **veredicto de cada ronda** — sos el juez del loop de I+D.
3. **Track E identidad**: ¿cara consistente entre regeneraciones en v1 (instalar ReActor) o diferir a v1.1? *Recomendación: diferir.*
4. **Default LLM** tras el bake-off (F2.3). *Recomendación: Workers AI + Groq de fallback.*
5. **Higiene menor**: borrar el `.gguf` de 0 bytes y el HTML extraviado en `checkpoints/`.

## Riesgos y mitigaciones

- **Free tiers volátiles** (Gemini recortó cuotas; tarifas por modelo cambian) → abstracción OpenAI-compat: cambiar de proveedor es config, no código.
- **Discrepancia de stacks ZIT**: el JSON del API podría no correr tal cual hoy → se detecta en F0.4 y se resuelve en F3.1, antes de integrar nada.
- **`httpx` dentro del Worker (Pyodide) sin verificar** → irrelevante para el objetivo dev; el twin de producción usa `env.AI`/fetch.
- **ComfyUI no tiene auth por diseño** → queda en `127.0.0.1`; `syv-pj-api` es la frontera de autenticación.
- **`cm-cli` cuelga** en inventario automatizado → usar scans de directorio + HTTP API (receta `comfyui-inventory`), nunca `cm-cli`.
