# Auditoría independiente — compuerta de compatibilidad muestra a muestra V1

**Fecha:** 2026-12-21  
**Implementación auditada:** [`7c98a0bbf81ced06193253f65bdb43ca09853668`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/7c98a0bbf81ced06193253f65bdb43ca09853668), punta observada de `coderabbit/project-collaboration-kickoff/87b1f3e1`.  
**Contrato normativo:** [`CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md` en `e2391dcb2e8300330b2b2d27664b5319fe1430ca`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/e2391dcb2e8300330b2b2d27664b5319fe1430ca/docs/diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md). Su estado declarado es propuesta para revisión; se utiliza como referencia normativa solicitada, no como aprobación operativa.

## Dictamen

- **Cumplimiento contractual:** parcial. La arquitectura expresa criterios separados, vinculación por operación completa y abstención por defecto, pero hay dos defectos reproducibles en el procesamiento por lotes de registros. Uno puede emitir `ADMISSIBLE` pese a haber recibido registros contradictorios con ID duplicado.
- **Defectos inequívocos:** dos, descritos abajo. No se realizaron correcciones.
- **Confianza:** la autenticación de la evidencia está delegada al verificador y a la composición de la aplicación. Esta precondición está documentada, pero la API no la impone: un llamador que controle el callback puede fabricar un `ADMISSIBLE`. Es una reserva de integración y frontera de seguridad, no una demostración de una vulnerabilidad explotable en una aplicación concreta.
- **Cobertura:** diez pruebas focalizadas aprobadas y experimentos independientes adicionales en memoria. Esto no es una prueba exhaustiva ni demuestra seguridad de una integración futura.
- **Antes de integrar:** corregir y probar el tratamiento de duplicados y errores de registros; establecer e imponer una frontera de confianza para el verificador, la autenticación, autoridad, alcance y vigencia de la evidencia y la revalidación antes del uso. No se recomienda integrar para autorizar operaciones reales en el estado auditado.
- **Audio real:** no procesado; no se autoriza restar WAV reales ni se declara aptitud operativa, calidad sonora o acreditación de ninguna configuración real.

## Alcance y método

