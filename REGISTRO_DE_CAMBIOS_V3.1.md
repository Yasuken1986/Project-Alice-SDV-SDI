# REGISTRO DE CAMBIOS — Corrección documental V3.1

**Proyecto:** SDV-SDI_SGM — Proyecto Alice
**Dirección técnica:** Cris · **Propietario:** Will · **Investigadora:** Alice AI
**Ronda 1:** 19-12-2026 · **Ronda 2 (corrección final focalizada):** 20-12-2026
**Alcance:** corrección documental focalizada (sin implementación, sin pruebas, sin ejecuciones)
**Documentos definitivos de esta entrega:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` · `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` · este registro.

> **Nota de integridad:** la versión corregida de la ronda 1 quedó truncada en §6.5 y la reestructuración del CSV registrada como #13 no llegó a materializarse en el archivo entregado. En la ronda 2 se han completado las secciones §7–§14 con las correcciones de ambas rondas aplicadas, y el CSV se ha reestructurado efectivamente. Este registro describe únicamente modificaciones realmente aplicadas y verificadas.

## Ronda 1 — corrección documental (registradas y aplicadas en §0–§6.5)

| # | Sección | Problema | Corrección | Justificación |
|---|---|---|---|---|
| 1 | §3, §4.1 | BS-RoFormer figuraba como familia independiente de nivel 1 y como superfamilia dominante a la vez | Nivel 1 = superfamilia Roformer (BS/Mel/Polar/Sub); variantes metodológicas en nivel 2 | Instrucción 3.1 de ronda 1 |
| 2 | §3, §4.3 | PolarFormer tratado como familia independiente | Reclasificado como variante Roformer (nivel 2); disponibilidad desglosada en cinco estados; estado "condicionado" en lugar de "excluido" | Instrucciones 3.1 y 3.2 |
| 3 | §4.4, §10.3 | SubRoformer: mezcla de catálogo y checkpoint | Entrada de catálogo "Sub Roformer (high fullness by becruily)" (HD) separada de la disponibilidad del checkpoint concreto (DES) | Instrucción 3.2 |
| 4 | §3, §4.6 | MDX23C clasificado como "nivel 2, superfamilia MDX" | Reclasificado como nivel 1 (TFC-TDF v3) | Instrucción 3.1 |
| 5 | §4.9 | La familia funcional dry-vocal recibía nivel arquitectónico | Reclasificada como grupo funcional, fuera de la taxonomía | Instrucción 3.1 |
| 6 | §4.5 | Terminología "subbanda-causal" sin fuente | Eliminada; SCNet descrito por características documentadas (tres subbandas, compresión diferenciada, dispersión, dual-path, bloques tipo Conformer); la división en subbandas no implica causalidad temporal | Instrucción 3.3 |
| 7 | §7.3 | "Calidad final ≤ eslabón más débil" como certeza | Sustituida por explicación rigurosa de acumulación, posible atenuación y pérdida irreversible; calidad final evaluada sobre el resultado completo | Instrucción 3.4 |
| 8 | §4.5, §10.4 | Riesgo de atribuir todas las capacidades a un único checkpoint SCNet | Diferenciación familia / checkpoint / tarea | Instrucción 3.5 |
| 9 | §4.7, §8 | HT-Demucs: preservación de fase y transitorios presentada como consecuencia garantizada | Reformulada como hipótesis arquitectónica (DT/HIP); observador especificado como HT-Demucs FT | Instrucción 3.6 |
| 10 | §4.9, §9 | La partición dry/other presentada como corrección que "cambia la lectura" de §16 | Mantenida como observación documentada (DOC); su aplicación a las derivaciones pasa a hipótesis interpretativa | Instrucción 3.7 |
| 11 | §2, §5 | Mejoras de benchmark presentadas como validación del proyecto | Cautelas añadidas: mejoras en MUSDB18-HQ no demuestran superioridad perceptual en metal sinfónico | Decisiones 2.1 y 2.2 |
| 12 | §7.1, §11 | C2 presentado con tono de ganador | C2 reformulado como hipótesis inicial de dirección; P1 marcado como propuesta no aprobada | Instrucciones 2.3 y 2.4 |
| 13 | CSV (estructura) | Columna única mezclaba catálogo, checkpoint y ejecución; puntuaciones sin evidencia | **Completado en la ronda 2** (ver #21) | Instrucción 4 |
| 14 | §14 | Las dos preguntas de Alice a Cris no se localizan | Sección añadida con estado NO LOCALIZADAS y prohibición de reconstruirlas | Instrucción 5 |
| 15 | §3.1 | Convenios no cubrían los estados de disponibilidad | Añadida §3.1 con los cinco estados de disponibilidad y ejecución | Instrucciones 3.2 y 4 |

## Ronda 2 — corrección final focalizada (20-12-2026)

| # | Sección | Problema | Corrección | Justificación |
|---|---|---|---|---|
| 16 | §7.1, §11-H4, §6.2 | Las definiciones de C1 y C2 no permitían compararlas: ambas terminaban usando el Mix original como entrada del extractor | Redefinición literal según la instrucción: C1 = extracción desde SDI sin limpieza previa; C2 = extracción directa desde el Mix original, independientemente de SDV/SDI; C3 = extracción desde SDI con limpieza vocal o reverberante intermedia. Definiciones idénticas en todas las referencias (verificadas por búsqueda) | Instrucción 2 |
| 17 | §7.1, §7.2 | C2 presentado como "recomendada por defecto" | C2 reformulado como hipótesis inicial de dirección; "esto no significa que C2 sea ganadora: ninguna ventaja está medida" | Instrucción 2 |
| 18 | §11-H4 | H4 comparaba C2 vs. C3, no C1 vs. C2 | H4 reescrito: compara realmente C1 frente a C2, con C3 como alternativa adicional si resulta justificado; dimensiones de evaluación: calidad de stems, contaminación vocal, cuerpo instrumental, transitorios, espacialidad, artefactos; ninguna ventaja presentada como demostrada | Instrucción 2 |
| 19 | §5.3, §6.5 | Riesgo de atribuir a la partición dry/other la solución de la contaminación residual del SDI | Distinción explícita: preservación y tratamiento de reverb en el lado SDV ≠ reducción de contaminación vocal y reverb vocal residual en el SDI; la reducción selectiva post-SDI queda como posibilidad de riesgo elevado, pendiente de comprobación; no se afirma que trabajar sobre el SDV resuelva el problema del SDI | Instrucción 4.4 |
| 20 | §6.2, §7.3 | Implicación de que cada pasada incrementa inevitablemente los artefactos | Reformulado: una etapa adicional puede introducir degradación, aunque también puede reducir determinados residuos; el efecto neto se evalúa sobre el resultado completo | Instrucción 4.5 |
| 21 | CSV | Reestructuración pendiente de la ronda 1 | Columnas separadas: Presencia en catálogo MVSEP · Checkpoint identificable (nombre o DESCONOCIDO) · Acceso efectivo (cuenta/servicio) · Cuota o restricciones de ejecución · Estado de ejecución · Evidencia de ejecución · Licencia y restricciones de uso. Sin licencias ni ensambles en columnas de cuota. EJECUTADO solo para los checkpoints de las bases con evidencia identificable (stems del proyecto); NO EJECUTADO en todas las familias complementarias; DESCONOCIDO cuando el dato no está determinado. Cada fila describe el estado de su propio modelo o checkpoint | Instrucción 3 |
| 22 | §10.1 | Expresión "sin riesgo instrumental" en Mel-Band | Eliminada; reformulada como "posibles costes instrumentales todavía pendientes de evaluación — la mejora publicada en vocal no demuestra ausencia de degradación instrumental" | Instrucción 4.1 |
| 23 | §10.4 | "Único candidato con valor triple verificado" en SCNet | Sustituida por: "candidato con potencial multifunción para SDV, SDI y extracción instrumental, mediante checkpoints específicos para cada tarea. Su utilidad efectiva en el material del proyecto está pendiente de evaluación" | Instrucción 4.2 |
| 24 | §5.4 | Afirmación de necesidad (combinar dry/other con checkpoints de coros) | Sustituida por propuesta experimental: puede resultar útil; sin evidencia de que sea imprescindible ni superior a otras estrategias; su valor se establece por comparación sobre material del proyecto | Instrucción 4.3 |
| 25 | §3.1, §0, §10.5 | Sincronización informe–matriz | Añadidos los estados de ejecución (EJECUTADO / NO EJECUTADO / DESCONOCIDO) a los convenios (§0) y a la tabla de disponibilidad por candidato (§10.5), idénticos a la matriz | Instrucción 7 |
| 26 | §13 (nuevo) | Trazabilidad insuficiente de las afirmaciones principales | Añadida sección de fuentes con enlace al paper, repositorio oficial, identificador de checkpoint y fuente de disponibilidad MVSEP/licencia para cada afirmación principal; nota expresa de que la existencia del ensamble oficial no demuestra superioridad sobre sus componentes; sin enlaces ni metadatos inventados | Instrucción 5 |
| 27 | Integridad del informe | La versión corregida de la ronda 1 estaba truncada en §6.5 (faltaban §7–§13) | Secciones §7–§14 reconstruidas con las correcciones de ambas rondas aplicadas; verificación automatizada de ausencia de frases prohibidas | Criterio de aceptación: coherencia y ausencia de contradicciones |

## Verificación de sincronización (aplicada antes de la entrega)

- C1, C2 y C3 con definición idéntica en §7.1, §11 y referencias cruzadas: verificado por búsqueda.
- Estados de ejecución coincidentes entre informe (§8, §10.5) y matriz: verificado.
- Frases retiradas comprobadas por búsqueda: "sin riesgo instrumental", "único candidato con valor triple", "eslabón más débil", "recomendada por defecto", definición antigua de C1, referencia §7.5.
- Decisiones de dirección intactas: bases SDV/SDI, Mel-Band como observador vocal prioritario, HT-Demucs FT como observador instrumental, SCNet multifunción, C2 como hipótesis inicial, PolarFormer condicionado, SubRoformer reserva (batería), MDX23C reevaluable, DeFormer horizonte, P1 propuesta no aprobada.

## Puntos que no han podido verificarse (permanecen DESCONOCIDO)

- Cuota efectiva de PolarFormer en MVSEP (la ausencia de contador no demuestra disponibilidad ilimitada).
- Detalles de la variante "Sub Roformer (high fullness by becruily)" en MVSEP (datos, protocolo, checkpoint).
- Licencias de los checkpoints de comunidad alojados en MVSEP (Mel-Band, SCNet, MDX23C, dry/other).
- Integración de DeFormer en MVSEP (no está a la fecha de consulta).
- Ventaja del ensamble oficial de MVSEP sobre sus componentes individuales en el material del proyecto (no verificable documentalmente).
- Cualquier métrica perceptual (naturalidad, respiraciones, colas): pendiente de validación auditiva.

**Estado de cierre:** los tres documentos corregidos y sincronizados. Entrega documental para auditoría de dirección técnica. No se declara aprobada la arquitectura P1 ni se autoriza implementación. La publicación corresponde a Will.

— Fin del registro —
