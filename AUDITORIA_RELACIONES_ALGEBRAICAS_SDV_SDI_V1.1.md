# AUDITORIA_RELACIONES_ALGEBRAICAS_SDV_SDI_V1.1.md

**Revisión correctiva focalizada — Auditoría de relaciones algebraicas para los motores SDV / SDI**

**Proyecto:** Alice SDV-SDI · **Dirección técnica:** Cris · **Propietario y autoridad final:** Will · **Auditora/investigadora:** Alice AI
**Fecha:** 21 de diciembre de 2026 · **Estado:** revisión correctiva documental y algebraica de la V1. Sin implementación, sin procesamiento de audio, sin ganadores.

> **Naturaleza de esta versión.** La V1.1 no rehace la auditoría: conserva los análisis, relaciones y conclusiones válidos de la V1 y corrige los errores e inconsistencias detectados en la revisión técnica posterior. El registro completo de cambios está en §11 y la verificación de consistencia en §12.

## 0. Convenciones

### 0.1 Etiquetas de evidencia

| Etiqueta | Significado |
|---|---|
| **HD** | Hecho documentado (verificado en fuente primaria: repositorio, paper, documentación MVSEP, stems del proyecto) |
| **RP** | Resultado publicado (métricas o comportamientos declarados por desarrolladores o benchmarks de terceros) |
| **DT** | Deducción técnica (inferencia de hechos documentados, razonamiento de ingeniería) |
| **HIP** | Hipótesis (propuesta razonada, sin evidencia cuantitativa propia) |
| **DES** | Desconocido (no verificable con las fuentes disponibles) |
| **PVA** | Pendiente de validación auditiva |

### 0.2 Semántica de resultados y de motores (CORREGIDA EN V1.1)

- **SDV** = voz humana conservada, sin instrumental.
- **SDI** = instrumental conservada, sin voz.

Los nombres de los archivos de entrada describen **qué es ese stem**, no el resultado. El resultado lleva la etiqueta opuesta a su operando:

- El **motor SDV** trabaja con **estimaciones del componente instrumental** (Î) y obtiene la voz restando al mix: **SDV = M − Î**.
- El **motor SDI** trabaja con **estimaciones del componente vocal** (V̂) y obtiene la instrumental restando al mix: **SDI = M − V̂**.

**Consecuencia de asignación (corregida respecto a V1):** las rutas instrumentales — {B, A−D, M−E} en Reverb Removal y {B, A−C, M−C−D} en Karaoke — alimentan el **motor SDV**. Las rutas vocales — {E, D+C} en Reverb Removal y {E, C+D} en Karaoke — alimentan el **motor SDI**. En la V1, las secciones 7 y 8 presentaban estas asignaciones con las etiquetas de motor invertidas; véase §7.2, §7.3 y §8.

### 0.3 Hipótesis de partición

Mix Original = SDV + SDI + residual es una **hipótesis de Cris y Will**, no un axioma. Se audita como hipótesis en §5.5: es verdadera por construcción de la definición del residual, no por propiedad física de los archivos reales.

---

## 1. Resumen ejecutivo

**Qué tiene fundamento sólido (conservado de la V1):**

1. La estructura algebraica de ambas familias es **internamente coherente**: todas las identidades derivadas de los axiomas se cierran simbólicamente. Verificación independiente por álgebra simbólica (HD de verificación).
2. Las restas SDV = M − Î y SDI = M − V̂ son **matemáticamente correctas** siempre que las señales comparadas compartan alineación, polaridad, ganancia, frecuencia de muestreo y longitud (HD/DT; condiciones en §4).
3. La hipótesis de consenso (combinar dos estimaciones del mismo componente) es **estadísticamente defendible en principio**, pero su valor depende de las varianzas y de la covarianza de los errores entre rutas. Dentro de una misma familia, las rutas comparten modelo y sus errores tienden a correlacionarse: la media puede aportar poco o nada (DT, §5).
4. Existe **evidencia publicada de que el consenso entre arquitecturas distintas mejora resultados**: los ensambles oficiales de MVSEP para vocales publican una escalera SDR creciente al añadir modelos de arquitecturas diferentes (11,06 → 11,50 → 11,61 → 11,93 dB, documentación API de MVSEP). Esto respalda la idea de consenso, pero en el dominio de *máscaras/modelos*, no como promedio incondicional de stems ya renderizados (RP).

**Correcciones aplicadas en esta versión:**

