<!-- coderabbit-ai-generated:v1 -->

# Motor selectivo asistido SDV–SDI para Prueba B — arquitectura V1

**Estado: diseño listo para revisión.** Define los contratos y la primera secuencia de implementación de Prueba B. El sistema prepara configuraciones por canción; el usuario elige qué configuración probar, autoriza su ejecución y decide si acepta el resultado sonoro. No se ha implementado, ejecutado ni validado acústicamente este diseño.

## 1. Alcance e invariantes

El Mix original `M` es la única referencia musical y técnica de la canción. Su expediente PRE se comparte en modo de solo lectura. Los stems son operandos o comparadores auxiliares; no generan perfiles alternativos de la canción.

| Rama | Base obligatoria | Estimación que se retira del Mix | Auxiliares admitidos por semántica | Qué debe proteger la revisión |
|---|---|---|---|---|
| SDV (voz) | Reverb Removal `mt_9` | Instrumental; referencia individual `rr-b` (`B_RR`); derivación de la misma familia `rr-a-minus-d` (`A_RR − D_RR`), solo si está acreditada | Únicamente estimaciones instrumentales de alcance equivalente, sin voz incluida deliberadamente | Timbre, naturalidad, respiraciones, articulación, expresión, reverberación original, colas y espacio vocal; revisar contaminación instrumental |
| SDI (instrumental) | MVSEP Karaoke `mt_8` | Voz completa; referencia individual `k-e` (`E_K`); derivación de la misma familia `k-c-plus-d` (`C_K + D_K`), solo si está acreditada | Únicamente estimaciones de voz completa de alcance equivalente; lead, coros o voz seca aislados no sustituyen la voz completa | Reducir la contaminación y, cuando pueda atribuirse, la reverberación vocal; conservar cuerpo, ataques, transitorios, colas y espacio instrumental |

Los símbolos identifican semánticas de trabajo, no reglas de detección por nombre. Las rutas derivadas requieren componentes de la misma pasada y conservan sus propios requisitos; no son corroboraciones independientes de la referencia directa. Las rutas exploratorias que cruzan RR y Karaoke en el [diseño funcional vigente](./DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md) quedan fuera de **este perfil** de Prueba B. Ni siquiera un empate o una base indisponible habilitan la otra familia como respaldo. S10 rige ambas decisiones. Prueba A y los artefactos y código congelados de MOTOR_RR-MK quedan fuera de la integración; no son referencias operativas ni dependencias del nuevo flujo. No se importan implementaciones, decisiones o dependencias de C1–C6.

### Catálogo de auxiliares de este perfil

| Modelo solicitado | ID de catálogo | Evidencia de Elis disponible en el repositorio |
|---|---|---|
| BS PolarFormer | `mt_163` | Dos roles declarados en el dossier; procedencia `PARTIAL`. |
| BS Roformer 124 bands | `mt_171` | Dos roles declarados; procedencia `PARTIAL`. |
| BS Roformer 2025.07 | `mt_81` | Sin artefacto ni registro de salida en el dossier/configuración inspeccionados; roles efectivos y procedencia `UNKNOWN`. |
| Mel-Band | `mt_4` | Dos roles declarados; versión `2024.10` declarada; procedencia `PARTIAL`. |
| SubRoformer | `mt_189` | Dos roles declarados; procedencia `PARTIAL`. |

Un ID `mt_…` identifica un modelo del catálogo, no una pasada, un checkpoint, un stem ni su semántica real. Para verificar una salida, vincular el manifiesto, registro de la pasada o referencia del proveedor al archivo exacto, al Mix de entrada y a la salida nativa declarada; cotejar cualquier evidencia de alcance del componente con esa identidad. Ruta y hash fijan qué artefacto se describe; no certifican su significado. Un manifiesto escueto puede aportar trazabilidad de revisión sin acreditar la semántica ni la operación. Mantener campos faltantes como `UNKNOWN` y procedencia incompleta como `PARTIAL`; una contradicción excluye del plan esa salida. No rellenar datos a partir de nombres o de lo que produjo otro modelo. Los cinco IDs son un catálogo de búsqueda, no una lista de ejecución. La incorporación de `mt_81` a un plan concreto queda condicionada a evidencia de su salida, si el usuario decide considerarlo.

