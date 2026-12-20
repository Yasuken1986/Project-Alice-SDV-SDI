<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4576e7180734c489183983dc0a48eee04734afb4a05f6a4e396a48071adb5de6 -->

# Fase 2 — Propuesta de análisis acústico y selección adaptativa SDV-SDI

**Estado:** propuesta para revisión de Cris y aprobación del propietario. No se ha implementado ni ejecutado el análisis. Las pruebas descritas son un plan futuro, no resultados.

## 1. Referencias, alcance y niveles de certeza

| Fuente revisada | Revisión | Uso |
|---|---|---|
| [Núcleo corregido de Fase 1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/227e1e744c28a355456053a1d47a9994dc59cabd) | `227e1e744c28a355456053a1d47a9994dc59cabd` | Base exacta de la propuesta: `selection.py`, `discovery.py`, `audio.py` y `tests/test_core.py`. |
| [Diseño técnico modular, con las correcciones M1/S06 y de formato](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/4ee3f9d4b66b0ee77e9045b9b074c2ffe6bf5db4/docs/diseno_motores_adaptativos/DISENO_TECNICO_SISTEMA_MODULAR_SDV_SDI_V1.md) | `4ee3f9d4b66b0ee77e9045b9b074c2ffe6bf5db4` | Separación de responsabilidades, selección por canción y contrato de entrega. |
| [Diseño funcional V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/a5cd9cd17c24024d76bcf9fa71689962c19295fc/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.1.md) | `a5cd9cd17c24024d76bcf9fa71689962c19295fc` | Respaldo, conservación, trazabilidad y limpieza. |
| [Integración V1.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/bc80ee48a3850789ce78d53aedda051fcf626391/docs/integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) | `bc80ee48a3850789ce78d53aedda051fcf626391` | S01, S02, S04, S05, S06, S10 y Nivel 1 de S11; límites de las estrategias experimentales. |
| Alice: [estrategias adaptativas](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md) y [familias complementarias V3.1](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md) | `c45be88c800ad9ef2f9726795a28caa8c006f306` | Hipótesis y candidatos a contrastar por objetivo. |
| Gemini/Antigravity: [investigación, §§3.1 y 7.3–7.6](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/747a41fb47d1ed1132edf32cf6ae2342fff3b7c5/docs/investigacion_consensos_gemini/INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md) y [propuesta arquitectónica](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/747a41fb47d1ed1132edf32cf6ae2342fff3b7c5/docs/investigacion_consensos_gemini/PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md) | `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5` | Indicadores, falsos positivos, independencia y primer nivel global. |

- **HECHO IMPLEMENTADO:** comportamiento leído en el código de Fase 1. La inspección del código y de sus pruebas no implica que se hayan ejecutado en este encargo.
- **PROPUESTA DE DISEÑO:** interfaz, política o secuencia recomendada para una implementación futura.
- **HIPÓTESIS:** una relación esperada entre una observación y la utilidad de un complemento. Solo justifica una pregunta o comparación.
- **PENDIENTE DE VALIDACIÓN:** propiedad con criterio de aceptación propuesto, aún sin resultados del proyecto.
- **DESCONOCIDO:** no hay evidencia suficiente o no se dispone del dato. No se registra como ausencia de señal, resultado cero ni rechazo del candidato.

## 2. Estado real de Fase 1 y límites de reutilización

**HECHO IMPLEMENTADO — inspección estática del commit citado.**

