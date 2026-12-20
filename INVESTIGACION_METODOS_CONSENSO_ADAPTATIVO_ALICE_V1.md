# INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md

**Proyecto:** Project-Alice-SDV-SDI — Métodos de consenso y combinación adaptativa
**Destinataria de auditoría:** Cris (dirección técnica)
**Propietario y autoridad final:** Will
**Investigadora:** Alice AI
**Fecha:** 20 de diciembre de 2026
**Estado:** investigación documental y técnica independiente. Sin implementación, sin código de motor, sin procesamiento de audio, sin pruebas sintéticas ni reales, sin selección de arquitectura definitiva, sin ganadores.

---

## 0. Convenciones de evidencia

| Etiqueta | Significado |
|---|---|
| **HD** | Hecho documentado (verificado en fuente primaria: repositorio, artículo, interfaz de MVSEP/UVR) |
| **RP** | Resultado publicado (métricas o conclusiones declaradas por autores o benchmarks de terceros) |
| **DT** | Deducción técnica (inferencia de hechos documentados, razonamiento de ingeniería) |
| **HIP** | Hipótesis (propuesta razonada sin evidencia cuantitativa propia) |
| **DES** | Desconocido (no verificable con las fuentes disponibles) |
| **PVA** | Pendiente de validación auditiva |

Nota sobre métricas: se cumple la restricción del encargo de no usar SDR/SIR/SAR como criterio único. Aparecen citadas solo como evidencia publicada de terceros, nunca como criterio de decisión del proyecto.

---

## 1. Contexto, continuidad y restricciones

### 1.1 Base establecida

- **SDV — MVSEP Reverb Removal:** prioridad de naturalidad vocal (timbre, respiraciones, expresión, reverberación original y colas, coros deliberados, ausencia de artefactos).
- **SDI — MVSEP Karaoke:** prioridad de instrumental limpia (mínima contaminación vocal y de reverb vocal, conservación de cuerpo, transitorios y espacialidad instrumental).

La investigación previa de familias complementarias (INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1) es punto de partida documental. Sus conclusiones operativas relevantes aquí:

1. Diversidad arquitectónica ≠ independencia de errores: los modelos de la superfamilia RoFormer comparten inductores (máscaras espectrales, fase de la mezcla, datos de entrenamiento con solapamiento), por lo que sus errores pueden correlacionar (DT).
2. La evidencia publicada de ganancia por combinar familias existe pero es limitada y en dominio de métricas, no perceptual (RP).
3. La familia dry/other entrega "voz seca vs. (coros + reverb)", no "voz total vs. resto": toda combinación que use esa familia debe tratarse como partición ternaria (RP, verificado en V3.1).

### 1.2 Hipótesis central del encargo

"Diferentes canciones pueden necesitar métodos distintos." Esta investigación la trata como hipótesis a evaluar, no como axioma. La evidencia documental disponible **apoya su plausibilidad** (ver §4-Q1, §5), pero su confirmación es PVA.

### 1.3 Restricciones de independencia respetadas

- Clasificación construida desde cero a partir de la literatura consultada; no importa estructuras, nomenclaturas ni fórmulas del proyecto SDV-SDI_SGM ni de MQR.
- No existe un número obligatorio de métodos ni de consensos; la taxonomía (§3) sigue la estructura de la literatura, no un esquema externo.
- Librosa excluido en todo el documento (mencionado solo para indicar alternativas, nunca como propuesta).

---

## 2. Metodología y fuentes

Búsqueda documental sobre cuatro frentes: (a) literatura de ensambles en separación musical (arXiv, TISMIR); (b) documentación oficial de plataformas con ensambles en producción (MVSEP, UVR); (c) literatura de fusión multirresolución y filtrado de Wiener; (d) literatura de estimación de incertidumbre y enrutamiento tipo mixture-of-experts. Detalle completo con enlaces en BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md.

Criterios de inclusión: fuente primaria u oficial siempre que exista; toda deducción marcada; todo lo no verificable etiquetado.

---

## 3. Taxonomía propia de métodos

Taxonomía plana, derivada de la literatura (M01–M14). Cada entrada define: qué es, cómo funciona, aplicación en SDV/SDI, ventajas, limitaciones, requisitos de información, riesgos y fuente.

---

### M01 — Línea base: un modelo por objetivo, sin combinación

**Qué es:** ejecutar un único modelo para SDV y otro para SDI, sin fusión ni selección.
**Funcionamiento:** ninguna decisión en tiempo de ejecución; el "consenso" es la elección a priori hecha por el proyecto (las bases actuales).
**Aplicación:** es la situación actual del proyecto; sirve como referencia contra la que medir cualquier método añadido.
**Ventajas:** coste mínimo; sin artefactos nuevos de combinación; resultados reproducibles.
**Limitaciones:** no aprovecha información complementaria; un solo modelo hereda todos sus sesgos (HD: en el benchmark de ensamble de MSS, todo modelo individual fue superado por el ensamble en voces/bajo/batería [RP: arXiv:2410.20773]).
**Requisitos:** ninguno.
**Riesgos:** los errores sistemáticos del modelo elegido quedan intactos (p. ej., atenuación de respiraciones o alteración de colas de reverb).
**Fuente:** arXiv:2410.20773 [RP].

### M02 — Selección por características de la canción (reglas acústicas, sin entrenamiento)

