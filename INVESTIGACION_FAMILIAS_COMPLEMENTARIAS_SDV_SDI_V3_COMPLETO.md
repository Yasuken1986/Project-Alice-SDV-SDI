# INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.md

**Proyecto:** SDV-SDI_SGM — Proyecto Alice
**Dirección técnica:** Cris (ChatGPT) · **Propietario:** Will · **Investigadora:** Alice AI
**Fecha original:** 19 de diciembre de 2026 · **Revisión:** V3.1 — corrección documental (19-12-2026)
**Estado:** VERSIÓN CORREGIDA Y SINCRONIZADA con `MATRIZ_COMPARATIVA_FAMILIAS_V3.csv` (versión revisada). Investigación documental y técnica preparatoria.
**Destinatario del análisis:** Cris (ChatGPT), bajo autoridad final de Will.

> Este documento está dirigido a auditoría técnica. No implementa código, no procesa audio, no ejecuta separaciones, no declara ganadores. La decisión de aceptación, selección de candidatos y siguiente etapa corresponde a Cris. El prototipo P1 (§11) es una propuesta experimental: no constituye una arquitectura aprobada y no autoriza implementación ni procesamiento de audio.

---

## 0. Convenciones de evidencia

| Etiqueta | Significado |
|---|---|
| **HD** | Hecho documentado (verificado en fuente primaria: repo oficial, paper, interfaz de MVSEP) |
| **RP** | Resultado publicado (métricas o afirmaciones declaradas por desarrolladores o benchmarks de terceros) |
| **DT** | Deducción técnica (inferencia razonada a partir de hechos documentados) |
| **HIP** | Hipótesis (propuesta razonada sin evidencia cuantitativa propia) |
| **DES** | Desconocido (no verificable con las fuentes disponibles) |
| **PVA** | Pendiente de validación auditiva |
| **NO EVALUADO** | Sin evidencia disponible para una valoración comparativa; no se asignan puntuaciones alta/media/baja |

Regla de uso: toda afirmación de disponibilidad, capacidad o resultado lleva etiqueta. "Existe un modelo en un repositorio" no equivale a "existe un checkpoint ejecutable en MVSEP". La disponibilidad se registra en cinco estados separados (§3.1). Un resultado publicado en un benchmark externo no constituye validación sobre el material del proyecto: sigue siendo PVA.

## 1. Contexto y continuidad

Base de continuidad: `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` (referencia rectora), `INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md` y `ADENDA_CORRECCIONES_TECNICAS_V1.md`. No se asume contenido de conversaciones anteriores; la continuidad se establece por documentos.

**Familias base:**

- **SDV — MVSEP Reverb Removal.** Objetivo: preservar la voz humana con máxima naturalidad. Prioridades: fidelidad tímbrica; respiraciones y detalles sutiles; cambios de expresión e intensidad; reverberación original y sus colas; coros, dobles y armonías deliberadas; ausencia de artefactos.
- **SDI — MVSEP Karaoke.** Objetivo: instrumental limpia con mínima contaminación vocal. Prioridades: reducción de voz principal y coros; cuerpo y timbre instrumental; ataques, transitorios y colas; espacialidad instrumental; evitar pérdidas musicales y artefactos.

Ambas son bases de investigación, no ganadores definitivos. La sección 16 del maestro documenta las derivaciones exploratorias SDV1/SDV2 y SDI1/SDI2; se tratan como hipótesis matemáticas, no como igualdades exactas en archivos reales.

## 2. Metodología y fuentes

Fuentes consultadas y verificadas durante la investigación:

1. Repositorios oficiales de los modelos (GitHub): BS-RoFormer, Mel-Band RoFormer, SCNet, MDX23C, Demucs, DeFormer, SubRoFormer.
2. Publicaciones científicas (arXiv) de las arquitecturas cuando existen.
3. Documentación comunitaria de referencia: MSST Bible (tabla de checkpoints y métricas SDR por fuente), benchmarks públicos de ZFTurbo (comparativa multi-familia sobre mismos checkpoints de test).
4. Interfaz pública de MVSEP (verificación de presencia de modelos y variantes, incl. captura documentada del desplegable).
5. Documentación de desarrolladores (ZFTurbo/MSST, Sucial, anvuew, KUIELab-MDX).

Verificación directa (RP de máximo nivel): lectura de las tablas de métricas de los repos y de la Bible. Las cifras citadas en las fichas provienen de esas tablas y se etiquetan RP.

Límites metodológicos declarados:

- Las métricas SDR provienen de conjuntos de test distintos entre benchmarks; comparaciones cruzadas entre papers y Bible son orientativas (DT), no exactas. **Ningún resultado publicado se traslad automáticamente al material del proyecto: todo requiere PVA.**
- No se dispuso de audio para validación auditiva; todo lo relativo a timbre, naturalidad y artefactos es RP (declaraciones) o PVA.
- La presencia de un modelo en MVSEP fue verificada puntualmente en la interfaz; cambios posteriores podrían alterar ese estado.
- La disponibilidad se registra en cinco estados separados (§3.1); una captura del desplegable solo documenta el estado 1.

## 3. Taxonomía arquitectónica (revisada V3.1)

Clasificación coherente adoptada por decisión de dirección (instrucciones 2.1/3.1):