## 2. Módulos, interfaces y flujo de datos

```mermaid
flowchart TD
    M[Mix original y registros guardados] --> PRE[MATA PRE: evidencia del Mix]
    A[Catálogo, pasadas y artefactos declarados] --> POST[MATA POST y comparaciones disponibles]
    PRE --> V[Evaluador SDV: base RR y auxiliares instrumentales]
    PRE --> I[Evaluador SDI: base Karaoke y auxiliares vocales]
    POST --> V
    POST --> I
    V --> CV[Planes SDV]
    I --> CI[Planes SDI]
    CV --> G[S06 por operación: expediente de admisibilidad]
    CI --> G
    G --> U[Selector asistido: presentar perfiles y configuraciones]
    U --> H[Elección y autorización explícitas del usuario]
```

Las interfaces siguientes son **propuestas**. Cada interfaz entrega datos o un diagnóstico; el selector no tiene acceso a un lanzador de MVSEP ni al ejecutor de audio.

| Módulo / interfaz propuesta | Entradas | Salida y responsabilidad |
|---|---|---|
| `bind_session(manifest, saved_reports)` | Mix, pasadas, artefactos y evidencias guardadas | `SongContext` con índice por identidad, y conflictos o ausencias. Vincula ámbitos y audita los registros; no abre audio. |
| `collect_mix(context)` y `collect_candidate(context, artifact)` | Contexto e informes MATA existentes | `EvidencePack` PRE único y POST por artefacto. Reutiliza M1 (identidad y cobertura), M2 (alcance de correspondencia), M3 (observaciones), M4 (comparaciones compatibles) y M5 (consolidación sin repetir mediciones). Un dato ausente queda registrado como tal. |
| `assess_sdv(context, base, artifact)` / `assess_sdi(…)` | PRE, base propia, un auxiliar elegible por rol, POST y contrastes disponibles | `Assessment` por rama, artefacto y pasada: utilidad prevista, riesgos, verificaciones, exclusiones y datos faltantes. Evalúa un auxiliar a la vez. |
| `plan_branch(context, assessments, method, coefficients)` | Una base de la rama, cero o más auxiliares de esa misma rama y parámetros explícitos | `BranchPlan` declarativo con grafo ordenado. Siempre incluye la opción individual de base si está disponible. Ningún cálculo de audio. |
| `check_operations(plan, evidence)` | Grafo exacto y evidencia por operación | Vista S06 enlazada por operación. Donde no exista representación o verificador operativo, devuelve bloqueo explícito, sin simular una comprobación favorable. |
| `recommend_sdv(…)` / `recommend_sdi(…)` | Evaluaciones, planes y estados S06 | Informe con opciones, motivos y condiciones. Puede recomendar para revisión, presentar alternativas sin orden acústico o abstenerse. No ejecuta. |
| `authorize_plan(plan_digest, user_decision)` | Elección explícita y alcance de la acción | Contrato para una fase posterior. La aprobación vincula solo ese plan y esa rama; el ejecutor futuro debe cotejar la autorización y la admisibilidad. No se deriva de un informe S02 ni de un JSON autodeclarado. |

**Contratos de datos propuestos.** Todos llevan `schema_version`; cada referencia de informe identifica los bytes con SHA-256 y un puntero a su registro (por ejemplo, JSON Pointer). Ausencia, resultado negativo y contradicción son estados distintos. No se publican valores NaN ni infinitos como observaciones.