Se inspeccionaron directamente del commit auditado [`compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7c98a0bbf81ced06193253f65bdb43ca09853668/alice_sdv_sdi/compatibility_gate.py), [`COMPATIBILITY_GATE.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7c98a0bbf81ced06193253f65bdb43ca09853668/alice_sdv_sdi/COMPATIBILITY_GATE.md) y [`test_compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7c98a0bbf81ced06193253f65bdb43ca09853668/tests/test_compatibility_gate.py), contrastados con el contrato fijado. Para ejecución se exportó el árbol exacto a un directorio temporal. No se modificaron los archivos auditados, no se ejecutaron modelos MVSEP, no se integró la compuerta con motores, no se modificó MATA ni el contrato y no se reutilizaron consensos ni resultados C1–C6. Este informe es la única publicación de la auditoría.

## Defecto 1 — conflicto duplicado eliminado puede acabar en `ADMISSIBLE`

**Ubicación:** `evaluate()`, `compatibility_gate.py` líneas 278–290; `_criteria()`, líneas 212–239. **Severidad:** alta para una integración que permita que un verificador devuelva este conjunto, por admisión contradictoria.

**Condición reproducible:** sobre una `Operation` sintética estructuralmente válida, un callback simulado devuelve los nueve registros `VerifiedEvidence` `OPERATIONAL` acreditados y de cobertura completa; `PASSAGE` referencia el registro positivo `PATH`. Añadir un registro positivo de fase con un ID diferente y otro registro de fase `VIOLATION` que reutilice el ID del positivo de fase original. `evaluate` detecta el ID duplicado y descarta **ambos** registros con ese ID. El positivo adicional independiente cubre la fase y se obtiene `ADMISSIBLE`; `ignored_evidence` solo consigna el ID duplicado. Resultado observado: `ADMISSIBLE`, criterio de fase `accredited`.

**Consecuencia:** un conflicto recibido se pierde como hecho sustantivo y se emite el estado de permiso aun cuando hay un registro que afirma violación. El contrato (§2 y §5) exige conservar discrepancias, ausencia de conflictos para admisión y prioridad de violaciones válidas. La duplicación impide resolver automáticamente cuál de los registros es confiable; como mínimo debe impedirse la admisión mientras se resuelve, sin asumir que el registro negativo es auténtico ni que necesariamente corresponde `INCOMPATIBLE`. Este caso es distinto de la prueba existente, que solo entrega el par duplicado y no incluye otra acreditación del mismo criterio.

**Corrección focalizada sugerida:** hacer que los IDs duplicados en el lote bloqueen `ADMISSIBLE`, conservando el conflicto y su motivo para revisión o abstención según exista vía de resolución; añadir una regresión con acreditación alternativa. La semántica exacta de un negativo con identidad ambigua debe definirse conservadoramente.

## Defecto 2 — un registro malformado borra una violación válida del lote

**Ubicación:** `_check_record()` líneas 242–259, especialmente el desempaquetado de `item.interval` en 252 antes de validar su forma; `evaluate()` líneas 277–288. **Severidad:** media para integridad del diagnóstico y trazabilidad; en el caso reproducido no se concede permiso.

**Condición reproducible:** un verificador simulado devuelve primero un registro operativo `VIOLATION` válido para fase y después otro con `interval=(0,)`. El desempaquetado genera `ValueError`; el `except` del lote conserva solo `operational verifier failed (ValueError)`, descarta también la violación válida y devuelve `ABSTENTION`, con `evidence=()`.

**Consecuencia:** se pierde un registro válido y la clasificación ya no refleja la prioridad contractual de incompatibilidad demostrada (§5), además de ocultar la discrepancia por registro. La abstención sigue siendo conservadora en cuanto a no otorgar permiso; no debe confundirse con `ADMISSIBLE` ni con un fallo de audio real.

**Corrección focalizada sugerida:** validar la forma antes de desempaquetar y aislar por registro los fallos de validación, preservando registros válidos y diagnóstico del malformado; mantener manejo separado de fallos reales del verificador completo. Probar tanto el orden como la combinación de positivo, negativo y malformado.

## Frontera de confianza y aislamiento sintético

`evaluate(operation, verifier=...)` ejecuta directamente el callback recibido y confía en sus resultados; comprueba estructura, enum de dominio, alcance y campos textuales, pero no autentica emisor, autoridad, referencia, calibración ni vigencia. `VerifiedEvidence` es una clase pública construible por cualquier llamador; `authority` y similares son cadenas. En un experimento aislado, copiar fixtures como `VerifiedEvidence` manteniendo `SYNTHETIC` produjo `ABSTENTION`; cambiar además explícitamente el dominio a `OPERATIONAL` y suministrarlos mediante un callback fabricado produjo `ADMISSIBLE` con nueve registros. Ese resultado es **solo una simulación de una frontera rota**, no evidencia operativa ni permiso sobre audio.

Los objetos `SyntheticRecord` de la suite se rechazan tanto por tipo exacto como por dominio; reconstruirlos como tipo base manteniendo `SYNTHETIC` también se rechaza. La simulación positiva prevista por la suite llama a `_classify(_criteria(...))`, sin crear `Decision` operativa. No existe un verificador predeterminado en `evaluate`; `verifier=None` se abstiene. La revisión del módulo y sus referencias en `alice_sdv_sdi` no encontró implementación de verificador operativo instalada. No se ha auditado la totalidad de dependencias externas o una futura aplicación.

Delegar confianza a la composición es coherente con el README si el callback está bajo control exclusivo de un componente confiable. **Antes de integrar**, impedir que solicitudes no confiables elijan o implementen ese callback, instalar una autoridad verificadora explícita que autentique y valide registros originales, alcance, método, vigencia y revocación, y revalidar artefactos y decisión en el punto de uso. El módulo aislado no hace cumplir ese límite.

## Criterios, vínculos y estados

- El enum `Property` contiene identidad/procedencia, semántica, estructura/integridad, índices temporales, polaridad, escala, fase del componente, acreditación del camino y verificación de pasada/artefactos. `_criteria` calcula cada propiedad para cada paso; una acreditación no sustituye otra. Un `PASSAGE` positivo debe citar un `PATH` positivo del mismo paso; ambas propiedades siguen siendo obligatorias. La suficiencia técnica real de cada atestación se delega al verificador confiable, no se demuestra por su etiqueta.
- Cada registro aceptado debe coincidir por igualdad con la `Operation` completa: configuración, pasada, receta, Mix, entrada, pasos, operandos ordenados y signos, hashes y alcance. Los positivos exigen `[0, frame_count)` y ambos canales L/R; una violación puede ser parcial. Evidencia anterior frente a cambios de receta, modo/configuración, pasada u operando fue rechazada en comprobaciones adicionales. Una prueba de cambio solo del Mix también se abstuvo porque el paso final ya no coincidía con el Mix declarado; no demuestra por sí sola un caso de Mix cambiado con grafo consistente.
- Sin callback, o con fallo completo del callback, el resultado observado es `ABSTENTION`. Para registros aceptados y sin los defectos arriba descritos: una violación prima (`INCOMPATIBLE`); todo acreditado produce `ADMISSIBLE`; faltantes con acción y fuente producen `REVIEW_REQUIRED`; sin vía de revisión, `ABSTENTION`. Se verificó que positivos y negativos con IDs distintos producen `INCOMPATIBLE`, y que un positivo más un registro `UNRESOLVED` con acción de revisión produce `REVIEW_REQUIRED`.
- Una discrepancia puramente declarativa detectada por `_problem`, como rol no correspondiente, resulta en `ABSTENTION`, no en `INCOMPATIBLE`. Esta distinción puede ser conservadora si no hay evidencia verificada de una violación, pero debe especificarse cómo se comunica una violación de rol realmente demostrada por el verificador. No se equipara una entrada inválida con una incompatibilidad física demostrada.
- Los IDs duplicados se eliminan del conjunto aceptado; un parcial positivo se descarta; registros `UNRESOLVED` con acción válida permiten revisión. Los dos defectos detallados limitan la afirmación general de que los duplicados y malformados siempre conservan el estado contractual correcto.

## Ejecución de pruebas y cobertura faltante

En el árbol exportado del commit se ejecutó exactamente:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_compatibility_gate.py' -v
```

**Resultado real:** 10 pruebas, 10 aprobadas, 0 fallos, 0 errores, 0 omitidas; `Ran 10 tests in 0.008s`, `OK`. Sin advertencias ni excepciones inesperadas en la suite. Entorno: Python 3.11.2, Linux 6.1.158+ x86_64; sin bytecode. Se utilizaron únicamente registros y datos sintéticos en memoria y se eliminó la exportación temporal. Los experimentos adicionales, independientes de la suite y no contados entre las diez pruebas, reprodujeron ambos defectos y la reserva sobre el callback.

Casos relevantes sin cobertura suficiente en las diez pruebas:

1. Conflicto de ID duplicado coexistente con otra acreditación del mismo criterio, y registro malformado junto a una violación válida (defectos anteriores).
2. Frontera de confianza cuando una aplicación permite al usuario suministrar el callback o reclasificar fixtures como operativos; la suite solo comprueba que no se admite la etiqueta sintética original.
3. Todas las propiedades en positivo y negativo mediante un verificador simulado, precedencias con conflictos de IDs diferentes y revisión; la mayor parte de los casos positivos se prueba solo en funciones internas.
4. Cambios de receta, signos, Mix con grafo coherente, entrada efectiva, modo y revisión de método; cobertura de intervalo parcial y canal de manera combinada; diversos registros malformados y su orden.
5. SDI y derivaciones completas con evidencia de cada paso en la frontera de `evaluate`, enlaces PATH/PASSAGE cruzados entre pasos y conflictos de evidencia; pruebas de caducidad y revalidación en una integración futura, inexistente aquí.

No se afirma que todos estos casos estén defectuosos: son huecos o límites de cobertura. Las pruebas focalizadas que ejercitan registros con forma operativa usan autoridades simuladas y no acreditan archivos ni familias reales.