| Nivel | Significado | Elementos |
|---|---|---|
| **Nivel 1** | Familia arquitectónica | RoFormer (superfamilia), SCNet, MDX23C/TFC-TDF, Demucs/HT-Demucs, DeFormer |
| **Nivel 2** | Variante metodológica dentro de una familia | BS-RoFormer, Mel-Band RoFormer, PolarFormer y SubRoformer, dentro de la superfamilia RoFormer |
| **Nivel 3** | Variante de checkpoint | Diferencias de entrenamiento, datos, tamaño o comportamiento de salida |

Aclaraciones de la revisión:

- RoFormer es la superfamilia; **BS-RoFormer no figura simultáneamente como familia independiente de nivel 1** (en la versión anterior se clasificaba así: corregido).
- **PolarFormer es variante de RoFormer de nivel 2**, no familia independiente (corregido).
- **SubRoformer mantiene su clasificación de variante metodológica de RoFormer** (sin cambio).
- **MDX23C es arquitectura de nivel 1 en esta taxonomía.** Su pertenencia al ecosistema de modelos MDX/MSST no lo convierte en variante de RoFormer ni justifica clasificarlo como nivel 2 (corregido).
- La familia funcional dry-vocal (Sucial/anvuew) **no recibe nivel arquitectónico**: se identifica como **grupo funcional de modelos/checkpoints**, separado de la taxonomía arquitectónica (corregido).

Consecuencia clave (DT): dentro del nivel 2, combinar dos variantes aporta diversidad **menor** que combinar nivel 1 + nivel 2. La diversidad arquitectónica no garantiza independencia de errores; esa independencia debe medirse (§8) y no se afirma sin pruebas.

### 3.1 Estados de disponibilidad en MVSEP (nuevo en V3.1)

La disponibilidad se desglosa en cinco estados que no deben mezclarse:

| # | Estado | Definición |
|---|---|---|
| 1 | Existencia documentada en el catálogo | Entrada visible en la interfaz (documentable por captura) |
| 2 | Checkpoint identificable | Existe un checkpoint concreto identificable con metadatos |
| 3 | Disponibilidad efectiva para la cuenta | El checkpoint puede utilizarse realmente con la cuenta del usuario |
| 4 | Cuota o restricciones de ejecución | Límites, tiempos o restricciones aplicables |
| 5 | Ejecución práctica comprobada | Se ha ejecutado y se ha verificado el resultado |

Una captura del desplegable demuestra el estado 1 y solo el estado 1. No demuestra por sí sola que la entrada sea ejecutable sin restricciones. **La ausencia de contador de cuota en una captura no es prueba de disponibilidad ilimitada.** Sin evidencia suficiente, el estado se mantiene como DESCONOCIDO.

## 4. Fichas de familias (niveles corregidos)

### 4.1 BS-RoFormer (nivel 2 — superfamilia RoFormer)

- **Principio:** Band-Split Transformer (arXiv:2310.10043). Divide el espectro en bandas, proyecta cada una y aplica atención con codificación rotatoria (RoPE) en secuencia apilada.
- **Estado:** RP — es la arquitectura de referencia del estado del arte en separación música/vocal 2024–2026; la mayoría de los SOTA de MVSEP se apoyan en ella o en variantes.
- **MVSEP:** HD — presente de forma nativa (vocal models, instrumental models, karaoke, ensamble oficial).
- **Fortalezas documentadas:** mejor equilibrio global vocal/instrumental; base de la mayoría de checkpoints de karaoke y vocal.
- **Limitaciones:** es también la variante dominante de la superfamilia → sus errores sistémicos (raspado sibilante en agresividad, sangrado de coros en algunos checkpoints) son compartidos por sus variantes.

### 4.2 Mel-Band RoFormer (nivel 2)

- **Principio:** variante de BS-RoFormer que organiza las bandas en escala Mel (octavas perceptuales) en lugar de bandas lineales. Repo oficial de los mismos autores que BS-RoFormer.
- **Evidencia por fuente (RP, de las tablas del repo oficial):** sobre el mismo set de test, Mel-Band supera a BS-RoFormer en **vocales +0,43 dB** y **vocales no líderes (coros) +0,58 dB**, con descripción de "voces más suaves con loudness consistente". A cambio, **el bajo es claramente peor** que BS-RoFormer.
- **Cautela (decisión 2.1):** estas mejoras publicadas (set MUSDB18-HQ) **no demuestran superioridad perceptual en metal sinfónico** ni sobre el material del proyecto; son comparaciones de métrica SDR en material de benchmark (PVA obligatoria).
- **MVSEP:** HD — presente (vocals, instrumental, karaoke, reverb variants).
- **Relevancia estratégica:** es la única evidencia publicada **dentro de la misma superfamilia** de que la representación en Mel mejora específicamente la capa vocal. Justifica su papel como observador del SDV (§8), sin sustituir a la base MVSEP Reverb Removal, con utilidad a evaluar frente a timbre, respiraciones, matices y colas.
- **Limitación:** correlación de errores con BS-RoFormer esperable (mismo mecanismo de atención); la diversidad aportada es de representación, no de arquitectura. No se afirma independencia de errores sin pruebas.

### 4.3 PolarFormer (nivel 2 — condicionado)

