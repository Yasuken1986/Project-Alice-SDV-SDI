AUDITORÍA TÉCNICA INDEPENDIENTE Y OPTIMIZACIÓN DOCUMENTAL

Proyecto Alice SDV-SDI — Revisión previa a la construcción del motor

Destinatario: Gemini AI / Antigravity
Dirección técnica: Cris
Propietario y autoridad final: Will
Fase: Auditoría y optimización documental previa a la construcción del motor.

---

1. OBJETIVO PRINCIPAL

Realizar una auditoría técnica independiente, profunda y crítica de la investigación de familias complementarias SDV-SDI V3.1.

La finalidad no es comprobar únicamente que los errores anteriores fueron corregidos. Necesitamos determinar si el conocimiento reunido, las decisiones técnicas y las propuestas experimentales están suficientemente desarrollados para servir como fundamento de un futuro motor de separación y extracción de stems.

Debes buscar:

- Errores técnicos que puedan perjudicar los resultados acústicos.
- Supuestos no demostrados que puedan convertirse en decisiones equivocadas.
- Omisiones importantes en la selección y combinación de modelos.
- Riesgos de degradación acumulativa en cadenas de separación.
- Inconsistencias entre los objetivos sonoros, las familias seleccionadas y el diseño experimental.
- Oportunidades reales de mejorar la arquitectura antes de implementarla.
- Información técnica adicional que resulte necesaria para tomar decisiones fundamentadas.

No debes dar por buena una decisión simplemente porque aparezca en el documento.

2. DOCUMENTACIÓN QUE DEBES AUDITAR

Repositorio:

"Yasuken1986/Project-Alice-SDV-SDI"

Rama de trabajo:

"main"

Documentos principales:

1. "docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md"
2. "docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md"
3. "docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv"
4. "docs/REGISTRO_DE_CAMBIOS_V3.1.md"

Utiliza las versiones actuales de los archivos. No tomes como referencia exclusiva versiones anteriores ni resúmenes de conversaciones.

Comprueba también que los documentos no se contradigan entre sí.

3. AUDITORÍA DEL OBJETIVO SONORO

Este apartado tiene máxima prioridad.

A. SDV — Separación vocal

El objetivo es conservar la voz humana con la máxima naturalidad posible.

Debes evaluar si las familias y estrategias investigadas permiten preservar:

- Timbre y carácter vocal original.
- Respiraciones, articulaciones y consonantes.
- Matices dinámicos y cambios expresivos.
- Coros y voces secundarias.
- Reverberación original y sus colas.
- Ambiente, profundidad y espacialidad estéreo.
- Información independiente de los canales izquierdo y derecho.

Identifica qué procesos podrían destruir o alterar estos elementos, incluso cuando las métricas de separación parezcan favorables.

No debemos conseguir una voz artificialmente limpia a costa de perder su identidad sonora.

B. SDI — Separación instrumental

El objetivo es obtener una instrumental con la mínima contaminación vocal posible, conservando:

- Cuerpo y timbre instrumental.
- Ataques y transitorios.
- Colas y reverberaciones instrumentales.
- Espacialidad y separación estéreo.
- Información musical de bajo, batería, guitarras, teclados y otros instrumentos.

Analiza especialmente si las estrategias propuestas pueden eliminar por error componentes instrumentales que comparten características espectrales con la voz.

La limpieza vocal no debe convertirse en una destrucción indiscriminada de la instrumental.

C. Futuros stems instrumentales

Analiza las tres estrategias:

- C1: separar SDV/SDI y extraer instrumentos desde SDI sin limpieza adicional.
- C2: extraer instrumentos directamente desde el Mix original.
- C3: limpiar SDI y extraer desde SDI procesado.

Determina si estas tres alternativas cubren adecuadamente las posibilidades relevantes.

Investiga los riesgos de las separaciones en cascada y de la acumulación de artefactos.

No declares una estrategia ganadora sin pruebas. Si consideras que falta una alternativa importante, justifícala y propón cómo incorporarla a la evaluación.

4. AUDITORÍA DE LAS FAMILIAS Y MODELOS

Revisa críticamente las familias investigadas y su función propuesta:

- BS-RoFormer.
- Mel-Band RoFormer.
- SCNet.
- HT-Demucs FT.
- MDX23C.
- PolarFormer.
- SubRoformer.
- DeFormer.
- Modelos dry/other y dereverb.
- Checkpoints específicos de coros, backings y SATB.
- Bases MVSEP Reverb Removal y Karaoke.

Para cada candidato relevante, responde:

1. ¿Su función asignada tiene fundamento técnico?
2. ¿Existe un riesgo de solapamiento innecesario con otro modelo?
3. ¿Se está utilizando una familia adecuada para la tarea o se está confundiendo arquitectura con checkpoint?
4. ¿Hay checkpoints más apropiados que no se hayan considerado?
5. ¿Qué limitaciones pueden afectar al material musical del proyecto?
6. ¿Su incorporación aporta una ventaja potencial suficientemente clara para justificar su complejidad?

