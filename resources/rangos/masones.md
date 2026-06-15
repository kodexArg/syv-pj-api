---
tags: ["rangos", "rangos/masones", "faccion/masones"]
rangos:
- slug: aprendiz_mason
  nombre: Aprendiz
  faccion: masones
  rol_cultural: Aprendiz Masón
  probabilidad: 50
  atributos_base:
    fis: 2
    tac: 3
    men: 4
  edad_min: 22
  edad_max: 60
  mando_default: companero_mason
- slug: companero_mason
  nombre: Compañero
  faccion: masones
  rol_cultural: Compañero
  probabilidad: 32
  atributos_base:
    fis: 2
    tac: 3
    men: 5
  edad_min: 28
  edad_max: 65
  mando_default: maestro_mason
- slug: maestro_mason
  nombre: Maestro
  faccion: masones
  rol_cultural: Maestro Masón
  probabilidad: 18
  atributos_base:
    fis: 2
    tac: 4
    men: 6
  edad_min: 35
  edad_max: 75
  mando_default: null
  mando: logia
---

Escalera jerárquica de **Masones** — [[masones]].
