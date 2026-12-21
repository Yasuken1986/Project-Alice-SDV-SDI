# AUDITORIA_RELACIONES_ALGEBRAICAS_SDV_SDI_V1.md

**Auditoría externa e investigación independiente — Relaciones algebraicas Reverb Removal y MVSEP Karaoke**

**Proyecto:** Alice SDV-SDI · **Dirección técnica:** Cris · **Propietario y autoridad final:** Will · **Auditora/investigadora:** Alice AI
**Fecha:** 21 de diciembre de 2026 · **Estado:** investigación documental y técnica. Sin implementación, sin procesamiento de audio, sin ganadores.

## 0. Convenciones

| Etiqueta | Significado |
|---|---|
| **HD** | Hecho documentado (fuente primaria verificada: repositorio, paper, documentación API de MVSEP) |
| **RP** | Resultado publicado (métricas o declaraciones de desarrolladores o benchmarks de terceros) |
| **DT** | Deducción técnica (inferencia de hechos documentados o razonamiento de ingeniería) |
| **HIP** | Hipótesis (propuesta razonada sin evidencia cuantitativa propia) |
| **DES** | Desconocido (no verificable con las fuentes disponibles) |
| **PVA** | Pendiente de validación auditiva |
| **VEI** | Verificación empírica de instancia (comprobada por Will en material concreto; NO propiedad universal) |

**Convención de etiquetas (aclarada por Will):** el nombre «instrumental sin voz» / «vocal sin instrumental» designa el **stem de entrada** usado para restar, no el resultado. Por tanto:

- **SDV** (resultado vocal) = Mix original − **Î** (estimación instrumental).
- **SDI** (resultado instrumental) = Mix original − **V̂** (estimación vocal).

Todos los documentos del proyecto usan las restas en este sentido. Este informe mantiene la convención.

**Hipótesis de partición (suposición de Cris y Will):** Mix Original = SDV + SDI + residual. Se audita como hipótesis, no como axioma (§5.4).

---

## 1. Resumen ejecutivo

**Qué tiene fundamento sólido:**

1. La estructura algebraica de ambas familias es **internamente coherente**: todas las identidades derivadas de los axiomas (A=B+D, E=D+C, M=B+D+C en Reverb Removal; A=B+C, E=C+D, M=B+C+D en Karaoke) se cierran simbólicamente. Verificación independiente por álgebra simbólica (DT/HD de verificación).
2. Las restas para obtener SDV y SDI desde el mix son **matemáticamente correctas** siempre que las señales comparadas compartan alineación, polaridad, ganancia, frecuencia de muestreo y longitud (HD/DT; condiciones en §4).
3. La hipótesis de consenso (media de dos estimaciones del mismo componente) es **estadísticamente defendible en principio**, pero su valor depende de la independencia de errores entre rutas. Dentro de una misma familia, las rutas comparten modelo y sus errores tienden a correlacionarse: la media puede aportar poco o nada (DT, §5).
4. Existe **evidencia publicada de que el consenso entre arquitecturas mejora resultados**: los ensambles oficiales de MVSEP para vocales publican una escalera SDR creciente al añadir modelos de arquitecturas distintas (11.06 → 11.50 → 11.61 → 11.93 dB, documentación API de MVSEP) [web_15_3_0_9]. Esto respalda la idea de consenso, pero en el dominio de *máscaras/modelos*, no como promedio de stems ya generados.

**Qué requiere revisión o corrección:**

1. **Error algebraico detectado en el documento fuente «Relaciones en Reverb Removal.md»**: la combinación «B = A+E−M−D (4 términos, cero suposiciones)» es **idénticamente cero** bajo los axiomas del propio documento; no aísla B. Alternativas correctas sin depender de C: **B = M−E** (dos términos) o B = M−C−D (§2.6). Este hallazgo es el resultado más accionable de la auditoría.
2. La **Eq4** (M+C−A−E) produce **C−D**, no una «vocal» limpia: contiene la voz con **polaridad invertida** respecto al mix. La inversión es perceptualmente inaudible en reproducción aislada, pero impide cualquier suma coherente posterior con stems derivados del mix (DT, §2.3). Su utilidad empírica observada por Will (VEI) es compatible con esta lectura, pero el producto no debe tratarse como vocal de fase maestra.
3. El **residual R = M−(SDV+SDI)** es, bajo los axiomas exactos, **idénticamente cero**: su valor real es exclusivamente diagnóstico (agrega los errores de ambas estimaciones más el contenido no capturado). No debe usarse como objetivo de reconstrucción (DT, §5.4). Coincide con la restricción del encargo.
4. Las relaciones empíricas verificadas por Will son **VEI**, no propiedades universales: no están demostradas entre familias, versiones, modos ni canciones.

