<!-- coderabbit-ai-generated:v1 -->

# Prueba B: preparación en Termux

Esta comprobación analiza el Mix de **Elis – Die Stadt**, los stems complementarios que indiques y, si los tienes a mano, los cuatro WAV publicados por tu Prueba A. Solo lee los archivos y escribe un informe JSON por la salida estándar. No ejecuta MVSEP, resta muestras, selecciona ganadores ni crea WAV. El informe tampoco concede permisos para una operación.

## Archivos y roles

Registra las salidas de cada pasada identificada. No uses un nombre de archivo como prueba de su semántica o su procedencia. Si desconoces un dato, omítelo: la CLI puede medir el archivo y te dirá qué falta.

| Clave de familia | Stem que alimentaría SDV | Stem que alimentaría SDI |
|---|---|---|
| `bs-roformer-124` · BS-Roformer 124 bands | instrumental completo | voz completa |
| `mel-band-roformer` · Mel-Band Roformer | instrumental completo | voz completa |
| `bs-polarformer` · BS-PolarFormer | instrumental completo | voz completa |
| `subroformer` · SubRoformer | instrumental completo | voz completa |

El motor ya tiene la receta `direct`: para SDV planifica `Mix − instrumental`; para SDI, `Mix − voz completa`. No se admiten como sustitutos una voz principal sola, coros solos, dereverb, ni un stem parcial o de semántica desconocida. El informe registra la semántica declarada; no la certifica. Si SubRoformer entrega 48 kHz, la lectura lo rechaza: aquí no se remuestrea. No se supone que cuatro variantes Roformer aporten cuatro errores independientes.

## Ejecutar el diagnóstico

Desde la raíz del checkout, usa un entorno Python con NumPy (MATA M3 se verificó con `numpy==2.5.5`); si hay FLAC, instala también los requisitos de lectura existentes en `mata/requirements.txt`. Reutiliza el Python de Termux que ejecutó la Prueba A. La versión concreta de NumPy disponible en tu dispositivo todavía no se probó con este comando.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f37669df09637d059a1975cc369b1f08726ae2896f500c96c4e32f4aebd30071 -->

Copia el [ejemplo con los metadatos de Elis](elis-prueba-b.example.json) a `$HOME/elis-prueba-b.json`. Sustituye las rutas de ejemplo por tus archivos; las rutas relativas se interpretan desde el JSON. `prueba_a` es opcional. Para verificar solo el Mix, usa `"families": {}` y omite `prueba_a`.

| Modelo declarado para Elis | `model_id` de MVSEP | `version` |
|---|---|---|
| BS-PolarFormer | `mt_163` | desconocida |
| BS-Roformer 124 bands | `mt_171` | desconocida |
| Mel-Band v2024.10 | `mt_4` | `2024.10` |
| SubRoformer | `mt_189` | desconocida |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0d12a8be327a24dd6fa8cdbe568ea29d864aa6ddee41789bca69c75e68af8a29 -->

### Dónde declarar la procedencia

La configuración exige `song_id`, `mix` y `families`, y admite `prueba_a`. No hay una sección de entrada llamada `provenance`: ese objeto se genera en el informe. Si las ocho entradas de los stems solo tienen `path` y sus familias tampoco declaran datos de procedencia, las ocho saldrán como `UNKNOWN`. Conserva las rutas de tu configuración y agrega solo los campos verificables del ejemplo.

| Ubicación en el JSON | Campos y significado |
|---|---|
| `families.<familia>` | `provider`, `model` y `model_id` identifican el modelo declarado. Un identificador MVSEP como `mt_163` identifica el modelo; no identifica el pase que produjo el archivo. |
| `families.<familia>.pass_id` | Identidad de ese pase concreto, si la tienes registrada. |
| `families.<familia>` | `checkpoint` identifica el artefacto del modelo; `version` es la versión registrada; `config_sha256` es el SHA-256 de la configuración efectiva (64 caracteres hexadecimales en minúscula, no el hash del WAV). Declara cada campo solo si cuentas con su evidencia. |
| `families.<familia>.instrumental` / `families.<familia>.vocals` | Cada rol tiene su propio `path` obligatorio. `slot` declara el rol de esa salida. `semantics_ref` referencia la fuente concreta que confirma su significado, como un manifiesto del proveedor o el nombre exacto acompañado de una convención que confirme el rol. Si no tienes esa referencia, usa `null`. |

