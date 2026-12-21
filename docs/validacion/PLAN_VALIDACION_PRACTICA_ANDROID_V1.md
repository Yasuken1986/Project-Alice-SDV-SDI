<!-- coderabbit-ai-generated:v1 -->

# Plan de validación práctica controlada en Android V1

## Objetivo y punto de parada

Preparar el primer ensayo de las cuatro rutas en el Poco X6 Pro (arm64, 12 GB RAM, 512 GB, Android 16 / HyperOS 3). Referencias del dispositivo declaradas por el usuario: Termux 0.119.0-beta.3, Python 3.14.6, NumPy 2.5.4 y SoundFile 0.14.0. Este plan no acredita esas versiones en el dispositivo ni autoriza acceder a audio real.

Código de referencia: [integración de cuatro rutas](../../alice_sdv_sdi/route_integration.py) en `c5143f552ff685a1daf825a15add85e4d1dd62f9`, con streaming `f126c665bf3689983eced7530ae03bfdb5b30a51` y descriptor `37c468e274cfe1b8e91767d6578ad04fd6091076`. Se contrastaron las auditorías de [memoria](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/79c9ee3292f6c21acb897dae77340fbb95bf89a9/docs/auditoria/INFORME_AUDITORIA_MEMORIA_RUTAS_f126c66.md), [descriptor](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/abd7708f152f9ce441836f3596adb2afb4e7d9c2/docs/auditoria/INFORME_AUDITORIA_DESCRIPTOR_READ_ONLY_37c468e.md) y [Karaoke C+D](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/8cfa62366c97f49dc072eac041fb4d81b8c1ffa0/docs/auditoria/INFORME_AUDITORIA_K_C_PLUS_D_c5143f5.md) (`PASS_LIMITED`). La evidencia actual es sintética y de Linux; Android y la calidad auditiva son pendientes.

**Bloqueo para audio real:** [el ejecutor](../../alice_sdv_sdi/numeric_executor.py) admite solo metadatos M1 sintéticos, genera un recibo sintético y `execute()` devuelve `ABSTENTION`. No hay un punto de entrada operativo en esta revisión. La fase real exige una implementación posterior revisada que conserve las autorizaciones y una aprobación explícita del usuario. No relabelar datos reales como sintéticos, usar claves de prueba ni invocar la integración privada con audio real.

## Componentes, entradas y resultados

Secuencia prevista: MATA M1 (lectura y geometría) → [vinculación del manifiesto](../../alice_sdv_sdi/m1_binding.py) → [adaptador de rutas](../../alice_sdv_sdi/route_adapter.py) → [host y evidencias](../../alice_sdv_sdi/trusted_host.py) / [coordinador](../../alice_sdv_sdi/branch_coordinator.py) → cálculo FLOAT64 por bloques → [publicador](../../alice_sdv_sdi/publication.py). Conservar comprobación del grafo, procedencia, autorización y revalidación inmediatamente antes del cálculo. Las dos alternativas requieren permiso explícito en la política.

| Ruta | Entradas además del Mix M | Resultado en la carpeta de validación |
|---|---|---|
| SDV `rr-b` | B de Reverb Removal | `SDV_rr-b.wav`: M − B |
| SDV `rr-a-minus-d` | A y D de la misma pasada Reverb Removal | `SDV_rr-a-minus-d.wav`: M − (A − D) |
| SDI `k-e` | E de Karaoke (`Vocals-Full`) | `SDI_k-e.wav`: M − E |
| SDI `k-c-plus-d` | C (`Vocals-Back`) y D (`Vocals-Lead`) de la misma pasada Karaoke | `SDI_k-c-plus-d.wav`: M − (C + D) |

No identificar stems solo por nombre. Vincular cada entrada al Mix, pasada, proveedor, modelo, checkpoint, versión, configuración y modo `add_opt2` registrados. Mantener E y C+D como estimaciones distintas. Entradas regulares con descriptor real `O_RDONLY`, referencia inmutable, tamaño entre 1 y 100.000.000 bytes y SHA-256 verificado. Dos canales L/R, 44.100 Hz y el mismo número de frames N para todos los operandos de la ruta. WAV PCM16/24/32 o IEEE Float32/64; para FLAC se admite PCM16/24 en la integración actual, no PCM32. Salidas WAV IEEE Float32 estéreo a 44.100 Hz; conversión únicamente al escribir, sin tratamiento adicional.

## Fases y criterios de avance

