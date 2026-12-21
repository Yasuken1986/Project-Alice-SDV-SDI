# Auditoría externa Arena — Etapa 5C

**Fecha:** 2026-12-21  
**Commit auditado:** [`8558ed2e2405974c332cdd19efd42f2b1472974f`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/8558ed2e2405974c332cdd19efd42f2b1472974f).  
**Padre de implementación comprobado:** [`aa8b37e9e1e5fd75fdef4f4a913c79d9cf17e87a`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/aa8b37e9e1e5fd75fdef4f4a913c79d9cf17e87a). [Diff 5C](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/aa8b37e9e1e5fd75fdef4f4a913c79d9cf17e87a...8558ed2e2405974c332cdd19efd42f2b1472974f).  
**Base y padre de publicación en Arena:** `86c587237a87bb1752cfc2d91a7138deec50a49c`, rama `arena/6de41c04-project-alice-sdv-sdi`.

## Veredicto: NO APROBADA

La integración sintética 5C ejecuta un recorrido positivo completo para `rr-b` y `k-e`, y sus **9 pruebas pasan**. Sin embargo, las reproducciones adicionales demostraron que el arnés puede publicar muestras sintéticas distintas de las calculadas o asociarlas a otro intento después de la ejecución; también puede publicar tras revocación posterior al cálculo. Además, el caso positivo no detecta un intercambio sistemático L/R por la elección de fixtures. Estos hallazgos invalidan la aprobación de 5C **como demostración de integridad y vinculación completas**, aunque no prueban una vulnerabilidad explotable en una aplicación operativa inexistente.

La salida observada es siempre `PublishedArtifact` de `SyntheticStore` en memoria. Los experimentos modificaron explícitamente puntos de prueba de confianza del arnés; no demostraron que un usuario externo pueda controlarlos. `execute()` público permanece cerrado y no se procesó audio real ni se ejecutaron modelos MVSEP. La distinción entre defecto reproducido en la composición sintética y riesgo futuro no verificado es esencial.

## Alcance y fuentes

