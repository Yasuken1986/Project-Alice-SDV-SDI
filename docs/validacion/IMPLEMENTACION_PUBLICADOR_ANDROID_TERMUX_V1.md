<!-- coderabbit-ai-generated:v1 -->

# Publicación sin reemplazo en Android/Termux V1

**Resultado: validación sintética en Linux. Android pendiente.** Base de [diseño](INFORME_PUBLICADOR_ANDROID_TERMUX_V1.md) e implementación inspeccionada: `874136e07c408e7de78bc1a5068bbc44f31c8bca`. La autorización del anfitrión y la revalidación antes del cálculo se mantienen. No se habilita ejecución pública ni audio real.

## Selección y garantías

- [Integración](../../alice_sdv_sdi/route_integration.py): staging privado bajo el directorio controlado por el anfitrión, mismo montaje. El WAV se sincroniza tras completar la simulación y antes del cierre para distinguir errores de sincronización. El [publicador](../../alice_sdv_sdi/publication.py) verifica el archivo cerrado y prepara el recibo antes de confirmar. El SHA-256 se lee por bloques. No se acumulan muestras en el adaptador.
- [Adaptador](../../alice_sdv_sdi/_atomic_publish.py): si existe `os.link` invocable, lo usa sin seguir enlaces. Si falta, exige Android identificado por Python, su API o el destino de compilación. Carga `libc.so` con captura de errno, comprueba el símbolo y enteros C de 32 bits, y declara con ctypes la [firma Bionic, API 30](https://github.com/aosp-mirror/platform_bionic/blob/731631f300090436d7f5df80d50b6275c8c60a93/libc/include/stdio.h#L173-L202): `int renameat2(int, const char*, int, const char*, unsigned)`. Usa rutas absolutas sin NUL (los descriptores se ignoran) y el flag `RENAME_NOREPLACE = 1`. La firma proviene del encabezado: ctypes no puede deducir el prototipo desde el símbolo.
- Antes del movimiento real se exige que dos archivos desechables en el staging produzcan colisión sin sustitución y que mover a un nombre libre conserve el inode y retire el origen. El único punto de publicación es el enlace o movimiento final. El anfitrión debe mantener privados los directorios y evitar cambios del archivo verificado. No se garantiza durabilidad del nombre tras caída eléctrica.

## Fallos y conciliación

Ausencia de función o plataforma no reconocida: ENOSYS. Kernel sin llamada: ENOSYS devuelto por la función; flag o montaje incompatible: EINVAL/EOPNOTSUPP. EPERM/EACCES: permisos; EXDEV: montajes distintos; EEXIST: destino ocupado. Se conserva el error y se detiene el intento sin otra primitiva. Un fallo de fsync o de construcción del recibo impide confirmar.

Si se interrumpe la llamada, se compara el inode visible con el verificado. Si coincide o no se puede determinar, la excepción lleva una nota con ruta y SHA-256 para conciliación. Un fallo de limpieza tras confirmar conserva el destino. Verificar formato, frames y hash contra el intento antes de registrar el resultado; ante duda, detenerse. Limpiar únicamente residuos identificados como propios.

## Evidencia reproducible

Ubuntu 26.04.1 x86_64, glibc 2.43, Python 3.14.4, SoundFile 0.13.1, libsndfile 1.2.2, NumPy 2.5.5 y cryptography 51.0.1. Desde la raíz:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests /tmp/alice-android/bin/python -m unittest -v test_atomic_publish $(sed -n 's/^    def \(test_[a-z_0-9]*\)(self):.*/test_route_integration.RouteIntegrationTests.\1/p' tests/test_route_integration.py | grep -vE 'test_public_execute|test_measure_rss') $(sed -n 's/^    def \(test_[a-z_0-9]*\)(self):.*/test_publication.PublicationTests.\1/p' tests/test_publication.py | grep -v test_public_executor)
```

**37 ejecutadas, 37 aprobadas, 0 fallos:** 13 del [adaptador](../../tests/test_atomic_publish.py), 12 de [integración](../../tests/test_route_integration.py) y 12 de [publicación en memoria](../../tests/test_publication.py). Se excluyeron los dos métodos que invocan el puerto público y el ensayo RSS opcional.

- Se probaron enlaces duros y la llamada nativa real de glibc simulando la selección Android sin enlace y sustituyendo la carga de Bionic. En cada carrera entre dos procesos, un ganador y un EEXIST; inode y SHA-256 del ganador intactos. El lector concurrente no observó WAV parciales. Se preservaron archivo, directorio y enlaces existentes, incluido el colgante, y el destino creado después de verificar.
- Las cuatro rutas produjeron los bytes L/R asimétricos esperados en WAV FLOAT de 44.100 Hz, dos canales y ocho frames por ambas vías. Se contrastó el hash final con el preparado. Se rechazaron staging alterado, recibo incompleto, falta de símbolo, flag ignorado y errores inyectados de soporte, montaje y permisos. Se comprobaron interrupciones antes y después de confirmar, fallos de escritura, sincronización, recibo y limpieza.
- Pico de asignaciones Python con tracemalloc en la ruta habitual: 2.710.792 y 2.709.160 bytes para 8.192 y 131.072 frames respectivamente. No mide RSS ni memoria nativa.

**Pendiente en el Poco X6 Pro:** comprobar detección de Termux, ctypes y símbolo Bionic, política del proceso, soporte del montaje privado, colisiones y carreras reales, integridad tras interrupciones y recorrido sintético completo. No se ejecutó nada en el dispositivo. La comprobación antigua que exige `os.link` por sí sola no valida la vía nativa.