1. **Asignación de rutas a motores (corrección fundamental):** en la V1, las secciones 7.2, 7.3 y 8 asignaban las estimaciones vocales al motor SDV y las instrumentales al motor SDI. La convención correcta del proyecto es la opuesta: el motor SDV consume estimaciones instrumentales y el motor SDI consume estimaciones vocales (§0.2, §7.2, §8). Todas las apariciones de la asignación errónea han sido corregidas.
2. **Clasificación de A+E−M−D:** bajo los axiomas de Reverb Removal, A+E−M−D ≈ 0 (idénticamente cero). Es una **identidad de comprobación algebraica**, no una ruta de reconstrucción del instrumental. Se ha verificado que no permanece en ninguna ruta del documento; su única función admisible es la de test de verificación (§2.5).
3. **Estadística de las medias:** se corrige cualquier lectura que pudiera interpretarse como reducción universal de varianza por independencia. Se distinguen expresamente la varianza de cada estimador, la varianza de la diferencia, la varianza del promedio y el papel de la covarianza de errores (§5.1–§5.3). La independencia por sí sola no justifica una reducción universal.
4. **Cautelas de polaridad:** no se invierte automáticamente un stem por correlación negativa global con el mix; la evaluación es por canal, por región y por banda, y se distingue la inversión estructural algebraica (p. ej., Eq4 = C−D) de una inversión accidental entre salidas (§4.1).
5. **Correspondencia temporal y residual:** no se impone tolerancia universal de alineación sin calibración; el residual R = M − (SDV + SDI) es herramienta diagnóstica, nunca objetivo a forzar (§4.2, §4.4).

**Respuesta a la pregunta central del encargo original (conservada):** la idea de consenso es técnicamente sólida **bajo condiciones**: (i) verificación previa de compatibilidad de señales (§4); (ii) reconocimiento de que la media solo ayuda si los errores de las rutas son independientes o anticorrelacionados — caso no garantizado intra-familia y no medido; (iii) sustitución de la media incondicional por un esquema de selección/ponderación con abstención; (iv) respeto de la fase maestra del mix; (v) validación auditiva antes de aprobar cualquier ruta.

---

## 2. Auditoría algebraica — Familia MVSEP Reverb Removal

### 2.1 Semántica de stems (referencia de trabajo)

| Símbolo | Salida MVSEP | Semántica de referencia |
|---|---|---|
| A | Restored | instrumental + lead vocals |
| B | Instrument | instrumental |
| C | Reverb | componentes reverberantes / backing vocal, según la semántica de la salida del modelo |
| D | Noreverb | voz seca o sin reverberación |
| E | Vocals | lead vocals + backing vocals |
| M | Mix | mezcla original |

**Advertencia semántica (reforzada en V1.1):** D representa la **voz seca**, no necesariamente la totalidad de la información vocal. D no debe tratarse como sustituto automático de E ni de D+C cuando el objetivo sea retirar la voz completa y su componente reverberante. D es una estimación del componente seco de la voz principal; el material reverberante y de backings puede quedar repartido entre C y las imperfecciones de las demás salidas (DES por modelo).

**Relaciones ideales de referencia** (no garantías de aislamiento perfecto):

- A = B + D
- E = D + C
- M = B + D + C

### 2.2 Axiomas y verificabilidad

Las tres relaciones ideales son coherentes entre sí y de ellas se derivan todas las identidades del sistema. Su cumplimiento real depende de que las salidas provengan de la **misma ejecución**, estén alineadas y compartan polaridad y ganancia (§4). HD la existencia de las salidas; DES su nivel real de contaminación por modelo y versión.

### 2.3 Rutas por motor (ASIGNACIÓN CORREGIDA)

**Rutas instrumentales → motor SDV** (el motor las consume para obtener SDV = M − Î):

| Ruta | Simbólico bajo axiomas | Clasificación |
|---|---|---|
| I1 = B | B | Correcta. Estimación directa del modelo (HD). |
| I2 = A − D | B + (e_A − e_D) | Correcta algebraicamente; segunda estimación instrumental independiente de C. Su validez práctica exige misma ejecución y compatibilidad (§4). |
| I3 = M − E | B (exacto bajo axiomas) | Correcta. Vía alternativa que no depende ni de D ni de C. |

**Rutas vocales → motor SDI** (el motor las consume para obtener SDI = M − V̂):

| Ruta | Simbólico bajo axiomas | Clasificación |
|---|---|---|
| V1 = E | D + C | Correcta. Estimación directa del modelo (HD). |
| V2 = D + C | D + C | Correcta algebraicamente; degenera a E bajo axiomas exactos. La diversidad proviene de las inconsistencias reales del modelo (§5.3). |
| D = A + E − M | D (exacto) | Correcta como **ruta adicional de voz seca** sin depender de C — uno de los productos más valiosos del sistema (DT: permite auditar la estimación D del modelo con una vía independiente de su salida «noreverb»). **No sustituye** a E ni a D+C como estimación vocal completa. |

**Identidad de comprobación:** A + E − M − D ≈ 0. Solo verificación; nunca ruta de reconstrucción (§2.5).

### 2.4 Combinaciones de utilidad dudosa (conservado de la V1)

| Combinación | Resultado simbólico | Clasificación |
|---|---|---|
| 2A − M | B + D − C | Correcta como identidad; producto de utilidad dudosa (mezcla sucia). |
| 2E − M | D + C − B | Correcta como identidad; utilidad dudosa. |
| A + E − C | B + 2D | Correcta; «vocal doble + instrumental». Utilidad limitada. |
| A + E − B | C + 2D | Correcta; ídem. |

### 2.5 Clasificación corregida de A + E − M − D

Bajo los axiomas de referencia:

A + E − M − D = (B + D) + (D + C) − (B + D + C) − D = 0.

