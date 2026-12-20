# SDV-SDI — ARCHIVO MAESTRO DE CONTINUIDAD

Versión: 2.0
Fecha de actualización: 19-12-2026
Proyecto: Nueva línea de investigación SDV-SDI

## DIRECCIÓN Y EQUIPO DE TRABAJO

Dirección técnica, arquitectura y auditoría independiente:
Cris (ChatGPT).

Investigación documental y técnica:
Alice AI.

Implementación, revisión técnica y pruebas:
CodeRabbit.

Investigación técnica, experimentación y validación comparativa:
Arena.ai.

Autoridad final, supervisión y validación auditiva:
Will (Usuario).

## DISTRIBUCIÓN DE RESPONSABILIDADES

CRIS:
- Dirigir técnicamente el proyecto.
- Definir prioridades y arquitectura de trabajo.
- Diseñar las instrucciones para los colaboradores.
- Auditar los resultados y contrastar sus conclusiones.
- Decidir qué propuestas merecen avanzar y cuáles deben descartarse.
- Evitar investigaciones redundantes y priorizar avances funcionales.

ALICE AI:
- Investigar documentación, modelos y familias arquitectónicas.
- Analizar métodos y posibles relaciones entre stems.
- Preparar informes, comparativas y documentación técnica.
- Entregar material de investigación verificable.

CODERABBIT:
- Diseñar e implementar los componentes Python autorizados.
- Revisar código y detectar errores técnicos.
- Ejecutar pruebas sintéticas y funcionales autorizadas.
- Publicar los resultados en GitHub cuando se solicite y disponga de acceso.

ARENA.AI:
- Realizar investigaciones técnicas y experimentación comparativa.
- Ejecutar pruebas independientes y contrastar resultados.
- Evaluar alternativas de implementación.
- Publicar informes y evidencias cuando se solicite y disponga de acceso.

USUARIO:
- Mantener la autoridad final sobre las decisiones.
- Aprobar implementaciones y pruebas con audio real.
- Realizar la validación auditiva final.
- Autorizar las operaciones y publicaciones correspondientes.

## ESTADO DEL PROYECTO

Familia base para SDV: MVSEP Reverb Removal.
Familia base para SDI: MVSEP Karaoke.

Siguiente objetivo:
Investigar familias arquitectónicas diferentes que puedan complementar ambas bases y contribuir a conseguir los resultados perceptuales establecidos.

Estado: Continuidad actualizada. Investigación de familias complementarias pendiente de iniciar.

## REGLAS DE AUTORIDAD

Ningún colaborador puede convertir una hipótesis en una decisión aprobada sin revisión.

Las pruebas con audio real, implementaciones y publicaciones requieren autorización correspondiente.

Cris dirige y audita, pero no escribe, modifica, hace commits ni publica directamente en GitHub.

El usuario conserva la autoridad final.

------------------------------------------------------------------------

## 1. Propósito y alcance

Este documento establece las reglas, objetivos, responsabilidades y
método de trabajo para continuar en una nueva carpeta/proyecto la
investigación orientada a obtener:

1.  Un **SDV** que conserve la voz humana con la máxima naturalidad y
    fidelidad posibles.
2.  Un **SDI** lo más limpio posible, con mínima contaminación vocal y,
    cuando sea viable, menor reverberación vocal residual.
3.  Una base instrumental adecuada para investigar posteriormente la
    extracción de stems individuales: bajo, batería, guitarras, teclados
    y otros instrumentos.
4.  Un residual controlado que no se convierta en un depósito de
    información musical importante.

Este proyecto debe mantenerse **independiente de la investigación MQR**
y de cualquier otra línea de trabajo previa. Compartir objetivos
generales no autoriza a compartir automáticamente código, arquitectura,
especificaciones, decisiones, modelos seleccionados ni documentación.

La posible compatibilidad entre proyectos se estudiará únicamente cuando
exista una razón técnica concreta y evidencia suficiente. Hasta
entonces, cada investigación conserva su identidad y continuidad
propias.

## 2. Filosofía sonora y prioridades

La separación no debe tratar SDV y SDI como dos salidas simétricas con
idénticas prioridades. Cada componente tiene objetivos diferentes.

### 2.1 SDV --- prioridad principal

Para el usuario, la voz humana suele ser la base emocional y expresiva
de una canción, salvo excepciones en las que funciona principalmente
como adorno musical.

Por tanto, el SDV debe priorizar:

-   Naturalidad vocal y fidelidad tímbrica.
-   Conservación de cambios de timbre, intensidad y expresión.
-   Respiraciones, articulaciones, matices y detalles vocales sutiles.
-   Reverberación original, ambiente, colas y espacialidad vocal.
-   Ausencia de aspereza, filtrado excesivo, sonido artificial o pérdida
    de cuerpo.

**Regla:** no sacrificar la naturalidad del SDV para conseguir una
instrumental más limpia. Si hacen falta estrategias diferentes para SDV
y SDI, se investigarán y evaluarán por separado.