Busca también familias o enfoques adicionales únicamente si representan una mejora potencial relevante y verificable.

No amplíes la lista por cantidad. Queremos una arquitectura eficaz, no una colección innecesaria de modelos.

5. AUDITORÍA DE LA ESTRATEGIA DE COMBINACIÓN

Este apartado debe estudiar cómo podrían colaborar los modelos.

Evalúa:

- Modelos base frente a modelos observadores.
- Sustitución frente a fusión de resultados.
- Selección por segmentos.
- Fusión por canal estéreo.
- Uso de residuos y reinyección controlada.
- Procesamiento de coros y voces secundarias.
- Tratamiento de reverberación vocal.
- Tratamiento independiente de reverberación instrumental.
- Posibles conflictos de fase, alineación y contenido entre modelos.

Determina si el papel de cada modelo está suficientemente definido.

No supongas que dos modelos con resultados individuales buenos producirán una combinación superior.

Si propones una estrategia de fusión, explica sus condiciones, limitaciones y riesgos.

6. AUDITORÍA DEL RESIDUAL Y LA RECONSTRUCCIÓN

Revisa el planteamiento:

"Mix = SDV + SDI + R"

Donde:

"R = Mix - (SDV + SDI)"

Evalúa si el tratamiento del residual es adecuado.

Debes considerar que el residual puede contener:

- Voz original.
- Reverberación.
- Información instrumental.
- Transitorios.
- Componentes estéreo.
- Artefactos de separación.

Determina si el proyecto necesita una clasificación o evaluación más detallada del residual antes de decidir su posible utilización.

La reconstrucción matemática exacta no debe imponerse si perjudica la calidad perceptual.

7. AUDITORÍA DE LAS HIPÓTESIS EXPERIMENTALES

Revisa H1, H2, H3 y H4, así como la propuesta P1.

Determina:

- Si las hipótesis están formuladas de manera comprobable.
- Si las comparaciones son justas.
- Si las métricas propuestas reflejan realmente los objetivos sonoros.
- Si faltan criterios de evaluación perceptual.
- Si las pruebas permiten distinguir una mejora real de una simple diferencia entre modelos.
- Si existe algún riesgo de sesgo en la selección de segmentos o referencias.

Propón las modificaciones necesarias para que las pruebas futuras produzcan conclusiones útiles.

Importante: P1 continúa sin aprobar. No debes interpretarla como autorización para implementar ni ejecutar modelos.

8. AUDITORÍA DE VIABILIDAD Y COMPLEJIDAD

Evalúa la viabilidad de las propuestas teniendo en cuenta las condiciones reales del proyecto:

- Entorno Android y Termux.
- Dispositivo móvil con recursos limitados.
- Procesamiento estéreo.
- Frecuencia de trabajo de 44,1 kHz.
- Posibilidad de ejecutar procesos por etapas.
- Coste computacional y memoria.
- Dependencias y compatibilidad de los modelos.
- Disponibilidad real de checkpoints y servicios.
- Restricciones de acceso y licencias.

No reabras cuestiones de compatibilidad, alineación, formatos o carga que ya están resueltas en el archivo maestro, salvo que encuentres un problema concreto, reproducible y relevante.

No confundas la disponibilidad de un modelo en un catálogo con su ejecución comprobada.

9. PROPUESTAS DE MEJORA

Esta es una parte esencial del encargo.

No te limites a señalar problemas. Presenta propuestas concretas para mejorar el proyecto.

Clasifica cada propuesta en:

A. Corrección necesaria antes de construir el motor.
Problemas que podrían comprometer la arquitectura, la validez de las pruebas o los resultados.

B. Mejora recomendable.
Cambios que podrían elevar la calidad o simplificar el diseño, pero que no bloquean el avance.

C. Investigación futura.
Ideas interesantes que no justifican retrasar la construcción inicial.

Para cada propuesta indica:

- Problema que resuelve.
- Fundamento técnico.
- Beneficio esperado.
- Coste o complejidad adicional.
- Riesgo de introducir nuevos artefactos.
- Documento o sección que habría que modificar.

Prioriza mejoras que aumenten la naturalidad vocal, la calidad instrumental y la utilidad de los futuros stems.

10. REGLAS DE EVIDENCIA

Toda afirmación técnica importante debe estar respaldada por fuentes identificables.

Prioriza:

1. Papers originales.
2. Repositorios oficiales.
3. Fichas oficiales de checkpoints.
4. Documentación técnica de MVSEP.
5. Benchmarks identificables y reproducibles.
6. Otras fuentes técnicas, indicando su carácter secundario.

