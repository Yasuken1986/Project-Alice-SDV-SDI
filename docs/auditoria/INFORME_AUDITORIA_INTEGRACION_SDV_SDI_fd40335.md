# Auditoría independiente — integración sintética SDV/SDI

**Fecha:** 2026-12-21  
**Commit auditado:** [`fd403353d38111dafc7281973d69601f07288e37`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/fd403353d38111dafc7281973d69601f07288e37).  
**Padre de implementación comprobado:** [`eb35ac2b97debd400b257149e1b0f3fca129b5ab`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/eb35ac2b97debd400b257149e1b0f3fca129b5ab).  
**Diff auditado:** https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/eb35ac2b97debd400b257149e1b0f3fca129b5ab...fd403353d38111dafc7281973d69601f07288e37  
**Base y padre de publicación en Arena:** `f0d638d053c75e3be52ca8221c7dfcfb5310aa5a`, rama `arena/6de41c04-project-alice-sdv-sdi`.

## Dictamen por área

| Área | Resultado | Alcance del resultado |
|---|---|---|
| Cálculo y rutas sintéticas | **PASS** | Tres rutas habilitadas y bloqueo de `k-c-plus-d` en los casos examinados. |
| Contrato de entrada | **PASS_WITH_RESERVATIONS** | Formatos requeridos verificados con fixtures pequeñas; límite de bytes comprobado en la compuerta, no con un archivo de audio válido exacto de 100 MB. |
| Precisión numérica | **PASS_WITH_RESERVATIONS** | FLOAT64 en la ruta integrada hasta el escritor; no exhaustivo, y el rechazo de ciertos límites llega al llamador con motivo genérico. |
| Integridad de exportación | **PASS** | WAV sintético en memoria: cabecera, frames, muestras y hash del contenedor comprobados en los casos ejecutados. |
| Memoria acotada de extremo a extremo | **FAIL** | La memoria total no es proporcional solo al tamaño de bloque: se conservan entradas codificadas y resultados completos. Es una limitación reconocida, no corrupción de audio demostrada. |
| Publicación persistente | **NOT_EXECUTED** | La integración publica en `SyntheticStore` volátil; no existe aquí exportación persistente operacional demostrada. |
| Prueba futura con audio real | **BLOCKED** | `execute()` público permanece cerrado; no hay autorización operativa ni evidencia suficiente para declarar preparación real. |

**Conclusión:** los casos sintéticos evaluados respaldan la corrección de las tres fórmulas y la precisión hasta la escritura final, con las reservas indicadas. No se detectó corrupción de muestras reproducible en esos casos. **No se puede afirmar memoria acotada de extremo a extremo ni preparación para audio real.** No se procesaron canciones ni archivos del usuario, no se ejecutó MVSEP y no se habilitó `execute()`.

## Alcance y archivos examinados