Para los campos de procedencia, omitirlos equivale a `null`. Un campo de ruta obligatorio no puede ser `null`. El [ejemplo de Elis](elis-prueba-b.example.json) deja sin completar los pases, checkpoints, hashes de configuración y referencias semánticas. Solo Mel-Band declara una versión, `2024.10`.

- `IDENTIFIED`: constan proveedor, modelo, ID del modelo, rol y su referencia semántica. Este estado describe la identidad declarada y no exige que se conozcan el pase, el checkpoint o la configuración.
- `PARTIAL`: hay algún dato, pero no todos los anteriores. Por ejemplo, el modelo y el rol figuran en la configuración, pero `semantics_ref` es `null`.
- `UNKNOWN`: no se declaró ningún dato de procedencia.

`enrich` recalcula solo `provenance`. La decisión `ABSTAIN`, el estado histórico del candidato y sus `missing_fields` siguen tal como quedaron en el informe original. Ninguno de los tres estados acredita compatibilidad acústica ni habilita una resta.



<!-- /coderabbit-ai-generated:v1 -->

Los ocho WAV de Elis se reportaron como FLOAT, estéreo y 44.100 Hz. La CLI conserva las verificaciones MATA originales; estos metadatos declarados no sustituyen una lectura ni acreditan polaridad, escala, alineación acústica o fidelidad de fase.



<!-- /coderabbit-ai-generated:v1 -->

```sh
job="$HOME/elis-prueba-b.json"
report="$HOME/elis-prueba-b-informe.json"
( set -C; python -m alice_sdv_sdi.prueba_b --job "$job" > "$report" )
```

`set -C` evita truncar un informe anterior. Si el archivo ya existe, usa un nombre nuevo. Un código 0 indica que se pudo producir el diagnóstico del Mix; revisa los estados por fuente y candidato. Un Mix inválido sale con código 1 y deja un diagnóstico de esa fuente; Ctrl-C sale con 130. Si el comando falla, el archivo de redirección puede quedar vacío.

## Qué mide y qué decide

- **MATA M1 y M3:** un análisis PRE del Mix y POST individual por stem o referencia A. En cada fuente, M3 reutiliza su propia lectura M1 por bloques, conserva cobertura y SHA-256 y reporta nivel, estéreo L/R y Mid/Side, pico, DC y espectro por canal. El ajuste espectral inicial es una ventana seno de 2.048 frames, salto de 1.024 frames y FFT de 2.048 a 44.100 Hz; son parámetros de medida, no umbrales de calidad. Se comprueban dos canales y los mismos frames que el Mix. Las referencias A deben ser WAV IEEE Float32. Los originales y referencias se abren en solo lectura.
- **Consenso:** S10 mantiene SDV y SDI independientes. S01 identifica `rr-b` y `k-e` como referencias de sus ramas; las otras rutas A también pueden añadirse al informe. S02 aporta la estrategia de selección individual, pero sus reglas para cambiar de base siguen sin validar. Un candidato técnicamente incompatible se bloquea; ningún indicador descriptivo o coincidencia de geometría autoriza una resta ni demuestra mejora.
- **Abstenciones:** si faltan archivos o datos de la pasada, el informe indica dónde. Si el motor construye la operación, queda `UNACCREDITED` hasta verificar su compatibilidad muestra a muestra. No se habilitan la calibración operativa M2, las comparaciones admisibles M4, la consolidación M5, la dispersión entre candidatos S04, ni pesos o fusiones. Las observaciones individuales permiten orientar qué escuchar en SDV y SDI, sin atribuir diferencias a fugas, colas, fase o timbre por sí solas.

**Pendiente para producir WAV adaptativos B:** además de tener los stems reales y sus roles confirmados, falta evidencia de compatibilidad de cada resta (rejilla de muestras, escala, polaridad y fase, vinculadas al Mix y a la pasada) y una regla S02 por rama respaldada por escucha, o una decisión explícita de qué candidato individual evaluar en vez de una regla automática. Incorporar cuatro variantes para observarlas no implica fusionarlas. Conserva los WAV de A como referencias para la escucha; ningún resultado de este diagnóstico los reemplaza.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6500266642224acc9d470c99d698d87cd6884b0ae261b0e1f47114ea829c3ba1 -->

## Enriquecer un informe existente sin repetir MATA

Desde la raíz del repositorio, ejecuta:

