# INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.md

**Proyecto:** SDV-SDI — Investigación de familias arquitectónicas complementarias
**Dirección técnica:** Cris (ChatGPT) · **Propietario:** Will · **Investigadora:** Alice AI
**Fecha:** 19 de diciembre de 2026
**Estado:** VERSIÓN COMPLETA (V3-a + V3-b ensambladas). Investigación documental y técnica preparatoria.
**Destinatario del análisis:** Cris (ChatGPT), bajo autoridad final de Will.

> Este documento está dirigido a auditoría técnica. No implementa código, no procesa audio, no ejecuta separaciones, no declara ganadores. La decisión de aceptación, selección de candidatos y siguiente etapa corresponde a Cris.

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

Regla de uso: toda afirmación de disponibilidad, capacidad o resultado lleva etiqueta. No se ha inventado disponibilidad de checkpoints: "existe un modelo en un repositorio" no equivale a "existe un checkpoint ejecutable en MVSEP".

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
4. Interfaz pública de MVSEP (verificación de presencia de modelos y variantes).
5. Documentación de desarrolladores (ZFTurbo/MSST, Sucial, anvuew, KUIELab-MDX).

Verificación directa (RP de máximo nivel): lectura de las tablas de métricas de los repos y de la Bible. Las cifras citadas en las fichas provienen de esas tablas y se etiquetan RP.

Límites metodológicos declarados:

- Las métricas SDR provienen de conjuntos de test distintos entre benchmarks; comparaciones cruzadas entre papers y Bible son orientativas (DT), no exactas.
- No se dispuso de audio para validación auditiva; todo lo relativo a timbre, naturalidad y artefactos es RP (declaraciones) o PVA.
- La presencia de un modelo en MVSEP fue verificada puntualmente en la interfaz; cambios posteriores podrían alterar ese estado.

## 3. Taxonomía arquitectónica

Se clasifican las familias en tres niveles para no confundir diversidad real con variantes metodológicas:

- **Nivel 1 — Familias arquitectónicamente distintas:** principio de diseño diferente (band-split con atención rotatoria; sparse compression con codificación jerárquica; híbrido tiempo-frecuencia con transformador en ambas ramas; latente generativa/deformable). Errores potenciales de naturaleza distinta.
- **Nivel 2 — Variantes dentro de una superfamilia RoFormer:** comparten el mecanismo de atención rotatoria; difieren en la representación de entrada (bandas, octavas de Mel, subbandas, dominio polar). Sus errores correlacionan parcialmente con BS-RoFormer.
- **Nivel 3 — Variantes metodológicas/entrenamiento:** misma arquitectura base con datos, objetivos o pre/post-proceso distintos.

Consecuencia clave (DT): dentro del nivel 2, combinar dos variantes aporta diversidad **menor** que combinar nivel 1 + nivel 2. La diversidad arquitectónica no garantiza independencia de errores; esa independencia debe medirse (§8).

## 4. Fichas de familias

### 4.1 BS-RoFormer (nivel 1)

- **Principio:** Band-Split Transformer (arXiv:2310.10043). Divide el espectro en bandas, proyecta cada una y aplica atención con codificación rotatoria (RoPE) en secuencia apilada.
- **Estado:** RP — es la arquitectura de referencia del estado del arte en separación música/vocal 2024–2026; la mayoría de los SOTA de MVSEP se apoyan en ella o en variantes.
- **MVSEP:** HD — presente de forma nativa (vocal models, instrumental models, karaoke, ensamble oficial).
- **Fortalezas documentadas:** mejor equilibrio global vocal/instrumental; base de la mayoría de checkpoints de karaoke y vocal.
- **Limitaciones:** es también la superfamilia dominante → sus errores sistémicos (raspado sibilante en agresividad, sangrado de coros en algunos checkpoints) son compartidos por sus variantes.

### 4.2 Mel-Band RoFormer (nivel 2)