### 2.2 SDI --- instrumental limpia

El objetivo inicial del SDI es obtener una instrumental:

-   Con la menor contaminación vocal posible.
-   Con la menor cantidad posible de reverberación vocal residual,
    cuando pueda reducirse sin dañar los instrumentos.
-   Con cuerpo, transitorios, ataques, colas y timbres instrumentales
    preservados.
-   Sin limpieza agresiva que adelgace, distorsione o vuelva artificial
    la mezcla instrumental.

La reducción de reverberación en SDI no significa eliminar
indiscriminadamente la reverberación propia de los instrumentos. Debe
distinguirse, hasta donde sea técnicamente posible, entre reverberación
vocal e información espacial instrumental.

### 2.3 Extracción posterior de stems

El SDI limpio podría servir como punto de partida para extraer stems
individuales ---bajo, batería, guitarras, teclados, etc.---. Esta es una
hipótesis de trabajo que debe investigarse, no una decisión técnica
cerrada.

Alice deberá comparar, al menos conceptualmente, estas posibilidades:

-   Separar primero SDV/SDI y luego extraer stems desde SDI.
-   Utilizar modelos o flujos especializados directamente sobre la
    mezcla original.
-   Aplicar limpieza vocal/reverberante al SDI antes de la extracción de
    stems.
-   Combinar etapas únicamente si existe una mejora demostrable y no se
    deteriora la calidad.

## 3. Reverberación y experiencia previa relevante

En una prueba anterior, el uso de modelos de *reverb removal* produjo un
resultado vocal que el usuario valoró especialmente: percibió que se
conservaban partes sutiles de la voz que consideraba esenciales.

Los modelos mencionados en esa experiencia fueron:

-   `anvuew_v2_mt_3`
-   `sucial_mt_4`

Esta experiencia es una observación auditiva relevante, no una prueba
universal ni una garantía de que esos modelos sean superiores en todos
los casos.

La investigación debe determinar cómo aprovechar este tipo de modelos
sin confundir:

-   Voz seca estimada.
-   Voz reverberante original.
-   Residual obtenido al comparar ambas.
-   Reverberación instrumental.
-   Artefactos o información vocal/instrumental que el modelo pueda
    retirar por error.

No debe asumirse que restar una voz seca de una voz reverberante produce
exclusivamente reverberación. La diferencia puede contener errores de
separación, cambios de fase, variaciones de amplitud y contenido musical
útil.

## 4. Residual y reconstrucción de la mezcla

La relación de trabajo será:

`Mix = SDV + SDI + R`

donde:

`R = Mix - (SDV + SDI)`

El residual no debe tratarse automáticamente como basura ni como un
objetivo que haya que minimizar a cualquier precio.

### Principio rector

**El sistema debe buscar la máxima naturalidad y fidelidad de SDV y SDI,
manteniendo un residual reducido y musicalmente poco significativo. La
proximidad y reconstrucción de la mezcla original mediante los tres
componentes son objetivos importantes, pero nunca deben forzar una
separación artificial.**

Se evaluará si el residual contiene:

-   Voz, respiraciones o matices vocales.
-   Reverberación vocal natural o colas relevantes.
-   Ataques, transitorios o colas instrumentales.
-   Información espacial o estéreo importante.
-   Artefactos o energía que no corresponda a contenido musical útil.

Un residual pequeño no demuestra por sí solo una buena separación. Un
residual mayor tampoco implica automáticamente un fracaso: importa qué
información contiene y por qué quedó allí.

No se impondrá una reconstrucción exacta de `Mix = SDV + SDI` si
conseguirla perjudica la naturalidad. La reconstrucción con los tres
componentes es una comprobación de consistencia, no una medida
suficiente de calidad perceptual.

## 5. Líneas de investigación que debe cubrir Alice

Alice será responsable de la investigación documental y del análisis
técnico independiente. La investigación deberá responder de forma
concreta:

### A. Preservación vocal

-   Qué modelos y estrategias conservan mejor timbre, respiraciones,
    matices, reverberación y detalles sutiles.
-   Qué limitaciones presentan en metal sinfónico y voces complejas.
-   Cómo evitar que una limpieza excesiva produzca voces ásperas,
    delgadas o artificiales.

### B. Uso de reverb removal

-   Qué modelos y procedimientos pueden ayudar a preservar o recuperar
    la naturalidad vocal.
-   Qué significa realmente la salida seca y qué información puede
    perder.
-   Si es posible aprovechar la separación entre señal reverberante y
    seca sin asumir que su resta representa únicamente reverberación.
-   Cómo evaluar los daños colaterales y los artefactos.

### C. Obtención de SDI limpio

-   Cómo reducir contaminación vocal y reverberación vocal residual.
-   Cómo conservar reverberación instrumental, cuerpo, ataques, colas y
    espacialidad.
-   Qué métodos conviene aplicar durante la separación y cuáles, si
    procede, como etapa posterior.

### D. Extracción de stems desde SDI