```sh
python -m alice_sdv_sdi.prueba_b enrich   --report "$HOME/elis-prueba-b-informe-20261221-03.json"   --job "$HOME/elis-prueba-b.json"   --output "$HOME/elis-prueba-b-informe-20261221-03-enriquecido.json"
```

Usa la configuración del mismo informe con la procedencia añadida. El comando comprueba el identificador de la canción y compara las rutas de Mix y stems con las registradas. Si la configuración incluye referencias de Prueba A, compara también sus rutas. Si el informe guardó una ruta resuelta a través de un enlace de almacenamiento, copia la ruta que figura en `sources` al JSON de configuración. La comparación es textual tras normalizar rutas relativas al directorio de la configuración; no consulta los archivos de audio.

Solo cambia el objeto `provenance` de cada candidato. Los campos no declarados quedan como `null`. Los resultados MATA, hashes, geometría, rutas, los campos históricos como `pass` y `missing_fields`, y las decisiones y estados originales se conservan. Si el informe antiguo no contiene polaridad o escala, esas claves siguen ausentes. Los nuevos datos identifican procedencia declarada, sin acreditar ninguna operación. Esta modalidad solo lee JSON: no requiere NumPy ni SoundFile, y puede ejecutarse aunque los WAV ya no estén disponibles.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bde8bb67c0c51d4001e146657f9d58df3731018d616e0e4347969bf9fc3c4c5a -->

La salida debe ser un JSON nuevo y distinto del informe y de la configuración. Si existe, el comando lo rechaza.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4423676301e415adbad535c24605f58ddea84340ff6ed7c08bbea8a37d842684 -->

## Compatibilidad de señales (lectura de muestras, solo tras autorización)

A diferencia de `evaluate`, **este paso abre el Mix y cada stem elegible**. Ejemplo para una futura sesión autorizada desde la raíz del repositorio. El margen de 128 frames es solo un ejemplo de búsqueda (±2,90 ms), no una tolerancia ni un valor calibrado. Elige el margen explícitamente según los retardos que quieras investigar.

```sh
python -m alice_sdv_sdi.prueba_b compatibility \
  --review "$HOME/alice-termux/elis-prueba-b-revision-tecnica.json" \
  --report "$HOME/alice-termux/elis-prueba-b-informe-20261221-03-enriquecido-v2.json" \
  --max-lag-frames 128 \
  --output "$HOME/alice-termux/elis-prueba-b-compatibilidad.json"
```

- La revisión v1 debe apuntar al informe enriquecido original (`input_report` absoluto). Se cotejan canción, rama, familia, rol, procedencia, SHA-256 y niveles MATA v1 de cobertura completa. Se conserva `PARTIAL` o `IDENTIFIED`; solo se mide `ELIGIBLE_FOR_REVIEW`. SDV usa instrumental y SDI vocals. Los hashes vinculan los archivos al informe local, sin probar el origen de la pasada.
- Por par se relee el Mix y se comprueban los hashes antes y después, el formato M1, 44.100 Hz, dos canales, frames completos y finitos. Bloques de 4096 frames, cálculo float64 y memoria acotada. No se abren referencias A. Salida exclusiva: JSON nuevo `alice-prueba-b-compatibility-v1`. El código de salida 0 indica que se escribió el informe: revisar cada estado y motivo.
- **Por canal**, para Mix x y stem y, correlación no centrada r(k) = Σ x[t] y[t+k] / (‖x‖₂ ‖y‖₂), sobre pares existentes y energías globales. Incluye cola y cruces de bloque. Se informa signo en cero, máximo absoluto con su signo, segundo valor absoluto y lag entero (positivo: stem retrasado). Margen simétrico 1–4096 frames, menor que la duración. El cociente RMS stem/Mix describe niveles, nunca una ganancia a aplicar.
- **Fase:** FFT rectangular sin solape, solo ventanas completas (cobertura = spectral_windows × 4096). En el bin único con mayor |Σ conj(X)Y| salvo DC y Nyquist se registra su argumento en radianes y coherencia cuadrática |Σ conj(X)Y|²/(Σ|X|² Σ|Y|²). Sin dos ventanas o sin máximo único no nulo, queda null. Un bin no acredita el resto del espectro. Periodicidad, contenido distinto, DC y deriva local pueden sesgar el máximo temporal.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:726ebf567b2a68959b5726cb93f477a5ca3e517431299f3cc9c425076be5189e -->

### Rendimiento de la correlación

