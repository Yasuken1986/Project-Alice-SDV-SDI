<!-- coderabbit-ai-generated:v1 -->

# Contrato de la compuerta de compatibilidad muestra a muestra SDV/SDI V1

**Estado:** propuesta para revisión. No hay mecanismo operativo aprobado de admisión muestra a muestra en el commit de partida `f0a0e6dd6db189733c96639fa06da2154965635a`.

## 1. Alcance y frontera

La compuerta decide sobre **una operación concreta**: SDV = Mix − estimación instrumental; SDI = Mix − estimación vocal. Comprueba si el sustraendo se puede aplicar en las mismas coordenadas de muestra del Mix y bajo las condiciones numéricas, semánticas y de procedencia declaradas. `ADMISSIBLE` habilita esa operación dentro del alcance acreditado; no elige candidato ni certifica calidad musical. Una estimación compatible aún puede contener fugas, artefactos o material que no corresponda al componente deseado.

En la estructura actual, `operations_for` registra operaciones de una receta y comprueba identidad, semántica y geometría de lecturas completas. La admisión de `_assess` y la resta de `render_synthetic` se limitan a fixtures en memoria. Las pruebas existentes cubren signos, procedencia, compuertas de derivación, rechazo de registros MATA como autorización y veto de evidencias sintéticas sobre archivos reales. Los estados de este documento son los de una **futura compuerta independiente**: no sustituyen a `SYNTHETIC_ADMISSIBLE`, a los estados del selector ni a los estados MATA.

Referencias: [motores y pruebas en la revisión de partida](../../alice_sdv_sdi/README.md), [contrato MATA–motores V1](CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md) y [maestro de continuidad §14](../SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md). Se consumen los registros de lectura y las condiciones operativas establecidas; esta propuesta no reabre la preparación ni la alineación general del material.

## 2. Solicitud, identidad y registro de evidencia

| Registro | Datos mínimos propuestos |
|---|---|
| Solicitud | Versión del contrato; identificadores de canción, ejecución e intento; motor, candidato, receta versionada y paso; operandos ordenados con signo y sus referencias; intervalo `[0, N)` en frames, L/R y rejilla del Mix. En V1 debe cubrirse la operación completa. |
| Mix | Identificador estable del artefacto, hash SHA-256 de los bytes exactos y referencia a la copia verificable e inmutable. Un título, una ruta de disco o un identificador de canción no sustituyen al hash. Vincular también el hash del archivo efectivamente cargado si difiere del Mix de referencia. |
| Estimación | Identificador y hash SHA-256 del artefacto; ejecución y pasada MVSEP, proveedor, familia, modelo, checkpoint y versión, hash de configuración efectiva y sus opciones pertinentes (por ejemplo, `add_opt2` para Karaoke). Identificador nativo del stem, función instrumental o vocal y evidencia de semántica confirmada para ese uso. |
| Derivación | Identidad versionada del grafo, hashes de hojas, orden, signos y pasos. Si se materializa un intermedio, identificar y verificar también sus bytes. Para un intermedio no materializado, vincular la evidencia al grafo y representación especificados; un identificador del grafo no es un hash de audio. Exigir admisión propia para cada operación interna y para la resta final. |
| Evidencia | Identificador, emisor y autoridad para ese tipo de verificación, ámbito operativo o sintético, método y versión, hashes y operación a los que se vincula, cobertura por canal e intervalo, observación, incertidumbre, conclusión y referencia verificable al registro original. Conservar discrepancias y evidencia faltante. |
| Respuesta | Estado único, causas por criterio, alcance verificado, referencias y versiones, faltantes concretos e identificación de la operación. Solo `ADMISSIBLE` entrega un permiso ligado a esa identidad; sin permiso no se ejecuta la resta. |

La cadena mínima es Mix exacto → entrada efectiva registrada → pasada y configuración → salida nativa → estimación y, si procede, derivaciones → operación propuesta. Una diferencia entre la entrada efectiva y el Mix exige procedencia que explique esa relación y evidencia aplicable a ambos; un origen no demostrable no satisface el criterio. El consumidor futuro debe verificar antes de usar el permiso que sigue operando sobre los mismos artefactos inmutables, receta, soporte y versiones, y abstenerse si no puede garantizarlo. No reutilizar el resultado tras sustituir un archivo o cambiar un operando, su signo, el modo o la versión del método aplicable.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b2a032584cb73771f405c1b5384295519d13169e6cfdfaae6c756e9c39361a4d -->