**Respuesta a la pregunta central (§11 del encargo):** sí, la idea es técnicamente sólida **bajo condiciones**: (i) verificación previa de compatibilidad de señales (§4); (ii) reconocimiento de que la media solo ayuda si los errores de las rutas son independiente o anticorrelacionados — caso no garantizado intra-familia; (iii) sustitución de la media incondicional por un esquema de selección/ponderación con abstención; (iv) respeto de la fase maestra del mix; (v) validación auditiva antes de aprobar cualquier ruta.

---

## 2. Auditoría algebraica — Familia Reverb Removal

### 2.1 Axiomas

| Axioma | Clasificación | Condiciones |
|---|---|---|
| A = B+D | Correcto bajo condiciones | Define la semántica del sistema. Válida si «Restored» contiene instrumental+voz seca y la resta por polaridad es válida. Verificación por null test (VEI en el material de Will). |
| E = D+C | Correcto bajo condiciones | Válida solo con polaridad coherente entre Vocals, Noreverb y Reverb. El «±» documentado revela que la polaridad **no es estable entre modelos** — requiere información adicional por modelo (DES). |
| M = B+D+C | Correcto bajo condiciones | Partición completa del mix. Válida si C captura todo el contenido no instrumental (reverb, y posiblemente backings — ambigüedad documentada). |

### 2.2 Ecuaciones empíricas (derivaciones simbólicas verificadas)

| Ecuación | Bajo los axiomas | Clasificación |
|---|---|---|
| Eq1: A−D = B | Identidad exacta (residuo 0) | Matemáticamente correcta como derivación del axioma. VEI por Will. Su cumplimiento real depende de que Restored y Noreverb provengan de la misma ejecución, alineación y polaridad. |
| Eq2: M−(A−D) = E | Identidad exacta (residuo 0) | Matemáticamente correcta. VEI por Will. |
| Eq3: D±C = E | E = D+C exacto; D−C **no** es identidad | «Matemáticamente correcta bajo condiciones (signo/polaridad)». El ± debe documentarse por modelo. DES la causa de la variación de signo. |
| Eq4: M+C−A−E | **= C−D** (confirmado simbólicamente) | Ver §2.3. |

**Nota crítica sobre Eq1/Eq2:** la verificación de Will (VEI) demuestra que las salidas de un mismo modelo comparten alineación y polaridad en su material. **No** demuestra que la relación se mantenga entre modelos, versiones, modos ni canciones (DES generalización).

### 2.3 Análisis de la Eq4

Derivación confirmada: M+C−A−E = C−D.

1. **Como identidad algebraica:** correcta.
2. **Como producto «VOCAL»:** conceptualmente confuso. Contiene −D (voz con polaridad invertida respecto al mix) más C (reverb). La inversión de polaridad absoluta es **inaudible en reproducción aislada** (hecho acústico establecido: el oído no percibe la polaridad absoluta, solo las diferencias de fase relativa), lo que explica que el producto «suene útil» (VEI de Will). Pero viola la regla de fase maestra: **no puede sumarse coherentemente con stems derivados del mix** sin inversión previa; una suma directa provocaría cancelación de la voz.
3. La hipótesis del documento (ortogonalidad C⊥D) es plausible como aproximación espectral (DT) pero no está demostrada (PVA).
4. La ambigüedad sobre si C contiene también backings (anvuew) es real y cambia la interpretación del producto (DES; requiere información del modelo).

**Veredicto Eq4:** «Empíricamente plausible, insuficientemente demostrado» + «requiere información adicional (polaridad y contenido real de C)». Si se usa, debe corregirse la polaridad respecto al mix antes de cualquier combinación.

### 2.4 Grupo 1 — Tests de axiomas

