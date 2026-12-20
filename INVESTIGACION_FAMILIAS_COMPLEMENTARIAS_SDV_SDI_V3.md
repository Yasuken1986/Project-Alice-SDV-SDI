# INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3

**Proyecto:** SDV-SDI_SGM — Línea de investigación de familias arquitectónicas complementarias
**Dirección técnica:** Cris (ChatGPT) · **Propietario:** Will · **Investigación:** Alice AI
**Fecha:** 2026-12-19 · **Fecha de consulta de fuentes:** 2026-12-19 (verificación directa del mismo día)
**Referencias rectoras:** `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`; `INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md`; `ADENDA_CORRECCIONES_TECNICAS_V1.md`
**Estado:** investigación documental y técnica preparatoria. Sin implementación, sin procesamiento de audio, sin ejecuciones en MVSEP, sin declaración de ganadores.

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

### 5.4 Coros y voces secundarias

- **DeEffect vocals (gilliaan)** [DOC]: función documentada única — recupera lead seco eliminando reverb, delay/eco, dobles vocales y sangrado de back-vocals. Candidato detector/limpiador, no productor del SDV (produce vocal seco, contra la prioridad 4 del SDV).
- **Choir/SATB y Lead/Back** [DOC]: MVSep Choir (choir, other) y MVSep SATB Choir (soprano, alto, tenor, bajo) existen en MVSEP; el algoritmo lead/back permite extraer los coros del vocal. En metal sinfónico, donde los coros son deliberados y estructurales, esta familia de modelos es la que opera directamente sobre el problema [DT].
- **La limitación crítica documentada:** los modelos de dereverb Sucial/anvuew mezclan la retirada de coros con la de reverb [DOC]. Por tanto, la selección del checkpoint de dereverb en el camino SDV condiciona qué información de coros sobrevive.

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
- Alternativa: si los coros contienen reverb compartida con el instrumental (caso frecuente), un modelo Choir/SATB previo podría separar los coros antes del Karaoke [HIP]; encadenar de ese modo añade un eslabón con pérdidas propias (§7.5).

### 6.3 Preservación de transitorios

- **Instrumental por resta de fase (vocal subtraction)** [DOC]: práctica oficial de MVSEP; "el resultado conserva la fase de la mezcla original; transitorios más limpios que el instrumental directo del modelo". Los artefactos de la resta están reconocidos oficialmente (algoritmo Clean Inverted Vocals; bsroformer_cleaninvert de gilliaan recomendado tras big beta 5e) [DOC].
- Condición crítica: verificación de alineación muestral antes de cualquier resta (protocolo de la Adenda: longitud, sample rate, test de nulidad, desfase) [TEST].

### 6.4 Conservación de cuerpo y espacialidad

- **Demucs4 HT** [RP/DOC]: mejor documentado para el eje instrumental (bajo/batería/otro), con la ventaja declarada de procesar forma de onda (preserva componentes coherentes en fase, relevantes para el cuerpo) [DT sobre RP].
- **SCNet XL IHF** [3RD/RP]: mejor SDR instrumental en su categoría (18,64 el 124 bands; SCNet XL IHF Multisong instrumental ~18,4 según variantes de fullness de la página de algoritmos) [RP, no comparar entre tablas].
- **Variantes "max instrum fullness"** declaradas "noisy" por MVSEP [DOC]: mayor conservación declarada con más ruido; es el equilibrio exacto que el proyecto quiere decidir auditivamente [TEST].

### 6.5 Posible reducción selectiva de reverb vocal

- Aplicar Reverb Removal al stem vocal (no al mix) y reconstruir la instrumental por resta conserva la instrumental intacta y actúa solo sobre el canal vocal [DT]. El residuo (mezcla − noreverb) contiene la reverb del vocal junto con sus artefactos [HIP].
- Riesgo documentado: el mismo modelo de dereverb elimina armonías [DOC, Sucial/anvuew]; aplicado al canal vocal, retira también los coros, lo que puede ser deseable (limpiar el SDI de sangrado coral) o no (perder coros deliberados). Decisión auditiva [TEST].

# INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3 — PARTE 2

**Documento de continuación (§7–§11).** Insertar tras la §6 del archivo principal
`INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.md` (entrega parcial V3-a).

| Campo | Valor |
|---|---|
| Dirección técnica | Cris (ChatGPT) |
| Propietario | Will |
| Investigadora | Alice AI |
| Fecha | 19 de diciembre de 2026 |
| Estado | Entrega parcial V3-b (secciones §7–§11 + matriz CSV) |
| Convenciones de evidencia | §0 del informe principal (HD / RP / DT / HIP / DESCONOCIDO / PVA) |

