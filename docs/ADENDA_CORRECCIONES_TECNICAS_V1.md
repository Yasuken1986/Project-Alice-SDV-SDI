# ADENDA — CORRECCIONES TÉCNICAS V1

**Proyecto:** SDV-SDI_SGM — Nueva línea de investigación
**Dirección técnica:** Cris (ChatGPT) · **Investigación:** Alice AI
**Referencia:** INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md (corregido) — revisión del informe preliminar del 19-12-2026
**Fecha de elaboración:** 2026-12-19
**Niveles de evidencia:** DOC (documentación oficial MVSEP) · DEV (desarrollador/repos oficiales) · 3RD (terceros) · USER (observación de primera mano del usuario, capturas) · HIP (hipótesis propia) · TEST (pendiente de prueba auditiva) · NC (no confirmado)

---

## 1. Resumen de la revisión

Esta adenda resume las correcciones aplicadas en la versión V2 del informe preliminar. Formato por punto: **Afirmación original → Corrección → Fuente → Nivel**. Las afirmaciones que se mantienen se listan en la sección 3; las pendientes de verificación, en la sección 5.

---

## 2. Correcciones por punto del encargo

### Punto A — Alineación de stems y validez algebraica

| Campo | Contenido |
|---|---|
| **Afirmación original (v1)** | "Los stems de una misma ejecución tienen alineación garantizada; las restas M − X solo son válidas si comparten longitud, sample rate y alineación muestral — lo cual cumple una misma ejecución". |
| **Corrección (v2)** | La documentación oficial de MVSEP **no declara ninguna garantía de alineación** entre stems de una misma ejecución. La coincidencia se reclasifica como **expectativa razonable** (mismo pipeline de salida), no como garantía. Se añadió protocolo de verificación obligatorio antes de cualquier resta: (1) igual número de muestras, (2) igual sample rate, (3) test de nulidad por canal (resta debe ser silencio en tramos donde ambos stems deberían coincidir), (4) verificación de desfase muestral. |
| **Riesgo añadido** | La opción de re-muestreo de la interfaz (documentada en noticias de oct. 2026 como "Match Initial Rate") puede alterar sample rate o longitud si se activa; cualquier conversión de formato posterior (p. ej. re-codificación a MP3) puede romper la alineación. |
| **Fuente** | Documentación MVSEP (página de algoritmos, noticias 69 de oct. 2026). |
| **Nivel** | DOC para la existencia de la opción de re-muestreo. HIP/TEST para el resto: la alineación real debe **verificarse empíricamente** antes de restar. La afirmación de garantía se RETIRA. |

### Punto B — PolarFormer y PoPE

| Campo | Contenido |
|---|---|
| **Afirmación original (v1)** | Se atribuyeron a PolarFormer "segmentos largos / contexto extendido / posible mejor conservación de colas de reverberación", apoyándose en el paper de PoPE. |
| **Corrección (v2)** | **PoPE (arXiv:2509.10534) es un método de codificación posicional para modelado autorregresivo, no un paper de separación musical.** PolarFormer es la implementación de la familia BS Roformer con esos embeddings posicionales, publicada vía repos MSST/ZFTurbo y desplegada en MVSEP. Resultado publicable confirmado: presencia en el leaderboard synth de MVSEP con SDR 14.03 (posición de mayo 2026). Las hipótesis sobre colas de reverb y contexto largo quedan **degradadas a HIP sin evidencia**: ningún resultado de PoPE se traslada automáticamente al rendimiento de separación. |
| **Separación exigida** | (1) PoPE = método de codificación posicional [DOC, arXiv]. (2) PolarFormer = implementación concreta para separación [DEV/DOC, repos MSST + página MVSEP]. (3) Resultados = solo los del leaderboard MVSEP [DOC]. (4) Contexto largo y colas = hipótesis sin evidencia [HIP]. |
| **Fuente** | arXiv:2509.10534 (PoPE); repos ZFTurbo/Music-Source-Separation-Training; mvsep.com/en/algorithms y leaderboard synth. |
| **Nivel** | DOC para (1)-(3); HIP para (4). La atribución cruzada de resultados se RETIRA. |

### Punto C — Cuotas y disponibilidad MVSEP

