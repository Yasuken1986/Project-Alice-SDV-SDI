<!-- coderabbit-ai-generated:v1 -->

# Contrato de integración MATA–motores SDV/SDI V1

**Estado:** propuesta documental. Describe cómo conectar los motores a MATA, cómo interpretar lo que devuelve y cuándo abstenerse. No autoriza implementar el adaptador, ejecutar modelos, calibrar M2 ni evaluar canciones reales.

## 1. Estado de partida verificado

El contrato se publica en la rama de la tarea, cuyo HEAD de partida es `14a1779f791c67d44b11ea72c923b21a22f358db`. La referencia funcional de MATA es el árbol publicado en `coderabbit/mata-modulo5-diagnostico`, commit `388d51642af872d0581f1083eed7fccee206a8f1`. La rama documental no incorpora el código de las otras ramas.

| Módulo | Commit publicado de referencia | Padre directo | Archivo y contrato existente |
|---|---|---|---|
| M1 | [14a1779f791c67d44b11ea72c923b21a22f358db](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/14a1779f791c67d44b11ea72c923b21a22f358db) | `71d601b4cc26f6758048e8f3a53c58dc8bdab728` | `mata/streaming.py`: `read_audio(path, consume, ...)` entrega bloques L/R y un `Result` de lectura, con hash, geometría, cobertura y fallo si están disponibles. |
| M2 | [eef94578e4f7ad2c18679a026914b8a0fd372e99](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/eef94578e4f7ad2c18679a026914b8a0fd372e99) | `7563bfa29d71f829dc026b4b99a9dbb44435a79a` | `mata/correspondence.py`: `verify_correspondence(mix_path, output_path, ...)` devuelve `TemporalEvidence` con lecturas, método, lags e intervalos. Mantiene separados `status`, `synthetic_outcome` y `sample_exact_verified`. |
| M3 | [e9305350d9df9b59ae1ac1f5f0dd39a54586318f](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/e9305350d9df9b59ae1ac1f5f0dd39a54586318f) | `eef94578e4f7ad2c18679a026914b8a0fd372e99` | `mata/observers.py`: `analyze(path, config, ...)` devuelve `Analysis` con lectura M1, observaciones, progreso y causa de fallo. Prevé región `song` obligatoria y regiones adicionales. |
| M4 | [df6ef734ee00add772866002253b300881793a94](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/df6ef734ee00add772866002253b300881793a94) | `e9305350d9df9b59ae1ac1f5f0dd39a54586318f` | `mata/comparisons.py`: `compare(left, right, reference=...)` acepta objetos `Input` construidos con contexto, análisis, observación y evidencia temporal; devuelve `Comparison`. |
| M5 | [388d51642af872d0581f1083eed7fccee206a8f1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/388d51642af872d0581f1083eed7fccee206a8f1) | `df6ef734ee00add772866002253b300881793a94` | `mata/diagnostics.py`: `build_report(run_id, song_id, origin, sources, comparisons)` consolida registros existentes. `render_json` y `render_markdown` representan el mismo informe. |

El M1 original (`aa8d4c55d4e9cf5b83567ffe846bb1cd8a9a37e1`) precede a la ampliación de formatos y a la corrección publicada en la rama de la tarea. El M2 inicial (`682a228dc44d9c1863b2a896900ff45e9bd38338`) desciende de esa corrección; los cambios de cola, calibración, guardas y envolvente conducen a `eef9457`, padre directo de M3. Las cinco implementaciones y sus suites están presentes en el árbol M5.