A−B−D ≈ 0, E−D−C ≈ 0, M−B−E ≈ 0, M−A−C ≈ 0, A+E−M−D ≈ 0: **todas correctas** como identidades derivables y como tests de consistencia. Recomendación: ejecutarlas como null tests (protocolo del documento) para validar cada modelo/configuración. Correcto el criterio de umbrales propuesto (rms < −100 dBFS = patrón de oro).

### 2.5 Grupo 2 — Reconstrucciones alternativas

| Combinación | Resultado simbólico | Clasificación |
|---|---|---|
| A+E−M | D (exacto) | Correcta. **Método alternativo para vocal seco sin depender de C** — uno de los productos más valiosos del sistema (DT: permite auditar la estimación D del modelo con una vía independiente de su salida «noreverb»). |
| 2A−M | B+D−C | Correcta como identidad; producto de utilidad dudosa (mezcla sucia), como advierte el documento. |
| 2E−M | D+C−B | Correcta como identidad; utilidad dudosa. |
| A+E−C | B+2D | Correcta; «vocal doble + instrumental» (coincide con el documento). Utilidad limitada. |
| A+E−B | C+2D | Correcta; idem. |

### 2.6 Grupo 3 — Aislamientos. **HALLAZGO CRÍTICO**

| Combinación (documento) | Resultado simbólico | Clasificación |
|---|---|---|
| D = A+E−M | D | **Correcta.** |
| E = M+D−A | E | Correcta. |
| A = M+D−E | A | Correcta. |
| C = M−B−D | C | Correcta. |
| B = M−C−D | B | Correcta. |
| D = M−B−C | D | Correcta. |
| **B = A+E−M−D** | **0 (idénticamente cero)** | **INCORRECTA.** No aísla B: bajo los axiomas del propio documento el producto es el residuo nulo. Error en el documento fuente. |
| B = M−E | B | **Alternativa correcta sin dependencia de C** (2 términos). |

**Impacto:** cualquier exploración futura que use A+E−M−D como estimación instrumental producirá silencio y no podrá detectar nada. Corregir en el documento fuente. La afirmación «cero suposiciones» es falsa en ese punto: además del error de signo, la combinación correcta de 2 términos (M−E) es la vía sin suposiciones.

### 2.7 Identidad maestra

A+E = M+D: derivable y correcta. Utilidad como **test de calidad global del modelo** (si falla en un modelo, el sistema de definiciones no se sostiene en ese modelo). Coincide con el documento fuente. DT el uso como invariante entre modelos: solo si pasa en varios modelos es un invariante real (PVA).

### 2.8 Grupos 4 y 5

- Grupo 4 (combinaciones lineales ponderadas α·A+β·E+γ·M+δ·D): HIP. Explorable con criterio de minimización de energía post-transitoria (cola de reverb). Advertencia: minimizar energía de cola puede destruir colas musicales legítimas (pads, sustain) — el criterio debe ser espectral/regionado, no global (DT).
- Grupo 5 (verificación con ambos signos): metodología correcta. Elegir por «menor residuo contra el mix» es coherente con la regla de fase maestra (DT).

---

## 3. Auditoría algebraica — Familia MVSEP Karaoke

### 3.1 Definiciones y axiomas

| Relación | Clasificación |
|---|---|
| A = B+C (back-instrum = instrum-only + vocals-back) | Correcto bajo condiciones: las salidas son estimaciones con contaminación cruzada esperable (el propio documento lo advierte). HD la existencia de las salidas; DES su nivel real de contaminación por modelo. |
| E = C+D (vocals-full = vocals-back + vocals-lead) | Correcto bajo condiciones (polaridad, alineación, misma ejecución). |
| M = B+C+D | Correcto bajo condiciones (partición tripartita ideal). |

### 3.2 Relaciones derivadas

| Relación | Simbólico | Clasificación |
|---|---|---|
| M = A+D | Identidad derivable | Correcta. |
| A−C ≈ B | Identidad derivable | Correcta **algebraicamente**; su cumplimiento real exige que A y C provengan de la misma ejecución y estén alineados/compatibles en polaridad. DES en qué modelos se cumple bien. |
| M−(A−C) ≈ E y M−A+C ≈ E | Identidades derivables (verificadas: residuo 0) | Correctas. |
| M−C−D = B | Identidad derivable | Correcta. |

### 3.3 Reconstrucciones candidatas