-   Si un SDI previamente limpiado facilita la extracción de bajo,
    batería, guitarras y otros stems.
-   Qué modelos o secuencias de separación son candidatos.
-   Qué pérdidas o artefactos puede introducir una separación en
    cascada.
-   Si conviene comparar la extracción desde SDI con la extracción
    directa desde la mezcla original.

### E. Estrategia conjunta

-   Proponer un flujo de procesamiento concreto con objetivos
    diferenciados para SDV y SDI.
-   Explicar cómo se generan y evalúan los componentes y el residual.
-   Separar hechos documentados, hipótesis, resultados simulados y
    recomendaciones.
-   Recomendar un prototipo inicial reducido, evitando una arquitectura
    innecesariamente compleja.

Las referencias auditivas prioritarias para orientar el análisis son:

-   Tristania --- *Lethean River*.
-   Epica --- *The Obsessive Devotion*.

Estas referencias orientan los criterios de escucha; no deben
presentarse como pruebas realizadas por Alice si no se ha procesado
audio real.

## 6. Responsabilidades y autoridad

### Cris --- dirección técnica y auditoría independiente

Cris dirige el proyecto y debe:

-   Definir prioridades, alcance, orden de trabajo y criterios de
    aceptación.
-   Preparar instrucciones completas y acotadas para Alice, CodeRabbit y
    Arena.
-   Revisar críticamente las conclusiones y detectar errores técnicos o
    supuestos no demostrados.
-   Decidir qué resultados son suficientemente sólidos para pasar a la
    siguiente etapa.
-   Mantener separada esta investigación de MQR y de otras líneas de
    trabajo.
-   Guiar al usuario en las operaciones que requieran GitHub o Termux.

Cris **no puede escribir, editar, hacer commits ni publicar directamente
en GitHub**. Sí puede hacerlo de manera indirecta: preparar
instrucciones, archivos, parches o comandos para que el usuario ejecute
las acciones bajo su propia cuenta y con su autorización. El usuario
conserva siempre la decisión final.

### Alice AI --- investigación

Alice se encargará de:

-   Investigar modelos, métodos, documentación y fuentes.
-   Comparar estrategias y formular recomendaciones justificadas.
-   Preparar análisis, simulaciones y archivos técnicos cuando sus
    herramientas lo permitan.
-   Entregar resultados en formatos descargables o transferibles.

**Limitación operativa:** Alice no puede leer ni escribir directamente
en GitHub. La colaboración se realizará mediante archivos Markdown,
Python, JSON, CSV u otros formatos descargables que el usuario pueda
transferir entre herramientas.

No se debe asumir que Alice ejecutó código, procesó audio o verificó
resultados si no aporta evidencia reproducible de ello.

### CodeRabbit y/o Arena.ai --- ejecución y validación

Se ocuparán, según el encargo de Cris y la autorización del usuario, de:

-   Implementar las tareas aprobadas.
-   Ejecutar pruebas técnicas y sintéticas.
-   Revisar código y detectar defectos.
-   Procesar audio real únicamente cuando se autorice expresamente.
-   Publicar resultados en GitHub cuando el usuario lo autorice y la
    herramienta tenga capacidad para hacerlo.

Los encargos deberán indicar alcance, archivos permitidos, acciones
prohibidas, pruebas solicitadas y formato de entrega. Cuando
corresponda, se exigirá que los resultados queden publicados en GitHub
mediante enlaces a commits, informes o archivos, en lugar de depender de
copiar grandes bloques en el chat.

### Usuario --- autoridad final

El usuario:

-   Conserva la aprobación final de decisiones, cambios y ejecuciones.
-   Ejecuta personalmente las operaciones de GitHub/Termux que requieran
    su intervención, siguiendo la guía de Cris.
-   Decide cuándo autorizar pruebas con audio real, implementación o
    publicación.

Cris debe tomar la iniciativa técnica y recomendar un camino concreto;
no debe trasladar al usuario decisiones de ejecución que correspondan a
la dirección técnica. La aprobación final, sin embargo, siempre
pertenece al usuario.

## 7. Separación respecto de MQR y otras investigaciones

Esta investigación es independiente del proyecto MQR.

Reglas obligatorias:

1.  No importar automáticamente código, arquitectura, especificaciones,
    modelos seleccionados, fórmulas ni decisiones de MQR.
2.  No modificar MQR como consecuencia de los resultados de esta
    investigación.
3.  No incorporar al presente proyecto decisiones de otras
    investigaciones por mera similitud de objetivos.
4.  Una técnica podrá evaluarse para integración únicamente si se
    demuestra su compatibilidad con los objetivos, restricciones y
    arquitectura del proyecto receptor.
5.  Si una técnica no es compatible, se mantiene separada.
6.  Si la compatibilidad no está demostrada, se clasifica como
    pendiente; no se integra por intuición.

Compartir el objetivo general de obtener SDV natural y SDI limpio no
significa compartir implementación.

## 8. Reglas de trabajo: avanzar sin burocracia

