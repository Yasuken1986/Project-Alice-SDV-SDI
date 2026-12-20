# INFORME PRELIMINAR — MODELOS COMPLEMENTARIOS PARA SDV Y SDI

**Proyecto:** Nueva línea de investigación SDV-SDI (SDV-SDI_SGM)
**Dirección técnica:** Cris (ChatGPT) · **Investigación:** Alice AI
**Fecha de consulta de fuentes:** 2026-12-19
**Estado:** Investigación exploratoria. Sin decisiones de implementación aprobadas.

---

## 0. Marco, alcance y convenciones de evidencia

Este informe es **solo documental**: no ejecuta separaciones, no implementa código, no propone arquitectura definitiva. Responde al encargo de Cris: investigar si existen modelos especializados capaces de **complementar** (no sustituir) los separadores principales de SDV y SDI, y si la diversidad **arquitectónica** —no meramente de checkpoints— puede aportar información útil.

Cada afirmación se marca con su nivel de evidencia:

- **[DOC]** Hecho respaldado por documentación oficial o paper (verificado en fuente primaria).
- **[DEV]** Resultado publicado por el propio desarrollador (p. ej. SDR autodeclarado en Hugging Face).
- **[3RD]** Opinión o experiencia de terceros (comunidad, tests independientes).
- **[HIP]** Hipótesis propia de esta investigación (inferencia técnica razonada, no verificada).
- **[TEST]** Requiere prueba auditiva con las pistas de referencia antes de cualquier decisión.

El criterio del proyecto es perceptual: naturalidad del SDV y limpieza sin destrucción instrumental del SDI. **No se usa la métrica SDR como criterio de selección**, solo como indicador de contexto [DOC].

---

## 1. Modelos candidatos para SDV

### 1.1 Familia Reverb Removal (noreverb) — la hipótesis principal de Will

**Función documentada:** eliminación de reverberación de vocal (y de otros stems) con salidas múltiples por ejecución. La versión actual de MVSEP incluye varios modelos [DOC, fuente: mvsep.com algorithms + noticias 2026]:

| Modelo | Arquitectura | Nota documentada |
|---|---|---|
| MVSep Team (2026.07, BSRoformer) | BS-Roformer | Mejor del sitio en ambos datasets de validación (80 pistas); validado en 6 escenarios (reverb en vocal, drums, bass, other, simultáneo) sobre stems previamente limpiados con FoxJoy [DOC] |
| DeReverb stereo by anvuew (v2, MelRoformer) | Mel-Band Roformer | Variante del repositorio público de anvuew [DOC/DEV] |
| Sucial v2 (MelRoformer) / Sucial | Mel-Band Roformer | Ficha HF de Sucial/Dereverb-Echo: la salida "dry" **elimina también la mayor parte de las armonías**; la salida "other" contiene reverb/echo + coros [DOC] |
| Reverb removal by aufr33 and jarredou | MDX23C | Tercera arquitectura dentro de la misma tarea [DOC] |
| FoxJoy | VR (UVR) | Base de la validación original de MVSEP [DOC] |

**Stems confirmados por el uso de Will y coherentes con la documentación:** Restored (instrumental + voz central seca), Instrument, Reverb (voces laterales reverberantes — coincide con "other = reverb + armonías" de la ficha Sucial), NoReverb (voz central seca), Vocals (vocal completa) [DOC parcial + observación de Will; la lista exacta del desplegable queda **[TEST]**].

**Por qué es candidato para SDV:** si la experiencia auditiva de Will es favorable (hipótesis inicial H1), el modelo aporta un SDV donde la reverberación queda **explícita y separada** en lugar de oculta dentro del vocal: permite conservar, restituir o dosificar la reverb de la interpretación, que es exactamente la prioridad del proyecto [HIP a confirmar con pruebas].

**Riesgo documentado:** los modelos de dereverb de Sucial eliminan armonías junto con la reverb [DOC]. En metal sinfónico con coros, eso puede atentar contra la textura vocal. El stem "other" permite verificarlo y potencialmente reconstituir el vocal completo (NoReverb + Reverb ≈ Vocals).

### 1.2 DeEffect vocals (gilliaan) — candidato nuevo de alto interés

**[DOC]** Modelo de de-efectado y extracción vocal publicado en noticias MVSEP: recupera **voz líder limpia y seca** de grabaciones procesadas; elimina simultáneamente reverb, delay/echo, *vocal doubles* y sangrado de coros (*backing-vocal bleed*), suprimiendo además el instrumental. Funciona con efectos estéreo y mono; también elimina ruido de público.

**Por qué es relevante:** ataca de frente los dos defectos que más dañan al SDV en este proyecto — reverberación y contaminación instrumental — pero con una dirección opuesta a la de un dereverb puro: está orientado a **voz líder**, no a la vocal completa. Complementa a Reverb Removal: uno conserva el espacio, el otro lo extrae. Comparar ambas rutas sobre la misma pista es el experimento natural **[TEST]**.

**Riesgo:** "elimina vocal doubles" significa que puede borrar doblajes deliberados del arreglo. En Epica (coros doblados, voces dobles) es un defecto potencial serio. No hay métricas publicadas específicas para esta tarea [DEV parcial].

### 1.3 BS-Roformer 124 bands (MVSep Team)