- **Î = (B + (A−C))/2** y SDV = M−Î: algebraicamente coherentes. Bajo axiomas exactos, Î degenera a B (A−C = B exacto): la diversidad de la media proviene **íntegramente de las inconsistencias reales del modelo** (§5.1). La media es HIP de consenso; el documento la presenta correctamente como hipótesis a contrastar con selección individual.
- **V̂ = (E + (C+D))/2** y SDI = M−V̂: mismo análisis. Bajo axiomas exactos, V̂ degenera a E.

### 3.4 Identidades de comprobación (§6 del documento)

A−B−C ≈ 0, E−C−D ≈ 0, M−A−D ≈ 0, M−B−C−D ≈ 0, M−B−E ≈ 0: **todas correctas** (verificadas simbólicamente). Correcta la advertencia de que una desviación no invalida el modelo por sí sola: puede revelar contaminación cruzada, diferencias de procesamiento o incompatibilidad de señales.

### 3.5 Distinción entre familias (§7 del documento)

Correcta y crítica: los símbolos C y D tienen semánticas distintas en cada familia y no deben mezclarse sin identificar procedencia. La coincidencia formal E=C+D en ambas familias **no** implica correspondencia de señales.

### 3.6 Modos de extracción (add_opt2)

**HD (documentación API de MVSEP):** el modo MVSep Karaoke (lead/back vocals) expone `add_opt2`: «0 - Use as is (por defecto)», «1 - Extract vocals first», y el parámetro de modelo `add_opt1` (p. ej., «BS Roformer by MVSep Team (SDR: 10.41)», «BS Roformer 124 bands by MVSep Team (SDR: 10.77)», este último exclusivo para usuarios de pago) [web_15_3_0_9].

**RP (declaración de MVSEP sobre el enfoque de dos etapas, premium):** «Extracts the vocal first, then splits it into lead and backing. Separating a clean vocal splits far better than running the karaoke model on the whole mix» [web_15_3_0_10]. Es decir, en el modo de dos etapas **A y C provienen de una cadena de procesamiento distinta** (vocal extraída primero, luego dividida), mientras que en «Use as is» la separación lead/back se aplica directamente al mix.

**Consecuencia de auditoría (DT):** las salidas de ambos modos **no son directamente compatibles entre sí** (distinta procedencia, posiblemente distinta alineación y contaminación). El documento Karaoke ya lo anticipa; la evidencia publicada lo confirma de forma indirecta. La auditoría del modo 1 debe comparar las salidas dentro de cada modo, nunca mezclarlas. Las prácticas de la comunidad (UVR: extracción de vocal primero, luego división lead/back con un segundo modelo) confirman que el esquema de dos etapas es el estándar de facto para lead/back (RP) [web_15_3_0_12].

### 3.7 Contaminación cruzada

Afirmaciones del documento (vocals-lead puede conservar backings; vocals-back puede conservar lead; vocals-full puede no ser la suma exacta): **empíricamente plausibles y consistentes con la práctica del campo** (DT/RP). No se dispone de medias por modelo (DES). Deben medirse con los null tests de §2.4 adaptados (E−C−D, etc.) por modelo y canción.

---

## 4. Auditoría de señales

**Regla adoptada (Will): el mix original es la fase maestra.** Toda combinación debe validarse contra el mix; una suma que genera energía donde el mix no la tiene (o cancelación masiva en graves) delata desalineación o polaridad invertida.

Riesgos y salvaguardas por categoría:

| Categoría | Riesgo | Salvaguarda propuesta (DT) |
|---|---|---|
| **Alineación temporal** | Desplazamientos de muestras entre salidas (procesado por chunks con solapamiento, rellenos de borde) producen filtro peine al restar/sumar | Verificar el retardo por correlación cruzada con el mix antes de cualquier resta; rechazar rutas con desfases > 1-2 muestras |
| **Polaridad/fase** | Inversión → cancelación en graves | Test de correlación en banda de graves contra el mix; si un stem correlaciona negativo, **invertir el stem, nunca el mix**. Verificación global: Î+V̂ debe reproducir el mix dentro de tolerancia |
| **Ganancia/escala** | Escalas distintas falsean las restas | Comparar por energía relativa; no normalizar los archivos finales (restricción del encargo) |
| **Estéreo L/R** | Separadores pueden alterar la imagen; convenciones de canal distintas | Verificar cada canal por separado; documentar diferencias L/R por modelo |
| **SR y longitud** | Restas requieren coincidencia exacta de muestreo y número de muestras | Condición previa de cualquier ecuación |
| **Procedencia** | Stems de ejecuciones o modos distintos no compatibles | Prohibir mezclar stems de ejecuciones/configuraciones distintas sin verificación previa; etiquetar cada stem con modelo/versión/modo |