| Componente | Qué hace hoy | Qué falta para esta propuesta |
|---|---|---|
| `Catalog`, `Model` y `base_catalog()` | Agrupa entradas por rama y admite una base por rama mediante `is_base`. Registra Reverb Removal y Karaoke, sin inventar checkpoints. | Asociar a cada complemento un motivo de consulta y la evidencia aplicable a un checkpoint y componente concretos. Conservar el catálogo existente. |
| `discover()` y `DiscoveredFile` | Usa el manifiesto v1 suministrado o patrones configurables; limita referencias a la raíz. El manifiesto declara semántica y los archivos sin ella quedan como desconocidos. No infiere identidad por nombre. | Vincular el descubrimiento con un candidato de catálogo cuando la procedencia lo permita; registrar ambigüedades y excluir salidas de la propia ejecución de la búsqueda. |
| `SongProfile` | Contiene campos declarativos de densidad, energía por banda, dinámica, transitorios, colas, voces, estéreo, Mid/Side, incertidumbre y desacuerdo. | Extraer observaciones medibles, versionarlas, registrar regiones y cobertura, y proyectarlas al perfil sin introducir etiquetas sin calibrar. |
| `Candidate` y `validate_candidate()` (M1) | Valida cada candidato por separado: coteja identidad y rama con el catálogo, exige procedencia y semántica declarada, y comprueba la legibilidad, la representación y el hash del archivo. La verificación directa de representación usa WAV float32 estéreo a 44,1 kHz. | Separar entrada admisible para observación de candidato admisible para entrega. Un formato que M1 no admite sigue sin ser elegible; cualquier adaptación futura requiere un intermedio aprobado y rastreable. |
| `select_sdv()`, `select_sdi()`, `Rule` y `Decision` | Dos puntos de entrada independientes sobre el mismo evaluador. Las reglas cotejan por igualdad los campos aportados del perfil y verifican su ámbito declarado (modelo y checkpoint, y componente y semántica confirmada cuando se exigen). Comprueban que la regla esté marcada como validada y tenga una referencia auditiva declarada; no evalúan su contenido ni los pasajes que respalda. Un conflicto o cualquier incertidumbre/desacuerdo en el perfil activa respaldo; sin una única base válida pide revisión. La decisión se puede serializar y guardar sin sobrescribir. | Añadir una compuerta previa que distinga consulta, comparación y sustitución por canción, con un registro de comparación ligado a los archivos concretos. Conservar el respaldo y la evaluación existente de reglas. |
| `diagnose()` (S04) y `check_fusion()` (S06) | S04 compara observaciones declaradas de candidatos presentados como comparables. S06 distingue A/B/C para una operación con controles y procedencia aportados por el llamador. B exige una transformación documentada y comprobaciones repetidas; se requiere A sobre los intermedios antes de una fusión. | Incorporar observaciones comparables con cobertura y procedencia; ninguna de estas funciones extrae un descriptor, mide fase, decide calidad o verifica automáticamente alineación. La comparación para elegir una salida individual no exige autorización para fusionarlas. |
| `inspect_wav()`, `freeze_pair()`, `residual()` y `plan_cleanup()` | Verifican el contrato WAV, restringen finales/residual a resultados bajo la raíz de la canción y congelan la pareja bajo hashes. El cálculo de residual requiere alineación declarada externamente; la limpieza es un plan de solo lectura. | Mantener estos límites, sin usar el residual como entrada del selector ni los permisos de archivo como garantía absoluta de inmutabilidad. |
| `tests/test_core.py` | Contiene casos sintéticos para catálogo, descubrimiento, reglas, respaldo, registro, S06, WAV, protección, residual y plan de limpieza. | Añadir en otra etapa casos para observadores y decisiones por canción. No hay prueba acústica ni perceptual en esta revisión. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e29be97b4a857c1a1c56a0a1d8b3053dd6948c7ccedce4efa7321227480ca9b5 -->

El núcleo contiene funciones y contratos de datos. Validar un archivo o comprobar el ámbito declarado de una regla no establece qué partes de la canción están representadas ni si la evidencia permite comparar dos candidatos. El núcleo no incluye separación, descarga, análisis acústico, alineación automática, escucha integrada ni una capa que ejecute un catálogo de modelos para cada canción.

**PENDIENTE DE FASE 2:** evaluar explícitamente esa cobertura acústica y la suficiencia de evidencia para cada comparación mediante observaciones trazables.

<!-- /coderabbit-ai-generated:v1 -->

## 3. Jerarquía fija y política por rama

**PROPUESTA DE DISEÑO — la jerarquía es requisito del proyecto.** El catálogo registra la identidad de cada método; la política distingue su rol. La apertura del catálogo no cambia la prioridad de las bases.

