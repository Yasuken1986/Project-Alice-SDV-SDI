<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e1d83ce96725a1f045942cbdab778a0e07fbb3dd0b158dc1c8f7d9395218b806 -->

# Ejecutor numérico SDV/SDI V1 — simulación

La API pública `execute(...)` devuelve siempre `ABSTENTION`: todavía no existe un servicio anfitrión que autentique la evidencia ni una vía autorizada para procesar audio real. El núcleo privado `_simulate(coordinator, authorization, route, policy, source, sink, *, cancelled=...)` se ejercita exclusivamente con adaptadores de prueba en memoria. Devuelve un `ExecutionReceipt` cuyo dominio es siempre `SYNTHETIC`; ni el recibo ni el staging son permisos o resultados operativos. Los adaptadores concretos solo existen en las pruebas. La privacidad de Python y las etiquetas sintéticas no son mecanismos de seguridad frente a código que controla el proceso.

## Protocolo de simulación

La fuente expone `identity(source_id)` y `blocks(artifact)`. Cada `Block` contiene identidad completa (ID, hash y referencia), intervalo semiabierto, frecuencia, canales y frames L/R de flotantes. La fuente debe proporcionar una instantánea inmutable que corresponda a esos datos; el núcleo compara las identidades declaradas antes de cada bloque y al cierre, pero no puede autenticar el origen ni recalcular el hash de un archivo a partir de muestras decodificadas. Esas garantías quedan pendientes del anfitrión. Se acepta un máximo de 65.536 frames por bloque; se procesan particiones distintas de cada fuente sin acumular la canción. Los bloques suministrados por el anfitrión cuentan contra la memoria del proceso.

El sumidero crea una sesión exclusivamente propia con `begin()`. `write(start, bytes)` recibe float32 little-endian intercalado; `finish()` cierra la sesión sintética y `abort()` descarta todo su contenido. El contrato futuro debe garantizar que `begin` sea atómico y que `finish` no exponga resultados parciales si falla; si `abort` falla, se informa un fallo de limpieza. Ninguna de estas interfaces implementa E/S de audio ni publicación. Los callbacks se consideran parte del anfitrión confiable, no controles contra código adversario.

## Cálculo y rechazo

Se revalida el recibo mediante la misma instancia del coordinador antes de iniciar. La ruta, intento y política deben coincidir. Una revocación posterior afecta a ejecuciones futuras; no se consulta de nuevo al coordinador durante el cálculo ni al cerrar el staging. El grafo se coteja con `engines.operations_for` y la traducción de la Etapa 1; únicamente se aceptan las cuatro recetas habilitadas en el adaptador. Además, la simulación requiere metadatos M1 `SYNTHETIC/FLOAT64`; esta etiqueta no acredita el origen real.

El cálculo aplica cada término y signo en orden con `float` de Python (float64 en este entorno), independientemente por canal. Los intermedios solo viven por bloque. La salida se redondea a float32; se rechazan valores no finitos, desbordamientos y valores no nulos que redondean a cero. La cancelación exacta es válida. No hay ganancia, normalización, recorte, remuestreo ni corrección de fase.

Se exige cobertura consecutiva `[0, N)` y geometría acreditada; se rechazan huecos, bloques repetidos, solapamientos, datos adicionales, truncamiento, modificaciones de identidad, canales ausentes, excepciones y cancelación. Ante un fallo se aborta únicamente la sesión propia y no se informa un resultado completo. La acreditación sintética de los tests no demuestra autenticidad de evidencias, compatibilidad musical ni aptitud para producción.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_numeric_executor.py' -v
```


<!-- /coderabbit-ai-generated:v1 -->