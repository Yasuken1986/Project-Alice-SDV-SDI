<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:107345d2519397ed3d5ae88c532c6d93ffa6c8f6ffca0e34dcc5fc83bc57f483 -->

# Diseño funcional de los motores adaptativos SDV y SDI — V1

**Estado:** propuesta para auditoría de Cris y aprobación de Will. Este documento define el comportamiento futuro; no implementa los motores, no habilita operaciones y no presenta resultados experimentales.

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

**Cambio respecto del [V1 anterior](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/4f4d5bc457a58a9faa041d7b947ab7bf10d2706e/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md):** la referencia de consensos partía de una salida base directa (S01). Conforme a este encargo, la decisión inicial elige una sola **estimación del componente a retirar**, y la salida se deriva de la resta al Mix. Se conservan las familias de referencia y respaldo: Reverb Removal para SDV, Karaoke para SDI. Si la estimación base no es admisible para la resta, la rama se abstiene o solicita revisión. No se entrega un stem directo como sustituto implícito. Will debe ratificar esta aplicación de S01 y la receta base concreta antes de implementar.

## 2. Arquitectura funcional

```mermaid
flowchart LR
    M[Mix original verificado] --> P[PRE compartido]
    M --> S[Motor SDV]
    M --> I[Motor SDI]
    C[Catálogo y salidas con procedencia] --> S
    C --> I
    P --> S
    P --> I
    S -->|elige estimación instrumental| V[SDV = Mix menos estimación instrumental]
    I -->|elige estimación vocal| A[SDI = Mix menos estimación vocal]
    S <-->|evidencia SDV| T[Adaptador MATA propuesto]
    I <-->|evidencia SDI| T
    V --> F[Verificar y congelar finales]
    A --> F
    F --> R[Residual diagnóstico si es computable]
```

- **Coordinador y catálogo:** registran el Mix exacto, artefactos, procedencia, semánticas, disponibilidad, presupuesto autorizado y dependencias. Una ejecución de una familia puede suministrar stems a ambas ramas; eso no acopla las decisiones ni obliga a ejecutar ambas familias para todas las canciones.
- **Constructor de rutas:** declara o deriva una estimación sobre artefactos de solo lectura. Cada operación interna y la resta final tienen su propia comprobación de compatibilidad. La validación individual del archivo no sustituye esa comprobación ni acredita calidad.
- **Estrategias SDV y SDI:** eligen una ruta admisible por canción, documentan su ámbito y pueden abstenerse. La estrategia de una rama no vota ni corrige la otra.
- **MATA y su adaptador futuro:** describen y comparan evidencia. La correspondencia estricta, el render y el cierre de archivos son responsabilidades externas; MATA no selecciona, corrige, renderiza ni sobrescribe audio.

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
2. **Pasadas distintas del mismo modelo:** registrar la diferencia de ejecución aunque el Mix sea idéntico. No cruzar A, C o D para reconstruir una ruta interna. El contraste entre estimaciones completas exige verificar de nuevo compatibilidad y dependencia de errores.
3. **Distinta familia, versión o configuración:** conservar el espacio de nombres; solo se pueden contrastar **estimaciones completas del mismo componente** cuando sus semánticas y soportes lo permitan. En Karaoke, registrar el `add_opt2` efectivo (la auditoría distingue `0`, usar tal cual, y `1`, extracción vocal previa). No deducirlo de nombres ni combinar modos distintos sin evidencia específica. Revalidar también si cambia `add_opt1` u otra opción pertinente.

Para cada suma, resta o fusión, registrar el orden y signo de operandos, referencia Mix, tasa, frames, canales y su correspondencia, escala, polaridad y fase pertinente. Para la resta sobre el Mix se exige correspondencia **muestra a muestra** suficiente en el soporte requerido: misma longitud o soporte completo demostrado, L/R, frecuencia, escala y compatibilidad temporal/relativa verificadas. La coincidencia de cabeceras o de un ID de ejecución, un lag de envolvente igual a cero y los indicios de identidad parcial son insuficientes. Validar signos según la fórmula; no invertir globalmente por una correlación negativa. Aplicar S06 por operación de combinación cuando corresponda: A permite evaluar, B requiere un intermedio autorizado y luego A, C bloquea. V1 no corrige automáticamente ninguna incompatibilidad.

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
- **Métodos diferidos:** S07 requiere mapas/máscaras realmente disponibles y compatibles; S08-A requiere representaciones complejas compatibles y prueba de fase; S08-B (Wiener/MWF) requiere especificación y calibración propias; S09 requiere estimaciones suficientemente diversas (al menos tres para el consenso robusto previsto en V1.1). Ninguno es obligatorio para la primera implementación ni sustituye una ruta individual.
- **Regiones:** en V1 las regiones documentan cobertura, desacuerdo y escucha; no conmutan audio. Una fase posterior podría elegir por regiones únicamente con evidencia equivalente, una regla versionada, continuidad en los bordes, revisión de transiciones y un retorno conocido. No se autoriza conmutación cuadro a cuadro ni se presume que una mezcla de rutas por sección preserve ataques, colas y estéreo.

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
PRE := solicitar_PRE_una_vez(ejecución, plan_compartido)
para cada rama en {SDV, SDI}, con estrategia y presupuesto propios:
    registrar_stems_disponibles(rama, familia_base, complementos_autorizados)
    para cada receta de la rama con sus operandos declarados:
        validar_archivos_semántica_y_procedencia()
        si la receta deriva una estimación:
            exigir_compatibilidad_por_operación_y_referencia()
        exigir_compatibilidad_muestra_a_muestra(Mix, estimación_propuesta)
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
| Referencia base directa previa frente al operando y la resta nueva | Will aprueba la aplicación de S01 y la receta de respaldo de cada rama. Confirmar catálogo, stems y modos reales; documentar fuentes no localizadas y excluir rutas ambiguas. |
| Fugas, contenido de C/D, errores compartidos, cancelación o desalineación | Cris valida que catálogo y pruebas futuras cubran semántica, inversión, retardo, escala y fase; aprobar aparte el método de verificación muestra a muestra. Un test nulo o las cabeceras solas no bastan. |
| Naturalidad, reverb vocal o instrumental, transitorios y espacialidad | Definir escucha comparativa por rama, con pasajes y archivos identificados, referencia base y criterios de daño. Determinar evidencia requerida antes de aprobar alternativas, pesos, regiones o consensos. No se fijan tolerancias universales. |
| Ausencia de M2 operativo o de evidencia comparable | El primer incremento de integración debe mostrar estados y permitir abstención sin inventar `VERIFIED`. La calibración de M2 y una evaluación con audio real requieren autorización separada. |

El diseño estará listo para **autorizar una primera implementación** cuando Cris y Will acepten las rutas y sus exclusiones, el contrato de procedencia y las transiciones, la compuerta de resta y la política de respaldo y cierre. El plan de aceptación futuro deberá cubrir: ramas independientes con datos sintéticos, rechazo de cruces de familia o modo, identidad de artefactos, falta de correspondencia estricta, abstención sin resultados parciales presentados como completos, y preservación de los finales aun si el residual no se puede calcular. La primera etapa no depende de ponderaciones, conmutación regional ni escucha real ya ejecutada. Las ampliaciones se habilitan solo después de validar su alcance y aprobarlas.


<!-- /coderabbit-ai-generated:v1 -->
