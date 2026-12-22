<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:107345d2519397ed3d5ae88c532c6d93ffa6c8f6ffca0e34dcc5fc83bc57f483 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:39d05b785c5a1dc382bdfbd6700a4932df135812321d2432ae0e965cbb4566e4 -->

# Diseño funcional de los motores adaptativos SDV y SDI — V1

**Estado:** referencia rectora para el diseño posterior de **Prueba B**, conforme a las decisiones aprobadas por el usuario. Los métodos concretos, sus configuraciones y la validación sonora siguen pendientes. Esta revisión es documental y no habilita ejecución.

## 1. Propósito y fuentes

El motor **SDV estima instrumental** (Î) y obtiene **SDV = Mix − Î**. El motor **SDI estima voz** (V̂) y obtiene **SDI = Mix − V̂**. Cada motor selecciona su propio operando para la misma mezcla original. Ninguno toma el resultado del otro como entrada obligatoria.

| Fuente | Uso en este diseño |
|---|---|
| [Auditoría de relaciones algebraicas V1.2](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/88c73f77a638af6e3e81df355a8cd05281e6d430/AUDITORIA_RELACIONES_ALGEBRAICAS_SDV_SDI_V1.2.md), §§2–5 y 7–9 | Semántica por familia, rutas algebraicas, compatibilidad y límites de las medias y los null tests. |
| [Contrato de integración MATA–motores V1](CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md), §§3–8 | PRE/POST, alcance de la evidencia, abstenciones, trazabilidad y separación de las ramas. |
| [Informe de integración de consensos V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md), §§5–11; investigaciones de [Alice](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md) y [Gemini](../investigacion_consensos_gemini/INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md) | Selección individual, desacuerdo, combinación opcional y límites de la adaptación regional. Las prioridades de investigación no son autorizaciones de ejecución. |
| [Maestro de continuidad v2.0](../SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md), §§14 y 16; [investigación de familias V3.1](../INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md), §§5–8 | Bases de cada rama, nomenclatura exploratoria, prioridades perceptuales y límites de los stems. |
| [Diseño funcional V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/a5cd9cd17c24024d76bcf9fa71689962c19295fc/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.1.md) y [diseño técnico modular](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/4ee3f9d4b66b0ee77e9045b9b074c2ffe6bf5db4/docs/diseno_motores_adaptativos/DISENO_TECNICO_SISTEMA_MODULAR_SDV_SDI_V1.md) | Bases estables, validez individual separada de S06, formato y política de cierre y retención. |

Los documentos fuente citados por la auditoría, `Relaciones en Reverb Removal.md` y `Sistema de Relaciones Algebraicas — Familia MVSEP Karaoke (Lead and Back Vocals).md`, no se localizaron en la raíz, bajo `docs/`, en el historial de las ramas disponibles ni en los adjuntos consultados. Se usan las relaciones recogidas en la auditoría y el maestro; queda pendiente contrastarlas con los originales y con el catálogo efectivo. Los nombres de stems de abajo son nomenclatura de trabajo, no un contrato de nombres de archivo ni de disponibilidad.

**Alcance:** esta revisión actualiza el [diseño anterior](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/6c4fd032da122b85eb2619ff50ca1a3616d797e8/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md) para Prueba B. S01 conserva la familia base como referencia y respaldo; en las rutas de resta, el motor parte del Mix y del componente estimado. **Prueba A permanece independiente e intocable:** código, parámetros, configuración, fórmulas, ejecución y resultados. Para B, la política de reutilizar evidencia sin repetir pruebas prevalece sobre las propuestas históricas de volver a medir; se conservan los contratos de autorización.

## 2. Arquitectura funcional