- **Principio:** atención en representación polar del espectrograma complejo (magnitud-fase), orientada a modelar coherencia de fase. Paper y repo públicos.
- **Evidencia:** RP — paper con resultados en benchmarks estándar de separación; rendimiento competitivo, sin dominar ninguna fuente frente a RoFormer band-split.
- **MVSEP (desglose V3.1):** catálogo — **HD: entrada visible documentada por captura de la interfaz**; checkpoint identificable — **DES**; disponibilidad efectiva para la cuenta — **DES**; cuota o restricciones — **DES** (la ausencia de contador de cuota en la captura no constituye prueba de disponibilidad ilimitada); ejecución práctica comprobada — **DES** (no ejecutada).
- **Relevancia:** el dominio polar es teóricamente sensible a espacialidad y colas de reverb (fase), lo que interesa a SDV; pero es una variante RoFormer (nivel 2) y su ventaja sobre Mel-Band/BS no está demostrada en vocal con datos publicados comparativos.
- **Estado (decisión 2.4):** candidato **condicionado** a que exista un checkpoint identificable y ejecutable; mientras tanto, todo su potencial es DES/PVA.

### 4.4 SubRoformer (nivel 2 — reserva)

- **Principio:** sub-band processing con transformador (arXiv:2611.08130). Procesa subbandas con atención dedicada y fusión posterior.
- **Estado verificado (RP/HD):** paper publicado, repositorio público con **licencia MIT** y **checkpoints liberados**.
- **Perfil por fuente (RP, tablas del repo):** batería sobresaliente — **10,60 dB SDR**, por encima de BS-RoFormer en esa fuente; **bajo débil — 9,18 dB**; vocal e instrumentales en línea con la superfamilia.
- **MVSEP (desglose V3.1):** catálogo — **HD: entrada visible denominada "Sub Roformer (high fullness by becruily)"**; checkpoint identificable y metadatos del checkpoint que esa entrada ejecuta — **DES**; disponibilidad efectiva para la cuenta — **DES**; cuota o restricciones — **DES**; ejecución práctica comprobada — **DES**. La existencia de la entrada de catálogo no equivale a la disponibilidad de un checkpoint concreto con condiciones de ejecución verificadas.
- **Relevancia:** el contraste interno de la superfamilia por fuente (batería vs. bajo) lo hace el mejor candidato de nivel 2 como observador/especialista de percusión para la función C (§7), sin competir con las bases en las fuentes donde ya son fuertes.
- **Estado (decisión 2.4):** en **reserva**, especialmente por su comportamiento publicado en batería.

### 4.5 SCNet (nivel 1)

- **Principio (descripción corregida V3.1):** procesamiento espectral en **tres subbandas**, con **compresión diferenciada**, **codificación basada en dispersión** (sparse), **módulo dual-path** y **bloques convolucionales inspirados en Conformer** (paper SCNet, repo MSST). Contraste estructural real con las RoFormer: compresión esparcificante en lugar de band-split + atención.
- **Nota de precisión (corrección 3.3):** la división y compresión de subbandas **no demuestran causalidad temporal**. No se afirma ninguna propiedad causal del modelo; las expresiones "subbanda-causal" y "reconstrucción subbanda-causal" se eliminan por carecer de fuente que las sustente.
- **Evidencia (RP, MSST Bible):** checkpoints con SDR individual destacado en **bajo (13,81 dB — el mejor individual de la Bible en esa fuente)** y piano; integración amplia.
- **MVSEP:** HD — presente en múltiples funciones: **reverb removal**, denoise, **Karaoke SCNet XL IHF** (variante de karaoke), bass, piano.
- **Diferenciación familia/checkpoint/tarea (corrección 3.5):** la existencia de modelos SCNet para reverb removal, denoise, Karaoke y extracción instrumental **no demuestra que un mismo checkpoint realice todas esas tareas con idéntico comportamiento**. Se distinguen: familia arquitectónica (SCNet, nivel 1); variante o checkpoint concreto (reverb / denoise / Karaoke XL IHF / bass / piano); tarea para la que fue entrenado; y evidencia disponible para cada tarea. SCNet se mantiene como **candidato multifunción**, pero sin atribuir a un único checkpoint todas las capacidades del ecosistema.
- **Relevancia doble:** (1) es el contraste de nivel 1 mejor integrado en el ecosistema MVSEP — puede probarse sin salir de la plataforma; (2) tiene checkpoint nativo de **reverb removal** (familia distinta a la base Reverb Removal de SDV), candidato natural de observador del SDV y para reducción selectiva de reverb vocal sobre SDI (§6.B.5).
- **Limitación:** su Karaoke SCNet XL IHF ya es una alternativa directa a la base SDI dentro de la misma función; usarlo como base alternativa u observador debe decidirlo Cris.

### 4.6 MDX23C (nivel 1 — reevaluable)

- **Principio:** arquitectura convolucional-transformer de la línea MDX, de la familia TFC-TDF (ConvTasNet-derived con transformer). **Reclasificada como familia arquitectónica de nivel 1 (V3.1):** su pertenencia al ecosistema de modelos MDX/MSST no la convierte en variante de RoFormer ni justifica clasificarla como nivel 2.
- **Evidencia:** RP — checkpoints con métricas publicadas en la Bible; rendimiento general inferior a las RoFormer actuales en vocal y bajo.
- **MVSEP:** HD — presente (múltiples variantes de community models).
- **Función investigada:** su perfil histórico es competitivo en **guitarras/other**; candidato a extractor con etiqueta PVA (§7).
- **Estado (decisión 2.4):** **reevaluable**, particularmente para guitarras.
- **Limitación:** es la familia con menos contraste estructural respecto al estado del arte actual; se mantiene **excluida como candidato prioritario** (§10) con motivo documentado.

