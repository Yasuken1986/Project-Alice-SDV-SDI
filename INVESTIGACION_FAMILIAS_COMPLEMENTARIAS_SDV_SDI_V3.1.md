# INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3

**Proyecto:** SDV-SDI_SGM — Línea de investigación de familias arquitectónicas complementarias
**Dirección técnica:** Cris (ChatGPT) · **Propietario:** Will · **Investigación:** Alice AI
**Fecha:** 2026-12-19 · **Fecha de consulta de fuentes:** 2026-12-19 (verificación directa del mismo día)
**Referencias rectoras:** `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`; `INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md`; `ADENDA_CORRECCIONES_TECNICAS_V1.md`
**Estado:** investigación documental y técnica preparatoria. Sin implementación, sin procesamiento de audio, sin ejecuciones en MVSEP, sin declaración de ganadores. **V3.1:** incluye la corrección documental (ronda 1) y la corrección final focalizada de dirección (ronda 2, 20-12-2026).

---

## 0. CONVENCIONES DE EVIDENCIA

Cada afirmación relevante lleva una etiqueta. Se mantienen los niveles de V2/Adenda y se añade uno:

- **[DOC]** — HECHO DOCUMENTADO: confirmado por documentación oficial (MVSEP, papers, repositorios oficiales, fichas de pesos).
- **[RP]** — RESULTADO PUBLICADO: cifras de papers, releases oficiales o leaderboards. Las cifras de tablas distintas no son comparables entre sí.
- **[DEV]** — afirmación del desarrollador o del equipo MVSEP en sus canales oficiales.
- **[3RD]** — fuente de terceros independiente (MSST Bible, análisis técnicos). Indicativa, no primaria.
- **[USER]** — evidencia de primera mano del proyecto (capturas del desplegable de MVSEP del 19-12-2026).
- **[DT]** — DEDUCCIÓN TÉCNICA: inferencia razonada a partir de hechos documentados, señalada como tal.
- **[HIP]** — HIPÓTESIS: inferencia propia no verificada, explícitamente marcada.
- **[NC]** — DESCONOCIDO: no confirmado con ninguna fuente disponible. No se rellena con suposiciones.
- **[TEST]** — PENDIENTE DE VALIDACIÓN AUDITIVA o verificación práctica por el proyecto.

Regla operativa: nada [HIP], [DT] o [TEST] se presenta como decisión aprobada; nada [NC] se rellena con suposiciones; ninguna cifra [RP] se compara entre tablas de protocolos distintos.

**Estados de ejecución** (usados en la matriz y en §10.5): **EJECUTADO** solo con evidencia identificable del checkpoint concreto; **NO EJECUTADO** cuando conste que no se ha ejecutado; **DESCONOCIDO** cuando el dato no esté determinado. La ejecución de las bases no demuestra la ejecución de ninguna familia complementaria.

---

## 1. ALCANCE Y CONTINUIDAD

Esta V3 se apoya en las tres referencias rectoras y añade cinco elementos nuevos respecto de la V2:

1. **Verificación directa, el 19-12-2026, de la capa académica:** papers de BS-RoFormer, Mel-Band RoFormer, SCNet, SubRoformer, PoPE, ensemble (ZFTurbo) y benchmark de demixing, más los repos oficiales con sus checkpoints.
2. **Una familia nueva, distinta en nivel 1:** DeFormer (Meta FAIR), de representación latente, publicada en diciembre de 2026, no presente en la V2.
3. **Fichas homogéneas por familia** con separación estricta entre familia arquitectónica (nivel 1) y variante metodológica (nivel 2).
4. **Análisis de complementariedad dirigido** a los cuatro objetivos del encargo (A: SDV, B: SDI, C: extracción instrumental, D: estrategia conjunta).
5. **Matriz comparativa** (CSV adjunto) y **recomendación de prototipo experimental reducido** (sin implementar).

Respetadas todas las exclusiones del encargo: no se diseña arquitectura definitiva, no se reabren las condiciones operativas de Android/Termux, no se introduce Librosa y no se importan decisiones de MQR.

---

## 2. METODOLOGÍA DOCUMENTAL

- **Fuentes primarias:** arXiv (papers con fecha e ID verificados), repositorios oficiales de GitHub (ZFTurbo/Music-Source-Separation-Training, ArchiMickey/SubRoformer, starrytong/SCNet, facebookresearch/DeFormer, facebookresearch/demucs), Hugging Face (fichas de pesos) y la documentación de MVSEP (página de algoritmos, planes, leaderboard synth, noticias).
- **Fuentes de terceros:** MSST Bible (compilación comunitaria muy detallada, tratada como [3RD]) y análisis técnicos independientes ([3RD]).
- **Regla de comparación:** solo las comparaciones SDR dentro de una misma tabla y protocolo son válidas. MUSDB18-HQ (mediana museval), Multisong (global) y synth (MVSEP) son protocolos distintos; no se mezclan en ninguna conclusión [RP + 3RD, congruente con la Adenda punto D y con el análisis de terceros de abd3lraouf.dev].
- **Cobertura de los seis modelos exigidos por el encargo:** BS-RoFormer y variantes (§4.1), Mel-Band RoFormer (§4.2), PolarFormer (§4.3), SubRoformer (§4.4), SCNet/SC-Former (§4.5), MDX23C (§4.6), Demucs y variantes (§4.7), más una familia nueva propuesta (§4.8, DeFormer).

---

## 3. TAXONOMÍA DE FAMILIAS

La Adenda (punto F) fijó la distinción entre familia arquitectónica y variante metodológica. Esta V3 la refina en tres niveles:

### Nivel 1 — Familia arquitectónica real

Familias cuyo núcleo computacional y representación son distintos:

| Familia | Núcleo | Representación | Papel |
|---|---|---|---|
| **Roformer** (BS / Mel / Polar / Sub) | Transformer jerárquico con RoPE | Espectro complejo, partición espectral variable | Estimación de máscaras multi-banda |
| **SCNet** | Convolucional (bloques tipo Conformer, sin atención de fuente) | Espectro, compresión dispersa de 3 subbandas | Estimación espectral con parámetros unificados |
| **MDX23C** | U-Net convolucional con bloques TFC-TDF v3 | Espectro | Máscara espectral densa |
| **Demucs v4 / HT-Demucs** | U-Nets híbridas + transformer cruzado entre dominios | Forma de onda + espectrograma | Separación híbrida dominio temporal/espectral |
| **DeFormer** | Arquitectura latente con interacción entre fuentes | Representación latente | Separación por familias de instrumentos (12 stems) |

### Nivel 2 — Variante metodológica intra-familia Roformer

Difieren en un componente del mismo tronco:

- **Partición espectral:** band-split heurístico y no solapado (BS) frente a bandas Mel solapadas (Mel-Band) [RP, arXiv:2310.01809].
- **Codificación posicional:** RoPE frente a PoPE (coordenadas polares) [RP, arXiv:2509.10534; implementación de ZFTurbo, DEV].
- **Representación:** subbandas frecuencia-dominio (BS/Mel) frente a representación subbanda en dominio temporal (SubRoformer) [RP, arXiv:2611.08130].