| Rama | Base principal, referencia y respaldo | Para qué comparar un complemento | Qué impediría sustituir la base |
|---|---|---|---|
| SDV | **MVSEP Reverb Removal** | Investigar pérdidas localizadas de respiraciones, articulación, timbre, coros que deban conservarse, reverberación original o espacio vocal. | La supuesta mejora viene de cortar colas, adelgazar la voz, desplazar la imagen o perder voces legítimas. La naturalidad, el timbre y la espacialidad original tienen prioridad. |
| SDI | **MVSEP Karaoke** | Investigar contaminación vocal (voz principal, coros o colas) y comparar alternativas que la reduzcan conservando ataques, cuerpo y espacio instrumental. | La aparente limpieza viene de atenuar instrumentos, borrar ataques o secar la reverberación instrumental. |

**HIPÓTESIS de uso de familias investigadas**, no catálogo obligatorio ni lista de ganadores:

- En **SDV**, Alice propone Mel-Band RoFormer como contraste vocal. Podría ayudar a estudiar un pasaje con pérdida de matices o con voz superpuesta. Primero se comprueba qué voces y qué reverberación entrega el checkpoint; una salida seca o de voz principal sola no equivale a una referencia vocal completa. Las variantes `dry/other` pueden aportar una pista diagnóstica cuando su semántica se conoce, sin convertirse automáticamente en finales.
- En **SDI**, Alice propone HT-Demucs FT como contraste instrumental. Si hay sospecha de ataques perdidos o voz residual, comparar una salida realmente instrumental con Karaoke y revisar ambas propiedades. Las guías de coros o voz documentadas pueden localizar pasajes, pero un archivo vocal no es un candidato instrumental.
- Gemini/Antigravity aporta criterios de perfil y diagnóstico; el nombre de una familia o resultado publicado solo abre una hipótesis. Otras familias estudiadas ingresan mediante el mismo contrato de disponibilidad, semántica y evidencia. **DESCONOCIDO:** para qué canción concreta, checkpoint y configuración una alternativa sería superior.

La unidad de selección inicial es la **canción completa**. Los pasajes marcan dónde observar y escuchar; no desencadenan cambios de modelo por sección, fusiones, cascadas ni la ejecución de todos los complementos.

## 4. Características acústicas candidatas

**PROPUESTA DE DISEÑO.** Analizar ventanas sobre L y R, conservar su referencia temporal y resumir por pasajes y por canción junto con cobertura. Una medida directa es reproducible para la señal y el intervalo válidos; no identifica por sí sola una fuente ni su calidad. Símbolos: **M** = mezcla estéreo; **V** = candidatos vocales; **I** = candidatos instrumentales; **G** = guía opcional con semántica y procedencia conocidas. Comparar solo intervalos y exposiciones comparables; si el origen temporal o de canales no está establecido, anotar la falta y omitir el contraste.