Fuentes revisadas: [diseño técnico MATA V1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/docs/diseno_motores_adaptativos/DISENO_TECNICO_MATA_V1.md), [README MATA](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/README.md), [M4](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/COMPARACIONES.md) y [M5](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/DIAGNOSTICO.md). Para arquitectura: [diseño funcional V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/a5cd9cd17c24024d76bcf9fa71689962c19295fc/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.1.md), [diseño modular](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/4ee3f9d4b66b0ee77e9045b9b074c2ffe6bf5db4/docs/diseno_motores_adaptativos/DISENO_TECNICO_SISTEMA_MODULAR_SDV_SDI_V1.md), [propuesta de Fase 2](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/1b96cb1c7056dbf0a9aa1cfd1be54f7614a8522d/docs/diseno_motores_adaptativos/PROPUESTA_ANALISIS_ACUSTICO_Y_SELECCION_ADAPTATIVA_FASE_2.md), [informe de consensos V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/docs/integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) e [investigación de familias V3.1, §§5–6](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md).

### Diferencias entre diseño e implementación

- El §8 de MATA V1 habla de medidores sin seleccionar y validación pendiente. Es válido para calibración operativa y medidores futuros; no describe los observadores de M3 ya implementados y probados sintéticamente. True Peak, loudness/LRA, transitorios avanzados, fase/coherencia y resta de señales A/B/D no forman parte de M1–M5.
- MATA V1 §5 describe un control temporal previo a POST. En la integración inicial, un candidato con identidad válida puede medirse individualmente mediante M3 en su propia rejilla; la promoción de sus resultados a una comparación operativa sigue bloqueada sin M2 suficiente. Además, el `NO_COMPARABLE` genérico de diseño no sustituye al `ABSTAINED` que M4 usa para evidencia ausente o insuficiente.
- Los objetos `AnalysisRequest`, `ComparisonRequest` y `ManifestAdapter` de MATA V1 son conceptuales. M3 no representa por sí solo ejecución, modelo ni rama; M4 añade contexto, pero su resultado no retiene el tercer operando `reference`. El futuro adaptador debe conservarlo en el manifiesto. Los módulos llamados M1/M3 en el diseño **de motores** no corresponden a los módulos homónimos de MATA.
- La [implementación de Fase 2](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi) está en otra rama. Su `DecisionContext` consume otro tipo de `Comparison`, centrado en cobertura declarada, y la política exige revisión auditiva para considerar una alternativa. No es compatible directamente con M4. Su ambigüedad conocida entre `unknown` y `missing` para observaciones parciales no se corrige aquí ni sirve para acreditar cobertura completa.

## 2. Arquitectura y responsabilidades

```mermaid
flowchart LR
    C[Coordinador y manifiesto] -->|Mix y plan PRE| A[Adaptador propuesto]
    A -->|Evidencia PRE| C
    C --> V[Motor SDV]
    C --> I[Motor SDI]
    V -->|Candidatos SDV| C
    I -->|Candidatos SDI| C
    C -->|Plan POST y referencias| A
    A --> M[MATA M1 a M5]
    M --> A
    A -->|Evidencia por rama| C
    C -->|Vista SDV| V
    C -->|Vista SDI| I
```

Los motores aportan el catálogo y las versiones efectivamente ejecutadas, el Mix y los artefactos candidatos mediante referencias de solo lectura, su rama, semántica y procedencia declaradas, y las preguntas de análisis. Producir candidatos, aplicar políticas y decidir conservación, selección o abstención corresponde a los motores y al coordinador. MATA devuelve cobertura, lecturas, observaciones, evidencia temporal, comparaciones admitidas o sus motivos de rechazo y el diagnóstico. La salida de MATA no es audio ni una decisión.

El adaptador traduce solicitudes a contratos M1–M5, vincula resultados con su entrada, conserva los estados originales, clasifica la disponibilidad por propósito y entrega vistas separadas. El coordinador registra los artefactos y las decisiones finales. El adaptador no modifica audio, no repara salidas ni ejecuta MVSEP. MATA tampoco aplica normalización, ganancia, EQ, compresión o limitación, reinyecta residuos ni reemplaza la escucha.

## 3. Entradas y salidas propuestas

Los nombres de esta sección designan estructuras futuras, no interfaces ya publicadas. Los contratos de los módulos son los de §1.