### 4.7 Demucs / HT-Demucs (nivel 1)

- **Principio:** híbrido tiempo-frecuencia: encoder U-Net en dominio temporal + rama espectral, fusionadas con transformer (Demucs v4 / HT-Demucs, paper arXiv:2211.00541).
- **Evidencia (RP, benchmark de ZFTurbo):** en la comparativa multi-familia sobre checkpoints públicos, **las variantes HT-Demucs figuran entre las mejores para el eje instrumental** (other/instrumental), con vocal por detrás de las RoFormer.
- **Nota (corrección 3.6):** el procesamiento en dominio temporal es una **ventaja arquitectónica potencial**; **no garantiza por sí mismo** la preservación de fase, transitorios o cuerpo. Se formula como hipótesis arquitectónica (DT/HIP) y queda pendiente de validación en el material del proyecto.
- **MVSEP:** HD — presente (HT-Demucs variants, incl. finetunes). **Observador prioritario designado (decisión 2.2): HT-Demucs FT.**
- **Relevancia:** es el contraste de nivel 1 más maduro y disponible para el eje instrumental; candidato natural de **observador del SDI** (§8). A evaluar: contaminación vocal residual y conservación de transitorios y cuerpo. La diferencia arquitectónica frente a RoFormer justifica estudiarlo, pero **no demuestra automáticamente errores independientes**.
- **Limitación:** vocal y coros por detrás de las RoFormer → no candidato para SDV.

### 4.8 DeFormer (nivel 1, horizonte)

- **Principio:** arquitectura latente/deformable de Meta FAIR (ICLR 2027; liberada el 15-12-2026). Modelo de separación por fuentes con salida estructurada.
- **Estado verificado (HD/RP):** repo público, checkpoints con licencia **CC-BY-NC** (no comercial), entrega **12 familias de instrumentos** en una pasada; métricas en MoisesDB modestas frente a los especialistas por fuente.
- **MVSEP:** HD — no está integrado en MVSEP a la fecha del informe.
- **Relevancia:** por la cobertura masiva (12 fuentes), es el candidato de **horizonte** para la función C (extracción de instrumentos: teclados, vientos, percusiones no estándar), no para las funciones A/B.
- **Limitaciones:** licencia no comercial (restricción de redistribución/mezcla de checkpoints), métricas inferiores a los especialistas, ninguna validación auditiva propia. PVA completo.

### 4.9 Grupo funcional dry/other (Sucial / anvuew) — nota de corrección

- **Clasificación (corregida V3.1):** **no recibe nivel arquitectónico**. Es un **grupo funcional de modelos/checkpoints** — diferencias de entrenamiento y objetivo —, separado de la taxonomía arquitectónica de §3.
- **Principio:** modelos "dry" entrenados para separar **voz seca** (sin reverb/delay) frente al resto, y variantes other/lead.
- **Corrección respecto al informe V2 (RP, documentación de los autores):** el target de estos modelos **no es "lead puro + residuo"** sino **"lead seco" frente a "(coros + reverberación)"** agrupados en el otro lado.
- **Advertencia (corrección 3.7):** esta partición **no se convierte en explicación demostrada** de las derivaciones SDV1/SDV2 o SDI1/SDI2 de la sección 16; su aplicación a esas derivaciones es una **hipótesis interpretativa pendiente de comprobación** (§9).
- **MVSEP:** HD — presente (dry vocal, choir/backing variants).
- **Relevancia:** único instrumento documentado que **separa explícitamente reverb de voz en la salida**, en lugar de atenuarla. Crítico para SDV (aísla la reverb original para reinyección controlada) y para la reducción selectiva de reverb vocal en SDI (§6.B.5).

## 5. Pregunta A — Complementariedad para SDV

### 5.A.1 Timbre y naturalidad

- **RP:** Mel-Band declara "voces más suaves con loudness consistente" y +0,43 dB en vocales frente a BS-RoFormer en el mismo set. Es la única mejora de vocal cuantificada y publicada dentro del ecosistema actual. **Cautela: es métrica SDR sobre benchmark, no prueba de superioridad perceptual (decisión 2.1).**
- **DT:** la naturalidad tímbrica no está cubierta por ninguna métrica SDR; ningún paper la mide. El único camino disponible es PVA con escucha ciega.
- **DT:** las bases Reverb Removal son de familia RoFormer (según el maestro); un observador de nivel 1 (SCNet reverb) con checkpoint nativo de la misma función permite comparar familias reales en la misma función, no variantes.

### 5.A.2 Respiraciones y matices

- **DES:** ninguna familia publicada reporta métricas específicas de respiraciones (breaths). No existe evidencia documental de que alguna arquitectura las preserve mejor.
- **DT/HIP:** la suavidad declarada de Mel-Band y el perfil de SCNet (compresión esparcificante con procesamiento en subbandas y módulo dual-path) sugieren menor riesgo de borrado de transitorios vocales suaves; esto es hipótesis hasta PVA.

### 5.A.3 Reverberación y espacialidad

