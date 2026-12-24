<!-- coderabbit-ai-generated:v1 -->

# Validación del laboratorio Huber en Termux ARM64

**Dispositivo de referencia:** Poco X6 Pro. **Estado:** procedimiento preparado; ejecución en el teléfono pendiente. Solo se usan vectores sintéticos en memoria.

Repositorio: `Yasuken1986/Project-Alice-SDV-SDI`, rama `coderabbit/motor-practical-v1`. Laboratorio fijado a [8cbb92500a0b6964477bea79e5a78df6c416ed36](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/8cbb92500a0b6964477bea79e5a78df6c416ed36/experiments/huber_lab). [Informe de referencia Linux](INFORME.md). Usar una copia existente del repositorio en el almacenamiento privado de Termux, con Git, Python 3.14 y NumPy disponibles. Si falta una dependencia, registrar la versión o el error; usar los paquetes compatibles del repositorio de Termux (`python`, `python-numpy`) antes de intentar compilar NumPy. No actualizar un entorno ya funcional solo para igualar las versiones de Linux.

## A. Entorno y revisión exacta

Desde la raíz del repositorio, en Bash de Termux:

```sh
base=8cbb92500a0b6964477bea79e5a78df6c416ed36
git rev-parse --show-toplevel
git rev-parse HEAD
git rev-parse --verify "$base^{commit}"
git status --short -- experiments/huber_lab/
git diff --exit-code "$base" -- experiments/huber_lab/solver.py experiments/huber_lab/bounds.py experiments/huber_lab/check.py experiments/huber_lab/bench.py experiments/huber_lab/INFORME.md
```

El último comando debe salir con código 0 y sin diff. Comprobar que Git no indique cambios en esos cinco archivos ni módulos locales inesperados que puedan interferir. Se puede usar el commit que añade esta guía si los cinco archivos son idénticos a la referencia. Si falta la referencia, obtenerla con `git fetch --no-tags origin coderabbit/motor-practical-v1` y repetir la comprobación. Si hay diferencias, detenerse y usar una copia de la revisión exacta sin descartar el trabajo local. Anotar el SHA ejecutado y el SHA de referencia.

Ejecutar y copiar la salida:

```sh
getprop ro.product.model
getprop ro.build.version.release
getprop ro.build.version.sdk
getprop ro.product.cpu.abi
uname -m
command -v python
uptime
python -B - <<'PY'
import struct, sys, time
import numpy as np
from fractions import Fraction
print("Python:", sys.version)
print("Ancho de puntero:", 8 * struct.calcsize("P"))
print("Aserciones:", __debug__)
print("NumPy:", np.__version__)
np.show_config()
clock = time.get_clock_info("perf_counter")
a, b = time.perf_counter_ns(), time.perf_counter_ns()
assert clock.monotonic and b >= a
print("Reloj y resolución en segundos:", clock.implementation, clock.resolution)
try:
    import resource
    print("RUSAGE_SELF.ru_maxrss (valor bruto):",
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
except (ImportError, AttributeError, OSError) as exc:
    print("resource no disponible para C:", repr(exc))
m = np.eye(2, dtype=np.float64)
print("Álgebra 2x2:", np.linalg.eigvalsh(m), np.linalg.cholesky(m).tolist(),
      np.linalg.solve(m, [1., 2.]))
print("Radial y percentil:", np.hypot(3., 4.), np.percentile([1., 2., 3.], 95))
print("Fracción binaria exacta:", Fraction(0.1))
PY
```

Esperar ABI `arm64-v8a`, `aarch64`, Python de 64 bits y aserciones activas (sin `-O` ni `PYTHONOPTIMIZE`). Si `uptime` no está disponible, registrar la carga observada manualmente. Anotar fecha, batería, si está cargando, ahorro de energía, actividad en segundo plano y estado térmico aproximado. Dejar el teléfono en reposo antes de medir y mantener condiciones similares entre filas. Anotar si Android suspende la app o cambia el estado térmico durante el ensayo.

### Qué comprueba la inspección de compatibilidad