```mermaid
flowchart LR
    M[Mix original preparado por el usuario] --> P[PRE guardado compartido]
    M --> S[Motor SDV]
    M --> I[Motor SDI]
    C[Catálogo y salidas con procedencia] --> S
    C --> I
    P --> S
    P --> I
    S --> CS[Estimación individual o consenso SDV]
    I --> CI[Estimación individual o consenso SDI]
    CS -->|estima instrumental| V[SDV = Mix menos estimación instrumental]
    CI -->|estima voz| A[SDI = Mix menos estimación vocal]
    S <-->|evidencia SDV| T[Evidencia MATA]
    I <-->|evidencia SDI| T
    V --> F[Verificar y congelar finales]
    A --> F
    F --> R[Residual diagnóstico si es computable]
```

- **Coordinador y catálogo:** registran el Mix exacto, artefactos, procedencia, semánticas, disponibilidad, presupuesto autorizado y dependencias. Una ejecución de una familia puede suministrar stems a ambas ramas; eso no acopla las decisiones ni obliga a ejecutar ambas familias para todas las canciones.
- **Constructor de rutas:** declara o deriva una estimación sobre artefactos de solo lectura. Cada operación interna y la resta final conservan su comprobación de admisibilidad mediante la evidencia existente. La validez individual de un archivo no acredita compatibilidad ni calidad.
- **Selectores adaptativos:** cada rama determina qué estrategia, entradas y configuración propone. Puede recomendar un candidato para revisión, presentar alternativas o abstenerse. SDV y SDI mantienen modelos, soportes, pesos y métodos propios.
- **Motor de consensos y fusión:** combina estimaciones, máscaras o guías como operación intermedia con una justificación matemática, alcance, condiciones de rechazo y respaldo individual. Su presencia en la arquitectura está aprobada; cada método se habilitará por separado. Ningún resultado cerrado vuelve al motor de fusión.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:05a2ce268a072da0781d96e610a87fa766e0b0eb23929d4980873f56ddb1fe67 -->

- **Bases y soporte:** MVSEP Reverb Removal es la referencia principal de SDV y MVSEP Karaoke es la referencia principal de SDI. La ruta individual correspondiente debe permanecer disponible como respaldo técnico, sujeta a su admisibilidad y autorización. El selector adaptativo no puede desplazar estas bases por una puntuación automática; ninguna métrica automática puede declarar superioridad acústica. La aceptación sonora definitiva corresponde al usuario. BS-Roformer, Mel-Band RoFormer, BS-PolarFormer y SubRoformer pueden aportar evidencia o estimaciones complementarias según su stem y procedencia. Su presencia, número o parecido no desplazan la base automáticamente ni cuentan como votos independientes.

<!-- /coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5e8cf32c2b0e7e50f941891f79094135b162d8e1c37e6a96b5e37492b361016a -->

- **MATA y su adaptador:** se reutilizan observaciones y comparaciones guardadas. MATA no selecciona, corrige, renderiza ni sobrescribe audio. Librosa queda excluida de las dependencias y la implementación de Prueba B, también cuando pudiera incorporarse indirectamente mediante otros componentes.

<!-- /coderabbit-ai-generated:v1 -->

### Componentes reutilizables de Prueba A

Los resultados favorables comunicados por el usuario justifican partir de lo que ya funciona. Son evidencia de Prueba A, con alcance distinto al de Prueba B.

| Componente existente | Reutilización prevista en Prueba B |
|---|---|
| [Catálogo y motor de rutas](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/engines.py) | Conservar símbolos, signos, orden, procedencia y respaldo. Las cuatro rutas de A (rr-b, rr-a-minus-d, k-e y k-c-plus-d) y sus resultados son referencias de solo lectura. El catálogo exploratorio no habilita rutas nuevas. |
| [CLI local de Prueba A](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/termux_cli.py), [integración](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/route_integration.py) y [ejecutor](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/numeric_executor.py) | Reutilizar lectura progresiva, álgebra por bloques, staging, cierre y publicación sin sobrescritura cuando encajen en el contrato de B. Conectar por interfaces de B con destinos separados. Una ruta local de A no sustituye la autorización de una operación nueva. |
| [S02 Nivel 1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/docs/validacion/S02_ETAPA_2.md) y [hoja de evidencia](../validacion/HOJA_EVIDENCIA_S02_ELIS.md) | Reutilizar expediente, trazabilidad y recomendación conservadora por rama. El selector publicado recomienda para revisión; no fusiona ni autoriza render. |