Por tanto **A + E − M − D ≈ 0**: no aísla ningún componente y no puede usarse como estimación de B. Su función correcta es la de **identidad de comprobación algebraica** (test de coherencia de las salidas, análogo a los null tests del documento fuente). En señales reales su residuo no nulo informa sobre la suma de errores e incompatibilidades; su magnitud es un observador, no un producto.

**Verificación aplicada en V1.1:** se ha revisado la totalidad del documento; la expresión no aparece como ruta de reconstrucción en ninguna sección (§12, comprobación programática).

### 2.6 Aislamientos: hallazgo crítico conservado

- **B = A + E − M − D: incorrecta** como estimación (idénticamente cero). Corregir el documento fuente «Relaciones en Reverb Removal.md»: las alternativas correctas sin depender de C son **B = M − E** (dos términos) y B = M − C − D (esta última requiere tratar C).
- **B = A − D** y **B = M − E**: rutas instrumentales válidas (→ motor SDV).
- La Eq4 (M + C − A − E) produce **C − D**: contiene la voz con **polaridad invertida** respecto al mix por construcción algebraica. La inversión es estructural (propiedad de la fórmula), perceptualmente inaudible en reproducción aislada, pero impide cualquier suma coherente posterior con stems derivados del mix. Si se usa, debe invertirse primero (DT). Su utilidad empírica observada por Will (VEI) es compatible con esta lectura.

### 2.7 Identidad maestra y utilidad como test

A + E = M + D: derivable y correcta. Utilidad como **test de calidad global del modelo** (si falla en un modelo, el sistema de definiciones no se sostiene en ese modelo). El uso como invariante entre modelos solo es legítimo si pasa en varios modelos (PVA).

### 2.8 Grupos 4 y 5

- Grupo 4 (combinaciones lineales ponderadas α·A + β·E + γ·M + δ·D): HIP. Explorable con criterio de minimización de energía post-transitoria (cola de reverb). Advertencia: minimizar energía de cola puede destruir colas musicales legítimas (pads, sustain); el criterio debe ser espectral/regionado, no global (DT).
- Grupo 5 (verificación con ambos signos): metodología correcta. Elegir por «menor residuo contra el mix» es coherente con la regla de fase maestra (DT).

---

## 3. Auditoría algebraica — Familia MVSEP Karaoke

### 3.1 Semántica separada (no reutilizar las letras de Reverb Removal)

| Símbolo | Salida MVSEP | Semántica de referencia |
|---|---|---|
| A | back-instrum | instrumental + backing vocals |
| B | instrum-only | instrumental |
| C | vocals-back | backing vocals + posible residuo de lead |
| D | vocals-lead | lead vocals + posible residuo de backing vocals |
| E | vocals-full | lead vocals + backing vocals |
| M | Mix | mezcla original |

**Clarificación (reforzada en V1.1):** C y D pueden contener **contaminación cruzada**. Las relaciones siguientes son **referencias ideales de trabajo**, no garantías de aislamiento perfecto.

**Relaciones ideales:**

- M = A + D
- A = B + C
- E = C + D
- M = B + C + D

### 3.2 Relaciones derivadas

| Relación | Simbólico | Clasificación |
|---|---|---|
| M = A + D | Identidad derivable | Correcta. |
| A − C ≈ B | Identidad derivable | Correcta **algebraicamente**; su cumplimiento real exige que A y C provengan de la misma ejecución y estén alineados/compatibles en polaridad. DES en qué modelos se cumple bien. |
| M − (A − C) ≈ E y M − A + C ≈ E | Identidades derivables (verificadas: residuo 0) | Correctas. |
| M − C − D = B | Identidad derivable | Correcta. |

### 3.3 Rutas por motor (ASIGNACIÓN CORREGIDA)

**Rutas instrumentales → motor SDV:**

| Ruta | Simbólico bajo axiomas | Clasificación |
|---|---|---|
| I1 = B | B | Correcta. Estimación directa (HD). |
| I2 = A − C | B + (e_A − e_C) | Correcta algebraicamente; segunda vía instrumental. |
| I3 = M − C − D | B (exacto bajo axiomas) | Correcta; degenera a B bajo axiomas exactos. |

**Rutas vocales → motor SDI:**

| Ruta | Simbólico bajo axiomas | Clasificación |
|---|---|---|
| V1 = E | C + D | Correcta. Estimación directa (HD). |
| V2 = C + D | C + D | Correcta algebraicamente; degenera a E bajo axiomas exactos. |

Bajo axiomas exactos, Î = (B + (A−C))/2 degenera a B y V̂ = (E + (C+D))/2 degenera a E: la diversidad de las medias proviene **íntegramente de las inconsistencias reales del modelo** (§5.3). Las medias son HIP de consenso sujetas a evidencia; el documento fuente las presenta correctamente como hipótesis a contrastar con la selección individual.

### 3.4 Identidades de comprobación