| Característica | Qué representa y estimación propuesta | Entradas | Límite y tipo de evidencia | Decisión que orientaría |
|---|---|---|---|---|
| Distribución espectral y posible solapamiento | Energía por bandas y por ventana, por canal. Si hay stems comparables, describir ocupación simultánea en tiempo y frecuencia entre voz e instrumentos. | M para distribución; V + I, o G adecuada, para aproximar solapamiento. | Energía: observable técnica en bandas y ventanas declaradas. Solapamiento: aproximación dependiente de la separación; energía coincidente no prueba fuga. | Señalar bandas y pasajes donde contrastar conservación de timbre o fuga; evitar usar energía como puntuación de limpieza. |
| Densidad instrumental | Persistencia de la ocupación de bandas y acumulación temporal de eventos; comparar pasajes con distinto arreglo. | M para ocupación global; I comparable para un indicio más específico. | Aproximación: la mezcla no distingue instrumentos simultáneos de una fuente ancha o comprimida. No estimar número de instrumentos. | Priorizar la revisión de SDI en pasajes densos donde la limpieza podría borrar cuerpo o ataques. |
| Dinámica y transitorios | Envolvente de energía por ventana, variaciones y ataques localizados; contrastar tiempos y formas de ascenso en intervalos correspondientes. | M para localizar eventos; I o V para comparar qué se conserva. | Observable para la señal; atribuir pérdida musical es aproximado si no hay referencia de fuente. Un ataque de otra fuente puede quedar fuera legítimamente. | En SDI proteger ataques; en SDV revisar consonantes o articulación. Una discrepancia técnica abre revisión. |
| Densidad y complejidad vocal | Observaciones de continuidad, contornos tonales y eventos expresivos en una voz aislada o guía; marcar tramos con evidencia mixta. | V o G; M solo aporta contexto. | Aproximación dependiente del candidato. Un separador puede ocultar lo que se quiere medir; instrumentos armónicos pueden parecer voz. | Solicitar contraste SDV en tramos con respiraciones, cambios de registro o voz densa; no clasificar la canción desde una sola salida. |
| Principal, coros y voces superpuestas | Comparar semánticas confirmadas, actividad simultánea y contornos armónicos entre componentes distintos; marcar ubicaciones para escuchar. | V o G con roles confirmados; M como referencia contextual. | HIPÓTESIS de detección indirecta: doblajes, armonías e instrumentos sostenidos pueden ser indistinguibles. El nombre de stem no confirma el rol. | Revisar cobertura coral en SDV y filtración de coros en SDI. Con semántica ambigua, no promover sustituciones. |
| Reverberación vocal y colas | Examinar continuidad y decaimiento tras eventos vocales identificables; contrastar qué cola queda en cada candidata y en L/R. | V o G para localizar; M para contexto; I si se investiga cola vocal residual. | Indicador indirecto; no estima un tiempo de reverberación vocal fiable desde una mezcla. Pads, delays y otras colas pueden confundirse. | Pedir contraste de SDV si se sospecha un corte; en SDI comprobar que quitar una cola vocal no quite ambiente instrumental. |
| Estéreo y Mid/Side | Energía por canal, balance, correlación intercanal y relación de energía Mid/Side como descriptores. Los originales siguen en L/R. | M; V o I para contrastar el mismo pasaje si procede. | Observable técnica. Side incluye ambiente y cualquier fuente lateral, no «reverberación»; anchura o similitud intercanal no prueba calidad. un pasaje centrado tampoco demuestra duplicación mono. | Señalar estrechamiento, desplazamiento o señales dudosas para revisión. Nunca convertir a mono para decidir ni para entregar. |
| Contaminación vocal en SDI | Buscar actividad coincidente con una guía vocal separada en pasajes comparables; contrastar con fragmentos sin voz y con la base. | I + V o G de significado conocido; M sirve de contexto. | HIPÓTESIS: la coincidencia no prueba voz inteligible y puede reflejar instrumento o errores de ambos separadores. Ausencia de evidencia no significa instrumental limpio. | Orientar una comparación instrumental y una escucha de fuga, ataques y cuerpo antes de considerar reemplazo. |
| Timbre y naturalidad vocal | Contrastar contornos espectrales, respiraciones y continuidad en el mismo evento; verificar en escucha identidad, articulación, colas y artefactos. | V base y alternativa, M como referencia contextual; referencia aislada si está disponible. | Los descriptores de cambio son aproximaciones; naturalidad y mejora perceptual están **PENDIENTES DE VALIDACIÓN auditiva**. | Descartar sustitución SDV si no puede demostrarse preservación o si el beneficio aparente se explica por filtrado, nivel o pérdida de expresión. |

Para el primer incremento, limitar la extracción a los observables de energía, envolvente y estéreo, manteniendo las demás características como ausentes, externas o hipótesis. No asignar etiquetas como «densa» o «muy reverberante» con umbrales elegidos a mano. Si hacen falta bandas, ventanas o criterios de decisión, versionarlos tras estudiar repetibilidad, sensibilidad a la mezcla y casos conocidos; comprobarlos en un conjunto de ajuste y otro de validación separado por canción. Las pruebas sintéticas establecen exactitud técnica y respuesta a confusores. Una futura escucha autorizada, con los resultados separados por rama, debe establecer si una observación se relaciona con un defecto y cuándo resulta útil. Si no hay esa evidencia, el indicador solo orienta la revisión.

## 5. Interfaces propuestas y flujo de selección