| Estructura | Contenido mínimo |
|---|---|
| `RunManifest` | `schema_version`, `run_id` único, `song_id` estable, origen y propósito de la ejecución, `mix_source_id`, revisiones del código y catálogo, versión de reglas por rama, configuración efectiva y referencias a solicitudes, resultados y decisiones. Un reintento se identifica por separado y conserva su antecedente. |
| `SourceRef` | `source_id` inmutable para el artefacto en la ejecución, `song_id`, rol (`mix` o `candidate`), referencia de solo lectura resoluble por el coordinador y SHA-256 del archivo. Separar hash y geometría declarados de los observados, y marcar desconocidos como tales. Geometría: contenedor, codificación, frecuencia, orden de canales, longitud en frames y escala. El Mix original se identifica por rol y bytes; ni el nombre ni la ruta son prueba de identidad. |
| `CandidateRef` | `candidate_id` estable dentro de la ejecución y rama `SDV` o `SDI`; `source_id`, `mix_source_id`, función (base, complemento u otro rol registrado), componente devuelto y semántica declarada con estado y evidencia de confirmación. Registrar proveedor, identificador y versión efectiva del modelo, checkpoint o revisión identificable, configuración resuelta y su huella, ejecución de origen y artefactos padres. Crear otro ID si cambia el artefacto, incluso si se reutiliza el nombre. No inferir modelo ni rol de la ruta. |
| `AnalysisPlan` | `request_id`, etapa PRE/POST, `run_id`, referencias de fuente y Mix, rama o ámbito compartido, propósito (descripción, contraste contextual o contraste entre candidatos), requisitos de cobertura y métodos admitidos. Incluye regiones `[inicio, fin)` en frames con frecuencia y rejilla de origen, canales, versión, parámetros espectrales y parámetros temporales. Los parámetros no actúan como umbrales de calidad. |
| `ComparisonPlan` | `comparison_id`, rama, operación sobre observaciones, referencias izquierda/derecha y Mix explícito, región, canal, configuración, propósito y requisitos temporales. Las dos salidas deben compartir rama y semántica confirmada para contraste entre candidatos; Mix–candidato es contextual. El orden fija el signo de `delta` y el denominador de `ratio`. |
| `EvidenceBundle` | Referencias verificables a lecturas M1, observaciones M3 y progreso, pares M2 referidos al Mix, resultados M4 con sus solicitudes, e informe M5. Incluye cobertura de lectura, medición y comparación por separado; estado, motivo, limitaciones, hash y versión de cada fuente o registro cuando se conozcan. Entregar también los requisitos pendientes y los casos sin resultado. |
| `BranchEvidenceView` / `DecisionRecord` | Vista filtrada por rama con PRE compartido, evidencia POST pertinente y limitaciones. Registro externo del motor con versión de regla, candidatos considerados, decisión o abstención, motivos, referencias a evidencia exacta y revisión auditiva pertinente. La vista no contiene ganadores ni dicta una decisión. |

Los campos desconocidos van con valor ausente y motivo, nunca con cero ni con un identificador inventado. La versión y configuración de una observación deben permitir reconstruir escala y unidades; una petición que no pueda expresarse con M1–M5 se registra como capacidad pendiente. Los registros sintéticos se separan de los operativos por propósito y origen, en almacenamiento y en el consumo.

## 4. Flujo PRE/POST y uso de M1–M5

