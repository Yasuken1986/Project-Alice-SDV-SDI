<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2a5699b38d3a192c00071f3806ec1959535e2c13985531b9a1b37d0c03d59250 -->

# Ejecutor numérico SDV/SDI V1 — simulación

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6c61e8fa46e61fec6450ec643fb0f013e21389d6113fd2bfdcc62ebc9f492a17 -->

La API pública `execute(...)` devuelve siempre `ABSTENTION`. El [enlace acreditado de archivos](ROUTE_INTEGRATION.md#ruta-de-archivos-acreditada) reutiliza el cálculo por bloques y exige revalidación del anfitrión; `_simulate` conserva su alcance sintético. El núcleo privado `_simulate(coordinator, authorization, route, policy, source, sink, *, cancelled=..., float64_staging=False)` solo se usa con adaptadores sintéticos. El `ExecutionReceipt` y el staging pertenecen al dominio `SYNTHETIC` y no aportan permisos operativos. La privacidad de Python y las etiquetas de dominio no son controles frente a código que ya controla el proceso.

<!-- /coderabbit-ai-generated:v1 -->

## Protocolo de simulación

La fuente expone `identity(source_id)` y `blocks(artifact)`. Cada `Block` contiene identidad completa (ID, hash y referencia), intervalo semiabierto, frecuencia, canales y frames L/R de flotantes. La fuente debe proporcionar una instantánea inmutable que corresponda a esos datos; el núcleo compara las identidades declaradas antes de cada bloque y al cierre, pero no puede autenticar el origen ni recalcular el hash de un archivo a partir de muestras decodificadas. Esas garantías quedan pendientes del anfitrión. Se acepta un máximo de 65.536 frames por bloque; se procesan particiones distintas de cada fuente sin acumular la canción. Los bloques suministrados por el anfitrión cuentan contra la memoria del proceso.

El sumidero crea una sesión propia con `begin()`. `write(start, bytes)` recibe flotantes L/R intercalados en orden little-endian: float32 por defecto para los arneses anteriores, o float64 con `float64_staging=True` para que el escritor WAV convierta al exportar. `finish()` cierra la sesión sintética y `abort()` descarta su contenido. Si falla `abort()`, se registra el fallo de limpieza. El núcleo no escribe archivos ni decide la publicación.

## Cálculo y rechazo

Se revalida el recibo mediante la misma instancia del coordinador antes de iniciar. La ruta, intento y política deben coincidir. Una revocación posterior afecta a ejecuciones futuras; no se consulta de nuevo al coordinador durante el cálculo ni al cerrar el staging. El grafo se coteja con `engines.operations_for` y la traducción de la Etapa 1; únicamente se aceptan las cuatro recetas habilitadas en el adaptador. Además, la simulación requiere metadatos M1 `SYNTHETIC/FLOAT64`; esta etiqueta no acredita el origen real.

El cálculo aplica cada término y signo en orden con `float` de Python (float64), independientemente por canal. Los intermedios solo viven por bloque. El enlace de rutas mantiene float64 hasta el escritor WAV; los arneses anteriores conservan su staging float32. Al convertir a float32 se rechazan valores no finitos, desbordamientos y valores no nulos que redondean a cero. La cancelación exacta es válida. No hay ganancia, normalización, recorte, remuestreo ni corrección de fase.

Se exige cobertura consecutiva `[0, N)` y geometría acreditada; se rechazan huecos, bloques repetidos, solapamientos, datos adicionales, truncamiento, modificaciones de identidad, canales ausentes, excepciones y cancelación. Ante un fallo se aborta únicamente la sesión propia y no se informa un resultado completo. La acreditación sintética de los tests no demuestra autenticidad de evidencias, compatibilidad musical ni aptitud para producción.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_numeric_executor.py' -v
```


<!-- /coderabbit-ai-generated:v1 -->