Para F frames, bloques de B = 4096 y margen K, el cálculo anterior de todos los retardos costaba O(FK). En cada bloque completo se reutiliza el espectro cruzado de fase para obtener una correlación circular con una FFT inversa. Por cada retardo se reemplazan los pares circulares por los pares reales con el historial del bloque anterior. El coste por bloque completo es O(B log B + K²) para la corrección directa hasta K = 128 y O(B log B + K log K) con corrección FFT para márgenes mayores. Hasta K = 16 y en la cola incompleta se conserva la correlación directa. La memoria de trabajo es O(B + K), independiente de F.

La comparación comprueba todos los coeficientes normalizados con tolerancia absoluta de 1e-11 y tolerancia relativa cero. Este margen cubre redondeo de FLOAT64 y no es un criterio acústico. Se calcula lag cero con el producto directo. Si los dos mayores valores absolutos están separados por 2e-11 o menos, el par se vuelve a leer y se recalcula con el método anterior para conservar su regla de empate. Esta repetición puede costar más que el método anterior por sí solo, y mantiene las comprobaciones de integridad.

Benchmark reproducible desde la raíz (NumPy requerido):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python -m test_prueba_b_correlation
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python -m unittest -v test_prueba_b_correlation
```

Benchmark: 11.411.904 frames, 8 candidatos, dos canales, ±128; bloques sintéticos generados en memoria. En Linux x86_64 (Intel Xeon a 2,90 GHz, Python 3.14.4, NumPy 2.5.5): 19,891 s con el método anterior y 11,584 s con el nuevo (1,72×). Diferencia absoluta máxima: 1,005e-17. Pico RSS del proceso completo: 66.024 KiB; incluye intérprete, NumPy y resúmenes de ambos métodos. El benchmark incluye generación por bloques, acumulación de fase y correlación; excluye decodificación, hashes, E/S y repetición por picos ambiguos. En Android/Termux quedan por medir el tiempo, la memoria y el efecto de la temperatura y las diferencias de CPU/NumPy.

<!-- /coderabbit-ai-generated:v1 -->

**Estados por canal y candidato:** `INCOMPATIBLE` si se constata discrepancia de frames con el Mix; `NOT_VERIFIED` ante falta de elegibilidad, error de lectura, formato rechazado, integridad dudosa, canal constante, máximo empatado o en el límite. `COMPATIBILITY_PARTIAL` indica solo medición con máximo interior único, incluso si su lag es distinto de cero. Se necesitan ambos canales parciales para ese estado conjunto. Un error de lectura descarta ambas mediciones del par.

Ningún estado acredita la resta. Faltan una referencia independiente del componente o evidencia verificable de la cadena de separación, correspondencia temporal por regiones y criterios validados de polaridad, escala y fase para esa operación. Se mantienen `NOT_VERIFIED` para esas propiedades, `ABSTAIN` en ambas ramas y generación desautorizada. El informe no sustituye la compuerta ni una decisión S02.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9a6dd7c0cc68e87ea405b629c53fa8e7694bc5ad7f7aed3a5a811fb9dee148a6 -->

## Expediente conjunto: Mix, seis piezas base y ocho de soporte

`dossier` usa el informe enriquecido de Prueba B y, si está disponible, el JSON guardado de `termux_cli check`, `prepare` o el primer objeto JSON de `run` de Prueba A. Pasa las rutas actuales de tus informes: el ejemplo del repositorio contiene marcadores, no rutas vigentes de Elis. El comando no vuelve a ejecutar las verificaciones originales.

```sh
python -m alice_sdv_sdi.prueba_b dossier \
  --report "$INFORME_B_ENRIQUECIDO" \
  --base-check "$INFORME_A_GUARDADO" \
  --output "$EXPEDIENTE_NUEVO"