- Líder del leaderboard Multisong: SDR vocals 12.33 / instrumental 18.64 [DOC].
- **Disponibilidad confirmada por el usuario** (captura 19:28, etiqueta "5 of 5 free runs left"): gratuito con cuota de ~5 ejecuciones/día para registrados; el texto oficial dice "temporalmente solo de pago" — discrepancia documental ya registrada en informes anteriores [DOC + evidencia de primera mano].
- Ofrece **niveles de fullness configurables** para vocal e instrumental en el propio formulario [DOC]. El fullness alto del vocal preserva más cuerpo/ambiente (a costa de posible sangrado, según la propia terminología del sitio: fullness vs. bleedless son ejes opuestos) [DOC].

**Para SDV:** candidato de ancla/validación (cuota limitada) y, si sus niveles de fullness altos suenan naturalmente, candidato principal potencial.

### 1.4 MelBand Roformer (vocals, instrumental) y variantes

- Paper: Mel-Band RoFormer (ByteDance, arXiv:2310.01809) [DOC]. Bandas Mel superpuestas; el paper reporta superioridad sobre BS-Roformer en vocals/drums/other y describe voces "más suaves, con loudness más consistente" [DOC].
- Variantes MVSEP: ver. 2024.10, viperx/aufr33, Bas Curtiz, unwa (v1e2, big beta), becruily (vocals/instrum fullness, "deux"), gabox; ver. 2025.01 (SDR 13.03 según página de algoritmos) [DOC].
- Las variantes de fullness están **declaradas "noisy"** por MVSEP: sesgo opuesto deliberado [DOC].

**Para SDV:** la familia con mejor compromiso calidad/coste (gratis, sin cuota observada en las variantes estándar). Las variantes fullness aportan candidatos sesgados para el consenso.

### 1.5 BS PolarFormer (PoPE)

- Paper: PoPE (Polar Coordinate Positional Embeddings), arXiv:2509.10534; versión MVSEP descrita como BS-Roformer con embeddings polares y **segmentos largos** (mejor manejo de contexto largo) [DOC].
- Multisong: SDR 12.02 (versión 124 bands); overlap=8 solo premium; la versión 124 bands **sin cuota observada** (captura 19:32 del usuario) [DOC + evidencia de primera mano].
- Aporta la función "dos stems adicionales con mayor fullness" [DOC].

**Para SDV:** tercera corriente arquitectónica con segmentos largos — útil para colas de reverb largas y pasajes sostenidos, típicos del metal sinfónico [HIP].

### 1.6 Sub Roformer

- Paper: SubRoformer: Subband Time-Domain Representation for Music Source Separation (Wu, Ding, Smaragdis, Kong; arXiv:2611.08130, nov. 2026) [DOC]. Representación de subbandas en **dominio del tiempo** (demodulación compleja + reducción de tasa), con módulo residual RoFormer y fusión con compuerta; cIRM por fuente.
- Resultados del paper (protocolo museval, MUSDB18-HQ test, 50 pistas): 10.63 dB promedio sin datos extra (objetivos específicos); 11.59 dB con 500 canciones extra, modelo único [DOC].
- Pesos oficiales: repos ArchiMickey/SubRoformer + Hugging Face; checkpoints base y "perceptually fine-tuned" [DOC].
- En MVSEP: Sub Roformer (SDR vocals 12.23) y "Sub Roformer high fullness by becruily" [DOC].

**Para SDV:** la representación subbanda temporal es una tercera vía de resolución tiempo-frecuencia (ni band-split heurístico ni Mel): los transitorios y ataques se procesan con resolución local mejorada [HIP]. Es la familia más joven del grupo (paper de este mes) — cautela: menos validación comunitaria.

### 1.7 MDX23C / MDX (UVR)

- MDX23C: arquitectura en dominio frecuencial del proyecto MDX/UVR (código en ZFTurbo/MSST, `mdx23c`) [DOC]. Full-band. MDX23C-InstVoc HQ elogiado por terceros para vocal/instrumental en rock/pop [3RD].
- En el ensamble oficial MVSEP 2023.09 forma parte del equipo vocal junto a Demucs4 y VitLarge23 [DOC].

**Para SDV:** observador discordante de bajo coste (arquitectura ajena a Roformer). Su rol no es ganar en SDR sino aportar votos de error no correlacionado.

### 1.8 Otros relevantes para SDV

- **MVSep Choir (choir, other)** y **MVSep SATB Choir** (soprano/alto/tenor/bass; SCNet y BS-Roformer, SDR internos 8.72/6.72 según ficha) [DOC]. **Limitación documentada:** SATB no funciona sobre mezclas completas — requiere "Extract vocals first" [DOC]. Para metal sinfónico (coros reales y sintetizados), muy pertinente: permite tratar el coro como material separado del lead.
- **Denoise MelBand Roformer (aufr33)**: SDR 27.99 en su tarea (repositorio HF) [DEV]; disponible en MVSEP según guías comunitarias [3RD].
- **Aspiration (Sucial, MelBand, SDR aspiration 9.85)** [DEV]: separa aspiraciones/respiraciones del resto. Pesos públicos en HF (licencia CC-BY-NC-SA 4.0). Su presencia en el desplegable MVSEP: **por confirmar** [TEST].

---

## 2. Modelos candidatos para SDI

### 2.1 Instrumental por resta de fase (Instrumental — vocal subtraction)