El proyecto no debe quedar atrapado en rondas documentales excesivas.

Ya se comprobaron las condiciones generales de trabajo en Android
mediante Termux. **No volver a investigar ni convertir en bloqueos la
alineación, la carga de archivos o los requisitos generales del
Android/Termux**, salvo que aparezca un fallo concreto, reproducible y
relevante para la integridad del audio o la ejecución.

**Librosa queda fuera de cualquier proyecto**: no debe introducirse como
dependencia, requisito ni solución.

Se aplicarán estas reglas:

-   Priorizar prototipos funcionales y pruebas auditivas reales cuando
    el diseño esté suficientemente definido.
-   Resolver únicamente los detalles técnicos que afecten de forma
    demostrable a la calidad, integridad o reproducibilidad necesaria.
-   No reabrir decisiones ya resueltas sin evidencia nueva.
-   No exigir documentación perfecta antes de probar una solución
    razonable.
-   No multiplicar auditorías que no cambien una decisión ni desbloqueen
    el siguiente paso.
-   Mantener informes concisos, con evidencia, resultado, limitaciones y
    acción siguiente.
-   Distinguir siempre entre `PASS`, `FAIL`, `NOT_EXECUTED`,
    `NOT_VERIFIED` y `BLOCKED`.
-   No presentar una simulación como prueba con audio real.
-   No presentar una inspección estática como validación funcional o
    auditiva.
-   No declarar un ganador acústico sin una comparación auditiva
    apropiada.

La documentación debe servir al desarrollo, no sustituirlo.

## 9. Entorno operativo ya comprobado

El usuario trabaja actualmente desde Android con Termux. Las condiciones
generales de ejecución, almacenamiento y carga de archivos ya fueron
comprobadas para el flujo de trabajo del proyecto.

No repetir pruebas generales de compatibilidad del dispositivo o de
Termux por rutina. Si surge un problema concreto, se investigará solo el
aspecto afectado.

**Exclusión absoluta:** Librosa está fuera de cualquier proyecto. No
proponer instalarla ni incorporarla como dependencia.

Los comandos que se entreguen al usuario deben ser seguros, claros,
compatibles con Termux y evitar operaciones destructivas o ambiguas.
Antes de cualquier acción que modifique archivos, repositorios o datos,
explicar el alcance y obtener autorización.

## 10. Método de trabajo y puertas de aprobación

El flujo de trabajo será:

1.  **Definición:** Cris fija el problema concreto y prepara el encargo
    para Alice.
2.  **Investigación:** Alice entrega un informe y, cuando corresponda,
    archivos descargables reproducibles.
3.  **Auditoría:** Cris revisa las afirmaciones, matemáticas, fuentes,
    supuestos y limitaciones.
4.  **Decisión:** Cris recomienda avanzar, corregir o descartar; el
    usuario aprueba.
5.  **Implementación:** CodeRabbit y/o Arena ejecutan únicamente el
    alcance autorizado.
6.  **Validación:** se realizan pruebas proporcionadas al riesgo,
    priorizando después la escucha con audio real.
7.  **Integración/publicación:** el usuario autoriza y realiza las
    operaciones de GitHub con la guía de Cris, o autoriza al ejecutor
    correspondiente cuando proceda.

No se pasa automáticamente de investigación a implementación. Tampoco se
exige completar fases documentales innecesarias cuando la evidencia
disponible ya permite construir un prototipo seguro y evaluable.

## 11. Criterios para evaluar los resultados

La evaluación debe reflejar las prioridades sonoras, no depender
únicamente de una métrica numérica.

### SDV

-   Naturalidad y fidelidad del timbre.
-   Conservación de respiraciones y detalles sutiles.
-   Cambios expresivos y dinámica vocal.
-   Reverberación, colas y espacialidad.
-   Ausencia de aspereza, filtrado o artefactos perceptibles.

### SDI

-   Contaminación vocal residual.
-   Reverberación vocal residual, diferenciada de la reverberación
    instrumental.
-   Conservación del cuerpo y timbre de los instrumentos.
-   Transitorios, ataques y colas.
-   Estabilidad estéreo y ausencia de artefactos.

### Residual

-   Nivel y distribución de energía.
-   Presencia de contenido musical importante.
-   Información vocal, instrumental o espacial que haya quedado sin
    asignar.
-   Si su reducción mejora realmente el resultado o, por el contrario,
    perjudica SDV/SDI.

### Stems individuales

-   Aislamiento útil de cada familia instrumental.
-   Conservación de ataques, cuerpo y continuidad musical.
-   Contaminación cruzada.
-   Daños acumulados por separación en cascada frente a separación
    directa.

Las métricas automáticas serán auxiliares. La escucha crítica y la
comparación controlada son necesarias para decidir la calidad final.

## 12. Estado inicial y siguiente paso

Este documento fija la dirección y las reglas del proyecto; **no declara
seleccionado un modelo ganador ni una arquitectura definitiva**.