---

## §7 PREGUNTA C — EXTRACCIÓN INSTRUMENTAL DESDE SDI

### 7.1 Comparación de las tres estrategias de cascada

**C1 — Separación SDV/SDI primero, extracción instrumental después.**
- *DEDUCCIÓN TÉCNICA (DT).* El extractor trabaja sobre una señal ya privada de la voz principal; la tarea del segundo modelo se simplifica (menos máscara vocal que suprimir), pero el extractor hereda los artefactos del SDI: si el Karaoke dejó residuo vocal o degradó transitorios, ese daño queda fijado en la entrada del extractor y puede confundirse con información instrumental o contaminar el stem extraído.
- *DT.* La cadena acumula errores: calidad final ≤ calidad del eslabón más débil. No existe evidencia publicada (RP: no localizada en sesión 1) de que C1 supere sistemáticamente a C2.

**C2 — Separación instrumental directamente desde el Mix original.**
- *DT.* Cada extractor ve la señal intacta, sin herencia de artefactos. Es el estándar de los benchmarks (MUSDB18-HQ, MoisesDB): todos los modelos de las fichas §4.1–§4.8 fueron entrenados y evaluados sobre mix completos, por lo que su rendimiento documentado aplica tal cual.
- *DT.* Costo: la voz principal sigue presente y cada extractor debe suprimirla; con voces complejas (metal sinfónico, coros densos) el riesgo de fuga vocal en stems instrumentales es mayor que en C1/C3.

**C3 — Cascada con limpieza intermedia del SDI.**
- *DT.* Variante de C1 que introduce una etapa intermedia (limpieza o denoise del instrumental SDI) antes de extraer. Puede amortiguar el residuo vocal heredado, pero añade una tercera transformación de la señal: otra oportunidad de artefactos y otra pérdida acumulada.
- *DESCONOCIDO (DES).* No hay evidencia publicada sobre la ganancia neta de una etapa de limpieza intermedia en cascadas de 3 pasos para este caso. Marcar PENDIENTE DE VALIDACIÓN AUDITIVA (PVA).

**Lectura de la investigadora (DT, opinión):** C2 es el punto de partida por defecto porque respeta el rendimiento documentado de los modelos; C1 y C3 solo se justificarían si una prueba controlada mostrara que el SDI elimina información (p. ej., parciales de bajo enmascarados por la voz) que el extractor sobre el mix no recupera. Esa comparación es empírica y no puede resolverse documentalmente.

### 7.2 Familias candidatas por instrumento (sobre SDI o sobre el mix)

- **Bajo.** SCNet presenta el mejor valor individual documentado en la MSST Bible (bajo 13,81 dB, RP, verificado en sesión 1). BS-RoFormer y Mel-Band RoFormer muestran bajo claramente inferior (RP, fichas §4.1–§4.2). SubRoformer también débil en bajo (RP: 9,18 dB). → **Candidato prioritario: SCNet.**
- **Batería.** SubRoformer sobresale (10,60 dB, por encima de BS-RoFormer, RP, verificado en sesión 1); Demucs4 HT históricamente fuerte en percusión (RP, benchmark ZFTurbo). → **Candidatos: SubRoformer y HT-Demucs.**
- **Guitarras.** Sin desglose por fuente publicado comparativo entre familias para guitarra específica (DES). MDX23C y las variantes de MSST/MDX ofrecen modelos dedicados o de tipo "other"; su selección es empírica (PVA). → **Candidato: MDX23C / variantes MSST, PVA.**
- **Teclados / piano.** SCNet documentado en piano (RP, sesión 1). Modelos dedicados por instrumento en MSST cubren el resto (DES cuantitativo). → **Candidato: SCNet + catálogo MSST por instrumento.**
- **Otros instrumentos (multifamilia).** DeFormer entrega 12 familias de instrumentos en una sola pasada con checkpoints públicos (RP, verificado en sesión 1: Meta FAIR, ICLR 2027, liberado 15-12-2026, licencia CC-BY-NC, no integrado en MVSEP). Sus métricas en MoisesDB son modestas, pero su cobertura es única como *mapeo masivo* desde SDI. → **Candidato horizonte para la función C, no operativo en MVSEP.**

### 7.3 Acumulación de pérdidas y punto de corte recomendado

