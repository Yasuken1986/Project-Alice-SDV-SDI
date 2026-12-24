<!-- coderabbit-ai-generated:v1 -->

# Hito 8.10 — Ejecutor numérico en memoria

## A. Núcleo matemático verificado con datos sintéticos

`memory_executor` usa el grafo canónico de `numeric_executor._graph()` y el cálculo por bloques de `_calculate_blocks()`. Aplica RR B y RR A−D a SDV, Karaoke E y Karaoke C+D a SDI. Cada llamada procesa una sola ruta. Conserva el orden de pasos, los índices y la independencia de L/R. La aritmética se realiza en float64 y la salida es PCM float32 little-endian intercalado, en bytes sin cabecera, con ocho bytes por frame. No aplica normalización ni remuestreo.

Cada fuente entrega bloques contiguos con la geometría e identidad declaradas. Se comprueban la cobertura, la identidad durante la lectura y al cierre, y los valores no finitos. La conversión rechaza magnitudes superiores al máximo finito float32 incluso si redondearían a ese máximo; conserva el rechazo anterior de valores no nulos que redondean a cero. Ese ajuste se aplica solo al modo float32 del núcleo común. Si se produce un error, se descarta el búfer y se devuelve una salida vacía (`pcm_f32le=None`). El cálculo lee por bloques, pero retiene el PCM completo de la ruta en RAM para devolverlo; no está diseñado para una salida de tamaño ilimitado.

## B. Frontera pública sin acreditación operativa

`execute_in_memory(coordinator, authorization, route, policy, source)` exige una ruta preparada, una política explícita, una autorización del coordinador y una fuente inmutable del anfitrión. Primero comprueba el plan y el grafo sin consultar la fuente. Después llama a `coordinator.revalidate()` antes de consumir el primer bloque. Solo continúa con un dictamen fresco `ADMISSIBLE` y un recibo para la política y el grafo exactos. Los metadatos declarados sintéticos se rechazan en esta entrada. Un `MemoryExecution` no concede permisos ni es un recibo de publicación. La API anterior `numeric_executor.execute()` mantiene su abstención incondicional.

Las pruebas matemáticas invocan el núcleo privado con metadatos y muestras sintéticas, sin fabricar acreditación. Las pruebas de la frontera pública solo ejercitan la abstención y comprueban que no se consulta la fuente. La identidad del coordinador y los tipos Python presuponen un proceso confiable; no aíslan código dentro del mismo proceso.

## C. Pendientes para esta entrada

Un lector real debe vincular material verificado a una instantánea inmutable; comparar los identificadores declarados de un bloque no equivale a verificar el contenido original. Faltan el aprovisionamiento de un servicio de acreditación confiable, la prueba de ejecución con autorización real y la integración de una publicación WAV para esta entrada. H8.10 no instala estos componentes ni usa las rutas de archivos que ya existen en la rama.

Prueba focalizada: `PYTHONPATH=tests python3 -B -m unittest test_memory_executor -v`.
