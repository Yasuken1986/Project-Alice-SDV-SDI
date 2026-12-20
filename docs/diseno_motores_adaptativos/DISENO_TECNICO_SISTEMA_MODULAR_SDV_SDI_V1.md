<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a6631b0414d0507a09d6332534f6323e5d4ad224039ce1071865cbe911cd9a7f -->

# Diseño técnico del sistema modular de motores adaptativos SDV-SDI

**Estado:** propuesta documental para auditoría de Cris y aprobación de Will. Los contratos siguientes describen un sistema futuro; no autorizan desarrollo, inferencia ni pruebas.

**Referencias normativas:** [Diseño funcional V1.1, commit a5cd9cd](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/a5cd9cd17c24024d76bcf9fa71689962c19295fc/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.1.md) y [especificación de integración V1.1, commit bc80ee4](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/bc80ee48a3850789ce78d53aedda051fcf626391/docs/integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md). Este encargo añade **44,1 kHz y dos canales estéreo** al contrato WAV float32 de entrega, conservando la inmutabilidad y el orden de cierre y limpieza de V1.1. El diseño es independiente de MQR y de las seis investigaciones del proyecto anterior. El análisis local se plantea por bloques, sin Librosa; los separadores pueden ejecutarse mediante adaptadores de proveedores o entornos de cómputo apropiados cuando se autorice la implementación.

## 1. Arquitectura y cartera de rutas

Un coordinador por canción comparte la lectura de la mezcla, el perfil acústico y el registro. Tiene **dos selectores independientes**: SDV (M4) y SDI (M5). Cada selector consulta su vista del catálogo, decide su ruta y mantiene su propio respaldo. Pueden compartir una ejecución de un proveedor si produce ambos stems de semántica verificada, pero cada stem se evalúa y selecciona por separado; una decisión jamás se deriva del complemento de la otra.

El **modelo** identifica al separador y checkpoint concretos; el **adaptador** conoce cómo obtener e interpretar sus salidas; la **ruta** es una receta declarativa para un objetivo. Una ruta identifica su versión, objetivo, condiciones y exclusiones, adaptadores y candidatos admitidos, presupuesto autorizado, regla y evidencia aplicables, y alternativa de respaldo. El registro de rutas es ampliable: agregar un modelo no cambia los selectores ni activa una regla automáticamente. No hay un total fijo de motores ni una cantidad mínima de modelos para todas las canciones.

| Ruta | Qué produce | Condición de uso |
|---|---|---|
| **Base directa** | Un candidato del objetivo, sin combinaciones. | Cobertura insuficiente, conflicto, alternativa no disponible o fallo de la alternativa. SDV: MVSEP Reverb Removal. SDI: MVSEP Karaoke. |
| **Selección individual por regla** | Una salida íntegra del checkpoint indicado. | Regla aprobada y validada para el perfil, candidato y objetivo. Puede bastar una sola ejecución si la regla no exige contraste. |
| **Comparación con elección individual** | Una salida íntegra de entre los candidatos obtenidos. | Regla que requiere contraste, o revisión expresa dentro del presupuesto. Sin decisión sustentada se conserva la base válida. |
| **Combinación controlada** | Una candidata intermedia; la selección individual queda disponible. | Complemento habilitado, evidencia de beneficio para el problema y compuerta S06 aprobada. Si se rechaza, se recupera la elección individual. |
| **Secciones** | Propuesta futura de rutas distintas para pasajes de la misma canción. | Solo tras demostrar una limitación concreta de la ruta global y validar las transiciones. |