| Afirmación | Estado | Nivel |
|---|---|---|
| Plan gratuito: 50 separaciones/día, máx. 10 min, WAV 16-bit, 1 trabajo concurrente | Se MANTIENE (página oficial de planes) | DOC |
| BS Roformer 124 bands: gratuito con cuota de ~5 ejecuciones/día para cuenta registrada | Se MANTIENE como dato operativo: confirmado por captura del desplegable ("[5 of 5 free runs left]", 19:28) | USER |
| BS PolarFormer 124 bands: "sin cuota / ilimitado" | **RECLASIFICADO A NO CONFIRMADO.** La ausencia de contador visible en la captura (19:32) NO demuestra ausencia de cuota | NC (USER incompleto) |
| Cuota compartida entre todos los modelos limitados nuevos | **NO CONFIRMADA.** Basada en la declaración del usuario; requiere prueba empírica (gastar un uso y observar si bajan otros contadores) | NC |
| Karaoke 124 bands: premium | Se MANTIENE según página oficial | DOC |
| Otras variantes (fullness duality, etc.): "por confirmar" | Se MANTIENEN como NC hasta inspección del desplegable | NC |

**Nota de coherencia:** las páginas oficiales consultadas mostraban aún el texto "temporalmente disponible solo para usuarios de pago" para 124 bands; la captura del usuario demuestra política vigente distinta. Se documenta la discrepancia y se da prioridad a la evidencia directa del usuario, con la marca USER y la fecha de captura.

### Punto D — BS-Roformer vs Mel-Band Roformer

| Campo | Contenido |
|---|---|
| **Afirmación original (v1)** | "Mel-Band tiene la mejor relación calidad/coste". |
| **Corrección (v2)** | Afirmación **retirada como declaración general**. Separación obligatoria: (1) resultados de papers originales: obtenidos en los datasets y protocolos de cada paper (BS-RoFormer arXiv:2309.02612; Mel-Band arXiv:2310.01809) — no directamente comparables entre sí ni con el proyecto; (2) resultados de checkpoints: valores del leaderboard oficial MVSEP, tomados sobre datasets concretos de validación de MVSEP (p. ej. BS Roformer 2025.07: SDR vocals 14.58 / instr. 14.29 en synth; MelBand 2024.10: 13.89/13.59 en multisong — **datasets distintos, comparación indirecta**); (3) ventajas por stem: las variantes MelBand de @aufr33+viperx (guitar/other) y las de fullness tienen sesgos declarados, pero son propiedades de checkpoints, no del paper; (4) **no existe comparación perceptual controlada en las pistas de referencia del proyecto** — no se declara ganador. |
| **Fuente** | Papers (arXiv), leaderboard MVSEP, página de algoritmos. |
| **Nivel** | DOC para los números citados y su procedencia; HIP/TEST para cualquier conclusión de preferencia perceptual. |

### Punto E — Cuantización WAV 16-bit

| Campo | Contenido |
|---|---|
| **Afirmación original (v1)** | "El error de cuantización (~−96 dB) es inaudible frente a los errores de modelo (SDR ~12 dB)". |
| **Corrección (v2)** | Matizada: (1) resolución teórica de 16 bits ≈ 96 dB de rango dinámico para señal a escala completa [DOC, estándar PCM]; (2) en operaciones sucesivas de suma/resta el error de cuantización se acumula con cada operación, aunque sigue siendo órdenes de magnitud menor que el error típico de separación; (3) **distinción añadida**: la cuantización individual de cada stem introduce dithering/ruido independiente por stem, mientras que la mezcla reconstruida de stems cuantizados hereda la combinación de esos errores — distinto de cuantizar una sola vez la mezcla final; (4) **no debe suponerse inaudibilidad general**: en pasajes de silencio o colas donde el error de modelo es muy pequeño, el ruido de cuantización puede relativamente predominar. |
| **Recomendación operativa (mantenida)** | Trabajar en flotante durante toda la cadena de restas y cuantizar **una sola vez** al final; evitar re-codificaciones intermedias. Riesgo real identificado para las restas: clipping por suma de amplitudes, no la cuantización. |
| **Fuente** | Teoría estándar de audio digital (PCM 16-bit); ninguna fuente externa adicional necesaria. |
| **Nivel** | DOC para la teoría; TEST para la percepción real en material del proyecto. |

### Punto F — Complementariedad arquitectónica

**Corrección estructural aplicada:** los seis pares solicitados (BS+Mel, BS+Polar, BS+Sub, Mel+Polar, Mel+Sub, Polar+Sub) son **todas combinaciones intra-familia Roformer**: comparten el núcleo transformer con RoPE y difieren en la partición espectral (band-split, Mel-bands) o en la codificación posicional (PoPE). Eso es una **diferencia de representación/metodología (nivel 2)**, no una diferencia de familia arquitectónica (nivel 1).