Punto de partida:

-   SDV es la prioridad perceptual principal.
-   SDI debe tender a una instrumental limpia, con mínima contaminación
    vocal y reducción selectiva de reverberación vocal.
-   La experiencia positiva con `anvuew_v2_mt_3` y `sucial_mt_4`
    justifica investigar más, pero no constituye una conclusión
    universal.
-   La extracción posterior de stems desde SDI es una hipótesis que debe
    compararse con alternativas.
-   El residual se evalúa por su contenido, no solo por su tamaño.
-   MQR permanece separado hasta que exista una evaluación explícita de
    compatibilidad.

**Siguiente acción recomendada:** Cris preparará un único encargo de
investigación para Alice, basado en las secciones 2 a 5 de este
documento. Alice entregará un informe breve y archivos descargables
cuando sean necesarios. Cris auditará el resultado y propondrá un
prototipo inicial acotado. No se iniciará una nueva ronda documental
salvo que aparezca una incertidumbre técnica que cambie la decisión.

------------------------------------------------------------------------

## 13. Regla final de continuidad

Cualquier nuevo chat, carpeta o colaborador que continúe este proyecto
debe tomar este documento como referencia rectora.

Si aparece una contradicción entre una propuesta nueva y estas reglas,
se debe señalar explícitamente y solicitar una decisión antes de cambiar
el alcance.

**La meta no es producir la separación más limpia en términos
abstractos. La meta es conservar la emoción y la identidad de la voz,
obtener una instrumental útil y natural, y avanzar hacia stems
individuales sin destruir la música en el proceso.**

## 14. CONDICIONES OPERATIVAS YA RESUELTAS Y AUTORIZADAS

### 14.1 Estado de las comprobaciones anteriores

Las condiciones de preparación, carga y compatibilidad de los archivos fueron comprobadas durante trabajos anteriores. El usuario confirma y autoriza que estas cuestiones se consideran resueltas para la continuidad de esta línea de investigación.

Condiciones establecidas:

- Todos los archivos de trabajo serán estéreo.
- La frecuencia de muestreo será de 44.1 kHz.
- La profundidad de bits podrá variar según el archivo de origen.
- La correspondencia temporal y el desfase muestral ya fueron comprobados en el flujo de trabajo.
- El usuario verifica personalmente que los archivos cumplan estas condiciones antes de utilizarlos.
- La carga de archivos, su compatibilidad y los requisitos operativos necesarios para trabajar con ellos ya fueron abordados y comprobados.

### 14.2 Directriz para el trabajo futuro

Las condiciones operativas de preparación, carga y compatibilidad de archivos ya fueron comprobadas y autorizadas por el usuario.

El usuario verifica personalmente que los archivos cumplan las condiciones establecidas. Esta comprobación forma parte del flujo habitual y no constituye una investigación pendiente.

Para las igualdades algebraicas de la sección 16 se utilizarán los stems correspondientes a una misma ejecución de cada familia base.

Cuando en etapas posteriores se estudien combinaciones de stems procedentes de ejecuciones o modelos diferentes, se respetarán las comprobaciones habituales de compatibilidad y correspondencia que el usuario ya realiza. No se presumirá una correspondencia automática entre resultados de modelos diferentes.

No se deben reabrir investigaciones generales sobre:

- Carga y preparación de archivos.
- Compatibilidad de formatos.
- Frecuencia de muestreo.
- Número de canales.
- Alineación temporal.
- Desfase muestral.
- Requisitos generales de funcionamiento en Android y Termux.

Estos aspectos no constituyen tareas pendientes ni bloqueos del proyecto.

La profundidad de bits podrá variar según los archivos descargados. El procesamiento flotante permitirá realizar las operaciones internas sin introducir cuantizaciones intermedias innecesarias, pero no recuperará la precisión que pudiera haberse perdido durante la generación o descarga de los stems.

Solo se revisarán estas condiciones si aparece un problema nuevo, concreto y reproducible que afecte directamente a la integridad de las señales o a los resultados de separación.

Esta directriz ha sido expresamente confirmada y autorizada por el usuario.

## 15. DIRECCIÓN DE INVESTIGACIÓN: FAMILIAS BASE PARA SDV Y SDI

### 15.1 Decisión de dirección

Se establece la siguiente dirección de trabajo:

- **SDV — familia base: MVSEP Reverb Removal.**
- **SDI — familia base: MVSEP Karaoke.**

Esta elección responde al criterio auditivo, las observaciones y la intuición técnica del usuario, y constituye el punto de partida de la nueva línea de investigación.

No representa todavía la selección de un modelo, checkpoint o variante específica como ganador definitivo.

### 15.2 Objetivo de cada familia base

**A. Reverb Removal → SDV**

La investigación buscará obtener una voz que conserve:

- Naturalidad y fidelidad tímbrica.
- Cambios de timbre e intensidad.
- Respiraciones, matices y detalles sutiles.
- Reverberación original y sus colas cuando formen parte de la interpretación.
- Espacialidad y sensación de profundidad.
- Coros, dobles y armonías cuando sean elementos musicales deliberados.

