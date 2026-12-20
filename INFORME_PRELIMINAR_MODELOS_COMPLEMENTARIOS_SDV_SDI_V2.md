# INFORME PRELIMINAR — MODELOS COMPLEMENTARIOS PARA SDV Y SDI (V2, CORREGIDA)

**Proyecto:** SDV-SDI_SGM — Nueva línea de investigación
**Dirección técnica:** Cris (ChatGPT) · **Investigación:** Alice AI
**Referencia:** corrige y sustituye al informe preliminar v1 (19-12-2026), incluida su adenda de diversidad.
**Estado:** revisión documental correctiva. Sin implementación, sin pruebas de audio, sin gasto de cuota.
**Fecha de consulta de fuentes:** 2026-12-19 (todas las fuentes web citadas en la sección 13; las páginas se consultaron directamente el mismo día del informe).
**Detalle de cada corrección:** documento adjunto `ADENDA_CORRECCIONES_TECNICAS_V1.md`.

---

## 0. CONVENCIONES DE EVIDENCIA

Cada afirmación relevante lleva una etiqueta:

- **[DOC]** — confirmado por documentación oficial (MVSEP, papers, repositorios oficiales, fichas de pesos).
- **[DEV]** — afirmación del desarrollador o del equipo MVSEP en sus canales.
- **[3RD]** — fuente de terceros independiente (blogs técnicos, análisis comunitarios). Indicativa, no primaria.
- **[USER]** — evidencia de primera mano del usuario del proyecto (capturas de pantalla del desplegable y de la interfaz de MVSEP con su cuenta registrada).
- **[HIP]** — hipótesis o inferencia propia, explícitamente marcada como no verificada.
- **[TEST]** — pendiente de prueba auditiva o de verificación práctica por el proyecto.
- **[NC]** — no confirmado: no pude verificarlo con ninguna fuente disponible. No debe tratarse como hecho.

Regla operativa de esta versión: nada [HIP] o [TEST] se presenta como decisión aprobada, y nada [NC] se rellena con suposiciones.

---

## 1. CANDIDATOS PARA SDV

### 1.1 Familia Reverb Removal (noreverb)

**Qué es [DOC]:** algoritmo de MVSEP que elimina la reverberación de una pista o de cualquier stem. La página oficial de algoritmos lo describe como "set of different models to remove reverberation effect from music".

**Modelos y métricas publicadas [DOC]** (MVSEP, dos datasets de validación propios; SDR/bleedless/fullness/l1_freq):

| Modelo | Dataset 80 pistas (reverb en todos los stems) — SDR | Dataset 27 pistas (reverb solo vocal) — SDR |
|---|---|---|
| MVSep Team (2026.07, BSRoformer) | 7.87 | 9.81 |
| DeReverb stereo by anvuew (BSRoformer) | 4.28 | 8.80 |
| Reverb removal by anvuew v2 (MelRoformer) | 1.98 | 8.20 |
| Reverb removal by aufr33 y jarredou (MDX23C) | 4.81 | 6.18 |
| Reverb removal by anvuew (MelRoformer) | 1.86 | 6.63 |
| Reverb removal by anvuew (BSRoformer) | — | 6.67 |
| Reverb removal by Sucial (MelRoformer) | 0.67 | 4.88 |
| Reverb removal by Sucial v2 (MelRoformer) | 0.73 | 4.94 |
| Reverb removal by FoxJoy (MDX-B) | — | — |

MVSep Team (2026.07) es la mejor en ambos datasets según MVSEP [DOC]; aufr33+jarredou (MDX23C) actúa como modelo universal para todos los tipos de stem [DOC].

**Corrección importante respecto a v1 [DOC]:** la ficha oficial de Hugging Face de los modelos de Sucial (Dereverb-Echo_Mel_Band_Roformer) declara que estos modelos **también eliminan la mayor parte de las armonías (backings)** y entregan salidas tipo [dry, other], donde "other" contiene la reverberación/eco junto con los coros. Esto coincide con la anotación del usuario (stem C = "voces laterales con reverb"). Consecuencia para el proyecto: en material con coros relevantes (metal sinfónico), los modelos Sucial/anvuew no producen un "lead seco puro": mezclan la retirada de reverb con la retirada de coros. Debe tenerse en cuenta al interpretar sus salidas [DOC + interpretación del usuario, auditiva].