**Qué es:** medir propiedades de la mezcla (nivel estimado de reverberación, densidad instrumental, panorámica vocal, ratio de energía vocal/total) y elegir entre un conjunto pequeño de estrategias mediante reglas explícitas.
**Funcionamiento:** extracción de descriptores globales de la mezcla → evaluación de reglas tipo umbral → selección de estrategia. Es un enrutador determinista, transparente y auditable.
**Aplicación SDV:** canciones con voz muy reverberante → estrategia conservadora (proteger colas); voz seca y protagonista → estrategia de máxima fidelidad.
**Aplicación SDI:** instrumentación densa → priorizar limpieza; pasajes ambientales → priorizar espacialidad.
**Ventajas:** interpretable; bajo coste computacional; no requiere entrenamiento; las reglas pueden ser discutidas y aprobadas por la dirección técnica.
**Limitaciones:** los umbrales iniciales son HIP; los descriptores globales pueden no capturar situaciones mixtas (canciones con secciones muy distintas); riesgo de sobreajustar reglas a casos anecdóticos.
**Requisitos de información:** descriptores de señal medibles sin Librosa (análisis espectral propio, detección de voicing, estimación aproximada de RT60 — su eficacia real es DES, PVA).
**Riesgos:** reglas mal calibradas enrutan mal; fronteras duras entre estrategias dentro de una canción (ver M10/M12).
**Fuente:** construcción propia sobre prácticas estándar de enrutamiento acústico [DT]; la existencia de sistemas que condicionan su salida a la actividad de fuente (MRX-C condiciona la separación a etiquetas de actividad detectadas [RP: Petermann et al.]) confirma que la caracterización previa de la señal aporta información útil [RP].

### M03 — Selección por clasificador ligero entrenado

**Qué es:** como M02, pero la correspondencia características → estrategia se aprende de datos etiquetados (qué estrategia sonó mejor en qué tipo de canción).
**Funcionamiento:** igual que M02; la capa de decisión es un modelo pequeño entrenado.
**Aplicación:** idéntica a M02, con mejor frontera de decisión si hay datos.
**Ventajas:** fronteras suaves y aprendizaje de interacciones entre descriptores.
**Limitaciones:** requiere etiquetas de "qué estrategia funcionó mejor", que en este proyecto solo pueden venir de validación auditiva humana (recurso caro); riesgo de sobreajuste; opacidad parcial.
**Requisitos:** dataset propio de preferencias auditivas del proyecto; sin él, no viable (DES: ninguna fuente documentó esta construcción para este uso exacto).
**Riesgos:** heredar sesgos del etiquetado; error sistemático difícil de detectar.
**Fuente:** generalización directa del concepto de enrutamiento entrenado [DT]; ver también M13.

### M04 — Combinación por promedio ponderado fijo (ensemble lineal)

**Qué es:** ejecutar varios modelos y promediar sus salidas con pesos fijos, elegidos a priori.
**Funcionamiento:** dos variantes con naturaleza muy distinta:
- **(a) promedio en dominio de espectrograma/máscara:** promediar espectrogramas de potencia o máscaras suaves y reconstruir con la fase de la mezcla;
- **(b) promedio directo de formas de onda estéreo de modelos distintos:** riesgo alto de cancelación de fase y filtrado peine (DT; la propia MVSEP mantiene un algoritmo premium "phase-corrected instrumental", lo que documenta que el problema de fase entre combinaciones es conocido en la práctica [HD: MVSEP]).

**Evidencia de producción:** la MVSEP publica su ensamble vocal+instrumental como "promedio ponderado de tres modelos — BS Roformer 124-bands (contado dos veces), SCNet y MelBand Roformer becruily deux —, donde el modelo más fuerte lidera cada ensamble (2x) mientras los otros dos templan sus artefactos" [HD: mvsep.com]. El patrón líder-mayoría + atenuadores ya está en producción y documentado por el propio servicio.
**Ventajas:** reduce varianza; amortigua artefactos idiosincráticos de cada modelo; coste lineal en número de modelos; sin entrenamiento.
**Limitaciones:** el promedio **empuja hacia la media**: atenua lo que solo un modelo capta con intensidad (detalle expresivo, respiración, cola de reverb tenue) — exactamente el material prioritario de SDV (DT); pesos fijos no se adaptan a la canción; no resuelve errores correlacionados (si varios modelos son ciegos a lo mismo, el promedio no lo recupera).
**Requisitos:** stems alineados temporalmente (requisito ya resuelto en el proyecto según el maestro); decisión de dominio de fusión (potencia vs. forma de onda).
**Riesgos:** suavizado excesivo con pérdida de transitorios en SDI y de matices en SDV; cancelación de fase si se fusiona en forma de onda.
**Fuente:** MVSEP [HD]; arXiv:2410.20773 [RP]; análisis de riesgo [DT].

### M05 — Fusión en dominio de potencia con filtro de Wiener