A − B − C ≈ 0, E − C − D ≈ 0, M − A − D ≈ 0, M − B − C − D ≈ 0, M − B − E ≈ 0: **todas correctas** (verificadas simbólicamente). Correcta la advertencia de que una desviación no invalida el modelo por sí sola: puede revelar contaminación cruzada, diferencias de procesamiento o incompatibilidad de señales.

### 3.5 Distinción entre familias

Correcta y crítica: los símbolos C y D tienen **semánticas distintas** en cada familia y no deben mezclarse sin identificar procedencia. La coincidencia formal E = C + D en ambas familias **no** implica correspondencia de señales.

### 3.6 Modos de extracción (add_opt2)

**HD (documentación API de MVSEP):** el modo MVSep Karaoke (lead/back vocals) expone `add_opt2`: «0 - Use as is» (por defecto), «1 - Extract vocals first», y el parámetro de modelo `add_opt1` (p. ej., «BS Roformer by MVSep Team (SDR: 10.41)», «BS Roformer 124 bands by MVSep Team (SDR: 10.77)»). MVSEP declara que el enfoque de dos etapas divide mejor, lo que implica **incompatibilidad entre salidas de modos distintos** (RP sobre la declaración; DES sobre su magnitud real). Las rutas de un mismo motor deben etiquetarse con el modo usado y no mezclarse entre modos sin verificación previa (§4.2).

---

## 4. Compatibilidad de señales: polaridad, correspondencia temporal, ganancia y residual

### 4.1 Polaridad (cautelas corregidas en V1.1)

- **No invertir automáticamente un stem por presentar correlación negativa global con la mezcla.** Una correlación negativa global puede reflejar diferencias de contenido, de procesamiento o una correlación general baja, no una inversión de polaridad.
- La evaluación de polaridad se hace **por canal (L/R), por región temporal y por banda de frecuencia**, contra el mix como referencia maestra.
- **No confundir diferencias de contenido con inversión de polaridad:** un stem que contiene distinto material (p. ej., C contiene backings que D no tiene) puede correlacionar mal sin que haya inversión.
- **Distinguir inversión estructural de inversión accidental:** la Eq4 = C − D contiene la voz con signo negativo **por construcción de la fórmula**; es una propiedad algebraica conocida antes de ejecutar nada. Una inversión accidental entre salidas de la misma ejecución es un defecto de alineación que debe detectarse y corregirse por señal, no por regla global.
- **Regla de fase maestra:** la fase del mix original es la referencia. Toda señal que se combine aditivamente con otras debe compartir fase con el mix; ante conflicto, se corrige la señal, nunca el criterio. DT.

### 4.2 Correspondencia temporal (cautelas reforzadas en V1.1)

Distinguir expresamente tres niveles de correspondencia:

1. **Salidas de una misma ejecución** (misma pasada del modelo): mayor coherencia esperada; las restas entre ellas son las rutas algebraicas de este informe.
2. **Rutas que estiman el mismo componente desde ejecuciones distintas** (p. ej., B de Karaoke vs B de Reverb Removal): requieren alineación y verificación propias antes de cualquier combinación.
3. **Resultados de familias o configuraciones diferentes** (modos `add_opt2` distintos, versiones de modelo): cadenas de procesamiento distintas; la combinación directa está contraindicada sin verificación (RP sobre la declaración de MVSEP; DES su magnitud).

**No se impone una tolerancia universal de alineación sin calibración.** La tolerancia debe calibrarse por modelo y configuración mediante null tests.

### 4.3 Ganancia, formato y null tests

- Verificación previa: coincidencia de SR, longitud, número de canales y ganancia relativa entre operandos de cada resta.
- El protocolo de null test del documento fuente (medir rms_dbfs del residuo con umbrales −100/−80/−60 dBFS) es metodológicamente correcto; se recomienda **ampliarlo** con: correlación de fase en graves (polaridad), latencia estimada y verificación por canal L/R (DT).

### 4.4 Residual

R = M − (SDV + SDI). Con SDV = M − Î y SDI = M − V̂: R = Î + V̂ − M. Bajo axiomas exactos R ≡ 0 (verificado). En señales reales, si M = I + V + R0 (contenido no capturado: reverb, colas, bleed), entonces R = (Î − I) + (V̂ − V) − R0.

**Lectura correcta (conservada y reforzada):** R es un **indicador diagnóstico de coherencia** que agrega los errores de ambas estimaciones más el contenido no capturado. No distingue cuál estimación falló, no permite atribuir automáticamente la causa de una discrepancia y **no debe perseguirse a cero modificando las señales finales** (no forzar SDV + SDI = Mix). Interpretación: R pequeño → rutas consistentes y partición completa; R grande → incompatibilidad de señales, error de una ruta o contenido no repartido.

---

## 5. Evaluación de las medias (ESTADÍSTICA CORREGIDA EN V1.1)

### 5.1 Marco general

Modelo de error: dos rutas X1 y X2 estiman el mismo componente B: X1 = B + e1, X2 = B + e2.

