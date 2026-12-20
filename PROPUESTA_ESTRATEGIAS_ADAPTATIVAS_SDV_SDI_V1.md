# PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md

**Proyecto:** Project-Alice-SDV-SDI — Propuesta de estrategias adaptativas
**Dirección técnica:** Cris (ChatGPT) · **Propietario y autoridad final:** Will
**Investigadora:** Alice AI · **Fecha:** 20 de diciembre de 2026
**Estado:** investigación documental y técnica preparatoria. Sin implementación, sin pruebas de audio, sin arquitectura definitiva, sin ganadores declarados.

## 0. Convenciones de evidencia

| Etiqueta | Significado |
|---|---|
| **HD** | Hecho documentado (verificado en fuente primaria) |
| **RP** | Resultado publicado (métricas o afirmaciones de desarrolladores o benchmarks de terceros) |
| **DT** | Deducción técnica (inferencia de hechos documentados) |
| **HIP** | Hipótesis (propuesta razonada, sin evidencia cuantitativa propia) |
| **DES** | Desconocido (no verificable con fuentes disponibles) |
| **PVA** | Pendiente de validación auditiva |

## 1. Propósito de este documento

Este documento traduce la investigación de métodos de consenso (INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md) en una **propuesta de estrategias seleccionables por canción** para los objetivos SDV y SDI. No selecciona una arquitectura definitiva: describe un conjunto reducido de estrategias candidatas, la función de cada una, las hipótesis que deberían comprobarse y el prototipo mínimo que tendría sentido estudiar en una etapa posterior.

La decisión de aceptación corresponde a Cris, bajo la autoridad final de Will.

## 2. Principios rectores

1. **Política asimétrica por objetivo (DT/HIP).** SDV y SDI tienen prioridades opuestas ante el desacuerdo entre modelos:
   - **SDV:** ante desacuerdo, *conservar*. Una fusión agresiva que destruye respiraciones, reverb o matices es un fracaso aunque reduzca energía vocal residual. La estrategia SDV debe ser conservadora.
   - **SDI:** ante desacuerdo, *limpiar*, con salvaguarda de transitorios. La contaminación vocal en el instrumental es el defecto principal; la pérdida instrumental leve y recuperable es preferible a la contaminación, siempre que no se destruyan transitorios ni cuerpo.
   Esta asimetría es una hipótesis de dirección, no un resultado medido. Debe declararse como tal y comprobarse auditivamente.
2. **La fusión es la excepción, no la regla (DT).** Promediar señales de modelos distintos arriesga cancelación de fase y suavizado. La combinación completa de señales solo se propone como fusión de *potencias/magnitudes* con fase anclada a un ancla elegida, y solo cuando el mapa de acuerdo lo justifique. En todo lo demás, la combinación es *selección* o *decisión*, no mezcla de formas de onda.
3. **Los observadores no producen stems (DT).** El mapa de acuerdo (M08) y la auditoría de residual (M09) son instrumentos de diagnóstico. Su salida alimenta decisiones; no se publica como resultado acústico.
4. **Toda decisión queda registrada (DT).** Cada canción genera un registro: características estimadas, estrategia elegida, indicadores que la justificaron, mapa de acuerdo resumido y estado del residual. Sin registro no hay iteración ni auditoría.
5. **La evaluación auditiva es el árbitro final (HD —prioridad del encargo—).** Ningún indicador automático sustituye la escucha. Los indicadores solo orientan la selección inicial y reducen el número de candidatos a comparar.

## 3. Estrategias candidatas por objetivo

### 3.1 Estrategias para SDV (voz)

**SDV-S1 — Línea base directa.** Reverb Removal sin combinación. Función: referencia obligatoria contra la que se compara todo lo demás. Requisito: ninguno más allá del stem disponible. Es la estrategia por defecto cuando los observadores no detectan condiciones que justifiquen otra cosa. (HD)

**SDV-S2 — Selección previa entre bases según régimen de reverb.** Cuando el análisis previo indica voz principal muy reverberante, contrastar el resultado de la base con un observador Mel-Band y seleccionar por canción (no por segmento) el resultado con mejor preservación de colas y matices. La justificación documental es la diferencia publicada de perfil por fuente dentro de la superfamilia RoFormer (melodía-vocal frente a otras fuentes); la hipótesis de que esa diferencia se traduce en ventaja perceptual en voz muy reverberante es PVA. (DT/HIP)