**Observación de métricas [HIP]:** los modelos Sucial muestran SDR bajo pero bleedless muy alto y fullness muy bajo en los datasets de MVSEP (p. ej., Sucial: 0.67/40.76/3.98 en el dataset de 80 pistas). Si la métrica "fullness" mide la porción retenida de la fuente objetivo, esto sugiere una eliminación agresiva. Es una lectura interpretativa de métricas publicadas, no una afirmación auditiva verificada.

**Rol como candidato SDV [TEST]:** Reverb Removal no genera un SDV por sí mismo: entrega el vocal *sin* reverb (noreverb) y, por resta con la mezcla, un residuo reverberante. Su valor para el proyecto es doble: (a) como comparador para estimar explícitamente el componente de reverb del vocal, y (b) como materia prima para reconstruir un SDV con reverb controlada. El uso concreto queda como hipótesis del proyecto.

### 1.2 DeEffect vocals by gilliaan

**Función documentada [DOC]** (noticias oficiales MVSEP, oct. 2026): "recupera un vocal líder seco y limpio de grabaciones procesadas: elimina reverb, delay/eco, dobles vocales y sangrado de back-vocals, suprimiendo simultáneamente el instrumental. Soporta efectos estéreo y mono. Optimizado para lead vocal; puede procesar back vocals si los canales se separan antes. También elimina bastante bien sonidos de público."

**Corrección de rol respecto a v1 [HIP]:** por su diseño, DeEffect produce un vocal *seco* y suprime el instrumental. Para un SDV cuya prioridad es conservar reverberación y espacialidad originales, DeEffect **no** es un productor de SDV natural: es un candidato para (a) extraer lead seco como referencia de verificación, (b) detectar dobles vocales y sangrado de coros, y (c) comparar cuánto material ambiental se pierde con distintos caminos. Mantenerlo como candidato auxiliar, no como generador principal del SDV.

### 1.3 BS Roformer 124 bands y variantes de fullness

**Existencia y métricas [DOC]:** BS Roformer 124 bands (ver. 2026.07) — SDR vocals 12.33 / instrumental 18.64 en Multisong, actual referencia superior del leaderboard de MVSEP. Variante "fullness duality (by becruily)": 12.25/18.47. Variante "becruily high instrum fullness 124 bands (SDR instrum: 18.47)". El modelo "sabe entregar varios niveles de fullness para vocal e instrumental, elegibles en el formulario" [DOC].

**Disponibilidad [USER + DOC, en conflicto]:**
- Captura del usuario (19:28, interfaz ES): el desplegable muestra "124 bands (SDR vocals: 12.33, SDR instrum: 18.64) [5 of 5 free runs left]" — es decir, cuota de 5 ejecuciones diarias para su cuenta registrada. [USER]
- Copias de las páginas oficiales a las que tengo acceso (noticias RU) aún declaran el modelo 124 bands como disponible temporalmente solo para usuarios de pago. [DOC]
- Conclusión operativa: el dato vigente para el proyecto es la evidencia de primera mano del usuario (5/día, por modelo limitado, según el propio usuario). La contradicción con las copias oficiales se declara abierta: mi acceso web puede estar desactualizado respecto de la interfaz real. [NC — conflicto documental registrado]
- Karaoke 124 bands: la página oficial RU lo declara explícitamente premium ("debido a sus altos requisitos computacionales, por ahora disponible solo para usuarios de pago"). [DOC] — distinto de la variante vocal.
- BS PolarFormer 124 bands: la captura del usuario (19:32) muestra el modelo **sin contador de cuota**. La ausencia de contador **no demuestra** que sea ilimitado. [NC] La pregunta de si comparte la cuota con otros modelos limitados tampoco está confirmada. [NC]

**Implicación práctica [HIP]:** la cuota limitada es el recurso más escaso del plan de pruebas; reservarla para pistas canónicas de validación y no para experimentación repetida.

### 1.4 Mel-Band Roformer (variantes)

**Familia [DOC]:** Mel-RoFormer (arXiv:2310.01809, ByteDance). En MVSEP: versión 2024.10 y una veintena de variantes de la comunidad (@aufr33+viperx, unwa, becruily, gabox, Kimberley Jensen, 2025.01), incluidas variantes con sesgos opuestos de fullness ("max vocals fullness" frente a "max instrum fullness", declaradas "noisy" en la página oficial de algoritmos) [DOC].