```

- Sin `--base-check`, puedes usar `--base-job` con el manifiesto original de Prueba A (`mix`, `rr_a`, `rr_b`, `rr_d`, `k_e`, `k_c`, `k_d`). Una coincidencia de ruta solo registra referencias de ruta, sin certificar identidad. Con informe A, se exige la coincidencia del SHA-256 guardado del Mix; si difiere, ninguna pieza base se asocia al expediente. No se vuelven a leer ni verificar los archivos de audio.
- `--base-mata`, opcional, lee un objeto JSON de análisis MATA v1 guardados, indexados por los mismos seis IDs. Cada entrada utiliza `source`, `state`, `read` y `observations` de `mata.observers.Analysis` serializado. Se cotejan ruta, hash, frames y observaciones RMS y pico L/R de canción completa con el informe A. Sin ese registro solo queda la geometría guardada. Los WAV derivados de Prueba A permanecen como referencias históricas separadas.
- Se conservan las relaciones exploratorias por familia, con las letras no registradas en esa familia marcadas explícitamente. `rr_a` es una pieza compuesta; `rr_b` instrumental y `rr_d` vocal. Las tres piezas de Karaoke son vocales con alcances distintos. Un ID de ejecución local de Prueba A no identifica la pasada MVSEP. Cuando no está registrado, el modelo concreto o la pasada quedan en `null`.
- Para SDV se muestran los niveles de cada instrumental de soporte junto a B de Reverb Removal cuando ambos existen; para SDI, los niveles de cada vocal de soporte junto a E, C y D de Karaoke. Es una comparación descriptiva, sin equiparar los roles ni medir complementariedad. Los indicadores de aporte, redundancia, contradicciones y pérdidas quedan en `null`. Las ramas se conservan en `ABSTAIN`.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:326de505fdd616cbd5f436f79fb1731b534bb435a8f23e9bd45a8d82d9cba760 -->

## Medir los seis WAV base con MATA en Termux

Desde la raíz del repositorio, con NumPy disponible y usando las rutas reales de tus JSON:

```sh
python -m alice_sdv_sdi.prueba_b base-mata \
  --job "$HOME/alice-termux/trabajo_elis.json" \
  --report "$HOME/alice-termux/elis-prueba-b-informe-20261221-03-enriquecido-v2.json" \
  --output "$HOME/alice-termux/elis-mata-base.json"
```

El lanzador recupera `spectrum_config` del informe B y procesa por separado `rr_a`, `rr_b`, `rr_d`, `k_e`, `k_c` y `k_d`. Las rutas relativas se interpretan desde el directorio del manifiesto. No abre el Mix ni los stems de soporte. Conserva L/R y mide la canción completa. Crea el JSON indicado en `--output` solo después de validar los seis análisis, y rechaza salidas existentes.

Para incorporarlo, añade `--base-mata "$HOME/alice-termux/elis-mata-base.json"` al comando `dossier`. Incluye `--base-check` con el informe guardado de Prueba A: el dossier verifica que corresponde al mismo Mix y que rutas, SHA-256 y frames coinciden.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:745f55aa2d44f8ad4f4452f4a4c40002aba42452aa2d380e0a04c6d4e2f48edb -->

## Adjudicar Prueba B desde los informes guardados

Desde la raíz del repositorio en Termux, ajusta los nombres de los informes a los que realmente guardaste:

```sh
runs="$HOME/alice-termux"
python -m alice_sdv_sdi.prueba_b adjudicate \
  --dossier "$runs/elis-prueba-b-dossier-20261221.json" \
  --review "$runs/elis-prueba-b-revision-tecnica.json" \
  --compatibility "$runs/elis-prueba-b-compatibilidad.json" \
  --policy "$runs/elis-prueba-b-politica.json" \
  --output "$runs/elis-prueba-b-adjudicacion.json"
