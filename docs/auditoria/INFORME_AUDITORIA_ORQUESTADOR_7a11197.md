# Auditoría independiente — orquestador SDV/SDI V1

**Fecha:** 2026-12-21  
**Implementación auditada:** [`7a1119763039ca2f95c8f964550f5c719571fd1a`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/7a1119763039ca2f95c8f964550f5c719571fd1a).  
**Base declarada de implementación:** `b8696ea62aba764f725ca6ded77123f2efeec379`; [diff de implementación](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/b8696ea62aba764f725ca6ded77123f2efeec379...7a1119763039ca2f95c8f964550f5c719571fd1a). El diff de esos dos commits contiene los tres archivos nuevos del orquestador; se inspeccionó `engines.py` en el commit objetivo como dependencia, sin atribuirlo a ese diff.  
**Base de publicación en Arena:** `75544bfc1bcf4d3337b4988b4cb54ba8a579efd9`; rama `arena/6de41c04-project-alice-sdv-sdi`.

## Dictamen: REQUIERE CORRECCIONES

Las suites sintéticas independientes aprobaron (**9/9 del orquestador y 13/13 de motores**), y la estructura ordinaria preserva la separación de ramas, recetas y políticas descritas más abajo. No obstante, se reprodujo un defecto material: la comparación y deduplicación de dataclasses usa igualdad Python que considera `False == 0`, mientras el motor exige `type(add_opt2) is int`. Esto permite aceptar un stem cuya procedencia Karaoke declara un modo de tipo no válido, y hace variar el catálogo con el orden de entrada. Se encontró además reutilización del identificador ante un cambio de metadatos del artefacto que afecta a la admisibilidad sintética; su alcance y los controles que todavía funcionan se detallan abajo.

El dictamen no autoriza ejecución ni resta de audio real. No se ejecutaron MVSEP, modelos, canciones ni archivos WAV, ni se integró la compuerta. No se modificaron motores, compuerta, MATA, contratos ni archivos auditados. Solo se publica este informe en la rama de Arena.

## Archivos y método

Se inspeccionaron [`orchestrator.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/orchestrator.py), [`MOTOR_ORCHESTRATOR.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/MOTOR_ORCHESTRATOR.md), [`test_motor_orchestrator.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/tests/test_motor_orchestrator.py) y [`engines.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/engines.py). Se exportó el árbol exacto a directorios temporales, eliminados después. Las reproducciones emplearon exclusivamente objetos y evidencia fixture en memoria; los metadatos `WAV` mencionados a continuación son valores declarados, no archivos procesados.

## Defecto 1 — igualdad de tipos permite procedencia no válida y dependencia del orden