### Nivel 3 — Variante de checkpoint

Diferencias de entrenamiento, datos, tamaño o sesgo de salida (fullness/bleedless), con la misma arquitectura: p. ej., variantes 2024.10 frente a 2025.07, variantes de fullness de becruily, checkpoints de @aufr33+viperx, gabox, unwa, Kimberley Jensen.

**Consecuencia operativa [DT]:** la Adenda registró que los seis pares intra-Roformer comparten tronco y que no hay evidencia publicada de independencia de errores. Un dato nuevo refuerza parcialmente la utilidad de las variantes metodológicas: el paper de Mel-Band RoFormer **publica** que el cambio de partición espectral produce diferencias medibles por fuente (vocales +0,43 dB con L=6 y +0,58 dB con L=9 frente a BS-RoFormer en MUSDB18-HQ; bajo claramente peor: "la escala mel puede ser un esquema imperfecto para caracterizar los timbres del bajo") [RP, arXiv:2310.01809]. Es decir: la partición espectral **sí** cambia el comportamiento por fuente dentro de la misma superfamilia. Esto apoya que un observador Mel-Band aporta información distinta a la del ancla BS-RoFormer, sin demostrar todavía independencia de errores ni ventaja perceptual en material del proyecto [TEST].

### 3.1 Estados de disponibilidad y ejecución (sincronizados con la matriz CSV)

1. **Presencia en catálogo MVSEP** — el modelo aparece en la página de algoritmos o en el desplegable [HD/USER].
2. **Checkpoint identificable** — existe un nombre o identificador concreto del checkpoint (en MVSEP o fuera: repositorio/Hugging Face).
3. **Acceso efectivo** — el checkpoint puede usarse realmente desde la cuenta o el servicio (incluido el acceso a repositorios externos).
4. **Cuota o restricciones de ejecución** — límites de cuenta/servicio (p. ej., 5 ejecuciones diarias en 124 bands [USER]); no se incluyen aquí licencias, ensambles ni características metodológicas.
5. **Estado de ejecución y evidencia** — EJECUTADO solo con evidencia identificable; NO EJECUTADO cuando conste que no se ha ejecutado; DESCONOCIDO si no está determinado.

Cada fila de la matriz describe el estado de su propio modelo o checkpoint. La ejecución de las bases no demuestra la ejecución de SCNet ni de otra familia complementaria.

---

## 4. FICHAS POR FAMILIA

### 4.1 BS-RoFormer y variantes (incluidas 124 bands, SW, fullness duality)

**Qué es [RP]:** arXiv:2309.02612 (ByteDance SAMI, ICASSP 2024). Módulo band-split que proyecta el espectrograma complejo en representaciones por subbanda, seguido de un apilado de transformers jerárquicos (secuencias intra-banda e inter-banda) con RoPE, para estimación de máscaras multi-banda. Primer puesto en la pista Music de SDX'23; MUSDB18-HQ sin datos extra: media 10,02 dB (vocales 11,02; bajo 11,58; batería 9,66; otro 7,80) [RP].

**En MVSEP [DOC/USER]:** checkpoints 2025.07 y 2026.07; el desplegable muestra "BS Roformer 124 bands (SDR vocals: 12.33, SDR instrum: 18.64)" con cuota de 5 ejecuciones diarias [USER, captura 19:28]; Karaoke 124 bands declarado premium [DOC]; la variante "fullness duality (by becruily)" entrega varios niveles de fullness elegibles en el formulario [DOC].

**Valor para el proyecto:** ancla de máxima calidad documentada; base del modelo de Reverb Removal de MVSep Team (mejor de la tabla de reverb: 7,87/9,81) [DOC]; también disponible en variantes especializadas (SW de 6 stems, Mega 53 stems, bass, DrumSep) [DOC].

**Limitaciones [DT/HIP]:** comparte tronco con todas las variantes Roformer; sus errores son presumiblemente correlacionados con las demás variantes de la superfamilia. La cuota limitada de 124 bands es el recurso más escaso del plan de pruebas [USER + DT].

### 4.2 Mel-Band RoFormer

**Qué es [RP]:** arXiv:2310.01809 (ByteDance SAMI). Sustituye el band-split heurístico no solapado por bandas Mel solapadas (mapeo binarizado tipo filtro mel). Publica: mejora vocales (+0,43 dB L=6; +0,58 dB L=9), batería y otro frente a BS-RoFormer en MUSDB18-HQ sin datos extra; **empeora el bajo** (entrenamiento lento, escala mel inadecuada para timbres de bajo) y produce "voces más suaves y con loudness más consistente" según los autores [RP, cualitativo de los autores: dato publicado, no validado perceptualmente en material del proyecto].

**En MVSEP [DOC]:** MelBand Roformer (ver. 2024.10): SDR vocals 11,28 / instrumental 17,59 (Multisong). Unas veinte variantes de comunidad: @aufr33+viperx, unwa, becruily (fullness máxima de vocales y máxima de instrumentales, declaradas "noisy" en la página oficial de algoritmos), gabox, Kimberley Jensen, 2025.01. Existencia de `mel_roformer_lv_bv_chain1` (lead/back) [3RD]. El checkpoint Mel-Roformer por ZFTurbo (vocals) es de los más usados por la comunidad [3RD].

**Valor para el proyecto:** el observador metodológico más relevante: partición espectral distinta con efecto documentado por fuente. Para SDV, el perfil "vocales más suaves" es la única afirmación publicada que conecta una variante con la prioridad de naturalidad vocal; para SDI/instrumentos, la debilidad de bajo documentada en paper debe tenerse en cuenta (el bajo pertenece a la familia del instrumental) [DT].

### 4.3 BS PolarFormer

**Qué es [DOC]:** variante de BS-Roformer publicada vía releases de ZFTurbo (v1.0.20, 22-mar-2026) que usa PoPE como codificación posicional. PoPE (arXiv:2509.10534) es una mejora de RoPE que desacopla contenido y posición; su paper reporta modelado autorregresivo, no separación de fuentes [RP]. La implementación de separación declara segmentos más largos de procesamiento [DEV/DOC].

**Métricas:** en MVSEP, PolarFormer 62 bands SDR vocals 11,75 y 124 bands 12,02 (Multisong); 14,03 en synth (mayo 2026) [RP, tablas MVSEP, no comparables entre sí]. La conversión MLX de terceros confirma la configuración de 62 bandas y 12 capas con `use_pope: True` [3RD].

**Estado de cuota:** la captura del usuario (19:32) muestra PolarFormer 124 bands **sin contador**; la ausencia de contador no demuestra que sea ilimitado [NC], pendiente de prueba empírica.

**Valor para el proyecto:** tercer observador intra-familia (nivel 2, codificación posicional distinta). Su hipótesis de conservación de colas de reverb permanece degradada a [HIP] sin evidencia, según la Adenda. Solo entra en pruebas tras confirmar su cuota.

### 4.4 SubRoformer

**Actualización mayor de la V3 [RP]:** la V2 marcaba la documentación de SubRoformer como incompleta. Hoy queda verificada: paper oficial arXiv:2611.08130 (Wu, Ding, Smaragdis, Kong; CUHK/MIT/Moonstep; 5-nov-2026), repositorio oficial ArchiMickey/SubRoformer y checkpoints en Hugging Face (MIT).

