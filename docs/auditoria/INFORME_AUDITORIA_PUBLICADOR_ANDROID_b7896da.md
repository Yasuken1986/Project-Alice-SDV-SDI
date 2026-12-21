# Auditoría independiente — publicador Android/Termux V1

**Dictamen: REQUIRES CORRECTION.** Se reprodujo una ventana posterior a la publicación en la que una interrupción deja el destino publicado pero no adjunta la nota de conciliación anunciada. No se reprodujo sobrescritura de destino preexistente en Linux ni se identificó vulnerabilidad de integridad dentro del modelo documentado de directorios privados y staging inmutable. Android/Bionic sigue **NO VERIFICADO**, y la debilidad del sondeo descrita abajo no prueba que un filesystem real sobrescriba archivos.

## Objeto y alcance

- Repositorio `Yasuken1986/Project-Alice-SDV-SDI`; rama de implementación indicada `coderabbit/motor-orchestrator-v1`.
- Commit examinado [`b7896daac609f887208ac88a33b09d3f3835f8cd`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/b7896daac609f887208ac88a33b09d3f3835f8cd); padre `874136e07c408e7de78bc1a5068bbc44f31c8bca`; [diff exacto](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/874136e07c408e7de78bc1a5068bbc44f31c8bca...b7896daac609f887208ac88a33b09d3f3835f8cd).
- Se inspeccionaron adaptador, integración, publicador, pruebas y documentación afectada, y se ejecutaron únicamente verificaciones sintéticas en Linux. No se modificó implementación, no se invocó `execute()` público ni MVSEP, no se usó audio real ni se ejecutó nada en el Poco X6 Pro.
- El diff tiene siete archivos: [`_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/_atomic_publish.py), [`publication.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/publication.py), [`route_integration.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/route_integration.py), [`test_atomic_publish.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/tests/test_atomic_publish.py), [`PUBLICATION.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/PUBLICATION.md), [`ROUTE_INTEGRATION.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/ROUTE_INTEGRATION.md), [`IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md).

## Hallazgo confirmado H1 — interrupción tras publicación sin nota de conciliación

**Ubicación:** [`route_integration.py:118–126,129–150`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/route_integration.py#L118-L150) y [`publication.py:301–326`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/b7896daac609f887208ac88a33b09d3f3835f8cd/alice_sdv_sdi/publication.py#L301-L326).

**Causa:** el manejador de `_publish_file` solo observa excepciones durante `_atomic_publish.commit`. El manejador exterior adjunta la nota de publicación solo si `result` ya recibió el valor de retorno de `_stage`. Entre el retorno de `_publish_file` y la asignación de `result` existe una ventana en que el archivo ya es visible pero ambos manejadores carecen de información usada para añadir la nota.

**Reproducción:** en Linux/ext4 se inyectó `KeyboardInterrupt` mediante la traza de Python justo antes del opcode `RETURN_VALUE` de `_stage`, después de retornar correctamente el publicador. Resultado: destino existente, hash `95e5b406e9d6a93964e2796b85490299d7caafdd7ff544b14302bc2b097b10c2`, excepción sin `__notes__`. El archivo publicado era completo en este caso. Esto es distinto de `test_interrupt_at_commit_boundary`, que interrumpe *dentro* de `commit`, donde el manejador sí puede añadir la nota. La inyección reproduce el punto lógico de una excepción asíncrona, no un corte de corriente físico.

**Impacto:** el llamador puede recibir una interrupción sin indicación de que el destino ya existe ni hash para conciliar. No se ha demostrado sustitución, pérdida de datos ni WAV parcial: el reintento sin reemplazo encuentra el nombre ocupado. Aun así, la notificación/conciliación posterior al punto atómico es incompleta y no debe interpretarse silencio como ausencia de publicación.

**Corrección necesaria:** asegurar una vía de conciliación conservadora para toda excepción que pueda ocurrir tras iniciar el commit, incluidas las ventanas entre retornos y asignaciones: por ejemplo, registrar antes del commit identidad de intento, destino y hash esperado y, ante excepción/resultado incierto, cotejar sin borrar ni sobrescribir. Añadir regresión en la ventana reproducida y otra para limpieza. La estrategia debe aclarar que terminación abrupta del proceso o apagón exige registro externo persistente; una nota de excepción no puede cubrir SIGKILL ni pérdida de energía.

## Sondeo y demás garantías

| Punto | Evaluación |
|---|---|
| Selección | `_atomic_publish.py:63–72` prefiere `os.link` siempre que sea invocable. Solo si no existe y se detecta Android intenta la vía nativa. Un `EPERM`, `EOPNOTSUPP` u otro error de `link` **no** causa fallback, incluso si `renameat2` funcionaría; es una limitación deliberada y fail-closed, no una vulnerabilidad demostrada. Puede impedir disponibilidad en montajes Android donde `os.link` exista pero no funcione. |
| ABI y detección | `_native_rename` carga `libc.so` con `use_errno=True`; declara retorno `c_int` y argumentos `(c_int, c_char_p, c_int, c_char_p, c_uint)`, consistentes con la firma indicada en la documentación; usa flag 1, descriptores ignorados para rutas absolutas, rechaza NUL y rutas relativas. Comprueba tamaños de enteros, ausencia de símbolo y errno; errno cero en fallo se convierte en EIO. `_android()` consulta `sys.platform`, `sys.getandroidapilevel` o `HOST_GNU_TYPE`. La ejecución aquí usó **glibc** y detección Android simulada, no carga real de Bionic, API o Termux. La correspondencia de ABI y disponibilidad en el dispositivo no queda demostrada por ctypes ni por este ensayo. |
| Sondeo de no reemplazo | `_probe` crea origen y destino desechables en el directorio temporal del origen: exige `EEXIST` y mismo inode del ocupado, y comprueba que un movimiento a destino libre conserva inode y elimina el origen. Es evidencia puntual de semántica en ese directorio y momento, no prueba formal de atomicidad bajo concurrencia ni de la política del directorio de destino o de otros montajes. El montaje y namespace deben permanecer estables y estar controlados. |
| Hueco concreto del sondeo | Los dos archivos de sondeo están vacíos y, tras `EEXIST`, se comprueba inode, no contenido. Una primitiva **simulada** que corrompe el destino en el mismo inode y después devuelve `EEXIST` pasa el sondeo; reproducción abajo. Por ello el sondeo no demuestra por sí solo que los bytes de un destino ocupado sean inalterables. No se observó ni se presupone ese comportamiento en `renameat2` real. Para fortalecer la comprobación, usar marcadores distintos y verificar bytes/estado de ambos archivos en la colisión, además de ensayos de concurrencia en el montaje real. |
| Destino ocupado | Los 13 tests del adaptador verifican archivo, directorio, symlink válido y colgante, además de colisión creada inmediatamente antes de commit. Los casos pasan en link y renameat2 real de glibc con selección simulada. No se ha probado en Bionic ni todos los filesystems. La invariancia depende de que la primitiva y montaje cumplan sus garantías. |
| Hash, inode y carrera | `publication.py:285–302` reabre y verifica WAV/hash, cierra, compara `(st_dev, st_ino)` con `lstat` y luego publica por nombre. Esa comprobación no fija el inode ni protege sus bytes entre hash, `lstat` y operación. En una inyección sintética que **viola expresamente** el contrato de staging privado, modificar el mismo inode después del chequeo produjo retorno exitoso con hash declarado distinto del publicado. Sustituir el nombre en esa ventana es otro riesgo condicionado. Bajo el contrato documentado de host confiable sin mutaciones del temporal, no se ha demostrado un defecto explotable; no presentar el chequeo de inode como protección contra escritores concurrentes. Las garantías no se extienden a directorios compartidos o actores con permiso de alterar staging. |
| Cierre y publicación | Staging se completa, hace flush en `finish`, fsync y cierre antes de reabrirlo y comprobar geometría/SHA-256; se prepara el recibo antes de `commit`. Link añade nombre y deja temporal hasta limpieza; rename mueve el mismo inode si se mantiene el contrato. No hay fsync de directorio ni garantía de durabilidad del nombre tras apagón. El cierre, hash e identidad son suficientes solo junto con las hipótesis de aislamiento anteriores. |
| Interrupción y limpieza | Antes/dentro del commit y después de limpieza inyectada las pruebas cubiertas se comportan como documentan; H1 demuestra una ventana adicional sin nota. Tras fallo de limpieza el destino no se borra. Una terminación abrupta puede dejar temporales y el estado debe reconciliarse externamente. |
| Concurrencia | El test usa dos procesos `spawn` con barrera por primitiva y fuente completa distinta: un ganador y un `EEXIST`, compara inode/hash y sondea el destino mientras ambos viven. Es una muestra con un lector de sondeo, no prueba exhaustiva de todas las intercalaciones, lectores ni montajes. Linux solo. |
| Rutas y controles previos | La prueba de cuatro rutas pasa tanto con link real como con selección nativa simulada y `renameat2` glibc real; compara WAV L/R, hash y no reemplazo. Los módulos de fórmulas, autorización, revocación y MATA no cambian en el diff; la ruta conserva llamadas de autorización y revalidación y se probaron revocación, geometría y staging alterado de forma selectiva. No se reauditaron integralmente esos subsistemas. |

## Pruebas independientes

Entorno: Linux `6.1.158+ x86_64`, glibc `2.36`, `/tmp` ext4, Python 3.11.2, cryptography 45.0.7, SoundFile 0.13.1, libsndfile 1.2.2, NumPy 2.2.6. `test_atomic_publish.native()` sustituye `os.link` y la detección de plataforma y carga `ctypes.CDLL(None)` de glibc; **no** es una prueba de Bionic. Código exportado con `git archive`, sin alterar el árbol.

```sh
git archive b7896daac609f887208ac88a33b09d3f3835f8cd | tar -x -C "$DIR"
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

**Resultado:** 13/13 adaptador y 6/6 integración aprobados. El sondeo de memoria de otras suites, RSS y suite general no se ejecutaron.

### Reproducción H1

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import dis, sys
from pathlib import Path
from alice_sdv_sdi import route_integration as ri
from alice_sdv_sdi.trusted_host import TrustedHost
import test_route_integration as tests
case = tests.RouteIntegrationTests()
route, registry, target = case.fixture('rr-b')
return_offsets = {i.offset for i in dis.get_instructions(ri._stage) if i.opname == 'RETURN_VALUE'}
def trace(frame, event, arg):
    if frame.f_code is ri._stage.__code__:
        if event == 'call': frame.f_trace_opcodes = True
        elif event == 'opcode' and frame.f_lasti in return_offsets:
            raise KeyboardInterrupt('interruption at _stage RETURN_VALUE')
    return trace
try:
    sys.settrace(trace)
    try: ri._run_synthetic_route(route, TrustedHost(registry), target)
    except KeyboardInterrupt as exc:
        sys.settrace(None)
        path = Path(target.destination)
        print('exists:', path.exists(), 'notes:', getattr(exc, '__notes__', None),
              'sha256:', tests.file_hash(path))
        assert path.exists() and not getattr(exc, '__notes__', None)
    else: raise AssertionError('not interrupted')
finally:
    sys.settrace(None)
    case.doCleanups()
PY
```

### Reproducción del límite del sondeo

```sh
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import errno, os, tempfile
from alice_sdv_sdi._atomic_publish import _probe
observed = []
def broken_move(source, target):
    if target.exists():
        inode = target.stat().st_ino
        target.write_bytes(b'corrupted-in-place')
        observed.append((inode, target.stat().st_ino, target.read_bytes()))
        raise FileExistsError(errno.EEXIST, 'injected corrupt collision')
    os.rename(source, target)
with tempfile.TemporaryDirectory() as d:
    _probe(broken_move, d)
assert observed[0][0] == observed[0][1] and observed[0][2] == b'corrupted-in-place'
print('probe passed despite collision corruption:', observed)
PY
```

La alteración del staging descrita en la tabla se inyectó con un wrapper de `commit` que abrió el origen `r+b`, cambió un byte tras `lstat` y delegó en el commit real: hash esperado `95e5b406…` frente a hash final `4cbb0bdb…`. Es un ensayo adversarial **fuera del contrato**, no una prueba de que un actor no autorizado pueda acceder al directorio.

## Pendiente y siguiente paso

Corregir H1 y añadir regresión antes de aprobar las garantías de conciliación; fortalecer el sondeo si se pretende afirmar preservación de contenido. Android/Bionic, detección real de Termux, símbolo/ABI efectivo, primitivas y semántica del montaje privado, concurrencia y recuperación en el dispositivo permanecen sin verificar. Cualquier futura validación en el Poco o con audio real requiere decisión y autorización separadas del usuario.
