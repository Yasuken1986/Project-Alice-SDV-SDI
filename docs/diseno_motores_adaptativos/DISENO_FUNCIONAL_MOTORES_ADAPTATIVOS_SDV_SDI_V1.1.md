<!-- coderabbit-ai-generated:v1 -->

# Diseño funcional de los motores adaptativos SDV-SDI — V1.1

**Estado:** propuesta para auditoría de Cris y aprobación de Will. Solo diseño: no autoriza implementación, descarga de modelos, inferencias ni pruebas de audio. Las reglas, descriptores, candidatos y umbrales descritos como hipótesis requieren validación posterior. No se afirma que el sistema produzca el mejor resultado en todas las canciones.

## 1. Base y alcance

Esta revisión parte del [diseño funcional V1 aprobado](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/4f4d5bc457a58a9faa041d7b947ab7bf10d2706e/docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md). Incorpora la auditoría técnica y las decisiones operativas de Will. La integración V1.1 §§9.7–9.8 y el diseño V1 protegen los candidatos y los finales; esta revisión mantiene la protección durante la ejecución, limita la retención permanente tras un cierre satisfactorio y fija el formato que antes quedaba pendiente.

La especificación rectora es la [integración V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md), commit `bc80ee48a3850789ce78d53aedda051fcf626391`, en especial §§5–11. Se consultaron también:

- Alice, rama `Project-Alice`, commit `c45be88c800ad9ef2f9726795a28caa8c006f306`: [investigación](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md), [matriz](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/MATRIZ_COMPARATIVA_METODOS_CONSENSO_V1.csv) y [propuesta](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md).
- Gemini, en `main`: [investigación](../investigacion_consensos_gemini/INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md), [matriz](../investigacion_consensos_gemini/MATRIZ_METODOS_FUSION_Y_SELECCION_GEMINI_V1.csv) y [propuesta](../investigacion_consensos_gemini/PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md), presentes en el commit de referencia.

Cuando las investigaciones difieren, prevalece V1.1: por ejemplo, Wiener está diferido, la fusión temporal no es predeterminada y el residual se calcula solo después del cierre. Este documento concreta contratos y decisiones futuras; no modifica las fuentes. Usa `HIP` para hipótesis de diseño, `DES` para decisiones sin determinar y `PVA` para validación auditiva pendiente.

## 2. Decisión de arquitectura

Se proponen **dos motores de decisión independientes**, uno SDV y otro SDI, construidos con utilidades compartidas de caracterización, compatibilidad, diagnóstico y registro. Compartir herramientas no comparte decisiones: cada motor conserva su catálogo, reglas, parámetros, candidatos, selección, permisos de fusión y respaldo. La unidad inicial de selección es la **canción completa**; un mapa local puede orientar una revisión sin modificar secciones del audio.

- **SDV:** preservar voz humana, timbre, respiraciones, articulación, expresión, reverberación original, colas y espacio. Referencia y respaldo: **MVSEP Reverb Removal**.
- **SDI:** reducir voz principal y coros conservando cuerpo, ataques, transitorios, timbres, colas, reverberación instrumental y estéreo. Referencia y respaldo: **MVSEP Karaoke**.

Ambas bases son candidatas de comparación, no ganadoras universales. El nombre de una base no demuestra que conserve automáticamente todas las características deseadas: su comportamiento concreto sigue `PVA`. Un candidato adicional puede ser seleccionado sin obligar al otro motor a cambiar. Ninguna rama se calcula como complemento obligatorio de la otra.

```mermaid
flowchart TD
    X[Mezcla original] --> P[Perfil global y alertas locales M2]
    X --> CV[Catálogo y candidatos SDV]
    X --> CI[Catálogo y candidatos SDI]
    P --> SV[Selector SDV M4]
    P --> SI[Selector SDI M5]
    CV --> DV[Compatibilidad S06 y desacuerdo S04]
    CI --> DI[Compatibilidad S06 y desacuerdo S04]
    DV --> SV
    DI --> SI
    SV --> OV[Selección individual o fusión opcional]
    SI --> OI[Selección individual o fusión opcional]
    OV --> F[Generar, verificar y congelar SDV y SDI]
    OI --> F
    F --> R[Residual opcional solo diagnóstico]
    F --> L[Registrar y verificar metadatos]
    X --> R
    R --> L
    L --> C[Limpieza y confirmación]
```