Diferencia expresamente:

- HECHO DOCUMENTADO.
- RESULTADO PUBLICADO.
- DEDUCCIÓN TÉCNICA.
- HIPÓTESIS.
- DESCONOCIDO / NO VERIFICADO.

No inventes resultados, enlaces, checkpoints ni capacidades.

No declares superioridad acústica sin pruebas adecuadas.

Cuando no puedas verificar algo, indícalo.

11. RESTRICCIONES Y DECISIONES QUE DEBES RESPETAR

- MVSEP Reverb Removal continúa siendo la base de trabajo para SDV.
- MVSEP Karaoke continúa siendo la base de trabajo para SDI.
- Mel-Band RoFormer continúa como observador vocal prioritario.
- HT-Demucs FT continúa como observador instrumental prioritario.
- SCNet continúa como candidato multifunción con checkpoints específicos.
- C2 continúa como hipótesis inicial, no como ganador.
- PolarFormer permanece condicionado a checkpoint identificable y ejecutable.
- SubRoformer permanece como reserva.
- MDX23C puede reevaluarse para guitarras.
- DeFormer continúa como horizonte, no como herramienta operativa inmediata.
- P1 continúa sin aprobación.

Estas decisiones pueden cuestionarse únicamente si encuentras evidencia técnica sólida de que alguna podría perjudicar los objetivos del proyecto. En ese caso, presenta el problema y la alternativa; no cambies la decisión unilateralmente.

Librosa está absolutamente excluido del proyecto. No debe aparecer como dependencia ni como recomendación.

No debes:

- Implementar el motor.
- Escribir scripts de producción.
- Descargar o ejecutar modelos.
- Realizar pruebas de audio.
- Declarar ganadores experimentales.
- Autorizar la fase de construcción.

12. ENTREGABLES

Quiero recibir los siguientes documentos:

1. AUDITORIA_TECNICA_INDEPENDIENTE_SDV_SDI_V1.md

Informe principal con:

- Veredicto general.
- Hallazgos críticos.
- Hallazgos importantes.
- Hallazgos menores.
- Evaluación de los objetivos sonoros.
- Evaluación de las familias y checkpoints.
- Evaluación de la estrategia de combinación.
- Evaluación del residual.
- Evaluación de las hipótesis y P1.
- Viabilidad técnica.
- Fuentes y referencias.
- Conclusiones.

2. MATRIZ_RIESGOS_Y_MEJORAS_SDV_SDI_V1.csv

Una matriz con, como mínimo:

- ID.
- Área.
- Problema o mejora.
- Evidencia.
- Impacto potencial.
- Probabilidad o incertidumbre.
- Prioridad.
- Acción recomendada.
- Documento afectado.
- Estado.

3. PROPUESTA_OPTIMIZACION_DOCUMENTAL_SDV_SDI_V1.md

Un documento con las modificaciones concretas que recomiendas realizar antes de cerrar la fase documental.

Diferencia claramente correcciones necesarias de mejoras opcionales.

4. RESUMEN_EJECUTIVO.md

Un resumen breve para la dirección técnica, con las decisiones que requieren atención y tu recomendación final.

13. PUBLICACIÓN Y CONTROL DE CAMBIOS

Puedes trabajar con Antigravity/Gemini y publicar los documentos de auditoría y las correcciones documentales que estén justificadas en GitHub.

Will realizará la sincronización manual correspondiente.

Reglas:

- No sobrescribir ni eliminar documentos originales sin conservar su trazabilidad.
- No modificar silenciosamente decisiones técnicas.
- Si propones modificar los documentos V3.1, entrega primero la justificación y el detalle de cada cambio.
- Mantén los documentos originales y sus versiones identificables.
- Publica los nuevos entregables en una ubicación documental diferenciada, por ejemplo "docs/auditoria/".
- Incluye el commit o enlace de GitHub correspondiente a cada entrega.
- Registra los cambios realizados y los pendientes.

14. CRITERIO DE FINALIZACIÓN

No debes intentar demostrar que la investigación actual es perfecta.

Debes determinar honestamente si constituye una base suficientemente sólida para construir el motor o si existen defectos que podrían comprometer los resultados buscados.

El informe debe terminar con uno de estos tres veredictos:

1. APTO PARA CIERRE DOCUMENTAL: no existen defectos críticos pendientes; las mejoras restantes pueden abordarse durante la experimentación.
2. APTO CON CORRECCIONES DOCUMENTALES: existen cambios necesarios, pero están claramente delimitados y no requieren repetir la investigación.
3. NO APTO PARA CIERRE DOCUMENTAL: existen problemas fundamentales que deben resolverse antes de construir el motor.

No autorices la construcción del motor. La decisión final corresponde a Cris y Will.

Al terminar, detente y espera la auditoría independiente de Cris.

Fin de la instrucción.