1. **Recibir y registrar el Mix.** Fijar su referencia inmutable, verificar que pertenece a la ejecución y declarar el plan PRE antes de usar medidas. Solicitar M3; su resultado incluye la lectura M1, por lo que no se requiere una lectura M1 separada de rutina. Si falla el completo de canción, conservar detalle y bloquear su uso como evidencia operativa.
2. **Entregar PRE como descripción compartida.** M3 mide lo que tiene implementado (nivel, energía, DC, estéreo y espectro/bandas) en la canción y regiones solicitadas. PRE describe el Mix y orienta preguntas por rama; por sí solo no demuestra fuga, reverberación, naturalidad ni indica qué modelo ejecutar.
3. **Registrar los candidatos producidos por cada motor.** Mantener las bases de referencia y respaldo definidas por el diseño: MVSEP Reverb Removal para SDV y MVSEP Karaoke para SDI. Son roles de catálogo, no nombres definitivos de archivos, variantes, checkpoints ni carpetas. Los complementos y su generación se rigen por políticas externas. Registrar cada salida con su semántica y procedencia reales.
4. **Tomar evidencia POST.** Solicitar a M3 el análisis individual de cada fuente y a M2 la correspondencia de cada par Mix–candidato cuando el plan la necesite. Conservar las coordenadas propias del archivo y asociarlas a las del Mix solo cuando la evidencia lo permita. Un POST descriptivo sigue disponible si M3 es completo aunque M2 se abstenga; no promueve a comparación operativa. Comparar políticas distintas de ventanas o bandas exige volver a solicitar mediciones compatibles, no reinterpretar las existentes.
5. **Comparar observaciones cuando corresponda.** Con análisis completos, contexto suficiente y observaciones identificadas, formar los `Input` de M4, incluido el `reference` del Mix, y conservar lo que devuelva. Si falta un operando que M4 necesita, conservar la solicitud sin resultado y explicar el requisito faltante; no fabricar un `Comparison`. Comparaciones entre candidatos necesitan que ambos se vinculen al mismo Mix y satisfagan cobertura, semántica, geometría, método, escala, canal, configuración y región. `delta = derecha − izquierda`; el cociente solo existe cuando lo permite la métrica y el denominador. Diferir potencias no calcula el espectro de una diferencia de señales. Ni lag cero de envolvente ni identidad parcial habilitan resta muestra a muestra, A/B/D o fusión S06.
6. **Consolidar y entregar.** M5 toma `SourceEvidence` y el mapa de solicitudes de comparación con resultados existentes o `None`. Conserva observaciones, estados y vínculos; no llama a M1–M4. El coordinador entrega a cada motor su vista, incluida la limitación de cualquier comparación requerida que no esté disponible, y registra por separado la escucha y la decisión. Se puede emitir un corte PRE con comparaciones aún no solicitadas; no se presenta como POST completo.

**Reutilización:** incluir en la clave de evidencia la identidad efectiva del archivo, método y revisión, plan y configuración, región/soporte, escala y canales. Para M2 añadir ambos hashes, versión, parámetros y referencia de calibración; para M4 añadir los operandos ordenados, Mix, propósito y dependencias de evidencia. Reusar únicamente resultados completos con procedencia y claves compatibles; un cambio de bytes, región o parámetros invalida la reutilización correspondiente. Registrar la lectura interna de M3 o M2 con su propio alcance. Las APIs actuales de M2 y M3 pueden leer los mismos archivos por separado; no ofrecen una interfaz compartida para reutilizar bloques entre ambos. La primera integración evita invocaciones redundantes, sin eliminar las lecturas internas requeridas para integridad.

## 5. Vistas de evidencia y objetivos por rama

| Rama | Objetivos perceptuales que debe preservar la estrategia | Qué evidencia puede aportar MATA |
|---|---|---|
| SDV | Naturalidad; timbre y carácter vocal; respiraciones y articulación; emoción y expresividad; reverberación y colas originales; detalle estéreo y espacialidad; baja contaminación instrumental. | Nivel, bandas y L/R o M/S para ubicar cambios en pasajes y orientar la escucha de timbre, colas, respiración y espacio. Cambios de nivel o banda no identifican pérdida de emoción, reverb ni contaminación. |
| SDI | Reducir contaminación vocal y selectivamente la reverberación vocal; preservar cuerpo, timbre, ataques, transitorios y colas instrumentales; conservar estéreo y espacialidad. | Nivel, energía por bandas y relaciones estéreo para orientar escucha de cuerpo, fuga y espacio. Las diferencias no distinguen voz, reverb vocal o detalle instrumental; ataques y transitorios requieren escucha u observadores posteriores. |