El protocolo de null test del documento fuente (medir rms_dbfs del residuo con umbrales −100/−80/−60) es metodológicamente correcto y se recomienda **ampliar** con: correlación de fase en graves (polaridad), latencia estimada, y verificación por canal L/R (DT).

---

## 5. Evaluación de las medias

### 5.1 Marco estadístico

Modelo de error: B_out = B+e_B; A_out = A+e_A; D_out = D+e_D. Entonces A−D = B + (e_A−e_D) y:

Î = (B + A−D)/2 = B + (e_B + e_A − e_D)/2

La media reduce varianza respecto a B solo si:

Var(e_B + e_A − e_D) < 4·Var(e_B)

Es decir, cuando e_A−e_D es pequeña o anticorrelacionada con e_B. Si los tres errores comparten sesgo del modelo (correlación positiva), la media **no reduce el error** y preserva el mismo carácter de contaminación. Si los errores son independientes, la reducción es de hasta un factor 4 en varianza (3 dB en potencia). **Dentro de una misma familia (mismo modelo, misma ejecución) la correlación de errores es alta por construcción** — el consenso intra-familiar es más un *promedio de inconsistencias* que un consenso de estimadores independientes (DT).

Corolario importante: bajo axiomas exactos, Î degenera a B y V̂ degenera a E. El consenso algebraico intra-familia **solo puede funcionar a través de los errores del modelo**, no a través de información nueva. Esto no lo invalida — la evidencia de Will de que a veces A−D y B difieren en calidad (VEI) muestra que los errores reales existen y varían — pero acota su valor esperado.

### 5.2 Cuándo conviene promediar, seleccionar o abstenerse

- **Promediar:** errores de rango comparable, descorrelacionados o anticorrelacionados, señales alineadas y en fase.
- **Seleccionar:** cuando una ruta es consistentemente superior en un tipo de canción (criterio por características de señal, §8); cuando la alineación entre rutas es dudosa.
- **Abstenerse:** cuando no hay evidencia suficiente (error de compatibilidad, desalineación detectada, desacuerdo no explicable). El documento Karaoke ya contempla la abstención; se ratifica.

### 5.3 Riesgos concretos de la media

1. **Filtro peine** si hay micro-desalineación entre rutas (HD: comportamiento físico establecido).
2. **Borrado de transitorios**: la media de versiones con distinta resolución temporal suaviza ataques (DT).
3. **Correlación de errores**: la media no elimina el sesgo compartido (§5.1).
4. **Pérdida de contenido único**: si una ruta captura contenido que la otra no tiene (p. ej., backings en C), la media lo atenúa a la mitad.

### 5.4 El residual R = M−(SDV+SDI)

Con SDV = M−Î y SDI = M−V̂: **R = Î + V̂ − M**. Bajo axiomas exactos, R ≡ 0 (verificado). En señales reales, si M = I + V + R0 (contenido no capturado: reverb, colas, bleed), entonces R = (Î−I) + (V̂−V) − R0.

**Lectura correcta:** R es un **indicador diagnóstico de coherencia** que agrega los errores de ambas estimaciones más el contenido no capturado. No distingue cuál estimación falló y no debe perseguirse a cero modificando los archivos finales (restricción del encargo: no forzar SDV+SDI = Mix). Interpretación: R pequeño → ambas rutas consistentes y partición completa; R grande → incompatibilidad de señales, error de una ruta o contenido no repartido.

**Sobre la hipótesis M = SDV + SDI + residual:** es verdadera por construcción de R (definición), no por propiedad física. La pregunta relevante es el tamaño y estructura de R por canción y modelo: eso es medible y valioso como observador (HIP → PVA).

---

## 6. Investigación independiente — métodos adicionales

Métodos con respaldo documental que la propuesta actual no incorpora y que merecen consideración:

1. **Ensamble entre arquitecturas (mask-domain fusion).** Los ensambles oficiales de MVSEP para vocales combinan Mel RoFormer + BS RoFormer + SCNet XL con SDR publicados en escalera creciente (11.06 → 11.50 → 11.61 → 11.93 dB) [web_15_3_0_9]. La diversidad entre arquitecturas —no dentro de una— es lo que ha demostrado ganancia medible (RP). Aplica a la fusión en dominio de máscara antes de la síntesis, no a stems ya renderizados.
2. **Ponderación tipo Wiener (MWF).** La combinación ponderada por SNR estimado (multichannel Wiener filtering) es el método estándar de fusión de estimaciones con varianzas conocidas en la literatura de separación (RP; literatura clásica de estimación MMSE). Requiere estimar varianzas por región — factible con los residuos de las rutas.
3. **Fusión en dominio de magnitud con fase anclada al mix.** Cuando las rutas difieren en fase, la fusión coherente exige tomar la fase del stem mejor alineado al mix (regla de fase maestra) y combinar magnitudes. Evita el filtro peine por diseño (DT).
4. **Selección por regiones.** La calidad relativa de B vs A−D observada por Will varía por canción (VEI) y es razonable que varíe por secciones (DT): la selección por regiones temporales con solapamiento suave es el punto medio entre selección global y promedio global. Riesgos: discontinuidades; mitigables con ventanas cruzadas (DT).
5. **Estimación de incertidumbre y abstención.** Usar el propio R y los null tests como indicadores de confianza por región; abstenerse cuando el desacuerdo entre rutas no pueda explicarse. Marco: el desacuerdo entre estimadores es información, no ruido (DT; consistente con la investigación de consensos previa del proyecto Alice, que reservó el mapa de acuerdo como observador).
6. **Dereverb dirigido en el lado vocal (SDI).** MVSEP publica modelos universales de de-reverberación con dataset de validación propio (MUSDB18-HQ, 6 escenarios: reverb en vocales, batería, bajo, other, combinados) [web_15_3_0_10]; además existe un modelo específico que «recupera lead vocal seca eliminando reverb, delay, vocal doubles y bleeding de backings» [web_15_3_0_10]. Para el objetivo SDI (contaminación vocal en instrumental), la vía correcta es tratar el residual vocal **antes** de la resta, no promediar instrumentales.
7. **Máscaras suaves y reconstrucción guiada por el mix.** La reconstrucción V = M−Î es, formalmente, una máscara suave binaria aplicada al espectro del mix; permite rutas guiadas donde el mix actúa de referencia (HD: marco estándar del campo).

**Métodos a descartar o relegar:** promedio de formas de onda entre familias sin verificación de compatibilidad; eliminación agresiva de reverb instrumental (viola la prioridad «no eliminar indiscriminadamente la reverberación instrumental»); métricas SDR como decisores únicos (restricción del encargo); normalización/ganancia sobre archivos finales (prohibida).

---

## 7. Comparación entre familias y rutas candidatas

### 7.1 Comparación

| Aspecto | Reverb Removal | MVSEP Karaoke |
|---|---|---|
| Aportación principal | Vía alternativa de instrumental (A−D) y vía vocal (D, D+C) | Separación lead/back; instrumental directa (B) y vía alternativa (A−C) |
| Partición ideal | B (instrumental) + (D+C) (vocal) | B (instrumental) + (C+D) (vocal) |
| Contenido ambiguo | C: reverb, posiblemente con backings (DES por modelo) | C: backings con posible residuo de lead (advertencia documentada) |
| Riesgo estructural | Errores correlacionados entre rutas del mismo modelo | Contaminación cruzada lead/back |
| Compatibilidad interna | Misma ejecución → alta coherencia esperada | Depende del modo (Use as is vs Extract vocals first): cadenas distintas (HD/RP) |

**Convergencia estructural (DT):** bajo axiomas exactos, ambas familias definen **la misma partición ideal** del mix (instrumental B + vocal D+C/E). La diferencia práctica está en qué salidas existen y qué errores cometen cada una. Por tanto, el valor de combinar familias no está en las ecuaciones (que son isomorfas) sino en la **diversidad de errores entre modelos distintos** — la misma conclusión que la evidencia de ensambles publicados (RP).

### 7.2 Rutas candidatas

**SDV (resultado vocal):** por familia, estimaciones vocales: RR: {E, D+C, A+E−M (=D, vocal seco)}; Karaoke: {E, C+D}. Bajo axiomas, E_RR ≡ D+C_RR ≡ E_K ≡ C_K+D_K: todas aproximan el mismo objeto ideal, con errores distintos.