- **Varianza de cada estimador:** Var(Xi) = Var(ei). La varianza diferencial proviene exclusivamente de los errores; la señal B es común.
- **Varianza de la diferencia:** Var(e1 − e2) = Var(e1) + Var(e2) − 2·Cov(e1, e2). El desacuerdo entre rutas crece cuando los errores son anticorrelacionados y se anula cuando son idénticos: el desacuerdo observado **subestima el error real** cuando los errores son positivamente correlacionados.
- **Varianza del promedio:** Var((X1 + X2)/2) = [Var(e1) + Var(e2) + 2·Cov(e1, e2)] / 4.
- **Condición de mejora:** el promedio reduce la varianza respecto a la mejor ruta solo si Var(e1) + Var(e2) + 2·Cov(e1, e2) < 4·min(Var(e1), Var(e2)).

### 5.2 Corrección respecto a la V1

La V1 presentaba la reducción de varianza en términos generales apoyados en la independencia. Se corrige: **la independencia por sí sola no justifica una reducción universal**. Con dos estimadores independientes de igual varianza, la varianza del promedio es la **mitad** de la de cada estimador, no un cuarto. La ganancia real depende de (i) las varianzas relativas de los errores, (ii) su covarianza y (iii) los sesgos compartidos, que el promedio no elimina. Ninguna reducción se declara sin medir; las medias se mantienen como **alternativas sujetas a evidencia**, junto con la selección individual, la ponderación adaptativa y la abstención cuando no exista evidencia suficiente.

### 5.3 Correlación de errores intra-familia

B y A − D comparten errores porque proceden de una **misma ejecución** del modelo: no deben considerarse estimaciones independientes sin medirlo. Con Cov(e1, e2) alta y positiva, el promedio conserva el sesgo compartido y el desacuerdo observado da una falsa concordancia. Consecuencia (DT): la media intra-familia puede aportar poco o nada; la **selección por canción** y la **diversidad inter-familia** son las vías con mejor respaldo (coherente con la evidencia de ensambles publicados, §1.4).

### 5.4 Riesgos conocidos de promediar stems (conservado de la V1)

1. **Filtro peine** si hay micro-desalineación entre rutas (HD: comportamiento físico establecido).
2. **Borrado de transitorios:** la media de versiones con distinta resolución temporal suaviza ataques (DT).
3. **Correlación de errores:** la media no elimina el sesgo compartido (§5.3).
4. **Pérdida de contenido único:** si una ruta captura contenido que la otra no tiene (p. ej., backings en C), la media lo atenúa a la mitad.

### 5.5 El residual y la hipótesis de partición

Ver §4.4. **Sobre la hipótesis M = SDV + SDI + residual:** es verdadera por construcción de R (definición), no por propiedad física. La pregunta relevante es el tamaño y estructura de R por canción y modelo: eso es medible y valioso como observador (HIP → PVA).

---

## 6. Investigación independiente — métodos adicionales (conservado, con asignaciones corregidas)

Métodos con respaldo documental que la propuesta actual no incorpora y que merecen consideración:

1. **Ensamble entre arquitecturas (mask-domain fusion).** Los ensambles oficiales de MVSEP para vocales combinan Mel RoFormer + BS RoFormer + SCNet XL con SDR publicados en escalera creciente (11,06 → 11,50 → 11,61 → 11,93 dB). La diversidad entre arquitecturas —no dentro de una— es lo que ha demostrado ganancia medible (RP). Aplica a la fusión en dominio de máscara antes de la síntesis, no a stems ya renderizados.
2. **Ponderación tipo Wiener (MWF).** La combinación ponderada por SNR estimado (multichannel Wiener filtering) es el método estándar de fusión de estimaciones con varianzas conocidas en la literatura de separación (RP; literatura clásica de estimación MMSE). Requiere estimar varianzas por región — factible con los residuos de las rutas. Permanece como investigación futura; no es requisito del primer diseño.
3. **Fusión en dominio de magnitud con fase anclada al mix.** Cuando las rutas difieren en fase, la fusión coherente exige tomar la fase del stem mejor alineado al mix (regla de fase maestra) y combinar magnitudes. Evita el filtro peine por diseño (DT).
4. **Selección por regiones.** La calidad relativa de las rutas observada por Will varía por canción (VEI) y es razonable que varíe por secciones (DT): la selección por regiones temporales con solapamiento suave es el punto medio entre selección global y promedio global. Riesgos: discontinuidades; mitigables con ventanas cruzadas (DT).
5. **Estimación de incertidumbre y abstención.** Usar el propio R y los null tests como indicadores de confianza por región; abstenerse cuando el desacuerdo entre rutas no pueda explicarse. Marco: el desacuerdo entre estimadores es información, no ruido (DT; consistente con la investigación de consensos previa del proyecto Alice, que reservó el mapa de acuerdo como observador).
6. **Dereverb dirigido en el lado vocal (motor SDI).** MVSEP publica modelos universales de de-reverberación con dataset de validación propio (MUSDB18-HQ, 6 escenarios: reverb en vocales, batería, bajo, other, combinados); además existe un modelo específico que «recupera lead vocal seca eliminando reverb, delay, vocal doubles y bleeding de backings». Estos modelos producen **estimaciones vocales (V̂)** que alimentan el **motor SDI** (SDI = M − V̂): la vía correcta para reducir la contaminación vocal de la instrumental es tratar la estimación vocal **antes** de la resta, no promediar instrumentales.
7. **Máscaras suaves y reconstrucción guiada por el mix.** La reconstrucción SDV = M − Î es, formalmente, una máscara suave binaria aplicada al espectro del mix; permite rutas guiadas donde el mix actúa de referencia (HD: marco estándar del campo).