## 3. Catálogo de rutas y semántica

Todas las letras van calificadas por familia y por ejecución. Las relaciones ideales explican por qué se estudia una ruta; no prueban que los errores de los stems reales se cancelen.

| Símbolo | Reverb Removal (RR) | Karaoke (K) |
|---|---|---|
| A | Restored: instrumental más voz principal en la semántica de trabajo | back-instrum: instrumental más backings |
| B | Instrument: estimación instrumental | instrum-only: estimación instrumental sin backings, pendiente de confirmar por salida |
| C | Reverb: contenido reverberante y posiblemente backings u otro contenido | vocals-back: backings con posible fuga de lead |
| D | Noreverb: voz seca; no representa toda la voz | vocals-lead: voz principal con posible fuga de backings |
| E | Vocals: estimación vocal completa | vocals-full: estimación de lead y backings |

Mix, en adelante `M`, es el archivo original verificado, nunca la salida de otra rama. Bajo el modelo ideal de RR, `A = B + D`, `E = D + C` y `M = B + D + C`; para K, `M = A + D`, `A = B + C` y `E = C + D`. La similitud de las ecuaciones no equipara sus stems C ni D.

| Motor | Familia | Estimación candidata | Tipo, requisitos y límites |
|---|---|---|---|
| SDV | RR | `B_RR` | Directa, primera referencia a evaluar dentro de RR. Requiere comprobar semántica instrumental y compatibilidad con el Mix. |
| SDV | RR | `A_RR − D_RR` | Derivada de una misma ejecución. Sensible al desajuste o diferencia de nivel entre Restored y voz seca. |
| SDV | RR | `M − E_RR` | Complemento algebraico de la voz estimada; requiere compatibilidad Mix–E y no constituye una observación independiente de E. |
| SDV | K | `B_K` | Directa y complementaria para SDV. Confirmar que no es A (instrumental con backings). |
| SDV | K | `A_K − C_K` | Derivada de una misma ejecución y modo, sensible a la contaminación cruzada de C. |
| SDV | K | `M − C_K − D_K` | Derivada del Mix y el par lead/back de la misma ejecución y modo; exige comprobar ambas relaciones y el riesgo de restar información instrumental. |
| SDI | K | `E_K` o `C_K + D_K` | Voz completa directa o combinación lead/back de la misma ejecución y modo. La combinación puede arrastrar fugas o duplicar contenido. |
| SDI | RR | `E_RR` o `D_RR + C_RR` | Voz completa directa o derivada complementaria. Confirmar cobertura vocal y comprobar si C incluye colas instrumentales antes de retirar la estimación del Mix. |

Bajo axiomas exactos, las rutas instrumentales de una familia coinciden con B y las vocales con E; por tanto un desacuerdo real es información para investigar, no una medida de cuál tiene razón. La doble resta de `Î = M − E` produce E en álgebra exacta: registrar esa dependencia y no contarla como otra fuente de evidencia; el diseño no promete identidad de bytes en coma flotante.

**Solo diagnóstico:** en RR, `A + E − M − D ≈ 0` es una comprobación bajo axiomas, no una ruta de B. En K la misma expresión vale `C − D` bajo sus axiomas y no es un test de nulidad. En RR, `A + E − M` permite contrastar la voz seca D, no reemplazar E o D+C; Eq4 (`M + C − A − E`) se interpreta como `C − D` dentro de RR, no como inversión global ni como estimador de voz completa. Ningún resultado de estas comprobaciones corrige señales, valida calidad o determina pesos. Los niveles de null tests citados por la auditoría son exploratorios; no se adoptan como umbrales universales.

### Procedencia y compuertas