- **RP:** la familia dry/other (Sucial/anvuew) es la única que emite explícitamente voz seca vs. coros+reverb; MVSEP incluye checkpoints de la familia.
- **DT:** para SDV esto permite un esquema nuevo: extraer la reverb vocal como pista propia y decidir (Cris) entre conservarla íntegra, mezclarla con ganancia, o reinyectarla sobre la voz seca. Ninguna de las dos bases actuales emite la reverb como componente separable.
- **PVA:** calidad real de las colas emitidas por esos checkpoints; los papers no miden colas.

### 5.A.4 Coros y voces secundarias

- **RP:** Mel-Band +0,58 dB en coros (vocals non-leader) es la mejor evidencia publicada para un observador que distinga coros.
- **DT:** la observación de §4.9 implica que dry/other agrupa coros con reverb → un modelo dry solo no resuelve la separación lead/backings; combinar con un karaoke/choir checkpoint es necesario.

### 5.A.5 Voces complejas y metal sinfónico

- **DT:** el metal sinfónico combina voz operística con saturación, dobles y orquesta; los benchmarks públicos usan material pop/rock dominante, por lo que las métricas publicadas **no cubren** ese material (DES en cuanto a rendimiento específico).
- **Cautela (decisión 2.1):** las mejoras publicadas de Mel-Band en MUSDB18-HQ **no demuestran superioridad perceptual en metal sinfónico**; tampoco se afirma independencia de errores respecto de la base sin pruebas.
- **HIP:** la combinación base + observador dry/other tendría valor añadido máximo precisamente aquí: los dobles y coros masivos terminarían, en su mayoría, del lado "coros + reverb" del modelo dry. Hipótesis, no evidencia.
- **PVA obligatoria:** ningún resultado se extrapola a este género sin audición.

## 6. Pregunta B — Complementariedad para SDI

### 6.B.1 Reducción de contaminación vocal

- **RP:** los mejores resultados de karaoke publicados provienen de ensambles de la superfamilia RoFormer (BS + Mel-Band + SCNet XL — ensamble oficial de MVSEP). No hay evidencia publicada de una familia de nivel 1 superando ese ensamble en karaoke.
- **DT:** la vía realista de mejora no es reemplazar la base sino medir si un **observador** (HT-Demucs FT) discrepa en los mismos segmentos; la discrepancia entre familias es la señal de contaminación residual (§8). La diferencia arquitectónica **no demuestra automáticamente independencia de errores** (decisión 2.2).

### 6.B.2 Coros y backings

- **RP:** los checkpoints específicos de backing/choir en MVSEP (familias RoFormer y grupo funcional dry/other) son la herramienta directa; la base Karaoke genérica no especializa en coros.
- **DT:** esquema en dos etapas: SDI (karaoke base) + pasada de backing-removal sobre la instrumental para coros residuales. Sin validación auditiva (PVA) y con riesgo de pérdida instrumental (cada pasada incrementa artefactos).

### 6.B.3 Preservación de transitorios

- **RP:** el benchmark de ZFTurbo sitúa las variantes HT-Demucs entre las mejores del eje instrumental.
- **DT/HIP (corregido 3.6):** el dominio temporal es una ventaja arquitectónica **potencial** para ataques y transitorios; no garantiza por sí mismo la preservación de fase, transitorios o cuerpo. Debe evaluarse como hipótesis, no como propiedad demostrada.
- **A evaluar (decisión 2.2):** contaminación vocal residual y conservación de transitorios y cuerpo con HT-Demucs FT frente a la base Karaoke.
- **PVA:** comparación segmentada base Karaoke vs. HT-Demucs FT en ataques (batería, percusión, guitarras).

### 6.B.4 Conservación de cuerpo y espacialidad

- **DES:** no existe métrica publicada de espacialidad aplicable; los benchmarks usan SDR, que no captura espacialidad.
- **DT:** las estrategias C1/C2 (§7) operan sobre el mix original precisamente para no degradar la espacialidad instrumental heredada del SDI; la comparación C2 vs. C1 (§11, H4) es el diseño experimental que la mide.
- **PVA:** escucha ciega de espacialidad y cuerpo instrumental entre bases, observadores y extractores.

### 6.B.5 Posible reducción selectiva de reverberación vocal

- **RP:** SCNet tiene checkpoint nativo de reverb removal; el grupo funcional dry/other separa reverb de la voz seca.
- **DT:** sobre la instrumental SDI, una pasada de reverb-removal dirigida a la voz residual (no al instrumental) es factible si el modelo distingue vocal residual; el checkpoint de SCNet reverb trabaja sobre todo el mix, no sobre una instrumental, por lo que su aplicación a SDI requiere PVA (riesgo de alterar colas instrumentales, que SDI quiere conservar).
- **Conclusión (DT):** la reducción selectiva de reverb vocal post-SDI es **conceptualmente posible pero de riesgo alto**; el orden correcto es hacerlo sobre la señal vocal (lado SDV) y no sobre la instrumental.

## 7. Pregunta C — Extracción de instrumentos desde SDI

### 7.1 Comparación de estrategias