La prioridad no será obtener la voz más seca, sino preservar la interpretación vocal más natural y fiel posible.

**B. MVSEP Karaoke → SDI**

La investigación buscará obtener una instrumental con:

- Mínima contaminación de voz principal.
- Reducción de coros y voces secundarias cuando sea posible.
- Conservación del cuerpo y timbre de los instrumentos.
- Ataques, transitorios y colas naturales.
- Espacialidad instrumental.
- La menor cantidad posible de artefactos y pérdidas musicales.

Se distinguirá entre una instrumental que todavía conserva coros y una instrumental con reducción de contaminación vocal más completa. No se considerarán equivalentes.

### 15.3 Investigación de familias complementarias

Una vez establecidas estas dos familias base, el trabajo inicial del nuevo proyecto será investigar qué otras familias arquitectónicas pueden aportar información útil para mejorar la obtención de SDV y SDI.

La investigación deberá buscar diversidad arquitectónica real, no limitarse a acumular variantes o checkpoints de una misma familia.

Se podrán estudiar, entre otras, las siguientes líneas:

- BS-Roformer y sus variantes.
- Mel-Band Roformer.
- PolarFormer.
- SubRoformer.
- SCNet / SC-Former.
- MDX23C y otras variantes de la línea MDX.
- Demucs y sus variantes arquitectónicas.

La clasificación deberá distinguir entre familias arquitectónicas diferentes y variantes metodológicas dentro de una misma superfamilia.

La diferencia arquitectónica no demuestra automáticamente independencia de errores ni complementariedad efectiva. Esas propiedades deberán evaluarse posteriormente.

### 15.4 Pregunta central de la nueva investigación

¿Qué familias arquitectónicas, además de Reverb Removal para SDV y MVSEP Karaoke para SDI, pueden aportar información complementaria que permita conservar mejor la naturalidad vocal y obtener una instrumental más limpia sin sacrificar información musical?

La investigación deberá estudiar SDV y SDI por separado cuando sus necesidades sean diferentes.

No se aprobará una cadena definitiva ni se seleccionarán modelos ganadores únicamente por métricas publicadas, nombres de arquitectura o resultados de otros datasets.

La decisión final deberá apoyarse en pruebas con las pistas de referencia del proyecto y evaluación auditiva.

### 15.5 Restricción de alcance

Esta línea de investigación permanece independiente de:

- El proyecto MQR.
- Las seis investigaciones y sus seis consensos.
- Cualquier otro motor o arquitectura desarrollada en líneas anteriores.

No se incorporarán automáticamente sus implementaciones, fórmulas o decisiones. Cualquier reutilización deberá justificarse técnicamente y aprobarse expresamente.

## 16. FORMULARIO Y ANÁLISIS — IGUALDADES DE STEMS: REVERB REMOVAL Y MVSEP KARAOKE

Procedencia: apuntes y observaciones del usuario, compilados y analizados por Alice AI.

Estado: material de referencia exploratorio. Las igualdades ideales no están demostradas como identidades exactas en los archivos reales.

### 16.1 Propósito

Estudiar si una sola ejecución de cada familia base puede proporcionar varios stems que permitan obtener derivaciones alternativas de SDV y SDI mediante operaciones algebraicas.

El propósito es aprovechar los resultados disponibles y estudiar sus relaciones, sin asumir que los stems son perfectos ni que sus errores son independientes.

### 16.2 Reverb Removal

Nomenclatura de trabajo:

M = Mix: mezcla original.
A = Restored: instrumental + voz central sin reverberación.
B = Instrument: instrumental.
C = Reverb: voces laterales con reverberación; posiblemente colas de reverb y backings.
D = NoReverb: voz central seca.
E = Vocals: voz completa.

La interpretación del contenido de algunos stems, especialmente C, es una referencia de trabajo y no una garantía de que contengan exclusivamente el componente indicado.

Derivaciones SDV:

SDV1 = M - B

SDV2 = M - A + D

Derivaciones SDI:

SDI1 = M - E

SDI2 = M - C - D

Relaciones ideales de referencia:

M = A + C

A = B + D

E = C + D

Si estas relaciones se cumplieran exactamente:

SDV1 = SDV2 = E

SDI1 = SDI2 = B

Esto permitiría obtener dos rutas algebraicas alternativas para cada componente a partir de una misma ejecución.

En archivos reales no se debe asumir que estas relaciones se cumplen exactamente. Cada stem puede contener errores de separación, fugas, pérdidas o componentes no deseados.

### 16.3 MVSEP Karaoke

Nomenclatura de trabajo:

M = Mix: mezcla original.
A = Instrum / Back-instrum: instrumental + backings.
B = Instrumentally / Instrum-only: instrumental sin backings, según la interpretación del resultado.
C = Vocals-Back: backings + posible fuga o residuo de voz principal.
D = Vocals-Lead: voz principal + posible fuga o residuo de backings.
E = Vocals-Full: voz completa.