1. **Misma ejecución:** para las fórmulas internas exigir stems del mismo registro de ejecución, modelo, checkpoint, versión y configuración efectiva, con los componentes requeridos y semánticas confirmadas. Compartir ejecución permite estudiar una identidad; no certifica fase, ganancia relativa, rejilla temporal ni independencia de errores.
2. **Pasadas distintas del mismo modelo:** registrar la diferencia de ejecución aunque el Mix sea idéntico. No cruzar A, C o D para reconstruir una ruta interna. El contraste entre estimaciones completas exige evidencia existente pertinente a esa combinación; una misma familia no implica errores independientes.
3. **Distinta familia, versión o configuración:** conservar el espacio de nombres; solo se pueden contrastar **estimaciones completas del mismo componente** cuando sus semánticas y soportes lo permitan. En Karaoke, registrar el `add_opt2` efectivo (la auditoría distingue `0`, usar tal cual, y `1`, extracción vocal previa). No deducirlo de nombres ni combinar modos distintos sin evidencia específica. No extrapolar el alcance de la evidencia si cambia `add_opt1` u otra opción pertinente.

Para cada suma, resta o fusión, registrar orden, signo, Mix, soporte, L/R y referencias a la evidencia de escala, polaridad, fase y correspondencia pertinente. Resolver la admisibilidad de la operación exacta con los registros disponibles, sin repetir pruebas. S06 A permite evaluar dentro del alcance respaldado; B deja pendiente la operación si precisa un intermedio que aún no está autorizado o acreditado; C bloquea la fusión. Si faltan datos, mantener una ruta individual válida, usar el respaldo o abstenerse. Cabeceras iguales, un ID compartido o un lag de envolvente por sí solos no autorizan una resta. Véase §8.

## 4. Decisión independiente por motor

### SDV: conservar la identidad vocal

1. Empezar por las rutas RR admisibles. Evaluar si la estimación instrumental incluye por error respiraciones, articulaciones, coros, detalle tímbrico, expresión, reverberación vocal o colas que la resta podría quitar, o si deja instrumentos que permanecerían en SDV.
2. Considerar una ruta K solo para un problema documentado y con evidencia pertinente frente a la referencia RR. Separar la comprobación de que B o A−C significan instrumental de la comprobación auditiva de que la salida SDV conserva voz y espacio.
3. Conservar una ruta RR admisible y aprobada si la alternativa no demuestra beneficio sin dañar naturalidad, dinámica o estéreo. Si ninguna referencia puede usarse sin perder una prioridad crítica o saltar una compuerta, solicitar revisión o abstenerse.

### SDI: reducir residuos vocales sin vaciar la instrumental

1. Empezar por E de Karaoke o C+D si es admisible y la política lo respalda. D sola no cubre backings ni toda la reverberación vocal. Evaluar lead, coros y reverberación vocal residual mientras se comprueban cuerpo, timbre, ataques, transitorios, colas y estéreo del resultado.
2. Considerar E o D+C de RR ante un problema vocal concreto. No tratar C como reverberación exclusivamente vocal ni penalizar indiscriminadamente las colas de instrumentos. La evidencia de actividad coincidente orienta escucha; no demuestra qué fuente permanece.
3. Una reducción vocal apreciable no compensa automáticamente pérdidas de ataques o espacio. Si el beneficio es incierto o amenaza la instrumental, conservar la ruta Karaoke válida y aprobada; si no hay ruta admisible, solicitar revisión o abstenerse.

### Confianza, desacuerdo y combinación