**Métricas en el leaderboard MVSEP [DOC]:** MelBand Roformer (ver. 2024.10): SDR vocals 11.28 / instrumental 17.59 (Multisong). La corrección de la comparativa con BS-Roformer se detalla en el punto D de la adenda; síntesis: la superioridad de Mel-Band sobre BS-Roformer está documentada **en los papers y para los modelos de aquella generación**; en el leaderboard actual de MVSEP, el checkpoint BS Roformer 2025.07 (11.89) supera al MelBand 2024.10 (11.28) en vocal. No se declara ganador perceptual: eso solo puede decidirlo la prueba auditiva del proyecto.

### 1.5 BS PolarFormer

**Separación de afirmaciones (corrección del punto B):**

1. **El método PoPE [DOC]:** "Polar Coordinate Positional Embedding" (Gopalakrishnan et al., arXiv:2509.10534, sep. 2025) es una mejora de RoPE que desacopla el contenido ("what") y la posición ("where") en la atención query-key. Sus resultados publicados corresponden a **modelado autorregresivo de secuencias** (música, genómica, lenguaje): pérdida/perplejidad, tareas de indexación y extrapolación de longitud cero-shot. **El paper de PoPE no es un paper de separación de fuentes musicales y no reporta métricas de SDR.**
2. **La implementación PolarFormer [DOC]:** es una versión de BS Roformer de ZFTurbo/MVSEP que usa PoPE como codificación posicional (release oficial "BS PolarFormer (Weights): Version of BS Roformer based on PoPE", v1.0.20, 22-mar). La descripción oficial de MVSEP: "usa embeddings basados en coordenadas polares, que funcionan bien con contextos largos; esta arquitectura usa segmentos más largos de las pistas musicales". Overlap 50% por defecto; 87.5% solo para usuarios de pago, con +0.02 SDR declarado por MVSEP [DOC].
3. **Resultados de la implementación [DOC + 3RD]:** el release de ZFTurbo publica métricas propias (MUSDB18 y Multisong, overlap 2; vocals SDR ≈ 8.8–11.1 según release/dataset). En el leaderboard de MVSEP: PolarFormer 62 bands SDR 11.75; PolarFormer 124 bands SDR 12.02 (vocals). Un análisis de terceros (abd3lraouf.dev) advierte que estas cifras provienen de datasets distintos y **no son comparables entre sí**: "12.10 contra 11.00 no dice cuál es mejor si están en tablas diferentes". [3RD]
4. **Hipótesis sobre colas de reverberación [HIP, degradada]:** en v1 se sugería que el contexto largo de PolarFormer ayudaría a conservar colas de reverb. No existe documentación que lo respalde; el argumento de "contexto largo" es de la descripción de MVSEP y se refiere a los segmentos de procesamiento, no a la reverberación. Se degrada expresamente a hipótesis sin evidencia, pendiente de prueba auditiva.

### 1.6 SubRoformer

**Actualización documental [DOC]:** SubRoformer ya tiene paper oficial: "SubRoformer: Subband Time-Domain Representation for Music Source Separation" (Wu, Ding, Smaragdis, Kong; arXiv:2611.08130, enviado 5-nov-2026). Arquitectura: módulo de subbandas (descompone la mezcla en señales localizadas en frecuencia a tasa reducida) + RoFormer residual con fusión gated que estima **máscaras complejas** específicas por fuente. Métricas: MUSDB18-HQ sin datos extra, 10.63 dB SDR medio (cuatro stems, modelos por objetivo); con 500 canciones extra y un solo modelo, 11.59 dB. Código y checkpoints en el repo oficial (ArchiMickey/SubRoformer), checkpoints en Hugging Face. En MVSEP existe "Sub Roformer (high fullness by becruily)" con métricas publicadas en la página de algoritmos [DOC], aunque la descripción de esa variante concreta es escasa [NC en detalles de la variante].

**Nota de relación [DOC]:** el propio paper declara que SubRoformer sigue el principio axial tiempo-banda de BS-RoFormer: es una **variante de la misma familia**, con representación subbanda tiempo-dominio distinta. No debe tratarse como familia ajena.

### 1.7 MDX23C y Demucs4 (diversidad fuera de la familia Roformer)