| Par | Diferencia demostrada | Evidencia de comportamiento diferente | Complementariedad |
|---|---|---|---|
| BS + Mel-Band | Metodológica: partición de bandas distinta (nivel 2) | Ninguna publicada que demuestre independencia de errores | HIP — con un dato a favor: el ensemble oficial MVSEP (BS + MelBand + SCNet XL IHF) reporta ganancia de SDR frente a los modelos individuales [DOC]. Es la ÚNICA evidencia publicada de que combinar familias mejora resultados |
| BS + Polar | Metodológica: embeddings posicionales PoPE (nivel 2) | Ambos en leaderboard con SDR cercanos pero distintos (14.58 vs 14.03) [DOC] | HIP — aún más conservadora que BS+Mel por mayor proximidad |
| BS + Sub / Mel + Sub | Metodológica: SubRoformer usa subbandas (paper nov. 2026, muy reciente) | Sin comparaciones publicadas verificadas | HIP — requiere investigación documental adicional |
| Mel + Polar / Polar + Sub | Metodológica intra-familia | — | HIP |
| SCNet, MDX, Demucs (referencia de contraste) | **Arquitectónica real (nivel 1):** convolucional/dominio frecuencial MDX, waveform Demucs, SCNet distinta de ambas | Demucs documentado oficialmente como "muy diferente de MDX23C, útil para ensembles" [DOC] | Mayor base documentada, pero el efecto real en pistas del proyecto sigue siendo TEST |

**Regla corregida:** no afirmar independencia de errores solo porque dos arquitecturas sean diferentes. La diversidad de familias es necesaria pero no suficiente; la evidencia de complementariedad efectiva solo puede venir de pruebas empíricas (TEST) o de ensambles publicados (DOC, caso único: ensemble MVSEP).

### Punto G — Modelos especializados y estado de H3

| Campo | Contenido |
|---|---|
| **Afirmación original (v1)** | H3 (los modelos especializados pueden reparar defectos de SDV/SDI) "confirmada estructuralmente". |
| **Corrección (v2)** | **RECLASIFICADA.** La existencia documentada de modelos especializados (Choir/SATB, DeEffect, dereverb, instrumentos por familia) demuestra solo su **existencia y función documentadas** [DOC]. La **ventaja potencial** es una hipótesis razonable [HIP]. La **eficacia real para reparar defectos concretos de nuestros SDV/SDI** está pendiente de pruebas con las pistas del proyecto [TEST]. H3 NO se considera confirmada. |
| **Fuente** | Página de algoritmos MVSEP; fichas HF de Sucial, gilliaan, anvuew. |
| **Nivel** | DOC para existencia/función; HIP para ventaja; TEST para eficacia. |

---

## 3. Afirmaciones que se MANTIENEN (con su evidencia)

- Catálogo de algoritmos y stems de Reverb Removal, Karaoke, DeEffect, denoise, crowd removal (página oficial MVSEP) — DOC.
- Lista de modelos y métricas de validación de Reverb Removal (MVSep Team 2026.07: SDR 7.87/9.81 en validación de 80 pistas) — DOC (noticias MVSEP).
- Advertencia de los modelos de Sucial/anvuew: eliminan también la mayor parte de las armonías junto con la reverb; salidas dry/other — DOC/DEV (fichas HF).
- Comportamiento oficial de MVSep Karaoke (backings con instrumental; lead aislado como archivo aparte; opción "Extract vocals first") — DOC.
- La resta por inversión de fase es práctica oficial en MVSEP ("Instrumental (vocal subtraction)") y el algoritmo "Clean Inverted Vocals" evidencia un problema de artefactos reconocido — DOC.
- Límites del plan gratuito (50/día, 10 min, WAV 16-bit) — DOC.
- Cuota de 5/día del BS Roformer 124 bands — USER (captura 19:28).
- Métricas del desplegable coincidentes con el leaderboard (12.33/18.64) — USER + DOC.
- Marco teórico del consenso (Jaureguiberry et al., Huber, Tukey, Weiszfeld, IRLS) y resultados de la simulación propia — DOC (papers) + resultados internos de simulación (reproducibles).
- Prioridades perceptuales del proyecto (sección 4 del encargo) incorporadas íntegras en la V2, con el matiz añadido: **una señal más seca no es una señal más fiel**.

## 4. Afirmaciones MATIZADAS