| Tipo | Campos mínimos |
|---|---|
| `SongContext` | `song_id`, `run_id`, `mix_artifact_id`, `mix_sha256`, número de frames, frecuencia, orden de canales, vínculo PRE, referencias de insumos; identidad original del Mix, independiente de su ruta local. |
| `Artifact` | ID y SHA-256 del archivo, referencia y formato real, Mix de origen, pasada, proveedor, familia y modelo, versión y checkpoint cuando consten, hash de configuración, slot nativo, rol y alcance semántico, fuente de esa semántica y estado de procedencia. Registrar cobertura `[start_frame,end_frame)` y canales. |
| `EvidencePack` | ID de observación, fuente/sha, etapa, método/revisión/configuración, unidad, valor o ausencia, ámbito temporal y canales, estado y referencias M1–M5. Distingue hecho medido, hecho documentado, observación de escucha, hipótesis y desconocido. |
| `Assessment` | Rama, Mix, candidato, base y estado, ID de pasada y de configuración, objetivo, motivo, evidencia a favor y en contra, vacíos, comparación propuesta o disponible, estado de revisión, referencias de S06 y razones de exclusión. |
| `BranchPlan` | Rama, Mix exacto, ruta y artefacto(s) de base, auxiliares con sus hash/pasada/configuración, método/revisión, parámetros canónicos, pasos y operandos ordenados, alcance, precisión, base de respaldo, motivos, referencias de evidencia y estado por paso, destinos y presupuesto previstos. Huella separada de plan, ligada a sus entradas y versión; ningún audio en el objeto. |
| `UserDecision` | Identidad autenticada por el sistema anfitrión, acción y alcance, rama, huella del plan y fecha. Selección para revisión, permiso de ejecución y aceptación sonora se registran por separado. Todo cambio de Mix, método, lista, pesos, evidencia de admisión vinculada o alcance invalida el permiso del plan anterior. |

## 3. MATA: qué caracteriza el Mix y qué requiere evidencia adicional

| Pregunta del selector | Qué puede reutilizar | Qué no debe concluir |
|---|---|---|
| ¿Cómo se distribuyen nivel, energía y picos? | M3: RMS, energía media, pico y DC por canal y región, cuando se guardaron. Contrastar cambios entre regiones solo con cobertura comparable. | RMS global no mide densidad instrumental ni dinámica por secciones; un pico no demuestra degradación de transitorios. |
| ¿Dónde se concentra la energía? | Periodograma y potencia por bandas con la misma rejilla, ventana, unidad y ámbito. Si el informe solo tiene periodograma, no presentar bandas como mediciones guardadas. | La distribución espectral no identifica instrumentos, timbres confundibles ni voces. |
| ¿Cómo es la imagen estéreo medida? | Balance L/R, Mid, Side, energía relativa Side y correlación entre canales. M2 aporta retardos y correlación de envolventes con su resolución y cobertura. | Side o correlación no identifican reverberación; lag cero no acredita identidad muestral, escala, polaridad ni fidelidad de fase del componente a sustraer. |
| ¿Hay lead, dobles, coros, colas, percusión o cambios de arreglo relevantes? | Contexto declarado y notas de escucha verificables con referencia al Mix y al pasaje. Apoyarse en observaciones regionales ya guardadas cuando sirvan para localizar el fenómeno. | Ni el género ni los créditos generales confirman instrumentación de una pista. Si el atributo o pasaje carece de evidencia, queda `UNKNOWN`. |
| ¿Qué aporta un candidato? | POST y M4 cuando coincidan rol, método, parámetros, cobertura y condiciones temporales; M5 conserva límites y vínculos. Los deltas de nivel frente al Mix completo son descriptivos; usar la base del mismo rol como comparador auxiliar. | No inferir de un delta quién pierde menos voz/instrumental, quién conserva mejor el espacio o qué candidato puede restarse. Ni M4 ni un expediente completo de M5 acreditan por sí solos una operación. |

El adaptador consume primero los registros existentes y conserva su método y unidad. Si se autoriza en una fase posterior una medición necesaria, el PRE del Mix se reutiliza por hash, método, configuración y cobertura; los POST se vinculan a sus artefactos, sin medir por duplicado. La evidencia musical sirve para plantear un contraste y orienta la escucha, no para escoger pesos. No se abre audio para cubrir campos en esta fase ni se prevén campañas rutinarias de carga, fase o alineación.