- *DT.* Toda derivación adicional (un stem extraído a partir de otro stem) es un residuo algebraico o una máscara aplicada sobre una señal ya transformada: el error no se compensa, se compone.
- *DT (recomendación).* Limitar la profundidad de la cascada a **un solo nivel de extracción** desde SDI en el prototipo (profundidad 1). Cascadas de profundidad 2 solo para casos individuales y con PVA explícito.
- *HIP.* Si la sección 16 confirma que las derivaciones SDI1/SDI2 capturan información complementaria (p. ej., el residuo contiene coros + reverb), una extracción instrumental aplicada sobre el SDI base en lugar de sobre la derivación reduciría la contaminación heredada. PVA.

---

## §8 PREGUNTA D — ESTRATEGIA CONJUNTA

### 8.1 Roles asignados

La taxonomía de niveles (§3 del informe principal) permite asignar a cada familia un rol sin acumular modelos indiscriminadamente:

1. **BASE SDV — MVSEP Reverb Removal (mantener).** Referencia rectora de la preservación vocal.
2. **BASE SDI — MVSEP Karaoke (mantener).** Referencia rectora del instrumental.
3. **OBSERVADOR DE SDV — Mel-Band RoFormer (vocal).** Justificación: única familia con diferencia publicada por fuente a favor de la voz frente a BS-RoFormer (vocales +0,43/+0,58 dB; "voces más suaves con loudness consistente", RP, verificado en sesión 1). Rol: stem de voz alternativa para comparar contra el SDV y localizar qué información (timbre, respiraciones, colas) el SDV degrada o conserva mejor. No sustituye al SDV.
4. **OBSERVADOR DE SDI — Demucs4 HT (instrumental).** Justificación: las variantes HT-Demucs aparecen como las mejores del eje instrumental en el benchmark de ZFTurbo (RP). Rol: instrumental de referencia alternativa para medir la contaminación vocal y los transitorios del SDI.
5. **EXTRACTOR — SCNet.** Mejor evidencia individual en bajo y presencia en piano; integrado en MVSEP (reverb, denoise, Karaoke SCNet XL IHF), RP. Rol: extracción instrumental de profundidad 1 desde el mejor instrumental disponible.
6. **HORIZONTE — DeFormer.** Cobertura de 12 instrumentos en una pasada; se reserva para una fase 2 de mapeo masivo, fuera del prototipo inicial (licencia NC, métricas modestas, ausencia en MVSEP).

### 8.2 Qué información nueva aporta cada familia (y qué no)

- **Mel-Band RoFormer → SDV:** información vocal de banda melódica con naturaleza tonal distinta; candidato a aportar respiraciones y matices que Reverb Removal atenúa (HIP, PVA). No aporta reverb espacial propia: su salida es un stem, no un campo de reverberación.
- **Demucs4 HT → SDI:** cuerpo y transitorios instrumentales con inductivo temporal de naturaleza distinta a la de RoFormer; candidato a revelar ataques que el Karaoke suaviza (HIP, PVA).
- **SCNet → extracción y limpieza:** reconstrucción subbanda-causal; aporta stems por instrumento y una vía de denoise/limpieza ya integrada en MVSEP (RP).
- **BS-RoFormer → multifunción:** sigue siendo el ancla técnica de la superfamilia; su valor aquí es comparativo (todo observador se mide contra él), no un modelo nuevo que instalar.
- **Ninguna familia aporta "independencia de errores" por sí sola.** *DT:* dos modelos de superfamilias distintas entrenados sobre los mismos datos y objetivos comparten sesgos; la complementariedad debe medirse (residuos, discrepancias), no asumirse. Este es el advertimiento explícito del encargo §4.

### 8.3 Regla de no acumulación

Se incorpora una familia solo si responde a un rol definido (base, observador, extractor, horizonte) con evidencia suficiente. Toda inclusión sin rol asignado queda fuera. Máximo operativo del prototipo: 4 modelos activos + 2 bases existentes.

---

## §9 RELACIÓN CON LA SECCIÓN 16 DEL ARCHIVO MAESTRO

### 9.1 Lectura actualizada de las derivaciones

- Las derivaciones SDV1/SDV2 y SDI1/SDI2 del maestro son hipótesis algebraicas sobre stems disponibles (HD, per maestro §16). No se rediselan aquí.
- *Corrección con impacto directo (RP, verificado en sesión 1):* la familia dry-vocal de Sucial/anvuew produce **voz principal seca + (coros + reverb)** como dos salidas, no "lead puro + residuo genérico". Esto significa que un residuo tipo SDI2 no debe interpretarse como "todo lo que no es voz" sin más: puede contener deliberadamente coros y reverberación vocal como material propio. Toda lectura de las derivaciones debe hacerse con esta partición en mente.

