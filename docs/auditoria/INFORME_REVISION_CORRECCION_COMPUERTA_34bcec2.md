# Auditoría independiente de la corrección de la compuerta V1

**Fecha:** 2026-12-21  
**Commit auditado:** [`34bcec269882382d9bbbe32732c3b013330ecd43`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/34bcec269882382d9bbbe32732c3b013330ecd43)  
**Base:** `7c98a0bbf81ced06193253f65bdb43ca09853668`  
**Diff solicitado:** https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/7c98a0bbf81ced06193253f65bdb43ca09853668...34bcec269882382d9bbbe32732c3b013330ecd43  
**Contrato de referencia:** [V1 en `e2391dcb2e8300330b2b2d27664b5319fe1430ca`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/e2391dcb2e8300330b2b2d27664b5319fe1430ca/docs/diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md).  
**Informe anterior:** [auditoría de `7c98a0b`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/37d8e5ce4e1bff4c607eae8053c639b2b88a4294/docs/auditoria/INFORME_COMPUERTA_COMPATIBILIDAD_7c98a0b.md).

## Dictamen ejecutivo

**La corrección resuelve los dos escenarios originales reproducidos, pero no recomiendo aceptarla todavía como corrección completa de la compuerta V1.** Se identificaron dos defectos adicionales reproducibles: un ID malformado de tipo `str` no hashable provoca una excepción no controlada que impide preservar una violación válida; y, con determinadas claves de ordenación empatadas, el orden de llegada altera el orden de conflictos y acciones en la decisión, aunque no su estado. El primero requiere un tipo Python especial, no una cadena JSON ordinaria; su impacto observado es ausencia de `Decision`, no emisión de `ADMISSIBLE`.

La API pública se abstiene por defecto, y la documentación identifica correctamente que el adaptador interno no es una barrera de seguridad. No se exige ni se presume un verificador operativo implementado. El dictamen se limita a esta corrección y a los casos examinados: **no habilita integración operativa ni resta de audio real**.

## Alcance y archivos consultados