```mermaid
flowchart TD
    X["Mezcla original"] --> P["Perfil acústico global y pasajes observados"]
    P --> V["Selector SDV: naturalidad y conservación"]
    P --> I["Selector SDI: limpieza con protección instrumental"]
    K["Catálogo, reglas y evidencia versionados"] --> V
    K --> I
    V --> Y["Elección SDV; representación de entrega"]
    I --> Z["Elección SDI; representación de entrega"]
    Y --> F["Verificar ambos WAV y congelar"]
    Z --> F
    F --> Q{"¿Corresponde residual?"}
    Q -->|Sí| R["Diagnóstico sobre los finales congelados"]
    Q -->|No| L["Registrar y verificar lo que se conserva"]
    R --> L
    L --> C["Limpiar temporales propios y confirmar"]
```

### Contratos entre componentes

| Componente | Entrada → salida | Límite |
|---|---|---|
| Caracterización (M2) | Mezcla → perfil global y pasajes con descriptores, incertidumbre y versión de análisis. | No elige modelos. Un indicio local no activa cambios de ruta dentro de una canción. |
| Catálogo y adaptadores | Identidad del checkpoint, disponibilidad y parámetros → salidas declaradas y procedencia. | La descripción del proveedor no sustituye la verificación de la salida real. Si el servicio no expone el checkpoint, se registra la incógnita y no se reutiliza evidencia específica de otra versión. |
| Validación individual (M1) | Cada candidato → comprobación de procedencia, integridad, legibilidad, representación y semántica declarada. | La validez individual permite considerar el candidato para selección individual, pero no implica aprobación de S06. |
| Compatibilidad (S06) | Conjunto de candidatos y operación concreta → veredicto de compatibilidad A/B/C para esa combinación, con los controles de fase de M3. | Un candidato válido puede seleccionarse por separado aunque no sea compatible con otro para fusionar. A/B/C no clasifica la calidad del candidato. |
| Observación (M3/S04) | Candidatos comparables → alertas diagnósticas de acuerdo y desacuerdo. | Los diagnósticos no sustituyen la decisión de compatibilidad ni determinan la calidad. |
| Selectores (M4, M5) | Perfil, candidatos disponibles, reglas y evidencia → estado, elección íntegra, alternativas y motivos. | Ninguna señal del otro selector ni un residual posterior puede cambiar la decisión. |
| Fusión (M6) | Candidatos elegibles, parámetros y propósito → intermedio con procedencia o rechazo. | Sin acceso de escritura a originales ni a finales congelados. |
| Cierre, bitácora y diagnóstico (M8, M9) | Elecciones y procedencia → entregables congelados, residual opcional y registro pequeño verificado. | La limpieza solo recibe temporales identificados de la ejecución y solo se habilita tras los controles de §7. |

Cada **candidato** registra el objetivo, modelo y checkpoint observado, versión del adaptador, entrada y parámetros de separación, stem y semántica, representación, cabecera comprobada y huella del artefacto. Una derivación tiene su propia identidad y referencia a los padres. La **decisión** registra objetivo, versión del perfil y regla, evidencia aplicada, rutas descartadas con motivos, incertidumbre, elección íntegra, estado de fusión y respaldo. Una **ejecución** conserva versiones del catálogo y de las políticas, identidades de la entrada y los finales, resultados de verificación y limpieza, y las referencias de evaluación. Estos son contratos de datos; la forma exacta del esquema se decidirá antes del desarrollo.

## 2. Catálogo ampliable y evidencia

La unidad de alta es el **checkpoint exacto y su modo de salida**. Dos modos de un mismo proveedor pueden producir stems con significado distinto; dos checkpoints emparentados no cuentan automáticamente como fuentes de información independientes.

