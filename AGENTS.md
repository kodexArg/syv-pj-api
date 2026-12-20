# AGENTS.md — syv-pj-api (`syv-personajes`)

Motor (lógica de negocio + API HTTP) del universo _Subordinación y Valor_, implementación de la spec [`syv-pj`](../syv-pj/). **Agnóstico al frontend.**

## Mapa del repo

```text
📁 syv-pj-api/
├── 📁 src/personajes/
│   ├── 📁 domain/       # Entidades y tags (stdlib pura, sin FastAPI/DB/LLM)
│   ├── 📁 generation/   # Planner de 8 fases (7 síncronas / 18 resolvers + phase_8 async), RNG y ComfyUI workflow
│   ├── 📁 ports/        # Contratos: CatalogProvider, CharacterRepository, SquadRepository, PortraitStore, ProseProvider, ImagePromptProvider
│   ├── 📁 adapters/     # FileCatalog, storage (memory, sqlite, d1), portraits (memory, files, r2), stubs y reserva workers_ai
│   └── 📁 api/          # FastAPI, serializers, services, deps.py, access_guard.py, escuadras.py y 7 routers (28 endpoints)
├── 📁 worker/           # Unidad de deploy Cloudflare Python Worker (worker.py, build.py, schema.sql, wrangler.jsonc)
├── 📁 tests/            # Suite contract-first y de dominio (443 passed, 5 xfailed)
├── 📁 vendor/syv-pj/    # Submódulo git SSOT de recursos y catálogos (actual: bd6e0bf)
├── 📁 docs/adr/         # Registro histórico de decisiones (ADR-001..ADR-010)
├── 📁 .claude/rules/    # Reglas activas de arquitectura, SSOT y runtime Cloudflare
├── 🔗 API.md            # Symlink solo-lectura a ../syv-pj/API.md
└── 📄 FUTURE.md         # Hoja de ruta vigente
```

## Estado actual y objetivo

