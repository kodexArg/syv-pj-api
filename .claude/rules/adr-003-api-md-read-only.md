# ADR-003: `API.md` es solo lectura desde este repo

**Estado:** aceptado · **Fecha:** 2026-06-14

**Decisión:** [`API.md`](../../API.md) es un **symlink** a `../syv-pj/API.md`, la
SSOT del contrato. Desde `kdx-pj-api` es **estrictamente de solo lectura**. La
misma restricción cubre cualquier destino dentro de `../syv-pj/` (`MODEL.md`,
`docs/*`).

**Razón:** la fuente de verdad vive en `syv-pj`. Editar a través del symlink
escribe en la SSOT y la corrompe silenciosamente. La separación spec↔implementación
solo se sostiene si la implementación nunca toca la spec.

## Regla (restricción para el agente)

- **NUNCA** editar, mover, renombrar ni reescribir `API.md` ni su destino real
  `../syv-pj/API.md` (ni ningún archivo de `../syv-pj/`) desde una tarea en este
  repo. Tampoco `Write`/`Edit` sobre el path del symlink.
- Si el contrato necesita cambiar: **detenerse** y pedir orden explícita para
  editar en `syv-pj`. El cambio se hace allá, no acá.
- Leer `API.md` para derivar tests y tipos: **siempre permitido**.

✓ `Read API.md` para escribir un test del contrato
✗ `Edit API.md` para "ajustar" una ruta o un campo desde kdx-pj-api
