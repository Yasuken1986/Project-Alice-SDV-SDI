<!-- coderabbit-ai-generated:v1 -->

# Hito 8.1 · Núcleo DSP sintético de Prueba B

El [núcleo en memoria](../../alice_sdv_sdi/synthetic_consensus_dsp.py) implementa la aritmética directa para SDV y SDI como dos evaluaciones independientes:

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:60d853dd9c605a984a51da0f11cb3f4190cdd107e5df0b588768c5a4ef6d2a61 -->

| Rama | Base | Auxiliar permitido | Resultado |
|---|---|---|---|
| SDV | Reverb Removal `mt_9 / rr_b` | `instrumental-full`: estimación instrumental completa | Mix − estimación instrumental |
| SDI | Karaoke `mt_8 / k_e` | `vocals-full`: estimación de voz completa, del mismo alcance que `k_e` | Mix − estimación vocal |

Los auxiliares deben declarar esos roles exactos en `SyntheticStem.role`. Se rechazan las etiquetas genéricas `instrumental` y `vocals`, el alcance no declarado y los componentes parciales (por ejemplo, solo percusión, voz principal, coros o voz seca). No se deduce el alcance del nombre del modelo. El rol `instrumental` se conserva para la base fija `rr_b`; esta excepción no se aplica a los auxiliares. Validar la etiqueta en un fixture no acredita el contenido real del stem.

<!-- /coderabbit-ai-generated:v1 -->

El [consenso integrado V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) y la [propuesta de Gemini](../investigacion_consensos_gemini/PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md) separan ramas, selección y fusión. La [arquitectura aprobada, § estrategia inicial](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7571e29ba5d827aefa52898ce0cdbc23ae520297/docs/diseno_motores_adaptativos/ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) especifica un consenso lineal experimental anclado a la base. Se conserva su fórmula: estimación = base ponderada + suma de auxiliares ponderados; después se resta al Mix. No se aplica una ponderación al resultado ni se impone que SDV + SDI reconstruya el Mix. No se implementan máscaras, STFT, Wiener ni selección acústica.

## Interfaz y alcance

- `evaluate_synthetic(mix, mix_fixture_id=..., branch=..., base=..., auxiliaries=..., configuration=...)` acepta arrays NumPy finitos FLOAT32/FLOAT64 de forma `(frames, 2)`, con columnas L/R e igual cantidad de frames. `SyntheticStem` declara rama, rol, modelo, identidad de artefacto y Mix de la prueba; estos campos comprueban coherencia de fixtures y no verifican procedencia real. La aritmética y la salida son FLOAT64. Los operandos no se modifican. No se aplican normalización, ganancias posteriores, remuestreo ni recorte.
- Una prueba debe solicitar `BASE_ONLY` o aportar `Weights(base_numerator, denominator, auxiliaries)`. Numeradores enteros no negativos, base positiva, suma exacta igual al denominador entero positivo y ningún coeficiente positivo que se convierta en cero al pasar a FLOAT64. Se omiten términos cero y la suma se realiza en orden de ID de artefacto, como en el [grafo V2](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7571e29ba5d827aefa52898ce0cdbc23ae520297/alice_sdv_sdi/consensus_graph.py). Si un cálculo se desborda, se rechaza; no se promete exactitud matemática de coma flotante.
- Para contrastar un auxiliar individualmente, pasar su único término activo. El resultado devuelve la estimación, su resta y, en un ensayo ponderado, también la resta con la base sola. Se admiten varios términos explícitos para probar el contrato de grafo; no se generan combinaciones ni se ordenan por calidad. No se adoptan los pesos numéricos de los fixtures para ninguna canción.
- Sin configuración explícita o si falta un operando activo, el resultado es `ABSTAIN` y presenta opciones estructurales sin selección. Una base disponible puede solicitarse por separado. `mt_81` figura como `NOT_AVAILABLE` y no es una entrada de este alcance. Los informes de Elis no se cargan ni intervienen en la decisión.

## Límite con planificación y operación

El planificador, el evaluador, el grafo y el aprovisionamiento se inspeccionaron en la [revisión del Hito 6](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/7571e29ba5d827aefa52898ce0cdbc23ae520297) de la rama de colaboración. Esos módulos no están en la base `b845cbf` de `motor-orchestrator-v1`; aquí se implementa solo la interfaz aritmética sintética siguiendo sus contratos. No se fusionaron ramas. Falta una conexión explícita entre plan y grafo autorizado y arrays verificados, además de evidencia aplicable a cada operación, decisión del usuario y una vía operativa autorizada. La disponibilidad estructural de un fixture no acredita esos requisitos.

Toda salida lleva dominio `SYNTHETIC`, `execution_authorized: false` y `generation_authorized: false`. El núcleo no accede a archivos ni llama a separadores o compuertas.

## Validación

```sh
python -B -m unittest discover -s tests -p 'test_synthetic_consensus_dsp.py' -v
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:323aabeed8c833441e14a4bcc9781e7b17b5acf7ba229d48cb6bb5f0e5cd2282 -->

Ocho pruebas aprobadas con arrays inventados: cálculo L/R y base sola, contraste ponderado por rama, rechazo de cruces y de alcances vocales o instrumentales parciales o no declarados, ausencia de configuración o de auxiliar, pesos y orden exactos, preservación FLOAT64 y rechazo de desbordamientos. No se usaron datos de Elis ni se ejecutaron M2, M4, S06 o MVSEP.

<!-- /coderabbit-ai-generated:v1 -->