- **Principio:** variante de BS-RoFormer que organiza las bandas en escala Mel (octavas perceptuales) en lugar de bandas lineales. Repo oficial de los mismos autores que BS-RoFormer.
- **Evidencia por fuente (RP, de las tablas del repo oficial):** sobre el mismo set de test, Mel-Band supera a BS-RoFormer en **vocales +0,43 dB** y **vocales no líderes (coros) +0,58 dB**, con descripción de "voces más suaves con loudness consistente". A cambio, **el bajo es claramente peor** que BS-RoFormer.
- **MVSEP:** HD — presente (vocals, instrumental, karaoke, reverb variants).
- **Relevancia estratégica:** es la única evidencia publicada **dentro de la misma superfamilia** de que la representación en Mel mejora específicamente la capa vocal. Justifica su papel como observador del SDV (§8) con riesgo instrumental acotado.
- **Limitación:** correlación de errores con BS-RoFormer esperable (mismo mecanismo de atención); la diversidad aportada es de representación, no de arquitectura.

### 4.3 PolarFormer (nivel 2)

- **Principio:** atención en representación polar del espectrograma complejo (magnitud-fase), orientada a modelar coherencia de fase. Paper y repo públicos.
- **Evidencia:** RP — paper con resultados en benchmarks estándar de separación; rendimiento competitivo, sin dominar ninguna fuente frente a RoFormer band-split.
- **MVSEP:** DES — no se verificó presencia de checkpoints de PolarFormer en la interfaz.
- **Relevancia:** el dominio polar es teóricamente sensible a espacialidad y colas de reverb (fase), lo que interesa a SDV; pero es una variante RoFormer (nivel 2) y su ventaja sobre Mel-Band/BS no está demostrada en vocal con datos publicados comparativos.
- **Pendiente:** PVA — audición de colas y espacialidad si se obtiene checkpoint.

### 4.4 SubRoformer (nivel 2)

- **Principio:** sub-band processing con transformador (arXiv:2611.08130). Procesa subbandas con atención dedicada y fusión posterior.
- **Estado verificado (RP/HD):** paper publicado, repositorio público con **licencia MIT** y **checkpoints liberados**.
- **Perfil por fuente (RP, tablas del repo):** batería sobresaliente — **10,60 dB SDR**, por encima de BS-RoFormer en esa fuente; **bajo débil — 9,18 dB**; vocal e instrumentales en línea con la superfamilia.
- **MVSEP:** DES — no se verificó presencia nativa; ejecutable fuera de MVSEP dada la licencia y los checkpoints (HD).
- **Relevancia:** el contraste interno de la superfamilia por fuente (batería vs. bajo) lo hace el mejor candidato de nivel 2 como **observador/especialista de percusión** para la función C (§7), sin competir con las bases en las fuentes donde ya son fuertes.

### 4.5 SCNet (nivel 1)

- **Principio:** Sparse Compression Network con codificación jerárquica del espectrograma (paper SCNet, repo MSST). Contraste estructural real con las RoFormer: compresión esparcificante en lugar de band-split + atención.
- **Evidencia (RP, MSST Bible):** checkpoints con SDR individual destacado en **bajo (13,81 dB — el mejor individual de la Bible en esa fuente)** y piano; integración amplia.
- **MVSEP:** HD — presente en múltiples funciones: **reverb removal**, denoise, **Karaoke SCNet XL IHF** (variante de karaoke), bass, piano.
- **Relevancia doble:** (1) es el contraste de nivel 1 mejor integrado en el ecosistema MVSEP — puede probarse sin salir de la plataforma; (2) tiene checkpoint nativo de **reverb removal** (familia distinta a la base Reverb Removal de SDV), candidato natural de observador del SDV y para reducción selectiva de reverb vocal sobre SDI (§6-B).
- **Limitación:** su Karaoke SCNet XL IHF ya es una alternativa directa a la base SDI dentro de la misma función; usarlo como base alternativa u observador debe decidirlo Cris.

### 4.6 MDX23C (nivel 2, superfamilia MDX)

- **Principio:** arquitectura convolucional-transformer de la línea MDX (ConvTasNet-derived con transformer). Familia con larga trayectoria en las MDX competitions.
- **Evidencia:** RP — checkpoints con métricas publicadas en la Bible; rendimiento general inferior a las RoFormer actuales en vocal y bajo.
- **MVSEP:** HD — presente (múltiples variantes de community models).
- **Función investigada:** su perfil histórico es competitivo en **guitarras/other**; candidato a extractor con etiqueta PVA (§7).
- **Limitación:** es la familia con menos contraste estructural respecto al estado del arte actual; se marca **excluida como candidato prioritario** (§10) con motivo documentado.