- **[DOC]** MVSEP reconstruye el instrumental como *mix − vocals* invirtiendo la polaridad del vocal: "el resultado conserva la fase de la mezcla original; transitorios más limpios que la salida instrumental directa del modelo".
- **[DOC]** El algoritmo "Clean Inverted Vocals" existe precisamente para limpiar los artefactos de esa resta — MVSEP reconoce el problema como conocido.
- **[3RD]** Guías de UVR describen el flujo estándar: vocal → karaoke → de-echo, y "volver a procesar el stem sin drums con un modelo vocal para restar la vocal residual" — la resta de contaminación es práctica establecida.

**Para SDI:** conserva transitorios mejor que el instrumental directo del modelo — crítico para "recuperar ataques debilitados". Es además la base algebraica de las igualdades del usuario (SDI2 = M − C − D).

### 2.2 MVSep Karaoke (lead/back vocals)

- **[DOC]** Comportamiento: separa el lead vocal dejando los coros junto al instrumental; lead aislado como archivo aparte; opción "Extract vocals first" entrega los backings en archivo separado. Cinco modelos: aufr33/viperx (SDR lead 10.22), MVSep Team (10.41 / back 6.61), becruily, gabox, fusión; y **BS Roformer 124 bands (MVSep Team), SDR 10.77** (2º del leaderboard; cuota limitada de 5/día según el usuario).
- **[DOC]** Modelo premium "Lead/backing vocals (two-stage)": extrae primero el vocal y luego separa lead/back "porque un vocal limpio se separa mucho mejor que ejecutar el karaoke sobre la mezcla completa" — evidencia oficial de que la cascada mejora el resultado.
- **[DOC]** MDX-B Karaoke (UVR): dos versiones, una directa sobre la mezcla y otra dos etapas (mejor calidad y permite separar backings aparte) — mismo principio, arquitectura y pesos distintos, ejecutable gratis en UVR local.

**Para SDI:** la hipótesis H2 de Will (Karaoke como base de un SDI con menos contaminación vocal) tiene sustento estructural: el stem A (back-instrum) y el B (instrumentally) ofrecen dos niveles distintos de limpieza vocal, intercambiables o combinables [HIP].

### 2.3 Modelos por instrumento (reparación de SDI)

- **MVSep Bass** (HTDemucs4 / BS Roformer / SCNet XL), **MVSep Drums** (3 variantes), **DrumSep** (BS Roformer por jarredou, 5 stems: kick/snare/cymbals/toms + hh/ride/crash), **MVSep Synth**, **MVSep Piano** (MDX23C, MelRoformer, SCNet Large), **BS Roformer by gilliaan** (strings, SDR 4.69 [DEV]), **MVSep Woodwind**, **BS Roformer SW** (vocals/bass/drums/guitar/piano/other) [DOC].
- **[DOC]** MVSEP documenta explícitamente el flujo de dos etapas para batería: "primero extraer los drums con la mejor modelo MVSep, luego separarlos con DrumSep".
- **[3RD]** Demucs htdemucs_6s: stems de piano/guitarra "con mucho sangrado y artefactos" (palabras de Meta en el repo oficial).

**Para SDI:** no separan voz/música, pero permiten **verificar y reparar** instrumentos debilitados en el SDI (p. ej., si las cuerdas sinfónicas se degradaron en el instrumental, extraerlas aparte permite comparar, auditar y reconstruir parcialmente) [HIP].

### 2.4 DTTNet 53 stems (BS-Roformer base)

- **[DEV]** Release v1.0.23 de ZFTurbo/MSST: modelo de 53 stems (incluye 'back-vocal', 'vocals', instrumentos individuales). Advertencias del propio autor: intensivo en memoria (≥16 GB VRAM), rendimiento por stem inferior a los modelos especializados, los stems **no suman la mezcla** (solapamientos). Ejecutable solo localmente.
- **[HIP]** Útil como mapa de "qué contiene el SDI" (auditoría por instrumento), no como separador de producción.

### 2.5 Coro y voces múltiples

- **MVSep Choir**, **SATB Choir** (ver 1.8) y **Medley Vox** (separación de varios cantantes en un mismo track) [DOC]. Para coros sintetizados tipo Epica/Tristania, el binomio Karaoke + Choir/SATB ofrece una vía de segmentación fina del material vocal [HIP].

---

## 3. Modelos complementarios de uso general

