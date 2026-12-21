# Reauditoría focalizada — H1 y sondeo Android/Termux

**Dictamen: REQUIRES CORRECTION.** La ventana exacta H1 anterior —retorno de `_stage` antes de asignar su resultado— queda corregida en la reproducción independiente; el sondeo también detecta la corrupción de contenido antes ignorada. Sin embargo, se reprodujo una ventana posterior, al retorno de `_run_synthetic_route`, en la que una interrupción instrumentada deja el WAV publicado sin nota. Además, una excepción personalizada cuyo `add_note()` falla puede ocultar la excepción original. No se demostró sobrescritura real ni corrupción dentro del modelo de host confiable. Android/Bionic sigue sin verificar.

## Identificación

- Repositorio `Yasuken1986/Project-Alice-SDV-SDI`, rama de implementación indicada `coderabbit/motor-orchestrator-v1`.
- Commit auditado [`7fb8ddba8619612eebc1bba2af172b150e82bf14`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/7fb8ddba8619612eebc1bba2af172b150e82bf14), padre `b7896daac609f887208ac88a33b09d3f3835f8cd`, [diff exacto](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/b7896daac609f887208ac88a33b09d3f3835f8cd...7fb8ddba8619612eebc1bba2af172b150e82bf14).
- Antecedente: [auditoría H1](INFORME_AUDITORIA_PUBLICADOR_ANDROID_b7896da.md), commit Arena `f267b6b5d1ae7894b4e6aae5d605226b5a8e6a06`.
- Cinco archivos del diff examinados: [`publication.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/publication.py), [`route_integration.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/route_integration.py), [`_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/_atomic_publish.py), [`test_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/tests/test_atomic_publish.py), [`IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md). Se consultaron selectivamente fixtures y pruebas de integración para verificar las rutas, sin reauditar subsistemas ajenos.

## Resultado de H1 y secuencia

| Paso | Resultado |
|---|---|
| Registro previo | [`_publish_file`:332–341](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/publication.py#L332-L341) construye resultado con intento, destino y SHA-256 y guarda `(result, verified)` antes de `commit`; `verified` contiene dispositivo/inode. El registro es **en memoria**, no durable. |
| Ventana H1 original | **RESUELTA en el caso ensayado.** El intento compartido sobrevive a la llamada `_stage` y el `except` exterior llama `reconcile`. Inyección independiente en el opcode `RETURN_VALUE` de `_stage`: mismo `KeyboardInterrupt`, destino existente y nota `published` con intento y hash coincidente. |
| Regresión nueva | El test `test_interrupt_on_stage_return_reconciles_and_retry_does_not_replace` envuelve `_stage`, espera a que retorne y lanza dentro del wrapper antes de que el llamador reciba el valor; representa el mismo estado observable del llamador, aunque no inyecta en el opcode original. La traza independiente cubrió directamente ese opcode. El reintento del test preserva inode y bytes. |
| Limpieza | El `ExitStack` sale antes del retorno exterior. El test inyecta error de limpieza posterior a publicar y confirma nota, excepción `OSError` y bytes intactos; aprobado. La nueva ventana descrita abajo sucede **después** de esa limpieza. |
| Conciliación normal | [`_FileCommit.reconcile`:285–313](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/publication.py#L285-L313) coteja `lstat`, `fstat` del descriptor leído y SHA-256. En ensayos directos: coincidencia confirma; destino ausente, inode distinto con bytes iguales, bytes alterados con mismo inode y fallo simulado de lectura quedan `unconfirmed`. No se modificaron destinos durante esas conciliaciones. La garantía asume directorio confiable sin cambios concurrentes externos. |

## Hallazgo A — ventana posterior a limpieza y antes de entregar resultado final

**Ubicación:** [`route_integration.py:118–125`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/route_integration.py#L118-L125). En CPython 3.11.2, la tabla de excepciones de `_run_synthetic_route` no cubre su último opcode `RETURN_VALUE`: el `result` ya está asignado, la limpieza ya terminó y el llamador todavía no recibió el valor.

**Reproducción independiente:** una traza de opcodes lanzó `KeyboardInterrupt` en ese `RETURN_VALUE`. Resultado: la misma excepción, archivo existente con SHA-256 `95e5b406e9d6a93964e2796b85490299d7caafdd7ff544b14302bc2b097b10c2`, y ninguna nota. También se reprodujo enviando `SIGINT` al propio proceso desde la traza en ese punto. La instrumentación fuerza ese punto; no se midió la probabilidad de una señal externa real en Android. El mismo procedimiento en el retorno de `_stage` sí produjo nota correcta.

**Impacto:** un consumidor puede recibir interrupción sin recibo ni aviso de que el resultado quedó publicado; no se demostró WAV parcial ni sobreescritura. La documentación promete nota para una excepción que llegue tras iniciar commit, por lo que esa afirmación es demasiado amplia para la frontera final. El reintento sin reemplazo evita sustitución pero por sí solo no aporta procedencia del intento previo.

**Corrección necesaria:** definir e implementar un protocolo de entrega/conciliación que sobreviva a la frontera entre funciones: por ejemplo, conservar en el llamador o en un registro de intento accesible fuera de la función destino, identidad e información de hash antes de la operación y tratar cualquier retorno interrumpido como incierto hasta reconciliar. Añadir regresión específica para la salida de `_run_synthetic_route`, no solo `_stage`. Para SIGKILL o apagón se necesita persistencia externa; no es posible garantizar notas de una excepción que nunca llega a ejecutarse. Alternativamente, si se decide limitar el contrato a excepciones dentro del ámbito protegido, documentar explícitamente esa frontera y exigir conciliación conservadora al llamador antes de cualquier reintento.

## Hallazgo B — fallo de `add_note` puede ocultar la excepción original

**Ubicación:** [`publication.py:297–313`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/publication.py#L297-L313), llamado desde `route_integration.py:123–125`. Los errores de lectura de la conciliación se capturan, pero `exc.add_note(...)` se ejecuta fuera de esa protección.

**Reproducción:** se inyectó un error de limpieza posterior a la publicación, subclase de `OSError` cuyo `add_note` levanta `RuntimeError`. Se propagó `RuntimeError`, con el `OSError` original solo en `__context__`; el destino seguía existente. Este es un caso sintético de excepción personalizada, no se observó con `OSError`/`KeyboardInterrupt` estándar. Incumple la garantía general de no ocultar la excepción original para esa clase de excepción.

**Corrección necesaria:** hacer best-effort también la preparación e inserción de la nota y preservar mediante `raise` la excepción original cuando la anotación falle; registrar/conciliar externamente si no se puede anotar. Añadir test de fallo de anotación y mantener la limitación ante una segunda interrupción o muerte abrupta.

## Sondeo y no regresión

- **Sondeo reforzado:** [`_atomic_publish.py:42–68`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7fb8ddba8619612eebc1bba2af172b150e82bf14/alice_sdv_sdi/_atomic_publish.py#L42-L68) usa marcadores distintos y exige `EEXIST`, inode y contenido sin cambios en ambos archivos. Tras movimiento a nombre libre verifica inode y contenido; los tests rechazan corrupción simulada del mismo inode tanto en origen como destino. El sondeo usa `TemporaryDirectory` y no toca el destino real; se propagan fallos y se limpia el directorio desechable normalmente.
- **Reserva concreta de comprobación de origen:** al comprobar ausencia usa `source.exists()`, que sigue symlinks. Una primitiva *simulada defectuosa* que mueve correctamente el archivo y deja en el nombre original un symlink colgante pasa el sondeo; se reprodujo abajo. No se observó que `renameat2` real haga esto, ni se infiere una vulnerabilidad o sobrescritura en Android. Si se pretende asegurar literalmente que no queda ninguna entrada de origen, comprobar ausencia con `lstat`/`lexists` y añadir regresión. El sondeo sigue siendo puntual, no demuestra atomicidad general ni comportamiento bajo concurrencia en otros montajes.
- **Selección y no reemplazo:** el diff no cambia `os.link` preferido, selección de `renameat2` ni flag `RENAME_NOREPLACE=1`; no hay fallback inseguro. Si `os.link` es invocable pero falla, no se intenta rename: disponibilidad limitada y fallo cerrado. Tests de colisión con archivo, directorio y symlinks, colisión tardía, carreras de dos procesos y reintento aprobaron en Linux.
- **Cuatro rutas/formato:** test ordinario y test de vía nativa simulada verificaron WAV IEEE FLOAT32, 44.100 Hz, estéreo y muestras L/R asimétricas de las cuatro rutas. La selección Android se simula y la llamada real usa **glibc**, no Bionic. Se probaron además procedencia incompatible, sustitución/revocación, revocación tras carga, geometría y staging alterado. El diff no modifica fórmulas, autorización/revalidación, revocación ni MATA; no se afirma que existan mecanismos operativos ya implementados.
- **Hipótesis de integridad:** cotejar inode y hash no elimina carreras frente a un actor con permisos para modificar el staging o directorio. El modelo exige host y directorios confiables sin ese escritor; no se probó seguridad fuera de tal contrato. Sin `fsync` de directorio ni journal persistente no se garantiza durabilidad ante apagón.

## Evidencia independiente frente a reportada

**Ejecutado independientemente:** Linux `6.1.158+ x86_64`, glibc 2.36, `/tmp` ext4, Python 3.11.2, cryptography 45.0.7, SoundFile 0.13.1, libsndfile 1.2.2, NumPy 2.2.6. Exportación por `git archive` del objeto exacto. `test_atomic_publish`: **16/16 OK**. Integración selectiva: **6/6 OK**. Además, cinco escenarios directos de conciliación, las dos inyecciones de frontera, una de SIGINT instrumentado, una excepción personalizada en limpieza y el sondeo de symlink colgante: resultados descritos arriba. No se ejecutaron pruebas en el Poco, audio real, MVSEP ni `execute()` público.

**Reportado por CodeRabbit, no repetido íntegramente:** el documento de implementación indica 23 focalizadas (16 adaptador y 7 integración) en Linux y 37 de la implementación anterior. La ejecución independiente anterior no debe confundirse con esas cifras ni con ejecución en Android.

**No verificado:** carga y ABI real de `libc.so` Bionic, detección real de Termux, montaje del dispositivo, comportamiento de señales sin instrumentación en Android, apagones y persistencia. Sin extrapolar a audio real.

### Comandos de pruebas existentes

```sh
git archive 7fb8ddba8619612eebc1bba2af172b150e82bf14 | tar -x -C "$DIR"
cd "$DIR"
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_atomic_publish
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v \
 test_route_integration.RouteIntegrationTests.test_four_routes_publish_exact_asymmetric_float32 \
 test_route_integration.RouteIntegrationTests.test_karaoke_derived_route_rejects_incompatible_provenance \
 test_route_integration.RouteIntegrationTests.test_karaoke_derived_route_rejects_substituted_stem_and_revoked_evidence \
 test_route_integration.RouteIntegrationTests.test_revocation_after_loading_wav_stops_before_calculation \
 test_route_integration.RouteIntegrationTests.test_wrong_mix_geometry_does_not_publish \
 test_route_integration.RouteIntegrationTests.test_publication_rejects_changed_staging
```

### Reproducción de ambas ventanas de retorno

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import dis, sys
from pathlib import Path
from alice_sdv_sdi import route_integration as ri
from alice_sdv_sdi.trusted_host import TrustedHost
import test_route_integration as tests
for function in (ri._stage, ri._run_synthetic_route):
    case = tests.RouteIntegrationTests()
    route, registry, target = case.fixture('rr-b')
    offsets = {i.offset for i in dis.get_instructions(function) if i.opname == 'RETURN_VALUE'}
    error = KeyboardInterrupt('interruption at return')
    def trace(frame, event, arg):
        if frame.f_code is function.__code__:
            if event == 'call': frame.f_trace_opcodes = True
            elif event == 'opcode' and frame.f_lasti in offsets: raise error
        return trace
    try:
        sys.settrace(trace)
        try: ri._run_synthetic_route(route, TrustedHost(registry), target)
        except KeyboardInterrupt as exc:
            sys.settrace(None)
            p = Path(target.destination); notes = getattr(exc, '__notes__', [])
            print(function.__name__, 'same exception:', exc is error, 'exists:', p.exists(),
                  'notes:', notes, 'sha256:', tests.file_hash(p))
            assert exc is error and p.exists()
            if function is ri._stage: assert notes and 'published;' in notes[0]
            else: assert not notes
        else: raise AssertionError('not interrupted')
    finally:
        sys.settrace(None)
        case.doCleanups()
PY
```

### Reproducción del fallo de anotación

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from alice_sdv_sdi import route_integration as ri
from alice_sdv_sdi.trusted_host import TrustedHost
import test_route_integration as tests
class CleanupFailure(OSError):
    def add_note(self, note): raise RuntimeError('injected add_note failure')
cleanup = TemporaryDirectory.cleanup
case = tests.RouteIntegrationTests()
route, registry, target = case.fixture('rr-b')
original = CleanupFailure('initial error')
def fail_clean(tmp):
    if Path(tmp.name).name.startswith('.alice-'):
        cleanup(tmp)
        raise original
    return cleanup(tmp)
try:
    with patch.object(TemporaryDirectory, 'cleanup', fail_clean):
        try: ri._run_synthetic_route(route, TrustedHost(registry), target)
        except BaseException as exc:
            print(type(exc).__name__, str(exc), 'original context:', exc.__context__ is original,
                  'destination:', Path(target.destination).exists())
            assert isinstance(exc, RuntimeError) and exc.__context__ is original
            assert Path(target.destination).exists()
        else: raise AssertionError('expected error')
finally: case.doCleanups()
PY
```

### Reproducción del límite `exists()` en el sondeo

```sh
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import errno, os, tempfile
from alice_sdv_sdi import _atomic_publish as atomic
seen = []
def broken(source, target):
    if target.exists(): raise FileExistsError(errno.EEXIST, 'collision')
    os.rename(source, target)
    source.symlink_to('absent')
    seen.append((source.is_symlink(), source.exists()))
with tempfile.TemporaryDirectory() as directory:
    atomic._probe(broken, directory)
assert seen == [(True, False)]
print('probe accepted dangling source:', seen)
PY
```