**MDX23C [DOC]:** dominio frecuencial (TFC-TDF v3, código kuielab), models del concurso SDX23. Métricas MVSEP: SDR vocals ~10.17 (checkpoint base), versiones HQ posteriores en la página de algoritmos.
**Demucs4 HT [DOC]:** dominio de forma de onda (Meta). Mejor documentado para bass/drums/other según MVSEP ("best for bass/drums/other separation" para Demucs4 HT).
**Valor para el proyecto [HIP]:** son las dos corrientes de comparación con historial de uso en ensambles oficiales (el ensamble 2023.09 de MVSEP combinaba UVR-MDX-NET + Demucs4 + MDX23C + VitLarge23; el sistema 2º clasificado de SDX23 de ZFTurbo combinaba Demucs4 y MDX). Su complementariedad con Roformer tiene respaldo empírico indirecto (los ensambles oficiales los incluyen), no evidencia de independencia de errores.

### 1.8 Auxiliares especializados

- **Choir/SATB y Lead/Back vocals [DOC]:** sección "Backing vocals (lead/back vocals)" con modelos gabox (SDR 9.67), combinado gabox+aufr33/viperx (9.85), SCNet XL IHF de becruily, BS Roformer 124 bands de MVSep Team (10.77, premium). Opción "Extract vocals first" documentada.
- **Denoise (BS/Mel Roformer, SCNet) [DOC]:** para limpieza previa en material antiguo o con ruido de transporte.
- **Aspiración [DOC]:** separación de aspiraciones del vocal; aplicable solo al componente vocal.
- Todos: existencia y función documentadas; su eficacia sobre los SDV/SDI del proyecto es [TEST].

---

## 2. CANDIDATOS PARA SDI

### 2.1 Instrumental por resta de fase (vocal subtraction)

**Práctica oficial [DOC]:** MVSEP mantiene el algoritmo "Instrumental (vocal subtraction)": reconstruye el instrumental invirtiendo la polaridad del vocal y restándolo de la mezcla; "el resultado conserva la fase de la mezcla original; transitorios más limpios que el instrumental directo del modelo".
**Artefactos reconocidos [DOC]:** el algoritmo "Clean Inverted Vocals" existe precisamente para limpiar los artefactos de las restas por inversión de fase (pixels/blur de MP3, crackle, clipping). bsroformer_cleaninvert (gilliaan) es la versión más nueva; el propio desarrollador recomienda encadenar ("big beta 5e" primero, limpieza después). Mel-Roformer invert-clean (becruily) es la anterior.
**Corrección de validez (punto A) [HIP/TEST]:** en v1 se afirmó que los stems de una misma ejecución tienen "alineación garantizada". No hay documentación oficial que garantice nada. Lo defendible es:

- Los stems de **una misma ejecución** comparten pipeline, formato y sample rate de salida; es *razonable* esperar consistencia interna entre ellos. [HIP — expectativa razonable, no garantía documentada]
- La alineación exacta (número de muestras, inicio temporal, correspondencia por canal) **debe verificarse** antes de cualquier suma o resta. Protocolo mínimo de verificación [TEST]: (1) comparar longitud en muestras de cada stem; (2) verificar sample rate y canales idénticos; (3) realizar un test de nulidad por canal: sumar los stems que deberían recomponer la mezcla y comparar contra el mix original (energía residual y correlación); (4) comprobar ausencia de desplazamiento temporal (retardo de muestras).
- Riesgos documentados de la cadena: la opción "Resample (input is not 44.1 kHz)" existe en la interfaz de salida; si el original no es 44.1 kHz y no se usa "Match Initial Rate", los stems salen re-muestreados y **no** coincidirán muestralmente con el archivo original (sí entre sí, si provienen de la misma ejecución) [DOC — opciones de formato; HIP — consecuencia]. Cualquier conversión intermedia con herramientas externas (transcodificación a MP3, re-codificación con fades, cambios de gain) puede romper la identidad; la resta debe hacerse en las descargas directas sin re-procesar.

### 2.2 MVSep Karaoke

**Comportamiento oficial [DOC]:** "separa el vocal líder dejando los coros junto al instrumental, y entrega además el vocal líder aislado como archivo aparte". La sección ofrece también la opción "Extract vocals first", que deja los backings en un archivo separado [DOC].
**Modelos y métricas [DOC]:** gabox (SDR lead 9.67); combinado gabox+aufr33/viperx (9.85); SCNet XL IHF de becruily; BS Roformer 124 bands de MVSep Team (10.77 — **premium**, documentado). En la variante "124 bands", MVSEP declara fullness configurable "de fábrica" [DOC].
**Rol como candidato SDI [TEST]:** el stem instrumental de Karaoke (instrum-only) es un candidato directo; su ventaja potencial frente al instrumental estándar es la menor contaminación de coros, lo que coincide con la prioridad del proyecto de conservar los coros en el lado correcto de la separación.