## 3. Criterios de admisión (todos obligatorios)

| Criterio | Evidencia suficiente para ese criterio | Evidencia insuficiente o resultado negativo |
|---|---|---|
| Identidad y procedencia | Lecturas completas y hashes verificados; cadena de procedencia asociada a la entrada y a la salida exactas. | Referencias sin acreditar dejan el criterio pendiente. Hash verificado distinto del esperado bloquea esa solicitud. |
| Semántica | Confirmación trazable del stem o resultado derivado: estimación instrumental de alcance adecuado para SDV, estimación vocal de alcance adecuado para SDI. | Un nombre de archivo, etiqueta de familia o stem parcial no acredita el rol. Un rol confirmado contrario a la operación es incompatible. |
| Estructura e integridad | Resultados de lectura reutilizables para la representación acordada: frecuencia común conforme al maestro (44,1 kHz), dos canales reales identificados en orden L/R, igual número de frames y forma `(N, 2)` sin huecos, y muestras finitas. `N` frames son `N` muestras por canal. Declarar tipo flotante interno soportado, unidades, escala y versión de decodificación; registrar la representación ya existente, sin conversiones correctivas. | Cabeceras coincidentes no acreditan contenido, orden efectivo, finitud ni sincronía. Discrepancias confirmadas de geometría, canales intercambiados o NaN/Inf son incompatibilidades; lectura incompleta deja evidencia sin acreditar salvo que demuestre un defecto concreto. |
| Correspondencia de índices temporales | Mapeo verificable de entrada a salida o controles calibrados con referencias temporales conocidas. Para ambos canales, el índice `n` debe representar el mismo instante en toda la operación, sin retardo entero ni fraccional sin resolver, recortes, deriva o discontinuidades. | Igual duración, inicio aparente, lag cero de envolvente o cabeceras coincidentes no establecen ese mapeo. Incluso un mapeo correcto no acredita fidelidad de fase del componente. |
| Polaridad | Evidencia de que el camino conserva el signo de referencia del componente o de que las inversiones contempladas están documentadas y son compatibles con el signo exacto de la receta. Se puede comprobar con trazas de la cadena de signo o con estímulos de polaridad conocida y controles de inversión por canal. | El signo de la correlación entre stem y Mix no basta: el Mix contiene otros componentes. Una inversión no contemplada y confirmada es incompatible. |
| Escala de amplitud | Evidencia de unidades y referencia de ganancia compatibles para el componente, mediante trazabilidad de los factores aplicados o niveles conocidos y controles adecuados al camino. Debe descartar cambios de escala no contemplados, incluidos cambios dependientes del nivel cuando el proceso pueda introducirlos. | Los niveles globales del Mix y el stem no tienen por qué coincidir. Igual formato flotante no acredita ganancia compatible. Un cambio no contemplado y confirmado es incompatible. |
| Fidelidad de fase del componente | Evidencia de que la estimación conserva las relaciones de fase pertinentes respecto del componente que se pretende retirar, por canal y en el soporte acreditado. Requiere un análisis verificable que cubra el comportamiento del estimador y sus transformaciones relevantes, o referencias conocidas del componente y calibración específica que permita separar los efectos del camino de las diferencias propias de la separación. | La coincidencia de índices, la polaridad correcta y la escala compatible no demuestran fidelidad de fase. Una comparación con el Mix completo, o trazas que solo acreditan transporte y latencia, no permiten aislar la fase del componente. Las alteraciones incompatibles confirmadas bloquean la resta; si no se pueden distinguir, el criterio queda sin acreditar. |
| Pasos y calibración | Evidencia operativa con alcance de familia, modelo, checkpoint, versión, configuración, rol, modo, camino completo y operación, más el vínculo verificable a esta pasada y a los artefactos exactos. Cada derivación debe haber satisfecho su propio contrato. | Misma pasada o mismo Mix solo respaldan procedencia. La calibración de otro modo o familia, una medición parcial o un paso interno sin verificar no habilitan el resultado final. |

## 4. Qué puede acreditar una resta real

La admisión futura requiere **dos acreditaciones independientes**, además de la identidad, semántica e integridad:

1. **Acreditación del camino para una configuración concreta.** Una autoridad designada debe aprobar un método versionado por familia, modelo, checkpoint, versión, opciones efectivas, stem, modo y cadena relevante de decodificación, separación, reconstrucción y exportación. Debe registrar, para cada una de las cuatro propiedades, qué evidencia la sustenta, qué cubre y qué queda fuera. No extrapolar a otro modo, configuración, familia o uso sin evidencia aplicable.
2. **Verificación de la pasada y de los artefactos exactos.** Un verificador autorizado debe vincular la configuración y el camino efectivamente usados con la acreditación, la solicitud y los hashes del Mix, la entrada efectiva, el sustraendo y las dependencias pertinentes. El vínculo debe cubrir ambos canales y el intervalo completo, y descartar cambios de camino, procesamiento adicional o sustitución de archivos. Un manifiesto verificable de la pasada puede establecer ese vínculo aun sin trazas internas completas. Una calibración válida del camino, por sí sola, no demuestra que se empleó en esa pasada. Compartir Mix o familia tampoco acredita ese vínculo.

Para acreditar el camino se admiten dos vías, solas o combinadas, siempre que cubran los mismos requisitos:

| Vía | Qué puede aportar | Límite |
|---|---|---|
| Trazas o documentación verificable | Registros versionados que permitan comprobar el mapeo de índices, los signos y factores de escala, y el comportamiento de fase atribuible al camino. Si la evidencia solo describe una parte del proceso, se acredita únicamente esa parte. | La descripción del contenedor, la latencia declarada o una documentación de proveedor sin alcance verificable no demuestran la fidelidad de fase del componente estimado. |
| Calibración externa controlada | Cuando las trazas internas no bastan, usar mezclas de prueba con componentes conocidos y referencias independientes, estímulos que el estimador realmente conserve y controles negativos por propiedad: retardo entero y fraccional, deriva y huecos; inversión; ganancia o escala dependiente del nivel; y alteraciones de fase que mantengan la rejilla temporal. Registrar configuración exacta, estímulos, método, incertidumbre, límites de detección y dominio de aplicación. | No extrapolar a material o condiciones fuera del alcance demostrado. Un estímulo suprimido por el modelo deja la prueba inconcluyente. Tampoco se deduce la fase de un componente real comparándolo exclusivamente con el Mix. Cualquier tolerancia futura deberá justificarse y aprobarse para ese dominio; no hay umbrales universales. |

**Ejemplo de decisión:** un registro puede demostrar que ambos archivos comparten origen temporal e índice de frame, mientras la calibración detecta un cambio de fase dependiente de frecuencia en el componente de referencia. Si el cambio está confirmado como incompatible con la operación, corresponde `INCOMPATIBLE`. Si la fase queda sin acreditar y existe una comprobación concreta pendiente, corresponde `REVIEW_REQUIRED`; si no hay una vía concreta de resolución, `ABSTENTION`. La misma distinción se aplica a cualquier otra propiedad necesaria sin evidencia suficiente. El permiso no certifica la exactitud musical del stem. Los métodos, autoridades y la cobertura operativa por configuración siguen pendientes de aprobación.

BS-Roformer, Mel-Band RoFormer, BS PolarFormer, SubRoformer, Reverb Removal y Karaoke pueden presentar candidatos para **ambos** motores si acreditan el rol correspondiente. No se presupone que un modelo entregue ambos stems. Un candidato de otra pasada o familia puede evaluarse por separado contra el Mix con su propia cadena y acreditación; no hereda el resultado de otro candidato. Las derivaciones que exigen stems de una misma ejecución conservan esa condición. No se habilitan combinaciones entre familias o pasadas en este contrato.

<!-- /coderabbit-ai-generated:v1 -->

## 5. Estados y transiciones

Cada evaluación termina en un estado; se guardan los motivos de todos los criterios evaluados. Si hay una incompatibilidad demostrada con evidencia válida para la operación, prevalece `INCOMPATIBLE`. En ausencia de una incompatibilidad demostrada, solo se permite `ADMISSIBLE` si todos los criterios están acreditados sin conflictos. Para cualquier faltante se elige revisión únicamente si hay una acción identificada y evidencia que se puede solicitar o conciliar; en otro caso se devuelve abstención.