| Campo | Qué registrar |
|---|---|
| Identidad y disponibilidad | ID estable, proveedor, nombre exacto, checkpoint explícito o desconocido, revisión, adaptador y disponibilidad. Separar ID de catálogo de nombres de archivo. |
| Familia y relaciones | Familia arquitectónica, parentesco conocido, datos de entrenamiento compartidos cuando consten y diversidad desconocida si falta evidencia. |
| Objetivo y salidas | Objetivos admisibles, stem real, alcance de voz principal, coros y reverberación, canales, frecuencia, dominio y disponibilidad de máscaras nativas. |
| Capacidades y límites | Perfiles observados, fallos conocidos, latencia o coste, restricciones del proveedor y requisitos de recursos. Las estimaciones se distinguen de valores medidos. |
| Compatibilidad | Declaraciones por par o grupo y por operación, con representación requerida y exclusiones semánticas. Es información previa; S06 verifica la compatibilidad real del conjunto para la operación propuesta. |
| Evidencia | Fuente, fecha, checkpoint y parámetros, corpus o perfil, protocolo y alcance, observaciones técnicas y auditivas, y confianza justificada por procedencia y cobertura. Sin puntuación universal. |
| Estado de uso | Referencia/respaldo, candidato a estudiar o alternativa aprobada para un perfil. Si cambia el checkpoint, el modo, el selector o un parámetro relevante, se revisa la evidencia antes de heredar su cobertura. |

Las entradas iniciales son MVSEP Reverb Removal para SDV y MVSEP Karaoke para SDI como referencias y respaldo. Su identidad exacta y semántica efectiva se verifican cuando estén disponibles; no se adjudican resultados auditivos ni capacidades basadas en el nombre. Familias de contraste citadas en la integración pueden proponerse para estudio; la evidencia de un checkpoint no se extiende a toda la familia.

## 3. Perfil acústico y prioridades independientes

El perfil Nivel 1 resume la canción con cobertura y alertas por pasaje. Para cada observación se guarda qué se observó, en qué tramo, con qué versión y con qué incertidumbre. Se distinguen señal presente, ausencia sustentada y dato ambiguo o no disponible. La dinámica por bloques, energía por banda, estabilidad estéreo, persistencia después de eventos, densidad y ataques son indicios; se pueden contrastar con candidatos cuando estén disponibles. El género se puede registrar como contexto, sin sustituir esos indicios ni activar una ruta por sí solo. Side no identifica reverberación ni una fuente determinada.

| Dificultad acústica — ejemplos, no reglas validadas | SDV: qué proteger | SDI: qué buscar sin perder música |
|---|---|---|
| Voz con aire, respiraciones o colas largas — balada acústica, pop espacioso | Conservar transiciones de frase, timbre y espacio; una cola tenue no debe confundirse con fuga. | Revisar restos vocales en pausas y evitar secar salas o colas instrumentales semejantes. |
| Coros, doblajes o capas vocales — coral, metal sinfónico, pop | Verificar si la salida conserva las voces requeridas. Un stem de voz principal puede omitir el coro. | Comprobar el sangrado de voz principal, coros y colas sin confundirlos con cuerdas o sintetizadores sostenidos. |
| Instrumentación densa o comprimida — rock, metal, electrónica, pop comercial | Proteger cuerpo vocal, articulación y ausencia de artefactos cuando la mezcla oculta detalles. | Conservar masa instrumental, ataques y estéreo. Menor energía sola no demuestra menos voz. |
| Ataques marcados o cambios dinámicos — batería, cuerdas pulsadas, electrónica | Verificar consonantes y detalles expresivos en tramos intensos y suaves. | Conservar ataques y decaimientos; comprobar tramos donde una limpieza agresiva borra información. |

Los indicadores y las reglas empiezan como hipótesis. Para promover una regla se registra su versión y objetivo, los predicados acústicos y cobertura, candidatos exactos, evidencia auditiva aplicable y condiciones de exclusión. Los umbrales y el tratamiento cuantitativo de las incertidumbres quedan pendientes de calibración. La misma canción puede activar rutas diferentes para SDV y SDI. Si un perfil es ambiguo o queda fuera de cobertura, se usa el respaldo; no se anuncia una elección óptima.

## 4. Selección por canción y estados de retorno