### 9.2 Aportaciones de las familias complementarias a las derivaciones

- *HIP-1.* El stem vocal de Mel-Band RoFormer puede servir como estimado alternativo de la voz principal para evaluar la magnitud de las discrepancias entre SDV1 y SDV2 (si ambos estimados divergen, la discrepancia del maestro no es un artefacto de un solo modelo).
- *HIP-2.* Un modelo dry-vocal de la partición "voz seca / (coros+reverb)" podría re-parametrizar las derivaciones de forma más interpretable: la rama seca aproxima la voz sin ambiente y la rama complementaria agrupa explícitamente coros + reverb. Requiere contrastar contra la convención del maestro antes de cualquier rediseño (no se hace en esta etapa, per encargo §9).
- *HIP-3.* El instrumental HT-Demucs como segunda opinión sobre el SDI permite auditar si las derivaciones SDI1/SDI2 difieren por información instrumental real o por residuo vocal. PVA.

### 9.3 Lo que ninguna familia resuelve documentalmente

La validez de las relaciones algebraicas en archivos reales (perdidas de codificación, mezclas dinámicas, límites de máscara) solo puede establecerse empíricamente. Ninguna ficha de la sesión 1 contiene evidencia sobre la exactitud de las derivaciones en audio real: marcado DESCONOCIDO en su totalidad.

---

## §10 SELECCIÓN DE CANDIDATOS

Cada candidato con los 8 campos del encargo. La disponibilidad en MVSEP se distingue de la disponibilidad de checkpoint upstream.

### 10.1 Prioritarios para SDV

**1) Mel-Band RoFormer (rol: observador de SDV)**
1. Familia: RoFormer multibanda (superfamilia RoFormer, nivel 2).
2. Características: transformador con espectrograma de banda melódica; checkpoints oficiales vocales/instrumentales.
3. Ventajas potenciales: única diferencia por fuente publicada a favor de la voz frente a BS-RoFormer; voces más suaves con loudness consistente (RP).
4. Limitaciones: bajo claramente inferior (RP); comparte inductivos con BS-RoFormer, por lo que sus errores pueden correlacionar con los del SDV (DT).
5. Evidencia: paper Mel-Band RoFormer (RP), ficha §4.2 del informe principal.
6. Disponibilidad: checkpoints públicos; en MVSEP sí (integrado en el ensamble oficial junto a BS-RoFormer y SCNet XL, RP).
7. Motivo complementario: aporta una segunda opinión vocal tonalmente distinta, útil para auditar qué pierde el SDV en timbre, respiraciones y matices.
8. A comprobar (PVA): respiraciones y colas frente al SDV; comportamiento en metal sinfónico y voces dobladas.

**2) SubRoformer (rol: observador parcial de SDV; fuerte en batería, no en bajo)**
1. Familia: RoFormer subbanda isométrica (nivel 2).
2. Características: paper, repo y checkpoints disponibles; licencia MIT (RP, verificado en sesión 1: arXiv:2611.08130).
3. Ventajas potenciales: batería sobresaliente (10,60 dB > BS-RoFormer, RP); herramienta para separar percusión de la señal instrumental en el eje C.
4. Limitaciones: bajo débil (9,18 dB, RP); sin evidencia de ventaja vocal sobre Mel-Band (DES); ecosistema de checkpoints menos maduro que BS/Mel-Band.
5. Evidencia: paper + benchmark propio de los autores (RP).
6. Disponibilidad: checkpoints upstream; presencia en MVSEP no confirmada en la verificación de sesión 1 (DESCONOCIDO — no confundir disponibilidad de modelo con disponibilidad de checkpoint en MVSEP).
7. Motivo complementario: el mejor dato publicado de percusión dentro de la superfamilia RoFormer.
8. A comprobar (PVA): si su batería sobresaliente se traslada a material real del proyecto; verificación de checkpoint en MVSEP.

