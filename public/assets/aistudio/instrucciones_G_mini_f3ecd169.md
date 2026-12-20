INSTRUCCIONES PARA GEMINI — INTEGRACIÓN Y SELECCIÓN DE CONSENSOS ADAPTATIVOS SDV-SDI

Proyecto: Project Alice SDV-SDI
Responsable de dirección técnica: Cris
Responsable del proyecto: Will
Destinatario del documento final: CodeRabbit
Tarea: Integración técnica independiente de las investigaciones de Alice y Gemini.
Versión solicitada: V1.0

1. OBJETIVO

Debes elaborar un informe técnico integrado que reúna las dos investigaciones independientes sobre métodos de selección, consenso, fusión y adaptación para obtener SDV y SDI de diferentes tipos de canciones.

No queremos una recopilación indiscriminada de todos los métodos encontrados.

Tu responsabilidad es seleccionar cuidadosamente aquellos que realmente merecen estudiarse y convertirse, eventualmente, en motores o módulos capaces de adaptarse a las características de distintas canciones.

El objetivo es disponer de un conjunto de estrategias que permita seleccionar el método más apropiado para cada canción y para cada objetivo de separación, sin imponer una única técnica a todos los casos.

2. DOCUMENTACIÓN QUE DEBES UTILIZAR

Investigación de Alice

Trabaja con los cuatro documentos publicados en la rama "Project-Alice":

- "INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md"
- "MATRIZ_COMPARATIVA_METODOS_CONSENSO_V1.csv"
- "PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md"
- "BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md"

Investigación de Gemini

Utiliza tus cuatro documentos publicados en el commit:

"747a41fb47d1ed1132edf32cf6ae2342fff3b7c5"

Ubicación:

"docs/investigacion_consensos_gemini/"

Documentos:

- "INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md"
- "MATRIZ_METODOS_FUSION_Y_SELECCION_GEMINI_V1.csv"
- "PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md"
- "FUENTES_Y_REFERENCIAS_GEMINI_V1.md"

Debes consultar los documentos originales y no depender únicamente de resúmenes anteriores.

3. CRITERIO DE SELECCIÓN

Selecciona únicamente los métodos que tengan una justificación técnica razonable para contribuir a la separación de diferentes tipos de canciones.

Evalúa cada método considerando:

- Utilidad real para canciones con características diferentes.
- Capacidad de seleccionar modelos o estrategias según las características de la mezcla.
- Posibilidad de combinar resultados cuando sea técnicamente seguro.
- Compatibilidad de fase, polaridad, alineación y representación.
- Conservación de información vocal e instrumental.
- Riesgo de artefactos.
- Complejidad de implementación.
- Necesidad de validación perceptual.
- Posibilidad de utilizar estrategias distintas para SDV y SDI.

No debes seleccionar un método solamente porque tenga una formulación matemática interesante.

Tampoco debes asumir que todos los métodos seleccionados tienen que ejecutarse en todas las canciones.

El resultado debe ser una caja de herramientas adaptativa, no una cadena obligatoria de algoritmos.

4. MÉTODOS QUE DEBES EVALUAR ESPECIALMENTE

Las siguientes líneas de investigación merecen una evaluación detallada. No significa que deban aprobarse automáticamente.

C01. Selección de estrategias según las características de cada canción

Integrar la selección basada en características acústicas y musicales con los conceptos DCS/DES de selección dinámica.

Evaluar cómo identificar características relevantes como densidad instrumental, reverberación vocal, coros, distribución estéreo, transitorios y cambios de arreglo.

C02. Diagnóstico de acuerdo y desacuerdo entre modelos

Estudiar los mapas de acuerdo y desacuerdo entre estimaciones.

El desacuerdo puede ayudar a detectar incertidumbre y decidir cuándo seleccionar un modelo individual, rechazar una fusión o solicitar evaluación adicional.

No utilizar votación mayoritaria como sinónimo de calidad.

C03. Auditoría del residual

Evaluar el residual:

"R = Mix - (SDV + SDI)"

Su función será exclusivamente diagnóstica.

No se debe reintegrar automáticamente ni modificar los resultados finales para minimizarlo.

C04. Fusión mediante máscaras o mapas espectrales

Estudiar bajo qué condiciones pueden combinarse máscaras compatibles.

Especificar las condiciones semánticas, espectrales, temporales, de fase y de representación necesarias.

C05. Fusión espectral o de potencia con tratamiento coherente de fase