**SDV-S3 — Fusión de potencia con fase anclada, condicionada al acuerdo.** Solo en canciones donde el mapa de acuerdo muestre desacuerdo *localizado* (una región o banda concreta, no global), fusionar en dominio de potencia con fase del ancla (la base Reverb Removal), restringido a las regiones en desacuerdo. Fuera de esas regiones, el resultado es exactamente la base. Riesgo principal: discontinuidades en los bordes de las regiones fusionadas; mitigación conceptual: ventanas con transición (crossfade de magnitudes), no de fase. (HIP)

**SDV-S4 — Fusión global de magnitudes con fase anclada.** Variante de S3 para desacuerdo global extenso: fusionar magnitudes de base y observador en toda la canción con fase del ancla. Se propone solo como contraste de S3 en una fase posterior; la evidencia de que la fusión global supera a la base es DES y se sospecha que no existe en general (RP indirecto: los ensambles publicados usan varias bases con votación, no fusión de magnitudes heterogéneas). (HIP/PVA)

**SDV-S5 — Recuperación asistida de respiraciones (exploratoria).** La auditoría de residual (M09) puede identificar contenido "vocal fino" (respiraciones, transitorios de labios) que la base haya clasificado como no-voz. Hipótesis: un residual rico en este contenido puede indicar que la base fue demasiado agresiva, y orientar hacia una base o configuración menos agresiva (p. ej., un checkpoint con umbral de preservación más conservador), en lugar de reinyectar audio. La reinyección literal desde el residual NO se propone en esta etapa: es una operación de riesgo alto sin evidencia publicada (DES). (HIP)

Descartados para SDV: fusión por mediana/min como primaria (destruye colas de reverb — el elemento de mayor valor en SDV); fusión por bandas entre modelos heterogéneos (riesgo de descoherencia espectral, sin evidencia a favor); enrutamiento entrenado sin datos etiquetados del proyecto (M03/M13, diferido).

### 3.2 Estrategias para SDI (instrumental)

**SDI-S1 — Línea base directa.** Karaoke sin combinación. Referencia obligatoria. (HD)

**SDI-S2 — Selección previa según densidad instrumental y tipo de voz.** Análisis previo del régimen: voz protagonista con instrumentación densa favorece la base; voz ambiental o instrumental predominante con voz de fondo favorece contrastar con un observador del eje instrumental (HT-Demucs, RP: mejor rendimiento publicado del eje instrumental en el benchmark consultado) y seleccionar por canción. (HIP)

**SDI-S3 — Limpieza local condicionada por desacuerdo.** Cuando el mapa de acuerdo detecte regiones de desacuerdo vocal (la base dice "voz", el observador dice "no voz"), aplicar reducción vocal *solo en esas regiones*, usando como referencia la estimación vocal del modelo más agresivo en dichas regiones. El resto de la canción permanece idéntico a la base. Mitigación de discontinuidades: transiciones suaves en los bordes. (HIP)

**SDI-S4 — Fusión de potencias con fase anclada al instrumental más limpio.** En desacuerdo global, fusionar magnitudes con fase anclada a la estimación con mejor preservación de transitorios (candidato: HT-Demucs, DT: dominio temporal nativo; PVA). La hipótesis clave es que el ancla de fase debe ser el modelo con mejor resolución temporal, no el más limpio espectralmente. (HIP/PVA)

**SDI-S5 — Tratamiento de coros y backings residuales.** Diferenciación explícita de la contaminación residual: voz principal residual frente a coros/backings. Para coros, el análisis documental indica la existencia de checkpoints especializados de backings en la superfamilia RoFormer; su uso como *segunda pasada selectiva* sobre las regiones donde el mapa de acuerdo detecte coros es hipótesis (HIP). Riesgo: acumulación de pérdidas por pasadas sucesivas; el efecto neto no está caracterizado (DES; ver §4).

**SDI-S6 — Reducción selectiva de reverb vocal.** Solo cuando la reverb vocal detectada constituya contaminación clara (voz seca rodeada de su cola sobre instrumental), contrastar con un tratamiento de reverb diferenciado de la base. Condición explícita: la reverb *instrumental* no se toca (prioridad del encargo). (HIP/PVA)

Descartados para SDI: fusión por mediana/min como primaria (destruye transitorios); votación mayoritaria entre modelos correlacionados sin verificación de independencia (puede imponer errores compartidos); métricas sin referencia como decisor automático.

### 3.3 Estrategias para extracción instrumental (posterior a SDI)

Se mantienen las conclusiones de la investigación de familias complementarias, integradas aquí por completitud y sin cambios de estado: C2 (extracción directa desde el Mix) como hipótesis de partida, C1 como alternativa de comparación, C3 (SDI con limpieza intermedia) en reserva con cascada limitada a profundidad 1. Candidatos por instrumento sin modificar. (RP/DT, según V3.1)