### 2.3 Instrumentos especializados

- **DrumSep (4–10 stems: kick, snare, cymbals, toms, ride, hh, crash) [DOC]:** modelos MelBand Roformer (mejor kick 18.67), SCNet XL, MDX23C, HDemucs; nuevo BS Roformer de jarredou (5 stems). Pipeline oficial de ejemplo: extraer primero los drums con el mejor modelo MVSep y luego subdividir con DrumSep [DOC] — evidencia de cascadas de dos pasos respaldada por el propio equipo MVSEP.
- **MVSep Bass (SCNet XL, SDR 13.81; ensamble 14.07) [DOC]**; instrumentos por familia (strings, guitarra, piano, saxofón, etc.) con SDR publicados [DOC].
- **DTTNet y Mega 53 Stems [DOC]:** el modelo multistem entrega solo los instrumentos detectados; MVSEP recomienda usarlo para *detectar* el conjunto de stems y extraerlos después con modelos especializados, que dan mejor resultado individual [DOC — recomendación oficial].
- **Eficacia sobre nuestro material [TEST]:** ninguna de estas ventajas está medida en las pistas de referencia del proyecto.

---

## 3. MODELOS DE USO GENERAL

- **DeEffect vocals by gilliaan [DOC]:** ver 1.2 (también elimina ruido de público).
- **Denoise BS/Mel Roformer, SCNet [DOC]:** preprocesamiento.
- **Crowd removal (BS Roformer, SDR crowd 7.21) [DOC]:** ambientes/público.
- **Stereoize / De-duality / SpatialFormer (gilliaan) [DOC]:** utilidades de imagen estéreo; relevancia por confirmar en el proyecto [NC].
- **Panorama externo (referencia de terceros, sin integración actual) [3RD]:** plataformas de pago (Moises, AudioShake, LALAL.AI) y modelos externos (SAM Audio de Meta, XLANCE-MSR ganador del MSR Challenge 2025, SonicMaster, DeFormer). Ninguno integrable hoy en el flujo MVSEP gratuito; se listan solo como horizonte. No se recomienda su uso por ahora.

---

## 4. PROBLEMAS PREVISTOS Y SOLUCIONES CANDIDATAS [HIP/TEST salvo indicación]

| Problema | Solución candidata | Nivel |
|---|---|---|
| Coros absorben reverb en los modelos de dereverb | Interpretar stems dry/other de Sucial/anvuew como "lead seco" y "coros+reverb"; no como vocal completo | DOC (función) + TEST (audio) |
| Artefactos de resta por inversión de fase | Clean Inverted Vocals (gilliaan / becruily) — existentes para exactamente este problema | DOC |
| Reverb eliminada donde debía conservarse | Reconstrucción del SDV con el residuo reverberante (mezcla − noreverb) en vez de aceptar el vocal seco | HIP |
| Contaminación vocal en SDI | Karaoke (lead/back) y/o resta de fase con verificación previa de alineación | DOC (función) + TEST |
| Pérdida de transitorios | Usar instrumental por resta (fase de la mezcla) como comparador del instrumental directo del modelo | DOC (fundamento) + TEST |
| Dobles vocales / sangrado de coros en SDV | DeEffect como detector/limpiador dirigido, no como SDV completo | DOC (función) + HIP (rol) |

---

## 5. PÉRDIDAS ESPERADAS Y RIESGOS [HIP/TEST]

| Pérdida / riesgo | Modelos implicados | Mitigación candidata |
|---|---|---|
| Voz seca sin ambiente (contra la prioridad 4 del SDV) | Reverb Removal, DeEffect (por diseño) | Reconstrucción con residuo; solo usar seco como referencia |
| Coros destruidos junto con la reverb | Sucial, anvuew (documentado) | Guardar el stem "other" antes de decidir; comparar con Karaoke |
| Artefactos de gating en colas | Modelos Roformer en general (comportamiento no documentado por modelo) | Prueba auditiva dirigida a colas; robustez en el consenso |
| Re-muestreo accidental de la mezcla | Opción Resample / Match Initial Rate | Fijar formato de salida coherente antes de las ejecuciones |
| Cuota limitada agotada en pruebas triviales | 124 bands y modelos limitados nuevos | Protocolo de pistas canónicas antes de experimentar |

---

## 6. COMPATIBILIDAD Y CUOTAS