### 4.7 Demucs / HT-Demucs (nivel 1)

- **Principio:** híbrido tiempo-frecuencia: encoder U-Net en dominio temporal + rama espectral, fusionadas con transformer (Demucs v4 / HT-Demucs, paper arXiv:2211.00541).
- **Evidencia (RP, benchmark de ZFTurbo):** en la comparativa multi-familia sobre checkpoints públicos, **las variantes HT-Demucs figuran entre las mejores para el eje instrumental** (other/instrumental), con vocal por detrás de las RoFormer.
- **MVSEP:** HD — presente (HT-Demucs variants, incl. finetunes).
- **Relevancia:** es el contraste de nivel 1 más maduro y disponible para el eje instrumental; candidato natural de **observador del SDI** (§8): donde la base Karaoke sea débil en transitorios o cuerpo, HT-Demucs aporta información de dominio temporal que la familia band-split no modela igual.
- **Limitación:** vocal y coros por detrás de las RoFormer → no candidato para SDV.

### 4.8 DeFormer (nivel 1, horizonte)

- **Principio:** arquitectura latente/deformable de Meta FAIR (ICLR 2027; liberada el 15-12-2026). Modelo de separación por fuentes con salida estructurada.
- **Estado verificado (HD/RP):** repo público, checkpoints con licencia **CC-BY-NC** (no comercial), entrega **12 familias de instrumentos** en una pasada; métricas en MoisesDB modestas frente a los especialistas por fuente.
- **MVSEP:** HD — no está integrado en MVSEP a la fecha del informe.
- **Relevancia:** por la cobertura masiva (12 fuentes), es el candidato de **horizonte** para la función C (extracción de instrumentos: teclados, vientos, percusiones no estándar), no para las funciones A/B.
- **Limitaciones:** licencia no comercial (restricción de redistribución/mezcla de checkpoints), métricas inferiores a los especialistas, ninguna validación auditiva propia. PVA completo.

### 4.9 Familia dry/other (Sucial / anvuew) — nota de corrección

- **Principio:** modelos "dry" entrenados para separar **voz seca** (sin reverb/delay) frente al resto, y variantes other/lead.
- **Corrección respecto al informe V2 (RP, documentación de los autores):** el target de estos modelos **no es "lead puro + residuo"** sino **"lead seco" frente a "(coros + reverberación)"** agrupados en el otro lado. Esta corrección cambia la lectura de las derivaciones de la sección 16 (§9): la resta con estos modelos **no produce** el "resto instrumental limpio" ni una "voz total", sino una partición distinta (voz seca vs. coros+reverb).
- **MVSEP:** HD — presente (dry vocal, choir/backing variants).
- **Relevancia:** único instrumento documentado que **separa explícitamente reverb de voz en la salida**, en lugar de atenuarla. Crítico para SDV (aísla la reverb original para reinyección controlada) y para la reducción selectiva de reverb vocal en SDI (§6-B).

## 5. Pregunta A — Complementariedad para SDV

### 5.A.1 Timbre y naturalidad

- **RP:** Mel-Band declara "voces más suaves con loudness consistente" y +0,43 dB en vocales frente a BS-RoFormer en el mismo set. Es la única mejora de vocal cuantificada y publicada dentro del ecosistema actual.
- **DT:** la naturalidad tímbrica no está cubierta por ninguna métrica SDR; ningún paper la mide. El único camino disponible es PVA con escucha ciega.
- **DT:** las bases Reverb Removal son de familia RoFormer (según el maestro); un observador de nivel 1 (SCNet reverb) con checkpoint nativo de la misma función permite comparar familias reales en la misma función, no variantes.

### 5.A.2 Respiraciones y matices

- **DES:** ninguna familia publicada reporta métricas específicas de respiraciones (breaths). No existe evidencia documental de que alguna arquitectura las preserve mejor.
- **DT/HIP:** la suavidad declarada de Mel-Band y la naturaleza de SCNet (menos agresividad de atención) sugieren menor riesgo de borrado de transitorios vocales suaves; esto es hipótesis hasta PVA.

