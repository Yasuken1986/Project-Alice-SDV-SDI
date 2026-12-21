<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4268363c0a185d4b7a56dacbf862cfca54dc71cc8aafe3b9f19bf930b561f4e7 -->

# MATA — módulo 1: lectura

`read_audio(path, consume, block_frames=4096)` detecta el formato por la cabecera, exige dos canales a 44.100 Hz y entrega bloques consecutivos sin cambiar el orden L/R. `read_wav` conserva la interfaz anterior y solo acepta WAV. La frecuencia nativa distinta de 44.100 Hz, admitida antes, se rechaza ahora conforme al contrato del flujo MVSEP.

| Contenedor | Codificación admitida | Representación de lectura |
|---|---|---|
| RIFF/WAVE (incluido extensible) | PCM sin signo de 8 bits; PCM con signo de 16, 24 y 32 bits | Bytes WAV originales. En `frames()`, restar 128 al PCM sin signo y dividir el entero con signo por 2 elevado a bits de almacenamiento menos uno. En WAV extensible, los bits válidos van alineados a la izquierda. |
| RIFF/WAVE (incluido extensible) | IEEE float32, IEEE float64 | Bytes WAV originales. Los valores finitos se convierten exactamente a `float` de Python o se mantienen si ya tienen esa precisión; se conservan valores fuera de ±1. |
| FLAC nativo | PCM con signo de 8, 16 y 24 bits, con número de frames declarado y no nulo | SoundFile 0.13.1 (libsndfile 1.2.2 en las pruebas) entrega PCM alineado a la izquierda en int32 nativo. `frames()` divide por 2³¹. Otras profundidades quedan fuera de esta versión. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7555775de5da99760312496cf10352b0eba6633ee45f3eade95730371e19eb03 -->

En WAVE extensible se exige la máscara `0x3` (frontal izquierdo y frontal derecho); `0x0` no confirma posiciones y se rechaza.

SoundFile 0.13.1 con libsndfile 1.2.2 solo decodificó 8, 16 y 24 bits en las pruebas sintéticas de 4 a 32 bits. El FLAC de 20 bits se pudo codificar con libFLAC, pero libsndfile no lo pudo abrir. MATA rechaza explícitamente las profundidades no admitidas y conserva en `AudioInfo.bits` los bits de STREAMINFO, separados del almacenamiento int32.

Instala el lector FLAC con `python -m pip install -r mata/requirements.txt` en un entorno virtual; WAV solo utiliza la biblioteca estándar. No admite RF64, otros códecs WAV ni FLAC encapsulado. Los 100 MB son un límite de carga de MVSEP; MATA registra el tamaño sin aplicar ese límite.

<!-- /coderabbit-ai-generated:v1 -->

`AudioInfo` registra contenedor, subtipo, profundidad efectiva, bits de almacenamiento en el bloque, tasa, canales, frames y tamaño de archivo. Cada `Block` inmutable incluye estos metadatos, además de índice, inicio y fin absolutos (frames desde cero, fin exclusivo), recuento, continuidad y datos. `frames()` entrega pares de `float` de Python (binary64). La división por una potencia de dos representa exactamente los PCM admitidos; es una conversión fija de escala digital, sin normalización por pico, ganancia, limitación ni escritura. No se deduce recorte de un valor flotante fuera de ±1. NaN e Inf se rechazan.

`Continuity` se cierra ante la primera anomalía y registra el tipo, los frames ya comprobados y el bloque o intervalo afectado cuando se conoce. No rellena huecos. `Result` es inmutable y distingue `complete`, `incomplete`, `interrupted`, `failed` y `unknown`. `completed_frames` mide lectura validada y puede incluir el bloque en el que falló el consumidor. Devolver `False` cancela la lectura, incluso en el último bloque. Los errores emiten `ReadFailure` y Ctrl-C emite `ReadInterrupted`, con el diagnóstico y la causa encadenada cuando existe. Los resultados parciales sirven únicamente para diagnóstico.

Solo se devuelve `complete` tras recorrer todos los frames, validar el formato y comprobar integridad. Se verifica SHA-256 del archivo antes y después y se compara su identidad y metadatos. Para WAV también se verifica el tramo de muestras leído; para FLAC se exige el recuento de STREAMINFO y se contrasta el MD5 del PCM cuando el archivo lo declara. Estas verificaciones no garantizan una instantánea inmutable ante cambios concurrentes. `complete` certifica lectura; no demuestra correspondencia temporal ni habilita decisiones adaptativas.

El lector usa una cantidad fija de buffers, con bloques de hasta 65.536 frames, buffers de hash de 64 KiB y estado de continuidad acotado. El consumidor debe descartar bloques para mantener esa propiedad. `tracemalloc` compara asignaciones de Python para 20.000 y 300.000 frames de WAV y FLAC; no mide memoria nativa del decodificador, RSS, cachés del sistema ni consumidores que retengan datos.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e829bdf3a7700c7b9e0b585b5fcb26ba4f059e1f90c706081188224d79d300bc -->