- **Motor y tests:** Pipeline de 8 fases con RNG sembrado, 7 routers / 28 endpoints FastAPI y **443 passed, 5 xfailed** (3 xfail por pesos upstream, syv-pj#16) (`uv run python -m pytest`).
- **Puertos activos vs pendientes:** `CatalogProvider` (`FileCatalog`), `CharacterRepository` y `SquadRepository` (`SqliteCharacterRepository` / `D1CharacterRepository`) y `PortraitStore` (archivos local, R2 en el Worker) implementados; `ProseProvider` e `ImagePromptProvider` hoy cableados a stubs en [`deps.py`](./src/personajes/api/deps.py).
- **Infraestructura Cloudflare (ACTIVA detrás de Zero Trust):**
  - Worker `syv-pj-api` desplegado en `https://syv-pj-api.kodexarg.com` (Python 3.14 / Pyodide via `pywrangler`), con `workers_dev: false` y `preview_urls: false`.
  - Protegido en el borde por **Cloudflare Zero Trust Access** (`kodexarg.cloudflareaccess.com`, login Google permitido solo a `gcavedal@gmail.com`) más guardia fail-closed RS256 ([`access_guard.py`](./src/personajes/api/access_guard.py)) en [`worker/src/worker.py`](./worker/src/worker.py).
  - Base **D1 `syv-pj`** (`d95aaa08-6b41-4f23-9b6f-1bf22565c528`) aprovisionada con tablas `characters`, `seed_index` y `squads`; bucket **R2 `syv-pj-retratos`** (binding `env.RETRATOS`) para los retratos; binding **`env.AI`** conectado para Workers AI.
- **Meta de primera salida pública:** Creador de personajes en Cloudflare compatible con [`kodexArg/cadena-de-mando`](../cadena-de-mando/) para los 2 ejércitos del juego — Confederación (`fuerzas_armadas`) y Ejército Rojo (`ejercito_rojo`), **16 + 16 = 32 unidades** — consumida por [`syv-pj-mgr`](../syv-pj-mgr/) (`https://syv-pj-mgr.kodexarg.com`, Astro 7 + Svelte 5 + `@astrojs/cloudflare`) vía Service Binding `BACKEND`; ese hostname es un destino más de la misma app de Access, así que su JWT tiene el mismo `aud`.
- **Submódulo `vendor/syv-pj`:** Apunta a `bd6e0bf`, con la subfacción `ejercito_regular` (compartida, probabilidad 0, fijada por la escuadra), el fenotipo por facción (tags `ascendencia`, `piel`, `pelo`, fase `fenotipo` con semilla derivada propia) y las escuadras tipo de 16 puestos expuestas en `GET /meta/escuadra`; `GET /generar?tag=especialidad/...` (y `subfaccion/...`) fija ese valor en vez de sortearlo. `GET /plantel` devuelve el plantel de Cadena de Mando (16 o 32) con el contrato `barraca_syv_pj` de Godot (`{version, contrato, personajes}`), traducido con la regla `cadena_de_mando`. `formato=hoja` da las hojas completas (con tag `cadena_de_mando/<numero>`, canonizables con `POST /canonizar`) y `canonizado=1` el plantel canonizado, desde la escuadra canonizada más reciente de cada ejército (o, sin escuadra, un titular por tag `cadena_de_mando/<numero>`).
- **Uniforme, escuadras y listado (ADR-010):** las hojas de los dos ejércitos se visten con las reglas de uniforme del juego (SSOT `vendor/syv-pj/resources/uniforme/`, portado en `domain/uniforme.py`) como tags `uniforme/<paso>/<slug>`, y `barraca_syv_pj` lleva el `uniforme` completo. `GET /personajes` lista canonizados con filtros y página; `POST /canonizar` acepta lotes; `/escuadras`, `/escuadra/{slug}` y `/ejercitos` manejan escuadras de 1 a 16 puestos con restricciones; `PUT`/`GET /personaje/{slug}/retrato` guardan la foto en R2.
- **Vista Formación del mgr:** `GET /personajes` suma `facetas`, alias de filtro (`piel`, `pelo`, `cabeza`, `torso`, `pantalon`, `puesto`, `escuadra`, `q`) y `cursor` (`api/listado.py`); cada ficha trae el derivado `aspecto` (lo que dibuja Godot, en sus valores); `GET /aspecto` sortea el uniforme con piezas fijas (`fijo=cabeza:Boina`), con 409 si lo fijado es incompatible.
- **Barba y bigote:** pasos de uniforme solo para `Chico` (pesos parejos), doblados por cada ejército: Confederación sin barba salvo el capellán, Líder Rojo con barba Larga, bigote Tupido y peinado Muy largo (piezas nuevas del juego, que pesan 0 en el paso general), y mujeres del Ejército Rojo con `vello_chica` al 1 % (`domain.uniforme.apply_vello`, azar propio `<semilla>:vello`); en `/plantel` viajan en `pelo.barba` y `pelo.bigote` (la regla `cadena_de_mando` declara `pelo.pasos`), y planos en `aspecto`.
- **Pelo lavado:** la fase `fenotipo` sortea ascendencia → piel → pelo, y el pelo sale de la piel (`fenotipo_pelo`, lógica pura en `domain/fenotipo.py`): solo tonos naturales, rubio y pelirrojo solo en pieles claras, barba y bigote del mismo color; una facción puede reemplazar la tabla de una piel (`fenotipo_pelo_por_faccion`: la Confederación triplica los pelirrojos). `tag=ascendencia|piel|pelo/<slug>` en `/generar` fija el valor y lo imposible responde 409.
- **Huella del plantel:** cada respuesta de `/plantel` lleva `huella` (sha256 canónico) arriba y por entrada, sobre lo servido más el digest de las reglas (`CatalogProvider.rules_digest`), para que Godot recocine solo si algo cambió.
- **Paletas:** `GET /meta/uniforme/paletas` sirve `{telas, pelo_colores, pieles}` (`[{indice, slug, color}]`) desde `resources/uniforme/pasos.md`; las pieles son los 4 tonos de Godot y entran en la huella. `/meta/ascendencia` y `/meta/especialidad` (con filtro por subcategoría) salen del catálogo.
- **Latencia:** cada respuesta trae `Server-Timing` (`app`, `d1` con la cantidad de consultas, `acceso`); el esquema de D1 se crea una vez por isolate y las consultas independientes van en paralelo. Cada consulta a D1 (región ENAM) cuesta ~150 ms desde el borde sudamericano.

## Comandos clave

```bash
# Clonar con submódulo y preparar entorno
git submodule update --init --recursive
uv sync

# Correr tests
uv run python -m pytest

# Levantar API local (SQLite en ./var/kdx_pj.db)
KDX_RUNTIME=local uv run uvicorn personajes.api.app:app --host 127.0.0.1 --port 8010

# Empaquetar y desplegar Worker (desde worker/)
uv run python worker/build.py
cd worker && uvx --from workers-py pywrangler deploy
```

## Preguntar o arriesgar

- **Lo que está en las reglas, `API.md` o el código no se pregunta:** se sigue y se cita dónde vive.
- **Dudas de diseño menor** dentro de un paso aprobado se resuelven por la opción más simple y reversible, informando el criterio.
- **Se pregunta antes de ejecutar** lo irreversible, lo que cambia el contrato (`API.md` en `../syv-pj/`), provisiones o planes pagos en Cloudflare, o reglas del juego no escritas.

## Reglas

Las restricciones duras (stack `uv`, ports-and-adapters, `API.md` read-only, runtime Pyodide sin threads, datos YAML/Markdown) viven en [`.claude/rules/`](./.claude/rules/). El historial completo de decisiones está en [`docs/adr/`](./docs/adr/).