Evaluar la fusión espectral y las formulaciones relacionadas con Wiener.

No reducir Wiener filtering a un promedio de potencias seguido de la elección arbitraria de una fase.

Especificar qué información estadística, covarianzas, ponderaciones y reconstrucción serían necesarias.

C06. Estimadores robustos

Evaluar Huber y la mediana geométrica para escenarios con tres o más candidatos comparables y suficientemente diversos.

No afirmar que son superiores sin evidencia.

C07. Arquitectura independiente y asimétrica SDV/SDI

Esta separación de objetivos debe formar parte de la arquitectura.

SDV debe priorizar la conservación de la naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación y espacialidad.

SDI debe reducir la contaminación vocal preservando el cuerpo instrumental, ataques, transitorios, colas, reverberación instrumental y estéreo.

No imponer los mismos criterios de selección o ponderación a ambas ramas.

C08. Adaptación global y posteriormente por secciones

Evaluar primero una estrategia global por canción.

La adaptación por secciones debe reservarse para una etapa posterior y justificarse cuando existan cambios musicales que hagan insuficiente la estrategia global.

Evitar inicialmente la adaptación cuadro a cuadro.

C09. Ponderación adaptativa y soft gating interpretable

Evaluar mecanismos de ponderación transparente entre candidatos.

Las decisiones deben ser comprensibles y auditables. No proponer inicialmente un sistema de aprendizaje profundo que requiera entrenamientos y conjuntos de datos que todavía no existen.

5. CORRECCIONES TÉCNICAS OBLIGATORIAS

Debes incorporar y resolver expresamente estas observaciones:

A. Coherencia de fase

La magnitud de una coherencia cruzada no basta para determinar que dos señales pueden fusionarse de forma segura.

Una relación de fase opuesta puede producir una magnitud de coherencia igual a uno y, sin embargo, cancelar las señales al promediarlas.

Debes considerar fase relativa, polaridad, retardo y estabilidad local en tiempo y frecuencia.

La coherencia alta tampoco demuestra que los modelos sean correctos ni independientes.

B. Compatibilidad semántica

No fusionar directamente estimaciones que persiguen objetivos diferentes, por ejemplo una voz seca y otra con reverberación, sin justificar previamente la compatibilidad.

C. Wiener filtering

No presentar una explicación simplificada como especificación suficiente para implementar un motor.

D. Métricas

PESQ, PEAQ y ViSQOL no deben tratarse como métricas no referenciadas ni como jueces autónomos de calidad.

Ninguna métrica aislada puede demostrar por sí sola la naturalidad vocal o la limpieza instrumental.

E. Mid/Side

No interpretar toda la información Side como reverberación. También puede contener instrumentos panoramizados y otros elementos musicales.

F. Alineación y niveles

No asumir que la correlación temporal o la igualación de niveles solucionan automáticamente la compatibilidad entre candidatos.

Cualquier operación sobre representaciones intermedias debe justificarse y documentarse.

6. REGLA FUNDAMENTAL: INTEGRIDAD DE LOS RESULTADOS FINALES

Esta condición es obligatoria y debe aparecer claramente en el informe.

Se permite procesar, analizar, ponderar o fusionar:

- Estimaciones intermedias.
- Candidatos de separación.
- Máscaras.
- Mapas de ganancia.
- Representaciones espectrales.
- Guías y diagnósticos.
- Otros resultados auxiliares técnicamente justificados.

Sin embargo, una vez generados y cerrados los archivos finales SDV y SDI, queda prohibido modificarlos.

No se permite:

- Normalización de ningún tipo.
- Modificación de ganancia.
- Compresión o limitación.
- Clipping deliberado.
- Ecualización.
- Filtrado posterior.
- Reducción de ruido posterior.
- Modificación de reverberación.
- Dither.
- Conversión con pérdida.
- Alteraciones de fase, polaridad, retardo o estéreo.

Los picos que excedan el margen de headroom deben conservarse. No se deben corregir mediante procesamiento posterior.

La secuencia correcta será:

1. Generar SDV y SDI mediante las estrategias seleccionadas.
2. Cerrar y congelar ambas salidas.
3. Calcular el residual a partir de esas versiones exactas.
4. Registrar las versiones utilizadas y los resultados del diagnóstico.
5. Mantener inalterados los archivos finales.

El residual no debe reintegrarse ni utilizarse para modificar las salidas.

La integridad de SDV y SDI tiene prioridad sobre la minimización artificial del residual.