Pruebas sintéticas: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_*.py' -v`. No se ha validado para producción.

## MATA — módulo 2: correspondencia temporal

`mata.correspondence.verify_correspondence(mix_path, output_path, *, window_frames, max_lag_hops, calibration=None, block_frames=4096)` inspecciona un Mix y una salida a la vez, reutilizando el lector de Módulo 1 (WAV y FLAC admitidos, estéreo a 44.100 Hz). Cada llamada verifica la lectura completa y la continuidad, conserva geometría, cobertura y hashes, y exige igual número de frames. Una interrupción, un error de lectura o de almacenamiento temporal, o una medición incompleta bloquea la verificación. Dos lecturas válidas con geometría distinta producen `not_verified`; un archivo que el lector no puede validar queda en `insufficient` con su diagnóstico.

- **Envolvente:** RMS por canal, `sqrt(sum(x²)/n)`, en ventanas rectangulares sin solapamiento: salto y resolución = `window_frames` frames. La rejilla arranca en el frame cero y no depende del tamaño de bloque. Se mide hasta la última muestra; una última ventana corta usa su número real de muestras, sin relleno.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3acf9bc98caf7b97d52dc44c1e31e264986ad5bfc1cc7bf607cb36dcf8a0c729 -->

- **Búsqueda de lag:** Pearson centrado sobre ventanas completas de inicio, centro y final. Para lag `k` se contrasta la ventana `i` del Mix con `i+k` de la salida. Positivo indica retraso de salida. El soporte del Mix es idéntico para todos los lags: se reservan `max_lag_hops` ventanas completas en ambos extremos como guardas. Se necesitan tres pares por tercio como mínimo, pues con dos valores no constantes Pearson da ±1. Un pico en el límite no informa sobre lags fuera del margen.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:71768ae3042026a8ebc51f882aaa6f3692712f91243b70ee6040e3068f994069 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:af83315d4609b0e66487c655e6c18e537eff83812ea12bef7e003c080a168c3e -->

- **Guardas y cola parcial:** se compara a lag cero la envolvente RMS por canal en los mismos índices, sin rellenar ni desplazar datos. En los extremos se usa una ventana y un salto de un frame (RMS de un frame = valor absoluto de la muestra), para utilizar todo el soporte disponible, incluso si la cola es más corta que una ventana de la búsqueda. Cada canal requiere al menos tres pares, varianza no nula y una correlación de Pearson que alcance el mínimo de la calibración sintética. No se exige separación entre picos porque aquí se evalúa un solo lag. `guards` y `tail` registran límites, pares, actividad, resolución y puntuación por canal. La igualdad exacta (`equal`) se conserva como evidencia independiente y no decide la correspondencia. Un cambio de ganancia constante o de polaridad puede conservar la correspondencia de envolvente. Una cola demasiado corta, una envolvente constante o una correlación débil hacen que el diagnóstico se abstenga; una puntuación débil no identifica por sí sola un desplazamiento. Se trata de una comprobación local de compatibilidad con lag cero, no de una estimación de lag en los extremos ni de correspondencia operativa.

<!-- /coderabbit-ai-generated:v1 -->
- **Calibración y autorización:** `Calibration` identifica procedencia (`SYNTHETIC`, `INDEPENDENT_REFERENCE`), alcance (`SYNTHETIC_TEST`, `REFERENCE_VALIDATION`, `REAL_OUTPUT`) y SHA-256 de un artefacto reproducible, junto con los mínimos de correlación y separación entre los dos picos. El digest identifica el artefacto; declararlo no lo valida ni autoriza uso real. La procedencia sintética solo admite alcance sintético. En esta versión no hay un proceso autorizado para validar y aplicar criterios operativos: con geometría compatible se devuelve `status=INSUFFICIENT` aun si se declaran criterios para salidas reales. Los criterios para pruebas solo generan `synthetic_outcome`, que no es un estado operativo. `sample_exact_verified` sigue siendo falso.
- **Cobertura y recursos:** el lector registra la cobertura de lectura por archivo. `comparison_intervals` separa los intervalos realmente comparados del Mix: el soporte común de la búsqueda más las guardas y, si existe, la cola cotejadas al lag cero. Los intervalos usan frames y fin exclusivo. Cada región de Pearson registra canal, pares por lag, puntuaciones ordenadas de −margen a +margen, lag ganador y separación del siguiente pico. Las guardas siguen fuera del soporte común de Pearson. Los RMS y las muestras de los extremos se guardan en temporales de disco que se cierran al salir; la RAM depende del bloque y del número de lags, no de la duración.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7dc7e282c9081662d5939ac0bfaa9c4a3af5d2a1176fcf9a5e3594d03d3028ae -->

