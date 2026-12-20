INSTRUCCIONES DE CORRECCIÓN FINAL — INFORME DE INTEGRACIÓN DE CONSENSOS ADAPTATIVOS SDV-SDI V1.1

Proyecto: Project Alice SDV-SDI
Responsable de dirección técnica: Cris
Responsable del proyecto: Will
Revisor independiente posterior: Cris
Documento de origen: "INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.0.md"
Commit de origen: "2398920f702ed2cbc75ffe6412955ed6ace36930"
Rama de trabajo: "main"
Versión solicitada: V1.1
Tipo de tarea: Corrección técnica y documental puntual, con auditoría de coherencia final.

---

1. OBJETIVO Y ALCANCE

Debes corregir el informe V1.0 atendiendo todas las observaciones técnicas indicadas en este documento.

La V1.0 tiene una estructura general satisfactoria y no debe reemplazarse por una investigación nueva.

Tu tarea consiste en:

- Corregir las imprecisiones matemáticas identificadas.
- Precisar las condiciones de compatibilidad y rechazo de fusiones.
- Separar conceptos que actualmente aparecen agrupados de manera ambigua.
- Aclarar las reglas de ponderación adaptativa.
- Reforzar la protección de los candidatos base y de los archivos finales.
- Eliminar ambigüedades sobre prioridades y autorizaciones.
- Comprobar la coherencia entre arquitectura, módulos, fases, requisitos y veredicto.

No debes ampliar el alcance con nuevos métodos, nuevas investigaciones o nuevos módulos.

Conserva las decisiones válidas de V1.0. No vuelvas a discutir asuntos que ya están resueltos.

2. CORRECCIÓN OBLIGATORIA 1 — S09: MEDIANA GEOMÉTRICA

En V1.0 se afirma que, con dos candidatos, la mediana geométrica colapsa al promedio.

Esta formulación es matemáticamente imprecisa y debe corregirse.

Para dos puntos, la suma de sus distancias se minimiza en cualquier punto del segmento que los une. Por tanto, el punto medio es una solución posible, pero no es el único minimizador.

Debes establecer lo siguiente:

1. La mediana geométrica no tiene una solución única para dos candidatos distintos.
2. El punto medio puede adoptarse como una convención específica, pero no debe presentarse como la definición general de la mediana geométrica.
3. S09 mantendrá como condición de aplicación un mínimo de tres candidatos comparables y suficientemente diversos, conforme a la propuesta actual.
4. La diversidad debe evaluarse con precaución: tres checkpoints no garantizan tres fuentes de información independientes.
5. La aplicación sobre representaciones complejas debe especificar qué distancia, representación y tratamiento de dimensiones se utilizan.
6. No debes afirmar que Huber o la mediana geométrica mejoran automáticamente la calidad perceptual.

También debes precisar que aplicar estimadores robustos independientemente en cada bin tiempo-frecuencia puede introducir discontinuidades, musical noise, alteraciones de transitorios o pérdida de colas.

Por tanto, cualquier aplicación por regiones debe considerar continuidad temporal y espectral, sin inventar una solución universal.

Resultado esperado: S09 queda matemáticamente preciso, condicionado y sin promesas de mejora no demostradas.

3. CORRECCIÓN OBLIGATORIA 2 — S06: ESTADOS DE COMPATIBILIDAD

En V1.0, la compuerta de compatibilidad puede interpretarse como si cualquier diferencia de fase, polaridad o retardo obligara a rechazar definitivamente la fusión.

Debes distinguir entre incompatibilidad corregible en una etapa intermedia e incompatibilidad que obliga a seleccionar un solo candidato.

Establece exactamente tres estados:

Estado A — APTO PARA FUSIÓN

Los candidatos cumplen las condiciones semánticas, temporales, de representación, escala y compatibilidad de fase necesarias para la operación de fusión elegida.

Estado B — APTO TRAS TRANSFORMACIÓN INTERMEDIA

Existe una incompatibilidad identificada que podría corregirse mediante una transformación técnicamente justificada sobre representaciones intermedias.

La transformación debe:

- Estar permitida por las reglas del proyecto.
- Tener un propósito explícito.
- Ser limitada y documentada.
- No modificar archivos finales.
- Ir seguida de una nueva comprobación de compatibilidad.

No debes asumir que una transformación intermedia siempre será posible o conveniente.

Estado C — NO APTO PARA FUSIÓN

La incompatibilidad no puede resolverse con seguridad o la evidencia disponible es insuficiente.

En este caso, el selector debe rechazar la fusión y utilizar selección individual o fallback.

Precisión sobre los criterios de fase

Mantén la exigencia de evaluar:

- Fase relativa.
- Polaridad.
- Retardo residual.
- Estabilidad local en tiempo y frecuencia.
- Compatibilidad semántica.
- Escala y representación.