```

El comando solo lee JSON. `--policy` y `--compatibility` son opcionales: omite la opción correspondiente si no guardaste ese archivo. La falta de un diagnóstico completo o de una política por rama produce abstención, y el JSON identifica la causa. No se vuelve a ejecutar ningún analizador. Si el informe de compatibilidad existe, `input_review` debe señalar la ruta absoluta de la revisión suministrada.

### Política revisada por el propietario

Este es el formato de política; los valores delimitados por `<…>` son marcadores, y el candidato mostrado solo ilustra el formato. No constituye una recomendación ni una política aprobada para Elis. Usa el `song_id` exacto del dossier y los SHA-256 de los archivos JSON indicados (puedes consultarlos con `sha256sum`). Omite una rama en `branches` si todavía no existe una política para ella; omite la clave `compatibility` de `inputs` si no pasas ese informe. Un JSON de política no acredita al autor ni reemplaza la aprobación del propietario.

```json
{
  "schema": "alice-prueba-b-review-policy-v1",
  "song_id": "<song_id>",
  "inputs": {
    "dossier": "<sha256 del dossier>",
    "review": "<sha256 de la revisión>",
    "compatibility": "<sha256 del diagnóstico>"
  },
  "branches": {
    "SDV": {
      "revision": "<revisión de la política>",
      "review_ref": "<referencia de la revisión humana>",
      "reason": "<motivo que justifica el alcance semántico y el orden autorizado>",
      "scope": "instrumental_estimate",
      "tiers": [["bs-roformer-124:instrumental"]]
    }
  }
}
```

Para SDI, declara `scope: full_vocal_estimate` y usa identificadores con el sufijo `:vocals`. Cada nivel de `tiers` contiene alternativas de igual prioridad; un nivel con dos candidatos utilizables provoca abstención. El siguiente nivel puede usarse solo si el anterior no tiene candidatos utilizables y se incluyó explícitamente en la política. Los IDs repetidos o de otra rama invalidan esa rama. Cambiar cualquiera de los JSON de evidencia invalida la política ligada a sus hashes.

### Cómo interpretar el resultado

- **S01:** referencia individual B de Reverb Removal o E de Karaoke. El informe muestra las diferencias descriptivas de RMS y pico L/R frente a esa referencia; C y D de Karaoke tienen un alcance diferente de la voz completa y se excluyen de esta comparación. Las diferencias de nivel no se convierten en una puntuación de calidad.
- **S02 revisada:** para quedar `SELECTED_FOR_REVIEW` se exige acuerdo de dossier y revisión sobre identidad, procedencia, elegibilidad y mediciones completas, una referencia base vinculada al Mix, un diagnóstico parcial coherente con cobertura L/R y una política explícita. Solo la política determina el orden. El consenso V1.1 no proporciona umbrales validados para adjudicación acústica automática.
- **S06 y ejecución:** el diagnóstico parcial no acredita la operación exacta. El informe mantiene `s06: NOT_ACCREDITED`, la operación en `ABSTENTION` y `generation_authorized: false`. El selector sintético del motor no recibe estas métricas como acreditaciones; el coordinador y la compuerta conservan sus responsabilidades para una futura operación preparada con evidencias verificadas del anfitrión. El JSON de adjudicación no es un recibo del coordinador.

## Evaluar candidatos PARTIAL con un informe ya guardado

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

`prepare` construye un plan de resta solo si dispone de los campos que requiere el motor, entre ellos los datos de la pasada y `semantics_ref`. `enrich` adjunta la procedencia declarada y conserva el resultado histórico. `evaluate` abre una etapa separada de revisión técnica que no requiere el ID de la pasada, checkpoint, hash de configuración ni referencia semántica.

```sh
python -m alice_sdv_sdi.prueba_b evaluate \
  --report "$HOME/elis-prueba-b-informe-20261221-03-enriquecido.json" \
  --output "$HOME/elis-prueba-b-revision-tecnica.json"
```

- **Entrada:** informe Prueba B enriquecido. Cada candidato necesita proveedor, modelo, `model_id` y rol declarado acorde con su rama. El Mix y el stem deben tener un análisis MATA guardado en estado OK, lectura completa con SHA-256, geometría estéreo de 44.100 Hz, igual número de frames y registros RMS y pico de muestra MATA v1 de toda la canción para ambos canales. Los registros se cotejan con la ruta y el hash guardados de su fuente.
- **Salida:** un JSON nuevo con `ELIGIBLE_FOR_REVIEW` o `BLOCKED` y el motivo por candidato. Incluye RMS y pico de muestra de cada fuente apta y del Mix, por canal, sin puntuación ni ranking. El informe original queda intacto, `PARTIAL` sigue siendo `PARTIAL`, las ramas conservan `ABSTAIN` y `generation_authorized` es `false`.
- **Límite y siguiente paso:** el chequeo reutiliza el JSON. No vuelve a verificar los archivos ni sus hashes, y la geometría común no demuestra alineación, fase, polaridad ni escala. Ejecuta el comando sobre el informe real enriquecido y comprueba qué candidatos son elegibles. Antes de generar audio, falta una comprobación específica de compatibilidad de señales para la operación que se quiera realizar y una regla de decisión respaldada.


<!-- /coderabbit-ai-generated:v1 -->

Referencias: [Integración de consensos V1.1, S01–S04 y S06](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md), [Arquitectura Gemini](../investigacion_consensos_gemini/PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md), [Contrato MATA–motores](../diseno_motores_adaptativos/CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md) y [recetas del motor](../../alice_sdv_sdi/README.md). El observador M3 se incorpora sin modificaciones desde el commit `e9305350d9df9b59ae1ac1f5f0dd39a54586318f`.

<!-- /coderabbit-ai-generated:v1 -->