1. **Perfilar y consultar.** M2 describe la mezcla. Cada selector coteja las dificultades de su objetivo con las reglas aprobadas y consulta el catálogo para descartar rutas sin capacidad comprobada, con semántica inadecuada o fuera de presupuesto. La consulta no implica ejecutar separadores.
2. **Resolver la ruta.** Si coinciden varias reglas para la misma elección, registrar sus motivos. Si discrepan, aplicar solo una precedencia aprobada para el contexto; si no la hay, conservar la base válida y registrar conflicto. No desempatar con un promedio de métricas. Si no hay regla cubierta, el plan es base directa. Cada plan mantiene identificada la ruta de respaldo; puede obtenerla bajo demanda cuando la ruta aprobada permite un solo candidato y no requiere compararlo con la base.
3. **Obtener solo lo necesario.** Solicitar los candidatos que pide la ruta o su respaldo. Si una solicitud falla, su salida es inválida o la alternativa no cumple la condición documentada, pasar a la base válida y registrar la causa. No activar por ello rutas de mayor coste ni cambiar automáticamente el objetivo de la otra rama. Los límites de número de solicitudes, tiempo y espacio son políticas; no fijan la cantidad de motores de la cartera.
4. **Validar antes de comparar.** M1 verifica individualmente la procedencia, integridad, legibilidad, representación y semántica declarada de cada candidato. M3 calcula diagnósticos solo cuando hay candidatos comparables y evidencia suficiente para la comparación. Un único candidato deja el desacuerdo como no disponible. Una comparación incompatible se omite con motivo; un candidato válido todavía puede elegirse individualmente.
5. **Fijar una elección íntegra.** Emitir `SELECCION_UNICA` si una regla cubierta o una revisión autorizada justifica la elección. Emitir `FALLBACK_BASE` si la base válida resuelve una falta de evidencia, un conflicto o un fallo; si falta una salida válida respaldada por una decisión, emitir `REQUIERE_REVISION`. No cerrar la pareja de finales ni iniciar limpieza destructiva si una rama queda sin resultado. La otra rama conserva su decisión para revisión.
6. **Considerar fusión solo después.** Si se cumplen §6 y la política lo autoriza, registrar `FUSION_CANDIDATA` y mantener la elección íntegra hasta que la candidata supere la aceptación aplicable. Ante rechazo o evidencia insuficiente, recuperar esa elección. Ante incertidumbre no resuelta sobre la selección previa, sigue disponible el respaldo válido de la rama.
7. **Preparar y cerrar.** Las elecciones se materializan conforme al contrato de salida de §7. No se reajusta una rama para reducir el residual o compensar a la otra.

**Casos de decisión ilustrativos:** una balada puede usar solo la base de SDV si las colas son ambiguas y una alternativa individual de SDI si existe una regla validada para su perfil. En una producción con coros, desacuerdo sobre si el stem incluye voces de apoyo obliga a revisar su semántica antes de comparar; no se intenta corregir con un promedio. En un tema denso con un candidato instrumental que reduce energía pero borra ataques, la reducción de energía no justifica sustituir al candidato íntegro de respaldo.

## 5. Papel y etapa de las estrategias de integración

Las prioridades P0–P3 expresan orden o interés en la integración. No conceden permiso de implementación. M2 caracteriza; M8 registra; ninguno es un algoritmo S adicional. Las doce entradas de la tabla reflejan que S08 tiene dos ramas distintas.