## 3. Contratos entre componentes

| Componente | Recibe | Entrega y responsabilidad |
|---|---|---|
| Catálogo por objetivo | Identidad exacta de modelo/checkpoint, servicio, objetivo semántico y disponibilidad documentada | Lista de candidatos posibles, cobertura de voz/coros/reverb, parentesco conocido y límites o incógnitas. El nombre comercial no prueba capacidad. |
| M1 / S06 | Candidatos originales y sus metadatos | Validez individual y elegibilidad de cada conjunto **para una operación concreta**: A, B o C; motivos y verificaciones. Una incompatibilidad para fusionar no invalida por sí sola una selección individual. |
| M2 | Mezcla y, cuando existan, observaciones pertinentes | Perfil global y regiones señaladas, con dato disponible, desconocido o ambiguo y fundamento. No etiqueta calidad ni interpreta `Side` como reverb. |
| M3 / S04 | Candidatos semánticamente comparables, relaciones y resultado de S06 | Diferencias globales/locales, alertas de fase y diversidad conocida/desconocida. Observa; no genera audio ni vota un ganador. |
| M4 / M5 | Perfil, candidatos, diagnóstico y reglas independientes aprobadas | Por rama: `SELECCION_UNICA`, `FALLBACK_BASE`, `FUSION_CANDIDATA` o `REQUIERE_REVISION`; identidad y motivos. `FUSION_CANDIDATA` aún no es resultado aceptado. |
| M6 | Conjunto aprobado por el selector, S06 y configuración explícita | Resultado **intermedio** de un complemento de fusión habilitado; registra padres y parámetros. Puede rechazar la operación. |
| M8 / M9 | Decisiones y artefactos; finalmente ambos resultados congelados | M8 registra procedencia y decisiones. M9 calcula el residual sobre los finales exactos y produce un informe de solo lectura. |

### 3.1 Catálogo ampliable por objetivo

Cada entrada identifica, cuando se conozcan, el nombre exacto del modelo y checkpoint, su objetivo de separación, capacidades y limitaciones, semántica de cada salida (p. ej., voz principal, coros, colas), evidencia que justifica incorporarlo y relación conocida con otros modelos (p. ej., familia, arquitectura o datos compartidos). Los campos sin evidencia se registran como desconocidos. El catálogo admite nuevas entradas justificadas sin cambiar los selectores; registrar un modelo no lo habilita para seleccionar o fusionar automáticamente. Las dos referencias de §2 bastan para definir el catálogo inicial sin inventar checkpoints ni incorporar modelos sin evidencia.

M1 comprueba S06 antes de S02/S04 y de cualquier fusión. Para selección individual verifica integridad y objetivo de cada candidato; para comparaciones o fusión verifica además compatibilidad entre los participantes. S06 no decide la calidad perceptual. Los cálculos locales futuros se plantean por bloques con herramientas numéricas ligeras, **sin librosa**; ejecución pesada y disponibilidad de servicios son cuestiones para una autorización posterior.

## 4. Flujo de decisión propuesto

1. **Caracterizar la mezcla.** M2 obtiene un perfil por canción y alertas por región con los indicadores de §5. Conserva también las incertidumbres, incluido el caso de ausencia de señal suficiente.
2. **Preparar opciones por rama.** El catálogo propone la base correspondiente y, cuando una regla aprobada y el coste permitido lo justifiquen, candidatos adicionales del mismo objetivo. La lista de trabajo es una propuesta; que un descriptor exista no demuestra que deba ejecutarse un modelo.
3. **Comprobar candidatos.** M1 registra procedencia y semántica; excluye archivos inválidos. Antes de una comparación o fusión M1/M3 verifican compatibilidad y fases. Se preservan los originales y las salidas base.
4. **Observar desacuerdo.** M3 resume diferencias globales y señala regiones relevantes en candidatos comparables. Un único candidato implica `desacuerdo no disponible`, no acuerdo perfecto. Parentesco desconocido implica diversidad desconocida.
5. **Decidir por rama.** M4/M5 consultan políticas distintas, versión de reglas y evidencia disponible. Prefieren un candidato íntegro cuando la evidencia sea insuficiente o haya conflicto. Una regla puede proponer una alternativa individual solo para perfiles y condiciones cubiertos por validación perceptual previa; fuera de cobertura o sin reglas aprobadas se utiliza la base disponible y se registra la incertidumbre. La persona revisora puede elegir una alternativa íntegra antes del cierre y dejar constancia.
6. **Evaluar una fusión solo si corresponde.** El selector puede solicitar a M6 una candidata experimental si existe una razón acústica concreta, se cumplen los requisitos de §7 y hay autorización para la etapa. La fusión se compara con la selección individual y la base; compatibilidad no demuestra mejora. Si no hay evidencia o aparece un riesgo sin resolver, se rechaza y se conserva el candidato íntegro.
7. **Entregar las decisiones de cada rama.** La selección individual queda disponible como respaldo antes de evaluar cualquier fusión. Si no existe un candidato válido, la rama queda pendiente de revisión o de una nueva entrada; no se usa la otra rama para inventar el resultado.
8. **Generar los entregables y cerrar la ejecución.** Aplicar la secuencia obligatoria de §10.4, incluida la verificación previa al congelado y la limpieza posterior al registro verificado. El residual, cuando corresponda, se calcula sobre los dos finales congelados.