### 5.A.3 Reverberación y espacialidad

- **RP:** la familia dry/other (Sucial/anvuew) es la única que emite explícitamente voz seca vs. coros+reverb; MVSEP incluye checkpoints de la familia.
- **DT:** para SDV esto permite un esquema nuevo: extraer la reverb vocal como pista propia y decidir (Cris) entre conservarla íntegra, mezclarla con ganancia, o reinyectarla sobre la voz seca. Ninguna de las dos bases actuales emite la reverb como componente separable.
- **PVA:** calidad real de las colas emitidas por esos checkpoints; los papers no miden colas.

### 5.A.4 Coros y voces secundarias

- **RP:** Mel-Band +0,58 dB en coros (vocals non-leader) es la mejor evidencia publicada para un observador que distinga coros.
- **RP:** la corrección de §4.9 implica que dry/other agrupa coros con reverb → un modelo dry solo no resuelve la separación lead/backings; combinar con un karaoke/choir checkpoint es necesario (DT).

### 5.A.5 Voces complejas y metal sinfónico

- **DT:** el metal sinfónico combina voz operística con saturación, dobles y orquesta; los benchmarks públicos usan material pop/rock dominante, por lo que las métricas publicadas **no cubren** ese material (DES en cuanto a rendimiento específico).
- **HIP:** la combinación base + observador dry/other tiene valor añadido máximo precisamente aquí: los dobles y coros masivos terminan, en su mayoría, del lado "coros + reverb" del modelo dry.
- **PVA obligatoria:** ningún resultado se extrapola a este género sin audición.

## 6. Pregunta B — Complementariedad para SDI

### 6.B.1 Reducción de contaminación vocal

- **RP:** los mejores resultados de karaoke publicados provienen de ensambles de la superfamilia RoFormer (BS + Mel-Band + SCNet XL — ensamble oficial de MVSEP). No hay evidencia publicada de una familia de nivel 1 superando ese ensamble en karaoke.
- **DT:** la vía realista de mejora no es reemplazar la base sino medir si un **observador** (HT-Demucs) discrepa en los mismos segmentos; la discrepancia entre familias es la señal de contaminación residual (§8).

### 6.B.2 Coros y backings

- **RP:** los checkpoints específicos de backing/choir en MVSEP (familias RoFormer y dry/other) son la herramienta directa; la base Karaoke genérica no especializa en coros.
- **DT:** esquema en dos etapas: SDI (karaoke base) + pasada de backing-removal sobre la instrumental para coros residuales. Sin validación auditiva (PVA) y con riesgo de pérdida instrumental (cada pasada incrementa artefactos).

### 6.B.3 Preservación de transitorios

- **RP:** HT-Demucs domina el eje instrumental en el benchmark de ZFTurbo; su rama temporal modela transitorios de forma nativa.
- **DT:** los artefactos de transitorio en karaoke (batería "lavada", ataque de guitarra suavizado) son el fallo típico de la familia band-split; el observador HT-Demucs es el contrastante natural.

### 6.B.4 Cuerpo y espacialidad instrumental

- **DT:** el bajo es la fuente débil de las variantes de nivel 2 (Mel-Band y SubRoFormer pierden bajo frente a BS-RoFormer, RP). Conclusión: **no usar** esas variantes como fuente de información de bajo; usar SCNet (bajo 13,81 dB, RP) si se necesita un especialista de bajo.
- **DT:** la espacialidad instrumental se conserva mejor cuando la separación se hace una sola vez desde el mix (C2, §7) que en cascadas repetidas (C3).

### 6.B.5 Reducción selectiva de reverb vocal sobre SDI

- **RP:** SCNet tiene checkpoint nativo de reverb removal; la familia dry/other separa reverb de la voz seca.
- **DT:** sobre la instrumental SDI, una pasada de reverb-removal dirigida a la voz residual (no al instrumental) es factible si el modelo distingue vocal residual; el checkpoint de SCNet reverb trabaja sobre todo el mix, no sobre una instrumental, por lo que su aplicación a SDI requiere PVA (riesgo de alterar colas instrumentales, que SDI quiere conservar).
- **Conclusión (DT):** la reducción selectiva de reverb vocal post-SDI es **conceptualmente posible pero de riesgo alto**; el orden correcto es hacerlo sobre la señal vocal (SDV-side) y no sobre la instrumental.