**Arquitectura [RP]:** frontend de subbanda en dominio temporal (análisis/síntesis con banco de filtros: filtrado paso-banda, conversión analítica, demodulación, diezmado) seguido de un RoFormer residual (bloques 1+4+11+4+1, parcheado temporal ×4, fusión GEGLU) que estima máscaras complejas. Separa 4 stems en una sola pasada con tronco compartido.

**Métricas [RP]:** sin datos extra, SubRoFormer-S multi-stem (22,59M parámetros en total): 10,29 dB medios en MUSDB18-HQ, 0,60 dB por encima de SCNet-large con la mitad de parámetros; single-stem: 9,82 dB. Con 500 canciones internas extra: base 4-stem con media 11,59 dB (vocales 12,69; bajo 11,50; batería 12,23; otro 9,94). **Perfil por fuente:** batería sobresaliente (10,60 en la versión S, por encima de BS-RoFormer 9,66), vocales ligeramente por debajo de Mel-RoFormer (11,34 frente a 11,60), bajo comparativamente débil (9,18 frente a 11,58 de BS-RoFormer).

**Relación de familia [DOC]:** el propio paper declara que SubRoFormer sigue el principio axial tiempo-banda de BS-RoFormer: es una **variante metodológica (nivel 2)** de la superfamilia Roformer, no una familia ajena.

**En MVSEP [DOC/NC]:** existe "Sub Roformer (high fullness by becruily)" con métricas publicadas en la página de algoritmos; los detalles de esta variante concreta (datos, protocolo) no están documentados públicamente [NC].

**Valor para el proyecto:** el perfil por fuente de SubRoformer (batería fuerte, bajo débil) es la evidencia publicada más clara de que las variantes de nivel 2 no solo difieren en SDR global sino en **estructura de errores por fuente**. Esto es directamente relevante para la extracción de instrumentos (§7) y para la matriz. Sus checkpoints de 48 kHz y su app abren la posibilidad de uso local, aunque el rendimiento en hardware del proyecto no está verificado [NC].

### 4.5 SCNet / SC-Former

**Qué es [RP]:** arXiv:2401.13276 (Tong et al.; Tsinghua/Skywork). Red en dominio frecuencial: divide el espectrograma en **tres** subbandas (grave/media/aguda) con ratios de compresión distintos (mayor compresión donde hay menos información), codificador basado en dispersión (sparsity-based), módulo dual-path y bloques convolucionales inspirados en Conformer con GroupNorm; pérdida RMSE del espectrograma complejo. Sin transformer de atención como núcleo.

**Métricas [RP]:** SCNet 9,89 dB en MUSDB18-HQ sin datos extra; SCNet-large 10,86 sin datos extra y 11,10 con 235 canciones extra; tiempo de inferencia en CPU ≈ 48% del de HT-Demucs. Buena generalización: evaluado en MoisesDB sin ajuste fino supera a HT-Demucs (10,74 frente a 10,05) [RP]. Parámetros unificados para varias fuentes (no necesita un modelo por fuente) [RP].

**En MVSEP [DOC/3RD]:** familia muy integrada: reverb removal (dos modelos del equipo MVSep sobre SCNet XL), denoise, Karaoke (SCNet XL IHF de becruily), bass (SCNet XL: 13,81 SDR, el mejor modelo individual según MSST Bible; ensamble 14,07), piano (variantes MDX23C/MelRoformer/SCNet Large). SCNet XL IHF de ZFTurbo: Multisong 9,93 (bajo 11,94, batería 11,58, otro 6,49, vocales 9,69) [3RD, tabla MSST Bible].

**Valor para el proyecto:** es el **contraste arquitectónico real (nivel 1) mejor integrado en MVSEP**: cubre a la vez reverb, limpieza, Karaoke y extracción de bajo/piano. Su compresión de subbandas (grave no comprimido) es coherente con la prioridad del proyecto de preservar cuerpo y fundamento grave del instrumental [DT]. Comunidad: "suena mejor para algunas personas, excepto en bajo" [3RD] — dato perceptual informal, sin valor de decisión.

### 4.6 MDX23C (TFC-TDF v3)

**Qué es [RP]:** arquitectura del concurso SDX23 (kuielab): U-Net convolucional en dominio frecuencial con bloques TFC-TDF v3, presentada como modelo eficiente que alcanzó resultados de primera línea en MUSDB18; código y modelos de la tercera solución (Leaderboard C) abiertos [RP; repos kuielab/sdx23 y ZFTurbo/MVSEP-MDX23-music-separation-model]. Nota de terminología: MDX23 (ensamble) y MDX23C (arquitectura TFC-TDF v3) no son lo mismo [3RD].

**En MVSEP [DOC]:** MDX23C (vocals, instrumental), variantes HQ; Reverb removal by aufr33 y jarredou (MDX23C) declarado modelo universal para todo tipo de stem; DrumSep en MDX23C; modelos de piano y otros instrumentos sobre MDX23C.

**Valor para el proyecto:** segundo contraste de nivel 1, con historial oficial de uso en ensambles (el ensamble 2023.09 de MVSEP combinaba UVR-MDX-NET + Demucs4 + MDX23C + VitLarge23) [DOC]. Menor SDR que Roformer en los leaderboards actuales [RP], pero su naturaleza convolucional densa puede cometer errores distintos [HIP].

### 4.7 Demucs y variantes (HT-Demucs v4)

**Qué es [RP]:** Meta AI. HT-Demucs (Rouard, Massa, Défossez; ICASSP 2023): dos U-Nets en paralelo (dominio de forma de onda y dominio espectral) conectadas por un transformer cruzado entre dominios en la capa más profunda. MUSDB18-HQ con datos extra: 9,0 dB (paper), hasta 9,2 dB en la mejor configuración [RP].

**En MVSEP [DOC/3RD]:** Demucs4 HT descrito por la página oficial como "best for bass/drums/other separation". El benchmark de ZFTurbo (arXiv:2305.07489) concluye que las variantes de Demucs4 HT ofrecen los mejores resultados para la parte instrumental (bajo, batería, otro) [RP]. htdemucs_6s añade guitarra y piano [DOC]. MSST Bible: demucs_ft es el mejor Demucs individual (bajo 12,24 en Multisong) y Demucs "considera no solo espectrogramas sino también formas de onda", lo que beneficia al bajo [3RD].

**Valor para el proyecto:** tercer contraste de nivel 1 y el único dominio temporal híbrido. Para SDI, su ventaja documentada en el eje instrumental lo convierte en candidato natural como observador del instrumental. Documentación oficial de MVSEP lo declara "muy diferente de MDX23C, útil para ensembles" [DOC] — la única declaración de ese tipo en el catálogo.

### 4.8 DeFormer (familia nueva, propuesta en V3)

