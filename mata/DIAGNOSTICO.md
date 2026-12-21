<!-- coderabbit-ai-generated:v1 -->

# MATA módulo 5: diagnóstico e informe de evidencia

`mata.diagnostics.build_report(run_id, song_id, origin, sources, comparisons)` recibe registros ya producidos; no abre archivos ni ejecuta M1–M4. `SourceEvidence` combina `SourceContext`, ruta declarada y resultados opcionales de lectura M1, análisis M3 y correspondencia M2 para el candidato. Si falta una lectura independiente, se conserva la incluida en M3. La identidad se contrasta mediante ruta y datos disponibles de geometría y hash; dos pasadas pueden usar tamaños de bloque distintos. Los nombres de comparación los aporta el llamador: un valor `None` indica una comparación solicitada sin resultado. Si no hay solicitudes registradas no se infiere qué se intentó.

El informe tiene versión de esquema, ejecución, canción, origen declarado, diagnóstico y tres secciones: fuentes, comparaciones y hallazgos. Conserva estados, valores, cobertura, progreso, hashes, metadatos y límites de M1–M4. Cada comparación enlaza con el identificador de fuente y el índice de su observación (desde cero); los hallazgos usan JSON Pointer. M4 no conserva el tercer operando como registro independiente: M5 conserva los vínculos temporales al Mix que pueda resolver, sin inventar metadatos. `render_json` y `render_markdown` consumen el mismo árbol; Markdown resume y remite al JSON para vectores y detalle.

| Diagnóstico del informe | Criterio |
|---|---|
| `complete` | Todas las fuentes y comparaciones declaradas tienen evidencia suficiente en el ámbito informado. Indica integridad del informe, no autorización operativa. |
| `incomplete` | Faltan datos o cobertura, hay observaciones no disponibles, o alguna comparación no es comparable o se abstiene. |
| `failed` | Algún registro informa fallo; prevalece sobre los estados anteriores. |

Los estados de los módulos se preservan: por ejemplo, `NO_APLICABLE` no es un fallo de lectura y `ABSTAINED` no es `NO_COMPARABLE`. Un informe con resultados ausentes conserva lo que sí se recibió. Los vínculos inconsistentes, una comparación de candidato declarada comparable sin cobertura temporal verificada, estados contradictorios y valores no finitos se rechazan con `ValueError`. M5 no autentica las declaraciones del llamador ni vuelve a medir o comparar.

## Ejemplos sintéticos

- Una simulación contractual proporciona dos observaciones RMS de 0,50 y 0,25 amplitud. M4 simulado aporta Δ −0,25 y cociente 0,50; el informe conserva ese resultado y lo identifica como `contract_simulation`. El Módulo 2 de la base no emite `VERIFIED` operativo.
- Un candidato tiene M2 `insufficient` aunque su diagnóstico sintético sea `verified`. La comparación se abstiene y el informe es `incomplete`, sin delta ni cociente.

Pruebas: `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_mata_diagnostics.py' -v`. No hay validación con audio real, integración SDV/SDI, ranking ni atribución causal.