La reverberación vocal que se busca preservar en SDV puede ser contaminación a reducir en SDI. No hay puntuación común ni transferencia de una decisión entre ramas. Cuando falte evidencia, la estrategia puede conservar su base íntegra si es válida, pedir escucha adicional o abstenerse; no debe usar el informe para reemplazar la base automáticamente. La escucha futura registra candidato y hash, pasajes, condiciones, revisor, criterios por rama y límites. Cubrir toda la canción mediante mediciones no significa haberla escuchado ni valida una mejora perceptual.

## 6. Adaptador, estados y trazabilidad

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:68b10d58297962cf28e39773da55e2016fb1aa6f85779d6dd279ff68fbaaa91e -->

### Interfaces conceptuales del adaptador

| Solicitud | Entrada | Salida |
|---|---|---|
| Registrar ejecución y fuentes | Manifiesto inicial, referencia de solo lectura al Mix y, conforme estén disponibles, referencias de candidatos. | IDs y versión del manifiesto, validaciones de identidad y procedencia, o motivos de rechazo. No registra una fuente dudosa como confirmada. |
| Solicitar análisis | Plan PRE o POST con fuentes registradas, alcance y métodos. | Identificador de solicitud y referencia al resultado o a su diagnóstico. Para POST, incluye el resultado de M2 cuando se haya solicitado. |
| Solicitar comparación | Plan de comparación con dos observaciones registradas, Mix y evidencia requerida. | Resultado M4 o solicitud pendiente con motivo; conserva el orden de operandos. |
| Consultar o cerrar evidencia | Ejecución, rama y revisión deseada. | Vista SDV/SDI y referencia a la instantánea M5, con requisitos pendientes y estados por módulo. Cerrar el informe no cierra ni congela salidas de audio. |

El adaptador traduce entre esquemas y objetos publicados. Entrega resultados tipados y referencias versionadas; no exige que los motores importen dataclasses privadas o conviertan directamente M4 al `Comparison` de Fase 2. Una versión de interfaz no reconocida se registra y bloquea su interpretación operativa.

<!-- /coderabbit-ai-generated:v1 -->

| Nivel | Estado nativo y tratamiento |
|---|---|
| M1 | `complete` habilita verificar requisitos de lectura, no demuestra semántica ni alineación. `incomplete`, `interrupted`, `failed`, `unknown` conservan progreso, causa y coordenadas disponibles. Capturar `ReadFailure.result` y `ReadInterrupted.result` cuando corresponda. |
| M2 | `not_verified` e `insufficient` son resultados distintos; conservar motivo, regiones, cobertura y lecturas subyacentes. En la versión publicada, la ruta normal no emite `verified` operacional; `synthetic_outcome` nunca lo sustituye. |
| M3 | `OK`, `PARCIAL`, `ERROR`, `NO_DISPONIBLE` y `NO_APLICABLE` según el registro. Una lectura completa en silencio cuenta como cobertura; un cociente indefinido no es cero. Fallo en una medición obligatoria o cobertura insuficiente impide entregar resultados como análisis operativo completo. |
| M4 | `COMPARABLE` solo para su ámbito; `NO_COMPARABLE` por incompatibilidad, `ABSTAINED` por insuficiencia y `FAILED` por fallo. No admite un estado comparable parcial. Un registro M4 ausente tampoco es un estado M4: se conserva el intento en el manifiesto. |
| M5 | `complete`, `incomplete`, `failed` describen el informe; no autorizan operación ni miden calidad. Una simulación contractual puede tener informe completo y aun así quedar excluida del uso operativo. Un informe incompleto conserva evidencia válida dentro de su ámbito sin volverla conclusión global. |