**3) PolarFormer (rol: observador de espacialidad para SDV, condicional)**
1. Familia: atención en representación polar/rotatoria aplicada a MSS (ficha §4.4 del informe principal).
2. Características: propuesta reciente orientada a la codificación de espacialidad (RP en existencia; detalle de métricas limitado).
3. Ventajas potenciales: única familia de la lista con énfasis explícito en espacialidad, eje crítico para el SDV (reverb original y colas) y para la conservación de espacialidad instrumental del SDI.
4. Limitaciones: madurez muy inferior a RoFormer/Demucs; checkpoints y licencias poco documentados (DESCONOCIDO en su mayor parte).
5. Evidencia: preprint (RP); sin benchmark independiente localizado (DES).
6. Disponibilidad: no verificada en MVSEP (DESCONOCIDO).
7. Motivo complementario: condicional a que las pruebas confirmen que maneja espacialidad de forma genuina y no como reetiquetado de coordenadas.
8. A comprobar (PVA): disponibilidad de checkpoint real; si su atención polar mejora colas de reverb frente a los observadores ya asignados. Si no supera esa prueba, se excluye sin coste.

### 10.2 Prioritarios para SDI

**4) Demucs4 / HT-Demucs (rol: observador de SDI)**
1. Familia: inductivo temporal en onda (híbrido señal-espectrograma), nivel 1 frente a RoFormer.
2. Características: HT-Demucs y variantes (HT-Demucs FT); checkpoints oficiales de Meta (RP).
3. Ventajas potenciales: mejores variantes del eje instrumental según el benchmark de ZFTurbo (RP, ficha §4.7); arquitectura genuinamente distinta → mayor probabilidad de errores descorrelacionados con RoFormer (DT; no demostrado, PVA).
4. Limitaciones: transitorios/cuerpo mejor documentados que la supresión vocal; con voces complejas puede dejar fuga vocal (DES cuantitativo).
5. Evidencia: paper Demucs4 (RP), benchmark ZFTurbo (RP).
6. Disponibilidad: checkpoints públicos; en MVSEP sí (RP).
7. Motivo complementario: observador instrumental con máxima distancia arquitectónica respecto a las bases.
8. A comprobar (PVA): contaminación vocal residual frente a MVSEP Karaoke; conservación de ataques.

**5) BS-RoFormer (rol: ancla comparativa y opción instrumental)**
1. Familia: RoFormer banded, nivel 1 de la superfamilia.
2. Características: arquitectura de referencia del ensamble oficial de MVSEP (RP).
3. Ventajas potenciales: rendimiento global sólido y documentado; checkpoints abundantes.
4. Limitaciones: sin ventaja por fuente frente a Mel-Band en voz (RP); no aporta información nueva si ya está implícito en las bases del proyecto.
5. Evidencia: paper (RP), ficha §4.1.
6. Disponibilidad: checkpoints públicos; en MVSEP sí (RP).
7. Motivo complementario: referencia contra la que medir cualquier observador; posible extractor instrumental alternativo si SCNet no cubre alguna fuente.
8. A comprobar (PVA): solo si se le asigna rol de extractor; en otro caso no se instala.

**6) SCNet (rol: extractor + vía de limpieza; multifunción)**
1. Familia: red subbanda-causal (nivel 1 independiente de RoFormer y Demucs).
2. Características: reconstrucción por subbandas con causalidad; variantes de denoise, reverb y Karaoke SCNet XL IHF integradas en MVSEP (RP).
3. Ventajas potenciales: mejor valor individual en bajo (13,81 dB, MSST Bible, RP); presencia en piano (RP); triple función (extraer, limpiar, separar).
4. Limitaciones: sin desglose publicado para guitarras/teclados completos (DES); métricas propias limitadas fuera de la Bible.
5. Evidencia: paper SCNet (RP), ficha §4.5.
6. Disponibilidad: checkpoints públicos; en MVSEP sí (RP).
7. Motivo complementario: único candidato con evidencia simultánea en las tres funciones del encargo (SDI, extracción, limpieza).
8. A comprobar (PVA): su bajo frente al bajo del SDI en material real; comportamiento de la variante de limpieza intermedia (C3).

### 10.3 Extracción instrumental

- **SCNet (prioritario, ver §10.2-6).**
- **DeFormer (horizonte).** 1. Familia latente de nivel 1; 2. 12 familias de instrumentos en una pasada, Meta FAIR, ICLR 2027, liberado 15-12-2026; 3. cobertura única de mapeo masivo; 4. métricas modestas en MoisesDB, no integrado en MVSEP; 5. paper + liberación oficial (RP, sesión 1); 6. checkpoints públicos CC-BY-NC (restricción de licencia para uso del proyecto, a revisar por Cris); 7. permitiría extraer desde SDI teclados, vientos y otros sin entrenar cascadas por instrumento; 8. PVA: calidad real por instrumento frente a modelos dedicados; compatibilidad de licencia.

