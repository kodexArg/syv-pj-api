# FUTURE.md — syv-pj-api

Hoja de ruta viva del motor de personajes. El estado técnico actual vive en [`AGENTS.md`](./AGENTS.md) y los ADRs históricos en [`docs/adr/`](./docs/adr/).

## 1. Infraestructura Cloudflare (cerrada detrás de Zero Trust)

- [x] Provisionar la base D1 `syv-pj` (`d95aaa08-6b41-4f23-9b6f-1bf22565c528`), aplicar [`worker/schema.sql`](./worker/schema.sql) y actualizar `database_id` en [`worker/wrangler.jsonc`](./worker/wrangler.jsonc).
- [x] Actualizar `compatibility_date` (`2026-12-09`, Python 3.14), agregar `"ai": { "binding": "AI" }`, fijar `workers_dev: false` / `preview_urls: false` y publicar en `syv-pj-api.kodexarg.com` detrás de Cloudflare Zero Trust Access (Google OAuth solo para `gcavedal@gmail.com`) + guardia RS256 fail-closed en [`worker/src/worker.py`](./worker/src/worker.py).
- [x] Desplegar con `uvx --from workers-py pywrangler deploy` y verificar cierre Zero Trust (`302` hacia `kodexarg.cloudflareaccess.com`, `404` en `.workers.dev`).
- [ ] Precompilar / optimizar el empaquetado de `vendor/syv-pj/resources` en [`worker/build.py`](./worker/build.py) para minimizar latencia de arranque en Pyodide y correr smoke test autenticado E2E (`/facciones` → `/generar` → `/canonizar` → `/personaje/{slug}` en D1 + `env.AI`).

## 2. Escuadras v1 compatibles con `cadena-de-mando`

- [x] Submódulo `vendor/syv-pj` en `7e7f897`: escuadras en `GET /meta/escuadra` y especialidad/subfacción fijables por `tag`.
- [x] `GET /plantel`: plantel de Cadena de Mando (16 o 32) en una sola llamada, en el esquema de Godot (regla `cadena_de_mando`, submódulo `c95ba28`). La vestidura de la escuadra ya define `uniforme.cabeza` y `uniforme.torso`.
- [ ] Acceso de Godot sin navegador a producción: la guardia ya acepta un Service Token si `CF_ACCESS_SERVICE_CLIENT_ID` está definido en `worker/wrangler.jsonc`. Falta crear el token `cadena-de-mando-godot` y su política `non_identity` en la app de Access, con un token de API que tenga `Access: Service Tokens Edit`. En desarrollo, Godot usa FastAPI local.
- [ ] Restringir la primera salida pública a esas dos facciones y soportar generación/simulación de sus **16 + 16 = 32 unidades** respetando puesto, orden de mando, variantes por género (Hermana de Batalla) y vestidura.

## 3. Narrativa y detalles visuales con Workers AI (`env.AI`)

- [ ] Implementar adaptadores reales de `ProseProvider` e `ImagePromptProvider` consumiendo `env.AI.run("@cf/...")` desde el `env` ASGI inyectado en [`deps.py`](./src/personajes/api/deps.py).
- [ ] Desacoplar la generación en lotes de 32 unidades para que las fases 1–7 deterministas corran al instante y el enriquecimiento LLM no exceda los límites de CPU/subrequests por petición.

## 4. Simulación, depuración estética e integración frontend

- [ ] Simular escuadras completas de 32 personajes y depurar reglas estéticas, pesos y coherencia de vestimenta/atributos.
- [x] Conectar la API desplegada con `syv-pj-mgr` (Astro 7 + Svelte 5 + `@astrojs/cloudflare` vía Service Binding `BACKEND → syv-pj-api`, mismo app de Access).
