<!-- coderabbit-ai-generated:v1 -->

# Grafo de consenso y S06 V2 · Hito 3

[Arquitectura rectora](ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) · [S06 V1](../../alice_sdv_sdi/COMPATIBILITY_GATE.md)

## Grafo exacto

`alice_sdv_sdi.consensus_graph.build(...)` construye un `Graph` inmutable de versión 2. Registra canción, ejecución, intento, rama, Mix original, receta, geometría de canción completa (44.100 Hz; L/R; intervalo de frames `[0, frame_count)`), operandos y pasos. Cada `Source` mantiene ID, SHA-256, referencia inmutable, modelo, familia, rol, slot, parámetros de configuración, pasada, procedencia, Mix usado por el proveedor y alcance. No se extrae semántica de nombres de archivo.

El orden es: Mix y stems originales; estimación de base; combinación opcional; resta final **Mix − estimación**. Un original señala un artefacto; un nodo intermedio señala resultados de pasos anteriores y conserva su receta. SDV admite las bases RR `mt_9` (`rr-b`, o `rr-a-minus-d`) y auxiliares instrumentales. SDI admite Karaoke `mt_8` (`k-e`, o `k-c-plus-d`) y auxiliares de voz completa. Una derivación exige roles de sus slots internos y procedencia de la misma pasada y configuración. Las cinco variantes auxiliares del catálogo son candidatas, sin selección predeterminada.

`base_alternative(graph)` devuelve el grafo de la misma base sin combinar auxiliares. Es otra operación: su evidencia no se transfiere al consenso. El constructor rechaza duplicados de ID, hash o referencia inmutable entre fuentes activas. Los pasos de la base siguen el orden de su receta y los auxiliares se ordenan por ID, después de la base. La huella SHA-256 identifica la serialización JSON canónica del grafo V2, incluidos pesos, versiones, alcance, pasadas, hashes, orden y dependencias. No autentica por sí misma ninguna fuente.

## Coeficientes y referencia aritmética

`Weights(base_numerator, denominator, auxiliaries)` define enteros con un denominador común estrictamente positivo; los numeradores son no negativos y su suma debe ser exactamente el denominador. El numerador de la base debe ser positivo. Se eliminan términos de peso cero antes de identificar el grafo. Si no queda ningún auxiliar, la representación canónica es la ruta individual. No hay pesos por defecto ni reparto uniforme.

Se rechazan coeficientes positivos que redondeen a cero al convertirse a FLOAT64 y cualquier conversión no finita. La referencia privada por frame se usa para probar aritmética con pares sintéticos en memoria: productos y sumas binarios de 64 bits en orden fijo, independientemente en L y R, seguidos de la resta. Rechaza entradas o resultados no finitos y señala desbordamientos, sin reemplazar ni recortar valores. No es un renderizador. La igualdad para particiones de bloque distintas se exige con tolerancia cero en el fixture diádico: usa la misma secuencia de operaciones por frame y los mismos valores representables. Para el caso no diádico de `1/3` se comprueba una diferencia de hasta una ULP de ese valor; no es una tolerancia universal ni una garantía contra redondeo, cancelación o pérdida de precisión.

## S06 por operación

La entrada pública V2, `consensus_graph.evaluate(graph)`, no recibe evidencia de una petición ni instala un verificador operativo. El enlace interno, reservado a un anfitrión confiable futuro, reutiliza el reductor de S06 V1. Exige que cada registro coincida con el grafo canónico, el nodo, la propiedad y el alcance. Una prueba positiva requiere todos los frames y L/R; un negativo verificado puede estar delimitado a su pasaje. La identidad, semántica, integridad, correspondencia, polaridad, escala, fase, configuración y pasada se evalúan por separado; el registro de pasada debe enlazar con el de configuración. Las hojas, la receta interna, la combinación y la resta tienen requisitos propios. La resta hereda el bloqueo de todos los predecesores aunque sus criterios locales estén acreditados.

- `ADMISSIBLE`: cada propiedad de cada paso está acreditada para ese grafo exacto.
- `INCOMPATIBLE`: hay una violación verificada. Un grafo mal formado o un vínculo no verificable bloquea, pero no demuestra una incompatibilidad.
- `REVIEW_REQUIRED`: existe una acción documentada para resolver un criterio pendiente, sin violación demostrada.
- `ABSTENTION`: falta evidencia aplicable, la identidad es incompleta o no se puede verificar el grafo.

La evidencia sintética queda fuera de la compuerta operativa. Las simulaciones del reductor en las pruebas no emiten acreditaciones. Incluso con una acreditación hipotética válida, `generation_authorized` y `execution_authorized` quedan en falso. S06 V1 conserva su entrada y sus operaciones con signos. El consenso no se traduce a signos ni se presenta como un único archivo. La traducción desde un plan del Hito 2 requiere vincular operandos, procedencia y coeficientes exactos; este hito no actualiza sus informes ni conecta ningún ejecutor o fuente operativa. Tampoco se eligen pesos para Elis.

## Pruebas

- `python3 -B -m unittest discover -s tests -p 'test_consensus_graph.py' -v`: 12 pruebas sintéticas de representación, aritmética, alcance y bloqueo.
- `python3 -B -m unittest discover -s tests -p 'test_compatibility_gate.py' -v`: 15 pruebas de regresión de S06 V1.

No se abrió, procesó ni generó audio. Las pruebas no califican resultados acústicos.