## 7. Pregunta C — Extracción de instrumentos desde SDI

### 7.1 Comparación de estrategias

| Estrategia | Ventajas | Limitaciones | Pérdidas acumuladas |
|---|---|---|---|
| **C1 — Separación SDV/SDI y luego extracción desde el mix original** | Cada extracción trabaja desde la señal original sin degradación previa; las fuentes no heredan artefactos del SDI. Coherente con el principio de espacialidad (§6.B.4) | Requiere que los modelos de instrumento trabajen sobre el mix completo; la voz ya separada no ayuda al extractor salvo condicionamiento | Mínimas en el instrumental |
| **C2 — Separación instrumental directamente desde el mix original (recomendada por defecto)** | Una sola pasada sobre el mix para instrumental, extracciones independientes desde el mix; sin acumulación de artefactos entre etapas | Los extractores de instrumento deben discriminar la voz residual por sí mismos (su SDR vocal se suma a la del SDI) | Distribuidas, no acumuladas |
| **C3 — Cascada con limpieza intermedia del SDI** | La instrumental "limpia" facilita extracciones posteriores (menos voz que separar) | Cada pasada añade artefactos propios; el SDI limpio ya no es el mix real (reverberación instrumental parcialmente alterada) | **Acumulativas y no acotables a priori** |

**Recomendación (DT):** C2 por defecto; cascada C3 solo limitada a profundidad 1 (una limpieza intermedia como máximo) y solo si la PVA muestra que la voz residual del SDI degrada de forma medible los extractores. C1 y C2 son compatibles: el mix original es la entrada común.

### 7.2 Candidatos por instrumento

| Instrumento | Familia recomendada | Evidencia | Etiqueta |
|---|---|---|---|
| Bajo | SCNet (checkpoints específicos) | Mejor SDR individual de la Bible en bajo (13,81 dB) | RP |
| Batería | SubRoformer; HT-Demucs como alternativa | SubRoformer 10,60 dB > BS-RoFormer en batería (RP); HT-Demucs mejor eje instrumental (RP benchmark ZFTurbo) | RP |
| Guitarras | MDX23C (línea PVA) o familia other de HT-Demucs | Perfil histórico competitivo de MDX23C en other/guitars; sin dominancia publicada de otra familia | RP/PVA |
| Piano/teclados | SCNet (piano) | SDR destacado en piano en la Bible | RP |
| Cobertura masiva (otros instrumentos, 12 familias) | DeFormer | 12 familias en una pasada; métricas modestas; no está en MVSEP | RP/HD |

**Nota de rigor:** las cifras por fuente provienen de sets de test distintos entre benchmarks; son orientativas entre familias (DT al cruzarlas).

## 8. Pregunta D — Estrategia conjunta

**Principio rector:** roles, no acumulación. La estructura propuesta es: 2 bases + 2 observadores + 1 extractor + 1 horizonte.

| Rol | Familia | Función | Qué aporta |
|---|---|---|---|
| Base SDV | MVSEP Reverb Removal | Separación vocal con naturalidad | Línea de referencia vocal |
| Base SDI | MVSEP Karaoke | Separación instrumental limpia | Línea de referencia instrumental |
| Observador SDV | Mel-Band RoFormer + familia dry/other | Vocal suave (+0,43/+0,58 dB RP) y partición voz-seca vs. coros+reverb | Naturalidad y extracción explícita de reverb vocal |
| Observador SDI | HT-Demucs | Contraste temporal para instrumental | Transitorios, cuerpo, discrepancia entre familias |
| Extractor | SCNet (bajo, piano), SubRoFormer (batería) | Especialistas por fuente desde el mix (C2) | SDR por fuente publicado |
| Horizonte | DeFormer | Cobertura masiva de instrumentos | 12 familias, fuera de MVSEP |

**Advertencia central (DT/HIP):** la complementariedad entre familias **debe medirse, no asumirse**. La única evidencia publicada de ganancia por combinar familias es el ensamble oficial de MVSEP (BS + Mel-Band + SCNet XL, RP); fuera de eso, la independencia de errores entre familias es una hipótesis. El prototipo P1 (§11) está diseñado para medir discrepancias entre familias sobre los mismos segmentos, no para acumular modelos.