- [Implementación `alice_sdv_sdi/compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/34bcec269882382d9bbbe32732c3b013330ecd43/alice_sdv_sdi/compatibility_gate.py).
- [Documentación `alice_sdv_sdi/COMPATIBILITY_GATE.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/34bcec269882382d9bbbe32732c3b013330ecd43/alice_sdv_sdi/COMPATIBILITY_GATE.md).
- [Suite `tests/test_compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/34bcec269882382d9bbbe32732c3b013330ecd43/tests/test_compatibility_gate.py).
- Diff de los tres archivos, contrato V1 y nuestro informe anterior enlazados arriba.

Se inspeccionaron los objetos Git del commit exacto. Las pruebas corrieron en una exportación temporal independiente, eliminada después. No se modificaron archivos auditados, código, MATA ni contrato; no se ejecutaron modelos MVSEP, no se procesó audio real y no se integraron motores. Este informe se publica separadamente en la rama de Arena.

## Reproducción de los dos defectos anteriores

### 1. Conflicto de IDs con acreditación alternativa: escenario original corregido

Con nueve registros de prueba acreditados, una violación de fase con el mismo ID que el positivo y otra acreditación positiva de fase con ID distinto, la entrada interna ahora conserva ambos registros disputados en `Decision.conflicts`. El criterio de fase queda `UNRESOLVED`, con razón `conflicting verifier record ID; reconciliation required`, y no hay `ADMISSIBLE`. Se verificaron las seis permutaciones de los tres registros:

- Sin acción de conciliación: `ABSTENTION`.
- Con `ReviewAction('reconcile', 'fixture archive')`: `REVIEW_REQUIRED`.
- Con una violación válida independiente y distinta del par en conflicto: `INCOMPATIBLE`, también en ambos órdenes del par.
- Los registros del conflicto conservan sus objetos, referencias y motivos. Una evaluación nueva sin el conflicto puede producir un resultado distinto; no se considera automáticamente conciliado.

Estas comprobaciones confirman que el caso de admisión indebida original se corrige para esos datos. Véase, no obstante, el hallazgo 2 sobre determinismo de los detalles cuando empatan las claves de ordenación.

### 2. Intervalo malformado junto a violación válida: escenario original corregido

Se ensayaron `(0,)`, `None`, `[0, 12]`, `(True, 12)`, `(-1, 12)`, `(0, 13)` y `(12, 12)`, con cada registro malformado antes y después del registro válido. Un negativo válido quedó conservado en `Decision.evidence` y produjo `INCOMPATIBLE`; con los nueve positivos válidos, estos se conservaron y cada caso produjo `ADMISSIBLE` **solo en la simulación con registros etiquetados operativos**. Los registros defectuosos generaron un motivo individual en `ignored_evidence`. La decisión positiva de prueba no autoriza ningún uso real.

El desempaquetado del intervalo ya no precede a la comprobación de tipo y longitud. Por separado, se verificó que un callback que lanza `RuntimeError` y un generador que entrega un registro y luego lanza `RuntimeError` devuelven `ABSTENTION`, sin registros aceptados y con `operational verifier failed (RuntimeError)`: se trata de un lote incompleto del verificador, no de un error de validación individual. El hallazgo 1 limita, sin embargo, la conclusión general sobre **todos** los registros malformados.

## Defectos confirmados de la corrección

### 1. ID `str` no hashable escapa del aislamiento por registro

**Ubicación:** [`compatibility_gate.py` líneas 151–152, 268 y 311–320](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/34bcec269882382d9bbbe32732c3b013330ecd43/alice_sdv_sdi/compatibility_gate.py#L311-L320). `_text` admite subclases de `str`. `_check_record` acepta un ID textual que no es hashable; `groups[item.id].append(item)` se ejecuta fuera del `try` de validación individual.

**Reproducción:** en la exportación del commit, construir un `VerifiedEvidence` operativo válido salvo `id=S('bad')`, con `class S(str): __hash__ = None`. Mezclarlo con una violación válida de ID normal y llamar `_evaluate_with_verifier` con un callback de prueba que entregue ambos. En **ambos órdenes** se observó `TypeError: unhashable type: 'S'`; no se devuelve `Decision`, no se conserva la violación en respuesta y no se registra `ignored_evidence`. El callback sí entregó el lote completo: el error ocurre durante el agrupamiento posterior, no en el verificador.

**Consecuencia:** incumple el aislamiento de errores de registros y la conservación del hallazgo válido en este caso límite. No se observó permiso indebido; el consumidor debe tratar una excepción como no autorización, pero la API auditada no entrega por sí misma el estado contractual. La entrada no es representable como una cadena JSON normal y exige una subclase Python construida por el verificador o adaptador; no se demuestra una vía de explotación remota.

**Corrección focalizada:** validar/canonizar los identificadores antes de agrupar y encapsular de forma individual cualquier fallo de agrupamiento, preservando registros válidos y diagnóstico; añadir regresiones en ambos órdenes con una violación válida. Evitar que el manejo de excepción silencie lotes completos.

### 2. Orden de conflictos y acciones dependiente del orden de llegada cuando empatan claves

**Ubicación:** [`compatibility_gate.py` líneas 219–222 y 321–325](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/34bcec269882382d9bbbe32732c3b013330ecd43/alice_sdv_sdi/compatibility_gate.py#L321-L325). La clave de ordenación de los registros en conflicto omite `review`, entre otros campos; el orden estable de Python conserva la llegada en caso de empate. `_review_actions` preserva ese orden.

**Reproducción:** tomar dos registros de fase con igual ID y mismos `step_id`, propiedad, conclusión, referencia, motivo, autoridad y revisión de método, pero con acciones `ReviewAction('action-a', 'archive')` y `ReviewAction('action-b', 'archive')`. Con el resto de criterios positivos, enviar `(a, b)` y `(b, a)`. Ambos resultados son `REVIEW_REQUIRED` y conservan los dos registros, pero `Decision.conflicts[0].records` y `Criterion.review_actions` invierten su orden; las decisiones completas no son iguales.

**Consecuencia:** no hay admisión indebida ni pérdida de registros en esta reproducción. Sí existe dependencia observable del orden en la representación y posibles comparaciones, serializaciones o prioridades inferidas por consumidores. Si la independencia requerida se refiere únicamente al **estado**, este caso mantiene el estado; si incluye una decisión canónica y sus acciones, no la satisface. Recomendación focalizada: definir si el orden es significativo; si no, establecer ordenación canónica de todos los campos pertinentes y probar empates de clave. No considerar prioridad semántica al primer elemento sin contrato explícito.

## Frontera de confianza

`evaluate(operation)` tiene exactamente un argumento y llama al adaptador interno con `verifier=None`; en la operación sintética utilizada devuelve `ABSTENTION`. Un callback como argumento de palabra clave y registros como segundo argumento posicional producen `TypeError`, sin invocar el callback. La documentación señala que no hay autenticador, autoridad ni verificador operativo instalado, y que la aplicación futura debe autenticar origen, autoridad, método, alcance, vigencia y revocación, además de revalidar en el punto de uso.

`_evaluate_with_verifier` sigue siendo importable y ejecutable desde Python: el guion bajo no constituye control de acceso. Un llamador con control del proceso puede entregar registros fabricados etiquetados `OPERATIONAL` y obtener una decisión simulada `ADMISSIBLE`. El límite real debe establecerlo la aplicación anfitriona, evitando que datos de solicitudes seleccionen el callback o la fuente. Esto es una **reserva de integración documentada**, no se reclama que la presente tarea deba construir autenticación operativa.

## Regresiones de criterios y trazabilidad

- Los nueve criterios siguen separados por paso. En un experimento adicional, ausencia de fase dejó fase sin acreditar y produjo `ABSTENTION` aunque tiempo permanecía acreditado.
- Un `PASSAGE` positivo con referencia a otro `PATH` produjo `ABSTENTION`. Un conflicto sobre el ID del único `PATH` positivo dejó sin acreditar tanto camino como pasada; no se heredó la acreditación. La igualdad completa de operación y la cobertura positiva completa no fueron alteradas en el diff, pero no se prueban aquí todos los cambios de identidad posibles.
- `Decision.evidence` conserva los registros únicos aceptados; `conflicts` conserva los duplicados válidos; `ignored_evidence` contiene motivos de descartes. La distinción no es completa ante el ID no hashable descrito, porque no se genera decisión.
- Los conflictos afectados quedan sin acreditar, pero una violación válida independiente tiene prioridad `INCOMPATIBLE`; el conflicto no se trata por sí solo como prueba negativa autenticada.

## Pruebas ejecutadas y límites de cobertura

Comando exacto desde el directorio temporal exportado del commit:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_compatibility_gate.py' -v
```

**Resultado real:** `Ran 13 tests in 0.012s`, `OK`; **13 aprobadas, 0 fallidas, 0 errores, 0 omitidas**. Sin advertencias ni excepciones inesperadas en la suite. Entorno: **Python 3.11.2**, **Linux 6.1.158+ x86_64**, sin escritura de bytecode. Los experimentos adicionales descritos son independientes de esos 13 métodos; las excepciones indicadas en el hallazgo 1 fueron provocadas y capturadas en esos experimentos, no por la suite.

Las nuevas pruebas cubren el par duplicado con acreditación alternativa, permutaciones, acción de revisión, violación independiente, intervalos malformados y API pública. Persisten huecos relevantes: identificadores y campos de objetos Python malformados que fallen después de `_check_record`; conflictos con claves de orden empatadas; múltiples pasos y conflictos PATH/PASSAGE en el adaptador interno; cambios de receta, signos y Mix coherente; y comportamiento completo de una integración con verificador real, inexistente en este alcance. Estos huecos no demuestran automáticamente otros defectos.

**Condiciones mínimas para reconsiderar aceptación:** corregir y probar el escape por ID malformado; decidir y documentar la semántica de orden de la decisión y, si se requiere independencia completa, corregir el desempate. Reejecutar las regresiones anteriores y una auditoría focalizada. Toda futura integración real requiere además una frontera confiable de verificación y autorización independiente; ninguna prueba aquí acredita una familia o configuración real.
