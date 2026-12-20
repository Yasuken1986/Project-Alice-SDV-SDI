INSTRUCCIONES DE CORRECCIÓN DOCUMENTAL — AUDITORÍA TÉCNICA SDV-SDI

Destinatario: Gemini AI / Antigravity
Dirección técnica: Cris
Propietario y autoridad final: Will
Repositorio: "Yasuken1986/Project-Alice-SDV-SDI"
Rama: "main"

1. OBJETIVO

Preparar una corrección documental controlada de los hallazgos más importantes de la auditoría técnica independiente V1.

No realizar una nueva investigación general ni ampliar innecesariamente el catálogo de modelos.

La finalidad es resolver las inconsistencias que pueden afectar:

- La naturalidad, identidad y espacialidad de SDV.
- La limpieza y conservación instrumental de SDI.
- La interpretación y combinación de las salidas.
- La validez de futuras comparaciones.
- La precisión técnica de los documentos antes de construir el motor.

Preservar la investigación V3.1 y su historial. No sobrescribir documentos originales sin autorización.

2. CORRECCIONES OBLIGATORIAS

C-01. Referencia bibliográfica de HT-Demucs

Corregir la referencia equivocada:

- Incorrecta: "arXiv:2211.00541".
- Correcta: "arXiv:2211.08553", Hybrid Transformers for Music Source Separation.

Comprobar las referencias en el informe V3.1 y en la matriz CSV.

No modificar otras referencias que no presenten errores demostrables.

C-02. Política de coros, voces secundarias y backings

El archivo maestro ya establece la intención sonora:

- SDV debe preservar la voz principal, coros, dobles y armonías deliberadas.
- SDI debe reducir la contaminación de voz principal, coros y voces secundarias cuando sea viable.

No presentar esta política como una decisión todavía inexistente.

Lo que debe aclararse es que las salidas SDV y SDI de familias diferentes no necesariamente constituyen componentes exclusivos y complementarios.

Por tanto:

- No asumir que "Mix = SDV + SDI".
- No asumir que todos los coros deben asignarse exclusivamente a una única salida.
- No introducir un tercer stem coral obligatorio.
- Documentar que las fugas, duplicaciones y pérdidas de coros deben evaluarse perceptualmente.

La intención es conservar la identidad vocal y reducir la contaminación instrumental, no forzar una separación matemática artificial.

C-03. Riesgo estéreo de modelos anvuew

Incorporar la advertencia documentada en las fichas oficiales de Hugging Face:

"anvuew/dereverb_mel_band_roformer" presenta limitaciones relacionadas con su entrenamiento de voz seca mono y puede afectar voces estéreo, dobladas o panoramizadas.

También distinguir:

- Los checkpoints con problemas de alineación descritos en la ficha.
- El checkpoint que corrigió el problema.
- La limitación mono que no debe confundirse con el problema de alineación.

IMPORTANTE:

No atribuir automáticamente esas características a "anvuew_v2_mt_3" ni a "sucial_mt_4". La correspondencia exacta entre los modelos utilizados anteriormente y los checkpoints públicos sigue sin estar verificada.

Marcarla como desconocida hasta disponer de evidencia.

La advertencia debe convertirse en un requisito de evaluación de:

- Imagen estéreo.
- Diferencias L/R.
- Voces dobladas y coros.
- Timbre y naturalidad.
- Ambiente y colas de reverberación.

No descartar automáticamente toda la familia.

C-04. Corregir la información de SubRoformer y sus frecuencias

Esta corrección debe respetar una comprobación directa del propietario del proyecto:

Will ha comprobado personalmente que SubRoformer genera archivos de salida a 44,1 kHz.

No afirmar que sus archivos exportados necesariamente salen a 48 kHz.

Distinguir documentalmente tres conceptos:

1. Frecuencia de muestreo asociada a los checkpoints o a la configuración publicada.
2. Frecuencia utilizada internamente durante la inferencia, si está documentada.
3. Frecuencia efectiva del archivo exportado.

La documentación pública consultada indica checkpoints/configuraciones asociados a 48 kHz, pero eso no demuestra por sí solo que el archivo final de la herramienta tenga esa frecuencia.

No inventar un remuestreo interno ni una conversión de salida si no se ha verificado.

Conservar como dato comprobado del proyecto que la salida observada por Will es 44,1 kHz.

La distinción GEGLU/SiLU puede conservarse si es relevante para identificar los checkpoints.

No convertir esta observación en un bloqueo para el proyecto.

C-05. Corregir errores de atribución y afirmaciones sobre sustracción

En V3.1:

- Corregir la atribución del SDR 18,64 de BS-RoFormer en §6.4.
- Corregir la afirmación de §6.5 de que restar "noreverb" del Mix deja la instrumental intacta.

Explicar que la sustracción puede introducir:

- Fugas de voz.
- Pérdidas instrumentales.
- Errores de fase.
- Alteraciones de amplitud.
- Artefactos transitorios.