**Qué es:** tratar las estimaciones de varios modelos como estimaciones de varianza espectral de las fuentes y combinarlas mediante un filtro de Wiener (multicanal o monofónico), en lugar de promediar las señales.
**Funcionamiento:** se combinan espectrogramas de potencia (medias ponderadas por confianza), se recalcula un filtro de Wiener que reparte la energía de la mezcla entre fuentes de forma coherente y se reconstruye. Esta vía es el estándar del ecosistema SiSEC/open-unmix para combinar fuentes a partir de espectrogramas de potencia [RP: sigsep/open-unmix; RP: Consistent Wiener Filtering]. UVR implementa ensambles con modo "Wiener" [HD: repo UVR].
**Aplicación SDV:** ideal para proteger fase y coherencia: la fase se mantiene anclada a la mezcla (o se estima coherente), evitando el artefacto de fase de M04(b).
**Aplicación SDI:** combinar estimaciones de instrumental de varios modelos conservando transitorios mejor que el promedio de formas de onda (HIP: el anclaje de fase preserva la localización temporal; PVA).
**Ventajas:** fundamento estadístico sólido; coherencia de reconstrucción; compatible con los requisitos de colas y espacialidad.
**Limitaciones:** sensible a la calidad de las varianzas estimadas; coste superior al promedio simple; la corrección de fase exacta entre modelos distintos sigue siendo problema abierto (DES en detalles de implementación).
**Riesgos:** si las varianzas están mal estimadas (modelo con "fugas"), el Wiener reparte mal la energía; no corrige errores comunes.
**Fuente:** sigsep tutorial (multichannel Wiener) [RP]; consistent Wiener filtering [RP]; UVR [HD].

### M06 — Fusión por estadísticas robustas por bin (mediana / min / max)

**Qué es:** combinar varias estimaciones seleccionando, por cada bin tiempo-frecuencia, la mediana, el mínimo o el máximo entre modelos.
**Funcionamiento:** operación punto a punto no lineal. La mediana es robusta a modelos atípicos; min/max implementan políticas agresivas de supresión/preservación.
**Evidencia de producción:** UVR documenta estos algoritmos de ensamble ("Averaging" y selección de algoritmo por tipo de stem; variantes max/min/median según versión) [HD: repo UVR].
**Aplicación SDV:** min en bins donde se quiere conservar todo lo posible (no atenuar nada que algún modelo juzgue vocal) — política conservadora; max para recuperar contenido atenuado por otros modelos.
**Aplicación SDI:** política agresiva de limpieza (min de energía vocal estimada).
**Ventajas:** inmunidad a outliers; control fino por política; barato.
**Limitaciones:** discontinuidades por bin → "musical noise" y artefactos burbuja si los modelos discrepan mucho (DT); la operación es incoherente temporalmente (sin suavizado); pérdida del fundamento probabilístico.
**Requisitos:** alineación exacta entre modelos; umbral de discrepancia.
**Riesgos:** artefactos de discontinuidad; destrucción de colas si la política es agresiva; no recomendado como fusión primaria para SDV (DT/HIP).
**Fuente:** UVR [HD]; análisis [DT].

### M07 — Promedio de máscaras suaves (fusionar la decisión, no la señal)

**Qué es:** promediar las máscaras suaves (o funciones de ganancia) que cada modelo aplica a la mezcla, y aplicar la máscara combinada con la fase de la mezcla.
**Funcionamiento:** fusión en el espacio de decisiones de ganancia; reconstrucción única.
**Ventajas:** fase inherente coherente (fase de la mezcla); reduce la varianza de la decisión; evita el problema de fase de M04(b); barato.
**Limitaciones:** solo disponible directamente para modelos basados en máscara espectral (la familia RoFormer sí; Demucs opera en forma de onda — su máscara interna no es directamente accesible sin modificaciones, DES en detalles); promediar máscaras de modelos con resoluciones TF distintas exige alineación.
**Riesgos:** la máscara promediada puede quedar por debajo de lo necesario en bins de alta discrepancia (atenuación de matices, como en M04); granularidad TF distinta entre familias dificulta la fusión justa.
**Fuente:** fundamento estándar de separación espectral con fase de mezcla [RP: literatura de máscaras TF]; viabilidad [DT].

### M08 — Mapas de acuerdo/desacuerdo entre modelos (diagnóstico epistémico)

**Qué es:** medir la discrepancia entre estimaciones de varios modelos por bin/sección y convertirla en un **mapa de confianza**, no en una señal de salida.
**Funcionamiento (pseudocódigo conceptual, no implementación):**

```
para cada región (t, f):
    d = dispersión(estimaciones de los modelos en esa región)   # varianza normalizada
    si d < umbral_bajo:   consenso → usar cualquiera / promedio
    si d > umbral_alto:   desacuerdo → NO fusionar ciegamente:
                          marcar región como incierta y derivar a
                          revisión, política conservadora o selección única
```

**Fundamento:** en estimación de incertidumbre, la discrepancia entre miembros de un ensemble es el proxy estándar de incertidumbre epistémica (deep ensembles) [RP: literatura de incertidumbre, p. ej. Springer AI Review 2023]. Advertencia publicada relevante: la correlación entre estimadores reduce la validez de la discrepancia como incertidumbre — los modelos pueden estar de acuerdo y equivocarse juntos [RP].
**Aplicación SDV:** regiones de desacuerdo probablemente contienen respiraciones, colas, coros tenues → candidatas a conservación conservadora.
**Aplicación SDI:** desacuerdo en zonas vocales residuales → candidatas a limpieza selectiva.
**Ventajas:** separa la función "detectar" de la función "decidir"; barato; auditable; no destruye nada por sí solo.
**Limitaciones:** no es una señal, es un diagnóstico; requiere definir la dispersión y los umbrales (HIP); falsa sensación de certeza con modelos correlacionados.
**Riesgos:** si se convierte en política automática sin validación, puede amplificar al modelo mayoritario (ver §4-Q4).
**Fuente:** literatura de incertidumbre [RP]; construcción propia [DT].

### M09 — Verificación de consistencia suma-igual-a-mezcla (auditoría del residual)

**Qué es:** comprobar, por región, si la suma de los stems producidos reproduce la mezcla, y tratar el residual (mezcla − suma de stems) como material con información propia.
**Funcionamiento (pseudocódigo conceptual):**