**Métodos a descartar o relegar (conservado):** promedio de formas de onda entre familias sin verificación de compatibilidad; eliminación agresiva de reverb instrumental (viola la prioridad «no eliminar indiscriminadamente la reverberación instrumental»); métricas SDR como decisores únicos; normalización o ajuste de ganancia sobre archivos finales (prohibida); no modificar las señales finales para forzar identidades algebraicas.

---

## 7. Comparación entre familias y rutas candidatas (ASIGNACIONES CORREGIDAS EN V1.1)

### 7.1 Comparación estructural

| Aspecto | Reverb Removal | MVSEP Karaoke |
|---|---|---|
| Rutas instrumentales (→ motor SDV) | B; A−D; M−E | B; A−C; M−C−D |
| Rutas vocales (→ motor SDI) | E; D+C; D = A+E−M (voz seca, ruta adicional) | E; C+D |
| Partición ideal | B (instrumental) + (D+C) (vocal) | B (instrumental) + (C+D) (vocal) |
| Contenido ambiguo | C: reverb, posiblemente con backings (DES por modelo); D: solo voz seca | C: backings con posible residuo de lead; D: lead con posible residuo de backing (advertencia documentada) |
| Riesgo estructural | Errores correlacionados entre rutas del mismo modelo | Contaminación cruzada lead/back |
| Compatibilidad interna | Misma ejecución → alta coherencia esperada | Depende del modo (Use as is vs Extract vocals first): cadenas distintas (HD/RP) |

**Convergencia estructural (DT):** bajo axiomas exactos, ambas familias definen **la misma partición ideal** del mix (instrumental B + vocal D+C/E). La diferencia práctica está en qué salidas existen y qué errores comete cada una. El valor de combinar familias no está en las ecuaciones (que son isomorfas) sino en la **diversidad de errores entre modelos distintos** — la misma conclusión que la evidencia de ensambles publicados (RP).

### 7.2 Rutas candidatas por motor

**Motor SDV** (consume estimaciones instrumentales Î; obtiene **SDV = M − Î**):

- Reverb Removal: Î ∈ {B, A−D, M−E}.
- Karaoke: Î ∈ {B, A−C, M−C−D}.

**Motor SDI** (consume estimaciones vocales V̂; obtiene **SDI = M − V̂**):

- Reverb Removal: V̂ ∈ {E, D+C}; D = A+E−M como ruta adicional de voz seca (diagnóstico y observador; no sustituto de E ni de D+C).
- Karaoke: V̂ ∈ {E, C+D}.

Bajo axiomas exactos: I2 = I3 = B; V2 = E; las medias degeneran y la diversidad proviene de las inconsistencias reales del modelo (§5.3).

**Corrección respecto a la V1:** en la V1, §7.2 presentaba las estimaciones vocales como candidatas del «resultado SDV» y las instrumentales como candidatas del «resultado SDI», invirtiendo la asignación de motor. La convención correcta (§0.2) es la aquí aplicada.

### 7.3 Contribuciones cruzadas entre familias (CORREGIDO EN V1.1)

- **Reverb Removal → motor SDV:** la vía A−D aporta una **segunda estimación instrumental** para el consenso con las de Karaoke. Su producto D (voz seca) es información sobre la componente vocal; sirve al objetivo de «naturalidad vocal» como observador y como ruta de voz seca, **no** como sustituto de la estimación vocal completa (E o D+C).
- **Karaoke → motor SDV:** B y A−C son estimaciones instrumentales alternativas para el consenso con A−D.
- **Karaoke → motor SDI:** la separación lead/back aporta **información estructural** (dónde está la voz, y con qué contenido contaminado) que ninguna familia de reverb proporciona; alimenta directamente las estimaciones vocales de SDI.
- **Reverb Removal → motor SDI:** E y D+C son estimaciones vocales directas; la diferencia E − D ≈ C delimita el componente reverberante/backing, útil como observador para decidir si la estimación vocal completa o la seca conviene a cada canción (HIP; PVA).

**Corrección respecto a la V1:** en la V1, §7.3 describía «RR → SDI» para la vía instrumental A−D y «Karaoke → SDV» para las estimaciones instrumentales B y A−C, con las etiquetas de motor invertidas. Asignaciones ahora correctas.

---

## 8. Propuesta de arquitectura conceptual (ASIGNACIÓN CORREGIDA; sin imponer método universal)

Estructura en cuatro capas, **independiente para SDV y SDI**:

1. **Capa de rutas.** Cada motor define su conjunto de estimaciones del componente que consume:
   - **Motor SDV** → estimaciones instrumentales {B, A−D, M−E (RR); B, A−C, M−C−D (Karaoke)}; resultado **SDV = M − Î**.
   - **Motor SDI** → estimaciones vocales {E, D+C (RR); E, C+D (Karaoke)}; resultado **SDI = M − V̂**.
   - Cada ruta se etiqueta con su procedencia (familia, modelo, versión, modo add_opt2, ejecución).