| Responsabilidad | Entrada → salida | Frontera y reutilización |
|---|---|---|
| Resolver fuentes y roles | Raíz elegida, configuración de búsqueda, catálogo → base de cada rama y referencias a complementos disponibles con causas de exclusión. | Adaptar `discover()` y `Catalog`; no duplicar el buscador ni inventar checkpoints. Un complemento puede ser solo guía. Distinguir disponibilidad de aprobación. |
| Observar | Referencia de señal, rol, L/R, intervalos, procedencia y configuración → observaciones regionales y resumen por canción. | Interfaz nueva que lee señales y devuelve metadatos. No escribe audio, cambia perfiles de modelo ni declara semántica. Mezcla no legible por un lector aprobado queda como desconocida; no hay transcodificación implícita. |
| Comparar | Observaciones de la base y un complemento M1 válido, mismo objetivo, semántica y referencia temporal → hallazgos con cobertura y límites. | Adaptar la salida a `diagnose()` para diferencias declaradas; conservar datos medidos fuera de sus etiquetas. Si no son comparables, dejar causa y abstenerse. S06 solo aplica a una operación de combinación; no es voto ni prueba acústica. |
| Evaluar necesidad y proponer ruta | Perfil/proyección, hallazgos, catálogo y política por rama → propuesta de mantener, comparar, solicitar revisión o habilitar sustitución. | Interfaz nueva antes de `select_sdv()` y `select_sdi()`. Las reglas existentes conservan sus comprobaciones de ámbito declarado y referencia auditiva. La nueva interfaz evaluaría la cobertura acústica y la suficiencia de evidencia antes de proponer una comparación o sustitución. No alimentar al selector con una hipótesis convertida en una regla aprobada. |
| Trazar y cerrar | Candidatos, observaciones, propuesta y decisión de Fase 1 → registro auditable y referencia al final autorizado. | Ampliar o anexar metadatos a `Decision` en una versión futura, conservando su registro determinista y `write_decision()`. Reutilizar protección y cierre; observación no escribe finales. |

### Cobertura acústica: propuesta de evaluación para Fase 2

| Tipo | Qué debe registrar o evaluar |
|---|---|
| **Cobertura de observación** | Qué pasaje se analizó, su intervalo en la referencia temporal de la canción, los canales observados y las características que se pudieron estimar. Registrar qué regiones relevantes quedaron sin observar o con evidencia incompleta. |
| **Cobertura de comparación** | Para la pregunta concreta, si la base y el complemento tienen evidencia suficientemente equivalente: regiones e intervalos correspondientes, canales, característica, semántica y condiciones de medición comparables. Registrar diferencias y lagunas por candidato. Validar ambos archivos por separado no basta. |
| **Cobertura de revisión auditiva** | Qué pasajes y versiones de la base y del complemento se escucharon, qué prioridades perceptuales de SDV o SDI se evaluaron y cuáles quedaron sin revisar. Una medición técnica no amplía por sí sola la cobertura de escucha. |

Cada observación se vincularía con la canción y su rama, el candidato y checkpoint cuando correspondan, el archivo (identidad y hash cuando exista), el componente, la semántica y la configuración de origen. El registro incluiría método, versión y parámetros de análisis, valor y unidad si procede, estado (`observado`, `ambiguo`, `desconocido` o `no aplicable`) y limitaciones. El contraste vincularía esos registros de la base y el complemento con la pregunta concreta y distinguiría medición, indicio y escucha.

No se fijan umbrales, porcentajes ni pesos de cobertura. Los criterios de suficiencia quedan pendientes de experimentación y validación. Si la evidencia es incompleta en regiones o características relevantes, o no es comparable, se omite el contraste afectado, se solicita revisión cuando corresponda y se conserva la base válida. Una laguna no demuestra ausencia de un defecto ni superioridad de un complemento. Proyectar a `SongProfile` solo etiquetas respaldadas por un alcance definido; conservar también los hallazgos no decisivos en el registro anexo. No relajar el respaldo conservador de Fase 1 para ocultar incertidumbre.

```mermaid
flowchart TD
    M["Mezcla L/R y raíz elegida"] --> P["Observaciones y sus límites"]
    P --> V["SDV: Reverb Removal y necesidad vocal"]
    P --> I["SDI: Karaoke y necesidad instrumental"]
    V --> CV["Mantener, contrastar o revisar SDV"]
    I --> CI["Mantener, contrastar o revisar SDI"]
    CV --> DV["Decisión SDV con evidencia de la canción"]
    CI --> DI["Decisión SDI con evidencia de la canción"]
    DV --> R["Registrar ambos resultados y motivos"]
    DI --> R
```

