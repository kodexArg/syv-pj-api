---
tags: ["rangos", "rangos/fuerzas_armadas", "faccion/fuerzas_armadas"]
rangos:
- slug: recluta
  nombre: Recluta
  faccion: fuerzas_armadas
  rol_cultural: Conscripto
  probabilidad: 30
  atributos_base:
    fis: 3
    tac: 2
    men: 2
  edad_min: 18
  edad_max: 24
  mando_default: soldado_linea
- slug: soldado_linea
  nombre: Soldado
  faccion: fuerzas_armadas
  rol_cultural: Soldado de Línea
  probabilidad: 26
  atributos_base:
    fis: 4
    tac: 3
    men: 2
  edad_min: 19
  edad_max: 30
  mando_default: cabo
- slug: cabo
  nombre: Cabo
  faccion: fuerzas_armadas
  rol_cultural: Cabo
  probabilidad: 18
  atributos_base:
    fis: 4
    tac: 4
    men: 3
  edad_min: 22
  edad_max: 35
  mando_default: sargento
  mando: escuadra
- slug: sargento
  nombre: Sargento
  faccion: fuerzas_armadas
  rol_cultural: Sargento
  probabilidad: 14
  atributos_base:
    fis: 5
    tac: 4
    men: 3
  edad_min: 26
  edad_max: 45
  mando_default: teniente
  mando: peloton
- slug: teniente
  nombre: Teniente
  faccion: fuerzas_armadas
  rol_cultural: Teniente
  probabilidad: 8
  atributos_base:
    fis: 4
    tac: 5
    men: 4
  edad_min: 28
  edad_max: 50
  mando_default: coronel
  mando: compania
- slug: coronel
  nombre: Coronel
  faccion: fuerzas_armadas
  rol_cultural: Coronel
  probabilidad: 4
  atributos_base:
    fis: 4
    tac: 5
    men: 5
  edad_min: 38
  edad_max: 60
  mando_default: null
  mando: regimiento
---

Escalera jerárquica de **Fuerzas Armadas** — [[fuerzas-armadas]].
