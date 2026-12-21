# Reauditoría final — publicador Android/Termux, commit 65690bf

**Dictamen: APPROVED WITH RESERVATIONS**, limitado al adaptador y a su uso sintético bajo el contrato documentado. Los casos específicos A, B, H1 y el sondeo quedan corregidos en las condiciones ensayadas. La recuperación en el retorno final requiere que el consumidor retenga un `_FileCommit` propio; el argumento sigue siendo opcional y, si se omite, esa recuperación no está disponible. Android/Bionic/ARM64/Termux no se ha validado. No se encontraron defectos que justifiquen invalidar el proyecto completo.

## Identificación y archivos

- Repositorio `Yasuken1986/Project-Alice-SDV-SDI`; rama de implementación declarada `coderabbit/motor-orchestrator-v1`.
- Commit auditado [`65690bf5ac2d82fa59410bb09015359eeb0adf02`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/65690bf5ac2d82fa59410bb09015359eeb0adf02), padre `7fb8ddba8619612eebc1bba2af172b150e82bf14`; [diff exacto](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/7fb8ddba8619612eebc1bba2af172b150e82bf14...65690bf5ac2d82fa59410bb09015359eeb0adf02).
- Antecedente: [reauditoría A, B y sondeo](INFORME_REAUDITORIA_PUBLICADOR_ANDROID_7fb8ddb.md), publicada en `01bb2b6856f04899c08acfe7c37ae5a8044ab3e8`.
- Cinco archivos modificados y examinados: [`_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/_atomic_publish.py), [`publication.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/publication.py), [`route_integration.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/route_integration.py), [`tests/test_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/tests/test_atomic_publish.py) y [`docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md). También se consultaron selectivamente pruebas y fixtures de integración.

## Resultado por hallazgo

| Aspecto | Resultado y evidencia |
|---|---|
| **A — retorno final con intento retenido** | **PASS_LIMITED.** El consumidor puede crear `_FileCommit()` antes de llamar y pasarlo por `attempt=`; [`route_integration.py:103–108,123–129`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/route_integration.py#L103-L129) exige que sea nuevo. `_publish_file` registra resultado, identidad del intento, ruta, hash y `stat` antes de commit ([`publication.py:351–360`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/publication.py#L351-L360)). El test nuevo interrumpe mediante `sys.setprofile` al retorno final, después de la limpieza, conserva excepción e intento y concilia. Independientemente, una traza en el opcode `RETURN_VALUE` recuperó el resultado y su hash desde el intento retenido. |
| **Confirmación, limpieza y reintento** | **PASS_LIMITED.** [`confirmed_result()`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/publication.py#L285-L300) devuelve metadatos solo si coinciden identidad de `lstat`, identidad del descriptor `fstat` y SHA-256. En ensayos independientes, destino ausente, inode distinto con bytes iguales, bytes modificados en el mismo inode y lectura fallida dieron `None`; coincidencia dio resultado. No se modificaron destinos al conciliar. Los tests verifican limpieza fallida y reintento sin reemplazar inode ni bytes. `None` significa **no confirmado**, no éxito ni prueba de ausencia. |
| **H1 original** | **PASS.** La regresión de interrupción en el retorno de `_stage`, anterior a la asignación en el llamador, sigue aprobando y concilia con hash e intento. |
| **B — notas** | **PASS_LIMITED.** [`_add_note_best_effort`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/publication.py#L302-L332) incluye construcción e inserción de nota dentro de `try/except BaseException`. La regresión inyecta `add_note()` defectuoso en un error de limpieza, comprueba identidad exacta de la excepción original y bytes publicados intactos. Ensayo adicional: fallo del constructor de nota se absorbe sin alterar el objeto de excepción. La nota es de mejor esfuerzo, no un registro persistente. |
| **Sondeo** | **PASS_LIMITED.** [`_probe`:42–68](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/alice_sdv_sdi/_atomic_publish.py#L42-L68) conserva comprobaciones de marcadores distintos e inode/contenido para ambos archivos ante `EEXIST`, e inode/contenido al mover a nombre libre. `os.path.lexists` rechaza también origen colgante. El test usa una primitiva **simulada** defectuosa; no atribuye ese comportamiento a `renameat2` real. Los archivos son desechables en directorio temporal. El sondeo es puntual, no prueba formal de concurrencia ni de otros montajes. |

## Cuestión obligatoria: `attempt` opcional

**Observación reproducida:** si se omite `attempt`, `_run_synthetic_route` crea uno interno. Inyectando una interrupción en su `RETURN_VALUE` final, el destino quedó publicado y el consumidor recibió la excepción sin nota ni acceso a ese objeto interno. Con intento propio en la misma ventana, `confirmed_result()` y `reconcile()` recuperaron los metadatos correctos. La ruta opcional, por tanto, **no cumple una garantía incondicional de recuperación en el retorno final**.

**Evaluación:** el código es privado y el [documento de implementación:35–51](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/65690bf5ac2d82fa59410bb09015359eeb0adf02/docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md#L35-L51) exige explícitamente que el consumidor retenga el intento para cubrir esa frontera y reconoce la limitación si se omite. Bajo ese contrato condicionado, y dado que se observó recuperación con intento propio, se clasifica como **reserva de API y uso**, no como fallo que invalide el proyecto o la corrección demostrada. No debe presentarse la llamada por defecto como recuperable en esa frontera.

**Recomendación concreta:** antes de conectar un consumidor que dependa de recuperación fiable, exigir por interfaz un `_FileCommit` nuevo y conservado por llamada, o proporcionar un wrapper obligatorio que lo cree y mantenga en el ámbito del consumidor. Añadir una prueba que compruebe que dicho consumidor no omite el intento y que `None` nunca se convierte en éxito. Mantener la opción por defecto para fixtures solo si se explicita su garantía reducida. El objeto es en memoria: recuperación tras SIGKILL, muerte del proceso o apagón requiere un registro externo persistente y una política de conciliación; no se afirma que ya exista.

## No regresión y límites

- Selección de `os.link`, vía `renameat2`, bandera `RENAME_NOREPLACE = 1` y ausencia de fallback inseguro no cambian en el diff. Los tests cubren preferencia de link, ausencia de símbolo, errno, colisiones, symlinks y dos procesos concurrentes. Si `os.link` existe pero falla, no se cambia a rename: limitación de disponibilidad, fallo cerrado.
- Las cuatro rutas sintéticas se comprobaron tanto con link en Linux como mediante la prueba de selección Android simulada que invoca `renameat2` de **glibc**. Las aserciones comprueban WAV IEEE FLOAT32, 44.100 Hz, dos canales y valores L/R asimétricos. Se verificaron selectivamente procedencia incompatible, sustitución, revocación antes y después de carga, geometría y staging alterado. Fórmulas, autorización, revocación y MATA no se modifican en el diff; no se repitió su auditoría general.
- La identidad y hash se basan en host y directorios privados sin modificaciones concurrentes no autorizadas. El sondeo y los tests no prueban todos los filesystems ni todas las intercalaciones. No hay garantía de durabilidad del nombre ante apagón sin sincronización de directorio y protocolo persistente apropiado.
- Android/Bionic/ARM64/Termux, el Poco y sus montajes, señales sin instrumentación en ese entorno, ejecución con audio real y MVSEP: **NOT_VERIFIED**. No se invocó `execute()` público ni se modificó implementación.

## Evidencia independiente y reportada

**Arena ejecutó:** Linux `6.1.158+ x86_64`, glibc 2.36, `/tmp` ext4; Python 3.11.2, cryptography 45.0.7, SoundFile 0.13.1, libsndfile 1.2.2 y NumPy 2.2.6. Árbol exportado con `git archive`. Resultados: **19/19** tests del adaptador, **6/6** de integración selectiva; además, dos casos instrumentados del retorno final con/sin intento, cinco estados de `confirmed_result` y un fallo del constructor de nota. Todos dieron los resultados descritos. Los ensayos de rename usaron glibc con detección Android simulada, no Bionic.

**CodeRabbit reporta**, en el documento de implementación, **26 pruebas focalizadas** (19 adaptador y 7 integración) en Ubuntu x86_64/Python 3.14/glibc 2.43. No se ha repetido la séptima prueba de integración ni se asume que las cifras reportadas constituyan validación Android. No se ejecutaron suites generales.

### Comandos de pruebas existentes

```sh
git archive 65690bf5ac2d82fa59410bb09015359eeb0adf02 | tar -x -C "$DIR"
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

### Reproducción independiente del retorno final con y sin intento

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import dis, sys
from pathlib import Path
from alice_sdv_sdi import route_integration as ri, publication
from alice_sdv_sdi.trusted_host import TrustedHost
import test_route_integration as tests
f = ri._run_synthetic_route
offsets = {i.offset for i in dis.get_instructions(f) if i.opname == 'RETURN_VALUE'}
for retained in (True, False):
    case = tests.RouteIntegrationTests()
    route, registry, target = case.fixture('rr-b')
    attempt = publication._FileCommit() if retained else None
    interruption = KeyboardInterrupt('boundary')
    def trace(frame, event, arg):
        if frame.f_code is f.__code__:
            if event == 'call': frame.f_trace_opcodes = True
            elif event == 'opcode' and frame.f_lasti in offsets: raise interruption
        return trace
    try:
        sys.settrace(trace)
        try:
            f(route, TrustedHost(registry), target, **({'attempt': attempt} if retained else {}))
        except KeyboardInterrupt as exc:
            sys.settrace(None)
            path = Path(target.destination)
            assert exc is interruption and path.exists() and not getattr(exc, '__notes__', [])
            print('retained:', retained, 'published:', path.exists(), 'notes before recovery:', getattr(exc, '__notes__', []))
            if retained:
                result = attempt.confirmed_result()
                assert result is not None and result.sha256 == tests.file_hash(path)
                assert attempt.reconcile(exc) == result and 'published;' in exc.__notes__[0]
                print('recovered:', result.attempt_id, result.sha256)
        else: raise AssertionError('not interrupted')
    finally:
        sys.settrace(None)
        case.doCleanups()
PY
```

### Reproducción de estados de confirmación y fallo al construir nota

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from alice_sdv_sdi.publication import _FileCommit, _add_note_best_effort
import hashlib, os
with TemporaryDirectory() as d:
    p = Path(d); src = p/'source'; src.write_bytes(b'correct')
    info = src.stat(); digest = hashlib.sha256(b'correct').hexdigest()
    for name in ('matching', 'missing', 'different_inode', 'changed_bytes', 'unreadable'):
        dst = p/name
        if name in ('matching', 'changed_bytes', 'unreadable'): os.link(src, dst)
        if name == 'different_inode': dst.write_bytes(b'correct')
        if name == 'changed_bytes': src.write_bytes(b'wrong!!')
        before = dst.read_bytes() if dst.exists() else None
        journal = _FileCommit(); result = SimpleNamespace(path=dst, attempt_id='case', sha256=digest)
        journal.started = (result, info)
        if name == 'unreadable':
            with patch('alice_sdv_sdi.publication.hashlib.file_digest', side_effect=OSError('denied')):
                got = journal.confirmed_result()
        else: got = journal.confirmed_result()
        print(name, 'confirmed:', got is result)
        assert (got is result) == (name == 'matching')
        assert (dst.read_bytes() if dst.exists() else None) == before
        if name == 'changed_bytes': src.write_bytes(b'correct')
error = OSError('original')
def fail_note(): raise RuntimeError('failed note construction')
_add_note_best_effort(error, fail_note)
assert str(error) == 'original'
PY
```