| Estrategia | Ventajas | Limitaciones | Pérdidas |
|---|---|---|---|
| **C1 — Separación SDV/SDI y luego extracción desde el mix original** | Cada extracción trabaja desde la señal original sin degradación previa; las fuentes no heredan artefactos del SDI. Coherente con el principio de espacialidad (§6.B.4) | Requiere que los modelos de instrumento trabajen sobre el mix completo; la voz ya separada no ayuda al extractor salvo condicionamiento | Mínimas esperables en el instrumental (hipótesis, no medida) |
| **C2 — Extracción instrumental directamente desde el mix original (hipótesis de partida — decisión 2.3)** | Una sola pasada sobre el mix para instrumental, extracciones independientes desde el mix; sin acumulación de artefactos entre etapas | Los extractores de instrumento deben discriminar la voz residual por sí mismos | Distribuidas, no acumuladas (hipótesis) |
| **C3 — Cascada con limpieza intermedia del SDI** | La instrumental "limpia" facilitaría extracciones posteriores (menos voz que separar) | Cada pasada añade artefactos propios; el SDI limpio ya no es el mix real (reverberación instrumental parcialmente alterada) | Potencialmente acumulativas; magnitud no estimable a priori |

**Estado de las estrategias (decisión 2.3):** C2 se adopta como **hipótesis de partida** para el diseño experimental. C1 permanece como **alternativa que deberá compararse**. C3 queda **en reserva** hasta que exista una razón técnica concreta para incorporarla. **No se afirma que C2 sea ganador**, ni que los resultados de benchmarks se trasladen automáticamente al material del proyecto.

### 7.2 Candidatos por instrumento

| Instrumento | Familia recomendada | Evidencia | Etiqueta |
|---|---|---|---|
| Bajo | SCNet (checkpoints específicos) | Mejor SDR individual de la Bible en bajo (13,81 dB) | RP |
| Batería | SubRoformer (reserva, decisión 2.4); HT-Demucs como alternativa | SubRoformer 10,60 dB > BS-RoFormer en batería (RP); HT-Demucs mejor eje instrumental (RP benchmark ZFTurbo) | RP |
| Guitarras | MDX23C (reevaluable, PVA) o familia other de HT-Demucs | Perfil histórico competitivo de MDX23C en other/guitars; sin dominancia publicada de otra familia | RP/PVA |
| Piano/teclados | SCNet (piano) | SDR destacado en piano en la Bible | RP |
| Cobertura masiva (otros instrumentos, 12 familias) | DeFormer (horizonte) | 12 familias en una pasada; métricas modestas; no está en MVSEP | RP/HD |

**Nota de rigor:** las cifras por fuente provienen de sets de test distintos entre benchmarks; son orientativas entre familias (DT al cruzarlas) y **no se trasladan automáticamente al material del proyecto**.

### 7.3 Acumulación de pérdidas (redactado corregido)

La relación entre etapas sucesivas no se reduce a un mínimo teórico único:

- Las etapas sucesivas **pueden acumular degradación**: cada procesamiento introduce sus propios artefactos sobre la salida de la etapa anterior.
- Una etapa posterior **puede atenuar determinados errores** introducidos anteriormente (por ejemplo, un modelo de denoise puede reducir parte del ruido de separación previo).
- La información **irreversiblemente perdida** en una etapa (contenido borrado de la señal) no puede recuperarse simplemente añadiendo otra etapa.
- La calidad final **debe evaluarse sobre el resultado completo**; no puede deducirse automáticamente del peor eslabón de la cadena.

Esta cautela aplica también a las afirmaciones de acumulación en las estrategias C1/C2/C3: las magnitudes de pérdida de cada estrategia son hipótesis (§7.1) hasta que se midan en el material del proyecto.

## 8. Pregunta D — Estrategia conjunta

**Principio rector:** roles, no acumulación. La estructura propuesta es: 2 bases + 2 observadores + 1 extractor + 1 horizonte. Los observadores **no sustituyen** a las bases (decisión de dirección 2.1/2.2).

| Rol | Familia | Función | Qué aporta |
|---|---|---|---|
| Base SDV | MVSEP Reverb Removal | Separación vocal con naturalidad | Línea de referencia vocal |
| Base SDI | MVSEP Karaoke | Separación instrumental limpia | Línea de referencia instrumental |
| Observador SDV | Mel-Band RoFormer (prioritario) + grupo funcional dry/other | Vocal suave (+0,43/+0,58 dB RP, benchmark) y partición voz-seca vs. coros+reverb | Naturalidad y extracción explícita de reverb vocal |
| Observador SDI | HT-Demucs FT (prioritario) | Contraste temporal para instrumental | Transitorios, cuerpo, discrepancia entre familias |
| Extractor | SCNet (bajo, piano) | Especialistas por fuente desde el mix (C2) | SDR por fuente publicado |
| Condicionado | PolarFormer | Solo si se verifica checkpoint ejecutable | Fase/espacialidad (DES/PVA) |
| Reserva | SubRoformer | Especialmente batería | 10,60 dB RP |
| Reevaluable | MDX23C | Particularmente guitarras | Perfil en other (PVA) |
| Horizonte | DeFormer | Cobertura masiva de instrumentos | 12 familias, fuera de MVSEP |

**Advertencia central (DT/HIP):** la complementariedad entre familias **debe medirse, no asumirse**. La única evidencia publicada de ganancia por combinar familias es el ensamble oficial de MVSEP (BS + Mel-Band + SCNet XL, RP); fuera de eso, la independencia de errores entre familias es una hipótesis. El prototipo P1 (§11) está diseñado para medir discrepancias entre familias sobre los mismos segmentos, no para acumular modelos.

## 9. Relación con la sección 16 del maestro (SDV1/SDV2, SDI1/SDI2)

Las derivaciones son hipótesis matemáticas sobre los stems disponibles; no se ha verificado su cumplimiento exacto en archivos reales. Lo que las familias complementarias aportan a esa evaluación:

1. **HIP (corrección 3.7 integrada):** la observación documentada de que el grupo funcional dry/other entrega "voz seca vs. (coros + reverb)" **sugiere** que usarlos como tercer término de una resta alteraría la semántica de derivaciones formuladas como partición "voz total vs. resto": la "diferencia" incluiría reverb y coros juntos. Esta observación es una **hipótesis interpretativa pendiente de comprobación**, no una explicación demostrada de las derivaciones. Si se confirmara, las derivaciones con dry/other deberían formularse como partición ternaria (voz seca / coros+reverb / instrumental), no como resta binaria.
2. **DT:** la discrepancia entre derivaciones (discrepancias SDV1 vs. SDV2) podría usarse como estimador de error cuando dos familias independientes procesan la misma señal; para ello se necesitan familias con errores no correlacionados, y **la pertenencia al nivel 2 no garantiza esa independencia**.
3. **DES/PVA:** si las igualdades de la sección 16 se cumplen exactamente en archivos reales es una pregunta empírica; las familias complementarias no cambian ese estado, solo ofrecen más términos medibles para contrastarlas.

No se redisenan las fórmulas (exclusión 9 del encargo).

## 10. Selección de candidatos (actualizada V3.1)

### 10.1 Prioritarios para SDV

1. **Mel-Band RoFormer (observador vocal prioritario)** — familia: nivel 2 RoFormer-Mel; características: bandas en escala Mel; ventajas: única mejora vocal publicada dentro del ecosistema (+0,43/+0,58 dB en benchmark, voces más suaves); limitaciones: correlación de errores con BS, bajo débil, superioridad perceptual no demostrada en metal sinfónico; evidencia: RP (tablas del repo oficial); disponibilidad: catálogo HD, checkpoint HD (repo y MVSEP); motivo: mejor evidencia publicada de mejora de vocal/coros sin riesgo instrumental; a comprobar: PVA de naturalidad, respiraciones y diferencias audibles reales sobre material del proyecto. **No sustituye a MVSEP Reverb Removal** (decisión 2.1).

2. **SCNet reverb (observador de familia en la misma función)** — familia: nivel 1 SCNet; características: tres subbandas, compresión diferenciada, codificación de dispersión, dual-path, bloques inspirados en Conformer; ventajas: contraste arquitectónico real con checkpoint nativo de reverb removal integrado en MVSEP; limitaciones: rendimiento vocal no publicado frente a bases; evidencia: RP (Bible) / HD (MVSEP); disponibilidad: catálogo HD, checkpoint HD; motivo: permite comparar familias (no variantes) en la propia función del SDV; a comprobar: si su reverb-removal preserva colas y respiraciones mejor o peor que la base, vía PVA.

3. **Grupo funcional dry/other (Sucial/anvuew)** — clasificación: grupo funcional, sin nivel arquitectónico; características: salida explícita voz-seca vs. coros+reverb; ventajas: único instrumento documentado que emite la reverb como pista separable; limitaciones: agrupa coros con reverb, no emite "voz total"; evidencia: RP (doc. de autores) / HD (MVSEP); disponibilidad: catálogo HD, checkpoint HD; motivo: habilita reinyección controlada de reverb y partición ternaria; a comprobar: calidad de colas emitidas, PVA completa.

### 10.2 Prioritarios para SDI

1. **HT-Demucs FT (observador instrumental prioritario)** — familia: nivel 1 híbrido tiempo-frecuencia; características: rama temporal con transformer; ventajas: mejor eje instrumental del benchmark ZFTurbo (RP), madurez y disponibilidad; limitaciones: vocal/coros por detrás de RoFormer; la ventaja temporal no garantiza preservación de transitorios (hipótesis); evidencia: RP/HD; disponibilidad: catálogo HD, checkpoint HD (MVSEP); motivo: contrastante de transitorios y cuerpo; **no sustituye a MVSEP Karaoke** (decisión 2.2); a comprobar: contaminación vocal residual, discrepancia real con la base en segmentos concretos (PVA + medición).

2. **Backings/choir checkpoints de RoFormer (reducción de coros residuales)** — familia: nivel 3; características: especializados en voz no líder; ventajas: ataque directo a la contaminación por coros, que la base Karaoke genérica no especializa; limitaciones: pasada adicional → riesgo de artefactos; evidencia: RP/HD (MVSEP); disponibilidad: catálogo HD, checkpoint HD; motivo: única herramienta específica para backings; a comprobar: pérdida instrumental inducida por la pasada (PVA).

### 10.3 Para extracción de instrumentos

1. **SCNet bass / SCNet piano** — catálogo HD en MVSEP; RP de métricas (13,81 dB bajo); a comprobar: coherencia con el SDI y PVA.
2. **SubRoformer (batería, reserva)** — HD de checkpoints y licencia MIT; RP 10,60 dB; catálogo MVSEP HD (entrada becruily) con checkpoint/ejecución DES; a comprobar: checkpoint efectivo y PVA.
3. **MDX23C (guitarras, reevaluable)** — catálogo HD en MVSEP; RP/PVA de perfil en other; a comprobar: PVA directa.
4. **DeFormer (cobertura masiva, horizonte)** — HD del repo y licencia; RP de 12 familias y métricas modestas; no en MVSEP; a comprobar: licencia CC-BY-NC (usos permitidos del proyecto), PVA completa.

### 10.4 Valor multi-función

