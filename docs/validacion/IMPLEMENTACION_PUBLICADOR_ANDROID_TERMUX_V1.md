<!-- coderabbit-ai-generated:v1 -->

# Publicación sin reemplazo en Android/Termux V1

**Resultado: validación sintética en Linux. Android pendiente.** Base de [diseño](INFORME_PUBLICADOR_ANDROID_TERMUX_V1.md) e implementación inspeccionada: `874136e07c408e7de78bc1a5068bbc44f31c8bca`. La autorización del anfitrión y la revalidación antes del cálculo se mantienen. No se habilita ejecución pública ni audio real.

## Selección y garantías

- [Integración](../../alice_sdv_sdi/route_integration.py): staging privado bajo el directorio controlado por el anfitrión, mismo montaje. El WAV se sincroniza tras completar la simulación y antes del cierre para distinguir errores de sincronización. El [publicador](../../alice_sdv_sdi/publication.py) verifica el archivo cerrado y prepara el recibo antes de confirmar. El SHA-256 se lee por bloques. No se acumulan muestras en el adaptador.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8df22401db74fd3dc66fc2bf43e5a16c5031cc84d453dde5b8c3891bf9c155a1 -->

- [Adaptador](../../alice_sdv_sdi/_atomic_publish.py): si existe `os.link` invocable, lo usa sin seguir enlaces. Si falta, exige Android identificado por Python, su API o el destino de compilación. Carga `libc.so` con captura de errno, comprueba el símbolo y enteros C de 32 bits, y declara con ctypes la [firma Bionic, API 30](https://github.com/aosp-mirror/platform_bionic/blob/731631f300090436d7f5df80d50b6275c8c60a93/libc/include/stdio.h#L173-L202): `int renameat2(int, const char*, int, const char*, unsigned)`. Usa rutas absolutas sin NUL (los descriptores se ignoran) y el flag `RENAME_NOREPLACE = 1`. La firma proviene del encabezado: ctypes no puede deducir el prototipo desde el símbolo.
- El sondeo usa dos archivos desechables con marcadores distintos en el staging. Exige `EEXIST`, conservación de ambos inodes y contenidos en la colisión, y conservación del inode y contenido al mover a un nombre libre, sin dejar el origen. Es una comprobación puntual, no una prueba formal de atomicidad, concurrencia ni garantías en otros montajes. El anfitrión debe mantener privados los directorios y evitar cambios en staging.

## Fallos y conciliación

Ausencia de función o plataforma no reconocida: ENOSYS. Kernel sin llamada: ENOSYS devuelto por la función; flag o montaje incompatible: EINVAL/EOPNOTSUPP. EPERM/EACCES: permisos; EXDEV: montajes distintos; EEXIST: destino ocupado. Se conserva el error y se detiene el intento sin otra primitiva. Un fallo de fsync o de construcción del recibo impide confirmar.

Antes del commit se guarda en memoria el identificador del intento, la ruta, el inode y el SHA-256 esperado. Si una excepción llega tras iniciarlo, incluso al retorno de `_stage` o durante la limpieza, se reabre el destino solo para lectura. Solo se confirma si el archivo es el verificado y el SHA-256 coincide; si falta, difiere o no puede leerse, se deja sin confirmar. La nota incluye intento, ruta y hash esperado. La excepción se propaga y el resultado nunca se modifica durante la conciliación. Esto no cubre SIGKILL, cierres abruptos o pérdida de energía: requieren mecanismos persistentes externos. Los checks no protegen frente a escritores que violen el contrato de staging privado.

## Seguimiento de H1

En el commit auditado se reprodujo la ausencia de nota entre el retorno de `_stage` y la asignación al llamador, con el WAV completo en disco. La regresión compara el hash esperado, preserva la excepción original, comprueba la nota y verifica que el reintento no sustituye el archivo. También se reprodujo la aceptación de corrupción simulada de los marcadores en el mismo inode. Tras la corrección, pasaron 23 pruebas focalizadas (16 del adaptador y 7 de integración), incluidas la limpieza fallida, la verificación de ambas primitivas en Linux/glibc, el WAV de las cuatro rutas y la revocación. Android/Bionic sigue sin verificar. Los 37 resultados de la sección siguiente corresponden a la implementación inicial.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:fb66e299e9a34c0d8bdbaa546043c22fdadc04ea9d18575472833ea1f8132676 -->

## Reauditoría A y B

Para cubrir la frontera de retorno de `_run_synthetic_route`, el consumidor sintético debe crear un `_FileCommit` nuevo por llamada y retenerlo en su propio ámbito. El import y el contrato son internos:

```python
from alice_sdv_sdi.publication import _FileCommit
from alice_sdv_sdi.route_integration import _run_synthetic_route

attempt = _FileCommit()
try:
    result = _run_synthetic_route(route, host, target, attempt=attempt)
except BaseException as exc:
    recovered = attempt.reconcile(exc)
    # Metadatos de publicación confirmada, o None si no pudo confirmarse.
    # Registrar el estado por separado; propagar la excepción original.
    raise
```

La identidad, ruta y SHA-256 se registran en memoria antes del commit. `confirmed_result()` también permite consultar el estado sin depender de una nota. Solo devuelve metadatos si coinciden el inode y el hash; `None` no autoriza a declarar éxito. Si el consumidor omite el intento, conserva la conciliación interna pero no tiene acceso al intento en la frontera de retorno final. La conciliación no cambia el destino y un reintento con un nuevo intento no sobrescribe. Construir y adjuntar notas es de mejor esfuerzo; un fallo de anotación no sustituye la excepción. Esto requiere que el proceso siga vivo y que el consumidor conserve el objeto; no cubre SIGKILL, cierre abrupto ni pérdida de energía.

El sondeo usa `lexists` para comprobar que el nombre de origen quedó libre, incluido el caso de un enlace colgante. La regresión inyecta una primitiva simulada defectuosa; no atribuye ese comportamiento a `renameat2` real.

Se reprodujeron A, B y el defecto del sondeo en la base `7fb8ddb`. Pasaron 26 pruebas focalizadas (19 del adaptador y 7 de integración) en Ubuntu 26.04.1 x86_64, Python 3.14.4 y glibc 2.43, incluida la regresión H1 original. No se repitieron publicación en memoria, perfiles de memoria ni suites generales. Android/Bionic queda pendiente. Los resultados siguientes corresponden a la implementación inicial.

## Evidencia reproducible

<!-- /coderabbit-ai-generated:v1 -->

Ubuntu 26.04.1 x86_64, glibc 2.43, Python 3.14.4, SoundFile 0.13.1, libsndfile 1.2.2, NumPy 2.5.5 y cryptography 51.0.1. Desde la raíz:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests /tmp/alice-android/bin/python -m unittest -v test_atomic_publish $(sed -n 's/^    def \(test_[a-z_0-9]*\)(self):.*/test_route_integration.RouteIntegrationTests.\1/p' tests/test_route_integration.py | grep -vE 'test_public_execute|test_measure_rss') $(sed -n 's/^    def \(test_[a-z_0-9]*\)(self):.*/test_publication.PublicationTests.\1/p' tests/test_publication.py | grep -v test_public_executor)
```

**37 ejecutadas, 37 aprobadas, 0 fallos:** 13 del [adaptador](../../tests/test_atomic_publish.py), 12 de [integración](../../tests/test_route_integration.py) y 12 de [publicación en memoria](../../tests/test_publication.py). Se excluyeron los dos métodos que invocan el puerto público y el ensayo RSS opcional.

- Se probaron enlaces duros y la llamada nativa real de glibc simulando la selección Android sin enlace y sustituyendo la carga de Bionic. En cada carrera entre dos procesos, un ganador y un EEXIST; inode y SHA-256 del ganador intactos. El lector concurrente no observó WAV parciales. Se preservaron archivo, directorio y enlaces existentes, incluido el colgante, y el destino creado después de verificar.
- Las cuatro rutas produjeron los bytes L/R asimétricos esperados en WAV FLOAT de 44.100 Hz, dos canales y ocho frames por ambas vías. Se contrastó el hash final con el preparado. Se rechazaron staging alterado, recibo incompleto, falta de símbolo, flag ignorado y errores inyectados de soporte, montaje y permisos. Se comprobaron interrupciones antes y después de confirmar, fallos de escritura, sincronización, recibo y limpieza.
- Pico de asignaciones Python con tracemalloc en la ruta habitual: 2.710.792 y 2.709.160 bytes para 8.192 y 131.072 frames respectivamente. No mide RSS ni memoria nativa.

**Pendiente en el Poco X6 Pro:** comprobar detección de Termux, ctypes y símbolo Bionic, política del proceso, soporte del montaje privado, colisiones y carreras reales, integridad tras interrupciones y recorrido sintético completo. No se ejecutó nada en el dispositivo. La comprobación antigua que exige `os.link` por sí sola no valida la vía nativa.