- **Evidencia técnica, alcance perceptual y decisión** se registran por separado. Confianza significa requisitos satisfechos con referencias trazables para la canción, ruta, configuración y región. No se deduce de una única cifra, coincidencia entre modelos o benchmark de familia. El desacuerdo puede localizar un pasaje para escucha; un acuerdo puede compartir sesgo.
- **V1 por canción:** elegir una ruta individual antes de considerar un consenso. S01 es referencia y respaldo; S02 aplica reglas explicables solo bajo cobertura aprobada; S04 informa desacuerdo; S06 valida la operación; S10 separa las ramas; S11 habilita primero una decisión global. Sin regla aprobada no se cambia de base por métricas o por género.
- **Consenso opcional:** justificar qué defecto podría resolver sobre la estimación retirada y qué ruta individual queda como retorno. S03 exige calibración y evidencia de sesgo, varianza y covarianza de errores y validación auditiva fuera del ajuste, por rama y ámbito. No estimar esos errores solo desde el desacuerdo ni optimizar el residual. La media aritmética solo podría evaluarse como comparación experimental: incluso con errores independientes, la reducción de varianza respecto al mejor estimador no está garantizada. Rutas derivadas de la misma pasada no cuentan como votos independientes.
- **Fusión condicionada:** S07 requiere mapas o máscaras realmente disponibles y compatibles; S08-A requiere representaciones complejas del mismo componente y evidencia existente aplicable a su relación de fase. S08-B (Wiener/MWF) y S09 (Huber o mediana geométrica compleja) permanecen diferidos; S09 requiere estimaciones suficientemente diversas (al menos tres para el método previsto en V1.1). Ninguno sustituye la selección individual ni se activa por el mero número de candidatos.
- **Regiones:** en V1 las regiones documentan cobertura, desacuerdo y escucha; no conmutan audio. Una fase posterior podría elegir por regiones únicamente con evidencia equivalente, una regla versionada, continuidad en los bordes, revisión de transiciones y un retorno conocido. No se autoriza conmutación cuadro a cuadro ni se presume que una mezcla de rutas por sección preserve ataques, colas y estéreo.

### Fundamentos de investigación compatibles con Prueba B

| Fundamento | Aplicación y límite |
|---|---|
| DCS/DES interpretable (S02), separación por objetivo (S10) y adaptación global (S11 Nivel 1) | Compatibles con el selector por rama. Las reglas R1–R7 de Alice orientan la revisión como hipótesis; DCS recomienda un candidato y DES propone un subconjunto sin fusionarlo. |
| Desacuerdo y residual (S04/S05) | Diagnósticos. El desacuerdo orienta la revisión; un acuerdo puede deberse a sesgos compartidos. Minimizar el residual no dice qué rama acertó. |
| Ponderación interpretable, máscaras y fusión compleja o magnitudes con fase de ancla (S03/S07/S08-A) | Opciones para el motor de consenso. Definir objeto combinado, pesos, soporte y representación por rama. En una mezcla lineal, la varianza depende de la covarianza de errores. El acuerdo no estima esa covarianza; una media no es el método por defecto. Sumar complejos puede cancelar señal y usar una fase de ancla tampoco garantiza preservar voz, ataques o estéreo. |
| Wiener/MWF, robustos, adaptación regional y métodos entrenados | Diferidos. Dependen de hipótesis y recursos propios (covarianzas, diversidad, continuidad o calibración). Los fundamentos de Alice y Gemini se evalúan aquí sin importar implementaciones, resultados, dependencias ni decisiones de otros proyectos. |

## 5. Integración con MATA V1 y registros

**Qué entregan los motores:** Mix y referencias de solo lectura a stems, estimaciones derivadas o candidatos de salida cuando existan, con IDs, hash, rama, componente, semántica, procedencia y configuración. Cada solicitud declara propósito (PRE, observación POST individual o comparación), regiones en frames, canales, métricas y requisitos temporales. No etiquetar un operando instrumental como salida SDV ni una estimación vocal como salida SDI. Cuando se evalúen tanto el operando como el resultado renderizado, usar artefactos e IDs distintos; una medida de uno no acredita al otro.