Aclara que los valores como "cos(Δφ) ≤ 0" o cualquier umbral de fase, coherencia o retardo son criterios potenciales de diseño, no límites universales demostrados.

No fijes umbrales numéricos definitivos.

Una coherencia elevada tampoco demuestra calidad, independencia ni ausencia de errores compartidos.

Resultado esperado: S06 debe funcionar como un verificador de elegibilidad para fusión, con capacidad de permitir, condicionar o rechazar operaciones. No debe convertirse en una corrección automática indiscriminada.

4. CORRECCIÓN OBLIGATORIA 3 — S08: SEPARAR FUSIÓN COMPLEJA Y WIENER

En V1.0, S08 agrupa la fusión espectral/compleja coherente y los métodos tipo Wiener.

Aunque están relacionados con el dominio espectral, no deben presentarse como una misma operación.

Divide conceptualmente S08 en dos modalidades claramente diferenciadas:

S08-A — Fusión lineal de representaciones complejas compatibles

Evaluar la combinación de estimaciones complejas cuando:

- Persiguen el mismo objetivo semántico.
- Tienen representación compatible.
- La fase relativa y la alineación son adecuadas.
- La escala es comparable.
- Existe justificación para combinar los candidatos.

Debe especificarse que una combinación compleja lineal no equivale automáticamente a una fusión de calidad.

No debe ser el comportamiento predeterminado.

S08-B — Estimación basada en Wiener / Wiener multicanal

Mantenerla como línea diferida.

Antes de cualquier implementación deberá existir una especificación matemática completa que incluya, cuando corresponda:

- Modelo de mezcla.
- PSD.
- Covarianzas espaciales.
- Regularización.
- Ponderaciones.
- Tratamiento de fase.
- Reconstrucción STFT/iSTFT.
- Tratamiento de fuentes difusas y reverberación.
- Consecuencias sobre la relación entre fuentes estimadas y residual.

No presentes una fusión lineal de espectrogramas complejos como si fuera un filtro de Wiener.

Resultado esperado: S08-A y S08-B quedan separados en el documento, en la matriz de módulos, en el orden de diseño y en los requisitos para CodeRabbit.

La modalidad S08-B no debe bloquear las primeras fases de diseño.

5. CORRECCIÓN OBLIGATORIA 4 — S03: PONDERACIÓN ADAPTATIVA

Aclara que los pesos de soft gating son parámetros de decisión sobre candidatos intermedios, no mediciones directas de calidad perceptual.

Los descriptores acústicos pueden orientar una selección, pero no demuestran que el candidato con mayor peso sea el que suena mejor.

Por tanto:

1. Los pesos deben ser interpretables y registrables.
2. Sus reglas deben poder auditarse.
3. Los umbrales y parámetros deben quedar pendientes de calibración.
4. No deben presentarse como valores validados.
5. No deben convertirse en puntuaciones absolutas de naturalidad vocal o limpieza instrumental.
6. Deben poder rechazarse cuando la información disponible sea insuficiente.
7. Su utilidad tendrá que contrastarse mediante evaluación auditiva posterior.

La ponderación se aplica únicamente a estimaciones o representaciones intermedias elegibles.

No autoriza normalizar ni modificar los archivos finales SDV y SDI.

Resultado esperado: S03 queda como herramienta de ponderación experimental e interpretable, subordinada a los selectores y a la evidencia disponible.

6. CORRECCIÓN OBLIGATORIA 5 — PROTECCIÓN DE LAS BASES Y CANDIDATOS

La V1.0 identifica como referencias base:

- SDV: MVSEP Reverb Removal.
- SDI: MVSEP Karaoke.

Conserva ambas referencias, pero precisa la separación entre:

1. Salida base original.
2. Candidatos adicionales.
3. Candidatos seleccionados.
4. Representaciones intermedias transformadas.
5. Resultados intermedios de fusión.
6. Archivos finales SDV y SDI cerrados.

Establece las siguientes reglas:

- Una operación destinada a crear un candidato derivado no puede sobrescribir la salida base.
- Los candidatos originales deben permanecer disponibles para comparación y fallback.
- El rechazo de una fusión debe permitir recuperar el candidato seleccionado sin modificaciones.
- Ninguna operación intermedia puede modificar retroactivamente un archivo final ya cerrado.
- Los hashes y las relaciones de procedencia deben permitir identificar exactamente qué archivos participaron en cada decisión.

La salida base es una referencia de comparación y una alternativa de respaldo. No debes declararla ganadora universal.

Resultado esperado: trazabilidad clara y protección de los candidatos originales, sin introducir un sistema innecesariamente complejo de almacenamiento.

7. CORRECCIÓN OBLIGATORIA 6 — PRIORIDADES Y AUTORIZACIONES

En el apartado 14 aparece la expresión «no aprueba P1».

Debe corregirse porque puede confundirse la prioridad P1 con una autorización operativa.

Establece expresamente:

- P0, P1, P2 y P3 representan prioridades o etapas propuestas de diseño.
- Ninguna etiqueta de prioridad equivale a autorización para implementar, ejecutar, procesar audio o realizar pruebas.
- La autorización operativa deberá ser concedida posteriormente por Will.
- El presente informe solo constituye una especificación documental sometida a revisión de Cris.

No cambies arbitrariamente las prioridades de los módulos. Corrige únicamente las expresiones ambiguas y comprueba que todas las tablas utilizan la misma interpretación.

8. REVISIÓN DE COHERENCIA GLOBAL

Una vez incorporadas las seis correcciones, realiza una revisión completa del documento.

No quiero otra ronda de correcciones por contradicciones entre apartados.

Comprueba expresamente:

8.1 Coherencia de identificadores

Verifica que los nombres e identificadores de métodos, módulos, estados, fases y referencias coincidan en:

- Resumen ejecutivo.
- Comparación de investigaciones.
- Selección de métodos.
- Matriz de módulos.
- Arquitectura.
- Salvaguardas.
- Orden de diseño.
- Requisitos de CodeRabbit.
- Incertidumbres.
- Veredicto.

8.2 Coherencia de las dos ramas

SDV y SDI deben mantener selectores, objetivos, prioridades y fallback independientes.

No debe existir una regla que obligue a fusionar ambas ramas de la misma manera.

8.3 Coherencia de la integridad final

Debe mantenerse sin excepciones la regla:

Generar → cerrar y congelar → calcular residual → registrar → preservar.

El residual es exclusivamente diagnóstico.

No se modifica SDV ni SDI para minimizarlo.

Los picos por encima del headroom deben preservarse sin clipping ni limitación. El diseño deberá elegir una representación de almacenamiento que no trunque silenciosamente las muestras.

8.4 Coherencia de la evidencia

Distingue entre:

- Hecho matemático.
- Resultado publicado.
- Deducción técnica.
- Hipótesis de diseño.
- Cuestión pendiente de validación perceptual.

No presentes como demostrado algo que solo sea una propuesta.

8.5 Coherencia de las fases

Las fases iniciales deben poder entregar utilidad sin depender de los módulos experimentales.

La selección individual debe poder funcionar sin fusión.

Los métodos diferidos no deben convertirse en bloqueos de las primeras fases.

8.6 Revisión de bibliografía

Conserva las referencias originales verificables.

Comprueba que las afirmaciones atribuidas a publicaciones no excedan lo que realmente respaldan.

No añadas referencias nuevas salvo que sean imprescindibles para corregir una afirmación concreta.

No inventes autores, títulos, identificadores ni URLs.

9. FORMATO Y PUBLICACIÓN

Publica una versión nueva:

"INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md"

Ubicación:

"docs/integracion_consensos_adaptativos/"

Rama:

"main"

Repositorio:

"Yasuken1986/Project-Alice-SDV-SDI"

La V1.0 debe permanecer intacta.

No modifiques:

- Investigaciones originales de Alice.
- Investigaciones originales de Gemini.
- Matrices originales.
- Bibliografía original de las investigaciones.
- Archivo maestro de continuidad.
- Código de producción.

Incluye al principio de V1.1 una nota breve de versión que indique que se trata de una corrección técnica y documental de V1.0, sin alterar el alcance general.

10. INFORME DE CIERRE OBLIGATORIO

Después de publicar, proporciona:

1. Enlace directo a V1.1.
2. SHA exacto del commit.
3. Rama utilizada.
4. Lista de archivos creados o modificados.
5. Resumen de las seis correcciones realizadas.
6. Confirmación de que V1.0 permanece intacta.
7. Confirmación de que los documentos originales de Alice y Gemini permanecen intactos.
8. Confirmación de que no se implementó código ni se ejecutaron pruebas o procesamiento de audio.
9. Resultado de la revisión de coherencia global.
10. Cualquier limitación que no haya podido resolver, con explicación concreta.

No declares que todo está corregido si queda alguna observación sin resolver. Identifica exactamente el apartado pendiente.

11. LÍMITES DE AUTORIZACIÓN

Esta es la última ronda de corrección documental solicitada para el informe de integración.

No estás autorizado a:

- Implementar motores.
- Modificar código de producción.
- Descargar modelos.
- Ejecutar inferencias.
- Procesar canciones.
- Ejecutar pruebas sintéticas o reales.
- Modificar archivos SDV o SDI.
- Declarar ganadores definitivos.
- Establecer umbrales o pesos como valores validados.
- Modificar los documentos originales.

No amplíes el proyecto ni reabras las investigaciones.

Realiza todas las correcciones indicadas, revisa el documento completo para eliminar contradicciones y publica una V1.1 coherente y autosuficiente.

El resultado será sometido a una última auditoría independiente de Cris antes de entregarlo a CodeRabbit.

Prioriza precisión matemática, claridad de implementación, protección de los archivos finales y utilidad práctica.