| Modelo / herramienta | Función | Disponibilidad | Evidencia |
|---|---|---|---|
| **DeEffect vocals (gilliaan)** | Recuperar voz líder seca: quita reverb, echo, doubles, bleed de coros | MVSEP | [DOC] |
| **Reverb Removal (6 modelos)** | Extraer/separar reverberación vocal y de stems | MVSEP | [DOC] |
| **Denoise MelBand (aufr33)** | Supresión de ruido | MVSEP/HF | [DEV] |
| **MVSep Crowd removal** | Eliminar aplausos, silbidos, público | MVSEP | [DOC] |
| **SC-Former (MVSep)** | 4 stems: encoder-decoder SCNet + capas duales tipo RoFormer con atención rotatoria temporal y frecuencial — arquitectura propia nueva del sitio | MVSEP | [DOC] |
| **MVSep Ensemble (2025.06.30)** | Ensamble multi-modelo de plataforma (13.67 SDR medio según TelkNet citando MVSEP) | MVSEP | [DOC/3RD] |
| **XLANCE-MSR (MSR Challenge 2025, 1er puesto)** | Restauración de fuentes: separación secuencial de BS-Roformers + denoise + dereverb + reconstrucción; intenta recuperar fuentes "secas" previas a la producción | Código abierto MIT (github.com/ModistAndrew/xlance-msr); en TelkNet con créditos de pago | [DOC/DEV] |
| **SAM Audio (Meta)** | Separación general guiada por prompt (texto/visual/espacio temporal); SOTA reportado en suites diversas | Código y checkpoints públicos (facebookresearch/sam-audio) | [DOC] |
| **SonicMaster** | Restauración/producción generativa con control por texto | Investigación (Sony) | [DOC] |
| **DeFormer (ICLR 2027)** | 12 grupos de instrumentos, 6.59 dB cSDR; interacción entre fuentes | Paper (arXiv:2612.27220), en revisión de adopción | [DOC] |
| **Moises** | Backing vocals: mejor según test independiente de 7 herramientas | Plataforma de pago (plan free limitado) | [3RD] |
| **AudioShake** | Vocal SDR 13.5 (MUSDB-HQ) según test de terceros | Pago | [3RD] |
| **LALAL.AI** | Transitorios consistentes según MusicTech | Pago | [3RD] |
| **UVR5 / MSST / audio-separator** | Ejecución local gratuita de las familias MDX, Demucs, Roformer | Gratis, código abierto | [DOC] |

**Nota sobre MSR:** el MSR Challenge 2025 demuestra que restaurar fuentes "originales sin procesar" es fundamentalmente distinto de separar stems: bass resultó el stem más fácil (4.59 dB) y percusión el más difícil (0.29 dB) [DOC]. Para este proyecto, la lección es que "recuperar detalles debilitados" vía restauración generativa tiene costes de fidelidad: los sistemas MSR ganadores producen material **más seco y menos procesado que el disco** — opuesto a la prioridad de naturalidad del SDV [HIP].

---

## 4. Qué problema concreto puede resolver cada modelo

| Problema del proyecto | Modelo(s) propuestos | Mecanismo |
|---|---|---|
| Reverb vocal oculta en SDV / SDV "seco" de más | Reverb Removal (Team/anvuew v2/Sucial v2) | Separa componente reverberante en stem propio (restaurable) |
| Voz líder con eco y dobles; sangrado de coros en SDV | DeEffect vocals (gilliaan) | De-efectado orientado a lead vocal |
| Coros contaminando el SDV | MVSep Karaoke (lead/back); MDX-B Karaoke; Choir/SATB | Separación lead vs. backing sobre el vocal |
| Sangrado vocal residual en SDI | Karaoke (stem B instrumentally); resta de fase; Inst Main/HQ de UVR | Limpieza en dos niveles + resta |
| Transitorios debilitados en SDI | Instrumental por inversión de fase (fase de la mezcla) | Reconstrucción con fase original |
| Instrumento sinfónico degradado (cuerdas, coros instrumentales) | MVSep strings/bass/drums/synth/piano, DrumSep | Auditoría y reparación por instrumento |
| Ruido o artefactos localizados | Denoise MelBand; Crowd removal | Supresión selectiva |
| Verificar qué contiene cada stem | DTTNet 53 stems; SATB | Mapa de contenido |
| Aspiraciones/respiraciones dañadas | Aspiration (Sucial) | Separación de aspiraciones [TEST] |

---

## 5. Qué información puede perder o alterar cada modelo

| Modelo | Pérdida/alteración documentada o plausible |
|---|---|
| Reverb Removal (Sucial/anvuew) | Elimina también armonías (backings) junto con la reverb [DOC — ficha HF]; riesgo en coros |
| DeEffect vocals | Elimina dobles vocales deliberados; puede sobre-suprimir [HIP, sin métricas publicadas] |
| Karaoke lead/back | El lead conservado lleva fuga de backings y viceversa (residuos Δ) [HIP — coherente con SDR back 6.61] |
| Resta de fase (instrumental) | Artefactos de sibilancias/transitorios conocidos (existencia de "Clean Inverted Vocals" como prueba) [DOC] |
| Dry acapella (premium) | Versión "de-reverbed" — altera el carácter espacial por diseño [DOC] |
| Modelos fullness altos | Fullness alto ↔ menos "bleedless": gana cuerpo, gana posible sangrado [DOC — terminología oficial] |
| Denoise | Puede "ahogar" partes del vocal (experiencia de terceros con MDX Denoise) [3RD] |
| MDX Inst HQ5 | Artefactos de "chirping" reportados por usuarios [3RD] |
| Ensamble automático de plataforma | Suaviza decisiones: puede atenuar detalles distintivos; caja cerrada (no documentado cómo) [DOC/DESCONOCIDO] |
| MSR/restauración generativa (XLANCE-MSR, SonicMaster) | Produce material más seco que el original; riesgo de alteración tímbrica y de contenido (generativo) [DOC/HIP] |

---

## 6. Compatibilidad, disponibilidad, coste y requisitos técnicos

### 6.1 MVSEP (ruta principal)
- Plan gratuito: 50 separaciones/día (reponen cada 24 h), 10 min por archivo, WAV 16-bit / FLAC 16-bit, 1 trabajo concurrente, API limitada [DOC]. Modelos limitados nuevos: ~5 ejecuciones/día (BS Roformer 124 bands confirmado por captura; el usuario confirma que todos los modelos limitados nuevos comparten esa modalidad — la cuota es **por modelo** según la segunda captura: PolarFormer 124 no mostraba contador) [evidencia de primera mano].
- Premium documentado: Dry acapella (de-reverbed), Ensemble vocals+instrumental 124-bands weighted, Lead/backing two-stage, overlap=8 de PolarFormer [DOC].
- Accesible desde Android por navegador; hay bot de Discord [DOC].