**Qué es [RP]:** Meta FAIR (Or Tal, Yossi Adi), "DeFormer: Latent-Based Music Source Separation Beyond Four Stems", aceptado en ICLR 2027, liberado el 15-17 de diciembre de 2026 (arXiv:2612.27220 según la cita oficial del repo). Arquitectura **latente** con interacción explícita entre fuentes durante la separación y entrenamiento adaptado a supervisión dispersa. Separa una mezcla estéreo en **12 familias de instrumentos**: batería, bajo, vocales, piano, guitarra acústica, guitarra eléctrica, viento, percusión afinada, teclados, sitar, SFX y cuerdas.

**Métricas [RP]:** cSDR (museval, medianas por stem de 1 s) en un set interno no publicado: DeFormer-M 7,88 global; por stem: batería 15,72, bajo 16,62, vocales 11,25, piano 6,40, guitarra acústica 8,83, guitarra eléctrica 8,25, viento 7,64, teclados 5,79, cuerdas 5,88, sitar 4,35, percusión afinada 2,55, SFX 1,23. En MoisesDB (público): global 5,29; los stems instrumentales caen mucho (piano 3,11, cuerdas 2,36). La brecha entre el set interno y MoisesDB indica adaptación del entrenamiento a los datos internos [DT, inferencia de la propia comparación publicada].

**Disponibilidad [DOC]:** checkpoints públicos en Hugging Face (`facebook/DeFormer`: paper 155,8M, +adv 155,8M, S 46,0M, M 152,5M), licencia CC-BY-NC 4.0. **No está integrado en MVSEP** [NC en la fecha de consulta].

**Valor para el proyecto:** única familia de nivel 1 que entrega directamente descomposición por familias de instrumentos más allá de 4 stems, con vocales incluidas. Es candidata conceptual para la función de extracción instrumental (§7), no para sustituir SDV/SDI. Restricciones prácticas: no disponible en MVSEP, hardware de referencia (H100) muy superior al del proyecto, y licencia no comercial (irrelevante para uso de investigación, pero declarable) [DT].

---

## 5. PREGUNTA A — COMPLEMENTARIEDAD PARA SDV

Objetivo SDV: preservar la voz humana con máxima naturalidad (timbre, respiraciones, expresión, reverb original y colas, coros deliberados, sin artefactos).

### 5.1 Timbre y naturalidad

- **Mel-Band RoFormer** es el único candidato con una afirmación publicada que toca esta prioridad: los autores reportan voces "más suaves y con loudness más consistente" [RP]. Es una observación cualitativa de los autores en MUSDB18-HQ, no una métrica ni una validación en material sinfónico [TEST].
- **BS-RoFormer 124 bands** es el ancla de máxima calidad; su función en SDV es de referencia contra la cual se compara todo lo demás [DT].
- **SCNet** ofrece vocales razonables con parámetros unificados y errores presumiblemente descorrelacionados del tronco Roformer [HIP].

### 5.2 Respiraciones y matices

- Ninguna familia publica métricas específicas de respiraciones [NC]. Existe en MVSEP un modelo de separación de aspiraciones del vocal, aplicable solo al componente vocal [DOC], útil como verificador de dónde está la señal de respiración.
- Dato relevante de la Adenda: el error de cuantización y los artefactos de gating pueden predominar en pasajes suaves donde el error de modelo es pequeño [DOC teoría + HIP]. La prueba auditiva debe dirigirse específicamente a respiraciones y finales de frase [TEST].

### 5.3 Reverberación y espacialidad

- **Reverb Removal (MVSep Team 2026.07, BSRoformer)** es la mejor evidencia de la familia: SDR 7,87 (80 pistas) / 9,81 (27 pistas) [RP/DOC]. Su salida es un vocal *seco*; el residuo reverberante se reconstruye por resta [HIP, ya documentada en V2 como estrategia E2].
- **Corrección estructural de la V3 sobre Sucial/anvuew [DOC]:** sus fichas de HF declaran que estos modelos eliminan también la mayor parte de las armonías; el stem "other" contiene reverb/eco **junto con los coros**. En material con coros relevantes, las salidas dry/other no deben interpretarse como "lead puro + residuo", sino como "lead seco + (coros + reverb)". Esto cambia directamente cómo se leen las derivaciones de la sección 16 del maestro (§9).
- **PolarFormer:** hipótesis de conservación de colas sin evidencia [HIP], igual que en la Adenda.
- **Demucs v4:** dominio temporal híbrido; sin evidencia publicada sobre colas de reverb [HIP]. La hipótesis de trabajo es que un error de dominio temporal puede ser estructuralmente distinto al de dominio frecuencial, sin demostración.

- **Nota de alcance (distinción de funciones):** la partición voz-seca vs. (coros+reverb) interesa aquí como preservación y tratamiento de la reverberación **en el lado SDV** (conservar la reverb original y sus colas como información de la voz). No implica que esa misma estrategia resuelva la **contaminación vocal residual del SDI**, donde la reverb vocal es contaminación y no información que conservar; esa función se analiza en §6.5 como posibilidad de riesgo elevado, pendiente de comprobación.

### 5.4 Coros y voces secundarias

- **DeEffect vocals (gilliaan)** [DOC]: función documentada única — recupera lead seco eliminando reverb, delay/eco, dobles vocales y sangrado de back-vocals. Candidato detector/limpiador, no productor del SDV (produce vocal seco, contra la prioridad 4 del SDV).
- **Choir/SATB y Lead/Back** [DOC]: MVSep Choir (choir, other) y MVSep SATB Choir (soprano, alto, tenor, bajo) existen en MVSEP; el algoritmo lead/back permite extraer los coros del vocal. En metal sinfónico, donde los coros son deliberados y estructurales, esta familia de modelos es la que opera directamente sobre el problema [DT].
- **La limitación crítica documentada:** los modelos de dereverb Sucial/anvuew mezclan la retirada de coros con la de reverb [DOC]. Por tanto, la selección del checkpoint de dereverb en el camino SDV condiciona qué información de coros sobrevive.
- **Propuesta experimental (no necesidad demostrada):** la combinación de la partición dry/other con checkpoints especializados en coros (Choir/SATB, lead/back) **puede resultar útil** para separar el destino de coros y reverberación vocal; no hay evidencia documental de que sea imprescindible ni superior a otras estrategias (p. ej., Karaoke con los coros del lado instrumental). Su valor debe establecerse por comparación sobre material del proyecto [TEST].

### 5.5 Limitaciones con voces complejas y metal sinfónico

- Ninguna familia publicada reporta métricas específicas para metal sinfónico, coros sintéticos u orquestación densa bajo voz [NC]. Los datasets de referencia (MUSDB18-HQ, Multisong, synth) están dominados por pop/rock [RP, por composición de los datasets].
- Dato de terceros con potencial: los ensambles de 3-5 familias distintas (Roformer + SCNet + MDX/Demucs) son la práctica documentada de la comunidad para vocales difíciles [3RD, MSST Bible], y el único dato publicado de ganancia por combinación de familias es el ensamble oficial de MVSEP (BS + MelBand + SCNet XL IHF) [DOC, única evidencia RP de ganancia de ensamble].

---

## 6. PREGUNTA B — COMPLEMENTARIEDAD PARA SDI

Objetivo SDI: instrumental limpia con mínima contaminación vocal, conservando cuerpo, timbre, transitorios y espacialidad.