## 4. Evaluación de utilidad y recomendación asistida

1. **Filtrar por identidad y objetivo.** El evaluador parte de la base propia y de un problema concreto de esa rama. Cada auxiliar se considera por separado y se vincula al mismo Mix y ámbito. Un componente de cobertura distinta, un vínculo contradictorio o un rol incompatible no entra en la comparación. Si falta la semántica o solo hay una coincidencia por nombre, conservarlo en el inventario, marcado `UNKNOWN`. `PARTIAL` puede servir para mostrar una limitación o revisar evidencia declarada, nunca para completar una acreditación por inferencia.
2. **Comparar hipótesis, de a una.** El contraste de utilidad es **base sola frente a base con ese único auxiliar**, con el Mix como ancla, el resto fijo y la alternativa identificada por método, pesos, pasaje y rama. Si solo existen mediciones de stems, informar su diferencia técnica y registrar el contraste audible como pendiente; nunca afirmar que el resultado de base más auxiliar fue medido o escuchado. Coincidencias y desacuerdos (S04) ayudan a escoger qué revisar, no cuentan como votos ni prueban independencia.
3. **Registrar la decisión por criterio.** En SDV, un problema de fuga instrumental solo apoya un plan si la evidencia defiende también la preservación vocal; en SDI, menor contaminación no basta si no consta qué pasa con cuerpo, ataques, colas y estéreo. El evaluador usa por criterio `SUPPORTS_REVIEW`, `RISK` o `UNKNOWN`, con su evidencia y contraevidencia. Las hipótesis R1–R7 de S02 se usan como disparadores explicables cuando hay hallazgos respaldados (p. ej. R1 para colas vocales, R2 para coros, R5 para transitorios de SDI); R4 y R7 solo registran contexto regional en Nivel 1. Sin cobertura verificable, no se transforma un descriptor técnico en un hallazgo positivo o negativo.
4. **Presentar pocas configuraciones, sin inventar prioridades.** Mantener la base visible. Comparar primero cada alternativa de un auxiliar con la base. Proponer un conjunto de varios solo si la evidencia documenta qué aporta cada miembro, su conjunto exacto resulta admisible o se marca inequívocamente como pendiente, y su coste está presupuestado. Ni el inventario completo ni una búsqueda sobre todos los subconjuntos son valores por defecto.
5. **Emitir un resultado independiente por rama.** `SELECT_FOR_REVIEW` cuando los contrastes revisados respaldan consistentemente una sola configuración entre alternativas comparables y no queda una objeción material abierta. `PRESENT_ALTERNATIVES` cuando hay alternativas comparables y defendibles pero la evidencia no las ordena; presentar sin ranking acústico. `ABSTAIN` si la identidad o la evidencia faltante impide comparar, hay contradicciones materiales o no hay una alternativa defendible. Seguir mostrando los diagnósticos y la opción base cuando exista; si no es admisible, indicar el motivo y no ejecutar. DCS/DES de Nivel 1 guían la presentación de candidatos, no la elección del usuario. DES no fusiona; el estado de una propuesta y su estado de ejecución son independientes.

El informe presenta para cada plan el motivo por rama, los auxiliares aceptados o excluidos y por qué, el contraste exacto respaldado o pendiente, la referencia base, el método y parámetros, la incertidumbre y el estado S06 de cada paso. En un primer hito solo emite informes con `generation_authorized: false`; incluso una recomendación única conserva ese estado.

## 5. Consenso por rama: contrato numérico y admisibilidad

**S01, caso inicial:** la estimación `X_0` es la ruta individual de la base de la rama. Una ruta derivada no se activa por defecto ni reemplaza la ruta directa cuando esta no puede verificarse. Se registran sus operandos, signos y dependencias. Solo con admisibilidad y autorización se podría calcular `M − X_0`.

**Primer método candidato, experimental: mezcla lineal con ancla base.** Para cada muestra `n` y canal `c ∈ {L,R}`, formular el consenso en el espacio del **componente a retirar**, no entre resultados SDV y SDI:

```text
SDV: I(n,c) = w_RR · I_RR(n,c) + Σ_j w_j · I_j(n,c) ; SDV(n,c) = M(n,c) − I(n,c)
SDI: V(n,c) = w_K  · V_K(n,c)  + Σ_k w_k · V_k(n,c) ; SDI(n,c) = M(n,c) − V(n,c)
```

Cada rama elige sus propios auxiliares, método y coeficientes. En este método, pesos no negativos, con ancla obligatoria de peso positivo y suma exacta igual a uno en la definición. Misma combinación para L y R y toda la canción (Nivel 1). Representar los parámetros como numeradores enteros y denominador entero positivo común; requerir suma exacta de numeradores igual al denominador y descartar términos de peso cero antes de identificar el plan. Validar que la conversión a FLOAT64 no convierta un peso positivo en cero ni produzca valores no finitos. La suma por muestra usa el orden canónico de operandos, independiente del bloque. Esto no promete exactitud en coma flotante ni ausencia de cancelaciones. No hay reparto uniforme, pesos por defecto ni calibración implícita; un plan ponderado ejecutable requiere pesos explícitos, justificación y evidencia para esa rama. Sin ellos queda como alternativa de estudio. No se aplica ganancia al Mix ni a los finales; los coeficientes pertenecen a la estimación intermedia. S03 experimental no es una regla que aprenda pesos del expediente; máscaras, fusión espectral, métodos robustos, Wiener y conmutación regional se difieren.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:406c58018da20ab049ff4ce9f97203227f01e2037ef0fe9b6e650307e54d0e5b -->

**S06 por operación, no por familia.** Verificar individualmente las relaciones internas de una base derivada, la combinación ponderada exacta y la resta del Mix; identificar sus operandos, orden, coeficientes, pasos intermedios, versiones, hash/pasada, intervalos y L/R. La evidencia guardada solo se reutiliza si cubre la relación concreta y sus propiedades de identidad, semántica, integridad, correspondencia muestral, fase, polaridad y escala. Acreditar los operandos por separado no acredita su combinación ni su resta. Aplicar S06 A (`ADMISSIBLE`) solo con acreditación aplicable a la operación exacta; B requiere una transformación intermedia permitida, documentada y seguida de nueva verificación, y queda pendiente mientras eso no ocurra; C excluye la fusión (por ejemplo, `INCOMPATIBLE` ante una contradicción verificada) y permite considerar la base propia bajo sus requisitos. Conservar la diferencia entre incompatibilidad positiva y falta de evidencia: la falta de evidencia deja `NOT_VERIFIED`/`UNRESOLVED` y la operación en `ABSTENTION`, o `REVIEW_REQUIRED` con una acción documentada. Un plan elegible para revisión no implica A. No se introducen transformaciones rutinarias para pasar la compuerta. Aun con S06 A, ejecutar la base como alternativa requiere una autorización para ese plan concreto.

<!-- /coderabbit-ai-generated:v1 -->

**Límite de integración concreto:** en `compatibility_gate.py` actual, `Operation` contiene una configuración y una pasada; `Step` solo acepta signos ±1, y `route_adapter.prepare()` conserva el grafo y las recetas admitidas de V1. Un consenso con pesos y varias pasadas no cabe en ese contrato. Mantener S06 V1 para las rutas de base que sí pueda representar y diseñar después una extensión versionada para grafos con coeficientes y procedencia por operando, con la misma exigencia de evidencia por propiedad y operación. La resta final debe seguir siendo `M − estimación`, vinculada a esa combinación exacta. No disfrazar pesos como signos, duplicar operandos para simularlos, ni pasar el consenso como un archivo opaco acreditado. Mientras falte la extensión o evidencia operativa, informarlo como `UNREPRESENTABLE_OPERATION` o `UNRESOLVED`; ninguna vía indirecta permite ejecutar.

## 6. Recorrido implementable y política de recursos

