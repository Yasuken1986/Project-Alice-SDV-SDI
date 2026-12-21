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

Pruebas sintéticas: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_*.py' -v`. No se ha validado para producción.


<!-- /coderabbit-ai-generated:v1 -->