| Estrategia | Función | Núcleo, complemento o etapa futura |
|---|---|---|
| S01 | Selección: base directa por objetivo. | Núcleo; referencia y respaldo, puede bastar por sí sola. |
| S02 | Selección: reglas interpretables, eligen candidato o proponen un conjunto. | Núcleo como contrato de selector y respaldo; alternativas automáticas solo con evidencia aplicable. |
| S03 | Combinación: pesos adaptativos auditables. | Complemento experimental desactivado; no selecciona por calidad ni habilita fusiones. |
| S04 | Diagnóstico: desacuerdo y cobertura global/local. | Capacidad del núcleo cuando hay candidatos comparables; sin audio de salida. |
| S05 | Diagnóstico, registro y evaluación: residual posterior al cierre. | Capacidad del núcleo; cálculo opcional y solo lectura de ambos finales. |
| S06 | Compatibilidad y seguridad: compuerta A/B/C para un conjunto y una operación de combinación concretos. | Capacidad del núcleo que se aplica a la operación propuesta. La validación individual corresponde a M1 y no aprueba una fusión. |
| S07 | Combinación: máscaras nativas o mapas compatibles. | Complemento opcional si existen representaciones nativas verificadas y comparables. |
| S08-A | Combinación lineal de representaciones complejas. | Complemento experimental, no predeterminado ni equivalente a Wiener. |
| S08-B | Estimación basada en Wiener/MWF. | Diferido; requiere especificación y autorización separadas. No bloquea el núcleo. |
| S09 | Combinación robusta: Huber o mediana geométrica compleja. | Complemento experimental, solo con tres o más candidatos comparables y diversidad documentada. |
| S10 | Decisión: independencia entre SDV y SDI. | Núcleo estructural: políticas, respaldo, aceptaciones y riesgos separados. |
| S11 | Adaptación temporal: ruta global y posible operación por secciones. | Nivel 1 en el núcleo; Nivel 2 diferido. Se excluye conmutación cuadro a cuadro en la etapa inicial. |

M8 vincula la caracterización, las observaciones, la compatibilidad, las decisiones y su evidencia con los artefactos y hashes. S04 y S05 alimentan la revisión; ninguno declara un ganador.

## 6. Compatibilidad y métodos de combinación

Primero se define por qué la operación podría mejorar un defecto concreto, qué propiedad acústica podría perjudicar y cuál es la elección individual de retorno. Superar M1 es un requisito previo, pero no aprueba la combinación: A/B/C describe la operación evaluada, no la calidad general de los candidatos. Para **ese conjunto y operación**, S06 comprueba semántica, dominio y representación, escala, retardo residual, polaridad, fase relativa y estabilidad local en tiempo y frecuencia. Una correlación alta o una coherencia de magnitud elevada no garantizan suma segura. La compatibilidad del catálogo no reemplaza la verificación con las salidas, ni habilita una combinación por sí sola.

- **A — Apto para fusión:** se satisfacen las condiciones para la operación propuesta; aún hace falta una decisión justificada.
- **B — Apto tras transformación intermedia:** se conserva el original y se prueba únicamente la derivación autorizada, con alcance, parámetros y procedencia explícitos. Se vuelven a comprobar todos los criterios S06; solo se opera si el nuevo estado es A. Si no se acredita A, se rechaza la fusión.
- **C — No apto para fusión:** incompatibilidad o incertidumbre no resuelta. Se usa la elección individual sustentada o el respaldo válido. No se combinan stems de voz seca y voz con reverberación, ni voz principal y voz con coros, como si significaran lo mismo.

**Orden de consideración de complementos, una vez autorizado:**

- **S07:** comprobar disponibilidad real de máscaras o mapas nativos, mezcla de referencia, rejilla y reconstrucción. El audio WAV de un proveedor no pasa a ser una máscara nativa por reconstruir un cociente espectral.
- **S08-A:** comparar una combinación lineal en dominio complejo solo sobre representaciones compatibles. Declarar el supuesto de reconstrucción, fase y continuidad. Un promedio directo de formas de onda no es la ruta predeterminada.
- **S03:** si el complemento admite pesos variables, registrar regla, entradas, escala, dominio, normalización y parámetros por objetivo. Los pesos controlan la operación, no representan calidad ni se calibran aquí. Evitar conmutaciones arbitrarias y rechazar pesos sin fundamento.
- **S09:** justificar al menos tres candidatos comparables y diversidad real; declarar STFT o representación elegida, geometría y distancia del estimador, dimensiones, política de continuidad y, en Huber, el parámetro pendiente de calibrar. Tres checkpoints relacionados no garantizan diversidad. La mediana geométrica de dos puntos distintos no es única. La combinación robusta puede conservar el sesgo común y atenuar detalles.
- **S08-B:** no diseñar un sustituto heurístico bajo el nombre Wiener. Solo reconsiderar con evidencia y un contrato separado de mezcla, estimación espectral, covarianzas espaciales, regularización, fase, reconstrucción y tratamiento de reverberación conforme a la integración. Nunca usarlo para forzar la suma de los finales.

