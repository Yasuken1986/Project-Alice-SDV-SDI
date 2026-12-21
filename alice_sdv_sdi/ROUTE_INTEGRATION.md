<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9c6c06c3be619c7badaf88f0a5138cd1cd132eb8913f5835b7ba761e2c941552 -->

# Enlace interno de rutas SDV/SDI



`_run_synthetic_route(route, host, target)` es privado y solo admite grafos con metadatos de pruebas sintéticas. Exige un `TrustedHost` cuyo registro implemente `open_artifact(source_id)`: un contexto que entrega la referencia inmutable y un archivo regular, posicionable y abierto exclusivamente para lectura. El host consulta el descriptor real mediante `fcntl.F_GETFL` y exige `(flags & os.O_ACCMODE) == os.O_RDONLY` antes de leer o copiar. Rechaza otros modos y también falla de forma segura si la plataforma no permite comprobarlo. La vía histórica del registro que devuelve bytes se conserva para otros arneses, pero no se admite en este enlace. `execute()` público sigue devolviendo `ABSTENTION`.


Las rutas sintéticas son `rr-b` (Mix − B), `rr-a-minus-d` (Mix − (A − D)), `k-e` (Mix − E) y `k-c-plus-d` (Mix − (C + D)). Para MVSEP Karaoke, la convención confirmada por la dirección es C = `Vocals-Back` / `vocal_backs`, D = `Vocals-Lead` / `vocal_leads` y E = `Vocals-Full` / `vocals_full`. En `k-c-plus-d`, el grafo suma C y D de la misma pasada y resta esa suma del Mix original en cada canal. La ruta alternativa requiere autorización y no habilita el procesamiento con audio real.

1. El host autentica la ruta y verifica las referencias y SHA-256 por segmentos de hasta 256 KiB. Se aplica el límite de 100.000.000 bytes por archivo antes de leerlo.
2. El enlace fija en temporales privados los bytes exactos cuyo hash coincide. El ejecutor revalida la autorización al comenzar. El lector de MATA lee esas instantáneas en bloques de hasta 4.096 frames; el cálculo y su entrega al escritor usan float64. El Mix original sirve a ambas ramas por separado.
3. El escritor redondea una vez a IEEE Float32, sin ganancia ni DSP, calcula SHA-256 del contenedor al escribir, sincroniza el archivo y lo cierra. El publicador reabre el temporal y verifica subtipo, geometría y hash sin cargarlo entero.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9b724d2b7b09a3d6dbf208469ee8ab4d0eba97e7efe08093a7ad300262caf189 -->

4. [El publicador](PUBLICATION.md) confirma sin reemplazo mediante enlace duro o, en Android sin `os.link`, mediante `renameat2(RENAME_NOREPLACE)` tras validar la capacidad. Publica el WAV cerrado en una ruta absoluta `.wav` de un directorio controlado por el anfitrión. El destino anterior nunca se sobrescribe. Los fallos previos a ese punto limpian los temporales propios y no exponen resultados parciales. Cada rama publica su propio archivo. El recibo solo contiene ruta, procedencia, frames y hash; la publicación histórica en memoria no participa.

Formatos: estéreo L/R a 44.100 Hz. WAV PCM16/24/32, WAV IEEE Float32/64 y FLAC PCM16/24. FLAC PCM32 sigue sin soporte con el decodificador actual (libsndfile 1.2.2). Se rechazan valores no finitos, desbordamientos y valores no nulos que redondean a cero.

De los tres motores históricos se adoptan ventanas de tamaño fijo, escritura progresiva y hashes incrementales; se conserva la validación del lector de MATA. El recorrido necesita espacio temporal proporcional a los archivos y un montaje que admita la primitiva seleccionada. Se probó persistencia en disco de fixtures sintéticos; no se probó recuperación tras caída ni se garantiza durabilidad del nombre tras un corte de energía. El anfitrión controla el directorio y la limpieza de temporales huérfanos tras terminación abrupta.

<!-- /coderabbit-ai-generated:v1 -->

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_route_integration.py -v
ALICE_STREAM_RSS_FRAMES=2097152 PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python -m unittest test_route_integration.RouteIntegrationTests.test_measure_rss_in_fresh_process -v
```


<!-- /coderabbit-ai-generated:v1 -->