La distinción entre A y B es importante: una instrumental que conserva backings no equivale a una instrumental sin contaminación vocal.

Derivaciones SDV:

SDV1 = M - B

SDV2 = M - A + C

Derivaciones SDI:

SDI1 = M - E

SDI2 = M - C - D

Relaciones ideales de referencia:

M = A + D

A = B + C

E = C + D

Si estas relaciones se cumplieran exactamente:

SDV1 = SDV2 = E

SDI1 = SDI2 = B

Estas igualdades son referencias matemáticas para estudiar el comportamiento de los stems. No constituyen garantías de reconstrucción exacta en las separaciones reales.

Nota sobre nomenclatura:

Los nombres A, B, C, D y E son identificadores de trabajo utilizados para explicar las relaciones algebraicas.

Los nombres exactos de los stems tal como aparecen en las opciones de MVSEP se registrarán al comenzar las pruebas correspondientes, utilizando la información visual proporcionada por el usuario.

Esta confirmación no constituye un bloqueo para la investigación documental de familias arquitectónicas complementarias.

### 16.4 Discrepancias entre derivaciones

Para ambas familias se propone estudiar las diferencias entre las rutas alternativas:

Delta_SDV = SDV1 - SDV2

Delta_SDI = SDI1 - SDI2

Estas discrepancias pueden servir inicialmente como indicadores de desacuerdo entre derivaciones.

Se estudiará su comportamiento por:

- Canal izquierdo y derecho.
- Ventanas temporales.
- Bandas de frecuencia.
- Regiones con voz principal.
- Coros y armonías.
- Colas de reverberación.
- Transitorios y pasajes instrumentales.

Precaución: las derivaciones comparten la mezcla original y varios stems. Por tanto, sus errores no pueden considerarse independientes ni decorrelacionados por defecto.

Una discrepancia pequeña tampoco demuestra que ambas derivaciones sean correctas.

Solo después de contrastarlas con referencias y resultados reales podrá determinarse si estas diferencias sirven para identificar zonas problemáticas o estimar algún tipo de confianza local.

No se deben promediar automáticamente las derivaciones ni tratarlas como votos independientes.

### 16.5 Hipótesis de aprovechamiento

Una misma ejecución de Reverb Removal o MVSEP Karaoke podría proporcionar material suficiente para obtener dos derivaciones alternativas de SDV y dos de SDI sin consumir ejecuciones adicionales del modelo.

Esta posibilidad merece estudiarse porque permitiría:

1. Comparar dos rutas algebraicas para obtener SDV.
2. Comparar dos rutas algebraicas para obtener SDI.
3. Identificar diferencias entre los resultados.
4. Estudiar qué tipos de contenido aparecen en las discrepancias.
5. Determinar si alguna ruta conserva mejor la información musical deseada.

Esta hipótesis no significa que todas las derivaciones sean útiles ni que las dos rutas tengan la misma calidad.

### 16.6 Precauciones de interpretación

- No asumir que un stem llamado Reverb contiene exclusivamente reverberación vocal.
- No asumir que Restored equivale a la mezcla original menos una reverberación perfectamente aislada.
- No asumir que Vocals-Full es exactamente la suma de Vocals-Back y Vocals-Lead.
- No asumir que la instrumental de Karaoke está libre de coros o fugas vocales.
- No asumir que una resta recupera exclusivamente el componente que su nombre sugiere.
- No forzar identidades mediante modificaciones de ganancia, fase o alineación sin evidencia de un problema concreto.
- No considerar el residual como basura automáticamente: puede contener información musical, espacial o vocal que merezca conservarse.

Las operaciones se realizarán respetando las condiciones operativas ya resueltas en la sección 14. No se reabrirán comprobaciones generales de preparación o alineación de archivos.

Profundidad de bits y procesamiento:

La profundidad de bits de los archivos descargados podrá variar.

Las operaciones algebraicas se realizarán en representación flotante para evitar cuantizaciones intermedias adicionales.

La representación flotante no recupera información perdida durante una cuantización anterior. Por tanto, la precisión efectiva de los resultados también dependerá de la profundidad de bits de los stems de origen.

### 16.7 Criterio de evaluación

Las derivaciones deberán evaluarse principalmente por su resultado perceptual.

Para SDV:

- Naturalidad vocal.
- Fidelidad tímbrica.
- Respiraciones y detalles sutiles.
- Conservación de reverberación y colas originales.
- Coros y dobles deliberados.
- Ausencia de artefactos destructivos.

Para SDI:

- Reducción de contaminación vocal.
- Conservación de instrumentos.
- Integridad de ataques y transitorios.
- Conservación de colas y espacialidad.
- Ausencia de pérdidas musicales importantes.

La reconstrucción matemática exacta de la mezcla no será el objetivo principal si entra en conflicto con la naturalidad de SDV o la integridad musical de SDI.