```
residual = mezcla − (SDV + SDI)          # por sección
si energía(residual) > umbral por banda:
    hay contenido que ningún modelo reclamó:
    → candidato a: pérdida de respiración/cola (SDV) o de
      transitorio (SDI), o contenido no modelado
    → bandera de calidad; no se recupera automáticamente
```

**Aplicación SDV:** detectar pérdida de respiraciones o colas de reverb absorbidas por el instrumental.
**Aplicación SDI:** detectar transitorios sustraídos indebidamente.
**Ventajas:** barato; objetivo; detecta pérdidas sin necesitar referencias limpias; respeta el criterio del encargo de no asumir que el residual es contenido recuperable: aquí el residual se usa para **evaluar desacuerdos y pérdidas**, no para "recuperar" contenido (la recuperación automática queda fuera de esta investigación).
**Limitaciones:** el residual mezcla múltiples causas (pérdida real, cola legítima, ruido de fondo); los umbrales son HIP; no localiza la causa, solo levanta la bandera.
**Riesgos:** interpretar todo residual como error llevaría a "rellenar" el instrumental con contaminación — opuesto al objetivo de SDI.
**Fuente:** propiedad algebraica estándar de los sistemas de separación [HD/DT]; uso como diagnóstico [HIP propia].

### M10 — Selección/combinación por segmentos temporales con transiciones suaves

**Qué es:** aplicar estrategias distintas por secciones de la canción (estrofa con voz protagonista vs. puente ambiental) con transiciones suaves (crossfade de pesos).
**Funcionamiento:** dividir la señal en ventanas (p. ej., de 5–15 s con solape), decidir estrategia por ventana (M02 o M08 como entrada), fusionar pesos con rampa.
**Evidencia de apoyo:** los propios separadores segmentan en chunks con solape para suavizar transiciones (HD: MVSEP documenta la opción "Overlap" en Demucs4 HT como mecanismo para suavizar transiciones entre ventanas y aprovechar más contexto [HD: MVSEP]) — el mecanismo de transición suave es práctica establecida en producción.
**Aplicación SDV:** respiraciones y frases con reverb local → estrategia conservadora local; coros → política distinta.
**Aplicación SDI:** pasajes densos → limpieza; pasajes con solo instrumental → máxima fidelidad.
**Ventajas:** responde a la estructura musical real; compatible con M02/M08/M12.
**Limitaciones:** las fronteras de sección rara vez coinciden con fronteras acústicas limpias (la reverb de la voz cruza la frontera: la cola no respeta la segmentación); riesgo audible de discontinuidad si el crossfade es corto; multiplica decisiones (complejidad operativa).
**Requisitos:** detector de secciones (DES respecto a su calidad); política de solape; control de continuidad de fase y nivel.
**Riesgos:** parcheado audible; escalado de coste (decisión por ventana); las colas de reverb que cruzan fronteras son el caso difícil (DT).
**Fuente:** overlap en producción [HD]; diseño [DT]; riesgos [DT/HIP].

### M11 — Ponderación por bandas de frecuencia / multirresolución

**Qué es:** usar pesos o modelos distintos por banda de frecuencia, o apoyarse en representaciones multirresolución para decisiones diferenciadas.
**Evidencia:** la ventaja de la multirresolución está publicada: MRX demuestra que combinar varias resoluciones de STFT supera a cualquier resolución única en separación de habla/música/SFX [RP: arXiv:2212.07327]. La complementariedad por fuente entre dominios también está publicada: los modelos de dominio temporal (Demucs/Conv-TasNet) superan a los espectrales en batería y bajo, mientras los espectrales superan en voces y "other" [RP: Défossez et al., hal-02379796]. La propia familia Mel-Band es la demostración en producción de que el enfoque por bandas melódicas mejora el perfil vocal (RP, verificado en V3.1).
**Aplicación SDV:** banda baja/media (fundamental y armónicos de voz) → modelo conservador; banda alta (sibilancias, aire de la reverb) → modelo con mejor resolución fina.
**Aplicación SDI:** transitorios de batería viven en el dominio temporal de banda ancha → argumento para confiar en estimaciones de dominio temporal en esas bandas (RP parcial).
**Ventajas:** alineado con la evidencia publicada de especialización por dominio/frecuencia.
**Limitaciones:** la fusión cruzada de modelos con granularidades distintas no es trivial (resolución TF, fase); sin evidencia publicada directa de que la fusión por bandas entre modelos heterogéneos mejore la calidad perceptual (DES); coste de alineación.
**Riesgos:** artefactos en las fronteras entre bandas; desequilibrio espectral audible.
**Fuente:** MRX [RP]; hal-02379796 [RP]; diseño [DT/HIP].

### M12 — Estrategia global por canción + ajuste local justificado (marco híbrido de dos niveles)

**Qué es:** el encargo lo describe explícitamente: elegir una estrategia global para la canción y permitir ajustes locales cuando estén justificados.
**Funcionamiento:** nivel 1: M02/M03 eligen estrategia global; nivel 2: M08 (mapas de desacuerdo) y M09 (auditoría del residual) marcan regiones locales donde el ajuste está justificado; M10 gobierna las transiciones.
**Ventajas:** responde directamente al encargo; jerarquía clara de decisiones; cada ajuste local requiere justificación explícita (evita el parcheado indiscriminado).
**Limitaciones:** es un marco, no un método atómico; su valor depende de la calidad de las piezas; ninguna pieza tiene validación perceptual en este proyecto (PVA).
**Riesgos:** complejidad de gobernanza; el ajuste local puede introducir las discontinuidades que M10 intenta evitar.
**Fuente:** diseño propio [HIP]; piezas con evidencia parcial [RP/HD].