**Qué consumen:** PRE del Mix compartido, lecturas y cobertura M1, observaciones y límites M3, correspondencia relativa al Mix de M2, estados y diferencias de observaciones admitidas de M4 e informe consolidado M5. Reutilizar registros con mismo hash, parámetros, región, escala y revisión compatible; M5 no repite mediciones. Para contrastar candidatos de salida, comparar solo semánticas equivalentes de la misma rama. El Mix puede servir de contexto, no de equivalente de una voz o instrumental aislada. Diferencias de potencia no son un espectro de diferencia de audio.

**Límite actual:** M2 no emite `VERIFIED` operativo y M4 se abstiene sin evidencia suficiente. Mantener `synthetic_outcome` separado, preservar `NO_COMPARABLE`, `ABSTAINED` y `FAILED` y registrar solicitudes no atendidas. La integración puede entregar PRE, POST descriptivo y diagnóstico sin esperar calibración. `COMPARABLE` de M4, si llega a existir, solo acredita un contraste de observaciones en su ámbito; tampoco habilita restas de señales, S06 o una elección automática. La correspondencia de muestras y la calibración autorizada son trabajos distintos. Un informe M5 completo no amplía el ámbito de evidencia.

| Registro propuesto | Campos y estados mínimos |
|---|---|
| Ejecución y Mix | `run_id`, `song_id`, referencia inmutable de Mix, hash observado, fuente de la declaración, formato, escala, tasa, canales, frames y revisión del manifiesto. |
| Stem y ruta | `source_id`, `candidate_id`, rama de objetivo, semántica y estado de confirmación, familia, modelo, checkpoint/revisión y opciones efectivas; ID de pasada, hash de cada padre, fórmula versionada, dirección y orden, y resultado de las comprobaciones por operación. |
| Evidencia y decisión | IDs de solicitud y observación, revisión y motivo de cada estado nativo, alcance y cobertura, origen real/sintético declarado, regla de rama, referencias auditivas (revisor, candidatos y hashes, pasajes, prioridades, resultado), alternativas descartadas y motivos. |
| Resultado de la estrategia | `RUTA_INDIVIDUAL`, `RESPALDO_BASE`, `CONSENSO_PROPUESTO`, `REQUIERE_REVISION`, `ABSTENCION` o `FALLO`. Un consenso propuesto no es salida aprobada; solo una elección admisible y autorizada permite render. La ausencia de evidencia se conserva como tal. |
| Entrega y residual | Referencia y hash de cada final, observaciones y método de verificación, estado del cierre. Si ambos finales están congelados, S05 registra el residual (o su motivo de no computabilidad) por separado. |

## 6. Pseudocódigo de referencia

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:394688282bfa80e730984eef4f1c3b06fc51cddcb2ec9034e3d8461d2155c41b -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:679cf586bcddd9fc3d4c87dda1b04d8c42e53665cba869ce218517e719f89bbc -->

```text
ejecución := registrar_mix_inmutable(Mix, catálogo, reglas_SDV, reglas_SDI)
PRE := reutilizar_PRE_guardado_del_Mix(ejecución)
para cada rama en {SDV, SDI}, con estrategia y presupuesto propios:
    registrar_stems_disponibles(rama, familia_base, complementos_autorizados)
    para cada receta de la rama con sus operandos declarados:
        vincular_identidad_semántica_procedencia_y_evidencia_existente()
        si la receta deriva una estimación:
            consultar_admisibilidad_registrada_por_operación_y_referencia()
        resolver_admisibilidad_exacta_sin_nuevas_pruebas(Mix, estimación_propuesta)
        si falta algún requisito:
            registrar_motivo_y_no_habilitar_ruta()
        si la ruta es admisible:
            registrar_estimación_y_evidencia_POST_pertinente()

    solicitar_contrastes_M4_para_operandos_o_resultados_de_semántica_equivalente()
    conservar_abstenciones_y_solicitudes_sin_resultado()
    diagnóstico_previo := consolidar_M5_sin_repetir_mediciones()
    decisión := evaluar_rutas_individuales(diagnóstico_previo, regla_y_escucha_de_la_rama)
    si no hay alternativa justificada:
        si la base es admisible y aprobada: elegirla y registrar RESPALDO_BASE
        si no, si falta evidencia revisable: registrar REQUIERE_REVISION
        en otro caso: registrar ABSTENCION
    si se propone consenso:
        exigir autorización, respaldo individual, semánticas compatibles,
            S06 favorable, evidencia de beneficio y revisión de riesgos
        si pasa los controles y la escucha: aprobar la estimación combinada
        en otro caso: conservar elección individual válida o abstenerse
    si hay elección final autorizada:
        generar, verificar y congelar nuevo_final(Mix − estimación_elegida)
        si falla generación, verificación o cierre:
            registrar FALLO; no publicar salida parcial ni habilitar limpieza
    registrar_decisión_y_motivos()

consolidar_informe_M5_con_registros_existentes()
si ambos finales están congelados y la operación residual es admisible:
    registrar_residual_diagnóstico(Mix − (SDV + SDI))
si no: registrar_residual_no_computable_si_corresponde()
verificar_manifiesto_antes_de_cualquier_limpieza_autorizada()
```

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

