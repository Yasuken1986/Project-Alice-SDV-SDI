<!-- coderabbit-ai-generated:v1 -->

# Adaptadores WAV controlados · Etapa 5B

`read_wav(path, expected_sha256=None, expected_frames=None)` devuelve una instantánea validada: bytes float32 IEEE little-endian, intercalados L/R, número de frames, duración en segundos, codificación de origen y SHA-256 del archivo original completo. Cada frame contiene dos muestras (ocho bytes). Si se suministra un digest esperado, debe venir de una fuente independiente para comprobar identidad; el hash calculado por sí solo no autentica procedencia.

La lectura usa el inspector RIFF de MATA. Acepta únicamente RIFF/WAVE estéreo a 44.100 Hz con float32 finito o PCM entero de 8, 16, 24 o 32 bits de ancho completo; también WAVE extensible dentro de esos formatos con máscara frontal L/R. Se rechazan archivos vacíos, truncados, fuera de geometría o con campos RIFF incompatibles. Float32 conserva los bytes de las muestras, no la cabecera ni los metadatos. PCM se divide por la escala de su representación y redondea a float32: PCM32 puede perder precisión. No hay reajuste de ganancia, recorte de amplitud, remuestreo ni mezcla de canales.

`write_wav(path, data, expected_frames=None)` acepta bytes float32 ya intercalados. Crea un temporal exclusivo con permisos 0600 en el directorio de destino, escribe la cabecera IEEE float32 con chunk fact, sincroniza y vuelve a comprobar el formato, los frames y el digest contra los bytes esperados. Publica mediante enlace duro sin reemplazo; si otro escritor gana la carrera, conserva el destino existente. Devuelve número de frames y SHA-256 del WAV final. Cualquier salida visible tras la publicación ya está completa; un error al borrar el temporal después del enlace puede dejar el destino válido presente y se propaga. Antes del enlace se intenta limpiar únicamente el temporal propio, y si también falla la limpieza se conserva la excepción original con su causa de limpieza.

## Alcance y límites

- Rutas .wav sin segmentos de ascenso ni enlaces simbólicos. Solo archivos regulares y padres existentes. Se usan descriptores de directorio y un destino bajo control del anfitrión: el protocolo no protege un directorio de salida donde un tercero pueda sustituir o borrar el temporal. El aislamiento de rutas y su autorización corresponden al futuro anfitrión.
- Requiere POSIX con O_NOFOLLOW, operaciones relativas a descriptores y enlaces duros. Visibilidad atómica del destino, sin garantía de durabilidad de la entrada de directorio ni recuperación tras caída o SIGKILL.
- Límite de 64 MiB para la entrada y la representación de muestras; la escritura incluye la cabecera en el límite. La capa conserva una instantánea en memoria. No admite RF64, FLAC, float64 ni streaming de archivos grandes.
- No se integra con autorizaciones, el publicador sintético ni el ejecutor. Las pruebas comprueban interoperabilidad con la lectura MATA sobre fixtures sintéticos. El procesamiento público continúa cerrado.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:78784272fb506c161b441479058e2ea2c9e1362783b966bfbf28b8f5a5ddab6d -->

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_wav_adapter.py' -v
```

<!-- /coderabbit-ai-generated:v1 -->
