---
tags: ["rangos", "rangos/punteros", "faccion/punteros"]
rangos:
- slug: peon
  nombre: Peón
  faccion: punteros
  rol_cultural: Peón
  probabilidad: 55
  atributos_base:
    fis: 3
    tac: 3
    men: 3
  edad_min: 16
  edad_max: 50
  mando_default: soldado_de_clan
- slug: soldado_de_clan
  nombre: Soldado de Clan
  faccion: punteros
  rol_cultural: Soldado de Clan
  probabilidad: 30
  atributos_base:
    fis: 4
    tac: 4
    men: 3
  edad_min: 18
  edad_max: 45
  mando_default: puntero
  mando: banda
- slug: puntero
  nombre: Puntero
  faccion: punteros
  rol_cultural: Puntero
  probabilidad: 15
  atributos_base:
    fis: 4
    tac: 4
    men: 5
  edad_min: 25
  edad_max: 60
  mando_default: null
  mando: turf
---

Escalera jerárquica de **Punteros** — [[barrios-del-muro]].