Una revisión antes del cierre puede usar los candidatos conservados temporalmente. Después de una ejecución completada, una revisión que necesite candidatos eliminados requerirá generarlos de nuevo en otra ejecución. Los resultados ya cerrados no se sustituyen ni se editan.

## 5. Caracterización y reglas iniciales de investigación

Los descriptores acústicos y las reglas de selección son inicialmente **hipótesis**. El motor no puede afirmar que identifica automáticamente el mejor modelo para cualquier canción: una decisión automática a favor de una alternativa necesita evidencia auditiva previa para ese perfil, objetivo y candidato. Sin una regla validada aplicable, el selector conserva la base válida de su rama como respaldo y registra la incertidumbre y el motivo; si la base no está disponible o no es válida, solicita revisión. Las reglas se versionan por rama con su alcance, evidencia y exclusiones, de modo que resultados de pruebas reales puedan ampliar su cobertura sin cambiar los selectores. Los valores, métodos concretos, rangos de validez y reglas de cobertura están `DES`; los umbrales no se inventan. Cada registro debe incluir región observada, disponibilidad y causa de ambigüedad.

| Indicio | Utilidad propuesta | Fallo posible y respuesta |
|---|---|---|
| Densidad y distribución de energía por banda | Identificar arreglos dispersos o densos y proponer comparaciones relevantes para cada objetivo. | Energía no identifica instrumentos ni calidad; mezcla comprimida puede falsear el perfil. Ante ambigüedad, no elegir un modelo por este dato aislado. |
| Actividad y cambios de dinámica | Señalar entradas, silencios y cambios de arreglo; escoger pasajes para revisión. | Un cambio musical legítimo no implica fallo del separador. No conmutar por ventanas en Nivel 1. |
| Transitorios y persistencia de colas | Señalar pasajes sensibles a ataques o decaimientos para comparar candidatos. | Una cola sostenida puede proceder de instrumentos; no atribuirla automáticamente a la voz. |
| Indicios de voz principal, coros y dobles | Proponer alternativas con cobertura semántica pertinente y regiones de escucha. | Confusión con instrumentos y coros abiertos; `desconocido` o conflicto activa revisión, no supresión. |
| Distribución estéreo Mid/Side | Describir cambios espaciales entre originales y candidatos. | Side contiene fuentes y ambiente diversos; no equivale a reverberación ni es una puntuación de amplitud correcta. |
| Desacuerdo entre candidatos | Destacar interpretaciones divergentes globales y locales. | No identifica cuál acierta; los modelos relacionados pueden compartir errores. Registrar parentesco y revisar. |

**Reglas de enrutamiento propuestas (`HIP/PVA`):**

- Si hay indicios fiables de colas vocales importantes, SDV propone comparar la base con una alternativa cuya cobertura vocal y reverberación estén documentadas; protege respiraciones y colas en la evaluación. No se declara ganadora una familia por su nombre.
- Si hay indicios de coros o armonías, ambas ramas comprueban qué incluye cada salida. Para SDV se revisa que no falten voces deseadas; para SDI se revisa contaminación coral y posibles pérdidas instrumentales. `dry`, `lead` y `lead + backing` no son intercambiables automáticamente.
- Si hay ataques prominentes o instrumentos confundibles con voz, SDI propone contrastar candidatos instrumentales apropiados y revisar simultáneamente ataque, cuerpo y fuga vocal. Menos energía por sí sola no significa menos contaminación.
- Ante desacuerdo amplio, objetivos incompatibles, señales ambiguas o reglas sin cobertura: rechazar fusión y conservar un candidato íntegro. En SDV se prioriza preservar la voz y sus colas; en SDI se busca reducir voz solo sin riesgo evidente de destruir ataques, transitorios o cuerpo.