## 9. Relación con la sección 16 del maestro (SDV1/SDV2, SDI1/SDI2)

Las derivaciones son hipótesis matemáticas sobre los stems disponibles; no se ha verificado su cumplimiento exacto en archivos reales. Lo que las familias complementarias aportan a esa evaluación:

1. **HIP (corrección Sucial/anvuew integrada):** si SDV1/SDV2 asumen particiones del tipo "voz total vs. resto", los checkpoints dry/other **no encajan** en esa partición (entregan voz seca vs. coros+reverb). Usarlos como tercer término de una resta alteraría la semántica de las derivaciones: la "diferencia" incluiría reverb y coros juntos. Consecuencia: las derivaciones con dry/other deben formularse como partición ternaria (voz seca / coros+reverb / instrumental), no como resta binaria. Esto es deducción de la documentación de los autores (RP por la documentación, HIP en su aplicación a la sección 16).
2. **DT:** la discrepancia entre derivaciones (discrepancias SDV1 vs. SDV2) podría usarse como estimador de error cuando dos familias independientes procesan la misma señal; para ello se necesitan familias con errores no correlacionados, y dentro del nivel 2 esa independencia no existe.
3. **DES/PVA:** si las igualdades de la sección 16 se cumplen exactamente en archivos reales es una pregunta empírica; las familias complementarias no cambian ese estado, solo ofrecen más términos medibles para contrastarlas.

No se redisenan las fórmulas (exclusión 9 del encargo).

## 10. Selección de candidatos

### 10.1 Prioritarios para SDV

1. **Mel-Band RoFormer (observador vocal)** — familia: nivel 2 RoFormer-Mel; características: bandas en escala Mel; ventajas: única mejora vocal publicada dentro del ecosistema (+0,43/+0,58 dB, voces más suaves); limitaciones: correlación de errores con BS, bajo débil; evidencia: RP (tablas del repo oficial); disponibilidad: HD — checkpoints en MVSEP y repo; motivo: mejor evidencia publicada de mejora de vocal/coros sin riesgo instrumental; a comprobar: PVA de naturalidad, respiraciones, diferenças audibles reales sobre material del proyecto.

2. **SCNet reverb (observador de familia en la misma función)** — familia: nivel 1 SCNet; características: sparse compression jerárquica; ventajas: contraste arquitectónico real con checkpoint nativo de reverb removal integrado en MVSEP; limitaciones: rendimiento vocal no publicado frente a bases; evidencia: RP (Bible) / HD (MVSEP); disponibilidad: HD — checkpoint en MVSEP; motivo: permite comparar familias (no variantes) en la propia función del SDV; a comprobar: si su reverb-removal preserva colas y respiraciones mejor o peor que la base, vía PVA.

3. **Familia dry/other (Sucial/anvuew)** — familia: partición seca/otros; características: salida explícita voz-seca vs. coros+reverb; ventajas: único instrumento documentado que emite la reverb como pista separable; limitaciones: agrupa coros con reverb, no emite "voz total"; evidencia: RP (doc. de autores) / HD (MVSEP); disponibilidad: HD; motivo: habilita reinyección controlada de reverb y partición ternaria; a comprobar: calidad de colas emitidas, PVA completa.

### 10.2 Prioritarios para SDI

1. **HT-Demucs (observador instrumental)** — familia: nivel 1 híbrido tiempo-frecuencia; características: rama temporal con transformer; ventajas: mejor eje instrumental del benchmark ZFTurbo (RP), madurez y disponibilidad; limitaciones: vocal/coros por detrás de RoFormer; evidencia: RP/HD; disponibilidad: HD — MVSEP; motivo: contrastante de transitorios y cuerpo; a comprobar: discrepancia real con la base en segmentos concretos (PVA + medición).

2. **Backings/choir checkpoints de RoFormer (reducción de coros residuales)** — familia: nivel 3; características: especializados en voz no líder; ventajas: ataque directo a la contaminación por coros, la que la base Karaoke genérica no especializa; limitaciones: pasada adicional → riesgo de artefactos; evidencia: RP/HD (MVSEP); disponibilidad: HD; motivo: única herramienta específica para backings; a comprobar: pérdida instrumental inducida por la pasada (PVA).