**Ubicación:** [`orchestrator.py` líneas 75–85 y 106–109](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/orchestrator.py#L72-L89); comparación de procedencia y validación de modo en [`engines.py` líneas 236–240](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/engines.py#L234-L240).

**Reproducción mínima:** partiendo de la fixture `OrchestratorTest`, construir `valid = self.k` con `add_opt2=0` entero; `invalid = replace(valid, add_opt2=False)`; y `stem = self.stem(valid, 'E', Role.VOCAL)`. Las dataclasses y sus hashes comparan ambos orígenes como iguales (`False == 0`). Al llamar `build_catalog(self.run, [valid, invalid], [stem])` se observó una ruta SDI `k-e`; invirtiendo `model_runs` se observaron cero rutas SDI y la omisión `unconfirmed Karaoke add_opt2`. `set(model_runs)` conserva un representante dependiente del orden. No se trata de dos modos Karaoke válidos diferentes: el motor rechaza explícitamente el booleano, y ese es precisamente el control que puede quedar eludido.

**Variante de procedencia:** registrar solo `valid`, pero construir el stem con `origin=invalid`. Como `stem.origin == valid`, el catálogo acepta el stem como perteneciente a la pasada entera. Con evidencia sintética construida para esa operación, `orchestrate(...).sdi.state` fue `SYNTHETIC_BASE`. El resultado es únicamente una selección **sintética**, no una autorización de audio real; demuestra que el origen declarado de tipo inválido no se rechaza como tal y queda representado mediante el origen válido del candidato.

**Variante de slot:** un `Stem` cuyo `role` es `Role.INSTRUMENTAL` y otro que difiere únicamente por la cadena `Role.INSTRUMENTAL.value` también son iguales y tienen igual hash. `set(stems)` elige uno según el orden: el enum primero produce una ruta `rr-b`; la cadena primero produce la omisión `stem lacks registered semantics`. Por lo tanto no se detecta como ambigüedad ni se obtiene un catálogo determinista ante esas entradas. Los registros están mal tipados, pero la interfaz los recibe como dataclasses Python y la implementación ya pretende rechazarlos explícitamente.

**Consecuencia:** la coincidencia de origen no es estricta en tipo y la deduplicación previa a la validación puede ocultar datos malformados o mezclar una declaración de procedencia no confirmada con un registro validado. No demuestra mezcla de dos pasadas reales correctamente tipadas ni vulneración de la compuerta operativa, que no se invoca.

**Corrección focalizada sugerida:** validar y normalizar estrictamente los tipos de cada `ModelRun` y `Stem` antes de deduplicar o agrupar; usar una clave de procedencia que preserve los tipos exigidos y rechazar explícitamente declaraciones inválidas o contradictorias. Agregar las dos permutaciones y la variante stem/origen a las pruebas. Mantener la regla de no escoger slots ambiguos.

## Hallazgo 2 — identidad reutilizada con metadatos que cambian la admisibilidad

**Ubicación:** [`_candidate_id`, `orchestrator.py` líneas 61–69](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/orchestrator.py#L61-L69); resolución en [`policy_for`, líneas 169–178](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7a1119763039ca2f95c8f964550f5c719571fd1a/alice_sdv_sdi/orchestrator.py#L169-L178); compuerta sintética reutilizada en `engines.py` líneas 284–291.

**Reproducción:** generar un catálogo con `rr-b` y su stem fixture `SYNTHETIC/FLOAT64`; copiarlo cambiando solo `stem.artifact.read.info.container` a `WAV` y `subtype` a `DOUBLE`, conservando source ID y hash declarados. Se obtuvieron candidatos **distintos** con el **mismo ID**. Con evidencia específica de cada plan, la primera decisión fue `SYNTHETIC_BASE` y la segunda `ABSTENTION` por la restricción de formato sintético. La segunda configuración fue solo un registro en memoria, no un WAV leído. El valor del ID es idéntico porque el payload incluye el source ID y hash, pero no esos metadatos.

`policy_for` aplicado al segundo catálogo con el ID almacenado del primero resuelve el candidato nuevo, por lo que una referencia externa que presuponga que el ID identifica toda la evaluación no detectaría ese cambio. **Límites importantes:** la función no acredita la ruta; la evidencia sintética se coteja con la operación completa y una `Policy` vieja que conserva el objeto `Candidate` completo es validada por igualdad en el selector. No se reprodujo una autorización indebida y el mismo hash declarado no prueba por sí solo que los metadatos sean auténticos.

**Valoración:** defecto de identidad/trazabilidad condicionado a usar IDs como identificadores persistentes de planes revisados con metadatos relevantes. El README dice que no se vinculan contadores de lectura, lo cual puede ser deliberado; no se propone incluir contadores irrelevantes. Sí debe precisarse y reforzarse qué campos de representación/acreditación son materiales para una revisión por ID, o exigir por contrato una vinculación adicional al candidato/operación exactos y a la vigencia. Añadir regresión para el cambio de dominio sintético y para revalidación de una política almacenada.

## Verificaciones funcionales y límites

### Catálogo y separación

Con entradas correctamente tipadas, `build_catalog` agrupa por `ModelRun`, no completa recetas con stems de otros orígenes y omite slots ausentes o con múltiples registros distintos. Los `DerivationReference` se buscan por origen, receta y conjunto de stems completos; cambiar la referencia semántica de un operando sin actualizar la derivación produjo `missing derived semantic reference`. La igualdad de Python en la procedencia queda limitada por el defecto 1; los registros y referencias son declaraciones, no una prueba independiente de su autenticidad.

`orchestrate` pasa el mismo `Run` original y entradas `BranchInput` independientes a `decide_sdv` y `decide_sdi`; no utiliza la salida de una rama como entrada de la otra. Las bases `rr-b` SDV y `k-e` SDI corresponden a Reverb Removal y Karaoke respectivamente. Sin evidencia sintética ambas ramas se abstienen y MATA no autoriza resta.

### Nueve recetas y complementos

Se reutiliza directamente `RECIPES` y `operations_for`: SDV RR `B`, `A-D`, `M-E`; SDI RR `E`, `D+C`; SDI Karaoke `E`, `C+D`; SDV Karaoke `B`, `A-C`, siempre como estimación que se resta de `M`. La operación derivada precede a la final y esta la referencia. Las nueve fórmulas y signos se contrastaron con el registro y la suite sintética del motor. No se incorpora `M-C-D` de Karaoke: no figura en `RECIPES` ni se añade en el orquestador. No se infiere equivalencia semántica entre familias.

Las cuatro familias complementarias pueden declarar un stem instrumental para SDV o vocal completo para SDI. Se exige que el origen y las referencias semánticas declaradas pasen `operations_for`; no se verifica externamente la verdad de esas declaraciones ni se acredita una familia real.

### Identificadores, diagnóstico y políticas

En doce permutaciones de dos orígenes y tres stems ordinarios, los catálogos completos fueron idénticos. La prueba no incluye los tipos erróneos del defecto 1, que sí producen comportamiento dependiente del orden. Cambiar ID/hash del artefacto o referencias semánticas contempladas cambia el ID; el hallazgo 2 muestra que no toda modificación de metadatos relevantes lo hace. No se evaluó la resistencia criptográfica del mecanismo de identificadores; la observación es una omisión en la entrada de identidad, no un ataque criptográfico.

Experimento independiente sin política: cero rutas acreditadas → `ABSTENTION`; única base → `SYNTHETIC_BASE`; única alternativa → `REVIEW_REQUIRED`; base más alternativa → `REVIEW_REQUIRED`. Una política `(k-b, rr-b)` seleccionó `k-b` aunque ambas fueran admisibles. Una política que solo contenía la alternativa no seleccionó la base externa cuando la alternativa carecía de evidencia (`REVIEW_REQUIRED`); la suite también verificó política de rama inválida y rechazo de IDs ajenos. Las decisiones son exclusivamente sintéticas.

## Pruebas ejecutadas

En una exportación temporal independiente del commit exacto, con **Python 3.11.2, Linux 6.1.158+ x86_64**, sin escritura de bytecode:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_motor_orchestrator.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_sdv_sdi_engines.py' -v
```

- Orquestador: `Ran 9 tests in 0.008s`, `OK`: **9 aprobadas, 0 fallidas, 0 errores, 0 omitidas**.
- Motores: `Ran 13 tests in 0.012s`, `OK`: **13 aprobadas, 0 fallidas, 0 errores, 0 omitidas**.
- No hubo advertencias ni excepciones inesperadas. Las reproducciones adicionales de este informe se ejecutaron aparte y no están incluidas en esos recuentos. Las suites no contienen las permutaciones mixtas de tipos del defecto 1 ni el cambio de metadatos del hallazgo 2.

## Reservas y limitaciones

Los resultados cubren código y fixtures sintéticas, no integridad o procedencia real verificada, calidad sonora, comportamiento de modelos ni todos los objetos Python malformados. El verificador operativo y la integración con la compuerta siguen deliberadamente pendientes. No se realizó una investigación general de carga, canales, frecuencia o alineación, ni se propone cambiar el contrato MATA. Después de resolver los hallazgos, ejecutar regresiones específicas y revisar de nuevo antes de avanzar; la validación auditiva y con audio real permanece **NO REALIZADA**.