Se inspeccionaron el [diff](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/eb35ac2b97debd400b257149e1b0f3fca129b5ab...fd403353d38111dafc7281973d69601f07288e37), [`route_integration.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/route_integration.py), [`numeric_executor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/numeric_executor.py), [`publication.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/publication.py), [`wav_adapter.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/wav_adapter.py), [`mata/streaming.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/mata/streaming.py), documentación del enlace y pruebas focalizadas de integración, ejecutor, extremo a extremo y publicación. El árbol exacto se exportó temporalmente y se eliminó tras las pruebas; no se modificó implementación ni se publicaron archivos de prueba.

## Entrada y precisión

### Formatos, canales y tamaño

`_AudioSource` fija bytes codificados obtenidos del registro, exige `0 < len(raw) <= 100_000_000` **antes de decodificar**, y verifica referencia y hash de esos bytes ([líneas 21–36](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/route_integration.py#L21-L36)). Después `_reader` y `_AudioSource.blocks` comprueban dos canales, 44.100 Hz, frames y subtipos permitidos. Se trata del enlace sintético interno; no debe confundirse con la interfaz separada `wav_adapter.read_wav`, que conserva su propio límite de 64 MiB y salida float32.

**Pruebas independientes ejecutadas:** WAV PCM16, PCM24, PCM32, IEEE FLOAT y DOUBLE, y FLAC PCM16 y PCM24 produjeron los pares estéreo esperados; se rechazaron WAV PCM_U8, WAV ULAW y FLAC PCM_S8. La suite de integración rechazó geometrías incorrectas y más de 100.000.000 bytes. Adicionalmente, se pasó un objeto de **100.000.000 bytes** con referencia/hash correctos por la compuerta de longitud/identidad y se rechazó uno de **100.000.001**. Los bytes exactos de frontera eran arbitrarios, no un audio decodificable: **no se verificó funcionalmente un archivo de audio válido con tamaño exacto de frontera**. Se cubrió una selección, no todos los formatos no admitidos o archivos malformados.

### FLOAT64 y conversión final

Por inspección, `MataBlock.frames()` decodifica FLOAT32 a `float` Python, DOUBLE mediante `<dd` y PCM mediante enteros normalizados a `float`; la resolución original de PCM/float32 no aumenta por usar FLOAT64. En este entorno Python usa doble precisión para los cálculos. `_run_synthetic_route` solicita explícitamente `float64_staging=True`; `_simulate` mantiene los intermedios de cada grafo en `float` y entrega `<dd` al escritor. `_WavStaging.write` convierte a `<ff` al escribir el WAV final. No se observó reutilización de salida float32 como operando de una operación posterior **en esta ruta integrada**. La opción heredada `_simulate(..., float64_staging=False)` sigue existiendo para otras simulaciones: no debe extenderse la conclusión a todas las entradas internas posibles.

**Reproducción independiente:** con WAV DOUBLE `M=(1+2⁻⁴⁰, -1-2⁻³⁹)` y stem `(1,-1)`, la ruta `rr-b` publicó exactamente `(2⁻⁴⁰,-2⁻³⁹)` en float32. Una conversión previa a float32 habría eliminado esas diferencias. Se observaron sin clipping `(2.5,-3.125)` y subnormales float32 `±2⁻¹⁴⁹`. En el escritor aislado, `±float32_max` se conservaron; un valor ligeramente superior se redondeó al máximo finito y un valor suficientemente superior se rechazó por overflow. `2⁻¹⁵¹` se rechazó por redondear a cero. En la ruta completa, tanto underflow como overflow impidieron publicar; el motivo visible fue el genérico `execution refused: simulation failed`. Este último es una **limitación menor de diagnóstico**, no un resultado numérico incorrecto observado. Los valores no finitos se rechazan en el ejecutor y/o publicador; la prueba focalizada existente cubre ejemplos.

## Fórmulas, exportación y publicación

La suite de integración ejecutada verificó con señales L/R asimétricas: SDV `rr-b` = `M−B`; SDV `rr-a-minus-d` = `M−(A−D)` con el intermedio explícito; SDI `k-e` = `M−E`. Sus primeros pares fixture esperados son respectivamente `(6,-7)`, `(5,-6)` y `(5,-2)`. El ejecutor verifica el grafo contra el plan del motor, mantiene orden de operandos y procesa ambos canales por separado. `k-c-plus-d` se rechaza explícitamente antes de solicitar artefactos en este enlace; no se habilitó ni se evaluó su semántica real.

`_WavStaging` escribe temporalmente una cabecera IEEE float32 estéreo, redondea las muestras FLOAT64 y verifica geometría y subtipo. La suite reabrió el contenedor en memoria con SoundFile y comprobó `WAV`, `FLOAT`, dos canales, 44.100 Hz y ocho frames. El publicador verifica tanto hash de muestras como hash de **cabecera + contenido**; `PublishedArtifact.wav_bytes` recompone el WAV íntegro. No se observaron normalización, ganancia, EQ, compresión, limitación, clipping intencional ni dither en el camino auditado; existe el redondeo numérico requerido para float32.

El cálculo genera un WAV temporal mediante `TemporaryFile`, luego `SyntheticStore` retiene en memoria `content`, cabecera y metadatos; acceder a `wav_bytes` reconstruye bytes del contenedor. No se publica un archivo persistente a una ruta operacional. La verificación de un WAV en memoria no demuestra que exista publicación persistente. No se ejecutó `wav_adapter.write_wav` para convertir esta publicación en una salida operacional.

## Hallazgo de memoria — RELEVANTE, limitación reconocida

**Ubicación y evidencia:** `_AudioSource.__init__` guarda todos los `raw` de los operandos ([25–36](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/route_integration.py#L25-L36)); `blocks` decodifica hasta 4.096 frames y los materializa en tuplas ([41–55](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/route_integration.py#L41-L55)). El cálculo y escritura temporal son por bloques, pero `_WavStaging.output()` construye una tupla que contiene **todas** las muestras float32 ([111–116](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/route_integration.py#L111-L116)); `SyntheticOutput` la conserva. `publish` acumula un `bytearray` completo, lo copia a `bytes` y el almacén conserva el resultado ([186–208](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/fd403353d38111dafc7281973d69601f07288e37/alice_sdv_sdi/publication.py#L186-L208)); `wav_bytes` puede crear otra copia. Pueden coexistir referencias y copias adicionales según el intérprete y el lector. El registro también conserva/proporciona bytes completos. El límite de entrada comprimida FLAC no equivale a un límite igual de muestras decodificadas.

**Medición independiente acotada:** con `1.048.576` frames sintéticos, tras preparar el stream y comenzar `tracemalloc` inmediatamente antes de `output()`, la tupla acumuló `8.388.608` bytes de muestras en 256 bloques; el pico rastreado fue `8.422.432` bytes. Esta medición aísla esa llamada, **no** es el pico de memoria total del proceso ni contempla memoria nativa de libsndfile, entradas o publicación. La prueba existente `test_decoded_windows_stay_bounded` mide solo ventanas de decodificación después de crear el archivo y la fuente; no demuestra memoria acotada de extremo a extremo.

**Impacto práctico:** memoria y posibles copias crecen con la suma de entradas y el resultado; canciones largas, varias pasadas o FLAC comprimidos pueden provocar presión de memoria o fallo de ejecución. No se reprodujo un fallo por falta de memoria ni corrupción. La documentación de integración ya reconoce la acumulación. **Corrección mínima si se requiere el requisito de memoria acotada antes de operar:** medir el pico de la ruta completa con tamaños representativos y evitar la acumulación completa en los puntos identificados, o establecer límites explícitos de recursos compatibles con el uso; esto no exige reconstruir ahora el sistema. Hasta entonces no afirmar complejidad de memoria total `O(tamaño de bloque)`.

## Pruebas ejecutadas por Arena

Entorno: **Python 3.11.2**, **Linux 6.1.158+ x86_64**, `soundfile 0.13.1`, `libsndfile 1.2.2`, `numpy 2.4.6`, `cryptography 51.0.1`, en un entorno virtual temporal. Solo se usaron señales generadas; no se consultaron canciones del usuario. Comandos desde el árbol exportado:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_numeric_audit/bin/python -m unittest discover -s tests -p 'test_route_integration.py' -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests /tmp/alice_numeric_audit/bin/python -m unittest -v test_numeric_executor.ExecutorTests.test_two_steps_keep_parenthesized_float64_order test_numeric_executor.ExecutorTests.test_nonfinite_overflow_and_float32_boundary
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_numeric_audit/bin/python -m unittest discover -s tests -p 'test_publication.py' -v
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_numeric_audit/bin/python -m unittest discover -s tests -p 'test_synthetic_end_to_end.py' -v
```

- Integración: **11 aprobadas, 0 fallidas, 0 errores, 0 omitidas**, `Ran 11 tests in 1.074s`, `OK`.
- Ejecutador, selección puntual: **2 aprobadas, 0 fallidas, 0 errores**, `Ran 2 tests in 0.010s`, `OK`.
- Publicación: **13 aprobadas, 0 fallidas, 0 errores**, `Ran 13 tests in 0.034s`, `OK`.
- Extremo a extremo: **12 aprobadas, 0 fallidas, 0 errores**, `Ran 12 tests in 0.361s`, `OK`.
- Experimentos adicionales fuera de unittest: formatos y rechazos enumerados; cancelación FLOAT64; límites de conversión; frontera de longitud sin audio válido; medición aislada de memoria. Sus resultados aparecen arriba y no se incluyen en el recuento de 38 métodos. No se repitieron indiscriminadamente todas las suites históricas ni se afirma haber ejecutado 54 pruebas.
- En un primer intento de instalar dependencias se comprobó que no existía el entorno temporal de una sesión anterior (`No such file or directory`); se creó uno nuevo e instalaron dependencias antes de ejecutar las pruebas. No se observaron advertencias ni excepciones inesperadas durante los unittest; las excepciones de formato/rango fueron esperadas y comprobadas.

## Limitaciones y siguiente acción

Las verificaciones de formato y precisión son representativas, no exhaustivas para todos los archivos WAV/FLAC o tamaños. No se ha evaluado el pico total de memoria con entradas de tamaño real ni una salida persistente. La infraestructura y credenciales son sintéticas; `execute()` sigue en `ABSTENTION`, y no se ha realizado validación acústica ni procesamiento de audio real. **Siguiente acción recomendada:** mantener cerrada la vía operativa, acordar límites de memoria y medir el recorrido completo con fixtures sintéticas representativas antes de decidir cualquier etapa posterior. La autorización de pruebas con audio real corresponde al usuario.
