# ADR-005: Despliegue en Cloudflare Python Worker (sin Docker)

**Estado:** aceptado — **diferido: fuera de scope hasta el final del proyecto** ·
**Fecha:** 2026-06-14

**Decisión:** el motor se despliega como **Cloudflare Python Worker**
(Pyodide/workerd): la app FastAPI corre como aplicación **ASGI** y se publica con
**`wrangler`**. **No se usa Docker.**

> [!important] Fija el destino, no habilita el trabajo
> Esta decisión congela el **destino** de despliegue. Su **ejecución está fuera de
> scope hasta que la API esté completa y verde** — se documenta como intención
> futura, no como trabajo activo. Nada de Cloudflare/`wrangler` se implementa
> antes de terminar el resto.

**Razón:** la lógica es Python puro y agnóstica, sin dependencias nativas
pesadas → encaja en el runtime Pyodide. El binding nativo **`env.AI`** (Workers
AI) es el camino directo para la futura generación de prosa por LLM (fase 4 de
`GET /generar` en `API.md`): ese es el "worker de AI" anticipado, sin servicio
aparte. El deploy es el más simple posible — `wrangler deploy`, sin build de
imagen, sin plan Paid de Containers, sin latencia de aprovisionamiento.

## Consecuencias

- **`uv`** gestiona el entorno **local** de dev/test ([ADR-001](./adr-001-stack-fastapi-uv-async.md));
  el empaquetado al Worker sigue las reglas de Pyodide (wheels puros / provistos).
- `wrangler.jsonc` declara el entrypoint del Worker y, cuando llegue la prosa
  LLM, `"ai": { "binding": "AI" }` → se consume como `env.AI.run("@cf/...")`.
- El symlink `API.md` resuelve en tiempo de _bundle_ porque el deploy se arma
  desde el vault, con `syv-pj` presente como repo hermano
  ([ADR-003](./adr-003-api-md-read-only.md)).

## Regla

- **No** introducir un `Dockerfile` ni `containers` en `wrangler` mientras la
  ruta Python Worker sea viable.
- **Escape hatch (único reingreso de Docker):** si una dependencia no tiene wheel
  compatible con Pyodide, o se chocan límites de CPU/memoria/tiempo, **detenerse y
  registrar un ADR** que cambie a **Cloudflare Containers** (Dockerfile, plan
  Paid, Durable Object de enlace). No saltar a Docker sin ese ADR.

✓ `wrangler deploy` de un Python Worker con `env.AI` para la prosa
✗ agregar un `Dockerfile` "por las dudas" antes de toparse con un límite real
