# kdx-pj-api

> [!warning] Proyecto futuro — todavía no hay código
> Este repositorio es por ahora un **esqueleto**. Describe qué será, no qué es.

**El motor del juego de _Subordinación y Valor_** propuesto en
[`syv-pj`](../syv-pj/): la **lógica de negocio y la API**, **agnóstica al
frontend**. No renderiza nada — clasifica, genera, valida y entrega personajes;
quien consuma la API decide la interfaz (web, escritorio, Godot, lo que venga).

## Qué será

- **FastAPI + Pydantic** (Python 3.13). Pydantic es el contrato como código; FastAPI,
  el borde HTTP (ASGI-nativo, WebSocket de primera clase para herramientas futuras
  como el simulador de batallas).
- **Docker** para empaquetar.
- **Despliegue:** tentativamente vía **`wrangler` a Cloudflare** — o ya veremos.
- Implementa la especificación de [`syv-pj`](../syv-pj/) **sin tocarla**:
  `syv-pj` es la spec; esto es la implementación.

## El contrato — `API.md`

[`API.md`](./API.md) es un **symlink** a [`../syv-pj/API.md`](../syv-pj/API.md), la
fuente de verdad del contrato HTTP.

> [!question] Duda abierta sobre el symlink
> Mantiene **una sola fuente de verdad** mientras los repos conviven como hermanos
> en el vault. Pero es **frágil** si este repo se extrae, dockeriza o despliega por
> separado: el symlink apunta fuera del repo y se rompe. Alternativas a evaluar:
> copiar (vendir) el archivo, o un git submodule. Decisión pendiente.

## El ecosistema

- [`syv-pj`](../syv-pj/) — la spec del personaje (SSOT del contrato).
- [`syv-character-kit`](../syv-character-kit/) — catálogos y mocks.
- [`syv-docs`](../syv-docs/) — el universo (lore).