| Estado | Entrada, causas y evidencia que se registra | Salida, consecuencia y transición |
|---|---|---|
| `ADMISSIBLE` | Identidad vigente, evidencia operativa autorizada y completa para todos los criterios y pasos, sin conflicto. | Permiso limitado a los operandos y ámbito acreditados. Si cambia la identidad o se invalida la evidencia, caduca el permiso; reevaluar sin ejecutarlo con el registro anterior. |
| `REVIEW_REQUIRED` | No hay incompatibilidad demostrada y falta una comprobación resoluble o hay registros contradictorios: p. ej., modo sin confirmar con manifiesto recuperable. Indicar la acción, la evidencia que falta y su fuente prevista. | Sin permiso. Nueva evaluación con evidencia resuelta puede llevar a cualquiera de los estados. Si se agota la vía de resolución, abstenerse. |
| `INCOMPATIBLE` | Evidencia válida confirma una violación: hash discrepante, rol contrario, geometría desigual o desajuste conocido. Registrar criterio y hecho constatado. | Rechazar esa operación. Solo considerar nueva evaluación si cambia la solicitud o se demuestra formalmente un error en la evidencia anterior; no se corrige la señal. |
| `ABSTENTION` | Evidencia insuficiente sin vía acreditada de resolución en el alcance actual: p. ej., solo M2, solo fixtures, proceso opaco o ausencia de acreditación operativa para esa configuración. | Sin permiso ni afirmación de incompatibilidad. Reabrir el caso únicamente al disponer de una nueva vía o evidencia operativa aplicable. |

## 6. MATA: evidencia disponible y pendiente

- **Disponible:** M1 puede aportar identidad, metadatos, integridad y cobertura de lectura. Los estados y referencias MATA se conservan con su alcance original. M2 puede aportar correspondencia por envolvente, junto con sus parámetros, regiones y límites; esa evidencia puede orientar una revisión. No demuestra relación exacta por muestra, ni fase, ni escala; tampoco convierte la procedencia compartida en un permiso.
- **Pendiente:** acreditación del camino y de la pasada, reglas de confianza y revocación del verificador, y evidencia específica por familia, configuración y rol. Los resultados de M4 o M5 no completan ninguna de esas carencias. MATA sigue de solo lectura y su contrato se mantiene. La selección por política y la valoración perceptual quedan fuera de esta compuerta.

## 7. Criterios verificables para una futura implementación

Las siguientes pruebas son propuestas, no se ejecutaron en esta tarea. Usar registros y señales sintéticas en un entorno de pruebas aislado; el caso positivo simula una autoridad y jamás otorga un permiso operativo sobre archivos reales.

| Caso de prueba | Resultado verificable |
|---|---|
| Ambos motores, roles correctos, artefactos fijos, dos canales y cobertura total, con evidencia de prueba completa y autoridad simulada | El escenario representa `ADMISSIBLE` solo en el dominio de pruebas; el permiso identifica operación, hashes, pasos e intervalo. Una derivación con todos los pasos acreditados conserva su orden y signos. |
| Manifiesto recuperable, modo dudoso o registros en conflicto | `REVIEW_REQUIRED`, sin permiso y con comprobación pendiente concreta; resolver el conflicto exige volver a evaluar. |
| Hash alterado, rol incorrecto, longitud desigual, canales intercambiados, no finitos o retardo, deriva, inversión o escala incompatible demostrados | `INCOMPATIBLE`, sin permiso; señalar el criterio fallido aun si otras comprobaciones pasan. Probar retardo entero y fraccional. |
| Coinciden cabeceras y envolventes pero solo se aporta M2; misma ejecución sin verificación exacta; familias distintas con igual Mix y sin acreditación propia; fixtures presentados a la vía operativa | `ABSTENTION` cuando no hay vía acreditada; ningún caso obtiene permiso por esas coincidencias. |
| Evidencia de un solo canal, cobertura con huecos, paso interno no acreditado, o cambio posterior de archivo, receta, signo, configuración o revisión | No autorizar ni reutilizar permisos; revisión si hay vía concreta, abstención si no la hay, incompatibilidad si se verifica un incumplimiento. |
| Evidencia suficiente o faltante representada con candidatos en diferente orden y con o sin política de selección | La compuerta devuelve el mismo resultado para la misma operación. No elige ganadores ni altera la política del motor. |

No se autorizan conversiones correctivas, remuestreo, recortes, duplicación de canales, modificación de fase o nivel, fusiones, máscaras ni render. La implementación y cualquier calibración operativa quedan sujetas a revisión y autorización separadas.