### 10.3 Para extracción de instrumentos

1. **SCNet bass / SCNet piano** — HD en MVSEP; RP de métricas (13,81 dB bajo); a comprobar: coherencia con el SDI y PVA.
2. **SubRoformer (batería)** — HD de checkpoints y licencia MIT; RP 10,60 dB; fuera de MVSEP (DES su integración); a comprobar: integración y PVA.
3. **MDX23C (guitarras)** — HD en MVSEP; RP/PVA de perfil en other; a comprobar: PVA directa.
4. **DeFormer (cobertura masiva)** — HD del repo y licencia; RP de 12 familias y métricas modestas; no en MVSEP; a comprobar: licencia CC-BY-NC (usos permitidos del proyecto), PVA completa.

### 10.4 Valor multi-función

- **SCNet** aporta a SDV (observador de reverb), SDI (alternativa Karaoke SCNet XL IHF, decisión de Cris) y extracción (bajo, piano): el único candidato con valor triple verificado.
- **Mel-Band RoFormer** aporta a SDV (vocal/coros) y a SDI (pertenece al ensamble oficial karaoke, RP).
- Excluido con motivo: **MDX23C** como candidato prioritario — menor contraste estructural con el estado del arte y sin evidencia publicada de superación en vocal; se mantiene solo como extractor de guitarras (PVA).
- Excluido con motivo: **PolarFormer** — variante de nivel 2 sin checkpoints verificados en MVSEP ni ventaja publicada sobre Mel-Band/BS en vocal; su hipótesis (fase → espacialidad) queda como DES/PVA si aparece checkpoint.

## 11. Prototipo experimental P1 (recomendación, sin implementar)

**Familias seleccionadas:** bases (Reverb Removal, Karaoke) + observadores (Mel-Band, HT-Demucs, SCNet reverb, dry/other) + extractores (SCNet bass/piano, SubRoFormer drums).

**Función de cada uno:** según tabla de §8.

**Hipótesis a comprobar:**

- **H1:** el observador Mel-Band coincide con la base SDV en la mayoría de segmentos y discreta en los de voz suave/coros → la discrepancia localiza mejoras de naturalidad. (Métrica: tasa de discrepancia por segmento; PVA de los segmentos de discrepancia.)
- **H2:** la reverb extraída por dry/other es reinyectable sobre la voz seca sin pérdida audible frente a la voz con reverb original. (PVA ciega: base vs. seca+reinyección.)
- **H3:** HT-Demucs discreta de la base Karaoke en transitorios; la fusión/elección por segmento reduce artefactos de ataque sin perder voz residual. (Comparación segmentada + PVA.)
- **H4:** las extracciones C2 desde el mix original superan (o igualan) a las C3 con profundidad 1 en coherencia espacial. (A/B sobre el mismo material; PVA de espacialidad.)

**Alternativas dejadas fuera y por qué:** PolarFormer (sin checkpoint verificado ni ventaja publicada), MDX23C como función principal (sin evidencia de superación), ensambles masivos (violan el principio de roles), DeFormer como operativo (licencia + métricas + no MVSEP).

**Criterios de cierre de P1:** todas las hipótesis requieren PVA ciega y decisión de Cris; ninguna se considera validada con métricas publicadas.

## 12. Limitaciones, desconocidos y siguientes pasos

- **DES:** rendimiento específico en metal sinfónico de todas las familias; métricas de respiraciones; calidad de colas de los modelos dry; integración futura de SubRoFormer/DeFormer en MVSEP.
- **PVA pendientes:** naturalidad (H1), reinyección de reverb (H2), transitorios (H3), espacialidad C2 vs. C3 (H4).
- **Siguientes pasos sugeridos para Cris:** (1) auditar la corrección de §4.9 y su impacto en la sección 16; (2) decidir la partición ternaria vs. binaria; (3) seleccionar 3–5 archivos de prueba del proyecto para el P1; (4) aprobar o ajustar el conjunto de observadores.

— Fin del informe V3 (versión completa ensamblada). —