**Política propuesta, aplicada por separado para cada rama:**

1. **Anclar en la base principal.** Si es válida, conservarla como referencia de comparación. Si falta o no pasa M1, pedir revisión; no fabricar un respaldo con otra familia ni sustituir por descarte. Si la otra rama sí tiene una base válida, conservar su decisión sin declarar cerrada la pareja.
2. **Incorporar un complemento para observar o comparar** solo ante una limitación identificable (propiedad afectada, pasaje, alcance y motivo), con candidato disponible, semántica adecuada, procedencia y coste aceptado. Una hipótesis sin observaciones pertinentes suficientes solo puede abrir una revisión explícita. No ejecutarlo automáticamente ni mezclar señales. Si no hay necesidad, usar la base sin evaluar complementos.
3. **Contrastar con la base en la misma canción.** Usar pasajes comparables y revisar también regiones sin el defecto. Un candidato que no pasa M1 no se selecciona. Desacuerdo sin explicación, semántica incierta, cobertura de comparación incompleta, incompatibilidad de referencia o criterios enfrentados se registran con el motivo y preservan la base válida. S04 no desempata; acuerdo alto puede ser error común.
4. **Sustituir únicamente para la canción y rama evaluadas.** Exigir candidato válido, indicios técnicos trazables y revisión auditiva comparativa de esa canción que confirme la mejora relevante sin pérdida material en las prioridades de la rama. Exigir que regla, checkpoint, modo de salida y componente coincidan con el ámbito de evidencia, y que el contraste y la escucha cubran los pasajes y prioridades pertinentes. La revisión debe estar asociada a los archivos y parámetros comparados; si estos cambian, exigir nueva evidencia. La base permanece identificada y disponible durante el contraste y la verificación. No activar esta transición a partir de una métrica, un benchmark de familia o una comprobación sintética.
5. **Emitir y explicar.** Registrar versión de la política, decisión y respaldo, motivo de la consulta y de cada descarte, evidencia disponible y faltante, conflictos, resultado de validación y referencias de revisión. Si falta evidencia o hay empate perceptual, mantener la base; si la base es inválida o inexistente, registrar revisión pendiente. Puede resultar una base en SDV y un complemento sustentado en SDI, o al revés; nunca transferir la decisión de una rama a la otra.

## 6. Integridad, riesgos y preguntas abiertas

**PROPUESTA DE DISEÑO.** La instrumentación observa L/R real; los cálculos Mid/Side solo producen descriptores. Nunca convertir el proyecto a mono ni duplicar un canal para simular estéreo. Toda adaptación necesaria deberá estar autorizada y quedar limitada a un intermedio con procedimiento, parámetros, origen y hash; si no se puede preservar estéreo real no hay ruta de entrega válida. Se conservan WAV float32, 44,1 kHz y estéreo en `Resultados_SDV-SDI` bajo la raíz elegida. No aplicar a los finales normalización, ganancia, EQ, compresión, limitación, clipping, dither, cambios de fase, polaridad, retardo o imagen. Mantener el orden de verificación, congelado, registro y limpieza, sin destructividad en esta etapa. El residual `R = Mix − (SDV + SDI)` sigue siendo diagnóstico posterior al cierre y con alineación declarada externamente; no se minimiza, reinyecta ni se usa para cambiar finales o elegir ganador.