**Fallos y reintentos:** asociar cada error a ejecución, solicitud, fuente, módulo, causa y alcance conocido; si faltan frames no inventar límites. Una inconsistencia que M4 o M5 rechace se registra como error del adaptador con referencias al material recibido, sin sustituir estados nativos. No remuestrear, rellenar huecos ni desplazar señales para pasar un control. Los intentos nuevos conservan la evidencia anterior y no reescriben un cierre. Un fallo en candidato SDV no invalida por sí solo la evidencia SDI; un fallo del Mix o de una dependencia compartida bloquea lo que dependa de ella.

**Cadena de trazabilidad:** decisión → vista y prioridades de rama → informe M5 y solicitud → comparación M4 (o motivo de que no exista) → observaciones M3 con hashes, métodos y región → cobertura M1 y par temporal M2 → Mix, candidatos, configuración, revisiones y ejecución de origen. Persistir el identificador del Mix usado por M4 aunque `Comparison` no lo incluya como tercer operando. Conservar las referencias M5 a fuente e índice de observación dentro de la revisión del informe correspondiente. Registrar por separado los intervalos leídos, medidos, comparados y escuchados. Solo un componente autorizado confirma metadatos declarados.

## 7. Dependencias, límites y decisiones pendientes

- La primera conexión técnica solo requiere acceso de lectura a artefactos registrados, una revisión compatible de M1–M5 y un manifiesto versionado. M1 admite WAV y FLAC en los formatos ya documentados, a 44.100 Hz y dos canales; FLAC depende de SoundFile/libsndfile y M3 de NumPy. No se añade una dependencia en este diseño. El formato de entrega WAV float32, 44.100 Hz, estéreo pertenece al contrato de motores, no a una conversión que MATA deba efectuar.
- **M2 es funcional y tiene pruebas sintéticas; falta calibración real suficiente y autorizada.** Conectar el adaptador admite POST individual, diagnóstico y abstenciones sin esperar esa línea de trabajo. La experimentación sintética y las simulaciones contractuales se identifican como tales. Las pruebas simuladas pueden ejercitar un consumidor futuro en su propio entorno; no se modifican registros productivos ni se fabrican estados `VERIFIED` para desbloquear M4. La comparación operativa futura exige evidencia adecuada a la operación y al intervalo.
- Pendientes: elegir frontera de transporte y almacenamiento del adaptador, esquema de IDs y serialización versionada, política de retención y acceso, catálogo inicial con semánticas confirmadas y reglas respaldadas por escucha, y presupuesto de reutilización. También quedan por definir la compatibilidad con Fase 2, la calibración real de M2 y, por separado, cualquier verificación muestra a muestra que requiera una operación futura. No se incorporan umbrales, rutas ni nombres de versiones de modelos a partir de ejemplos.

## 8. Criterios de aceptación de una implementación futura

1. Un caso sintético con Mix y candidatos de ambas ramas conserva identidad, parentesco, hashes observados y configuración desde la solicitud hasta la decisión registrada, con un PRE compartido y un POST por artefacto requerido.
2. Un M2 `insufficient` permite análisis individual y diagnóstico; M4 conserva su abstención. Cambiar únicamente `synthetic_outcome` nunca autoriza una operación. No hay ruta de evidencia sintética o simulada a selección operativa.
3. Incompatibilidad semántica, de región, frecuencia, canal, hash, versión o configuración bloquea la comparación con motivo verificable. Pruebas de interrupción o medición obligatoria incompleta conservan causa e intervalos disponibles y no permiten presentar el análisis como completo.
4. Cada motor recibe solo sus candidatos, sus limitaciones y evidencia compartida pertinente. No hay ganador global, combinación automática o cambio de base derivado de una medida. La decisión registra escucha y abstenciones cuando corresponda.
5. Reutilizar una petición idéntica conserva referencias a la evidencia previa; cambiar bytes o configuración invalida las dependencias correspondientes. M5 se genera con resultados ya disponibles y su Markdown resume el mismo informe que el JSON.
6. Las comprobaciones de integración verifican que no se crean ni cambian archivos de audio, no se ejecutan modelos y la implementación de M1–M5 queda intacta. Los casos operativos y de escucha real requieren autorización posterior.