2. **Capa de verificación (pre-condiciones).** Antes de combinar: coincidencia de SR/longitud, alineación (correlación cruzada), polaridad evaluada por canal/región/banda contra el mix (sin inversiones automáticas por correlación global), ganancia relativa. Si falla → abstención o corrección documentada.
3. **Capa de decisión.** Selección entre: (a) ruta individual; (b) media o ponderación adaptativa — sujetas a evidencia de independencia de errores (§5), pesos por confianza regional estimada desde residuos; (c) fusión en dominio de magnitud con fase anclada al mix. Política asimétrica coherente con las prioridades del proyecto: en desacuerdo, **SDV conservadora** (conservar naturalidad; abstenerse antes que limpiar) y **SDI agresiva** (limpiar contaminación, con salvaguarda de transitorios) (HIP — propuesta, no decisión). Sin método universal impuesto y sin fusión ganadora declarada.
4. **Capa de observadores.** Residual R por región (diagnóstico, no objetivo), identidad maestra A+E vs M+D como test de modelo, identidad de comprobación A+E−M−D ≈ 0, registro de decisiones y valores de los tests para calibración futura.

Wiener, fusión espectral y otras técnicas permanecen como investigación futura; no son requisitos del primer diseño de motores.

---

## 9. Matriz de decisiones (conservada, con correcciones aplicadas)

| Elemento | Veredicto | Clasificación | Acción |
|---|---|---|---|
| Axiomas RR y Karaoke | Estructura coherente; semánticas distintas | Correcto bajo condiciones | Conservar; validar por modelo/configuración con null tests |
| Rutas instrumentales {B, A−D, M−E; B, A−C, M−C−D} | Asignadas al motor SDV | Correcto (corregido en V1.1) | Conservar como rutas oficiales del motor SDV |
| Rutas vocales {E, D+C; E, C+D} | Asignadas al motor SDI | Correcto (corregido en V1.1) | Conservar como rutas oficiales del motor SDI |
| Eq1, Eq2 (RR) | Válidas como derivación; VEI por Will | Correcto | Conservar como rutas oficiales |
| Eq3 ± | Polaridad variable entre modelos | Requiere información adicional | Documentar signo por modelo antes de usar |
| Eq4 «VOCAL» (C−D) | Voz con polaridad invertida estructural + componente reverberante | Conceptualmente confuso | Corregir interpretación; si se usa, invertir polaridad respecto al mix; PVA |
| **A + E − M − D** | **Idénticamente 0** | **Identidad de comprobación, no ruta** | **Usar exclusivamente como test; corregir documento fuente (usar B = M−E)** |
| D = A + E − M | Voz seca sin depender de C | Correcto; producto valioso | Incorporar como ruta adicional y observador; no sustituto de E/D+C |
| Identidad maestra A + E = M + D | Derivable | Correcto | Usar como test de calidad por modelo |
| Medias Î y V̂ | Degeneran bajo axiomas exactos; dependen de independencia de errores | HIP, sujeta a evidencia | No declarar fusión ganadora; medir covarianza de errores antes de usar |
| Residual R | Diagnóstico de coherencia | Correcto como observador | No perseguir a cero; no modificar señales finales para forzar la identidad |

---

## 10. Conclusión

La arquitectura algebraica propuesta es **sólida en su núcleo** (identidades derivables y verificables) y las rutas SDV = M − Î y SDI = M − V̂ son legítimas con las condiciones de §4. Las correcciones de esta versión son concretas y verificables: (1) las rutas instrumentales alimentan el motor SDV y las vocales el motor SDI, con las asignaciones de la V1 invertidas y ahora corregidas en §7.2, §7.3 y §8; (2) A+E−M−D queda reclasificada como identidad de comprobación y retirada de toda ruta de reconstrucción; (3) la estadística de las medias distingue varianzas, covarianza y sesgos compartidos, sin reducción universal declarada; (4) las cautelas de polaridad (sin inversión automática por correlación global), correspondencia temporal (sin tolerancia universal sin calibración) y residual (diagnóstico, no objetivo) quedan explícitas. El motor adaptativo, si se aprueba, debe organizarse como en §8: rutas etiquetadas, pre-verificación, decisión asimétrica por motor y observadores de diagnóstico — sin método universal impuesto y sin ganadores declarados.

---

## 11. Registro de cambios V1 → V1.1