**SDI (resultado instrumental):** estimaciones instrumentales: RR: {B, A−D, M−E}; Karaoke: {B, A−C, M−C−D}.

### 7.3 Consensos intra-familia vs inter-familia

- **Intra-familia** (B vs A−D; E vs C+D): coherencia alta por construcción, errores correlacionados; la media aporta poco; la selección por canción es más prometedora (VEI de Will + §5.1).
- **Inter-familia** (p. ej., B_RR vs B_K; E_RR vs E_K): la única fuente real de diversidad de errores. **Condición previa ineludible:** verificación de compatibilidad (alineación, polaridad, ganancia, SR, longitud, procedencia) antes de cualquier combinación — el encargo lo exige expresamente y la auditoría lo ratifica como condición de validez, no como formalidad.
- **La media entre familias nunca debe mezclar símbolos sin identificar su procedencia** (restricción del documento Karaoke §7, ratificada).

### 7.4 Contribución cruzada solicitada

- **RR → SDI:** la vía A−D es una segunda estimación instrumental útil para consenso con Karaoke. La contribución adicional de RR a la vocal seco D (limpieza de reverb vocal) sirve al objetivo de «naturalidad vocal» de SDV, no a la limpieza de SDI.
- **Karaoke → SDV:** B y A−C son estimaciones instrumentales alternativas para el consenso con A−D. La separación lead/back aporta información estructural (dónde está la voz) que ninguna familia de reverb proporciona.

---

## 8. Propuesta de arquitectura conceptual (sin imponer método universal)

Estructura en cuatro capas, **independiente para SDV y SDI**:

1. **Capa de rutas.** Cada motor define su conjunto de estimaciones del componente objetivo: motor SDV → {E, D+C, D (vía A+E−M)}; motor SDI → {B, A−D, A−C, M−C−D}. Cada ruta se etiqueta con su procedencia (familia, modelo, versión, modo add_opt2, ejecución).
2. **Capa de verificación (pre-condiciones).** Antes de combinar: coincidencia de SR/longitud, alineación (correlación cruzada), polaridad (correlación en graves contra el mix), ganancia relativa. Si falla → abstención o corrección documentada.
3. **Capa de decisión.** Selección entre: (a) ruta individual, (b) media/ponderación adaptativa (pesos por confianza regional estimada desde residuos), (c) fusión en dominio de magnitud con fase anclada al mix. Política asimétrica coherente con las prioridades del proyecto: en desacuerdo, **SDV conservadora** (conservar naturalidad; abstenerse antes que limpiar) y **SDI agresiva** (limpiar contaminación, con salvaguarda de transitorios) (HIP — propuesta, no decisión).
4. **Capa de observadores.** Residual R por región (diagnóstico, no objetivo), identidad maestra A+E vs M+D como test de modelo, registro de decisiones y valores de los tests para calibración futura.

Criterios de entrada (características de la canción) para selección: densidad, protagonismo vocal por sección, contenido de coros/backings (detectable vía Karaoke), presencia de reverb dominante. El género es contexto, nunca decisor (restricción del encargo).

---

## 9. Matriz de decisiones