| Riesgo o incógnita | Qué hacer |
|---|---|
| Evidencia circular y errores compartidos | Identificar procedencias y dependencia entre candidatos. Separar indicio, medida y escucha, y abstenerse si no hay corroboración suficiente. |
| Comparaciones sesgadas por nivel, desalineación, clips, semántica o región | Verificar referencia y cobertura antes de comparar; documentar condiciones de escucha, sin alterar finales. Un fallo de comparación se registra como tal. |
| Confundir coros o cola vocal con instrumento, o procesamiento agresivo con limpieza | Evaluar los pasajes protegidos de cada rama y revisar también los efectos fuera del pasaje problemático. |
| Disponibilidad, coste y permisos de modelos, guías o lectores | **DESCONOCIDO** hasta contar con inventario comprobado. Producir observaciones parciales y respaldo; no descargar ni ejecutar modelos por defecto. |
| Umbrales sin calibración, cambio de dominio y reproducibilidad | Medir estabilidad y errores de atribución con casos separados por canción; registrar versiones, parámetros, incertidumbre y alcance. Hasta validar, no convertir un indicador en regla de sustitución. |
| SDV/SDI cerrados bajo hash y espacios auxiliares | Reutilizar las verificaciones existentes. Conservar bases y candidatos para la comparación y recuperación mientras dure la ejecución; mantener después solo lo permitido por el contrato. No usar datos antiguos sin poder vincularlos al hash actual. |

## 7. Plan incremental y pruebas futuras

**PROPUESTA DE DISEÑO — no ejecutado.** Cada paso deja un resultado revisable. Las pruebas serían sobre señales sintéticas o metadatos de prueba en una implementación autorizada.

| Paso | Entrega futura pequeña | Pruebas sintéticas correspondientes |
|---|---|---|
| 1. Contrato e inventario | Definir esquema/versionado de observaciones, roles y procedencia; conectar el descubrimiento existente. | Manifiesto compatible, ausente o incompatible; patrones bajo una raíz distinta; semántica desconocida sin inferencia por nombre; candidato sin checkpoint o salida propia no reutilizada como entrada. |
| 2. Observadores directos | Exportar energía por bandas, envolvente/transitorios y descriptores L/R con cobertura; mantener fallos no destructivos. | Tonos por canal, silencio, impulso, decaimiento y tramos con distinta energía; verificar localización, reproducibilidad, canales conservados y ausencia de escrituras. Canales idénticos en un pasaje no prueban estéreo válido ni justifican duplicación. |
| 3. Contrastes con candidatos disponibles | Vincular observables equivalentes y proyectar desacuerdo; abstenerse si falta soporte. | Dos candidatos sintéticos con eventos coincidentes o desplazados, colas distintas y niveles diferentes; observaciones faltantes; guía con semántica equivocada; acuerdo que oculta un error común. Confirmar que no hay ganador por similitud. |
| 4. Política independiente | Conectar admisión de complementos y compuerta de sustitución al selector existente con registro reproducible. | Base suficiente, complemento solo diagnóstico, rama con base inválida, checkpoint fuera de ámbito, revisión liga hash erróneo, incertidumbre o conflicto, y una rama que conserva la base mientras la otra recibe una sustitución respaldada por metadatos simulados. |
| 5. Protección y preparación de evaluación | Verificar que la observación no altera el cierre e incorporar protocolo y criterios de revisión. | Hashes y L/R antes/después, fallo parcial sin limpieza, residuo diagnóstico fuera de la selección, y salida contenida en `Resultados_SDV-SDI`. Comprobar determinismo de trazas y motivos de fallback. |

**PENDIENTE DE VALIDACIÓN — criterios para estar listo para solicitar evaluación con audio real:**

- Diseño, registros de evidencia, política de abstención y protocolo revisados por Cris; propietaria o propietario autoriza de forma explícita la siguiente fase, con materiales y condiciones de uso acordados.
- Implementación posterior verificable con las pruebas sintéticas anteriores, conservación de invariantes, registros reproducibles y cobertura declarada. Cualquier métrica sin calibrar se queda como observación y no habilita sustitución.
- Checkpoints, configuraciones, roles de stems y disponibilidad comprobados; entornos y lectores no autorizados permanecen fuera. Preparar material representativo con voces, colas, densidades y ataques diversos, y separar ajuste de evaluación por canción.
- Protocolo de escucha comparativa ciega y auditable: base vs. complemento de la misma canción, pasaje y rama, condiciones de reproducción documentadas, registro de defectos y de ausencia de beneficio o daños, y regla de desempate que retiene la base. Definir límites y criterios antes de observar los resultados; no ajustar reglas sobre el material reservado.
- La aptitud para evaluar no demuestra mejora, ni habilita por sí sola el reemplazo de ninguna base. Los complementos no promovidos siguen disponibles como candidatos de estudio.

<!-- /coderabbit-ai-generated:v1 -->
