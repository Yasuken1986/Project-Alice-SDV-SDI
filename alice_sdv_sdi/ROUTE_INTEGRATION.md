<!-- coderabbit-ai-generated:v1 -->

# Enlace interno de rutas SDV/SDI

El anfitrión prepara una ruta mediante route_adapter.prepare a partir del manifiesto vinculado. Para pruebas con fixtures generados, _run_synthetic_route recibe esa ruta, el TrustedHost configurado, un BranchTarget y un SyntheticStore. Comprueba el grafo sintético antes de solicitar bytes, autentica la autorización, fija instantáneas WAV con sus referencias y SHA-256, y usa el decodificador del adaptador WAV. El ejecutor revalida la autorización al comenzar y entrega el staging cerrado al publicador existente. La operación conserva rama, candidato, receta, pasada, artefactos e intento; no selecciona ni combina rutas.

- rr-b, rr-a-minus-d y k-e: integradas y probadas con WAV asimétricos generados en memoria.
- k-c-plus-d: bloqueada en este enlace. La sección 16.3 del maestro describe E = C + D como relación ideal de Karaoke; no acredita por sí sola los signos de una pasada real. Las firmas de prueba no levantan ese bloqueo.

La representación de muestras y el contenido publicado son float32 estéreo L/R a 44.100 Hz. Se conserva el cálculo interno existente del ejecutor (float64 de Python, redondeo final a float32), sin añadir DSP ni forzar reconstrucción del Mix. El resultado se publica exclusivamente en memoria. No se leen rutas del dispositivo y execute() público sigue en ABSTENTION.

Para una etapa real faltan autorización expresa, un registro real de confianza y revocación, acreditación de artefactos y pasadas, y una salida persistente. El enlace actual no admite FLAC y aplica el límite WAV de 64 MiB por archivo; los 15.758.400 frames citados ocuparían 126.067.200 bytes solo en muestras estéreo float32, por lo que hará falta una estrategia de lectura acotada. No se ha inspeccionado el inventario ni el material musical.