| Elemento | Veredicto | Clasificación | Acción |
|---|---|---|---|
| Axiomas RR y Karaoke | Estructura coherente; semánticas distintas | Correcto bajo condiciones | Conservar; validar por modelo/configuración con null tests |
| Eq1, Eq2 (RR) | Válidas como derivación; VEI por Will | Correcto | Conservar como rutas oficiales |
| Eq3 ± | Polaridad variable entre modelos | Requiere información adicional | Documentar signo por modelo antes de usar |
| Eq4 «VOCAL» | Es C−D; voz con polaridad invertida + reverb | Conceptualmente confuso | Corregir interpretación; si se usa, invertir polaridad respecto al mix; PVA |
| **B = A+E−M−D** | **Idénticamente 0** | **Incorrecto** | **Corregir documento fuente: usar B = M−E o M−C−D** |
| D = A+E−M | Vocal seco sin depender de C | Correcto; producto valioso | Incorporar como ruta y como observador |
| Identidad maestra A+E=M+D | Derivable | Correcto | Usar como test de calidad por modelo |
| Î = (B+(A−D))/2 (RR) y (B+(A−C))/2 (Kar) | Coherentes; degeneran a B con axiomas exactos | HIP (insuficientemente demostrado) | Comparar con selección individual; medir correlación de errores antes de adoptar |
| V̂ = (E+(C+D))/2 | Idem | HIP | Idem |
| Consenso inter-familias | Única fuente real de diversidad de errores | DT + RP (evidencia de ensambles MVSEP) | Solo tras verificación de compatibilidad; nunca mezclar símbolos |
| Modos add_opt2 | Compatibilidad no garantizada entre modos | HD (opciones) + DT (consecuencia) | Auditar cada modo por separado |
| Residual R | Diagnóstico; 0 bajo axiomas | Correcto (como indicador) | Observador; nunca objetivo de reconstrucción |
| Restas M−Î, M−V̂ | Razonables con condiciones | Correcto bajo condiciones | Exigir pre-verificación de señales (§4) |
| Técnicas prohibidas | Normalización/ganancia/EQ/limitación/dither en finales; forzar SDV+SDI=Mix | Restricción del encargo | Respetar |
| Ganadores y arquitectura definitiva | No declarar | Restricción | Pendiente de validación auditiva (PVA) |

---

## 10. Referencias

Primarias (evidencia HD/RP; fechas de consulta 21-12-2026):

1. **MVSEP — documentación API completa** (`mvsep.com/ru/full_api`): opciones `add_opt1`/`add_opt2` de Karaoke (lead/back vocals) y de ensambles vocales con SDR publicados [web_15_3_0_9]. Fuente primaria de los modos de extracción.
2. **MVSEP — página de novedades** (`mvsep.ru`): nota del algoritmo premium «Lead / backing vocals (two-stage)»; modelos universales de de-reverberación con dataset de validación MUSDB18-HQ; modelo de recuperación de vocal seca [web_15_3_0_10].
3. **BS-RoFormer** — Lu, Wang, Kong, Hung. *Music Source Separation with Band-Split RoPE Transformer.* arXiv:2309.02612; ICASSP 2024 [web_15_3_0_0].
4. **Mel-Band RoFormer** — Wang, Lu, Won. arXiv:2310.01809: mejora vocales +0.43/+0.58 dB sobre BS-RoFormer (L=6/L=9, MUSDB18HQ) [web_15_3_0_5][web_15_3_0_7].
5. **RoFormer** — Su et al., arXiv:2104.09864 (base de RoPE) [web_15_3_0_4].
6. **Hybrid Demucs** — Défossez, arXiv:2211.08553 (referencia de familia alternante) [web_15_3_0_1].
7. **UVR — discusión #1250** (Anjok07/ultimatevocalremovergui): práctica de dos etapas para lead/back [web_15_3_0_12].

Documentos del proyecto (interpretación, no fuentes externas):

8. «Relaciones en Reverb Removal.md» (objeto de auditoría).
9. «Sistema de Relaciones Algebraicas — Familia MVSEP Karaoke (Lead and Back Vocals).md» (objeto de auditoría).
10. Investigación previa del proyecto Alice: «Investigación de métodos de consenso y combinación adaptativa» V1 (taxonomía M01-M14; reutilizada como base documental de §6/§8).

Verificación propia: álgebra simbólica (SymPy) de todas las ecuaciones auditadas, ejecutada en esta sesión. Los productos numéricos de stems reales quedan fuera del alcance (restricciones del encargo) — todo lo perceptual queda PVA.

---

## 11. Conclusión

La arquitectura algebraica propuesta es **sólida en su núcleo** (identidades derivables y verificables) y las rutas SDV/SDI desde el mix son legítimas con las condiciones de §4. Las correcciones necesarias son concretas: (1) eliminar la combinación errónea B = A+E−M−D y sustituirla por M−E; (2) reinterpretar la Eq4 como señal con voz invertida; (3) tratar las medias como hipótesis dependientes de la independencia de errores, con preferencia por selección/ponderación con abstención; (4) considerar la diversidad inter-familia como la vía de consenso con mayor respaldo publicado. El motor adaptativo, si se aprueba, debe organizarse como en §8: rutas etiquetadas, pre-verificación, decisión asimétrica por motor y observadores de diagnóstico — sin método universal impuesto y sin ganadores declarados.