```text
contexto = bind_session(manifiesto, informes_guardados)
pre = collect_mix(contexto)
para rama en [SDV, SDI]:
    base = resolver_base_propia(contexto, rama)
    post = vincular_solo_artefactos_del_rol(contexto, rama)
    evaluaciones = evaluar_por_separado(rama, pre, base, post)
    planes = construir_base_y_configuraciones_justificadas(rama, base, evaluaciones)
    controles = consultar_S06_por_operacion_representable(planes, evidencia_guardada)
    informe[rama] = recomendar_para_revision(rama, planes, controles, evaluaciones)
devolver informe versionado con referencias y generation_authorized = false
```

Para una ejecución posterior y autorizada: entradas preparadas por el usuario, WAV de MVSEP y Mix WAV o FLAC, 44.100 Hz, estéreo L/R, profundidad variable. Lectura progresiva por bloques en FLOAT64, sin remuestreo, alineación ni ajuste de canal o ganancia. Mantener índices absolutos, estado, continuidad y cola; un fallo de cobertura impide publicar un resultado parcial. Procesar SDV y SDI secuencialmente cuando ahorre memoria y compartir la referencia y los metadatos del Mix, sin copias completas en RAM. La concurrencia requiere un presupuesto justificado que sume buffers, decodificador, temporales, memoria nativa de FFT y demás recursos vivos. Liberar recursos al último uso. Finales WAV IEEE float32 en L/R, sin normalización, ganancia, EQ, limitación, clipping, dither ni retoques; si no son representables, fallar sin alterar muestras. Solo staging privado y publicación después de cierre verificado, sin sobrescritura y con retención de metadatos; un residual sería exclusivamente diagnóstico. Librosa queda excluida directa e indirectamente.

## 7. Qué respalda el repositorio

| Fuente inspeccionada | Respaldado | Pendiente para esta arquitectura |
|---|---|---|
| [Diseño funcional vigente](./DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md), [integración de consensos V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/bc80ee48a3850789ce78d53aedda051fcf626391/docs/integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) y [contrato MATA–motores](./CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md) | Independencia, base como respaldo, MATA como evidencia, controles por operación, selección interpretable y fusión condicionada. | Aplicar el perfil restringido de §1. No habilitar todos los métodos del catálogo anterior. |
| [MATA M3](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/observers.py), [M4](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/comparisons.py), [M5](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/388d51642af872d0581f1083eed7fccee206a8f1/mata/diagnostics.py) y [conexión M1–M5](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/d4f2c626fb060b643f050881621d0aa14c2f1155/docs/validacion/MATA_ETAPA_1.md) | Observadores objetivos, comparación estructurada y consolidación. El recorrido completo de Etapa 1 es sintético. | Reutilizar los informes guardados. M2 no acredita correspondencia operativa por una correlación de envolventes; M4 conserva su abstención estricta cuando falta esa evidencia. |
| [Selector S02](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/s02.py), [cargador de evidencia](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/prueba_b_adjudication.py) y [CLI de Prueba B](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/prueba_b.py) | Recomendación conservadora de stems guardados, roles por rama y abstenciones. El catálogo actual enumera cuatro familias de soporte. | Adaptar interfaces de B al inventario de cinco modelos y a planes base más auxiliares. Aceptar expedientes históricos con cuatro y distinguir variantes por identidad de modelo, sin confundir `mt_171` con `mt_81` ni exigir evidencia para un modelo no utilizado. |
| [Compuerta S06](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/compatibility_gate.py) y [adaptador de rutas](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/alice_sdv_sdi/route_adapter.py) | Contrato de resta y evidencia para la operación exacta; los registros sintéticos no son acreditaciones operativas. | Incorporar la representación del consenso y una fuente operativa confiable de evidencia cuando se autorice una fase de ejecución. |
| [Dossier de Elis](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/docs/validacion/elis-prueba-b/dossier-integrado.json), [revisión técnica](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/51d288c5a98c384bffe84bedb3a4baf3d939ad23/evidencia/elis/elis-prueba-b-revision-tecnica.json), [configuración de procedencia](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/17ad6595013bdc095cdd937c1ce4ae4e1830a549/elis-prueba-b-20261221-con-provenance.json) y [hoja S02](../validacion/HOJA_EVIDENCIA_S02_ELIS.md) | 17 observaciones descritas por MATA para todo el Mix (11.411.904 frames, SHA-256 `044bed3db3f893a97509c4f4c51f093cf5f57e1b148be32cd87f4239d23301ec`); niveles guardados de seis piezas base y ocho stems auxiliares. Las piezas base tienen roles declarados, sin identidad de modelo/pasada confirmada en los registros de base del dossier. | No se encontró informe guardado de compatibilidad en los JSON revisados ni un contraste de escucha trazable de base sola frente a base más auxiliar. La revisión técnica y los niveles no suministran esas pruebas. No hay acreditación de los IDs de base por canción usando el nombre del archivo. Se conserva el `ABSTAIN` publicado de SDV y SDI; no se ejecutó el selector. |