### M13 — Enrutamiento aprendido tipo mixture-of-experts (gating entrenado)

**Qué es:** una red de enrutamiento (gating) que aprende a asignar entradas a expertos, con activación dispersa o densa.
**Estado de la literatura:** fundamento clásico en "Adaptive Mixture of Local Experts" (Jacobs et al., 1991) y desarrollo moderno con enrutamiento top-k, expert-choice y activación dispersa [RP: literatura MoE]. En audio hay enrutamiento jerárquico entrenado (p. ej., MoHAVE con router intermodal que ajusta pesos según el contexto de ruido [RP: arXiv:2502.10447]).
**Nota aclaratoria:** el algoritmo "Bandit v2" de MVSEP es un **nombre de modelo** cinematográfico (speech/music/sfx) y no un sistema de selección tipo bandit [HD: MVSEP]; evitar la confusión terminológica.
**Aplicación potencial:** enrutamiento por canción/segmento entrenado sobre preferencias del proyecto.
**Ventajas (si hubiera datos):** fronteras de decisión aprendidas; adaptabilidad real.
**Limitaciones:** requiere entrenamiento con etiquetas de preferencia que el proyecto no tiene; no se puede construir sin costo de datos y cómputo; opaco.
**Riesgos:** heredar sesgos; error sistemático invisible.
**Veredicto en esta etapa:** diferido (no descartado en principio; inviable sin datos). [DT]
**Fuente:** literatura MoE [RP]; evaluación de viabilidad [DT].

### M14 — Indicadores perceptuales sin referencia como decisores automáticos

**Qué es:** usar métricas de calidad sin referencia (familias PESQ/PEAQ/ViSQOL y derivados) para decidir automáticamente qué estimación es mejor.
**Estado:** estas métricas están diseñadas y validadas para habla (PESQ, ViSQOL) y audio general (PEAQ), no para calidad de separación musical con preservación de matices expresivos; su correlación con la percepción en stems de música es limitada y dependiente del material [RP: literatura de evaluación de audio; DES en la magnitud exacta para este caso].
**Veredicto:** **descartado como decisor automático**; admisible solo como indicador de apoyo secundario, siempre subordinado a validación auditiva. [DT]
**Fuente:** literatura de evaluación [RP]; veredicto [DT].

---

## 4. Respuesta a las preguntas técnicas obligatorias

### Q1. ¿Es posible identificar qué familia o modelo funciona mejor según las características de una canción?

**Respuesta:** es plausible y parcialmente demostrable en la literatura, pero no trivial. Evidencia: (a) el análisis de ensamble jerárquico documentó que el rendimiento por stem depende del género y la instrumentación [RP: arXiv:2410.20773]; (b) la especialización por dominio (temporal vs. espectral) está publicada por fuente [RP: hal-02379796]; (c) MVSEP publica diferencias por fuente dentro de la misma superfamilia (Mel-Band mejor en vocales, peor en bajo) [RP, verificado en V3.1]. Lo que **no está documentado** es un método validado para asignar canciones a modelos automáticamente (DES). La viabilidad es HIP con respaldo indirecto.

### Q2. ¿Qué características permiten orientar la selección?

Candidatas documentadas o plausibles: nivel y tipo de reverberación estimada (la existencia de modelos dedicados a reverb confirma la separabilidad de esta propiedad [HD: MVSEP reverb removal]); densidad instrumental; presencia de coros/backings (existencia de modelos dedicados lead/backing y choir [HD: MVSEP]); panorámica y ancho estéreo de la voz; ratio energía vocal/instrumental; actividad vocal vs. ambiental (MRX-C usa actividad de fuente como condición [RP]). Todas las reglas de decisión concretas: HIP/PVA.

### Q3. ¿Cómo detectar acuerdo, discrepancia y qué significa?

Medios: mapa de dispersión entre estimaciones por región TF (M08); auditoría de residual (M09). Significado: la discrepancia mide **desacuerdo entre estimadores**, que es proxy de incertidumbre epistémica — pero no certeza de error: si los modelos comparten datos e inductores, pueden coincidir en un error (limitación publicada de los ensembles [RP]). El significado operativo que propongo (HIP): **discrepancia alta = región de decisión delicada**; **consenso = región estable**, sin garantía de corrección.

### Q4. ¿Cómo evitar que un modelo mayoritario imponga una separación incorrecta?

Medidas propuestas (DT/HIP): (1) preferir mediana a media ante N≥3 modelos (M06) cuando se fusione; (2) no usar el conteo de modelos como criterio de verdad; (3) tratar el consenso entre modelos correlacionados como evidencia débil (RP: limitación conocida de los ensembles); (4) introducir un **criterio de conservación** específico para SDV: ante desacuerdo, el defecto costoso es atenuar contenido vocal genuino, por lo que la política por defecto en zonas inciertas es conservadora (HIP). El ensamble oficial de MVSEP evita el problema por diseño: el modelo más fuerte "lidera" (peso doble) y los demás solo "templan artefactos" [HD: MVSEP] — es un consenso asimétrico, no democrático.

### Q5. ¿Combinar señales completas, segmentos, bandas o componentes?

La evidencia no apoya una respuesta única: la especialización por fuente y dominio (RP: hal-02379796) apoya la fusión por **componentes/fuente**; MRX apoya la **multirresolución** (RP); la producción en MVSEP usa fusión global fija (HD). Propongo (HIP): fusión global fija como línea base; segmentos como refinamiento solo donde M08/M09 lo marquen; bandas como área experimental.