### 6.2 Ejecución local (UVR5 / MSST / audio-separator)
- UVR5: Windows/Mac/Linux, GPU opcional, MDX-Net corre en CPU (lento pero viable) [DOC].
- MSST: Python + PyTorch; los modelos Roformer pesan cientos de MB a varios GB y los instructores recomiendan GPU (DTTNet: ≥16 GB VRAM) [DEV].
- **Android/Termux:** solo CPU. Inferencia local de Roformer sobre CPU de móvil es **impracticable en tiempo razonable** [HIP — no hay referencia publicada de ejecución de BS-Roformer en Termux; se declara como estimación, no hecho]. MDX-Net en ONNX por CPU es el único local plausiblemente usable para piezas pequeñas [HIP]. **Consecuencia:** MVSEP web sigue siendo la vía de ejecución práctica del proyecto; lo local queda para modelos ligeros y verificaciones algebraicas (restas, alineación), que sí son triviales en cualquier entorno.

### 6.3 Licencias
- BS/Mel-Band Roformer: papers ByteDance; implementaciones y pesos con licencias variadas (algunas no comerciales, p. ej. Sucial CC-BY-NC-SA 4.0 [DOC]). Uso de investigación sin redistribución: sin problema documentado; **no asumir** que un modelo en una plataforma permite descargar sus pesos [instrucción cumplida].

---

## 7. Estrategias posibles de combinación (análisis, no implementación)

1. **Paralelo (mismos modelos sobre la mezcla):** ya estudiado en el informe de consenso anterior. Aporta diversidad de error pero no corrige defectos específicos. Coste: N ejecuciones.
2. **Principal + auxiliar (cascada selectiva):** aplicado sobre el *stem* y no sobre la mezcla. Evidencia oficial a favor: "Lead/backing two-stage" (un vocal limpio se separa mejor que la mezcla) [DOC] y el flujo drums→DrumSep [DOC]. Riesgo: cada paso añade artefactos propios; el encargo pide demostrar ventaja antes de adoptar — acuerdo.
3. **Combinación selectiva (por ventanas/bandas/canales):** la dispersión entre candidatos (SDV1 vs SDV2, etc.) como mapa de confianza local; ya fundamentada estadísticamente en el informe de fusión. No requiere decidir ahora.
4. **Derivaciones algebraicas:** las igualdades del usuario (M−B, M−A+D, M−C−D…) son derivaciones de este tipo, con ventaja de coste cero y alineación garantizada (mismos stems de una ejecución). Su estudio se recoge en el Anexo.
5. **Uso independiente por objetivo (cadena SDV ≠ cadena SDI):** la evidencia acumulada lo favorece: SDV se beneficia de conservar espacio (Reverb Removal con reverb restituible; fullness alto), SDI de limpieza y transitorios (karaoke instrumentally + resta de fase). **[HIP — recomendación preliminar, no decisión]**

Riesgos de cascada evaluados: acumulación de artefactos (cada modelo es una aproximación; errores se suman), cambios de fase (mitigables si la resta usa la fase de la mezcla [DOC]), latencia (irrelevante en offline), alteración tímbrica (principal riesgo de dereverb/deeffect — medible solo auditivamente).

---

## 8. Riesgos de combinar modelos

1. **Cascadas multiplicativas de error:** dos modelos en serie = el error del segundo se aplica sobre un stem ya contaminado. Solo la evidencia oficial del two-stage karaoke avala una cascada de dos pasos; más allá, cada caso debe justificarse [DOC/HIP].
2. **Falso paralelismo:** family Roformer (BS/Mel/Polar/Sub) comparten el núcleo transformer+RoPE: sus errores pueden estar correlacionados aunque la partición espectral difiera [HIP — el encargo pide expresamente no asumir independencia; se cumple].
3. **Restas con stems de modelos distintos:** solo son válidas con alineación muestral idéntica (mismos sr, longitud, desplazamiento cero). Dentro de una misma ejecución de MVSEP está garantizado; entre ejecuciones, verificar [DOC/HIP].
4. **Formato:** WAV 16-bit introduce error de cuantización ~−96 dB, inaudible frente a errores de modelo (~12 dB SDR) [DOC aritmética].
5. **Cuota:** cualquier estrategia multi-modelo debe presupuestar los ~5 usos/día de los modelos limitados; no "gastar" la cuota en repeticiones triviales [evidencia de primera mano].
6. **Caja cerrada:** el ensamble interno de MVSEP no está documentado; no puede contarse como evidencia de cómo combinar [DESCONOCIDO].

---

## 9. Evaluación de las hipótesis iniciales