- "Mel-Band mejor calidad/coste" → sin ganador declarado; comparaciones entre datasets distintos son indirectas (punto D).
- "Error de cuantización irrelevante" → marginal frente al error de modelo, pero no inaudible en general; protocolo float + cuantización única (punto E).
- "Complementariedad de las 7 familias" → degradada: solo la intra-Roformer tiene una diferencia metodológica clara; la evidencia empírica de ganancia por combinación existe únicamente para el ensemble oficial MVSEP (punto F).
- "Reverb Removal como candidato principal para SDV" → se mantiene como **candidato exploratorio**, no como decisión aprobada; con la advertencia DOC sobre eliminación de armonías en algunos modelos de la familia.
- Todas las recomendaciones preliminares (Reverb Removal, DeEffect, Karaoke, resta de fase, observadores arquitectónicos, Choir/SATB, modelos instrumentales) se conservan **exclusivamente como candidatos de investigación**; ninguna está aprobada ni seleccionada como ganadora. No se diseñó cadena definitiva.
- Cascadas de dos pasos: la evidencia oficial a favor (documentación MVSEP) se mantiene, pero se acota: no es evidencia para cascadas más largas.

## 5. Pendientes de verificación (NO CONFIRMADO / TEST)

1. **Cuota real de BS PolarFormer 124 bands** — inspección del desplegable del usuario o prueba empírica. [NC]
2. **Cuota compartida vs independiente** entre modelos limitados — prueba empírica. [NC]
3. **Estado free/premium de las variantes fullness duality y Karaoke 124 bands** — desplegable del usuario. [NC]
4. **Función real de `anvuew_v2_mt_3` y `sucial_mt_4`** — nombres internos no documentados públicamente; requiere copia de los nombres/stems del desplegable. [NC]
5. **Alineación real de stems de una misma ejecución** — protocolo de verificación (Parte A) antes de la primera resta. [TEST]
6. **Eficacia de los modelos especializados sobre pistas del proyecto** — pruebas auditivas pendientes. [TEST]
7. **Comparación perceptual BS vs Mel-Band en las pistas de referencia** — pendiente. [TEST]
8. **SubRoformer**: documentación detallada (paper nov. 2026, muy reciente) incompleta en lo consultado. [NC]
9. **Comportamiento del ensemble interno de MVSEP** (caja cerrada) y modos de `ensemble.py` de MSST — no verificados. [NC]

## 6. Conclusión breve (criterio de finalización del encargo)

**Candidatos que merecen pasar a futuras pruebas auditivas** (en este orden, siempre como candidatos exploratorios y sujetos a la decisión de Cris y del usuario):
1. **Reverb Removal (MVSep Team 2026.07)** — mejor evidencia documental de la familia clave para la naturalidad del SDV; con verificación de armonías.
2. **DeEffect vocals (gilliaan)** — función documentada única (reverb + echo + dobles + sangrado de coros), relevante para conservación de coros.
3. **MVSep Karaoke (MVSep Team / BS Roformer)** — acceso directo lead/backings, estructura habilitante para los consensos.
4. **Mel-Band Roformer (2024.10) y BS Roformer (2025.07)** — observadores de contraste con la mayor evidencia.
5. **BS PolarFormer 124 bands** — tercer observador, previa confirmación de su cuota.

**Candidatos que requieren más investigación documental antes de probar:**
- **SubRoformer** (paper muy reciente, documentación incompleta).
- **`anvuew_v2_mt_3` y `sucial_mt_4`** (sin documentación pública con esos nombres).
- Variantes fullness duality (estado de cuota NC).

La decisión de continuar, implementar o probar modelos corresponde a Cris y al usuario. Ninguna recomendación de este documento constituye una selección definitiva.

## 7. Fuentes utilizadas en la revisión (fecha de consulta: 2026-12-19)

- MVSEP — página de algoritmos: https://mvsep.com/en/algorithms
- MVSEP — planes: https://mvsep.com/en/plans
- MVSEP — leaderboard synth: https://mvsep.com/quality_checker/synth_leaderboard
- MVSEP — noticias oct. 2026: https://mvsep.com/news/69
- Papers: BS-RoFormer (arXiv:2309.02612), Mel-Band RoFormer (arXiv:2310.01809), PoPE (arXiv:2509.10534), ensemble (arXiv:2410.20773), Huber 1964, Weiszfeld (arXiv:1902.05640), Jaureguiberry et al. (hal-01120685)
- Repos: ZFTurbo/Music-Source-Separation-Training (ensemble.py); Hugging Face: Sucial, anvuew, gilliaan
- Evidencia de primera mano del usuario: capturas del desplegable MVSEP (19:28 y 19:32 del 2026-12-19)

**Declaración de trazabilidad:** ninguna fuente citada fue tomada de otro informe sin verificación directa. Las afirmaciones marcadas USER provienen de capturas aportadas por el usuario; las marcadas NC no pudieron verificarse y así se declara expresamente.