### Q6. ¿Qué riesgos aparecen al promediar stems de diferentes modelos?

(1) Cancelación de fase y filtrado peine si se promedian formas de onda con fases independientes (DT; la existencia del algoritmo "phase-corrected instrumental" premium en MVSEP lo documenta como problema real [HD]). (2) Atenuación de lo que solo un modelo capta (DT). (3) Suavizado de transitorios (DT). (4) Artefactos combinados: el promedio puede crear artefactos que ninguno de los modelos tenía (DT). (5) Los stems de distintos modelos no suman exactamente la mezcla: la propiedad suma-igual-a-mezcla se rompe tras promediar (DT) — M09 la convierte en bandera diagnóstica.

### Q7. ¿Cuándo conviene seleccionar un único resultado en vez de fusionar?

Cuando: (a) la discrepancia entre modelos es alta y sistemática (la fusión mezclaría dos decisiones incompatibles); (b) el objetivo es preservación (SDV) y la fusión tiende a atenuar; (c) el coste computacional prohíbe ejecutar todos los modelos; (d) existe una base validada auditivamente para esa clase de canción. [DT/HIP]

### Q8. ¿Cómo evitar que la combinación destruya respiraciones, matices, reverberación o transitorios?

Medidas (DT/HIP): fusionar en dominio de potencia con fase anclada (M05/M07) en lugar de formas de onda (M04b); política conservadora por defecto en zonas inciertas (Q4); restricciones de continuidad en fusión por segmentos (M10); auditoría de residual (M09) como detección temprana de pérdida; validación auditiva como árbitro final (encargo).

### Q9. ¿Cómo distinguir una mejora real de una simple reducción de energía?

Criterios propuestos (DT/HIP, sin métricas SDR): (1) el residual de la mezcla no crece de forma anómala (M09); (2) los mapas de acuerdo no muestran supresión sistemática en zonas de consenso (M08); (3) validación auditiva ciega A/B — el único árbitro aceptado por el encargo; (4) verificación de que lo eliminado era contaminación (coros, reverb vocal) y no expresión (respiraciones, colas legítimas): esta distinción es inherentemente perceptual (PVA).

### Q10. ¿Qué indicadores pueden ayudar a decidir automáticamente sin sustituir la evaluación auditiva?

Candidatos (HIP): mapas de dispersión entre modelos (M08); energía de residual por banda (M09); descriptores de mezcla (M02). Advertencia: ninguno mide calidad perceptual; todos son proxies de **riesgo**, no de **bondad**. Su función correcta es encolar regiones y casos para revisión, no decidir (DT).

### Q11. ¿Puede una estrategia para SDV y otra distinta para SDI?

Sí, con tres argumentos: (1) los objetivos son asimétricos (conservar vs. reducir) — la política ante el desacuerdo debe ser opuesta: SDV conservadora (ante duda, conservar), SDI agresiva (ante duda, limpiar) (DT/HIP); (2) la especialización por dominio publicada es distinta por fuente (RP: hal-02379796); (3) MVSEP ya trata ambas tareas con familias y ensambles distintos en producción (HD). Conclusión: no solo puede, sino que debe (HIP).

### Q12. ¿Cómo determinar la estrategia por canción sin entrenamiento costoso?

Vía M02 (reglas acústicas con umbrales discutidos y aprobados por la dirección técnica) + M08/M09 como diagnóstico, manteniendo un conjunto pequeño de estrategias seleccionables. El aprendizaje (M03/M13) queda diferido hasta que existan datos de preferencia del proyecto. Esto responde al objetivo de "sistema inteligente y técnicamente justificado" sin entrenamiento: reglas interpretables + diagnóstico objetivo + arbitraje auditivo humano. [HIP]

### Q13. ¿Qué complejidad computacional y operativa introducen los métodos?

| Método | Coste computacional adicional | Coste operativo | Nota |
|---|---|---|---|
| M01 | nulo | nulo | línea base |
| M02 | bajo (descriptores) | bajo | reglas a mantener |
| M03/M13 | medio (inferencia de gating) | alto (datos, entrenamiento) | diferido |
| M04 | n×separaciones | medio | n modelos |
| M05 | n×separaciones + Wiener | medio | coste del filtro |
| M06/M07 | fusiones baratas tras n separaciones | bajo-medio | — |
| M08/M09 | bajo (análisis de stems ya calculados) | bajo | diagnóstico |
| M10/M11 | según granularidad | medio-alto | decisiones múltiples |
| M12 | suma de lo anterior | alto | marco completo |

[DT]

Consideración adicional: en el entorno operativo del proyecto (MVSEP, límites de cuota y estados de disponibilidad documentados en V3.1), los métodos que multiplican separaciones (M04/M05/M06/M07 con n≥3 modelos) tienen coste operativo real — la propia MVSEP marca sus ensambles como lentos o premium [HD: MVSEP]. El diagnóstico (M08/M09) opera sobre stems ya calculados: coste marginal bajo, pero requiere stems alineados (requisito resuelto en el proyecto según el maestro).

---

## 5. Adaptación a cada canción

### 5.1 Situaciones del encargo y respuesta de la taxonomía