El módulo no modifica ningún archivo de audio. El cálculo opera sobre descriptores y no atribuye un lag, una pérdida de correlación ni un cambio de amplitud a un modelo o fuente. Verificación sintética: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_correspondence.py' -v`.

## MATA — módulo 3: observadores acústicos

`mata.observers.analyze(path, config, *, regions=(), block_frames=4096)` usa el lector WAV/FLAC de Módulo 1, con L/R a 44.100 Hz. Produce una observación para toda la canción (`song`) y para cada `Region(name, start, end)` pedida (frames absolutos, fin exclusivo). Lee una sola vez a través de la interfaz del lector. No escribe ni modifica archivos. Requiere NumPy (versión en `mata/requirements.txt`) para la FFT. El módulo no compara stems ni valida correspondencia temporal.

- **Nivel:** DC = Σx/n; RMS = √(Σx²/n); pico = max(|x|), en amplitud lineal y con la primera coordenada que alcanza el máximo. Energía = Σx² en amplitud²·frame. Se incluyen todos los frames de la región.
- **Estéreo:** energía y RMS independientes de L, R y de las combinaciones analíticas M=(L+R)/2 y S=(L−R)/2. Balance = (E(L)−E(R))/(E(L)+E(R)); fracción lateral = E(S)/(E(M)+E(S)); correlación no centrada = ΣLR/(√E(L)·√E(R)). Las tres son adimensionales. Si el denominador es cero se devuelve `NO_DISPONIBLE`, sin valor. M/S no reemplaza los canales.
- **Espectro:** `SpectrumConfig(window_frames, hop_frames, fft_frames, window, bands=())` exige 1 ≤ salto ≤ longitud de ventana ≤ longitud FFT; ventana rectangular o seno centrado de pesos positivos (sin(π(i+½)/n)). La rejilla comienza en el primer frame de cada región. Si después de la última ventana completa quedan frames sin cubrir, se emite una ventana final más corta con normalización según su soporte real. El tamaño común de FFT fija la rejilla: el relleno matemático de la DFT no se cuenta como muestras ni se materializa como audio. Se promedian los periodogramas con peso igual, incluida esa ventana si existe; con solapamiento, la potencia media no es una suma de energía temporal.
- **Escala y bandas:** DFT sin escalar, densidad unilateral d(k)|X(k)|²/(fs·Σw²), en amplitud²/Hz. d(k)=2 salvo DC y Nyquist (si existe un bin exacto) donde es 1. Δf=fs/NFFT en Hz. Potencia por banda = Σ(P[k]·Δf), en amplitud²; fracción = potencia de banda / potencia total. Cada `Band(name, low_hz, high_hz)` usa centros de bins en [low, high), con inclusión de Nyquist si coincide con el límite superior. Si la banda excede Nyquist o no contiene centros, se devuelve `NO_APLICABLE` y un motivo. El silencio válido entrega densidad y potencia cero, pero su fracción de banda es indefinida.
- **Contrato y fallos:** cada observación identifica fuente, hash, método, versión, canal o par, región, cobertura, valor, unidad, estado y motivo de ausencia. Las observaciones espectrales incluyen rejilla, ventana, salto, FFT, frecuencias, resolución, origen, número de ventanas, longitud del último soporte y banda cuando aplica. El análisis entrega todas las observaciones juntas solo después de verificar la fuente, cubrir la canción y finalizar cada región. Ante un error o interrupción devuelve `ERROR` o `PARCIAL` sin observaciones, con causa, intervalo afectado si se conoce y progreso (frames de nivel/estéreo, soporte espectral y regiones finalizadas o pendientes). No emite `NO_COMPARABLE`: no hay comparación entre fuentes. Los desbordamientos se rechazan; valores por debajo de la resolución binaria pueden perderse por subdesbordamiento.
- **Memoria:** por región se conserva un buffer de ventana, acumuladores y un espectro medio, además de la memoria transitoria de FFT. Depende de la configuración de ventanas y cantidad de regiones/bandas, no de la duración de la canción; no almacena una matriz STFT.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6815ab30dfacb5af3bded52709f4ea304aaa0e659ff936c2f017796cfebd8209 -->

Pruebas sintéticas: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_observers.py' -v`. Sin calibración operativa ni validación con audio real.

## MATA — módulo 4: comparaciones

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:cbdbec8ede2fde6d63916a205c37ac6e913e17b618f0397246bdfc17dace41bd -->

Consulta el [contrato de comparación](COMPARACIONES.md): comprueba cobertura, procedencia, semántica y correspondencia antes de calcular diferencias. Las comparaciones de candidatos se abstienen mientras el Módulo 2 no aporte correspondencia operativa verificada.

## MATA — módulo 5: diagnóstico

El [contrato de informes](DIAGNOSTICO.md) describe cómo reunir registros existentes de M1–M4, conservar sus estados y enlazar cada comparación con sus observaciones. JSON y Markdown representan el mismo informe. El estado del informe no autoriza uso operativo.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->