### 6.1 Reducción de contaminación vocal

- **MVSep Karaoke** [DOC]: separa el vocal líder dejando los coros junto al instrumental, con el vocal líder aislado como archivo aparte y opción "Extract vocals first". Checkpoints: gabox (SDR lead 9,67), combinado gabox+aufr33/viperx (9,85), SCNet XL IHF de becruily, BS Roformer 124 bands (10,77, premium) [DOC]; "BS Roformer by MVSep Team (SDR: 10,41)" según MSST Bible [3RD].
- **Variantes Karaoke de comunidad [3RD]:** checkpoints BS-Kar (gabox_IS, Frazer&Becruily, anvuew) y `mel_roformer_lv_bv_chain1`. Función documentada por la comunidad, no por MVSEP.
- Existe además el algoritmo inverso (elimina backings y conserva lead con instrumental) [DOC], útil como verificación cruzada del lado del SDV.

### 6.2 Tratamiento de coros y backings

- La vía Karaoke (coros con instrumental) es coherente con la prioridad del proyecto de conservar los coros en el lado correcto de la separación [DT]. Su eficacia real sobre material sinfónico es [TEST].
- Alternativa: si los coros contienen reverb compartida con el instrumental (caso frecuente), un modelo Choir/SATB previo podría separar los coros antes del Karaoke [HIP]; encadenar de ese modo añade una etapa adicional, que puede introducir degradación aunque también puede reducir determinados residuos; su efecto neto debe evaluarse sobre el resultado completo (§7.3).

### 6.3 Preservación de transitorios

- **Instrumental por resta de fase (vocal subtraction)** [DOC]: práctica oficial de MVSEP; "el resultado conserva la fase de la mezcla original; transitorios más limpios que el instrumental directo del modelo". Los artefactos de la resta están reconocidos oficialmente (algoritmo Clean Inverted Vocals; bsroformer_cleaninvert de gilliaan recomendado tras big beta 5e) [DOC].
- Condición crítica: verificación de alineación muestral antes de cualquier resta (protocolo de la Adenda: longitud, sample rate, test de nulidad, desfase) [TEST].

### 6.4 Conservación de cuerpo y espacialidad

- **Demucs4 HT** [RP/DOC]: mejor documentado para el eje instrumental (bajo/batería/otro), con la ventaja declarada de procesar forma de onda (preserva componentes coherentes en fase, relevantes para el cuerpo) [DT sobre RP].
- **SCNet XL IHF** [3RD/RP]: mejor SDR instrumental en su categoría (18,64 el 124 bands; SCNet XL IHF Multisong instrumental ~18,4 según variantes de fullness de la página de algoritmos) [RP, no comparar entre tablas].
- **Variantes "max instrum fullness"** declaradas "noisy" por MVSEP [DOC]: mayor conservación declarada con más ruido; es el equilibrio exacto que el proyecto quiere decidir auditivamente [TEST].

### 6.5 Posible reducción selectiva de reverb vocal

- **Distinción de funciones:** la **preservación y el tratamiento de la reverberación vocal** es un objetivo del lado SDV (conservar la reverb original y sus colas como información de la voz). La **reducción de la contaminación vocal y de la reverberación vocal residual** es un objetivo del lado SDI, con prioridades distintas: ahí la reverb vocal es contaminación, no información que conservar. Son funciones diferentes y no se asume que la solución de una resuelva la otra.
- Aplicar Reverb Removal al stem vocal (no al mix) y reconstruir la instrumental por resta conserva la instrumental intacta y actúa solo sobre el canal vocal [DT]. El residuo (mezcla − noreverb) contiene la reverb del vocal junto con sus artefactos [HIP].
- Riesgo documentado: el mismo modelo de dereverb elimina armonías [DOC, Sucial/anvuew]; aplicado al canal vocal, retira también los coros, lo que puede ser deseable (limpiar el SDI de sangrado coral) o no (perder coros deliberados). Decisión auditiva [TEST].

- **Estado de esta vía:** la reducción selectiva post-SDI permanece como **posibilidad de riesgo elevado, pendiente de comprobación** [TEST]. No se afirma que trabajar sobre el lado SDV resuelva automáticamente el problema del SDI; el hecho de que una familia separe voz seca de (coros+reverb) no demuestra que esa misma estrategia elimine la contaminación residual de la instrumental.

---

## 7. PREGUNTA C — EXTRACCIÓN DE INSTRUMENTOS DESDE SDI

### 7.1 Definiciones y comparación de estrategias (C1 / C2 / C3)

Definiciones establecidas por dirección técnica, idénticas en todas las referencias del proyecto (§7.1, §11-H4 y matriz CSV):

**C1 — Extracción desde SDI.** Primero se obtiene la separación SDV/SDI. Después se extraen los instrumentos directamente desde SDI. No se aplica una limpieza adicional previa. Se debe evaluar qué artefactos de la separación SDI heredan los stems extraídos.

**C2 — Extracción directa desde el Mix original.** Cada extractor recibe directamente el Mix original. Las extracciones se realizan independientemente de la separación SDV/SDI. No se utiliza SDI como entrada. Se evalúa si la entrada original permite conservar mejor el cuerpo, los transitorios y la espacialidad de los instrumentos.

**C3 — Extracción desde SDI con limpieza intermedia.** Primero se obtiene SDI. Después se aplica una limpieza vocal o reverberante intermedia. Finalmente se extraen los instrumentos desde ese SDI procesado. Se evalúa si la limpieza aporta una mejora suficiente para justificar los posibles artefactos adicionales.

| Estrategia | Entrada del extractor | Artefactos del SDI heredados | Riesgo sobre cuerpo, transitorios y espacialidad | Etapas sobre la señal |
|---|---|---|---|---|
| **C1** | SDI, sin limpieza previa | Todos los del SDI se propagan a los stems extraídos [DT] | Los errores del SDI condicionan la calidad de los stems [DT] | 2 |
| **C2** | Mix original, por extractor, independientemente de SDV/SDI | Ninguno heredado (no usa SDI) | La señal instrumental original llega intacta al extractor [DT]; el extractor debe afrontar por sí mismo la voz residual | 1 por extractor |
| **C3** | SDI procesado (limpieza vocal o reverberante intermedia) | Parcialmente corregidos, más los artefactos propios de la limpieza | La limpieza puede reducir contaminación vocal residual y también degradar cuerpo y espacialidad; efecto neto por evaluar [HIP] | 3 |

**Estado de la hipótesis [DECISIÓN DE DIRECCIÓN]:** la hipótesis inicial de dirección es **C2**. Esto no significa que C2 sea ganadora: ninguna ventaja entre C1, C2 y C3 está medida sobre material del proyecto. La comparación real de C1 frente a C2 es el objeto de la hipótesis H4 (§11), con C3 como alternativa adicional si resulta justificado. Se evaluará: calidad de los stems, contaminación vocal, cuerpo instrumental, transitorios, espacialidad y artefactos [TEST].

**Nota sobre etapas adicionales [DT]:** una etapa adicional puede introducir degradación, aunque también puede reducir determinados residuos; su efecto neto debe evaluarse sobre el resultado completo, no por etapas aisladas.

