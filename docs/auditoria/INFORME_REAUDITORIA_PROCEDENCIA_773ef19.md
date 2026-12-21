# Reauditoría independiente focalizada — procedencia del orquestador SDV/SDI V1

**Fecha:** 2026-12-21  
**Commit corregido auditado:** [`773ef1918437bc56abc2c34850fe0799e9cc0d5c`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/773ef1918437bc56abc2c34850fe0799e9cc0d5c).  
**Commit anterior comparado:** `7a1119763039ca2f95c8f964550f5c719571fd1a`.  
**Diff de la corrección:** https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/7a1119763039ca2f95c8f964550f5c719571fd1a...773ef1918437bc56abc2c34850fe0799e9cc0d5c  
**Informe anterior de Arena:** [`679ce41`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/679ce41dea177957081578c64a4b47c0784cdf6b/docs/auditoria/INFORME_AUDITORIA_ORQUESTADOR_7a11197.md).  
**Base de publicación en Arena:** `679ce41dea177957081578c64a4b47c0784cdf6b`; rama `arena/6de41c04-project-alice-sdv-sdi`.

## Dictamen: APROBADO CON RESERVAS

La corrección de procedencia queda **aceptada dentro del alcance focalizado** y se recomienda cerrar la incidencia crítica examinada. Las reproducciones previas con `False`/`0`, procedencia del stem y `Role`/cadena dejan de producir los resultados defectuosos; 144 permutaciones mixtas conservaron catálogo y decisiones sintéticas. Las suites ejecutadas aprobaron: **13/13 orquestador y 13/13 motores**.

No se detectó defecto crítico reproducible de procedencia en los casos examinados. Existe una **reserva menor de diagnóstico**: algunos stems descartados por origen inválido conservan slot y motivo, pero no el ID de pasada en `Omission`; esto no alteró candidatos ni decisiones en la reproducción. La reserva anterior sobre identidad y metadatos sigue registrada como no bloqueante y no se investigó de nuevo. No se autoriza operación con audio real.

## Alcance, independencia y archivos

Se examinaron el [diff de corrección](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/7a1119763039ca2f95c8f964550f5c719571fd1a...773ef1918437bc56abc2c34850fe0799e9cc0d5c), [`orchestrator.py` corregido](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/773ef1918437bc56abc2c34850fe0799e9cc0d5c/alice_sdv_sdi/orchestrator.py), [`test_motor_orchestrator.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/773ef1918437bc56abc2c34850fe0799e9cc0d5c/tests/test_motor_orchestrator.py), [`MOTOR_ORCHESTRATOR.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/773ef1918437bc56abc2c34850fe0799e9cc0d5c/alice_sdv_sdi/MOTOR_ORCHESTRATOR.md) y el informe anterior. Se exportaron ambos árboles exactos a directorios temporales separados, se ejecutó el mismo guion independiente sobre cada uno y se eliminaron las exportaciones. Los resultados abajo son observaciones de Arena, **no resultados declarados por CodeRabbit**. La inspección estática se identifica separadamente.

No se modificó implementación, motores, MATA ni contratos; no se procesó audio real, se ejecutaron modelos MVSEP o se integró la compuerta. No se reabrieron recetas, aspectos generales de formatos/alineación ni el hallazgo previo de identidad/metadatos.

## Comparación antes/después ejecutada por Arena

Las reproducciones usan constructores del banco de pruebas y objetos en memoria. En la tabla, `E` es un stem vocal Karaoke y `B` un stem instrumental RR; los recuentos indican rutas en el catálogo, no autorizaciones de audio.

| Caso | Antes `7a11197` | Después `773ef19` |
|---|---|---|
| Modelo Karaoke entero `0` y stem válido | 1 ruta SDI | 1 ruta SDI |
| Modelo booleano `False` y stem con ese origen | 0 rutas; el motor informaba modo no confirmado | 0 rutas; se descartan modelo y stem con diagnósticos `add_opt2` |
| Modelos `[0, False]` vs `[False, 0]`, mismo stem válido | 1 ruta vs 0 rutas: dependía del orden | 1 ruta en ambos órdenes; se conserva diagnóstico del modelo inválido |
| Modelo registrado `0` y único stem cuyo propio origen declara `False` | 1 ruta SDI; con evidencia fixture se seleccionaba `SYNTHETIC_BASE` | 0 rutas; descarte `Stem: ModelRun.add_opt2 must be int or NoneType`, slot `E` |
| Stem válido y stem de origen `False`, en ambos órdenes | 1 ruta, pero el inválido quedaba confundido sin diagnóstico | 1 ruta válida en ambos órdenes y descarte del stem inválido |
| Stem `Role.INSTRUMENTAL` y cadena con su valor, válido primero vs cadena primero | 1 ruta SDV vs 0 rutas: dependía del orden | 1 ruta válida en ambos órdenes y descarte `Stem.role must be Role`, slot `B` |
| Solo stem con rol textual | 0 rutas | 0 rutas con diagnóstico de tipo `Role` |