1. **Preparar sin audio.** Usar un checkout inmutable por SHA y un directorio de trabajo nuevo bajo `$HOME` privado de Termux. Para el ensayo futuro, mantener originales fuera de ese directorio; usar copias de trabajo verificadas, abiertas solo para lectura. Crear allí `Resultados_SDV-SDI/<id-de-validación>/`, con destinos absolutos inexistentes. No usar almacenamiento compartido, SAF ni tmpfs para publicación: los temporales se crean junto al destino y el publicador usa `os.link` sin reemplazo. Referencia: [entorno de ejecución de Termux](https://github.com/termux/termux-packages/wiki/Termux-execution-environment#file-system-layout).
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4f253201db00eb81530d707e9e36c8214d17964814dcb2f0e35798d5bbd0f192 -->

2. **Confirmar solo las dependencias y primitivas nuevas para esta ruta.** Registrar Python y arquitectura; comprobar importación de `fcntl`, lectura de `F_GETFL` sobre un archivo de texto desechable, y `fsync` y `os.link` con dos nombres en el directorio temporal exclusivo definido abajo. Verificar que un segundo enlace al mismo destino falla y lo deja intacto. No repetir pruebas generales de Termux. El host fija [`cryptography==51.0.1`](../../alice_sdv_sdi/requirements-host.txt): comprobar importación y Ed25519 en Termux, incluida CFFI. WAV no necesita SoundFile para el motor; FLAC sí necesita [`soundfile==0.13.1`](../../mata/requirements.txt) y una libsndfile compatible. Registrar la versión nativa que carga; la referencia Linux fue 1.2.2. SoundFile 0.14.0 declarado difiere de la versión fijada: usar la referencia en un entorno aislado si está disponible, o registrar la desviación y evaluarla por separado con FLAC sintético antes de aprobarla. NumPy es dependencia de SoundFile y del arnés que lo usa, no del cálculo del motor. No sustituir bibliotecas ni instalar herramientas de compilación preventivamente: PyPI no lista ruedas Android para las versiones consultadas ([cryptography](https://pypi.org/project/cryptography/51.0.1/#files), [SoundFile fijado](https://pypi.org/project/soundfile/0.13.1/#files), [SoundFile declarado](https://pypi.org/project/soundfile/0.14.0/#files)); disponibilidad nativa y empaquetado Termux quedan por verificar. Ante fallo, guardar la versión y el error exacto, y detener la fase.

   Crear un directorio exclusivo bajo el `$HOME` privado de Termux y fijar `TMPDIR` **antes de iniciar Python**. El siguiente precontrol crea sus archivos y comprueba `os.link` dentro del mismo árbol privado que usarán los fixtures y su publicación. Se debe detener si falla:

   ```sh
   umask 077
   ALICE_TMPDIR="$(mktemp -d "$HOME/alice-sdv-sdi-synthetic.XXXXXXXX")" &&
   export TMPDIR="$ALICE_TMPDIR" &&
   PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
   import fcntl
   import os
   from pathlib import Path
   import tempfile

   root = Path(os.environ["TMPDIR"]).resolve(strict=True)
   if Path(tempfile.gettempdir()).resolve(strict=True) != root:
       raise RuntimeError("Python no utiliza TMPDIR")
   with tempfile.TemporaryDirectory(dir=root) as folder:
       source = Path(folder) / "origen"
       target = Path(folder) / "destino"
       with source.open("xb") as stream:
           stream.write(b"precontrol")
           stream.flush()
           os.fsync(stream.fileno())
       with source.open("rb") as stream:
           flags = fcntl.fcntl(stream.fileno(), fcntl.F_GETFL)
           if flags & os.O_ACCMODE != os.O_RDONLY:
               raise RuntimeError("descriptor incompatible")
       os.link(source, target)
       try:
           os.link(source, target)
       except FileExistsError:
           pass
       else:
           raise RuntimeError("os.link reemplazó un destino existente")
       if target.read_bytes() != b"precontrol":
           raise RuntimeError("destino alterado")
   print(f"Precontrol correcto en {root}")
   PY
   ```

   Conservar `ALICE_TMPDIR` en la misma sesión para el comando siguiente. Los directorios temporales de la prueba se crearán como subdirectorios de `TMPDIR`; el destino y el staging estarán dentro de cada uno. Al terminar y revisar el ensayo, se podrá retirar únicamente este directorio exclusivo cuando esté vacío.

3. **Ensayar en Android solo con fixtures generados**, en una etapa posterior. Tras completar con éxito el precontrol, desde la raíz del checkout y en la misma sesión, ejecutar el comando completo:

   ```sh
   TMPDIR="$ALICE_TMPDIR" PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
   import os
   from pathlib import Path
   import tempfile
   import unittest

   root = Path(os.environ["TMPDIR"]).resolve(strict=True)
   if Path(tempfile.gettempdir()).resolve(strict=True) != root:
       raise SystemExit("Python no utiliza TMPDIR; se detiene el ensayo")
   unittest.main(module=None, argv=[
       "unittest", "-v",
       "test_route_integration.RouteIntegrationTests.test_four_routes_publish_exact_asymmetric_float32",
   ])
   PY
   ```

   La prueba comprueba publicación sintética: las cuatro salidas con señales L/R distintas, formato, muestras, SHA-256 y ausencia de sobrescritura. No habilita audio real ni `execute()` público. Si el Mix previsto será FLAC, añadir solo `test_route_integration.RouteIntegrationTests.test_direct_flac_and_wav_depths_keep_precision_until_export` a la lista `argv` anterior, con el mismo `TMPDIR`. Guardar salida y versiones. **Terminar aquí y pedir autorización antes de abrir material real.** Las mediciones sintéticas no acreditan las pasadas del usuario.

<!-- /coderabbit-ai-generated:v1 -->

4. **Ensayo real futuro, solo tras autorización e implementación operativa aprobada.** Confirmar manifiesto y evidencias reales vinculadas a la operación exacta y su vigencia. Usar una canción autorizada y ejecutar de forma secuencial: primero `rr-b`, luego `k-e` y, con sus políticas explícitas, `rr-a-minus-d` y `k-c-plus-d`. Validar y registrar cada archivo antes de avanzar. Comparar por separado ambos canales contra la fórmula de referencia en ventanas inicial, central y final, en FLOAT64 con conversión final a Float32. La cabecera por sí sola no demuestra orden L/R. La escucha del usuario, si la autoriza, es complementaria y no sustituye estas verificaciones.

## Recursos, aceptación y evidencia

- **Espacio imprescindible:** con las copias de trabajo ya presentes, reservar como mínimo la suma de tamaños de los operandos únicos de la siguiente ruta para sus snapshots, más `58 + 8 × N` bytes para su WAV con la cabecera actual, más margen para metadatos y variación de espacio libre. Contar las salidas ya conservadas y las copias aún por hacer al planificar las cuatro rutas. No confundir tamaño FLAC con espacio de salida ni tamaño de almacenamiento nominal con espacio libre. Medir espacio libre antes de cada ruta (por ejemplo, `df -k` sobre el destino privado). Un solo proceso de cálculo a la vez.
- **Memoria:** conservar bloques de hasta 4.096 frames y segmentos de hash de hasta 256 KiB; no acumular muestras ni copiar la salida entera en RAM. Los picos RSS observados en Linux no son un presupuesto para Android. Mantener Termux en primer plano durante el ensayo; registrar interrupciones. Opcional: pico RSS por proceso y tiempo por ruta, anotando método y unidades; no confundir RSS con caché del sistema.
- **Aceptar una ruta** solo con autorización válida, lectura y cierre completos, SHA-256 independiente de entrada y salida coincidentes con sus registros, WAV reabierto con subtipo IEEE Float32, L/R, 44.100 Hz, N frames y duración N/44.100 segundos, y destino publicado sin sustituir ningún archivo. En la fase real, exigir también la comprobación de ventanas por canal. Preservar los hashes de los originales antes y después; para el ensayo sintético, preservar los de los fixtures. No presentar la campaña como completa si falta alguna de las cuatro rutas.
- **Abortar** ante discrepancia de hashes, geometría, procedencia o canales, abstención o revocación, falta de espacio, colisión, error de cómputo, verificación o publicación, o interrupción. No reparar datos ni saltarse controles. Tras un fallo, conservar los resultados válidos anteriores y el diagnóstico; retirar solo temporales propios de la ejecución detenida tras revisar su estado. Tras una caída, un archivo sin evidencia verificable queda en cuarentena para revisión; la durabilidad del nombre tras pérdida de energía no está demostrada.
- **Evidencia mínima:** SHA del código, entorno efectivo, identificador de ensayo y ruta; política y referencia de autorización (sin claves); identificadores de fuentes, pasada, configuración, tamaño, geometría y hashes; metadatos y hashes de salida, comprobaciones por canal, espacio disponible y estados de cierre/publicación. Registrar fallo exacto, fase alcanzada y qué quedó pendiente. Guardar el informe aparte de los WAV. Opcional: notas auditivas si el usuario las autoriza.

Antes del ensayo real siguen pendientes la vía operativa, la disponibilidad nativa en arm64/Termux, el comportamiento del directorio privado concreto y la validación con material del usuario. El plan no autoriza implementarlos ni ejecutarlos.