### 7.2 Candidatos por instrumento

| Instrumento | Candidato | Evidencia | Estado |
|---|---|---|---|
| Bajo | SCNet (checkpoint específico de bajo: SCNet XL bass) | Mejor SDR individual en bajo de la MSST Bible (13,81 dB, Multisong) [3RD/RP]; ensamble 14,07 [3RD]; comparación válida solo dentro de esa tabla | Propuesta; NO EJECUTADO; PVA |
| Batería | SubRoformer; HT-Demucs como alternativa | SubRoformer: batería 10,60 dB frente a 9,66 dB de BS-RoFormer en la tabla del paper [RP]; HT-Demucs: mejores resultados del eje instrumental en el benchmark de ZFTurbo [RP]; tablas distintas → comparación orientativa entre familias [DT] | Reserva; NO EJECUTADO |
| Guitarras | MDX23C (reevaluable) o rama "other" de HT-Demucs | Perfil histórico competitivo de MDX23C en other/guitars; sin dominancia publicada de otra familia en esta fuente específica | PVA |
| Piano/teclados | SCNet (variantes de piano en MVSEP) | SDR destacado en piano según la Bible [3RD/RP] | Propuesta; NO EJECUTADO; PVA |
| Cobertura masiva (viento, teclados, cuerdas, percusión afinada, SFX…) | DeFormer (12 familias en una pasada) | cSDR por stem publicado en el paper [RP]; métricas modestas en MoisesDB; hardware de referencia H100 [RP] | Horizonte; no operativo |

**Nota de rigor:** las cifras por fuente provienen de tablas con protocolos distintos; su comparación entre familias es orientativa [DT].

### 7.3 Encadenamiento y pérdidas acumuladas

- La relación correcta entre etapas es [DT]: (1) la degradación de una etapa **puede acumularse** en las siguientes; (2) también **es posible** que una etapa posterior atenue errores previos; (3) la información irreversiblemente perdida en una etapa (p. ej., una limpieza agresiva que destruye contenido) **no es recuperable** por etapas posteriores; (4) la calidad final debe evaluarse sobre el resultado completo del pipeline, no por etapas aisladas.
- La cascada C3 queda limitada a profundidad 1 (una sola limpieza intermedia como máximo) y solo si la comparación H4 muestra que la voz residual del SDI degrada de forma medible a los extractores [HIP; PVA].
- No se presenta ninguna ventaja de C1, C2 o C3 como resultado demostrado: todas son hipótesis comparables en H4.

---

## 8. PREGUNTA D — ESTRATEGIA CONJUNTA

**Principio rector: roles, no acumulación.** Estructura: 2 bases + 2 observadores + extractores por fuente + 1 horizonte.

| Rol | Familia / checkpoint | Función | Qué aporta | Estado de ejecución |
|---|---|---|---|---|
| Base SDV | MVSEP Reverb Removal (BSRoformer, MVSep Team) | Separación vocal con naturalidad | Línea de referencia vocal | EJECUTADO (stems del proyecto) |
| Base SDI | MVSEP Karaoke | Separación instrumental limpia | Línea de referencia instrumental | EJECUTADO (stems del proyecto) |
| Observador vocal | Mel-Band RoFormer | Comparación por fuente en vocal/coros | Única mejora vocal publicada (+0,43/+0,58 dB, RP); posible coste instrumental pendiente de evaluación | NO EJECUTADO |
| Observador vocal (partición) | Familia dry/other (Sucial/anvuew) | Separación explícita voz seca vs. (coros+reverb) | Reinyección controlada de reverb (H2); propuesta experimental | NO EJECUTADO |
| Observador instrumental | HT-Demucs FT | Contraste de dominio temporal en el eje instrumental | Transitorios y cuerpo; discrepancia entre familias | NO EJECUTADO |
| Extractores | SCNet (bajo, piano); SubRoformer (batería) | Especialistas por fuente desde el Mix (C2) | SDR por fuente publicado | NO EJECUTADO |
| Horizonte | DeFormer | Cobertura masiva de instrumentos | 12 familias; fuera de MVSEP; CC-BY-NC | NO EJECUTADO |

**Advertencia central [DT/HIP]:** la complementariedad entre familias **debe medirse, no asumirse**. La existencia del ensamble oficial de MVSEP (BS + MelBand + SCNet XL) demuestra que existe una combinación publicada, pero **no demuestra por sí sola que supere a sus componentes individuales** en el material del proyecto [DT]. El prototipo P1 (§11) está diseñado para medir discrepancias entre familias sobre los mismos segmentos, no para acumular modelos.

---

## 9. RELACIÓN CON LA SECCIÓN 16 DEL MAESTRO (SDV1/SDV2, SDI1/SDI2)

1. La partición "voz seca vs. (coros+reverb)" está documentada en las fichas de los desarrolladores [DOC]. Su **aplicación** como lectura de las derivaciones es una hipótesis interpretativa pendiente de comprobación: si las derivaciones asumían particiones de tipo "voz total vs. resto", los checkpoints dry/other **no encajan** como tercer término de una resta; la "diferencia" incluiría reverb y coros juntos. La formulación alternativa como partición ternaria (voz seca / coros+reverb / instrumental) es una **propuesta**, no una decisión.
2. Las discrepancias entre derivaciones podrían usarse como estimador de error cuando dos familias procesan la misma señal, pero ello exige errores no correlacionados; dentro de la superfamilia Roformer esa independencia **no está demostrada** [DT/HIP].
3. Que las igualdades de la sección 16 se cumplan exactamente en archivos reales es una pregunta empírica [NC/TEST]. Las familias complementarias no cambian ese estado: solo ofrecen términos medibles adicionales para contrastar las derivaciones.

No se redisenan las fórmulas (exclusión del encargo).

---

## 10. SELECCIÓN DE CANDIDATOS

### 10.1 Prioritarios para SDV