| Situación | Método(s) relevantes | Justificación | Evidencia |
|---|---|---|---|
| Voz principal muy reverberante | M02 (regla), M05/M07 (fusión conservadora) | proteger colas; evitar atenuación | HIP/PVA |
| Dobles, coros y armonías | M08 (mapa de desacuerdo), M09 | los coros son la zona de mayor discrepancia esperada | HIP; apoyado en RP de modelos dedicados lead/backing |
| Voz panoramizada/estéreo | M02 (descriptor de ancho), M11 | espacialidad por banda | DT/HIP |
| Instrumentación densa | M02 (regla de densidad), M04/M05 | fusión más agresiva tolerable | HIP |
| Guitarras distorsionadas | M04/M05 con modelos de dominio espectral | contenido armónico denso favorece dominio espectral (RP parcial: hal-02379796) | RP/DT |
| Batería compleja | estimaciones de dominio temporal (RP: hal-02379796) | los transitorios se preservan mejor en dominio temporal | RP |
| Teclados/capas atmosféricas | M11, M02 | espacialidad y bandas | HIP |
| Grandes cambios de densidad | M10/M12 | decisión por sección | HIP |
| Voz protagonista vs. ambiental | M02/M10 | estrategia distinta por región | HIP |

Ninguna de estas reglas está validada; el cuadro es el mapa de hipótesis a comprobar (PVA).

### 5.2 ¿Por canción, por sección o ambos?

Análisis de riesgos (el encargo exige no dar la adaptación local por hecha):

- **Por canción completa:** estable, sin discontinuidades; pero las canciones con secciones muy distintas pierden calidad local. Coste bajo.
- **Por secciones:** responde a la estructura musical; introduce riesgos de discontinuidad (fase, nivel, timbre), coste de decisiones múltiples, y el problema documentado de que las colas de reverb no respetan fronteras de sección (DT). La práctica de producción (overlap en MVSEP) demuestra que la transición suave es alcanzable, pero es una decisión de ingeniería delicada [HD].
- **Combinación de ambos (M12):** propuesta preferente, condicionada a que las transiciones locales estén justificadas por M08/M09. No es conclusión: es recomendación a auditar. [HIP]

---

## 6. Criterios de comparación (resumen; detalle en la matriz CSV)

La matriz MATRIZ_COMPARATIVA_METODOS_CONSENSO_V1.csv evalúa los 14 métodos según los 11 criterios del encargo, con etiqueta de evidencia por celda. Síntesis: ningún método domina en todos los criterios; los métodos de fusión (M04–M07) ganan en robustez ante outliers pero pierden en preservación; los de diagnóstico (M08/M09) ganan en detectar desacuerdos sin coste, pero no producen señal; los de enrutamiento (M02/M03/M13) ganan en adaptabilidad y difieren en coste de datos.

---

## 7. Compatibilidades e incompatibilidades entre métodos

**Incompatibilidades estructurales (DT):**
- M04(b) (promedio de formas de onda entre modelos con fase independiente) es incompatible con la preservación de fase que exigen las prioridades del proyecto → no recomendado como fusión primaria.
- M06 como fusión primaria en SDV: la operación punto a punto sin suavizado es incompatible con la conservación de matices.
- M14 como decisor automático: incompatible con el criterio de no sustituir la validación auditiva.

**Combinables (DT/HIP):**
- M02 + M08 + M09: enrutamiento con diagnóstico objetivo — columna vertebral del marco M12.
- M04(a)/M05/M07: fusión lineal en dominio de potencia/máscara — variantes de una misma decisión de dominio.
- M10 + M12: adaptación local gobernada por el marco.
- M08/M09 son compatibles con todos: son observadores, no fusiones.

---

## 8. Residual y desacuerdos

Tratamiento según el encargo: no minimizarlo a cualquier precio; usarlo para evaluar desacuerdos; no asumir que es contenido recuperable. Posición de esta investigación:

1. El residual es **evidencia de pérdida o de contenido no reclamado** (M09), no materia prima para recuperación automática (HIP coherente con la restricción).
2. Las **diferencias entre modelos** (mezcla − estimación_i) contienen lo que cada modelo sacrificó: son el material más informativo para construir el mapa de confianza (M08) y para decidir dónde la fusión es peligrosa (DT).
3. Ninguna regla aquí declarada está validada: todo PVA.

---

## 9. Complejidad computacional y operativa

Ver tabla de Q13 y su consideración adicional. Síntesis: los observadores (M08/M09) son los métodos con mejor relación coste/aporte; las fusiones multi-modelo pagan el precio de n separaciones por pasada; los marcos (M12) pagan en gobernanza. En el entorno operativo del proyecto, el coste de cuota y tiempo de MVSEP es un factor real de decisión (HD: estados de disponibilidad y cuota documentados en V3.1).

---

## 10. Recomendación razonada

### 10.1 Métodos que merecen pasar a la siguiente etapa

- **M08 (mapas de acuerdo/desacuerdo)** — como diagnóstico; barato, auditable, compatible con todo; su mayor riesgo (modelos correlacionados) está documentado y se controla no tratando el consenso como verdad.
- **M09 (auditoría de residual)** — como detección de pérdidas; barato y objetivo.
- **M04(a)/M05/M07 (fusión en dominio de potencia/máscara con fase anclada)** — la única vía de fusión coherente con las prioridades de fase y espacialidad; el ensamble ponderado fijo es el patrón ya validado en producción por MVSEP [HD].
- **M02 (reglas acústicas interpretables)** — la vía de adaptación por canción sin entrenamiento; los umbrales iniciales deben venir de la dirección técnica y validarse auditivamente.
- **M10 (adaptación por secciones con transiciones suaves)** — condicionada: solo donde M08/M09 lo justifiquen, con crossfade gobernado.
- **M12 (marco híbrido global+local)** — como estructura de gobernanza de las decisiones, con ajuste local siempre justificado.