**Plan gratuito, datos oficiales [DOC]** (página de planes, consultada 2026-12-19): sin registro: MP3 únicamente, 50 separaciones/día, 10 min por archivo, 100 MB, 1 trabajo concurrente. Registrado gratuito: además WAV 16-bit y FLAC 16-bit, m4a; API limitada. Premium (créditos, sin suscripción): WAV 32-bit float y FLAC 24-bit, 100 min, 1000 MB, trabajos simultáneos sin límite, prioridad en cola, API completa, procesamiento por lotes. "Ensemble models and some options cost more" [DOC]. Formatos WAV/FLAC 16-bit solo para registrados.

**Evidencia de primera mano [USER]:** cuota de 5 ejecuciones/día en BS Roformer 124 bands (captura con contador). Declaración del usuario: todos los modelos limitados nuevos cuentan con 5 procesos diarios. [NC — no verificable externamente; el contador de PolarFormer 124 no aparecía en la captura, lo que no prueba nada]

**Inferencia local [HIP]:** ejecutar Roformers en CPU de móvil (Android/Termux) es en la práctica impracticable en tiempos razonables; no hay verificación propia. La vía práctica sigue siendo MVSEP web; lo local se reserva para operaciones algebraicas y verificaciones de alineación, que sí son factibles en un móvil.

---

## 7. ESTRATEGIAS DE USO (EXPLORATORIAS)

**E1 — Separación directa de referencia [TEST]:** BS Roformer 2025.07 (ancla ilimitada) y 124 bands (ancla limitada) sobre las pistas canónicas del proyecto. Define el techo de calidad.

**E2 — Extracción con preservación ambiental [HIP]:** Reconstruir SDV combinando noreverb (lead seco) + residuo reverberante, comparando contra el vocal directo. Debe decidirlo la escucha: si el residuo reintroduce artefactos, esta vía se descarta.

**E3 — Lead/back explícito [DOC funcional + TEST]:** Karaoke con "Extract vocals first" para conservar coros en SDI con menos contaminación, y lead vocal aislado como candidato SDV alternativo.

**E4 — Comparadores especializados [HIP]:** DeEffect (lead seco de referencia), denoise/aspiración según material.

**E5 — Consenso (reporte anterior) [HIP]:** la propuesta de consenso robusto adaptativo permanece como marco exploratorio; esta revisión no la modifica ni la autoriza.

Ninguna estrategia está aprobada: la decisión corresponde a Cris y al usuario.

---

## 8. RIESGOS GENERALES

1. **Confusión entre "más seco" y "más fiel" [prioridad del proyecto]:** ninguna métrica SDR mide conservación de espacialidad; el dry acapella de un dereverb puede puntuar bien y aún así destruir la información que el proyecto quiere conservar. La escucha decide. [principio del proyecto]
2. **Errores correlacionados intra-familia:** todas las variantes Roformer comparten tronco; sus errores pueden correlacionarse. No hay evidencia publicada de independencia. [HIP]
3. **Datasets no comparables:** los SDR de papers, de releases de ZFTurbo y del leaderboard MVSEP provienen de protocolos distintos (MUSDB18-HQ median, Multisong global, Synth). Solo las comparaciones dentro de una misma tabla son válidas. [DOC + 3RD]
4. **Cuota y formatos:** el plan gratuito limita a WAV/FLAC 16-bit; las cadenas de operaciones deben planificarse para no degradar más del necesario (ver punto E en la adenda).
5. **Caja cerrada de MVSEP:** los ensambles oficiales y algunos pipelines internos no publican su implementación; no se puede asumir cómo combinan los modelos. [NC]

---

## 9. ESTADO DE LAS HIPÓTESIS (CORREGIDO)

- **H1 (Reverb Removal como base del SDV con reverb restituible):** se **mantiente como hipótesis**. Lo documentado: función de los modelos, métricas de validación, eliminación de armonías por Sucial/anvuew. Lo pendiente: si la reconstrucción lead seco + residuo produce un SDV aceptable auditivamente. No confirmada.
- **H2 (Karaoke mejora el SDI en material con coros):** hipótesis plausible: la función documentada (coros junto al instrumental, lead aparte) encaja con las prioridades del proyecto. Eficacia no medida. No confirmada.
- **H3 (modelos especializados pueden reparar defectos de nuestros SDV/SDI) — CORREGIDA:** v1 la daba por confirmada; eso era un error. Lo confirmado es la **existencia y función documentada** de los modelos especializados (dereverb, de-effect, karaoke, instrumentos, SATB). La ventaja potencial es razonable por diseño; la eficacia real sobre las pistas del proyecto es **desconocida y pendiente de prueba**. Estado: existencia [DOC], ventaja [HIP], eficacia [TEST].
- **H4 (cadenas separadas SDV/SDI en vez de una sola cadena):** sigue siendo recomendación preliminar apoyada por la práctica oficial de cascadas (ADTOF: drums primero, subdivisión después), sin pruebas en nuestro material.

