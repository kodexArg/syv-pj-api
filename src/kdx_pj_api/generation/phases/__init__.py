"""One module per phase, in the strict order of generacion-procedural.

Phases 1-2 (affiliation + identity) are disarmed into per-parameter resolvers
driven by the Planner: faccion · subfaccion · rango · mando · rol_operativo ·
genero · edad · nombre · sobrenombre. Phases 3-8 remain as modules: phase_3
(attributes) · phase_4 (training) · phase_5 (aspects) · phase_6 (bonds) ·
phase_7 (equipment) · phase_8 (prose). The only `await` is in phase_8.
"""