La modificación 5C añade únicamente [`tests/test_synthetic_end_to_end.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_synthetic_end_to_end.py) y [`SYNTHETIC_END_TO_END.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/SYNTHETIC_END_TO_END.md). Se consultaron solo las dependencias directamente necesarias para contrastar los riesgos reproducidos: [`numeric_executor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/numeric_executor.py), [`publication.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/publication.py), [`wav_adapter.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/wav_adapter.py), [`trusted_host.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/trusted_host.py), [`branch_coordinator.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/branch_coordinator.py) y la fuente fixture `MemorySource` de [`test_numeric_executor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_numeric_executor.py#L15-L39). No se reauditaron sus suites anteriores ni la seguridad matemática de los algoritmos utilizados.

## Hallazgos reproducidos

### H1 — CRÍTICO: se publican bytes distintos del resultado ejecutado y bajo otro intento

**Ubicación:** [`test_synthetic_end_to_end.py` 110–123](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_synthetic_end_to_end.py#L110-L123); [`numeric_executor.py` 39–44 y 205–209](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/numeric_executor.py#L205-L209); [`publication.py` 144–163 y 177–205](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/publication.py#L144-L205).

**Evidencia y reproducción:** usando `SyntheticPipeline.run(change_output=...)`, tras un `_simulate` válido se reemplazaron los bloques por ocho pares float32 `(42.0, -42.0)` y se actualizó `expected_sha256` para esos bytes. `publish` devolvió `PublishedArtifact`; el primer par del staging original era `(-1.0, -1.0)`, pero el publicado fue `(42.0, -42.0)`. En una segunda ejecución se dejó el contenido intacto y se reemplazó solo `output.route.operation.attempt_id` por `other-attempt`: se publicó ese intento aunque el autorizado y ejecutado era `attempt:e2e`.

**Causa e impacto:** `ExecutionReceipt` contiene estado, razón, frames y dominio, pero no vincula bytes ni operación; el publicador coteja el contenido con un hash también suministrado por el llamador y comprueba solo parte de la procedencia del plan. El documento 5C reconoce que la asociación recibo/bytes queda a cargo del anfitrión sintético. Aquí se observó el fallo al manipular ese límite interno de prueba: **resultado sintético incorrecto y atribución incorrecta efectivamente publicados**, no una explotación de firma ni publicación real. La prueba positiva de 5C no demuestra que esa frontera preserve el resultado ejecutado ante sustitución.

**Corrección mínima para demostrar 5C:** vincular y verificar, en la composición sintética, el recibo/resultado producido por la ejecución con la operación exacta y el contenido del staging, sin aceptar como prueba suficiente un hash y ruta ambos reemplazables; añadir dos regresiones para sustitución de bytes con hash coherente y cambio de intento. No se prescribe una arquitectura operativa. **¿Invalida aprobación 5C? Sí.**

### H2 — RELEVANTE: las muestras del cálculo no se verifican contra el WAV autenticado

**Ubicación:** [`test_synthetic_end_to_end.py` 53–65 y 80–103](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_synthetic_end_to_end.py#L53-L65); [`numeric_executor.py` 109–133 y 168–179](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/numeric_executor.py#L109-L133).

**Evidencia y reproducción:** el anfitrión verifica los bytes WAV registrados, mientras `_simulate` consume `MemorySource(op, values=self.samples)`. En el callback de prueba `change_registry`, se modificó únicamente el canal izquierdo de `p.samples['mix']` sumándole `10.0`, sin cambiar el WAV ni el registro de bytes. La ejecución y publicación sintéticas completaron; leyendo de nuevo los WAV originales verificados, el primer par correcto era `(-1.0, -1.0)` y el publicado `(9.0, -1.0)`.

**Causa e impacto:** `MemorySource` declara la identidad del artefacto, pero los bloques de floats que devuelve no están comprobados contra la instantánea WAV verificada. El experimento alteró deliberadamente una estructura interna de confianza; no prueba que un atacante externo pueda hacerlo ni que una futura fuente operativa lo haría. Sí demuestra que el recorrido 5C no detecta una discrepancia de esa proyección en memoria y, por tanto, no prueba por sí mismo la continuidad WAV → muestras calculadas bajo esa falla.

**Corrección mínima:** vincular la fuente de bloques de prueba a la instantánea decodificada validada o verificar su correspondencia al consumirla, y comparar contra un oráculo independiente obtenido del WAV; agregar una regresión que altere muestras después de la lectura sin alterar identidad. **¿Invalida aprobación 5C? Sí, para la propiedad de integridad reclamada.**

### H3 — RELEVANTE: el caso positivo no detecta intercambio L/R

**Ubicación:** [`test_synthetic_end_to_end.py` 42–43 y 171–173](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_synthetic_end_to_end.py#L42-L43).

**Evidencia y reproducción:** las muestras de cada entrada se generan con `(j+i+1, -2*j+i)`. Las restas elegidas producen el mismo valor en ambos canales: `rr-b` da `(-1,-1)` y `k-e` `(-2,-2)` en cada frame. En una prueba puntual se sustituyó solo la fuente fixture por una subclase que intercambia L/R en todos los bloques; el propio método publicado `test_complete_and_reproducible_both_branches` siguió pasando para ambas ramas. Es una mutación de prueba, no un intercambio observado en el código normal.

**Consecuencia:** la prueba positiva no detectaría un fallo de canal consistente a lo largo de ese punto; el objetivo explícito de demostrar integridad L/R no queda cubierto con esos datos. **Corrección mínima:** usar patrones asimétricos e independientes por canal y por fuente, cuyos resultados L y R difieran entre sí y por frame, y comprobar que el intercambio de prueba falla. **¿Invalida aprobación 5C? Sí, como evidencia de integridad de canales.**

### H4 — RELEVANTE: revocación posterior al cálculo no impide la publicación sintética

**Ubicación:** [`numeric_executor.py` 201–209](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/numeric_executor.py#L201-L209); [`test_synthetic_end_to_end.py` 110–123](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/tests/test_synthetic_end_to_end.py#L110-L123); [`publication.py` 144–205](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/publication.py#L144-L205).

**Evidencia y reproducción:** `_simulate` revalida antes y al terminar el cálculo. En `change_output`, después de retornar de `_simulate` y justo antes de `publish`, se añadió la firma de una evidencia del lote a `p.registry.revoked`; sin cambiar contenido ni destino, se obtuvo `PublishedArtifact` y la evidencia figuraba como revocada. La prueba existente solo revoca antes o durante la ejecución, no en esta transición.

**Consecuencia:** se observa publicación en memoria después de que la autorización usada deja de estar vigente según el registro de prueba. El publicador sintético no recibe el host ni revalida; esto es un límite de la composición mostrada, no prueba de que el ejecutor público o un sistema real permita operar con una autorización revocada. **Corrección mínima:** comprobar vigencia en el punto de publicación sintética y añadir la regresión de revocación entre finalización y publicación; especificar el alcance de esa comprobación sin afirmar atomicidad frente a cambios simultáneos que no se haya demostrado. **¿Invalida aprobación 5C? Sí, para el control de revalidación hasta publicación solicitado.**

## Otros riesgos y controles observados

- **Autenticación/alcance:** la suite 5C reproducida rechazó firma inválida, evidencia caducada, revocada antes de autorizar, conflicto, lote vacío y operación de otro alcance; también rechazó cambios en bytes/referencia registrados. **SIN HALLAZGO adicional** en esos casos. No se evaluaron todas las configuraciones de confianza ni se intentó derrotar primitivas criptográficas.
- **Separación SDV/SDI:** los casos normales `rr-b`/SDV y `k-e`/SDI verifican rama y resultado; el publicador compara destino con motor. **SIN HALLAZGO reproducido** de contaminación entre ramas. H1 afecta vinculación de intento dentro de una rama; no demuestra cruce de motores.
- **Geometría y publicación parcial:** en los escenarios de suite, la frecuencia/frames declarados, hashes de WAV y muestras, rechazo de destino ocupado y limpieza de fallos/interrupciones se comprobaron. **SIN HALLAZGO adicional** en esos escenarios. El WAV exportado se escribe y relee separadamente de la publicación en memoria; no se demostró una transacción conjunta.
- **Límite operativo:** por inspección [`execute()` devuelve incondicionalmente `ABSTENTION`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8558ed2e2405974c332cdd19efd42f2b1472974f/alice_sdv_sdi/numeric_executor.py#L47-L51); la prueba 5C también llama al stub y comprueba ese estado. No se activó ejecución operativa. `_simulate` y `SyntheticStore` son internos/sintéticos, no una frontera de seguridad frente a código con control del proceso.

## Pruebas ejecutadas y condiciones

Exportación temporal del commit exacto; Python **3.11.2**, Linux **6.1.158+ x86_64**. Se creó un entorno virtual temporal e instaló `cryptography==51.0.1`, dependencia declarada de host. No se modificó el código auditado. Comando focalizado:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_5c_audit_env/bin/python -m unittest discover -s tests -p 'test_synthetic_end_to_end.py' -v
```

**Resultado real:** `Ran 9 tests in 0.306s`, `OK`: **9 aprobadas, 0 fallidas, 0 errores, 0 omitidas**. No hubo advertencias ni excepciones inesperadas. No se ejecutaron las suites unitarias previas.

**Experimentos adicionales independientes:** se ejecutó el método positivo 5C una vez bajo sustitución de `MemorySource` para intercambio de canales: **1/1 pasó**, a pesar de la mutación (H3). En ejecuciones separadas del arnés, se reprodujeron las sustituciones de H1, modificación de muestras H2 y revocación H4, con aserciones sobre los resultados publicados. Los cambios se aplicaron mediante callbacks o parches temporales en memoria, no como cambios al repositorio. Se generaron únicamente WAV sintéticos temporales del arnés; no se utilizó ninguna canción ni audio real.

## Limitaciones y cierre

La revisión se limita a la integración 5C y sus dependencias directamente implicadas; no pretende reabrir etapas anteriores ni probar todos los patrones de fallo. No existe aquí una vía operativa de ejecución, una fuente real de bloques ni publicación real de audio: los resultados describen **fallos de la demostración y publicación sintética**, y riesgos que deben atenderse antes de apoyarse en ella para futuras etapas. Una vez corregidos H1–H4 y ejecutadas regresiones puntuales, puede reconsiderarse 5C. No se recomienda introducir capas, contratos o investigaciones ajenas a estos casos.