La representación final sigue siendo WAV float32, 44,1 kHz, estéreo L/R. Verificar formato, integridad y hash; conservar picos representables sin recorte. Si la representación no se puede cumplir sin una adaptación externa autorizada, abstenerse de entregar; no duplicar mono ni alterar finales. No aplicar normalización, ajuste de ganancia, EQ, compresión, limitación ni dither. El residual `R = M − (SDV + SDI)` es verdad por definición si se calcula así; ni que sea pequeño ni que sea grande atribuye errores a una rama. No reinyectarlo ni usarlo para forzar que ambas salidas sumen el Mix. Se conservan los finales inmutables y las reglas de cierre, retención y limpieza de V1.1.

## 7. Riesgos, decisiones y criterios de preparación

| Riesgo o pendiente | Condición para avanzar |
|---|---|
| Referencia y respaldo | Familias ratificadas. Mantener las cuatro referencias de A e identificar el alcance de los candidatos B sin aprobar equivalencias por similitud de nombres. |
| Fugas, contenido de C/D, errores compartidos, cancelación o desalineación | Conservar la evidencia disponible y su alcance. Si no respalda una combinación, dejarla en revisión o abstención sin abrir ensayos de fase, alineación o carga. |
| Naturalidad, reverb vocal o instrumental, transitorios y espacialidad | Definir escucha comparativa por rama, con pasajes y archivos identificados, referencia base y criterios de daño. Determinar evidencia requerida antes de aprobar alternativas, pesos, regiones o consensos. No se fijan tolerancias universales. |
| Ausencia de M2 operativo o de evidencia comparable | Permitir abstención sin inventar VERIFIED ni reabrir comprobaciones cerradas. |

La arquitectura aprobada fija el alcance del diseño. Cada implementación posterior necesita su propia autorización. Las pruebas sintéticas futuras pueden demostrar propiedades matemáticas y de software; la aceptación sonora corresponde al usuario.

## 8. Entradas preparadas y verificaciones cerradas

| Propiedad | Condición garantizada por el usuario |
|---|---|
| Frecuencia | Exactamente 44.100 Hz |
| Canales y orden | Estéreo L/R |
| Profundidad | Variable; respetar el subtipo admitido |
| Archivos obtenidos de MVSEP | WAV |
| Mix original | WAV o FLAC; referencia única de ambas ramas |

La profundidad de bits es la única propiedad técnica que puede variar. Decodificar según el subtipo real y mantener FLOAT64 en el cálculo sin una cuantización intermedia a PCM entero o FLOAT32. Convertir a WAV IEEE Float32 solo al escribir el final; abortar si el resultado no es finito o representable, sin recortar ni alterar las muestras. No remuestrear, cambiar canales ni alinear archivos de forma rutinaria. Las máscaras, guías y estimaciones se justifican por su función matemática en los intermedios y no se usan para modificar finales cerrados.

