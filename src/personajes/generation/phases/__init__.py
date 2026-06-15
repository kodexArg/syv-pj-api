"""One module per parameter, in the strict order of generacion-procedural.

Phases 1-7 are disarmed into per-parameter resolvers driven by the Planner:
faccion · subfaccion · rango · mando · rol_operativo (afiliación) · genero · edad
· nombre · sobrenombre (identidad) · atributos · entrenamiento · habilidad ·
aspecto · rasgo · estado · lealtad · equipo. Only `phase_8` (prose) remains a
module — the single async seam, where the lone `await` lives.
"""