| Componente | Comportamiento y límite |
|---|---|
| `resource` | [bench.py](bench.py) lo importa al iniciar y consulta `getrusage(RUSAGE_SELF)`. Android Bionic declara [getrusage](https://android.googlesource.com/platform/bionic/+/main/libc/include/sys/resource.h); eso no garantiza que el Python instalado incluya el [módulo opcional](https://docs.python.org/3.14/library/resource.html). La prueba local de A es decisiva. [check.py](check.py) no lo requiere. |
| Reloj | `perf_counter_ns()` es un [contador monotónico](https://docs.python.org/3.14/library/time.html#time.perf_counter_ns) de tiempo transcurrido. Devuelve nanosegundos enteros; eso no implica resolución de un nanosegundo. `bench.py` usa la diferencia en milisegundos. |
| NumPy | Termux publica recetas de [Python](https://github.com/termux/termux-packages/blob/master/packages/python/build.sh) y [NumPy](https://github.com/termux/termux-packages/blob/master/packages/python-numpy/build.sh). La importación y las llamadas de A verifican el binario instalado y sus rutinas de álgebra lineal. [solver.py](solver.py) también usa reducciones float64, mediana e hipot; B prueba el conjunto. BLAS, redondeos y tiempos pueden diferir respecto a x86_64. |
| `rss_kib` | Máximo RSS del proceso, en KiB según [la interfaz Linux](https://man7.org/linux/man-pages/man2/getrusage.2.html); incluye intérprete, NumPy, calentamiento y repeticiones. No es memoria incremental ni RSS al final. Si la lectura es nula o poco verosímil, conservar el bruto y marcar RSS como no comprobado. Como contraste opcional, observar `VmHWM` en `/proc/<pid>/status` mientras el proceso sigue vivo, si Android permite leerlo. |
| Cotas | [bounds.py](bounds.py) usa `Fraction`, enteros grandes y raíz entera para acotar los valores; la referencia usa además Decimal. El coste depende de la precisión y los intentos. C incluye fracciones para verificar rescates, pero **no** ejecuta la referencia Decimal de B. `OPENBLAS_NUM_THREADS=1` solicita un hilo a OpenBLAS cuando ese sea el backend; no limita la aritmética racional ni garantiza lo mismo con otro backend. |

Si falta `resource`, continuar con B y marcar C como bloqueada. Corrección mínima para una revisión posterior autorizada: aislar el import y la llamada en el benchmark, emitir RSS nulo con motivo explícito y conservar todos los campos de tiempo y resultados. Mantener esa revisión separada de la referencia; no emular RSS con cero ni editar el solver. Si falla el reloj o NumPy, guardar la traza y resolver el entorno antes de medir.

## B. Pruebas sintéticas

Desde la misma raíz y con las aserciones activas:

```sh
python -B experiments/huber_lab/check.py
printf 'Etapa B: salida=%s\n' "$?"
```

Guardar la salida completa y el código. Para dar por comprobada B en este dispositivo, exigir código 0 y revisar:

- Agotamiento esperado de 256 iteraciones en el vector publicado, seguido por un rescate finito. Residuo del rescate ≤ `64 * eps`, cota del gradiente dentro del límite, disminución certificada en ese vector y comparación con la referencia independiente. El indeterminado provocado a 12 dígitos forma parte de la prueba.
- `neighbors and control 21 certified rescues 20`, `geometry, rejection and budgets OK` y `binary regression 4099; partitions and reverse 4101`. Son 20 rescates entre 21 casos contiguos y de control, rechazos esperados y regresión binaria dentro del mismo entorno.
- Comparar los detalles con el informe Linux como referencia, sin esperar cifras impresas idénticas entre plataformas. Si cambia la clasificación de un fixture o falta un resultado, conservar la discrepancia y detenerse antes de C.

## C. Rendimiento inicial

Solo tras B satisfactoria y con `resource` utilizable. Son 16 procesos separados, un calentamiento y cinco repeticiones medidas por proceso. No pasar `--size` ni `--repeats` inicialmente: los valores de la revisión fijada son 16 y 5. Ejecutar en Bash, primero los controles de menor carga:

```sh
(
  set -e
  for k in 0 1 4 16; do
    for mode in original continue newton gradient; do
      printf 'Modo=%s K=%s\n' "$mode" "$k" >&2
      OPENBLAS_NUM_THREADS=1 python -B experiments/huber_lab/bench.py "$mode" "$k"
    done
  done
)
printf 'Etapa C: salida=%s\n' "$?"
```

Guardar las 16 líneas JSON completas. `frames=16`, `repeats=5` y `pending=K` son controles de configuración. Para K=0, esperar cero rescates y rechazos; para K>0, `original` debe registrar K rechazos previstos y cero rescates. En el informe Linux los tres modos experimentales rescataron los K casos repetidos. Un rechazo registrado en JSON con código de proceso 0 sigue siendo un rechazo del método; revisar `errors` y no confundirlo con el éxito del proceso. `unexpected fixture classification` y `unstable outcome` indican que el ensayo no es comparable sin investigar.

Comparar `work` (trabajo original por frame activo), `steps`, `evals`, `gradient`, `rescued` y `rejected` junto con `block_ms` (mediana, p95 y máximo), `ms_per_rescue` y `rss_kib`. Con cinco observaciones, el p95 es exploratorio. `ms_per_rescue` es la mediana del bloque completo dividida por los rescates, no el coste aislado de Newton ni una estimación por frame de una canción. Será nulo cuando no haya rescates. Comparar tiempos solo bajo condiciones parecidas y entre filas con igual K. No ampliar tamaños ni repeticiones hasta comprobar la estabilidad y el coste en el teléfono.

## Cómo entregar los resultados o informar un error

1. Entregar SHAs, salida de A y condiciones del dispositivo, salida y código de B y las filas completas de C con su código final. Si se guardan archivos, usar nombres nuevos fuera del checkout y conservar las salidas originales por intento.
2. Si hay fallo, bloqueo o suspensión, indicar etapa, comando, modo/K si aplica, última fila completa, código de salida, salida estándar y traza de error completas. Marcar las filas restantes como no ejecutadas. No corregir salidas ni rellenar datos ausentes.
3. Si se repite por una interrupción del sistema, registrar el nuevo intento por separado con sus condiciones; no combinar tiempos ni descartar la primera evidencia. Si se necesita cambiar un archivo existente, detenerse y pedir autorización.

La ejecución del propietario determinará el resultado en ARM64. Esta guía no valida canciones, no autoriza integrar Newton y no modifica el laboratorio, el motor ni sus resultados anteriores.