1. **Mel-Band RoFormer (observador vocal).** Familia: variante metodológica de la superfamilia Roformer (partición en bandas Mel). Características: bandas Mel solapadas con mapeo binarizado tipo filtro mel. Ventajas: única mejora vocal publicada dentro del ecosistema (+0,43 dB con L=6; +0,58 dB con L=9; "voces más suaves con loudness consistente") [RP]. Limitaciones: bajo claramente peor (documentado en el propio paper); correlación de errores con el tronco BS presumible; **posibles costes instrumentales todavía pendientes de evaluación** — la mejora publicada en vocal no demuestra ausencia de degradación instrumental [DT/TEST]. Evidencia: arXiv:2310.01809, tabla MUSDB18-HQ (L=6/L=9) [RP]. Disponibilidad: HD — catálogo MVSEP con ~20 variantes; checkpoint identificable: sí (MelBand Roformer 2024.10; @aufr33+viperx; gabox; becruily) [HD]; acceso efectivo y cuota: DESCONOCIDO; ejecución: NO EJECUTADO. Motivo: observador vocal prioritario (decisión de dirección). A comprobar: naturalidad, respiraciones, costes instrumentales y diferencias audibles sobre material del proyecto (PVA).
2. **SCNet reverb (observador de familia en la misma función).** Familia: nivel 1 (red frecuencial con compresión dispersa de tres subbandas). Características: compresión diferenciada por subbanda, codificación de dispersión, dual-path, bloques tipo Conformer. Ventajas: contraste arquitectónico real con checkpoint nativo de reverb removal integrado en MVSEP (dos modelos del equipo MVSep sobre SCNet XL) [HD]. Limitaciones: rendimiento vocal no publicado frente a las bases en la misma tabla. Evidencia: arXiv:2401.13276 + MSST Bible [RP/3RD]. Disponibilidad: HD (reverb removal, denoise, Karaoke SCNet XL IHF, bass, piano); checkpoint identificable: sí; acceso y cuota: DESCONOCIDO; ejecución: NO EJECUTADO. Motivo: permite comparar familias (no variantes) en la propia función del SDV. A comprobar: si su reverb-removal preserva colas y respiraciones mejor o peor que la base (PVA).
3. **Familia dry/other (Sucial/anvuew).** Familia: grupo funcional de modelos (fuera de la taxonomía arquitectónica). Características: salida voz seca vs. (coros+reverb). Ventajas: único instrumento documentado que emite la reverb como pista separable [DOC]. Limitaciones: retira también armonías (documentado); no emite "voz total"; agrupa coros con reverb. Evidencia: fichas de Hugging Face de los desarrolladores [DOC]. Disponibilidad: HD (MVSEP: variantes dry vocal / choir); acceso: DESCONOCIDO; ejecución: NO EJECUTADO. Motivo: habilita la hipótesis H2 de reinyección controlada de reverb y la partición ternaria (§9). A comprobar: calidad de colas emitidas, PVA completa y utilidad **frente a otras estrategias** — propuesta experimental, no necesidad (§5.4).

### 10.2 Prioritarios para SDI

1. **HT-Demucs FT (observador instrumental).** Familia: nivel 1 (híbrido tiempo-frecuencia). Características: dos U-Nets paralelas (forma de onda y espectro) con transformer cruzado entre dominios. Ventajas: mejor eje instrumental documentado (paper 9,0–9,2 dB con datos extra; benchmark de ZFTurbo: mejores resultados instrumentales) [RP]; madurez y disponibilidad. Limitaciones: vocal/coros por detrás de las Roformer; la preservación de fase, transitorios y cuerpo es **hipótesis arquitectónica no garantizada** [DT/HIP]. Evidencia: arXiv:2211.00541; arXiv:2305.07489; MVSEP: "best for bass/drums/other separation" y "muy diferente de MDX23C, útil para ensembles" [DOC]. Disponibilidad: HD (MVSEP); checkpoint identificable: sí (variantes HT-Demucs, incl. finetunes); acceso y cuota: DESCONOCIDO; ejecución: NO EJECUTADO. Motivo: observador instrumental prioritario (decisión de dirección). A comprobar: discrepancia real con la base Karaoke en segmentos concretos; contaminación vocal residual de sus salidas.
2. **Checkpoints de backings/choir.** Familia: nivel 3 (Roformer) y grupo funcional (choir/SATB, lead/back). Ventajas: ataque directo a la contaminación por coros, que la base Karaoke genérica no especializa. Limitaciones: etapa adicional — **puede reducir coros residuales o introducir degradación; su efecto neto debe evaluarse sobre el resultado completo** [DT/TEST]. Evidencia: MVSEP (MVSep Choir; MVSep SATB Choir; lead/back) [DOC]. Disponibilidad: HD; ejecución: NO EJECUTADO. Motivo: única herramienta específica para backings. A comprobar: pérdida instrumental inducida por la pasada (PVA).

### 10.3 Para extracción de instrumentos

1. **SCNet bass / SCNet piano.** HD en MVSEP; RP de métricas (bajo 13,81 dB Multisong, Bible). A comprobar: punto de entrada (¿desde el Mix según C2, o desde SDI según C1? — decisión dentro de H4) y PVA.
2. **SubRoformer (batería).** Repo oficial + checkpoints en Hugging Face, licencia MIT [HD]; RP 10,60 dB en batería (tabla del paper). En MVSEP solo la variante community "Sub Roformer (high fullness by becruily)", cuyos detalles son DESCONOCIDO [NC]. A comprobar: integración y PVA.
3. **MDX23C (guitarras).** HD en MVSEP; RP/PVA de perfil en other. A comprobar: PVA directa.
4. **DeFormer (cobertura masiva).** Repo + Hugging Face (facebook/DeFormer: 4 variantes), licencia CC-BY-NC 4.0 [HD]. No en MVSEP a la fecha de consulta [NC]. A comprobar: compatibilidad de licencia con los usos del proyecto, viabilidad de hardware y PVA completa.

### 10.4 Valor multifunción

- **SCNet:** candidato con potencial multifunción para SDV, SDI y extracción instrumental, mediante checkpoints específicos para cada tarea. Su utilidad efectiva en el material del proyecto está pendiente de evaluación [TEST].
- **Mel-Band RoFormer:** aporta a SDV (vocal/coros) y pertenece al ensamble oficial de karaoke [DOC]; sin demostración de superación sobre los componentes individuales en el material del proyecto [DT].
- **Excluido con motivo como prioritario:** MDX23C (reevaluable, especialmente para guitarras) — menor contraste estructural respecto al estado del arte y sin evidencia publicada de superación en vocal.
- **Condicionado:** PolarFormer — solo si existe checkpoint identificable y ejecutable con cuota verificada; su hipótesis de espacialidad (fase) queda [HIP] sin evidencia.

### 10.5 Estado de disponibilidad y ejecución por candidato (sincronizado con la matriz)

| Candidato | Catálogo MVSEP | Checkpoint identificable | Acceso efectivo | Cuota | Ejecución | Licencia |
|---|---|---|---|---|---|---|
| Bases (Reverb Removal, Karaoke) | Sí [HD] | Sí (§4.1, §6.1) | Sí [HD] | 5/día en 124 bands [USER] | EJECUTADO (stems del proyecto) | DESCONOCIDO |
| Mel-Band | Sí [HD] | Sí (variantes con nombre) | DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | DESCONOCIDO |
| SCNet | Sí [HD] | Sí (XL, XL IHF, bass, reverb) | DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | DESCONOCIDO |
| HT-Demucs | Sí [HD] | Sí (htdemucs_ft y variantes) | DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | MIT (repo oficial) [HD] |
| SubRoformer | Entrada community (HD); detalles NC | Sí fuera de MVSEP (HF, MIT) | HF público [HD]; en MVSEP: DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | MIT [HD] |
| MDX23C | Sí [HD] | Sí (vocals; reverb aufr33/jarredou) | DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | DESCONOCIDO |
| PolarFormer | Sí [HD] (captura 19:32) | Sí (62/124 bands) | DESCONOCIDO | DESCONOCIDO (sin contador ≠ ilimitado) | NO EJECUTADO | DESCONOCIDO |
| DeFormer | No [HD] | Sí (facebook/DeFormer, 4 variantes) | Público en HF [HD] | No aplicable (uso local; hardware de referencia H100) [DT] | NO EJECUTADO | CC-BY-NC 4.0 [HD] |
| dry/other | Sí [HD] | Sí (fichas HF de los desarrolladores) | DESCONOCIDO | DESCONOCIDO | NO EJECUTADO | DESCONOCIDO |

