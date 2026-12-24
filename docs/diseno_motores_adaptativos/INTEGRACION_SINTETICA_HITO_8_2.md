<!-- coderabbit-ai-generated:v1 -->

# Hito 8.2 — Integración de contratos con el DSP sintético

**Estado: integración sintética. Acreditación operativa pendiente.** El adaptador consume registros JSON ya deserializados y arrays estéreo en memoria. No accede a archivos de audio ni ejecuta verificadores operativos.

## Interfaces comprobadas

| Contrato | Disponibilidad y uso |
|---|---|
| DSP 8.1, `synthetic_consensus_dsp.evaluate_synthetic` | Presente en `coderabbit/motor-orchestrator-v1` desde la base de este cambio, `09d1132216ce70e0b247e75aeb76b4dd0e153132`. Calcula la base sola o el consenso lineal experimental y resta la estimación al Mix. |
| Planificación y evaluación H1/H2, `assisted_planner.plan` y `assisted_evaluation.evaluate` | Solo en la rama de referencia `coderabbit/project-collaboration-kickoff/87b1f3e1`, revisada en `7571e29ba5d827aefa52898ce0cdbc23ae520297`. El adaptador consume el informe H2 y conserva el inventario, la evaluación y la elección fuera del cálculo. |
| Grafo V2 y vinculación H4, `consensus_graph.build` y `controlled_execution.bind` | En la rama de referencia. La entrada es la representación JSON de `dataclasses.asdict(graph)`. Una comprobación cruzada con los productores originales confirmó que coinciden las huellas y el orden para ambas ramas y métodos. |
| H5/H6, `operational_preflight` y `operational_provisioning.ProvisionedHost.check` | En la rama de referencia. No se llama a estos módulos ni se confía en un estado de preflight enviado junto al informe. Faltan la conexión con un anfitrión aprovisionado y evidencia operativa de la operación exacta. |

Los contratos anteriores no se importan ni se modifican. H2 describe solo la base directa con cero o un auxiliar. Aunque V2 puede representar más operandos o bases derivadas, este adaptador devuelve `BLOCKED` para esos grafos; no inventa una forma de vincularlos. Tampoco incorpora `mt_81` como disponible.

## Invocación y resultados

`evaluate_trial(report, branch=..., plan_sha256=..., graph=..., mix=..., stems=..., evidence=...)`:

1. Lee solo la rama solicitada. Sin huella elegida explícitamente, presenta las alternativas del informe o se abstiene. El campo `selected` de H2 no elige una configuración al calcular.
2. Coteja huella, canción, rama, Mix, geometría L/R, identidad de los artefactos, pasadas, roles y procedencia. Comprueba el orden de los nodos y los coeficientes enteros exactos. La opción base sola conserva su propia huella; los nombres `rr_b` y `k_e` se usan solo como alias internos exigidos por el DSP.
3. H2/H3 declaran el alcance en `declaration.semantic_scope` y `semantics_ref`. Los nombres de familia no acreditan el rol. El array auxiliar debe llevar además el rol explícito `instrumental-full` en SDV (base Reverb Removal `mt_9`, ruta `rr-b`) o `vocals-full` en SDI (base Karaoke `mt_8`, ruta `k-e`). La procedencia conserva el estado `DECLARED`, nunca operativo.
4. Exige un control local de fixture con `domain: SYNTHETIC`, `plan_sha256`, `graph_sha256` y `references` (identificador de artefacto del Mix y de cada stem → referencia de prueba no vacía). Los hashes de artefacto deben corresponder a `fixture_sha256(array)`: frames L/R de FLOAT64 little endian en orden fila, calculados exclusivamente en memoria. No son hashes de WAV ni firmas o recibos. No se aceptan evidencias de otro ámbito ni procedencias parciales.
5. Solo entonces llama al DSP con los pesos explícitos. No añade normalización ni impone complementariedad. Devuelve los operandos originales con referencias de evidencia y estado `SYNTHETIC_ONLY`.

| Resultado | Significado |
|---|---|
| `PRESENT_ALTERNATIVES` | Hay opciones para revisión, pero no se pidió calcular ninguna. |
| `ABSTAIN` | Falta evidencia aplicable, procedencia completa o fundamento para presentar alternativas. |
| `BLOCKED` | Falta una precondición estructural o hay una discrepancia de identidad, contenido, orden, semántica, ámbito o pesos. |
| `CALCULABLE` | Se produjo un resultado numérico de prueba en memoria, sin acreditar ni autorizar operación real. |

Todas las salidas conservan `HOST_NOT_CONNECTED`, `NOT_AUTHORIZED` y las dos banderas de autorización en falso. La conexión operativa futura debe conservar el límite de confianza de H6 y pasar el plan/grafo exactos al anfitrión por separado; ni este adaptador ni un resultado de revisión sustituyen esa comprobación. No existe un ejecutor de audio en este hito.

## Verificación focalizada

`python -B -m unittest discover -s tests -p 'test_synthetic_contract_adapter.py' -v`

Las pruebas usan arrays y declaraciones sintéticas: validan las referencias independientes, la resta por canal, huellas y procedencia, roles, orden, pesos, cambios de contenido, evidencias ausentes y bloqueo de ejecución. No se reejecutaron las pruebas del DSP 8.1 sin cambios ni las campañas de MATA o Elis.