No presentar una resta como una operación acústicamente transparente.

C-06. Diferenciar "R_intra" y "R_inter"

Incorporar una distinción conceptual sencilla:

- "R_intra": discrepancia residual entre salidas asociadas a una misma familia o procedimiento de separación, bajo condiciones comparables.
- "R_inter": discrepancia algebraica al combinar salidas provenientes de familias o procedimientos independientes.

No asumir que "R_inter" representa contenido musical perdido y recuperable.

No autorizar reinyección automática del residual.

Su evaluación debe considerar:

- Contenido vocal e instrumental.
- Reverberación.
- Coros.
- Fase y correlación.
- Diferencias L/R.
- Artefactos y escucha crítica.

No crear una arquitectura compleja de análisis residual en esta etapa.

3. MEJORAS DOCUMENTALES SECUNDARIAS

Resolver en la misma ronda, sin ampliar el alcance:

1. Definir "[HD]" en la leyenda de V3.1 si continúa utilizándose.
2. Precisar la licencia MIT del repositorio oficial SCNet, diferenciándola de las licencias de checkpoints comunitarios.
3. Diferenciar claramente resultados publicados en papers de resultados asociados a checkpoints concretos.
4. Separar inferencia remota (MVSEP) de procesamiento local en Android/Termux.
5. Mantener explícito que el dispositivo móvil no debe considerarse capaz de ejecutar automáticamente cualquier modelo pesado.
6. Corregir discrepancias administrativas de fechas o autoría en los registros de cambios.

4. ELEMENTOS QUE NO DEBEN MODIFICARSE

Mantener las decisiones actuales:

Elemento| Decisión vigente
Base SDV| MVSEP Reverb Removal
Base SDI| MVSEP Karaoke
Observador vocal| Mel-Band RoFormer
Observador instrumental| HT-Demucs FT
Multifunción| SCNet, según checkpoint
PolarFormer| Condicionado
SubRoformer| Reserva para batería
MDX23C| Reevaluable para guitarras
DeFormer| Horizonte futuro
C1| Extracción desde SDI sin limpieza adicional
C2| Extracción directamente desde Mix
C3| Extracción desde SDI procesado
C4| No incorporarlo como requisito; puede quedar como hipótesis futura
P1| Sigue sin aprobación
Librosa| Absolutamente excluido

No introducir nuevos modelos ni familias.

No cambiar las bases SDV/SDI por iniciativa propia.

No convertir una recomendación futura en requisito obligatorio.

5. ALCANCE Y RESTRICCIONES

- No implementar código.
- No construir scripts.
- No descargar checkpoints.
- No ejecutar modelos.
- No realizar pruebas de audio.
- No declarar ganadores acústicos.
- No aprobar P1.
- No autorizar la construcción del motor.
- No reabrir cuestiones de Android/Termux ya resueltas, salvo evidencia concreta de un problema reproducible.

La tarea es documental.

6. ENTREGABLES

Preparar:

1. "CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.1.md"
   
   - Hallazgos corregidos.
   - Fundamento de cada cambio.
   - Diferencia entre hechos, deducciones y cuestiones desconocidas.

2. "PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.md"
   
   - Cambios concretos que deben incorporarse a V3.1 y al archivo maestro.
   - Secciones afectadas.
   - Texto propuesto para cada corrección.

3. "REGISTRO_CORRECCIONES_V1.1.md"
   
   - Archivos modificados.
   - Motivo de cada cambio.
   - Relación con los hallazgos originales.
   - Historial y trazabilidad.

No generar una nueva matriz extensa si los cambios pueden registrarse de manera clara en estos tres documentos.

7. PUBLICACIÓN Y CONTROL

Publicar los entregables en:

"docs/auditoria/correcciones/"

No sobrescribir los documentos originales.

Si se considera necesario modificar V3.1 o el archivo maestro, presentar primero la propuesta y mantener los originales intactos hasta recibir aprobación.

Publicar los documentos de corrección en GitHub y proporcionar:

- SHA del commit.
- Enlaces a los archivos.
- Resumen de cambios.
- Archivos originales que se propone actualizar.

Will realizará la sincronización manual correspondiente.

8. VEREDICTO SOLICITADO

Finalizar indicando:

- CORRECCIONES COMPLETADAS.
- CORRECCIONES PARCIALES.
- PUNTOS NO VERIFICADOS.
- CAMBIOS DOCUMENTALES PROPUESTOS.
- POSIBLES BLOQUEOS REALES PARA LA CONSTRUCCIÓN.

No declarar cerrada la fase documental ni autorizar la construcción del motor.

La decisión final corresponde a Cris y Will.

Prioridad fundamental: proteger la naturalidad, identidad, dinámica y espacialidad de SDV, y preservar el cuerpo, timbre y contenido musical de SDI. La documentación debe facilitar un motor funcional y sonoramente convincente, no convertirse en una fuente de complejidad innecesaria.