**Alineación, fase y carga ya se comprobaron.** No repetir esas pruebas, convertirlas en requisitos recurrentes ni sustituirlas por campañas equivalentes. Usar referencias guardadas y respetar su alcance por artefacto, pasada y operación. Leer un archivo para un trabajo posteriormente autorizado, comprobar su identidad y atender un error de lectura real son controles del trabajo, no una campaña de verificación. La ausencia de evidencia para una combinación se registra como tal: no autoriza la combinación ni exige una nueva lectura. Solo un fallo concreto, verificable y material podrá justificar que se plantee reconsiderar una verificación. Documentar el impacto y pedir autorización antes de proceder.

## 9. Memoria, precisión y continuidad

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a04b5c93fab420c61191b9717f5fe66bfd977456a42247faf8ba87cdd1576f15 -->

- **Compartir lo necesario:** una referencia al Mix y sus metadatos y evidencia para las dos ramas, sin mantener copias completas innecesarias. La ejecución secuencial de SDV y SDI será el comportamiento predeterminado cuando reduzca el consumo de memoria. La concurrencia solo se permite si existe un presupuesto de memoria suficiente y justificado para ambas ramas y sus recursos compartidos. Si se necesita reutilizar muestras, usar lecturas acotadas o el staging privado en disco, sin retener archivos decodificados completos en RAM.
- **Presupuestar por etapa:** contar operandos vivos, frames por bloque, canales, precisión, estado del método, buffers y memoria temporal. Un buffer de B frames estéreo FLOAT64 requiere B × 2 × 8 bytes de muestras; sumar el decodificador, las ventanas, el solapamiento, la escritura y los recursos y memoria nativa de FFT, además de los objetos y buffers de Python. Reutilizar buffers solo cuando no queden consumidores de sus datos. Liberar matrices, estimaciones e intermediarios tras su último uso.

<!-- /coderabbit-ai-generated:v1 -->
- **Mantener la operación exacta:** conservar índices absolutos, estado, solapamiento y cola entre bloques. Un método espectral debe definir la rejilla, el tratamiento de bordes y la reconstrucción. Para estadísticas globales, preferir acumuladores o dos pasadas sobre la misma referencia estable. Si un método exige materializar la señal completa, justificar staging en disco o diferirlo. No reducir precisión ni truncar para entrar en memoria.
- **Cerrar sin duplicar:** escribir progresivamente en staging propio, cerrar, verificar y publicar sin sobrescribir. Conservar el resultado anterior ante un fallo y limpiar solo los temporales propios. No publicar WAV parciales.
- **Medir al implementar:** registrar el pico RSS por etapa y de extremo a extremo, incluyendo recursos concurrentes y memoria nativa, junto con espacio temporal, tamaño de bloque y duración. Comparar duraciones crecientes y validar invariancia numérica. Derivar el presupuesto del método, los recursos del dispositivo y el espacio de staging: si no alcanza, abortar con motivo explícito. No se fijan límites arbitrarios ni se presentan mediciones nuevas.

## 10. Etapas posteriores de Prueba B

1. **Diseño detallado:** mapear las interfaces reutilizables y separar artefactos A/B; consolidar catálogo, evidencia y respaldo por rama.
2. **Primera implementación autorizada:** conectar selector y ruta individual. Definir el contrato del motor de consensos, incluido el rechazo y el respaldo, antes de activar fusiones.
3. **Incremento de consenso:** especificar y evaluar solo métodos con semántica, ecuación, coste, límites y respaldo pertinentes. Usar pruebas sintéticas futuras para signos, precisión, continuidad, memoria y abstención; no repetir comprobaciones cerradas.
4. **Evaluación posterior autorizada:** contrastar cada rama con las referencias de A y el Mix, separando datos técnicos de escucha. El usuario decide la aceptación sonora. Este encargo no autoriza ejecutar modelos, procesar canciones, generar WAV de prueba, ejecutar Prueba A ni implementar nuevos motores.


<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->