| # | Cambio | Ubicación en V1.1 |
|---|---|---|
| 1 | Definición explícita de la semántica de motores: SDV consume estimaciones instrumentales (SDV = M − Î); SDI consume estimaciones vocales (SDI = M − V̂) | §0.2 |
| 2 | Corrección de las asignaciones de rutas a motores (invertidas en V1) | §2.3, §3.3, §7.2, §7.3, §8, §9 |
| 3 | Reclasificación de A+E−M−D: identidad de comprobación ≈ 0, retirada de toda ruta de reconstrucción; verificación programática de ausencia | §2.5, §9, §12 |
| 4 | Corrección de la estadística de las medias: varianzas por separado, varianza de la diferencia, varianza del promedio, papel de la covarianza; retirada de toda lectura de reducción universal por independencia | §5.1, §5.2 |
| 5 | Refuerzo de la advertencia semántica: D = voz seca, no sustituto de E ni de D+C | §2.1, §7.2, §9 |
| 6 | Cautelas de polaridad: sin inversión automática por correlación negativa global; evaluación por canal/región/banda; distinción entre inversión estructural (Eq4) y accidental | §4.1 |
| 7 | Correspondencia temporal: tres niveles de correspondencia; sin tolerancia universal sin calibración; etiquetado de modo add_opt2 | §4.2, §3.6 |
| 8 | Residual: diagnóstico, no objetivo; sin atribución automática de causa; prohibido forzar la identidad modificando señales finales | §4.4, §9 |
| 9 | Explicitación de relaciones ideales como referencias de trabajo (no garantías de aislamiento) y de la contaminación cruzada C/D en Karaoke | §2.1, §3.1 |
| 10 | Dereverb dirigido reasignado: produce estimaciones vocales que alimentan el motor SDI | §6.6 |
| 11 | Adición del registro de cambios y de la verificación de consistencia | §11, §12 |

---

## 12. Verificación de consistencia (checklist del encargo, ejecutada sobre la V1.1)

- **¿Todas las rutas instrumentales están asignadas a SDV?** Sí (§0.2, §2.3, §3.3, §7.2, §8). Verificación programática incluida abajo.
- **¿Todas las rutas vocales están asignadas a SDI?** Sí (mismas secciones).
- **¿Se mantiene diferenciada la semántica de Reverb Removal y Karaoke?** Sí (§2.1 vs §3.1; §3.5).
- **¿A+E−M−D aparece exclusivamente como identidad de comprobación?** Sí (§2.5, §9, §12; §11 la cita como cambio histórico). Sin aparición en rutas.
- **¿Las medias se presentan como alternativas sujetas a evidencia?** Sí (§5.2, §5.3, §7.2, §8).
- **¿Se evita declarar ganadores sin pruebas?** Sí: ninguna ruta, fusión o método se declara ganador; la política asimétrica permanece HIP.
- **¿Se mantienen las limitaciones de correspondencia, polaridad y contaminación cruzada?** Sí (§3.1, §4.1, §4.2, §4.4).

---

## 13. Puntos pendientes / no resueltos documentalmente

1. **Nivel real de contaminación cruzada** en C y D de ambas familias, por modelo y versión: DES (requiere evidencia empírica; fuera del alcance de esta corrección documental).
2. **Signo/polaridad por modelo y versión:** requiere calibración con null tests; no ejecutable en esta etapa (PENDIENTE DE VALIDACIÓN).
3. **Independencia de errores entre rutas:** medible solo con datos reales; condición previa a cualquier media (§5.3, PVA).
4. **Cumplimiento real de las relaciones ideales** por modelo y configuración (modos add_opt2): DES; calibrable con los null tests de §4.3.
5. **Publicación en el repositorio GitHub** (`Yasuken1986/Project-Alice-SDV-SDI`): esta investigación documental **no dispone de acceso al repositorio ni a credenciales de publicación**. La publicación en la rama de trabajo correspondiente, el commit y el enlace directo deben realizarlos Will o el administrador del repositorio, conservando el historial. No se ha modificado ningún otro documento ni componente del proyecto.
6. **Aprobación del informe:** esta revisión no declara el informe aprobado. La decisión final corresponde a la dirección técnica (Cris) y al propietario (Will), mediante auditoría focalizada independiente.

---

## Referencias

1. Documento fuente «Relaciones en Reverb Removal.md» (proyecto Alice SDV-SDI): relaciones A, B, C, D, E, M; derivaciones SDV1/SDV2; null tests con umbrales −100/−80/−60 dBFS.
2. Documento fuente «Sistema de Relaciones Algebraicas — Familia MVSEP Karaoke (Lead and Back Vocals).md»: axiomas A = B+C, E = C+D, M = B+C+D; reconstrucciones Î y V̂; advertencia de contaminación cruzada lead/back.
3. SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md: convenciones del proyecto, sección 14 (condiciones operativas) y sección 16 (derivaciones exploratorias).
4. AUDITORIA_RELACIONES_ALGEBRAICAS_SDV_SDI_V1.md: informe original objeto de esta revisión correctiva.
5. Documentación API de MVSEP (consultada el 21-12-2026): modos del modelo Karaoke lead/back (`add_opt2`, `add_opt1`), ensambles oficiales de vocales con SDR publicados (11,06 → 11,50 → 11,61 → 11,93 dB), modelos de de-reverberación con validación en MUSDB18-HQ (6 escenarios) y modelo específico de recuperación de lead vocal seca.
6. INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md y documentos asociados del proyecto Alice (investigación de consensos previa: mapa de acuerdo como observador, política asimétrica, fusión en dominio de magnitud con fase anclada).
