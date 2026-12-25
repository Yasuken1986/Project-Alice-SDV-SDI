<!-- coderabbit-ai-generated:v1 -->

# Manual operativo de Prueba B — MOTOR_MVSEP-SGM

**Nombre previsto:** MOTOR_MVSEP-SGM. Es una denominación documental; la CLI, los módulos y directorios conservan sus nombres actuales. **Código inspeccionado:** rama `coderabbit/motor-practical-v1`, commit `663cae5602b878201a1340352292ff40ec566017`. Este manual describe la ruta local de consenso; no acredita compatibilidad acústica ni sustituye la escucha. Revisar el código si se usa una versión posterior.

## Índice

1. [Arquitectura](#1-arquitectura-y-métodos)
2. [Entorno](#2-entorno-y-almacenamiento)
3. [Entradas y JSON](#3-entradas-y-configuración)
4. [Uso paso a paso](#4-uso-paso-a-paso)
5. [Salidas y reanudación](#5-salidas-informes-y-reanudación)
6. [Migración](#6-migración-de-entregas-antiguas)
7. [Huber](#7-huber-y-recuperación)
8. [Integridad y escucha](#8-integridad-y-evaluación)
9. [Incidencias](#9-solución-de-problemas)
10. [Pruebas](#10-pruebas-técnicas)
11. [Protocolo para asistentes](#11-protocolo-para-asistentes)
12. [Trazabilidad](#12-trazabilidad)

## 1. Arquitectura y métodos

Prueba B combina cinco estimaciones de un componente y resta el consenso del Mix, por índice de frame y por canal. No genera por sí misma los stems de MVSEP. Los dos objetivos son independientes:

| Ruta CLI | Cinco aportes | Cálculo | Objetivo al escuchar |
|---|---|---|---|
| `sdv-consensus` | `rr_b`, instrumental de Reverb Removal (`mt_9`), más cuatro instrumentales completos | `SDV = Mix − I_consenso` | Voz natural, timbre, respiraciones y reverberación; baja contaminación instrumental. |
| `sdi-consensus` | `k_e`, voz completa de Karaoke (`mt_8`), más cuatro vocales completos | `SDI = Mix − V_consenso` | Reducir voz y reverberación vocal residual, conservando cuerpo, ataques y espacio instrumental. |

Core-4 es exactamente `mt_171` (BS Roformer 124 bands), `mt_4` (MelBand Roformer), `mt_163` (BS PolarFormer 124 bands) y `mt_189` (Sub Roformer). Cada uno aporta el stem del componente a **restar** en la rama correspondiente; no se usan como entradas las salidas finales SDV/SDI. El usuario verifica modelos, checkpoints y significado de cada stem: la CLI solo comprueba las etiquetas declaradas, no deduce el contenido acústico ni acredita el proveedor.

| Método | Cálculo | Pesos |
|---|---|---|
| `weighted_mean` | Suma lineal de la base y las cuatro guías; luego resta al Mix. | Por rama, enteros positivos con denominador común y suma exacta. La referencia del ejemplo es 4/8 para la base y 1/8 para cada guía: 50 % y 12,5 %. Es configurable, no universal. |
| `median` | Tercera de cinco muestras con signo, por frame y canal. | Ignora los pesos. Los cinco valores participan en la ordenación; el valor central puede proceder de distintas guías en L y R. Puede afectar transitorios e imagen. |
| `huber` | Centro robusto radial de cinco pares estéreo por frame; comparte la influencia de cada guía entre L y R. | Ignora los pesos de la media. No hace downmix; L/R se calculan conjuntamente mediante distancias. |

No hay Wiener/MMSE ni selección automática de ganadores. La ruta local usa `EXPERIMENTAL_LOCAL`; no consulta S06 ni TrustedHost. Sus comprobaciones y hashes no acreditan alineación o calidad perceptual.

## 2. Entorno y almacenamiento

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:075dd962b391a935a4f00a0535d89dfda020564d457f98a310f4e810bf773fed -->

- Entorno previsto: Android ARM64 con Termux y Python 3. La ruta inspeccionada usa `hashlib.file_digest`, disponible desde Python 3.11; no se ha probado toda la CLI con cada versión a partir de esa. El propietario comunicó pruebas sintéticas del laboratorio Huber en Poco X6 Pro, Android 16, Python 3.14.6 y NumPy 2.5.4; no son una garantía para otro teléfono ni para canciones reales. Ninguno de esos números de modelo o versión del ensayo es un requisito general demostrado.

<!-- /coderabbit-ai-generated:v1 -->
- La campaña y `median`/`huber` requieren NumPy. El Mix FLAC requiere SoundFile y libsndfile. Para `weighted_mean` con entradas WAV, el código no requiere esos paquetes. [Requisitos de referencia](../../mata/requirements.txt): `soundfile==0.13.1` y `numpy==2.5.5`; son referencias del repositorio, no una promesa de instalación compatible con todo Termux. La disponibilidad e instalación en el dispositivo concreto no se verificaron aquí. No instalar ni cambiar paquetes sin consultar su disponibilidad y la autorización del usuario.
- La carpeta de la canción debe estar accesible para Termux. Si Android deniega acceso al almacenamiento compartido, comprobar los permisos de Termux; consultar la documentación vigente de Termux antes de cambiar permisos. No crear ni borrar resultados como diagnóstico.
- El motor calcula por bloques de 4096 frames, pero copia temporalmente las **seis entradas de cada rama** (Mix y cinco aportes), además de escribir un WAV temporal y su destino. Planificar espacio libre en el almacenamiento temporal privado y en el destino para las copias y resultados que se deseen conservar. No se ha medido un máximo de RAM o espacio en este teléfono. El `--output` opcional de consenso debe ser un directorio privado ya existente, propiedad del usuario de Termux, sin permisos para grupo/otros y fuera de `Prueba_B`; no cambia la ubicación final.
- El límite de esta CLI es **100.000.000 bytes por cada entrada**, aunque el lector MATA por sí solo tenga otro alcance. Un archivo mayor se rechaza: no confundir esta restricción implementada con una medida de calidad.

En cada bloque de comandos, sustituir las rutas de ejemplo por las reales. Los comandos que operan sobre audio requieren autorización explícita del propietario; `prepare` y `check` también leen metadatos y calculan hashes de archivos reales. A continuación, ejecutarlos desde la raíz de una copia del repositorio que contenga el commit de referencia o una versión compatible:

```sh
cd "/ruta/real/Project-Alice-SDV-SDI"
```

```sh
python -B -c 'import sys,platform; print(sys.version); print(platform.machine())'
```

```sh
python -B -c 'import numpy,soundfile; print("numpy",numpy.__version__,"soundfile",soundfile.__version__,"libsndfile",soundfile.__libsndfile_version__)'
```

La última comprobación falla si falta cualquiera de los dos paquetes; no implica que ambos sean necesarios para una ejecución limitada a WAV con `weighted_mean`. La ubicación del repositorio no está fijada por el código. No usar como directorio de trabajo una carpeta de resultados del usuario.

## 3. Entradas y configuración

### 3.1 Preparación antes de ejecutar

El propietario obtiene los stems de MVSEP, conserva Mix y fuentes originales y asigna cada archivo según su contenido real. Ni el motor ni este manual pueden confirmar el nombre de descarga concreto de cada servicio o checkpoint. Preparar:

1. Un **Mix original** WAV o FLAC estéreo a 44.100 Hz.
2. Para SDV: un WAV instrumental `rr_b` de Reverb Removal y cuatro WAV de instrumento completo, uno por ID Core-4.
3. Para SDI: un WAV de voz completa `k_e` de Karaoke y cuatro WAV de voz completa, uno por ID Core-4.
4. Para campaña, las once entradas: Mix, dos bases y ocho guías. Para `run` individual basta la rama seleccionada y el Mix.

Todos los archivos necesarios de una rama deben estar dentro del mismo `CodeRabbit_Audios` que contiene al Mix, en carpetas o subcarpetas elegidas por el usuario. Deben ser archivos distintos, no vacíos, 44.100 Hz, dos canales e igual número de frames que el Mix; la CLI admite WAV PCM 16/24/32 o IEEE float32/float64 y Mix FLAC PCM 16/24 con el decodificador correspondiente. WAVE extensible exige máscara de canales `0x3`. Estos son formatos admitidos por la CLI de consenso, no todos los que puede leer MATA. La validación de muestras finitas y del final de lectura se completa durante `run`/`campaign`. No se remuestrea ni corrige automáticamente nada.

**Responsabilidad del operador:** obtener y reconocer los stems, usar el mismo Mix y referencias temporales, verificar correspondencia temporal, fase, canal físico y semántica. Igual longitud o hashes no prueban alineación ni identidad acústica. La CLI exige canales numéricos L/R, pero no puede asegurar por sí sola cómo se creó el estéreo. No se recomienda duplicar mono para simularlo.

### 3.2 Crear el JSON de trabajo

Ejemplo de organización, con nombres de entrada ilustrativos que deben sustituirse por los reales:

```text
Título de la canción/
└── CodeRabbit_Audios/
    ├── Título de la canción.json
    ├── Mix.flac
    ├── RR-B.wav, Karaoke-E.wav
    ├── mt_171-I.wav, mt_4-I.wav, mt_163-I.wav, mt_189-I.wav
    └── mt_171-V.wav, mt_4-V.wav, mt_163-V.wav, mt_189-V.wav
```

La carpeta que contiene `CodeRabbit_Audios` determina el título exacto de salida, no el nombre del Mix. Copiar el ejemplo solo si aún no existe un JSON propio; no sobrescribir una configuración existente:

```sh
cp -i docs/validacion/prueba-b-local.example.json "/ruta/Título de la canción/CodeRabbit_Audios/Título de la canción.json"
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a6b9d216da1c17c6409ebee4218a3630361873e676c87ccc52eaa7366a0d873e -->

Editar esa copia con las rutas reales mediante el editor disponible en el teléfono. El archivo debe ser JSON válido, como máximo 65.536 bytes, sin claves duplicadas. Este ejemplo completo usa nombres ilustrativos; cambiar cada ruta por la del archivo correcto:

```json
{
  "mix": "Mix.flac",
  "rr_b": "RR-B.wav",
  "k_e": "Karaoke-E.wav",
  "consensus": {
    "SDV": {
      "base_numerator": 4,
      "denominator": 8,
      "guides": {
        "mt_171": {"path": "mt_171-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_4": {"path": "mt_4-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_163": {"path": "mt_163-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_189": {"path": "mt_189-I.wav", "role": "instrumental-full", "numerator": 1}
      }
    },
    "SDI": {
      "base_numerator": 4,
      "denominator": 8,
      "guides": {
        "mt_171": {"path": "mt_171-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_4": {"path": "mt_4-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_163": {"path": "mt_163-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_189": {"path": "mt_189-V.wav", "role": "vocals-full", "numerator": 1}
      }
    }
  }
}
```

El [ejemplo del repositorio](prueba-b-local.example.json) usa la misma estructura:

<!-- /coderabbit-ai-generated:v1 -->

- `mix`, `rr_b`, `k_e`: rutas de Mix y bases. Las ramas no seleccionadas pueden omitirse en un `run` individual.
- `consensus.SDV` y `consensus.SDI`: configuraciones independientes; `base_numerator`, `denominator` y `guides` para la campaña completa. Cada `guides` contiene exactamente los cuatro ID, con `path`, `role` y `numerator`. SDV exige `instrumental-full`; SDI exige `vocals-full`. Las rutas de audio son relativas a `--song-dir` cuando se indica; si solo se usa `--job`, se interpretan respecto al directorio del JSON.
- Para `weighted_mean`, todos los numeradores y el denominador deben ser enteros positivos, y la suma debe igualar exactamente el denominador. En un `run` exclusivo de `median` o `huber` se admite también una configuración con solo `guides`, cuyos elementos contienen solo `path` y `role`; la campaña requiere la versión con pesos por ejecutar primero la media. Si la estructura incluye pesos, estos se validan aunque el método robusto no los utilice.

No confundir este JSON de entrada con `<Título>_[SDV].json` o `<Título>_[SDI].json`, que son manifiestos de salida. Guardar una copia de la configuración y la identificación de cada stem; los manifiestos registran rutas relativas y hashes, no prueban los roles declarados.

## 4. Uso paso a paso

Los ejemplos siguientes son **alternativas**: ejecutar la campaña después de `run`, o repetir una campaña en la misma carpeta de título, provoca una colisión. Elegir campaña completa o ejecuciones individuales según la necesidad. En cada ejemplo, `--song-dir` identifica el directorio `CodeRabbit_Audios` de esa canción; usar comillas por espacios o Unicode.

### 4.1 Inspección previa sin renderizar

Para `prepare` y `check` con `--song-dir`, indicar **explícitamente** `--job` si se usa el JSON con nombre de canción: sin él estos modos buscan `trabajo.json`, a diferencia de `run` y `campaign`. Revisar SDV:

```sh
python -B -m alice_sdv_sdi.termux_cli prepare --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --job "/ruta/Título de la canción/CodeRabbit_Audios/Título de la canción.json" --route sdv-consensus --method weighted_mean
```

Y SDI:

```sh
python -B -m alice_sdv_sdi.termux_cli check --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --job "/ruta/Título de la canción/CodeRabbit_Audios/Título de la canción.json" --route sdi-consensus --method weighted_mean
```

Ambos preparan y describen la rama local, leen metadatos y calculan hashes; no hacen la lectura completa de muestras ni comprueban alineación. `LOCAL_INPUTS_PREPARED` es preparación, no un WAV ni una aprobación auditiva.

### 4.2 Seis resultados secuenciales

```sh
python -B -m alice_sdv_sdi.termux_cli campaign --song-dir "/ruta/Título de la canción/CodeRabbit_Audios"
```

Sin `--job`, `campaign` busca primero `<título>.json` y luego `trabajo.json` dentro de esa carpeta. `--job /ruta/archivo.json` tiene prioridad explícita; con `--song-dir` las rutas de audio continúan relativas a la canción. `campaign` selecciona automáticamente las dos ramas de `weighted_mean`, después `median`, después `huber`; no admite seleccionar `--route` ni `--method` en esa modalidad. Cada combinación prepara sus entradas. Los fallos controlados se registran y la campaña prosigue con las restantes; guarda los éxitos. Una interrupción controlada produce `INTERRUPTED` y marca posteriores `NOT_RUN` cuando logra escribir el resumen.

El progreso va por `stderr`: resultados terminados de seis, método, rama, frames escritos al temporal, porcentaje y tiempo. El 100 % de frames aún requiere verificación y entrega. El resumen JSON va por `stdout`. Estado `COMPLETE`, 6/6 y código de salida 0 significan seis entregas técnicas; `INCOMPLETE` devuelve 1, interrupción controlada 130. Un error de E/S que impida escribir informes puede terminar antes de producir el resumen.

### 4.3 Una sola rama y método

Ejecutar un comando por combinación deseada. El método predeterminado de `run` es `weighted_mean`. Estos ejemplos son independientes, no una orden de repetir resultados existentes:

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdv-consensus --method weighted_mean
```

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdi-consensus --method weighted_mean
```

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdv-consensus --method median
```

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdi-consensus --method median
```

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdv-consensus --method huber
```

```sh
python -B -m alice_sdv_sdi.termux_cli run --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --route sdi-consensus --method huber
```

`run` usa el mismo orden de búsqueda de JSON que `campaign` si no se indica `--job`. Imprime primero un JSON de preparación y después otro con ruta, hash y frames de la salida; no es un único documento JSON. Una entrega completa incluye WAV y manifiesto. El proceso devuelve 0 si termina, 1 en error controlado o 130 en interrupción. Una ejecución individual no actualiza retroactivamente los informes de una campaña anterior.

### 4.4 Consultar resultados

```sh
find "/ruta/Título de la canción/CodeRabbit_Audios/Prueba_B/Título de la canción" -type f -print
```

```sh
cat "/ruta/Título de la canción/CodeRabbit_Audios/Prueba_B/Título de la canción/campaign_summary.json"
```

El resumen solo existe si fue escrito por una campaña; las ejecuciones individuales no lo crean. Consultar cada manifiesto y el `execution_report.json` de su método cuando existan. `find` y `cat` son lecturas; no producen ni reparan archivos.

## 5. Salidas, informes y reanudación

```text
CodeRabbit_Audios/Prueba_B/<Título exacto>/
├── campaign_summary.json                 # solo campaña, si se escribió
├── weighted_mean/
│   ├── <Título exacto>_[SDV].wav
│   ├── <Título exacto>_[SDV].json
│   ├── <Título exacto>_[SDI].wav
│   ├── <Título exacto>_[SDI].json
│   └── execution_report.json             # solo campaña, si se escribió
├── median/                               # mismos nombres por rama
└── huber/                                # mismos nombres por rama
```

Cada `run` crea solo el par de su rama. El título conserva espacios y Unicode; se rechazan separadores, caracteres de control y nombres demasiado largos. La campaña reserva el directorio exacto con creación exclusiva: **si ya existe, falla**, no añade un sufijo ni continúa automáticamente. `run` usa el mismo directorio de método y rechaza si cualquiera de los dos destinos de su rama ya existe. No sobrescribe WAV ni manifiestos. Evitar procesos simultáneos que escriban en la misma carpeta: no hay garantía documentada frente a sustituciones simultáneas de directorios.

El manifiesto de cada WAV contiene `status`, `domain`, `song_id`, `run_id`, `branch`, `recipe`, `recipe_revision`, `consensus_method`, `inputs` con rutas y SHA-256, `result` con nombre, SHA-256, frames, frecuencia y canales, y `warnings`. `weights` solo se incluye para `weighted_mean`. `result.file` refiere al WAV contiguo. `song_id` procede del nombre del Mix, que puede diferir del título de carpeta. `warnings` conserva procedencia declarada y restricciones no verificadas.

Si una campaña queda incompleta, conservar el resumen y todos los pares válidos. No hay comando de reanudación de campaña: tras diagnosticar y obtener autorización, puede ejecutarse **solo la rama/método que falta** con `run`, siempre que sus dos destinos no existan. El resumen antiguo seguirá incompleto: es un registro histórico, no se actualiza con ese `run`. Un cierre forzado puede dejar archivos incompletos u ocupando un destino; no borrarlos ni repararlos automáticamente. Inspeccionarlos y consultar al propietario antes de intervenir.

Los temporales privados por intento se eliminan al terminar o ante errores controlados, mediante `TemporaryDirectory`; un cierre forzado puede dejarlos. La entrega copia el WAV verificado y escribe el manifiesto al final; si falla una escritura controlada, intenta retirar solo lo creado por ese intento. Esto no garantiza recuperación ante pérdida de energía.

## 6. Migración de entregas antiguas

`scripts/migrate_prueba_b.py` sirve para dos entregas antiguas del **mismo método**: `Prueba_B/SDV_<método>_<run_id>/SDV.wav` y su manifiesto, y la carpeta análoga SDI. No mueve campañas antiguas completas ni consolida automáticamente `weighted_mean` o `median`. Es una modificación de archivos existentes: usarlo solo con autorización, sin otros procesos escribiendo y tras revisar las rutas y una copia de seguridad verificada.

Sustituir la ruta y los ID reales de 32 caracteres hexadecimales minúsculos:

```sh
python -B -m scripts.migrate_prueba_b --song-dir "/ruta/Título de la canción/CodeRabbit_Audios" --method huber --sdv-run ID_SDV_32_HEX --sdi-run ID_SDI_32_HEX
```

`--method` acepta `weighted_mean`, `median` o `huber`. Antes de mover, valida ambas ramas, tipos de archivo, contenidos inesperados, colisiones, `COMPLETE`, `run_id`, `branch`, método, nombre histórico en `result.file` y SHA-256 del WAV. Los manifiestos se regeneran cambiando únicamente el **valor** `result.file` al nombre canónico; se conservan los demás valores, pero no se garantiza preservar sus bytes o formato textual. El WAV se mueve sin decodificar ni alterar; la salida informa `sha256_before` y `sha256_after` por rama. Si los destinos coinciden con una migración ya completada o parcialmente publicada, el mismo comando puede completarla; si hay conflicto, se detiene sin sobrescribir. El algoritmo comprueba ambas ramas antes del primer movimiento, pero no es una transacción integral: una interrupción posterior puede dejar migración parcial.

En Android, la publicación requiere que el sistema y montaje admitan `renameat2(RENAME_NOREPLACE)` y la comprobación de capacidad correspondiente. Si falta, abortar y consultar; no improvisar `mv` o borrados para saltar la protección. La ejecución real de una migración concreta y sus hashes se confirman únicamente mediante su salida y revisión en el dispositivo.

## 7. Huber y recuperación

Por frame, el estimador trabaja con cinco pares L/R en coordenadas normalizadas. Parte de la mediana por canal y usa la mediana de distancias radiales como transición de la pérdida Huber, con piso de precisión cuando corresponde. Los cinco pares contribuyen; esto no equivale a procesar mono. Intenta la actualización de punto fijo hasta **256 iteraciones**, con tolerancia de cambio `64 × epsilon(float64)` en sus coordenadas internas. Los casos ya convergentes conservan esa vía.

Solo para frames pendientes se intenta Newton amortiguado con Hessiano 2×2, búsqueda de paso y dirección de descenso protegida cuando sea necesaria. Si no se certifica, `Continue` reinicia desde el último centro de la vía original y continúa el punto fijo. Cada estrategia tiene un presupuesto propio de 512 pasos y 1024 evaluaciones. La aceptación exige residuo de punto fijo y comprobaciones mediante cotas racionales del gradiente y del objetivo; se rechazan candidatos no finitos o no certificables y se comprueba el desescalado. El error integrado indica el índice relativo **dentro del bloque**, no necesariamente el frame absoluto de la canción. No se reemplaza silenciosamente Huber por mediana.

**Historia y evidencia:** en Tristania se comunicaron cuatro resultados `COMPLETE` de media/mediana y dos fallos Huber bajo la versión anterior. Se reprodujo un agotamiento con un frame sintético; no se identificaron las muestras reales causales. El propietario informó mediciones sintéticas ARM64 para el laboratorio aislado; la integración se comprobó sintéticamente en Linux según [el informe de recuperación](INFORME_RECUPERACION_HUBER_ARM64.md). La ejecución dirigida posterior de Tristania y sus archivos concretos no fueron verificados por este manual: un reporte histórico `FAILED` no es prueba del estado de una ejecución posterior. Para reconocer un éxito posterior, examinar su propio manifiesto `COMPLETE`, rama, método, `run_id`, hash y salida, sin sustituir ni editar registros históricos. La evaluación auditiva sigue siendo independiente.

## 8. Integridad y evaluación

Las salidas se escriben como WAV IEEE float32, 44.100 Hz y dos canales L/R, por bloques; los cálculos usan representación float64 y se redondea al escribir float32. No se aplica normalización, ganancia adicional, EQ, limitación, dither ni remuestreo posterior. La verificación del WAV cerrado y su hash protegen la entrega; no demuestran la calidad del audio. El programa rechaza muestras no finitas y resultados que no puede representar en float32. Valores flotantes finitos por encima de ±1 no se recortan por esa razón; un reproductor o conversión posterior podría tratarlos de otro modo.

Para comprobar un archivo concreto sin modificarlo, sustituir la ruta y comparar la salida con `result.sha256` del manifiesto correspondiente:

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:201cce8564f99cefbeaff14eaeae7f00e3084778b6d26baf5d57f7afe8b34fb6 -->

```sh
sha256sum "/ruta/Título de la canción/CodeRabbit_Audios/Prueba_B/Título de la canción/huber/Título de la canción_[SDV].wav"
```

Sustituir la ruta por la del resultado real. Un hash igual confirma coincidencia de bytes con ese registro, no su procedencia o calidad.

<!-- /coderabbit-ai-generated:v1 --> La escucha y aceptación de naturalidad, preservación estéreo y limpieza pertenecen al usuario; `COMPLETE` o PASS técnico no elige un método ganador.

## 9. Solución de problemas

| Síntoma | Causa confirmada o posible | Evidencia para diagnosticar | Acción segura | Evitar |
|---|---|---|---|---|
| JSON no encontrado | Nombre, ruta o modo incorrecto; `prepare`/`check` sin `--job` buscan `trabajo.json` | Comando exacto y rutas esperadas del error | Verificar título y usar `--job` explícito | Crear JSON vacío o sustituir manifiestos |
| JSON inválido, guía ausente o pesos rechazados | Clave duplicada, Core-4 incompleto, rol o suma incorrectos | Error y copia del JSON sin datos privados innecesarios | Corregir la copia de trabajo con autorización y revisar ambas ramas | Inventar stems, reutilizar archivo para otro ID o redistribuir pesos |
| `Permission denied` | Permisos Android/Termux o ruta privada inaccesible | Mensaje, permisos y ruta; sin compartir datos sensibles | Verificar permisos y espacio, consultar instrucciones vigentes | Borrar resultados o cambiar permisos masivamente |
| Geometría, tamaño, subtipo o lectura | Entrada no estéreo, frecuencia/frames distintos, >100.000.000 bytes, codificación no admitida o truncado | Error y metadatos de `prepare`/`check` si se obtienen | Confirmar fuente correcta con el propietario | Convertir o alinear archivos sin autorización |
| Falta NumPy o SoundFile | Dependencia requerida para ese método/formato | Traceback o error de importación, versión Python | Verificar entorno; acordar instalación compatible | Instalar paquetes o versiones al azar |
| Memoria, espacio o cierre inesperado | Recursos insuficientes o error del sistema; no atribuir sin datos | Mensaje, espacio disponible en temporal y destino, estado de archivos | Detener; preservar resultados y consultar | Borrar carpetas generales o seguir con datos parciales |
| Huber no converge / certifica | Frame pendiente no verificado o presupuesto agotado; no implica rechazo musical | Versión de código, rama, error completo, índice relativo y manifiestos disponibles | Preservar otras salidas; investigar con datos sintéticos o autorización explícita | Relajar tolerancias, cambiar estimador o repetir campaña completa |
| `FileExistsError` en campaña o `run` | Destino ya existe o intento previo incompleto | Rutas y listado; informes y hashes existentes | Preservar y decidir con propietario; usar `run` solo para destino ausente | Sobrescribir, renombrar o borrar para forzar ejecución |
| Migrador rechaza colisión, hash o `renameat2` | Destino distinto, manifiesto no coincide o montaje no soporta publicación segura | Error exacto, IDs y hashes calculados por migrador si llegó a imprimirlos | Conservar ambos lados y solicitar revisión | Borrar un lado o saltar la comprobación |
| Falta resumen tras interrupción | Escritura de informe pudo fallar o hubo cierre forzado | Listado, estados y manifiestos existentes | Considerar incompleta; revisar pares individualmente | Declarar 6/6 o fabricar un resumen `COMPLETE` |

## 10. Pruebas técnicas

Los siguientes comandos usan fixtures sintéticos temporales; algunos generan WAV sintéticos, nunca canciones reales. Requieren NumPy y, para pruebas FLAC, SoundFile/libsndfile; otras pruebas pueden saltar si falta una dependencia. Deben ejecutarse desde la raíz del repositorio, con autorización para crear temporales. El resultado mostrado por `unittest` es el observado en ese dispositivo; no copiar un PASS de otra ejecución.

```sh
python -B -m unittest discover -s tests -p 'test_consensus_campaign.py' -v
```

Cubre campaña, seis pares, hashes, progreso, colisiones, errores e interrupción sintéticos.

```sh
python -B -m unittest discover -s tests -p 'test_local_consensus.py' -v
```

Cubre mediana, objetivo Huber, geometría y particiones sintéticas.

```sh
python -B -m unittest discover -s tests -p 'test_huber_recovery.py' -v
```

Cubre rescate, continuidad, presupuestos y rechazo de candidatos sintéticos inválidos.

```sh
python -B -m unittest discover -s tests -p 'test_migrate_prueba_b.py' -v
```

Cubre migración con bytes opacos, hashes, colisiones y reanudación; no migra archivos del usuario. `test_local_termux_cli.py` y `test_consensus_layout.py` contienen más comprobaciones de ramas, lectura y entrega. El laboratorio aislado y su guía ARM64 están en [experiments/huber_lab](../../experiments/huber_lab/VALIDACION_TERMUX_ARM64.md); no son el motor integrado. Ninguna prueba aquí demuestra calidad perceptual.

## 11. Protocolo para asistentes

1. Confirmar repositorio, rama, commit y autorización; verificar el código real antes de dar comandos. No inventar rutas, opciones o resultados.
2. No modificar motores aprobados, `weighted_mean`, `median`, parámetros o arquitectura sin autorización. No confundir Prueba A / `MOTOR_RR-MK` con Prueba B ni importar decisiones de proyectos anteriores.
3. No ejecutar audio real, ni alterar WAV originales, manifiestos o resultados existentes, sin autorización explícita. Antes de una migración o acción fuera del procedimiento ordinario, pedir autorización y comprobar colisiones.
4. Dar **un solo comando Termux por turno** y esperar su resultado antes de proponer el siguiente. Explicar si lee audio, crea resultados o modifica archivos; adaptar rutas a las aportadas por el usuario.
5. Separar hecho verificado, dato comunicado, hipótesis y limitación. Informar errores sin fabricar `COMPLETE`, `VERIFIED` o una aprobación auditiva. El usuario decide la escucha y la aceptación.

## 12. Trazabilidad

| Procedimiento o afirmación | Fuente inspeccionada en `663cae5602b878201a1340352292ff40ec566017` |
|---|---|
| Opciones CLI, precedencia de JSON, pasos, estados y nombres | [termux_cli.py](../../alice_sdv_sdi/termux_cli.py): `main`, `_campaign_job`, `_campaign`, `_prepare`, `_deliver_consensus` |
| Identidad de bases, roles y coeficientes | [consensus_weights.py](../../alice_sdv_sdi/consensus_weights.py), [ejemplo JSON](prueba-b-local.example.json), `_consensus_spec` en la CLI |
| Mediana y vía original Huber | [local_consensus.py](../../alice_sdv_sdi/local_consensus.py): `block_estimator`, `_huber` |
| Newton, Continue y criterios de certificación | [_huber_recovery.py](../../alice_sdv_sdi/_huber_recovery.py): `recover`, `_attempt`, `certify`; [informe ARM64](INFORME_RECUPERACION_HUBER_ARM64.md) |
| Lectura, formato, 44.100 Hz y bloques | [streaming.py](../../mata/streaming.py), [route_integration.py](../../alice_sdv_sdi/route_integration.py), [numeric_executor.py](../../alice_sdv_sdi/numeric_executor.py), [audio_integrity.py](../../alice_sdv_sdi/audio_integrity.py) |
| Migración y reanudación de migración | [migrate_prueba_b.py](../../scripts/migrate_prueba_b.py), [test_migrate_prueba_b.py](../../tests/test_migrate_prueba_b.py) |
| Comportamiento de campaña y salidas | [test_consensus_campaign.py](../../tests/test_consensus_campaign.py), [test_consensus_layout.py](../../tests/test_consensus_layout.py), [test_local_termux_cli.py](../../tests/test_local_termux_cli.py) |
| Estimadores y recuperación sintéticos | [test_local_consensus.py](../../tests/test_local_consensus.py), [test_huber_recovery.py](../../tests/test_huber_recovery.py) |
| Diseño de uso y limitaciones históricas | [CONSENSO_LOCAL_PRUEBA_B_V1.md](CONSENSO_LOCAL_PRUEBA_B_V1.md), [informe inicial de convergencia](INFORME_CONVERGENCIA_HUBER_TRISTANIA.md) |

El informe histórico [auditoría del estado real](INFORME_AUDITORIA_ESTADO_REAL_PRUEBA_B_ALICE_SDV_SDI.md) se refiere a otro commit y rama anteriores; sus conclusiones sobre la falta de conexión de aquel flujo no describen automáticamente la CLI local posterior. Las mediciones y ejecuciones en el teléfono pertenecen al propietario y no se han vuelto a verificar al redactar este manual.