Los observadores Mel-Band RoFormer para voz y HT-Demucs FT para instrumental son **familias de contraste documentadas en V1.1**, no selecciones automáticas ni prueba de rendimiento de un checkpoint concreto. Una política futura solo podrá relacionar perfil y candidato cuando especifique evidencia de escucha, cobertura y tratamiento de casos fuera de distribución.

## 6. Consenso, incertidumbre y selección individual

El consenso es un **servicio diagnóstico**, no una votación. M3 compara candidatos de la misma semántica mediante resúmenes de dispersión y diferencias localizadas, con la representación y escala declaradas. Reporta cobertura temporal/espectral, faltantes, relaciones conocidas y regiones de alerta; no convierte un promedio global en ausencia de defectos locales.

- Desacuerdo alto indica interpretaciones distintas, no cuál es correcta. Un candidato minoritario puede ser el único que conserve una respiración o un ataque.
- Acuerdo alto tampoco prueba corrección: arquitecturas, datos o sesgos compartidos pueden producir el mismo error. Checkpoints distintos no equivalen a fuentes independientes.
- El selector individual usa una política de reglas explícitas por objetivo, apoyada en evidencia auditiva previa para el perfil cubierto y en controles de riesgo; no ordena candidatos por una métrica perceptual aislada. Si no hay una regla aplicable, conserva la base y señala que la elección es provisional. La selección manual razonada puede escoger otra copia íntegra.
- El registro distingue `observación`, `regla aplicada`, `evidencia de cobertura`, `elección` y `motivo de rechazo`; las alertas nunca se presentan como probabilidad calibrada de calidad.

**Tabla determinista de decisión por rama** (`HIP`; necesita reglas validadas y aprobación):

| Condición observable | Resultado del selector |
|---|---|
| No existe candidato válido, incluida la base | `REQUIERE_REVISION`; no generar una salida ficticia. |
| Solo existe la base válida | `FALLBACK_BASE`; anotar que no hubo contraste. |
| Hay candidatos válidos, pero perfil, cobertura o reglas no permiten diferenciarlos | `FALLBACK_BASE` si está disponible; de lo contrario `REQUIERE_REVISION`. Ofrecer los candidatos íntegros para revisión. |
| Una sola regla aplicable y validada recomienda un candidato íntegro para el perfil y objetivo, y sus controles no plantean riesgo no resuelto | `SELECCION_UNICA` del candidato indicado; registrar regla, evidencia y restricciones. La misma lógica admite seleccionar la base. |
| Dos reglas aplicables conducen a candidatos distintos, o una regla detecta peligro para una propiedad protegida | No combinar ni resolver por votos; `FALLBACK_BASE` si la base es válida, más alerta de revisión; si falta o no es válida, `REQUIERE_REVISION`. La revisión humana puede elegir otra alternativa íntegra. |
| Se plantea una fusión con motivo concreto, evidencia aplicable y S06 en A | `FUSION_CANDIDATA` para comparación; solo aceptar tras el procedimiento de §7.2. Ante rechazo, recuperar la selección individual anterior. |

**Ejemplos de aplicación, no resultados medidos:** en una canción con colas vocales y una regla auditivamente validada para ese perfil, SDV puede elegir el candidato que dicha regla recomienda; si las colas son ambiguas, conserva la base y solicita revisión. En la misma canción, SDI puede mantener Karaoke o elegir otra salida según su propia regla para voz y transitorios. Si ambos candidatos instrumentales discrepan y uno amenaza ataques, el desacuerdo no habilita fusión: se conserva una alternativa íntegra y se revisan los pasajes.


## 7. Habilitación y evaluación de fusiones

### 7.1 Compuerta S06

Para **cada grupo y operación**, examinar conjuntamente semántica, representación, escala, fase relativa, polaridad, retardo residual y estabilidad local temporal y espectral:

- **A — APTO PARA FUSIÓN:** los participantes cumplen los requisitos de la operación. Es una condición necesaria, no una garantía de calidad.
- **B — APTO TRAS TRANSFORMACIÓN INTERMEDIA:** se identificó una incompatibilidad que podría corregirse en una copia derivada, con finalidad, límites y procedencia registrados. La transformación debe estar permitida y ser técnicamente justificada. Se repite la verificación completa y el resultado debe ser A para fusionar; si falla o sigue incierto, no se fusiona.
- **C — NO APTO PARA FUSIÓN:** incompatibilidad no resuelta o evidencia insuficiente; seleccionar una salida individual íntegra o la base.

Fase opuesta puede tener coherencia de magnitud alta y cancelarse al combinarse. Por ello `|γ|`, una correlación o una igualación de niveles no bastan. No se corrigen fase, polaridad o ganancia indiscriminadamente; las transformaciones permitidas afectan solo a intermedios y nunca a originales ni finales.

### 7.2 Motivo y decisión

Además de A, el selector debe registrar: objetivo y defecto concreto que la fusión intenta resolver; participantes y su diversidad conocida; método, representación, parámetros y riesgos; alternativa individual de respaldo; y evidencia previa aplicable que justifique el experimento. La fusión se produce como candidata intermedia, nunca como sustitución de originales.

Una fusión solo se considera mejora cuando una **comparación auditiva humana posterior, controlada y por objetivo** muestra ventaja en el problema buscado sin deterioro relevante en las propiedades protegidas. Las comprobaciones automáticas pueden señalar anomalías y rechazar propuestas, pero no demostrar mejora perceptual. Si no hay evidencia suficiente, si los candidatos son incompatibles o si la comparación es desfavorable o ambigua, se conserva la selección individual. La activación operativa futura depende de una política aprobada y de evidencia aplicable; A por sí solo nunca activa la fusión.

### 7.3 Pesos adaptativos S03

Los pesos son **parámetros de combinación**, no puntuaciones de calidad. Su cálculo, dominio, reglas, límites, normalización, participantes, versión y datos que los activaron deben ser explícitos y auditables; no se fija aquí ningún valor validado. M4/M5 autorizan o rechazan su uso y M6 los aplica únicamente a candidatos elegibles. Si falta una regla validada, un descriptor es ambiguo o los pesos no pueden justificarse, no se genera la fusión. Los pesos no cambian archivos finales ya cerrados.

## 8. Métodos por etapa

| Estado | Método y función | Condición / límite |
|---|---|---|
| **Núcleo** | S01 bases y selección individual íntegra; S02 reglas interpretables; S04 desacuerdo; S06 elegibilidad; S10 selectores independientes; S05 residual; S11 Nivel 1. | S02 requiere reglas y cobertura auditiva antes de preferir automáticamente una alternativa. Las bases siguen disponibles como respaldo. |
| **Experimental, desactivado inicialmente** | S03 pesos; S07 máscaras nativas o mapas compatibles; S08-A combinación lineal compleja; S09 Huber o mediana geométrica compleja. | S07 exige máscaras realmente disponibles y misma semántica/geometría; no reconstruir una máscara desde WAV como si fuera nativa. S08-A no es Wiener y no es predeterminada. S09 exige al menos tres candidatos comparables y diversos, distancia, representación, dimensiones y continuidad temporal/espectral definidos; su ventaja es `PVA`. |
| **Diferido** | S08-B Wiener/MWF; selección aprendida, MoE y calibración de confianza; Nivel 2 por secciones; fusión entre bandas/multirresolución. | Wiener exige especificación completa de V1.1 §9.3; las opciones aprendidas necesitan datos y validación. Nivel 2 exige evidencia de insuficiencia de Nivel 1 y validación de transiciones y colas. |
| **Excluido del núcleo** | `avg_wave` como predeterminado, mínimos/máximos por bin como estrategia principal, Nivel 3 cuadro a cuadro, votación mayoritaria como verdad, una métrica automática como juez y reinyección del residual. | Una comparación experimental acotada de `avg_wave` no equivale a convertirlo en comportamiento predeterminado. No se usa residual para corregir finales. |

En S09, con dos puntos distintos la mediana geométrica no es única: cualquier punto del segmento minimiza la suma de distancias. No se la describe como necesariamente igual al promedio. Ni S09 ni más modelos eliminan los errores compartidos.

## 9. Comparación futura y criterios de aceptación

**Nada de este protocolo se ejecuta en esta fase.** Tras la autorización correspondiente, se propone:

1. Seleccionar canciones representativas de los perfiles relevantes, incluyendo casos mixtos y difíciles, y separar las usadas para ajustar reglas de las usadas para evaluar generalización. Registrar incertidumbre de los perfiles y versiones de candidatos.
2. Comparar por separado SDV y SDI, con presentación ciega y orden controlado, la base, la selección individual y, cuando proceda, cada fusión candidata. Comparar versiones preservadas; una reducción de nivel no demuestra una mejora. Las condiciones de escucha y cualquier compensación de reproducción deben documentarse sin modificar los archivos finales.
3. En SDV revisar timbre, inteligibilidad, respiraciones, consonantes, expresión, colas, reverb y espacio. En SDI revisar voz principal, coros, voz fantasma, cuerpo, ataques, transitorios, timbres, colas y estéreo. Registrar artefactos nuevos y pasajes donde una alternativa sea peor, además de los casos favorables.
4. Aceptar una regla o método para una cobertura definida solo si la escucha muestra el beneficio buscado y no detecta perjuicio relevante en las propiedades protegidas; dejar constancia de resultados ambiguos, desacuerdos entre oyentes y casos fuera de cobertura. La regla exacta de aceptación y su alcance se acordarán antes de evaluar; están `DES/PVA`.
5. Conservar diagnósticos de desacuerdo y residual como indicios revisables. Su valor, falsos positivos y falsos acuerdos también requieren evaluación; no sirven de sustituto de escucha ni prueban que algo eliminado fuera voz.

Si una elección no satisface, se puede comparar otra copia íntegra o proponer una nueva ejecución, usando candidatos aún disponibles o generándolos de nuevo en otra ejecución, sin cambiar los cierres anteriores. No se usa la prueba para exigir que SDV y SDI sumen exactamente la mezcla.

## 10. Almacenamiento, protección y limpieza

### 10.1 Formato e inmutabilidad

SDV, SDI y el residual cuando se conserve se almacenan en **WAV de 32 bits en coma flotante (float32)**, no WAV PCM entero ni formatos con pérdida. La escritura conserva los valores de las muestras en la precisión float32, incluidos los picos superiores al nivel nominal: no se reescala, normaliza, aplica ganancia, limita ni recorta. La extensión `.wav` por sí sola no acredita el formato: se verifica la codificación real al releer el archivo.

Una vez cerrados, SDV y SDI quedan inmutables. No se aplica compresión dinámica, ecualización, filtrado, reducción de ruido, modificación de reverberación, dither ni ajustes de fase, polaridad, retardo o estéreo. Las transformaciones justificadas de intermedios siguen sujetas a §7. El residual `R = Mix - (SDV + SDI)` es exclusivamente diagnóstico: no modifica los finales, no se reinyecta y no fuerza la reconstrucción de la mezcla.

### 10.2 Ruta y nombres

En cada ejecución el usuario proporciona la ruta de la carpeta con los archivos originales. El motor lee las entradas desde esa ruta y guarda sus resultados bajo la subcarpeta propia `Resultados_SDV-SDI`, dentro de la carpeta indicada. La raíz no se fija en el código. Los archivos generados quedan separados de los originales.

| Entregable | Nombre obligatorio |
|---|---|
| Voz | `titulo_de_la_cancion_(SDV).wav` |
| Instrumental | `titulo_de_la_cancion_(SDI).wav` |
| Residual, si se genera | `titulo_de_la_cancion_(Residual).wav` |

El título procede de la canción de entrada, sin la extensión del archivo original. Solo se adaptan los caracteres no válidos para nombres de archivo. Si una nueva ejecución o un título adaptado producirían una colisión, se usa un subdirectorio propio para esa ejecución dentro de `Resultados_SDV-SDI`: se mantienen los nombres exigidos y se evita sobrescribir entregables cerrados.

### 10.3 Retención y procedencia

Durante la ejecución se conservan intactos la salida base de cada rama y los candidatos necesarios para comparación, respaldo o recuperación. M8 distingue las seis clases de V1: salida base original, candidatos adicionales originales, candidato seleccionado, representaciones intermedias transformadas, resultados intermedios de fusión y finales cerrados. Los archivos de entrada del usuario quedan fuera del conjunto de limpieza, incluso si un original está dentro de una ruta usada para resultados.

Después de una ejecución completada correctamente solo se conservan de forma permanente:

1. El SDV final.
2. El SDI final.
3. El residual, si se genera.
4. Los JSON y metadatos pequeños necesarios para identificar la ejecución, los modelos y checkpoints, decisiones (incluidas incertidumbres y respaldos), parámetros, procedencia y hashes SHA-256 de los resultados.

M8 conserva la referencia y la procedencia de los candidatos usados aunque el audio temporal ya no exista; registra sus identidades, hashes cuando correspondan, relaciones entre artefactos y estados A/B/C y reverificaciones. Los metadatos distinguen los archivos retenidos de los temporales y registran el estado del residual (guardado, no solicitado o no computable). No se usan metadatos para guardar copias de audio o representaciones pesadas.

### 10.4 Orden obligatorio de cierre y limpieza

1. **Generar** SDV y SDI conforme a las decisiones independientes.
2. **Verificar** que ambos archivos existen, son legibles y corresponden a WAV float32.
3. **Cerrar y congelar** ambos resultados verificados.
4. **Calcular el residual** si corresponde, usando solo los finales exactos congelados y la mezcla original, sin modificar los archivos finales. Si no es computable, registrar `AUDITORIA_RESIDUAL_NO_COMPUTABLE`.
5. **Registrar** resultados, decisiones, modelos, procedencia, parámetros y hashes en metadatos pequeños.
6. **Verificar el registro**: cotejar los archivos que se deben conservar con sus entradas, rutas y hashes. Un residual guardado también debe ser legible y WAV float32.
7. **Eliminar los temporales pesados** de la ejecución: máscaras, guías, representaciones auxiliares, intermedios grandes, candidatos de audio ya innecesarios (incluidas copias de respaldo generadas por el motor), resultados temporales de fusiones y demás archivos pesados prescindibles.
8. **Confirmar el contenido** del espacio de resultados de la ejecución: solo quedan los entregables y metadatos permitidos. Si quedan temporales, registrar la limpieza como incompleta.

**Protección ante fallos:** si falla la generación, verificación o cierre de SDV o SDI, se bloquea la limpieza destructiva y se conservan los temporales útiles para recuperación o revisión. Tampoco se habilita la limpieza si faltan entregables esperados o su registro no se ha podido verificar. La limpieza se limita a archivos temporales generados e identificados para esa ejecución; nunca borra entradas del usuario, resultados cerrados ni archivos de otras ejecuciones.

## 11. Orden recomendado de implementación futura

Las etapas son una propuesta de orden, **no autorizaciones**:

1. **Protección y cierre:** contratos de candidatos, copias intactas, procedencia, verificación de WAV float32, finales inmutables, residual posterior al congelado y limpieza condicionada al registro verificado. Permite operar solo con las bases.
2. **Observación:** perfil de Nivel 1 con incertidumbre; S06 y S04 con diagnósticos locales sin modificar audio. Mantener incógnitas y controles por operación.
3. **Selección independiente:** M4 y M5 con reglas versionadas, selección individual, respaldo, revisión y casos sin candidato válido. Incorporar alternativas únicamente con evidencia de cobertura aplicable.
4. **Fusiones opcionales:** complementos S07, S08-A y S09 y pesos S03 detrás de las compuertas, con comparaciones auditivas controladas y capacidad de rechazo. S08-B no bloquea esta etapa.
5. **Extensiones:** estudiar Nivel 2 por secciones solo cuando una limitación concreta de Nivel 1 esté demostrada y se validen transiciones sin cortar colas. Reconsiderar métodos diferidos solo con sus requisitos satisfechos.

## 12. Incertidumbres abiertas

- Precisión de descriptores de voz, coros, reverberación y densidad en mezclas reales, especialmente densas o comprimidas; cobertura y errores de cada regla (`DES/PVA`).
- Capacidad real y semántica exacta de cada modelo/checkpoint, disponibilidad de máscaras nativas y parentesco o errores compartidos (`DES`).
- Si la selección por canción mejora a las bases en perfiles específicos sin degradar otros; valor de los mapas de desacuerdo y del residual como alertas (`PVA`).
- Si alguna fusión mejora perceptualmente a una selección individual y si sus parámetros y continuidad protegen respiraciones, colas y transitorios (`DES/PVA`).
- Rangos, umbrales, reglas de aceptación y necesidad de adaptación por secciones (`DES/PVA`).

**Próximo paso:** auditoría de Cris y aprobación de Will. Cualquier implementación, prueba o procesamiento requerirá autorización posterior explícita.
