# Auditoría independiente V3 — compuerta de compatibilidad V1

**Fecha:** 2026-12-21  
**Commit exacto:** [`b8696ea62aba764f725ca6ded77123f2efeec379`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/b8696ea62aba764f725ca6ded77123f2efeec379)  
**Base:** `34bcec269882382d9bbbe32732c3b013330ecd43`  
**Diff de corrección:** https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/34bcec269882382d9bbbe32732c3b013330ecd43...b8696ea62aba764f725ca6ded77123f2efeec379  
**Informe anterior:** [auditoría de `34bcec2`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/082b2b37e6beb49c7efac5f742f61958c0d563e0/docs/auditoria/INFORME_REVISION_CORRECCION_COMPUERTA_34bcec2.md).  
**Referencia contractual:** [contrato V1 en `e2391dcb2e8300330b2b2d27664b5319fe1430ca`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/e2391dcb2e8300330b2b2d27664b5319fe1430ca/docs/diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md).

## Dictamen: APROBADO CON RESERVAS

Los **dos defectos concretos de la auditoría anterior quedan corregidos en las reproducciones solicitadas**: se aísla el ID no hashable sin perder la violación válida, y se canonizan registros de conflicto y acciones en los casos de empate examinados. Las regresiones solicitadas también se mantienen en los escenarios ejecutados. La suite focalizada obtuvo **15 aprobadas de 15**.

**Reserva comprobada:** la igualdad de la `Decision` completa al invertir un lote no es universal. Si la validación de un objeto Python malformado lanza una excepción, `ignored_evidence` incorpora su índice de llegada. Al invertir el lote, cambia ese texto; estado y evidencia válida se conservan en el experimento. No se observó autorización indebida. Por tanto, la corrección puede aceptarse **para los defectos concretos y casos normales evaluados**, pero no debe afirmarse independencia total del orden de todos los diagnósticos sin resolver o especificar esta excepción. La aceptación no supone aptitud operativa ni permiso para restar audio real.

## Alcance y método

Se consultaron directamente del commit fijado:

- [`alice_sdv_sdi/compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b8696ea62aba764f725ca6ded77123f2efeec379/alice_sdv_sdi/compatibility_gate.py).
- [`alice_sdv_sdi/COMPATIBILITY_GATE.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b8696ea62aba764f725ca6ded77123f2efeec379/alice_sdv_sdi/COMPATIBILITY_GATE.md).
- [`tests/test_compatibility_gate.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b8696ea62aba764f725ca6ded77123f2efeec379/tests/test_compatibility_gate.py), el diff, el contrato y el informe anterior.

Se exportó el árbol exacto de Git a directorios temporales independientes, eliminados tras las ejecuciones. Los experimentos usaron fixtures en memoria y el adaptador interno de prueba; algunos registros se etiquetaron `OPERATIONAL` únicamente para simular la frontera, sin acreditar evidencia real. No se modificaron los archivos auditados, motores, MATA ni contratos; no se ejecutaron modelos MVSEP, no se procesó audio real y no se integró la compuerta.

## Reproducción independiente de los defectos anteriores

### ID no hashable

Con `class BadId(str): __hash__ = None`, se construyó un registro sintético con forma operativa y `id=BadId('bad')`, y una violación válida independiente:

| Lote | Estado observado | Evidencia conservada | Descarte |
|---|---|---|---|
| ID malformado, violación | `INCOMPATIBLE` | violación válida | `invalid verifier record ID: expected a plain string` |
| violación, ID malformado | `INCOMPATIBLE` | violación válida | mismo motivo |
| solo ID malformado | `ABSTENTION` | ninguna | mismo motivo |

No hubo excepción. `_check_record` exige `type(id) is str` y rechaza la subclase antes de agrupar; el agrupamiento cuenta además con manejo individual de excepción. Este resultado se limita a los casos reproducidos.

### Orden de conflictos y acciones

Se compararon `Decision` completas, no solo estados, invirtiendo dos registros con el mismo ID y variando por separado: acción, fuente, intervalo, canales, limitaciones y referencia PATH. En los seis casos las decisiones directa e inversa fueron iguales; se conservaron ambos registros del conflicto. Las entradas de cobertura parcial fueron `UNRESOLVED`, no acreditaciones positivas parciales.

En un lote con cuatro registros en conflicto se ejecutaron sus **24 permutaciones**. Las decisiones fueron iguales y las acciones quedaron deduplicadas y ordenadas como `(a, a)`, `(a, z)`, `(b, a)`. La clave incluye los campos de evidencia examinados, y la documentación indica que el orden es representacional y **no asigna prioridad semántica**. El comportamiento del diagnóstico excepcional se trata separadamente en la reserva siguiente.

## Hallazgo residual: índice de llegada en fallos excepcionales de validación

**Ubicación:** [`compatibility_gate.py` líneas 336–340](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b8696ea62aba764f725ca6ded77123f2efeec379/alice_sdv_sdi/compatibility_gate.py#L336-L340). En el bloque de agrupamiento, las líneas 345–348 emplean asimismo un índice para excepciones.

**Reproducción independiente:** usar un `VerifiedEvidence` cuyo campo `operation` sea una instancia de una clase Python cuyo `__eq__` lance `RuntimeError`, y otro registro válido independiente con `VIOLATION`. El verificador simulado entrega el lote completo. Con `(malformado, válido)` se obtuvo `INCOMPATIBLE`, evidencia válida conservada y `ignored_evidence=('record 0: validation failed (RuntimeError)',)`. Con `(válido, malformado)` se obtuvo el mismo estado y evidencia, pero `ignored_evidence=('record 1: validation failed (RuntimeError)',)`. Por ello las decisiones completas **no son iguales**.

El diagnóstico de posición puede ser útil y no altera la clasificación, pero es incompatible con una exigencia incondicional de decisiones completas idénticas para cualquier permutación. Requiere un objeto Python especial que lanza durante la comparación; no se demuestra que una entrada JSON corriente ni un usuario remoto puedan generarlo. Sugerencia acotada: definir si el índice original es parte intencionada de la trazabilidad; de requerirse igualdad completa, utilizar un identificador estable y seguro o separar los índices de llegada de la representación canónica, y añadir regresión. No se pide una reescritura general.

## Regresiones independientes

- **IDs duplicados:** con positivo y violación de fase del mismo ID, más positivo independiente, las seis permutaciones produjeron `ABSTENTION` sin acción y `REVIEW_REQUIRED` con acción; se conservaron ambos registros y el criterio quedó `UNRESOLVED`, sin convertir por sí mismo el conflicto en positivo ni negativo.
- **Violación independiente:** al añadir un registro de violación de ID diferente prevaleció `INCOMPATIBLE`.
- **Aislamiento individual:** intervalos `(0,)`, `None`, `[0,12]`, `(True,12)`, `(-1,12)`, `(0,13)` y `(12,12)`, en ambos órdenes con una violación válida, conservaron la violación y produjeron `INCOMPATIBLE` con un descarte individual. Esto no prueba todos los objetos malformados posibles.
- **Fallo completo:** un callback que lanzó `RuntimeError` produjo `ABSTENTION`, sin evidencia aceptada, con `operational verifier failed (RuntimeError)`.
- **API pública:** `evaluate(operation)` devolvió `ABSTENTION`; pasar `verifier=` produjo `TypeError`. `_evaluate_with_verifier` sigue siendo importable y no es una barrera de seguridad. La aplicación futura debe controlar el callback y autenticar, validar alcance, vigencia y revocación de la evidencia; el módulo no instala un verificador operativo.
- **PATH/PASSAGE:** ausencia de cualquiera de los dos, enlace de PASSAGE a un PATH incorrecto y conflicto del único PATH produjeron `ABSTENTION`.
- **Aislamiento sintético:** tanto la subclase fixture como la copia en `VerifiedEvidence` que conserva dominio `SYNTHETIC` produjeron `ABSTENTION`, con nueve registros descartados y ninguno aceptado. Cambiar la etiqueta no autentica evidencia; no se ejercitó ninguna autorización real.

## Ejecución independiente y cobertura

Comando exacto desde la exportación temporal del commit:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_compatibility_gate.py' -v
```

**Resultado real:** `Ran 15 tests in 0.013s`, `OK`: **15 aprobadas, 0 fallidas, 0 errores, 0 omitidas**. No se observaron advertencias ni excepciones inesperadas en la suite. Entorno: **Python 3.11.2**, **Linux 6.1.158+**, arquitectura **x86_64**. Las reproducciones adicionales anteriores se ejecutaron aparte y no forman parte del recuento de 15 métodos.

## Limitaciones y condiciones pendientes

La auditoría cubre el diff y las combinaciones descritas, no todos los valores Python posibles ni todos los cambios de operación, dependencias o integraciones futuras. La secuencia de registro en el diagnóstico excepcional sigue siendo una reserva explícita sobre igualdad completa. Las pruebas con atestaciones simuladas no demuestran autenticidad, calibración, compatibilidad física, calidad sonora ni seguridad operativa. Antes de cualquier integración real se necesita una frontera de confianza implementada y revisada, revalidación de evidencia y artefactos en el punto de uso y validación independiente correspondiente. **Audio real: NO PROCESADO.**