7. MÉTODOS QUE DEBEN QUEDAR DIFERIDOS O EXCLUIDOS

Evalúa y justifica por qué no conviene incorporar inicialmente:

- DCS/DES aprendidos que requieran corpus etiquetados.
- Mixture of Experts entrenado de extremo a extremo.
- Wiener multicanal completo, por su complejidad inicial.
- Fusión directa de formas de onda como mecanismo predeterminado.
- Fusión entre bandas como estrategia principal.
- Adaptación cuadro a cuadro.
- Mínimos y máximos por bin como estrategia principal.
- Métricas automáticas como decisores únicos.
- Reinyección automática del residual.

No es necesario descartarlos definitivamente. Clasifícalos como diferidos, experimentales o excluidos del alcance inicial según corresponda.

8. ARQUITECTURA QUE DEBES PROPONER

Propón una arquitectura modular que pueda servir posteriormente como base para que CodeRabbit diseñe los motores.

Como mínimo, estudia estos módulos:

1. Integridad y compatibilidad de candidatos.
2. Caracterización de la canción.
3. Diagnóstico de acuerdo, desacuerdo y compatibilidad de fase.
4. Selector independiente SDV.
5. Selector independiente SDI.
6. Módulos opcionales de fusión.
7. Adaptación por secciones en una etapa posterior.
8. Registro de decisiones y justificaciones.
9. Auditoría del residual.

El selector debe poder rechazar una fusión y conservar intacto un candidato individual cuando no exista suficiente evidencia para combinarlo.

No impongas una arquitectura definitiva si la evidencia todavía no lo permite. Distingue las decisiones estructurales de las hipótesis pendientes.

9. CONTENIDO DEL INFORME

El documento final debe contener:

1. Objetivo y alcance.
2. Fuentes utilizadas.
3. Criterios de selección.
4. Comparación de las dos investigaciones.
5. Métodos seleccionados y justificación individual.
6. Aplicabilidad diferenciada a SDV y SDI.
7. Métodos diferidos o excluidos.
8. Arquitectura modular propuesta.
9. Salvaguardas técnicas.
10. Orden recomendado de diseño.
11. Requisitos que deberá cumplir CodeRabbit.
12. Incertidumbres que necesitarán validación posterior.
13. Bibliografía y referencias verificables.
14. Veredicto y límites de autorización.

Para cada método seleccionado indica:

- Identificador.
- Investigación de origen.
- Objetivo.
- Problema que resuelve.
- Aplicabilidad a SDV.
- Aplicabilidad a SDI.
- Entradas y representaciones necesarias.
- Condiciones de activación.
- Condiciones de rechazo.
- Riesgos.
- Dependencias.
- Prioridad.
- Estado de evidencia.

Distingue claramente entre hechos documentados, resultados publicados, deducciones técnicas e hipótesis.

No inventes umbrales, pesos, porcentajes, resultados ni ganadores.

10. PUBLICACIÓN EN GITHUB

Publica el informe terminado en la rama "main", donde está trabajando Gemini, del repositorio:

"Yasuken1986/Project-Alice-SDV-SDI"

Utiliza una carpeta nueva:

"docs/integracion_consensos_adaptativos/"

Nombre del documento:

"INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.0.md"

No sobrescribas ni modifiques los documentos originales de Alice o Gemini.

No alteres el archivo maestro de continuidad.

Al finalizar, proporciona:

- Enlace directo al documento publicado.
- SHA del commit.
- Rama utilizada.
- Lista de archivos creados o modificados.
- Resumen de las decisiones de selección.
- Incertidumbres que no pudiste resolver.

11. LÍMITES DE AUTORIZACIÓN

Esta tarea es exclusivamente documental y de diseño.

NO estás autorizado a:

- Implementar motores.
- Modificar código de producción.
- Descargar modelos.
- Ejecutar inferencias.
- Procesar canciones.
- Realizar pruebas sintéticas o reales.
- Declarar ganadores definitivos.
- Modificar SDV o SDI.
- Modificar los documentos originales de las investigaciones.

El informe será revisado por Cris antes de ser entregado a CodeRabbit.

Resultado esperado: una selección técnica razonada y suficientemente precisa para que CodeRabbit pueda diseñar los motores correspondientes, sin que tenga que reinterpretar dos investigaciones independientes ni inventar decisiones arquitectónicas.

Prioriza utilidad real, seguridad matemática, calidad perceptual y progreso funcional. No conviertas aspectos secundarios en bloqueos innecesarios.