| # | Hipótesis | Veredicto preliminar | Base |
|---|---|---|---|
| H1 | Reverb Removal como base de un SDV natural | **Plausible, condicionada.** Estructuralmente ideal (reverb explícita y restituible); riesgo documentado: elimina armonías junto con reverb. Debe contrastarse con DeEffect y con fullness alto de Roformers | [DOC + TEST] |
| H2 | MVSep Karaoke como base de un SDI poco contaminado | **Plausible, con matiz.** El stem B (instrumentally) es por diseño el más limpio; el stem A conserva coros (ventaja musical para metal sinfónico). La variante 124 bands (cuota limitada) tiene el mejor SDR | [DOC + TEST] |
| H3 | Otros modelos especializados pueden corregir defectos concretos | **Confirmado en estructura:** DeEffect, dereverb, karaoke, choir, instrumentos, denoise existen y están documentados con funciones específicas. Que funcionen bien *en estas canciones* queda abierto | [DOC + TEST] |
| H4 | Conviene una cadena distinta para SDV y otra para SDI | **Recomendación preliminar en ese sentido** (ver §7.5). Ningún modelo único cubre bien ambas prioridades | [HIP] |

Modificación propuesta a H1: reformular como "Reverb Removal como base de SDV **con opción de restituir** la reverb extraída", no como "base de un SDV más seco". Esto preserva la naturalidad como criterio rector.

---

## 10. Recomendaciones preliminares y alternativas descartadas

### 10.1 Qué merece pasar a una futura fase de pruebas (prioridad razonada)

1. **Reverb Removal (MVSep Team 2026.07 BSRoformer)** sobre una pista de referencia (Lethean River): verificar stems A–E reales, medir si SDV2 (M−A+D) suena natural y si la reverb extraída (C) es reconstituible sin artefactos [TEST].
2. **DeEffect vocals (gilliaan)** sobre la misma pista: comparar contra el anterior en los criterios del §6 del encargo (respiraciones, consonantes, timbre, espacialidad) [TEST].
3. **MVSep Karaoke — BS Roformer by MVSep Team (gratuito)** con "Extract vocals first": caracterizar A/B/C/D/E y las fugas Δ; decidir si el SDI base es B o A−restas [TEST].
4. **MelBand Roformer (2025.01 o ver. 2024.10)** como separador principal paralelo: ancla de comparación sin coste de cuota [TEST].
5. **BS PolarFormer 124 bands** como tercera corriente gratuita ilimitada (según captura) para el futuro consenso [TEST].
6. **Gasto de cuota planificado** para BS Roformer 124 bands: pistas canónicas como validación de techo (1 uso), rotación de variantes de fullness (resto) [HIP].

### 10.2 Alternativas descartadas o aplazadas, con justificación

- **SonicMaster y restauración generativa para SDV:** descartadas por ahora — alteran contenido por diseño (generativo) y su material es "más seco que el disco", contrario a la prioridad de naturalidad [DOC/HIP].
- **XLANCE-MSR:** aplazada — potente (1er puesto MSR) pero orientada a deshacer la producción (dry), con salida "menos procesada que el disco"; podría dañar precisamente lo que el proyecto quiere conservar. Revisable si el proyecto decide explorar "desproducción" [HIP].
- **BandIt Plus / DnR:** irrelevante (tareas cinematográficas speech/music/sfx) [DOC].
- **Spleeter:** obsoleto frente al estado del arte [DOC/3RD].
- **Moises/AudioShake/LALAL.AI:** descartadas como vía principal (de pago, caja cerrada, sin pesos); Moises queda como referencia de terceros para backing vocals [3RD].
- **SAM Audio / DeFormer:** vigilancia tecnológica — prometedores (prompting general, 12 stems) pero con requisitos de cómputo y madurez incompatibles con el flujo actual; los checkpoints de SAM Audio son públicos pero pesados [DOC/HIP].
- **Demucs como separador principal:** descartado por SDR; retenido como observador discordante de bajo coste [DOC/3RD].

---

## 11. Fuentes y enlaces verificables (consultados 2026-12-19)

**Papers (primarios):**
- BS-RoFormer: arXiv:2309.02612 (ByteDance; 1er puesto SDX23) — arxiv.org/abs/2309.02612
- Mel-Band RoFormer: arXiv:2310.01809 — arxiv.org/abs/2310.01809 (voces "más suaves"; superior en vocals/drums/other)
- PoPE / BS PolarFormer: arXiv:2509.10534 (vía release notes de ZFTurbo v1.0.20)
- SubRoformer: arXiv:2611.08130 (nov. 2026; repos oficial ArchiMickey/SubRoformer)
- HT Demucs: arXiv:2211.08553 (repo facebookresearch/demucs)
- SCNet: "Sparse Compression Network for Music Source Separation" (Tong et al., 2024; citado en MVSep Quality Checker paper)
- MSR Challenge 2025: resumen del challenge (Helin Wang, catalyzex) y sistema ganador XLANCE (github.com/ModistAndrew/xlance-msr)
- DeFormer: arXiv:2612.27220 (ICLR 2027)

**Plataforma y documentación oficial:**
- MVSEP algoritmos: mvsep.com/en/algorithms (karaoke, resta de fase, Clean Inverted Vocals, SC-Former, coro/SATB, instrumentos, ensambles)
- MVSEP noticias: mvsep.com/news/69 (DeEffect, 124 bands, DrumSep jarredou, fullness, multichannel)
- MVSEP calidad: mvsep.com/quality_checker/ (Multisong, MUSDB18, métricas Bleedless/Fullness; paper: TISMIR 10.5334/tismir.366)
- Hugging Face: Sucial/Dereverb-Echo_Mel_Band_Roformer; Sucial/Aspiration_Mel_Band_Roformer; anvuew (dereverb/karaoke); KimberleyJensen/Mel-Band-Roformer-Vocal-Model
- ZFTurbo/Music-Source-Separation-Training (releases: SubRoformer weights, DTTNet 53 stems, PolarFormer)
- ZFTurbo/MVSEP-MDX23-music-separation-model