---

## 10. RECOMENDACIONES — CANDIDATOS DE INVESTIGACIÓN (SIN GANADORES)

Estas son líneas de exploración ordenadas por prioridad de prueba, **no decisiones aprobadas**. La selección final corresponde a Cris y al usuario.

**Candidatos a prueba auditiva temprana (por evidencia documental y encaje con prioridades):**
1. **MVSep Team (2026.07, BSRoformer) en Reverb Removal** — el mejor en ambos datasets de validación oficiales [DOC]; universal (cualquier stem) [DOC].
2. **DeEffect vocals (gilliaan)** — función única documentada (reverb+eco+dobles+sangrado de backs); útil como comparador aunque no como SDV completo [DOC + HIP de rol].
3. **MVSep Karaoke (modelos gratuitos) con Extract vocals first** — función documentada alineada con la prioridad de conservar coros en SDI [DOC]; los 124 bands de karaoke quedan fuera por ser premium [DOC].
4. **BS Roformer 2025.07 y MelBand 2024.10 como anclas de referencia** — checkpoints documentados y gratuitos [DOC].
5. **BS Roformer 124 bands como validación de techo** — respetando la cuota de 5/día [USER].

**Candidatos que requieren más investigación documental antes de probar:**
- **BS PolarFormer:** la implementación es real y tiene métricas, pero las comparativas de terceros son limitadas y los datasets no son comparables; falta caracterizar su comportamiento real en segmentos largos. [NC parcial]
- **SubRoformer:** paper oficial sólido (nov. 2026), pero muy reciente; la variante MVSEP ("Sub Roformer high fullness by becruily") tiene descripción escasa. Documentar la variante concreta antes de gastar cuota. [NC parcial]
- **`anvuew_v2_mt_3` y `sucial_mt_4`:** siguen sin documentación pública localizable con esos nombres exactos. Permanecen [NC] hasta inspección del desplegable del usuario. [NC]
- **Stereoize / SpatialFormer / De-duality:** función documentada, relevancia para el proyecto sin determinar. [NC]

---

## 11. DIVERSIDAD ARQUITECTÓNICA — TAXONOMÍA CORREGIDA

**Corrección central:** los seis pares pedidos en el encargo (BS+Mel, BS+Polar, BS+Sub, Mel+Polar, Mel+Sub, Polar+Sub) son **todas combinaciones dentro de la superfamilia Roformer**. La diversidad entre ellos es de **representación** (esquema de band-split: bandas no solapadas vs. Mel solapadas vs. subbandas tiempo-dominio; codificación posicional: RoPE vs. PoPE), no de familia arquitectónica. Documentado [DOC]:

- BS-Roformer y Mel-RoFormer comparten tronco RoFormer+RoPE (el paper de Mel-RoFormer describe su propia partición como modificación del band-split de BS).
- PolarFormer = BS-Roformer con PoPE (release oficial).
- SubRoformer "sigue el principio axial tiempo-banda de BS-RoFormer" (paper).
- La diversidad arquitectónica real está fuera de la familia: SCNet (sparse compression), MDX23C (TFC-TDF), Demucs (waveform).

**Matriz de diversidad (corregida):**

| Par | Nivel de diferencia | Evidencia de comportamiento diferente | Complementariedad |
|---|---|---|---|
| BS + Mel | Representación (band-split vs. Mel-band) | Paper: Mel gana en vocals/drums/other, pierde en bass [DOC] | Plausible, parcialmente documentada |
| BS + Polar | Codificación posicional (RoPE vs. PoPE) | Métricas propias publicadas; comparación cruzada limitada [DOC+3RD] | Hipotética |
| BS + Sub | Representación (subbanda tiempo-dominio, máscaras complejas) | Paper: SOTA multi-stem single-model 11.59 [DOC] | Hipotética |
| Mel + Polar | Representación + codificación | Sin comparación directa publicada [NC] | Hipotética |
| Mel + Sub | Representación | Sin comparación directa publicada [NC] | Hipotética |
| Polar + Sub | Representación + codificación | Sin comparación directa publicada [NC] | Hipotética |

