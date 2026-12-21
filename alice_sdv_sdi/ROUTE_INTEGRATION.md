<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:413d4c0dcc145643b99ce04ed2b7dfc2a2e0d103e6280906a2f82fbae1dc4742 -->

# Enlace interno de rutas SDV/SDI

El anfitrión prepara una ruta mediante `route_adapter.prepare`. El enlace privado `_run_synthetic_route` exige un `TrustedHost`, un destino de la rama y un `SyntheticStore`. Conserva el grafo, los operandos, la pasada y el intento. El host autentica la autorización y el ejecutor la revalida al empezar. Cada entrada se fija como bytes inmutables y se comprueban su referencia y SHA-256 antes de decodificarla.

- rr-b, rr-a-minus-d y k-e: integradas y probadas con WAV asimétricos generados en memoria.
- k-c-plus-d: bloqueada en este enlace. La sección 16.3 del maestro describe E = C + D como relación ideal de Karaoke; no acredita por sí sola los signos de una pasada real. Las firmas de prueba no levantan ese bloqueo.

El Mix y los operandos admiten WAV PCM16/24/32, WAV IEEE Float32/64 y FLAC PCM16/24 con el lector de MATA y SoundFile/libsndfile (ver `mata/requirements.txt`). Se exige estéreo L/R, 44.100 Hz y la geometría autorizada. El límite es de 100 MB decimales (100.000.000 bytes comprimidos o sin comprimir, según el archivo), por entrada. La decodificación usa bloques de hasta 4.096 frames; las pasadas de SDV y SDI pueden leer el Mix original sin derivarlo de una salida redondeada. FLAC PCM32 no está disponible en el decodificador actual y se rechaza.

El cálculo y el transporte al escritor utilizan float64. Solo al escribir el WAV se redondea a IEEE Float32, sin normalización, ganancia ni clipping. Si el valor no es finito, se desborda o uno no nulo se redondea a cero, se rechaza la salida. Antes de publicar se comprueban el subtipo real, los frames, la frecuencia y los canales del WAV temporal. El publicador coteja SHA-256 tanto de las muestras como del WAV completo; en este flujo `PublishedArtifact.wav_bytes` recupera el contenedor completo y `wav_sha256` identifica esos bytes.

La publicación sigue siendo sintética y volátil. El registro aún entrega los bytes codificados completos y el almacén conserva en memoria las muestras publicadas; solo la decodificación, el cálculo y la escritura temporal trabajan por bloques. Consultar `wav_bytes` materializa una copia completa. `execute()` público sigue en `ABSTENTION`; una etapa operativa requiere autorización, un registro real de confianza y una salida persistente.


<!-- /coderabbit-ai-generated:v1 -->