### 10.4 Candidatos multifunción

- **SCNet:** SDI (limpieza) + extracción + comparación (ver arriba).
- **BS-RoFormer:** ancla comparativa + extractor de reserva.
- Ninguna otra familia justifica presencia en más de un rol con la evidencia disponible (DT).

### 10.5 Excluidos con motivo

- **MDX23C:** variante metodológica dentro del ecosistema MDX/MSST (nivel 2); sus errores tienden a correlacionar con el ecosistema RoFormer donde ya tenemos observadores (DT). No aporta rol definido hoy. Reevaluable si la extracción de guitarras falla.
- **Acumulación de variantes de una misma superfamilia:** prohibido por el encargo §4; se respeta.

---

## §11 RECOMENDACIÓN DE PROTOTIPO INICIAL (sin implementar)

### 11.1 Diseño P1 — "bases + dos observadores + un extractor"

- **Bases (existen):** SDV (Reverb Removal) y SDI (MVSEP Karaoke). No se modifican.
- **Observador vocal:** Mel-Band RoFormer, stem de voz. Comparación con SDV: diferencias de timbre, respiraciones, colas.
- **Observador instrumental:** HT-Demucs FT, instrumental. Comparación con SDI: contaminación vocal, transitorios, cuerpo.
- **Extractor:** SCNet, bajo y piano desde el instrumental elegido (mix o SDI, según prueba de C1 vs C2).
- **Opcional condicionado:** PolarFormer, solo si aparece checkpoint verificable y su prueba de espacialidad lo justifica; de lo contrario queda fuera.

### 11.2 Hipótesis que pretende comprobar el prototipo

- **H1 (PVA):** El observador vocal de Mel-Band difiere del SDV en respiraciones/matices de forma sistemática y no ruidosa (si las diferencias son aleatorias, el observador no aporta valor).
- **H2 (PVA):** El instrumental HT-Demucs conserva transitorios que el SDI suaviza, y su residuo vocal es comparable o inferior al del Karaoke.
- **H3 (PVA):** La extracción SCNet desde el mix (C2) no es inferior a la extracción desde el SDI (C1) en bajo y piano; si C2 gana, la cascada se simplifica.
- **H4 (HIP):** Las discrepancias entre derivaciones del maestro (§16) son consistentes con la partición voz-seca / (coros+reverb) documentada en la familia dry-vocal, y no con residuos vocales genéricos.

### 11.3 Alternativas dejadas fuera y por qué

- **SubRoformer:** sin rol no cubierto por SubRoformer-batería vs SubRoformer-observación; su punto fuerte (batería) lo cubre HT-Demucs como observador instrumental. Se reevalúa solo si la batería de HT-Demucs falla en pruebas reales.
- **MDX23C:** nivel 2, correlación de errores con el ecosistema ya representado (DT). Reevaluable para guitarras.
- **PolarFormer:** fuera salvo prueba de disponibilidad y de espacialidad (ver §10.1-3).
- **DeFormer:** fase 2; licencia NC y ausencia en MVSEP lo excluyen del prototipo operativo.

### 11.4 Criterios de cierre del prototipo (documentales, sin ejecutar aquí)

El prototipo se considerará cerrado cuando: (a) cada observador haya demostrado o refutado diferencias sistemáticas frente a su base; (b) la elección C1/C2/C3 tenga un veredicto empírico; (c) la lectura de las derivaciones §16 esté actualizada con la partición de §9.1. Las decisiones de aceptación corresponden a Cris; la autoridad final, a Will (HD, per encargo).

---

## §12 REFERENCIAS DE LA PARTE 2

Referencias verificadas en la sesión 1 (detalle completo en §12 del informe principal): Mel-Band RoFormer (paper y checkpoints oficiales); BS-RoFormer (paper, ensamble oficial MVSEP); SubRoformer (arXiv:2611.08130, repo y checkpoints, MIT); SCNet (paper, MSST Bible, integración MVSEP); Demucs4/HT-Demucs (paper Meta, benchmark ZFTurbo Music-Source-Separation-Training); DeFormer (Meta FAIR, ICLR 2027, checkpoints CC-BY-NC); familia dry-vocal Sucial/anvuew (documentación del desarrollador).

Campos marcados DESCONOCIDO: disponibilidad de PolarFormer y de SubRoformer en MVSEP; desglose por guitarra/teclado; rendimiento de DeFormer por instrumento individual.

**FIN DE LA PARTE 2.**