**Principios que se mantienen [DOC/HIP]:**
- La existencia de los ensambles oficiales de MVSEP (2023.09: MDX+Demucs+MDX23C+VitLarge; 2025.06: BS×2 + MelBand ft + SCNet XL IHF) es la evidencia práctica más sólida de que combinar corrientes distintas mejora resultados; nótese que el ensamble 2025.06 incluye **dos checkpoints de BS Roformer**, lo que sugiere que incluso checkpoints de la misma arquitectura aportan algo. No prueba independencia de errores. [DOC + HIP]
- El paper de ensamble (arXiv:2410.20773) reporta que el ensamble supera consistentemente a los modelos individuales. [DOC]
- No se afirma en ningún caso que dos arquitecturas tengan errores independientes por ser distintas; esa independencia solo puede establecerse empíricamente con las pistas del proyecto. [principio del encargo]

---

## 12. CONCLUSIÓN

**Candidatos que merecen pasar a pruebas auditivas (por trazabilidad documental y encaje con las prioridades perceptuales):**
1. Reverb Removal MVSep Team (2026.07) — mejor métrica documentada en ambos datasets de validación; universal.
2. DeEffect vocals (gilliaan) — función única; como comparador y detector de dobles/sangrado, no como SDV completo.
3. MVSep Karaoke (gratuito) con "Extract vocals first" — alineado con la prioridad de conservar coros en SDI.
4. BS Roformer 2025.07 y MelBand 2024.10 — anclas de referencia gratuitas.
5. BS Roformer 124 bands — validación de techo, respetando la cuota.

**Candidatos que requieren más investigación documental antes de gastar recursos:**
- PolarFormer (comparativas de terceros limitadas; datasets no comparables).
- SubRoformer MVSEP (variante concreta poco descrita; paper muy reciente).
- Los modelos MT (`anvuew_v2_mt_3`, `sucial_mt_4`) — sin documentación localizable; requieren inspección del desplegable del usuario.
- Disponibilidad exacta (cuota/premium) de fullness duality y otras variantes 124 bands.

La decisión de continuar, implementar o probar modelos corresponde a Cris y al usuario.

---

## 13. FUENTES (consultadas 2026-12-19)

- MVSEP — página de algoritmos (descripciones oficiales, tablas de métricas, ensambles): https://mvsep.com/en/algorithms
- MVSEP — página de planes (límites del plan free, formatos, créditos): https://mvsep.com/en/plans
- MVSEP — portada y noticias (DeEffect, Reverb Removal con datasets de validación, Karaoke, PolarFormer, 124 bands premium): https://mvsep.com/ · https://mvsep.com/ru/news
- PoPE (paper original del método): Gopalakrishnan et al., arXiv:2509.10534 — https://arxiv.org/abs/2509.10534
- Mel-Band RoFormer (paper): arXiv:2310.01809 — https://arxiv.org/abs/2310.01809
- BS-RoFormer (paper): arXiv:2309.02612 — https://arxiv.org/abs/2309.02612
- SubRoformer (paper y repo oficial): arXiv:2611.08130 — https://arxiv.org/abs/2611.08130 · https://github.com/ArchiMickey/SubRoformer
- ZFTurbo/Music-Source-Separation-Training — releases con pesos y métricas (BS PolarFormer, SubRoformer, SCNet XL IHF, MDX23C, Demucs): https://github.com/ZFTurbo/Music-Source-Separation-Training/releases · docs/pretrained_models.md
- Sound Demixing Challenge 2023 (paper del concurso; ensambles y métricas): https://transactions.ismir.net/articles/10.5334/tismir.171
- Ensamble de separación (arXiv:2410.20773): https://arxiv.org/abs/2410.20773
- Análisis de terceros sobre comparabilidad de SDR y PolarFormer: https://abd3lraouf.dev/writing/bs-roformer-viperx-1296-uvr5-vocal-models/
- UVR (créditos de arquitecturas y autores de modelos): https://github.com/Anjok07/ultimatevocalremovergui
- Evidencia de primera mano del usuario: dos capturas de la interfaz MVSEP (BS Roformer 124 bands con "[5 of 5 free runs left]"; BS PolarFormer 124 bands sin contador), 2026-12-19.