## 8. Orden de implementación y aceptación

| Hito futuro | Entrega y prueba de aceptación |
|---|---|
| **1. Planificador de solo lectura** | Esquemas, adaptadores de JSON y catálogo versionado; informe SDV/SDI independiente. Un expediente histórico se importa sin archivos de audio; se detectan hash ajeno, identidad duplicada, rol incorrecto y cruce RR/Karaoke. Ausencia de `mt_81` no invalida las otras entradas. Una base desconocida bloquea el plan de su rama sin bloquear la otra. |
| **2. Evaluación asistida y planes** | Reutilización de PRE, POST y S02 con expediente trazable; conservar `UNKNOWN`, abstenerse ante contradicciones, no ordenar por RMS, no convertir DES en fusión. Pruebas con contrastes revisados sintéticos prueban las tres salidas del selector y la independencia de ramas. Planes con parámetros o membresía distintos tienen huellas distintas. |
| **3. Grafo y compuerta del consenso** | Extensión versionada de S06 y pruebas sintéticas en memoria: la ruta de una sola base reproduce su expresión; un caso ponderado conocido comprueba aritmética, L/R e invariancia ante tamaño de bloque; se rechazan pesos inválidos, roles cruzados, evidencia sintética presentada como operativa o evidencia de otro grafo. Un paso sin verificar impide ejecutar la resta. Sin abrir audio real. |
| **4. Autorización y ejecución separadas** | Solo con autorización de otra fase: validar identidad del plan y su ámbito en el anfitrión, verificar bloqueo si falta consentimiento o cambia un operando, probar memoria/continuidad y cierre sin sobrescritura. La ejecución de modelos queda fuera del selector; cualquier obtención de nuevos stems es una decisión explícita del usuario. La aceptación sonora exige revisión del usuario tras una ejecución autorizada. |

**Caso sintético de aceptación del primer hito:** para el mismo Mix, registrar una base instrumental RR válida y un auxiliar instrumental con evidencia descriptiva pero sin contraste audible, además de una base Karaoke de voz completa y un auxiliar vocal con evidencia contradictoria. Mantener visibles ambas bases; en SDV documentar qué contraste falta y en SDI excluir el vocal contradictorio; ninguna rama ejecuta ni importa el stem de la otra. A continuación, en el mismo fixture, aportar contrastes compatibles y revisados para dos planes de SDV y dejar intacta SDI: SDV puede presentar alternativas, o recomendar una si el respaldo es consistente y único, sin cambiar S06 ni otorgar permiso. No es evidencia sonora.

**Decisiones del usuario:** el hito de solo lectura puede implementarse tras la revisión del diseño sin escoger pesos o modelos para Elis. Antes de cualquier ejecución, el usuario elige la configuración exacta por rama (incluidos método y coeficientes si procede) y autoriza la acción concreta; puede quedarse con la base. Solo si decide considerar una salida todavía sin documentar, debe aportarse su manifiesto o procedencia verificable. Un permiso no subsana evidencia de S06 ausente. No se propone una nueva campaña de medición ni se deduce un ganador de los datos existentes.
