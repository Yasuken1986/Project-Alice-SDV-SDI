<!-- coderabbit-ai-generated:v1 -->

# MATA módulo 4: comparación de observaciones

El módulo compara registros del Módulo 3, sin leer ni modificar audio. `compare(left, right, reference=...)` recibe tres objetos `Input`: `SourceContext` describe identidad, canción, rol, semántica confirmada y, para candidatos, rama, modelo, checkpoint y configuración; `Analysis` y `Observation` son los registros del Módulo 3. `reference` identifica el Mix. Un `Input` de candidato incorpora `TemporalEvidence` del Módulo 2 contra ese Mix. Para dos candidatos, ambos deben aportar evidencia vinculada al mismo Mix y tener la misma rama y semántica. La comparación Mix–candidato es contextual; no establece que ambas fuentes tengan el mismo contenido.

Los registros deben proceder de productores confiables: las estructuras son datos del llamador, no credenciales. El comparador valida su consistencia interna y relación entre hashes, rutas, geometría y cobertura; no reabre archivos ni autentica declaraciones o artefactos. Los metadatos de candidato complementan el contrato actual de Módulo 3 y son aportados por el coordinador.

## Compatibilidad y estados

Se exige análisis y lectura completa para cada fuente, hash SHA-256 válido, observación única presente en el análisis, progreso completo de canción y región, valores finitos, método y versión 1 conocidos, unidades y escala, canal, región, tasa y duración compatibles. Para espectros se exige la misma rejilla, ventana, salto, FFT, configuración y banda. Cada evidencia temporal debe ser operativamente `VERIFIED`, estar vinculada a los archivos y geometría exactos, usar la versión y alcance esperados, una calibración independiente para salida real y cubrir la región en ambos canales. Las etiquetas declaradas y `synthetic_outcome` no verifican correspondencia.

- `COMPARABLE`: todos los requisitos anteriores están satisfechos para el ámbito completo.
- `NO_COMPARABLE`: incompatibilidad explícita de canción, unidades, métrica, canal, configuración, región, geometría o semántica de candidatos.
- `ABSTAINED`: faltan procedencia, cobertura, valor o evidencia confiable, o el método no se reconoce.
- `FAILED`: una diferencia numérica no es finita.

No se admite una salida parcialmente comparable: los requisitos del Módulo 3 exigen canción completa y la comparación debe cubrir por completo la región solicitada. Los resultados con otro estado no llevan diferencias ni cocientes. Las regiones son intervalos de frames [inicio, fin); sus nombres pueden ser distintos si sus coordenadas son iguales.

**Límite actual:** el Módulo 2 de la base siempre devuelve evidencia temporal operativa insuficiente, pues su calibración real sigue pendiente. Por ello las comparaciones de candidatos con los resultados actuales se abstienen. Las pruebas de operaciones válidas construyen un registro hipotético `VERIFIED` a partir de mediciones sintéticas para probar el contrato futuro; no acreditan una verificación real ni autorizan su uso operativo.

## Cálculo e interpretación

`delta` es el valor derecho menos el izquierdo, por escalar o bin de frecuencia. `ratio` es derecho/izquierdo solo para medidas no negativas y con denominadores no nulos; para DC, balance y correlación con signo no se proporciona cociente. Un cero válido permanece cero y un denominador nulo se informa como ausencia del cociente. Las diferencias de potencia espectral son diferencias entre mediciones de potencia: no son espectros de una diferencia de señales. El módulo no calcula restas de muestras, no verifica alineación estricta ni implementa A/B/D; la correspondencia RMS no la autorizaría. No asigna causas, calidad, puntuaciones ni ganadores.

Las pruebas sintéticas contrastan métricas, cobertura, unidades, canales, configuraciones, regiones, ausencia de datos y alcance temporal, y comprueban abstención con el resultado real del Módulo 2. Comando desde la raíz: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_*.py' -v`. En el entorno de implementación, 67 pruebas pasaron (Python 3.14.4, NumPy 2.5.5, SoundFile 0.13.1 y libsndfile 1.2.2); después del ajuste de cobertura por canal, se repitieron las 10 pruebas del Módulo 4. No hubo validación con audio real.