**Terceros (opinión, no evidencia):**
- MusicTech — test de 9 separadores (mvsep "bs_reformer_mt_81_vocals" destacado en voces)
- aimusicpreneur — test de 7 herramientas (Moises mejor en backing vocals; AudioShake 13.5 dB)
- Guías UVR (GitHub discussions #689; audiosex.pro) — cadenas de limpieza vocal, artefactos conocidos
- aihub.gg / RVC docs — flujos de dataset (UVR-DeEcho-DeReverb, karaoke UVR)

**Evidencia de primera mano del usuario:** capturas 19:28 (BS Roformer 124 bands: "5 of 5 free runs left") y 19:32 (BS PolarFormer 124 bands sin contador de cuota); verificación auditiva propia de las igualdades.

---

# ADENDA — DIVERSIDAD DE ARQUITECTURAS

## A.1 Principio de funcionamiento y diferencias entre familias

| Familia | Principio | Diferencia respecto a las demás |
|---|---|---|
| **BS-Roformer** | Divide el espectrograma complejo en ~62 subbandas NO superpuestas (heurísticas: más resolución en graves); transformers jerárquicos con RoPE modelan intra-banda e inter-banda; estima máscaras complejas por banda | Partición de bandas empírica y fija; resolución máxima en graves |
| **Mel-Band Roformer** | Misma columna vertebral Roformer+RoPE, pero proyecta a ~60 bandas Mel **superpuestas** (escala perceptual) | Cambia solo el front-end; el paper reporta vocal/drums/other mejores y voz "más suave, loudness más consistente"; pero **peor en bass** (entrenamiento lento, excluido de sus resultados) |
| **BS PolarFormer** | BS-Roformer con embeddings de posición en **coordenadas polares** (PoPE) | Misma partición, codificación posicional distinta → manejo de **contexto largo** (segmentos más largos); su diferencial documentado es temporal, no espectral |
| **SubRoformer** | Representación de **subbanda en dominio del tiempo** (demodulación compleja, reducción de tasa) + módulo residual RoFormer sobre rasgos comprimidos temporalmente, fusión por compuerta, máscara compleja | Cambia la representación de entrada (tiempo→subbandas→tiempo), no solo el front-end: resolución tiempo-frecuencia adaptativa por subbanda |
| **SCNet / SCNet XL / SC-Former** | Compresión dispersa del espectrograma (densidad de información uniforme, no sesgada al rango vocal) + red dual-path; SC-Former añade atención rotatoria tipo RoFormer | Vista "informacional" del espectro: no concentra capacidad en la banda vocal; según el paper del Quality Checker, SCNet supera en bass/drums/other mientras Roformers ganan en vocal |
| **MDX23C / MDX** | Dominio frecuencial convolucional-transformer del ecosistema MDX/UVR (SDX23) | Familia de entrenamiento y época distintas; observationalmente menos exacta pero menos correlacionada con Roformer |
| **HTDemucs** | Doble U-Net (waveform + espectrograma) con transformer **cross-domain** en el cuello | Trabaja en dominio del tiempo y de la señal hibridada: perfil de error estructuralmente distinto (SDR menor, transitorios "más naturales" según terceros) |

**[DOC]** La afirmación "una arquitectura diferente implica errores independientes" es **falsa como regla**: BS y Mel comparten núcleo y datos afines; Polar/Sub comparten el módulo RoFormer residual. La diversidad debe demostrarse por comportamiento, no asumirse por pedigree.

## A.2 Modelos disponibles y especialidades (por familia)

- **BS-Roformer:** vocals/instr (2025.07, 124 bands), karaoke 124 (10.77), reverb (MVSep Team 2026.07), instrumentos (strings, bass, drums), 53-stem DTTNet, DeEffect.
- **Mel-Band:** vocals (viperx/aufr33, 2025.01, 13.03), fullness (unwa, becruily, gabox), karaoke (aufr33/viperx), dereverb (anvuew v2, Sucial v2), denoise, aspiration.
- **PolarFormer:** vocals/instr (12.02, 124 bands), stems de fullness adicionales.
- **SubRoformer:** vocals/instr (12.23), high fullness (becruily); pesos oficiales locales (12.69 voc / 11.59 mean MUSDB+500).
- **SCNet:** XL (11.83), XL IHF, Large, karaoke (becruily SCNet XL IHF), SATB, instrumentos.
- **MDX:** MDX23C, InstVoc HQ, Kim vocal 1/2, MDX-B Karaoke.
- **Demucs:** htdemucs, _ft, _6s, Demucs4 vocals 2023.

## A.3–A.5 Potencial SDV / SDI y defectos por familia (con nivel de evidencia)

| Familia | Potencial SDV | Potencial SDI | Defectos conocidos/inferidos | Evidencia de errores distintos |
|---|---|---|---|---|
| BS-Roformer | Alto (SDR máx.); fullness configurable | Alto; transitorios por resta de fase | Gating/artefactos de banda [3RD]; sesgo de partición heurística en agudos | — |
| Mel-Band | Alto; voz "más suave" (paper) | Bueno; **peor en bass** (documentado en paper) | Variantes fullness ruidosas (declarado) | Paper: mejoras vocales +0.43/+0.58 dB vs BS [DOC] |
| PolarFormer | Alto; contexto largo para colas | Alto | Menos maduro; overlap premium | Comportamiento distinto bajo chunks largos [DOC — "SDR from chunk size"] |
| SubRoformer | Alto; resolución local de transitorios | Alto | Novelísimo; validación comunitaria mínima | Paper: 10.63 sin extra vs 10.02 BS comparado [DOC] |
| SCNet | Medio-alto | **Alto en bass/drums/other** (paper del Quality Checker) | Vocal ligeramente inferior a Roformers [DOC] | SCNet > Roformer fuera de la banda vocal [DOC] |
| MDX | Medio (full-band, sin artefactos graves según 3RD) | Medio | Menor SDR; chirping en Inst HQ5 [3RD] | Familia y época de datos distintas [HIP→comprobar] |
| Demucs | Medio-bajo | Medio-bajo | SDR bajo | Perfil estructuralmente distinto (waveform) [DOC] |

## A.6 Combinaciones entre familias (las seis pedidas)

| Par | Análisis | Riesgo principal | Rol sugerido |
|---|---|---|---|
| BS + Mel | Máxima calidad combinada; ensamble oficial los usa juntos | Correlación de núcleo (mismo transformer+RoPE) | Principal (SDV) |
| BS + Polar | Contextos largos como segundo criterio | Comparten band-split | Polar como "observador de colas" |
| BS + Sub | Distinta representación (espectral vs. subbanda temporal) — la diferencia arquitectónica **más profunda** disponible en MVSEP | Sub poco validado | Sub como observador de transitorios |
| Mel + Polar | Complemento temporal (chunk) + perceptual (mel) | Correlación parcial | Apoyo SDV |
| Mel + Sub | Igual que BS+Sub | — | Apoyo |
| Polar + Sub | Las dos vías no-band-split heurístico | Ambas novedosas | Vigilar |

**Complementariedad real observada vs. hipotética:** el ensamble oficial (BS + Mel + SCNet XL IHF) y su ganancia documentada de SDR es la única **evidencia publicada** de que combinar familias mejora resultados [DOC]. Todo lo demás — incluida la hipótesis de que Sub/Polar aportan errores decorrelacionados — es **[HIP]** y requiere validación auditiva y, eventualmente, medición (correlación de residuos sobre las pistas de referencia).

**Selección preliminar de combinaciones a probar (cuando toque):**
1. Principal SDV: **Reverb Removal (Team)** ± **Mel-Band (2025.01)** — comparación de naturalidad.
2. Principal SDI: **Karaoke (Team, gratis)** → stem B, con **resta de fase** como variante de transitorios.
3. Observadores para consenso: **Sub Roformer**, **PolarFormer 124**, **SCNet XL**, **MDX23C**, **Demucs4** (uno por corriente arquitectónica).
4. Apoyo puntual: **DeEffect**, **Choir/SATB**, instrumentos.

---

# ANEXO — EVALUACIÓN DE LAS NOTAS DEL USUARIO (IGUALDADES DE STEMS)

Material: las derivaciones de Reverb Removal y Karaoke (formulario del 2026-12-19), verificadas auditivamente por Will.

1. **¿Son correctas las relaciones según el funcionamiento real?** Parcialmente confirmable por documentación: MVSEP define varios stems como complementos por resta (karaoke two-stage, instrumental por inversión de fase [DOC]) y la ficha Sucial confirma la composición "other = reverb + armonías" [DOC]. Las igualdades son, por tanto, **estructuralmente coherentes** con el diseño del sitio, aunque la lista exacta de stems por modelo sigue pendiente del desplegable [TEST].
2. **¿Qué contiene realmente cada salida?** Documentado parcialmente (dry/other en Sucial; lead/back en karaoke). El resto, por verificar con audio.
3. **¿Aportan información complementaria las derivaciones?** Sí en principio: SDV1 (M−B) y SDV2 (M−A+D) construyen el mismo objetivo desde restas distintas → perfiles de error distintos [HIP]. Pero **no deben tratarse como votos independientes**: ambos provienen del mismo modelo y sus errores comparten origen — exactamente la advertencia del encargo [cumplida].
4. **¿La diferencia entre derivaciones predice errores reales?** Hipótesis: la discrepancia local (SDV1−SDV2) es un candidato a mapa de confianza, pero puede reflejar desacuerdo de rutas, no error. Distinguible solo empíricamente: si la discrepancia se correlaciona con artefactos audibles en las pistas de referencia, sirve; si no, es ruido estructural [TEST].
5. **¿Combinar salidas de familias distintas ofrece ventaja demostrable?** La única demostración publicada es el ensamble oficial (SDR superior) [DOC]. Ventajas perceptuales: no demostradas; el encargo prohíbe recomendar promedios sin ventaja demostrada — se respeta.

---

## Cierre

Recomendación final de esta fase: **validar auditivamente (1) Reverb Removal Team sobre Lethean River, (2) DeEffect sobre la misma, (3) Karaoke Team con extract-first, antes de fijar la arquitectura de cadenas SDV/SDI.** Todo lo demás queda a la espera de esa evidencia. La diversidad arquitectónica útil —no la cantidad de modelos— es el criterio rector: cuatro familias Roformer no son cuatro opiniones; son, a lo sumo, dos.

*Informe preparado por Alice AI para revisión de Cris. Ninguna decisión de implementación se ha tomado ni se tomará sin aprobación expresa.*