- **SCNet** aporta a SDV (observador de reverb), SDI (alternativa Karaoke SCNet XL IHF, decisión de Cris) y extracción (bajo, piano): el único candidato con valor triple verificado — siempre por checkpoints distintos según tarea (§4.5).
- **Mel-Band RoFormer** aporta a SDV (vocal/coros) y a SDI (pertenece al ensamble oficial karaoke, RP).
- **Condicionado (decisión 2.4):** PolarFormer — candidato solo si se verifica un checkpoint identificable y ejecutable; mientras tanto, su hipótesis (fase → espacialidad) queda como DES/PVA. La captura de catálogo documentada no acredita ejecución.
- **Reserva (decisión 2.4):** SubRoformer — especialmente por su comportamiento publicado en batería.
- **Reevaluable (decisión 2.4):** MDX23C — particularmente para guitarras; excluido como candidato prioritario por menor contraste estructural y sin evidencia publicada de superación en vocal.
- **Excluido del operativo (decisión 2.4):** DeFormer como herramienta inmediata — licencia + métricas + no MVSEP; se mantiene como horizonte.

## 11. Prototipo experimental P1 (propuesta — no aprobada, sin implementar)

**Estado (decisión 2.4):** P1 se mantiene como **propuesta experimental preferida**. No constituye una arquitectura aprobada y **no autoriza implementación ni procesamiento de audio**.

**Familias seleccionadas:** bases (Reverb Removal, Karaoke) + observadores (Mel-Band, HT-Demucs FT, SCNet reverb, grupo funcional dry/other) + extractor (SCNet bass/piano). Condicionado (PolarFormer), reserva (SubRoformer batería), reevaluable (MDX23C guitarras) y horizonte (DeFormer) quedan fuera del P1 inicial.

**Función de cada uno:** según tabla de §8.

**Hipótesis a comprobar:**

- **H1:** el observador Mel-Band coincide con la base SDV en la mayoría de segmentos y discrepa en los de voz suave/coros → la discrepancia localiza mejoras de naturalidad. (Métrica: tasa de discrepancia por segmento; PVA de los segmentos de discrepancia.)
- **H2:** la reverb extraída por dry/other es reinyectable sobre la voz seca sin pérdida audible frente a la voz con reverb original. (PVA ciega: base vs. seca+reinyección.)
- **H3:** HT-Demucs FT discrepa de la base Karaoke en transitorios; la fusión/elección por segmento reduce artefactos de ataque sin perder voz residual. (Comparación segmentada + PVA.)
- **H4:** la extracción desde el mix original (C2, hipótesis de partida) iguala o supera a C1 en coherencia espacial y a la cascada limitada en acumulación de pérdidas. (A/B sobre el mismo material; PVA de espacialidad.)

**Alternativas fuera del P1 inicial y por qué:** PolarFormer (condicionado: sin checkpoint ejecutable verificado ni ventaja publicada), MDX23C como función principal (reevaluable; sin evidencia de superación), ensambles masivos (violan el principio de roles), DeFormer como operativo (licencia + métricas + no MVSEP).

**Criterios de cierre de P1:** todas las hipótesis requieren PVA ciega y decisión de Cris; ninguna se considera validada con métricas publicadas.

## 12. Limitaciones, desconocidos y siguientes pasos

- **DES:** rendimiento específico en metal sinfónico de todas las familias; métricas de respiraciones; calidad de colas de los modelos dry; checkpoint identificable/ejecución de PolarFormer en MVSEP; metadatos del checkpoint de la entrada "Sub Roformer (high fullness by becruily)"; integración futura de SubRoformer/DeFormer en MVSEP.
- **PVA pendientes:** naturalidad (H1), reinyección de reverb (H2), transitorios (H3), espacialidad C1/C2 vs. cascada (H4).
- **Siguientes pasos sugeridos para Cris:** (1) auditar las correcciones de la V3.1 (registro de cambios adjunto); (2) responder las preguntas de Alice si conserva su formulación (§13); (3) decidir la partición ternaria vs. binaria de la sección 16; (4) seleccionar 3–5 archivos de prueba del proyecto para el P1; (5) aprobar o ajustar el conjunto de observadores.

## 13. Respuesta a las preguntas de Alice (añadida en la revisión V3.1)

**Estado: NO LOCALIZADAS.** El encargo de corrección (instrucción §5) indica que esta versión de V3 contiene dos preguntas dirigidas por la investigadora a la dirección técnica. Tras una búsqueda específica en el documento corregido, esas dos preguntas **no han podido localizarse con su formulación original**. Conforme a la propia instrucción recibida, **no se han reconstruido ni sustituido por formulaciones nuevas**: inventar su texto contradiría el encargo.

Lo más próximo en el documento actual son los "siguientes pasos sugeridos para Cris" de §12, que no se presentan como las preguntas originales sino como sugerencias de agenda.

**Consecuencia documental:** queda abierta la incorporación de las respuestas de dirección. Si Cris conserva la formulación original fuera de este documento (por ejemplo, en la conversación de origen de la V3), puede reintroducirse en esta sección y responderse con el formato exigido por el encargo: (1) formulación original reproducida; (2) respuesta técnica de dirección; (3) distinción entre decisión adoptada, hipótesis y cuestión pendiente; (4) modificación documental derivada de la respuesta.

— Fin del informe V3 (revisión V3.1 corregida y sincronizada) —