Estado final de este apartado: material exploratorio conservado para orientar la investigación y las futuras pruebas. Ninguna fórmula queda aprobada como cadena definitiva.


## Bloque 4 — Orden de trabajo para el nuevo proyecto

## 17. ORDEN DE TRABAJO PARA LA CONTINUIDAD

El nuevo proyecto comenzará desde las decisiones y condiciones documentadas en este archivo.

### Etapa 1 — Investigación de familias complementarias

Investigar qué familias arquitectónicas diferentes pueden complementar:

- Reverb Removal en la obtención de SDV.
- MVSEP Karaoke en la obtención de SDI.

La investigación debe centrarse en la utilidad real de cada familia para los objetivos perceptuales establecidos.

### Etapa 2 — Selección de candidatos

Seleccionar un conjunto reducido de modelos o familias que justifiquen una futura comparación.

No acumular modelos por cantidad ni por popularidad.

### Etapa 3 — Diseño de las derivaciones

Estudiar cómo aprovechar los stems de las dos familias base y las posibles aportaciones complementarias.

Considerar las igualdades de stems de la sección 16 como hipótesis de trabajo.

### Etapa 4 — Pruebas con audio real

Cuando exista una propuesta suficientemente definida y el usuario autorice las pruebas:

- Comparar las derivaciones SDV.
- Comparar las derivaciones SDI.
- Evaluar los resultados auditivamente.
- Registrar artefactos, pérdidas, contaminación y ventajas perceptuales.
- No declarar ganadores basándose exclusivamente en métricas automáticas.

### Etapa 5 — Desarrollo de la solución

Solo después de disponer de resultados suficientes se decidirá la arquitectura del procedimiento definitivo.

La prioridad es conseguir una solución funcional que preserve la naturalidad vocal y la integridad instrumental, sin prolongar innecesariamente la investigación documental.

### Autoridad y responsabilidades

Cris: dirección técnica, investigación, decisiones de diseño propuestas y auditoría.

Alice AI: investigación documental y técnica, análisis de arquitecturas y preparación de material de referencia.

CodeRabbit y Arena.ai: implementación y pruebas cuando se les asigne una tarea concreta y exista autorización.

Usuario: autoridad final, aprobación de pruebas y validación auditiva.

Cris no escribirá, modificará ni publicará directamente en GitHub.

## 18. REFERENCIAS DE INVESTIGACIÓN PREVIAS

Los siguientes documentos constituyen antecedentes documentales de esta línea de investigación y deben conservarse como referencias independientes del archivo maestro.

### 18.1 Informe de modelos complementarios

Archivo:
INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md

Autoría: Alice AI.
Fecha: 19-12-2026.
Estado: informe exploratorio corregido.

Contenido:
- Familias y modelos candidatos para SDV y SDI.
- Diferencias entre arquitecturas y variantes metodológicas.
- Reverb Removal y MVSEP Karaoke.
- Modelos especializados y posibles aplicaciones.
- Estrategias exploratorias de complementariedad.
- Limitaciones y cuestiones pendientes de pruebas auditivas.

Este informe no constituye una selección definitiva de modelos ni una arquitectura aprobada.

### 18.2 Adenda de correcciones técnicas

Archivo:
ADENDA_CORRECCIONES_TECNICAS_V1.md

Autoría: Alice AI.
Fecha: 19-12-2026.
Estado: revisión documental correctiva.

Contenido:
- Correcciones sobre alineación y validez algebraica.
- Aclaraciones sobre PolarFormer y PoPE.
- Disponibilidad y cuotas de MVSEP.
- Comparación documental BS-Roformer y Mel-Band Roformer.
- Cuantización WAV de 16 bits.
- Diversidad arquitectónica y complementariedad.
- Estado de evidencia de los modelos especializados.

La adenda complementa el informe V2. No constituye un diseño aprobado ni una autorización de implementación.

### 18.3 Disponibilidad documental

Los nombres anteriores identifican los documentos de referencia entregados por Alice. Para garantizar su disponibilidad en el nuevo proyecto, se recomienda adjuntar ambos archivos junto con el archivo maestro cuando estén disponibles.

No se debe asumir que un nuevo chat tendrá acceso automático a documentos que no hayan sido adjuntados.

### 18.4 Registro de decisiones

Fecha: 19-12-2026.
Decisión: establecer Reverb Removal como familia base para SDV y MVSEP Karaoke como familia base para SDI.
Autoridad: usuario, con dirección técnica de Cris.

Fecha: 19-12-2026.
Decisión: considerar resueltas las condiciones operativas de carga, compatibilidad, formato estéreo, frecuencia de muestreo y correspondencia temporal.
Autoridad: usuario.

Fecha: 19-12-2026.
Decisión: conservar las igualdades algebraicas de stems como material exploratorio para la investigación.
Autoridad: usuario.

Fecha: 19-12-2026.
Decisión: investigar familias arquitectónicas complementarias antes de seleccionar modelos definitivos.
Dirección técnica: Cris.
Autoridad final: usuario.