---

## 11. PROTOTIPO EXPERIMENTAL P1 (propuesta; no aprobado)

**Familias seleccionadas:** bases (Reverb Removal, Karaoke) + observadores (Mel-Band, dry/other, HT-Demucs FT, SCNet reverb) + extractores (SCNet bass/piano; SubRoformer batería).

**Función de cada uno:** según la tabla de §8.

**Hipótesis a comprobar:**

- **H1:** el observador Mel-Band coincide con la base SDV en la mayoría de segmentos y discrepa en los de voz suave/coros; la discrepancia localiza mejoras de naturalidad. Métrica: tasa de discrepancia por segmento; PVA de los segmentos de discrepancia.
- **H2:** la reverb extraída por dry/other es reinyectable sobre la voz seca sin pérdida audible frente a la voz con reverb original. PVA ciega: base vs. seca + reinyección.
- **H3:** HT-Demucs FT discrepa de la base Karaoke en transitorios; la elección/fusión por segmento reduce artefactos de ataque sin perder voz residual. Comparación segmentada + PVA.
- **H4 (comparación real C1 vs. C2):** comparar la extracción desde SDI sin limpieza previa (**C1**) frente a la extracción directa desde el Mix original (**C2**), con **C3** (SDI + limpieza vocal o reverberante intermedia, profundidad 1) como alternativa adicional si resulta justificado. Dimensiones de evaluación: calidad de los stems, contaminación vocal, cuerpo instrumental, transitorios, espacialidad y artefactos. **Ninguna ventaja se considera demostrada hasta medirla sobre el material del proyecto** [TEST].

**Alternativas fuera del P1 inicial y por qué:** PolarFormer (condicionado a checkpoint identificable y ejecutable con cuota verificada), MDX23C como función principal (sin evidencia de superación; reevaluable para guitarras), ensambles masivos (violan el principio de roles), DeFormer como operativo (licencia, métricas, no MVSEP; horizonte).

**Estado:** P1 es la propuesta experimental preferida, todavía no aprobada [DECISIÓN DE DIRECCIÓN]. Su aprobación no autoriza implementación hasta que Cris lo decida.

---

## 12. LIMITACIONES, DESCONOCIDOS Y PASOS

- **DESCONOCIDO [NC]:** rendimiento específico en metal sinfónico; métricas de respiraciones; calidad de colas de dry/other; cuota efectiva de PolarFormer; detalles de la variante SubRoformer en MVSEP; licencias de checkpoints de comunidad en MVSEP; integración futura de SubRoformer/DeFormer.
- **Pendiente de validación auditiva [TEST]:** naturalidad (H1); reinyección de reverb (H2); transitorios (H3); comparación C1/C2(/C3) (H4); costes instrumentales de Mel-Band.
- **Siguientes pasos sugeridos para Cris:** (1) auditar la corrección final focalizada; (2) resolver la partición ternaria vs. binaria de la sección 16; (3) seleccionar 3–5 archivos de prueba del proyecto para el P1; (4) aprobar o ajustar el conjunto de observadores.

---

## 13. FUENTES Y TRAZABILIDAD

| Afirmación | Fuente | Identificador / checkpoint | Nota |
|---|---|---|---|
| BS-RoFormer: arquitectura y métricas | arXiv:2309.02612 (https://arxiv.org/abs/2309.02612), ICASSP 2024 | — | RP |
| Mel-Band: métricas por fuente y "voces más suaves" | arXiv:2310.01809 (https://arxiv.org/abs/2310.01809), tabla MUSDB18-HQ (L=6/L=9) | — | RP |
| SubRoformer: paper, repo, checkpoints | arXiv:2611.08130 (https://arxiv.org/abs/2611.08130); repo github.com/ArchiMickey/SubRoformer; checkpoints en Hugging Face | Licencia MIT | RP/HD |
| SCNet: arquitectura y métricas | arXiv:2401.13276 (https://arxiv.org/abs/2401.13276); repo github.com/starrytong/SCNet | — | RP |
| SCNet: SDR bajo 13,81 y ensamble 14,07 | MSST Bible (compilación comunitaria; accesible desde el repo github.com/ZFTurbo/Music-Source-Separation-Training) | SCNet XL bass | 3RD/RP |
| HT-Demucs: paper, repo y licencia | arXiv:2211.00541 (https://arxiv.org/abs/2211.00541); repo github.com/facebookresearch/demucs (MIT) | htdemucs_ft | RP/HD |
| HT-Demucs: mejor eje instrumental | arXiv:2305.07489 (https://arxiv.org/abs/2305.07489), benchmark de ZFTurbo | — | RP |
| MDX23C: arquitectura y código | repos github.com/kuielab/sdx23 y github.com/ZFTurbo/MVSEP-MDX23-music-separation-model | — | RP/HD |
| DeFormer: paper, repo, checkpoints, licencia | repo github.com/facebookresearch/DeFormer; huggingface.co/facebook/DeFormer (4 variantes); CC-BY-NC 4.0 | — | HD/RP |
| PoPE / PolarFormer (codificación posicional) | arXiv:2509.10534 (https://arxiv.org/abs/2509.10534); releases de ZFTurbo (v1.0.20, 22-mar-2026) | PolarFormer 62/124 bands | RP/DEV |
| Disponibilidad MVSEP (catálogo, cuotas) | página de algoritmos de MVSEP (mvsep.com); capturas del 19-12-2026, 19:28 y 19:32 [USER] | ver §10.5 | HD/USER |
| Partición dry/other (voz seca vs. coros+reverb) | fichas de Hugging Face de Sucial y anvuew | variantes dry vocal / choir | DOC |
| Karaoke: checkpoints y SDR | página de algoritmos de MVSEP; MSST Bible | gabox (9,67); gabox+aufr33/viperx (9,85); BS 124 bands (10,77, premium) | DOC/3RD |
| Ensamble oficial de karaoke | página de noticias/algoritmos de MVSEP | BS + MelBand + SCNet XL IHF | DOC — su existencia no demuestra superioridad sobre los componentes en el material del proyecto [DT] |

**Regla de trazabilidad:** no se han inventado enlaces ni identificadores. Las URLs listadas son las ya verificadas durante la investigación; los nombres exactos de tablas o páginas pueden variar con el tiempo. Toda afirmación sin fuente que permita verificarla permanece etiquetada [NC] o reducida a [HIP]/[TEST].

---

## 14. PREGUNTAS DE LA INVESTIGADORA A DIRECCIÓN

Estado: **NO LOCALIZADAS.** Durante la corrección no se han localizado las dos preguntas dirigidas a Cris en la V3 original; no se reconstruyen para no inventar su formulación. Si Cris conserva el texto original, pueden reintroducirse en esta sección con: formulación original, respuesta, distinción explícita entre decisión/hipótesis/pendiente, y la modificación documental derivada.

— Fin del informe V3.1 (corrección final focalizada aplicada). —