En Nivel 2, una propuesta necesitaría cambios acústicos sostenidos, evidencia de que una ruta global no basta, candidatos por tramo y una política auditada de solapes y transiciones que preserve colas, ataques, timbre e imagen. Registrar qué secciones motivan el cambio; un indicador puntual o una frontera incierta no es suficiente.

## 7. Contrato de entrega, conservación y limpieza

La ruta de entradas se recibe del usuario cada ejecución. El motor usa su subcarpeta `Resultados_SDV-SDI`; si hay colisiones, se separan las ejecuciones en subdirectorios sin sobrescribir un resultado cerrado. Se usa el título de entrada sin extensión, adaptando solo caracteres inválidos, seguido de `_(SDV).wav`, `_(SDI).wav` o `_(Residual).wav`.

La entrega es **WAV float32, 44,1 kHz, estéreo**, incluido el residual cuando se guarde. Toda adaptación de frecuencia, canales o codificación necesaria para cumplir ese formato debe realizarse sobre un intermedio autorizado **antes de generar el archivo final**. Registrar el procedimiento, sus parámetros y la procedencia del intermedio. No duplicar una señal mono para presentarla como recuperación de espacialidad estéreo. Si la ruta no puede producir una representación estéreo válida sin inventar información espacial, no se declara apta para la entrega. No se convierte a PCM entero o formatos con pérdida ni se aplica normalización, ganancia, limitación o clipping al escribir los archivos. Se conservan los picos representables en float32. Después del cierre no se aplica transformación alguna a SDV ni SDI.

1. Generar ambos entregables según sus decisiones independientes, manteniendo las entradas, bases de la ejecución, candidatos y derivados en ámbitos separados.
2. Verificar existencia, lectura y codificación efectiva WAV float32, frecuencia y canales de ambos; una extensión `.wav` no acredita el contenido.
3. Cerrar y congelar los dos resultados verificados. Una revisión posterior genera una nueva ejecución y nunca sustituye los resultados ya cerrados.
4. Si corresponde, calcular `R = Mix - (SDV + SDI)` a partir de ambos resultados exactos y congelados y la mezcla original cuando la resta sea válida en la misma referencia temporal y de canales. Si no es computable, registrar el motivo; no corregir los finales para obtener un residual. Si se guarda, verificar su formato. El residual no se reinyecta ni es un objetivo de optimización.
5. Registrar resultados, parámetros, perfiles, modelos y checkpoints, estados A/B/C con derivaciones, incertidumbre, pesos y decisiones. Conservar procedencia y hashes SHA-256 de los resultados y de los artefactos utilizados según V1.1, aunque se retire su audio temporal.
6. Verificar el registro contra rutas, identidad, legibilidad y hashes de lo que debe quedar. Registrar si el residual se conservó, no correspondía o no era computable. Un resultado esperado que se generó mal no se trata como un diagnóstico omitido satisfactoriamente.
7. Eliminar solo temporales pesados inventariados de esta ejecución: máscaras, guías, representaciones, copias de candidatos y bases de trabajo prescindibles, intermedios de fusión y demás auxiliares. Los originales del usuario y los resultados de otras ejecuciones quedan fuera.
8. Confirmar que para la ejecución completada solo se conservan SDV, SDI, residual si se generó, y JSON o metadatos pequeños permitidos. Registrar si la limpieza quedó incompleta.