### 10.2 Métodos que conviene descartar (en esta etapa)

- **M14** (métricas sin referencia como decisores): descartado como decisor; admisible como indicador de apoyo.
- **M04(b)** (promedio de formas de onda entre modelos con fase independiente): descartado como fusión primaria por riesgo de fase (HD del problema en producción; DT del mecanismo).
- **M06 como fusión primaria de SDV:** descartado (riesgo de musical noise); admisible como política puntual en SDI.

### 10.3 Métodos diferidos

- **M03 y M13** (selección aprendida): requieren datos de preferencia que el proyecto no tiene; no descartados en principio, diferidos hasta disponer de etiquetas auditivas.
- **M11** (fusión por bandas entre modelos heterogéneos): sin evidencia directa publicada; experimental.

### 10.4 ¿Varias estrategias seleccionables por canción?

**Sí** (HIP con respaldo indirecto): la evidencia de especialización por fuente/dominio/género (RP en múltiples fuentes) y la asimetría de objetivos SDV/SDI justifican un conjunto pequeño de estrategias (no muchas) con selección interpretable (M02) y diagnóstico objetivo (M08/M09). No se propone el número; lo decide la dirección técnica.

### 10.5 ¿Estrategias distintas para SDV y SDI?

**Sí** (Q11): política de desacuerdo asimétrica — SDV: conservar ante la duda; SDI: limpiar ante la duda, con las salvaguardas de M09 para no destruir transitorios.

---

## 11. Propuesta de prototipo mínimo (conceptual, sin implementar)

**Nombre de estudio:** "Estudio de dos estrategias × dos objetivos, con diagnóstico".

**Composición:**
1. **Dos estrategias seleccionables** (número mínimo; no es un consenso obligatorio): E-Conservadora (orientada a SDV: fusión en dominio de potencia con política de conservación ante desacuerdo) y E-Limpieza (orientada a SDI: fusión con política de reducción ante desacuerdo).
2. **Dos observadores** (no fusionan, solo miden): mapa de acuerdo (M08) y auditoría de residual (M09).
3. **Selección entre estrategias por canción:** reglas acústicas interpretables (M02), con umbrales propuestos por la dirección técnica y validación auditiva manual en primera instancia (sin automatización inicial).
4. **Registro:** cada decisión (estrategia elegida, desacuerdos observados, residual por banda) queda documentado para alimentar futuras reglas y, eventualmente, datos de preferencia (que habilitarían M03/M13 diferidos).

**Hipótesis a comprobar en la siguiente etapa:**
- H1: la fusión en dominio de potencia con fase anclada preserva matices vocales mejor que el promedio de formas de onda (PVA).
- H2: el mapa de desacuerdo correlaciona con las regiones donde la fusión daña (PVA).
- H3: la auditoría del residual detecta pérdidas de respiraciones/colas/transitorios (PVA).
- H4: dos estrategias seleccionadas por reglas simples superan a una única estrategia global en un panel de canciones variadas (PVA — es la formalización directa de la hipótesis central del encargo).

**Qué se deja fuera y por qué:** promedio de formas de onda (riesgo de fase, HD/DT); métricas sin referencia como decisores (no sustituyen la audición); enrutamiento entrenado (sin datos); fusión por bandas entre modelos heterogéneos (sin evidencia directa); más de dos estrategias (el número lo fija la dirección técnica tras evidencia, no el diseño).

---

## 12. Límites y lo desconocido

- No existe, hasta donde alcanzan las fuentes, un método publicado y validado de selección automática de estrategia por canción para este contexto exacto: la propuesta es una construcción del proyecto sobre piezas con evidencia parcial (HIP).
- La correlación de errores entre modelos — el mayor riesgo de todo consenso — solo puede evaluarse empíricamente con los stems del proyecto (PVA).
- Los umbrales de M02/M08/M09 son incógnitas completas (DES).
- La calidad perceptual de cualquier fusión es PVA por definición del encargo.

---

## 13. Trazabilidad de fuentes

Detalle completo con enlaces en BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md. Afirmaciones principales y su fuente:

- Ensamble jerárquico de MSS supera a modelos individuales; dependencia del género/instrumentación: arXiv:2410.20773 [RP].
- Ensamble ponderado oficial de MVSEP (BS 124-bands ×2, SCNet, MelBand; líder con peso doble) y algoritmo "phase-corrected instrumental": mvsep.com [HD].
- Modos de ensamble de UVR (average y algoritmos por stem): repositorio de UVR [HD].
- Fusión por filtro de Wiener a partir de espectrogramas de potencia; multicanal: sigsep/open-unmix; Consistent Wiener Filtering [RP].
- Multirresolución (MRX) supera a resolución única; condicionamiento por actividad (MRX-C): arXiv:2212.07327; TISMIR CDX23 [RP].
- Dominio temporal mejor para batería/bajo; espectral mejor para voces/other: hal-02379796 [RP].
- Discrepancia entre ensembles como proxy de incertidumbre epistémica, con limitación por correlación: Springer AI Review 2023 y literatura de deep ensembles [RP].
- Enrutamiento MoE (gating, top-k, expert-choice): literatura MoE [RP]; MoHAVE como ejemplo en audio [RP].
- Overlap de chunks como transición suave en producción: MVSEP (Demucs4 HT) [HD].

**FIN DEL INFORME PRINCIPAL**
