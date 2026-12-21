<!-- coderabbit-ai-generated:v1 -->

# Orquestador por canción SDV/SDI V1

`orchestrator.py` prepara decisiones mediante el [motor existente](engines.py), de acuerdo con el [diseño funcional](../docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md). No descubre archivos, no lee audio ni ejecuta modelos.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:64d0db46a695bde2e3ac5abb6a8e6bd9b451e52861157acb2a0ae04730c069d6 -->

## Preparar el catálogo

`build_catalog(run, model_runs, stems, derivations=...)` recibe el `Run` del Mix original y registros existentes de `ModelRun`, `Stem` y sus artefactos. Cada stem declara su slot, rol, referencia semántica y resultado de lectura con identidad y hash. Solo se consideran stems registrados en la misma pasada y con la misma procedencia completa que la receta. Un slot con registros distintos se considera ambiguo; no se escoge según el orden de entrada. Antes de agrupar, se valida el tipo exacto de los registros y de los campos usados para comparar procedencia, incluidos los del Mix y los artefactos. Los roles y las familias deben usar sus enums; Karaoke exige `add_opt2` como entero `0` o `1`, sin aceptar booleanos. Las declaraciones mal tipadas se descartan con diagnóstico propio, incluso si Python las compararía como iguales a una válida. De los registros válidos, solo se deduplican las repeticiones idénticas. El catálogo conserva las omisiones diagnósticas y los planes completos por rama.

Para una receta derivada, suministrar un `DerivationReference` con origen, ID de receta, stems exactos y referencia que respalda la semántica del resultado. El Mix implícito siempre es el de `Run`. Una referencia del stem individual no acredita por sí sola el componente derivado. No se deducen roles por nombres de archivo. Las familias complementarias solo registran salidas directas identificadas como instrumental o voz completa.

Se reutilizan `RECIPES` y `operations_for` para los operandos, signos, comprobaciones y dependencias. La ruta Karaoke M − C − D aparece en el diseño, pero no en el registro ejecutable; el orquestador no la crea. Los IDs `route-v1-…` se derivan de la canción y ejecución, identidad y hash del Mix, pasada y configuración, rama, receta, operandos ordenados e identificadores y hashes de stems, más las referencias semánticas. No dependen del orden de entrega ni de contadores de lectura. Una modificación de los operandos, semántica o configuración produce otra identidad.

<!-- /coderabbit-ai-generated:v1 -->

## Decidir sin ejecutar

`orchestrate(catalog, sdv=BranchInput(...), sdi=BranchInput(...))` invoca ambos selectores con el mismo Mix y con sus propios candidatos, política, referencias MATA y evidencia sintética. `policy_for(catalog, engine, preferred_ids, reference)` resuelve IDs de una rama en el orden solicitado; rechaza duplicados o IDs externos. No degradar ese error a ausencia de política. Si se proporciona directamente una política, su ámbito y vigencia respecto al catálogo se validan en el selector existente.

Los planes exponen las operaciones exactas para que un banco de pruebas externo pueda aportar evidencia sintética por paso. El catálogo no crea evidencia de compatibilidad. Sin ella el motor se abstiene, aun si hay rutas completas o referencias MATA. Solo una base única admisible puede elegirse automáticamente en simulación; alternativas o varias rutas sin política requieren revisión. Una política válida solo permite escoger entre sus entradas y nunca retrocede a una ruta externa.

La [compuerta independiente](COMPATIBILITY_GATE.md) no se invoca ni se cambia. Quedan pendientes un verificador operativo de confianza y una integración autorizada. Este módulo no autoriza ni ejecuta restas sobre archivos ni genera WAV.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_motor_orchestrator.py' -v
```