Si falla la generación, verificación, congelado o verificación del registro, el paso destructivo no se habilita. Se retienen los temporales necesarios para recuperar o revisar la ejecución. Un resultado menor en espacio o con residual más pequeño no justifica pérdida de información musical.

## 8. Evaluación, evidencia necesaria y orden de desarrollo

| Tipo de evidencia | Qué pregunta responde | Cómo se emplea |
|---|---|---|
| Evidencia técnica | ¿Son válidas la procedencia, representación, lectura y trazabilidad? | Rechaza salidas inválidas; no estima naturalidad. |
| Incertidumbre | ¿Qué regiones o decisiones merecen revisión y dónde falta evidencia? | S04 informa faltantes, discrepancias y posibles sesgos compartidos. El acuerdo no demuestra acierto y el desacuerdo no demuestra defecto. |
| Compatibilidad | ¿Puede aplicarse con sentido la operación entre candidatos concretos? | Resultado S06; aprobarlo no demuestra que la operación mejore la separación. |
| Evaluación de separación | ¿Hay indicios de fuga o pérdida, y en qué pasajes? | Comparar mediante indicadores pertinentes y referencias cuando existan; no convertir una métrica aislada en juez. S05 es diagnóstico, no criterio de minimización. |
| Evaluación auditiva | ¿La ruta mejora el objetivo sin dañar señales protegidas? | Escucha comparativa ciega por objetivo, con orden controlado, condiciones documentadas y bases y selecciones individuales como comparación. No alterar entregables para hacer la escucha. |

Para promover una ruta, separar casos usados para definir reglas de casos futuros usados para confirmar cobertura. Revisar canciones heterogéneas y pasajes críticos. Para SDV, anotar timbre, respiraciones, articulaciones, colas y artefactos. Para SDI, anotar voz principal, coros y reverberación vocal residual junto a ataques, cuerpo, colas e imagen instrumental. Registrar mejoras, perjuicios, desacuerdos de escucha y casos fuera de cobertura. Una regla solo se activa para su perfil y checkpoint si hay evidencia auditiva aplicable; una fusión se debe comparar también con la mejor elección individual sustentada para ese caso.

| Etapa propuesta | Resultado revisable antes de avanzar |
|---|---|
| 1. Núcleo de base y cierre | Catálogo mínimo y contratos de datos; dos rutas base independientes, registro, verificación, congelado y limpieza con recuperación. No requiere varios candidatos. |
| 2. Caracterización y decisión | Perfiles Nivel 1, diagnósticos S04 y compuerta de compatibilidad S06, reglas versionadas, trazas de respaldo y casos sin salida. Las reglas sin evidencia permanecen como propuestas. |
| 3. Alternativas acreditadas | Protocolo de escucha acordado, evidencia por checkpoint y perfil, activación acotada de rutas individuales o de contraste. |
| 4. Complementos | Comparar S07, S08-A y S09 cuando exista un caso concreto y sus requisitos. Incorporar S03 solo si se justifica y registra su contribución. Mantener la ruta individual. |
| 5. Extensiones | Examinar Nivel 2 solo con evidencia de insuficiencia del enfoque global. S08-B sigue una vía documental separada. |

**Decisiones abiertas:** umbrales y fiabilidad de indicios en mezclas reales; semántica y trazabilidad verificables de los checkpoints accesibles; disponibilidad de máscaras; presupuesto de tiempo y almacenamiento por perfil; comportamiento de candidatos con formatos distintos; diversidad efectiva y errores compartidos; protocolo de escucha, criterio de no perjuicio y cobertura de cada regla; y beneficio de combinar o adaptar por secciones frente a elegir un candidato íntegro. La auditoría de Cris y la aprobación de Will preceden cualquier implementación o evaluación con audio.

<!-- /coderabbit-ai-generated:v1 -->