`SYNTHETIC_BASE` de la columna anterior fue una selección simulada del commit defectuoso, no una autorización operativa. En la versión corregida, no se construye candidato cuando solo se aporta el stem de origen inválido.

### Permutaciones y conservación

Se ensayaron todas las **144 combinaciones** de orden de tres modelos (`Karaoke 0`, `Karaoke False`, RR válido) y cuatro stems (Karaoke válido, Karaoke de origen booleano, RR con enum válido, RR con rol textual). Todos los catálogos completos resultaron iguales; también fueron iguales las decisiones de ambas ramas con evidencia sintética específica, con `SYNTHETIC_BASE` para cada base válida. Se observaron tres descartes diferenciados por motivo: modelo `add_opt2`, stem `add_opt2` y stem `role`; los stems válidos permanecieron representados por sus propios orígenes tipados correctamente. Este resultado demuestra las permutaciones examinadas, no determinismo universal para toda entrada Python posible.

### Inspección estática de la corrección

`_origin_error` comprueba el tipo exacto de `Family`, campos de origen y `add_opt2` antes del registro; para Karaoke exige entero `0` o `1`. `_stem_error` valida el origen **del propio stem** y exige `type(role) is Role` antes de agrupar. Los descartes se agregan a `rejected` antes de deduplicar registros válidos, y `_registration_key` se construye solo con orígenes validados. Esto explica los resultados observados; no autentica los datos ni demuestra su veracidad externa.

## Reserva menor: atribución de descartes

**Ubicación:** [`orchestrator.py` líneas 155–160](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/773ef1918437bc56abc2c34850fe0799e9cc0d5c/alice_sdv_sdi/orchestrator.py#L155-L160). Si el origen de un stem es inválido, se registra `Omission(origin=None, slot=..., reason=...)`.

**Reproducción:** dos stems con slot `E`, ambos con `add_opt2=False`, pero con pasadas declaradas `k` y `other-invalid`, generan dos omisiones, ambas `(origin=None, slot='E', reason='Stem: ModelRun.add_opt2 must be int or NoneType')`. Por tanto, no desaparece el número de descartes y se identifica el campo incorrecto, pero no puede atribuirse cada una a su pasada desde esos registros. No se observó pérdida de registros válidos, selección incorrecta ni dependencia de orden. Si se necesita trazabilidad de procedencias inválidas, puede conservarse por separado un identificador seguro de la declaración rechazada; no se exige una nueva ronda documental ni se clasifica como defecto crítico.

## Pruebas reales y entorno

Entorno: **Python 3.11.2**, **Linux 6.1.158+ x86_64**; `PYTHONDONTWRITEBYTECODE=1`. Se ejecutaron desde la exportación del commit corregido:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python3 -m unittest -v \
  test_motor_orchestrator.OrchestratorTest.test_karaoke_boolean_does_not_alias_integer_model_run \
  test_motor_orchestrator.OrchestratorTest.test_karaoke_stem_origin_must_itself_pass_type_validation \
  test_motor_orchestrator.OrchestratorTest.test_role_enum_does_not_alias_its_string \
  test_motor_orchestrator.OrchestratorTest.test_malformed_declarations_are_diagnosed_before_comparison
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_motor_orchestrator.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_sdv_sdi_engines.py' -v
```

- Regresiones focalizadas: **4 aprobadas, 0 fallidas, 0 errores**, `Ran 4 tests in 0.003s`, `OK`.
- Suite completa del orquestador: **13 aprobadas, 0 fallidas, 0 errores**, `Ran 13 tests in 0.010s`, `OK`.
- Suite de motores: **13 aprobadas, 0 fallidas, 0 errores**, `Ran 13 tests in 0.010s`, `OK`.
- Las cuatro focalizadas son parte de las 13 del orquestador, no cuatro pruebas adicionales independientes en el total de esa suite. Ninguna fue omitida; sin advertencias ni excepciones inesperadas en las suites.
- Comparación adicional antes/después: guion temporal de Arena con `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python3 <guion-temporal>`, ejecutado una vez desde cada árbol exportado; resultados en la tabla. Otro guion temporal ejecutó las 144 permutaciones en el árbol corregido.
- El primer intento del guion comparativo, antes de agregar `PYTHONPATH=.`, falló con `ModuleNotFoundError: No module named 'alice_sdv_sdi'`; no ejecutó las reproducciones. Se corrigió el entorno y se repitió con los resultados anteriores. Las suites no se reportan como ejecutadas en ese primer intento.

## Limitaciones

Los datos y evidencias son sintéticos y declarativos; estas pruebas no autentican procedencia real ni evalúan calidad sonora. La auditoría no demuestra ausencia de todos los defectos posibles ni cubre una integración operativa futura. El verificador operativo, uso de audio real y la reserva preexistente de identidad/metadatos permanecen fuera de alcance. Esta aceptación es de la corrección focalizada, no una autorización para restar WAV reales.