## 4. Reglas de decisión iniciales (interpretables)

Las siguientes reglas son hipótesis interpretables (HIP), redactadas para ser auditadas y corregidas por Cris, no un sistema final. Cada regla usa indicadores conceptuales sin definir aún su implementación (eso correspondería a una etapa con implementación autorizada).

**R1 — Régimen de reverb vocal alto** → SDV: contrastar S2; SDI: activar S6 con prioridad baja.
**R2 — Coros/backings detectados en el residual** → SDV: alerta de que los coros deliberados no deben eliminarse (comprobar que no se haya perdido contenido coral en la base); SDI: activar S5 selectivamente.
**R3 — Desacuerdo global extenso entre base y observador** → no fusionar por defecto: registrar, contrastar audición y solo después decidir entre S4 (SDV/SDI). El desacuerdo global masivo suele indicar modelos con sesgos distintos, no un mapa de verdad (DT).
**R4 — Desacuerdo localizado en región o banda** → activar S3 (SDV) o S3 (SDI) solo en esas regiones.
**R5 — Indicadores de transitorios degradados en la base (SDI)** → contrastar con observador de dominio temporal; evaluar S4 con ancla temporal.
**R6 — Residual con estructura tonal coherente (musicalidad residual)** → indicador de subextracción en SDI (quedó voz en el instrumental) o sobreextracción en SDV (se perdió voz); en ambos casos, revisar la estrategia, no asumir contenido recuperable.
**R7 — Canción con grandes cambios de densidad** → considerar partición por secciones (M10) con revisión de continuidad en los bordes; el límite por defecto es la selección por canción completa (risgo de discontinuidades preferido a fragmentación automática sin evidencia).

Regla meta: **cuando dos reglas se contradicen, prevalece la política asimétrica** (conservar en SDV, limpiar en SDI) y el caso se registra como ambiguo para revisión auditiva. No se promedian decisiones contradictorias.

## 5. Hipótesis a comprobar en la siguiente etapa

- **H-A (asimetría):** la política conservadora para SDV y agresiva para SDI produce mejores resultados perceptuales que una política uniforme. PVA.
- **H-B (observadores):** el mapa de acuerdo entre bases y observadores correlaciona con los defectos auditivos reales (falsas alarmas incluidas en la medición). PVA.
- **H-C (fusión de potencias con fase anclada):** la fusión condicionada al acuerdo supera a la selección simple en las regiones de desacuerdo, sin introducir artefactos. PVA. Riesgo: que la correlación de errores la haga inútil (hipótesis alternativa a medir).
- **H-D (selección por canción):** la estrategia óptima varía realmente entre canciones (valida la hipótesis central del encargo). Diseño conceptual: las mismas 2-3 estrategias sobre un conjunto de canciones representativas, comparación ciega por escucha. PVA.
- **H-E (correlación de errores):** el acuerdo entre modelos y la corrección de la separación son distinguibles: se medirá la tasa de falsos acuerdos y falsos desacuerdos frente a la escucha. PVA.

## 6. Prototipo mínimo propuesto (estudio, no implementación)

**Alcance:** dos objetivos (SDV, SDI) × dos estrategias (línea base S1 y una estrategia condicionada S3/S2) + dos observadores (mapa de acuerdo y auditoría de residual) + reglas R1-R7 + registro de decisiones.

**Comparación:** contra la línea base S1 en las mismas canciones, escucha ciega, sin métricas sin referencia como decisor.

**Criterios de éxito:** (1) la estrategia condicionada no degrada perceptualmente los casos donde la base era suficiente (regla de oro: no dañar); (2) mejora perceptual detectable en al menos los casos extremos del régimen (voz muy reverberante en SDV; contaminación vocal clara en SDI); (3) el registro permite explicar *por qué* se eligió cada estrategia (auditoría completa por canción).

**Qué queda fuera del prototipo:** fusión por bandas entre modelos heterogéneos, enrutamiento entrenado, reinyección desde residual, votación de más de tres modelos, cualquier aprendizaje con datos etiquetados. Justificación: mayor complejidad operativa sin evidencia de beneficio que justifique su inclusión antes de validar el núcleo.

## 7. Conclusión

La propuesta completa para la decisión de dirección es: **un núcleo de dos bases + dos observadores + un conjunto pequeño de estrategias condicionadas por reglas interpretables, con política asimétrica SDV/SDI y registro de decisiones**. Nada de esto está aprobado: las hipótesis H-A a H-E y las reglas R1-R7 están abiertas a la auditoría de Cris y al contraste con la investigación independiente de Gemini/Antigravity.

FIN DEL DOCUMENTO.
