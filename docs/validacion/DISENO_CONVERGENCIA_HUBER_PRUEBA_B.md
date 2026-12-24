<!-- coderabbit-ai-generated:v1 -->

# Prueba B · Resolución verificable de la no convergencia de Huber

**Propuesta para auditoría de Cris y autorización del propietario.** Rama `coderabbit/motor-practical-v1`, base `085a56b9ef7b617281b6647aa754547c32336af5`. No hay implementación ni validación nueva del motor.

**Decisión recomendada.** Conservar sin cambios el cálculo actual hasta la iteración 256. Para cada frame aún pendiente, intentar resolver el mismo problema bidimensional mediante Newton con búsqueda de paso y una dirección de descenso segura si falla la curvatura. Verificar el candidato con la actualización original, el gradiente y una cota de pérdida. Si no se puede verificar, fallar explícitamente. La primera condición para adoptar esta propuesta es resolver el vector publicado y contrastarlo con una referencia independiente.

## 1. Evidencia y alcance del diagnóstico

**Hechos documentados.** El [informe de Tristania](INFORME_CONVERGENCIA_HUBER_TRISTANIA.md) recoge cuatro entregas completas de 15.758.400 frames y dos errores de Huber, uno por rama. El propietario comunicó seis entregas para Elis. El resumen de Tristania no identifica los frames problemáticos, sus residuos ni la versión exacta en el teléfono. Los JSON comparados difieren en el nombre del Mix; los pesos configurados solo afectan a la media. No se puede inferir el contenido de los stems de sus nombres.

**Código inspeccionado.** [Estimador](../../alice_sdv_sdi/local_consensus.py), [ejecutor](../../alice_sdv_sdi/numeric_executor.py), [campaña](../../alice_sdv_sdi/termux_cli.py), [contrato](CONSENSO_LOCAL_PRUEBA_B_V1.md) y [pruebas](../../tests/test_local_consensus.py). Basta un frame pendiente al salir del bucle de `_huber` para lanzar `ValueError`. La excepción impide entregar la rama entera. El Mix no entra en el ajuste: el ejecutor resta el consenso **del Mix** después. El error indica agotamiento del cálculo, sin evaluar idoneidad musical. No implica que ambas ramas fallaran en el mismo instante.

**Hipótesis.** La geometría de cinco pares puede producir convergencia lenta o estancamiento por redondeo. El precedente sintético demuestra que entradas finitas pueden activar el límite; no permite atribuir a Tristania una geometría concreta. Sin datos del frame tampoco se puede pronosticar la frecuencia del fallo.

## 2. Problema exacto por frame

Sean xᵢ los cinco pares (L,R) float64. SDV usa rr_b y las cuatro estimaciones instrumentales; SDI usa k_e y las cuatro vocales completas. Core‑4: mt_171, mt_4, mt_163, mt_189. Resolver cada rama y cada frame por separado, sin estado temporal.

1. a = máximo absoluto entre las diez coordenadas; sustituir exclusivamente a = 0 por 1. Calcular yᵢ = xᵢ/a, o = mediana de y por coordenada y s = máximo absoluto de las coordenadas de yᵢ − o.
2. Si s = 0, conservar el retorno actual x₁. Si s > 0, pᵢ = (yᵢ − o)/s. Fijar δ = max(medianaᵢ ‖pᵢ‖₂, ε), con ε = 2⁻⁵². No recalcular δ durante la optimización.
3. Centro inicial z₀ = (0,0). Para rᵢ = z − pᵢ, dᵢ = ‖rᵢ‖₂, definir:

```text
ρδ(d) = d²/2                    si d ≤ δ
        δ(d − δ/2)              si d > δ
F(z)  = Σᵢ ρδ(dᵢ)
wᵢ    = δ / max(δ,dᵢ)          W = Σᵢ wᵢ
T(z)  = Σᵢ wᵢ pᵢ / W
g(z)  = ∇F(z) = Σᵢ wᵢ rᵢ = W (z − T(z))
```

El factor radial es común a L/R: las coordenadas se conservan separadas, pero su influencia está acoplada por la distancia. Exigir independencia matemática de los pesos por canal cambiaría el estimador. No hacer downmix ni resolver dos Huber escalares. Restaurar (o + s z) a en el orden actual; el escalado es interno. Mantener Mix − consenso, WAV IEEE Float32 estéreo a 44.100 Hz y controles de representación, sin tratamiento posterior.

### Existencia, unicidad y velocidad

F es convexa, continuamente diferenciable y coerciva porque δ > 0 y las colas crecen linealmente. Existe mínimo; g = 0 es necesario y suficiente. Todo óptimo está en la envolvente convexa de los cinco puntos porque es un promedio con pesos positivos.

**Deducción para este contrato.** En aritmética exacta hay un único mínimo. Dos mínimos implicarían F constante en el segmento entre ambos, y cada sumando convexo tendría que ser afín allí. En un subintervalo abierto eso excluye cualquier tramo cuadrático y cualquier punto fuera de la recta (distancia estrictamente convexa sobre ella). Restarían cinco pendientes de signo ±δ respecto a longitud de arco, cuya suma impar no puede ser cero. Esta prueba depende de cinco términos de igual coeficiente y δ positivo. No asegura buena condición ni distingue números que redondean al mismo valor.

Fuera de dᵢ = δ, la contribución al Hessiano H es I si dᵢ < δ (incluye cero); en el exterior es (δ/dᵢ)(I − uᵢuᵢᵀ), uᵢ = rᵢ/dᵢ. Es semidefinida positiva y pierde curvatura radial en el exterior. En la frontera el gradiente es continuo, pero no hay un Hessiano clásico único. Para proponer una dirección tomar determinísticamente el lado interior en igualdad; verificar siempre con F y g reales.

En un óptimo suave, derivar T = z − g/W da DT = I − H/W. Como 0 ≤ H ≤ WI en orden matricial, si λ mínima de H es pequeña respecto de W, una componente del error se contrae muy poco. El límite de 256 no presupone una tasa garantizada. Direcciones casi paralelas en la zona exterior son un mecanismo posible. Las transiciones y el redondeo también pueden invalidar una extrapolación de esa tasa.

## 3. Alternativas para los pendientes

| Alternativa | Ventaja | Problema y decisión |
|---|---|---|
| Más iteraciones de T | Mismo cálculo, mínimo cambio. Buen control de comparación. | Sigue la dirección lenta; no resuelve ciclos de redondeo. Medirla como referencia de coste, sin aumentar el límite vigente. |
| Gradiente con paso 1/5 | Cada gradiente individual es la proyección del residuo sobre el disco de radio δ, por tanto 1-Lipschitz. La suma admite constante 5. | Seguro en aritmética exacta pero puede avanzar menos que T. Reservar como dirección de respaldo. |
| Newton puro | Resuelve la geometría local en dos dimensiones. | Puede no existir inversa, cruzar transiciones o aumentar F. Descartar sin protección. |
| Newton con retroceso y protección de curvatura | Aprovecha las dos direcciones de curvatura y permite verificar cada avance. | Más evaluaciones; propuesto solo en pendientes, con abandono explícito. |
| BFGS o región de confianza | Alternativas si la curvatura local modela mal las transiciones. | Exigen historial o gestión del radio y del acuerdo del modelo. Con dos variables y Hessiano analítico no son la primera opción. |
| Minimización convexa anidada en alta precisión | Referencia sin reutilizar la trayectoria de Newton. | Demasiado costosa para cada frame en Termux. Usarla fuera del motor. |

La [definición de la pérdida de Huber](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.huber.html) se aplica a una norma. Los fundamentos de convexidad, descenso y retroceso se pueden contrastar en [Boyd y Vandenberghe, capítulos 3, 4 y 9](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf). Las garantías clásicas de Newton para funciones dos veces continuamente diferenciables no se trasladan automáticamente a las fronteras de esta pérdida. No se propone añadir SciPy al dispositivo.

## 4. Integración propuesta y pseudocódigo

**Cambio de contrato que requiere aprobación:** la guía actual prescribe fallo al agotar 256 pasos. Se conservarían esos 256 como límite de la vía original y se diferiría exclusivamente ese fallo hasta verificar o agotar la segunda vía. No capturar errores genéricos para reintentar: geometría inválida, datos no finitos, cancelación y fallos de lectura conservan su tratamiento. Ningún cambio a weighted_mean o median.

```text
Ejecutar el bucle original sin reordenar operaciones.
Para cada éxito original guardar exactamente updated como hoy; no volver a evaluarlo.
Si quedan índices activos tras 256 actualizaciones:
    Para cada índice pendiente, en orden de frame:
        conservar p, δ, o, s, a; z ← último updated; z_base ← z
        repetir hasta agotar presupuesto secundario:
            si verificar(z, z_base): aceptar z y salir para este índice
            calcular g y H con los cinco pares
            intentar resolver H q = −g si la curvatura es fiable
            si la dirección es insegura: q ← −g/5
            buscar paso desde 1 por retroceso, sin cambiar δ
            si no hay avance con Newton: intentar una vez la dirección −g/5
            si tampoco hay avance verificable: fallar
            z ← candidato aceptado por la búsqueda
        verificar también el último candidato permitido antes de fallar
        restaurar unidades solo para este índice si pasó la verificación
Si algún índice falla: rechazar la rama, sin entregar bloque parcial.
En otro caso: devolver el bloque completo en su orden original.
```

- Resolver el sistema simétrico 2×2 escalado por su máximo absoluto mediante Cholesky, sin invertir H. Si la escala es cero, un pivote no es demostrablemente positivo al considerar redondeo, o el sistema amplifica demasiado el error, usar descenso. Una política propuesta es exigir κ₂(H)·u ≤ √u con u = ε/2: reservar aproximadamente la mitad de los dígitos para la dirección. Estimar κ con autovalores acotados (mínimo mediante determinante/máximo cuando sea estable). Comprobar residuo del sistema y gᵀq < 0; una dirección dudosa nunca acredita una solución. Un valor no finito en el estado o la verificación obliga a fallar.
- Probar t = 1, 1/2, 1/4, … y exigir F(z+tq) − F(z) ≤ t gᵀq/4. La mitad es exacta en binario; 1/4 exige descenso y permite el paso completo del modelo cuadrático exacto, cuyo descenso es la mitad de la predicción lineal. Son decisiones de búsqueda, no tolerancias de aceptación. Comparar diferencias por término: dentro usar (r'−r)ᵀ(r'+r)/2, fuera δ(d'−d) racionalizando la diferencia de normas; al cruzar, separar en δ. Si el redondeo impide decidir, comprobar el candidato final con §5 antes de descartar el intento. No declarar convergencia por falta de movimiento.
- Acotar pasos secundarios y evaluaciones totales por frame, incluidas las búsquedas fallidas. Fijar los presupuestos antes de la validación ciega con la distribución de costes sintéticos y el límite de espera aceptado en el teléfono. Sin calibrarlos, no prometer latencia ni rescate. Detener retroceso si el candidato ya redondea a z. Orden fijo de reducción, sin aleatoriedad ni terminación basada en tiempo.
- Registrar rama, bloque, índice absoluto del primer fallo, pendientes, iteraciones, evaluaciones, residuo, norma de gradiente, cota de pérdida y motivo. No registrar muestras. Si persiste el fallo, preservar el rechazo actual y los resultados independientes ya entregados.

## 5. Verificación numérica del rescate

**Propuesta comprobable, pendiente de validación.** Tratar los pᵢ y δ float64 ya producidos como datos exactos del subproblema. Sea τ = 64ε ≈ 1,4210854715202004·10⁻¹⁴ en esas coordenadas. No modificar el criterio de los frames resueltos originalmente. Para los pendientes exigir conjuntamente:

1. **Dominio y residuo.** Cinco pares finitos, δ > 0, W > 0 y estado finito. Recalcular T con la fórmula, dtype y orden originales en el propio candidato z; exigir ‖T(z)−z‖∞ ≤ τ. El último cambio de 256 pasos se midió en el centro anterior. Ni ese dato ni la longitud del paso de Newton sustituyen el nuevo cálculo.
2. **Primer orden.** Calcular g independientemente como suma de vectores recortados: rᵢ dentro, δ(rᵢ/dᵢ) fuera. Evitar la resta de dos centros casi idénticos. Exigir una cota superior de ‖g‖∞ ≤ τ·min(W,5δ) usando una cota inferior positiva de W. El término W traslada el criterio original por identidad algebraica; 5δ es la suma máxima de influencias radiales, para que una δ diminuta no trivialice la prueba absoluta. Esta segunda exigencia es conservadora y nueva solo para rescates; puede rechazar casos con precisión insuficiente.
3. **Pérdida.** Evaluar F(z) y F(z_base). Exigir que cualquier aumento aparente quede contenido en el error acotado de evaluación de ambas sumas. Además, por convexidad y porque el óptimo z* está en la envolvente de los pᵢ:

   `0 ≤ F(z) − F(z*) ≤ maxᵢ g(z)ᵀ(z−pᵢ) ≤ ‖g(z)‖∞ maxᵢ ‖z−pᵢ‖₁`.

   Registrar la cota superior con redondeo hacia fuera y comprobarla frente al presupuesto de primer orden multiplicado por la distancia máxima L1 acotada superiormente. Si el producto directo es incierto, usar la última desigualdad con cotas válidas. Esto acota suboptimalidad en la pérdida escalada; no demuestra error pequeño de posición sin curvatura inferior, igualdad de bits Float32 ni calidad perceptual.
4. **Redondeo.** Para evaluar las cotas, proponer intervalos con extremos redondeados hacia fuera sobre sumas, productos, divisiones y raíces, partiendo de números binarios exactos. Usar norma escalada, tratar d = 0 por la rama interior y envolver ambas expresiones si el intervalo atraviesa δ. Para F exigir en particular que el extremo inferior del candidato no supere el superior de la base; el solapamiento solo indica diferencia no resuelta, nunca descenso probado. Evaluar también la cota de pérdida anterior. Verificar primero el modelo IEEE de las primitivas en ARM64; no asumir que una ULP cubre cualquier función de biblioteca. Si hay subdesbordamiento no acotado, pérdida de precisión que impida certificar primer orden o intervalos no fiables, fallar. No añadir una tolerancia acústica ni usar la cuantización Float32 para excusar un fallo.
5. **Restitución.** Comprobar finitud tras desescalar y conservar los controles existentes durante la resta y conversión. Mantener el orden de frames y no publicar nada de una rama incompleta.

**Referencia independiente para laboratorio.** Importar exactamente los float64 como racionales binarios en aritmética multiprecisión con intervalos. Acotar ambas coordenadas por los extremos de los puntos. Para L fijo, localizar por bisección el cero de la derivada en R (monótona); si hay intervalo de mínimos, conservarlo. Minimizar después el perfil convexo en L por reducción de intervalo usando valores de F acotados, sin diferenciar el perfil en empates. Para acotar el error interior usar que cada derivada parcial de F tiene módulo ≤ 5δ, multiplicado por la anchura pendiente. Si dos valores se solapan, refinar precisión o subdividir con cotas convexas sin eliminar un mínimo posible. Terminar solo con cotas resolutivas; declarar indeterminado si se agota el presupuesto. Contrastar F, g y la brecha con §5, aumentando precisión hasta estabilizar el veredicto. Comparar coordenadas mediante el intervalo del óptimo y, donde se demuestre H ≥ μI en todo el segmento con μ > 0, usar ‖z−z*‖₂ ≤ √(2·brecha/μ). Sin esa cota no inferir distancia de una pérdida casi plana. No depender de que longdouble supere a float64 en Android.

## 6. Plan sintético para una fase posterior autorizada

Congelar como control el código de la base indicada. Separar casos de ajuste de presupuestos y casos reservados para validación. No usar canciones, resultados ni manifiestos reales. Registrar versiones, semilla, arquitectura, dtype, particiones y orden de las cinco entradas.

| Familia | Construcción y aceptación futura |
|---|---|
| Fallo publicado | Un frame: [(0.5, 2.375), (0.25, −2.875), (−0.25, 2.5), (0.25, −2.875), (−128, −0.3125)], **dividir ambas coordenadas de cada par entre 128**. El informe anterior registró 256 pasos y cambio final 7,383611951017333·10⁻¹⁴. Reproducir primero el control; exigir rescate y conformidad con §5 y referencia. Si falla, no aprobar el diseño como solución. |
| Vecindad | Mover cada componente al float64 adyacente en ambos sentidos, variar con potencias de dos, romper duplicados y sustituir −128 por −8 como control convergente. Clasificar por resultado original y medir rescates y rechazos. |
| Regresión | Reutilizar el conjunto de semilla 31 de las pruebas existentes. Capturar salida original para frames convergentes aislados y en bloques mixtos. Exigir cero rescates sobre ellos y comparar patrones de bits float64 y bytes Float32 tras la misma resta en idéntico entorno, incluidos ceros con signo. No sustituir esta comparación por allclose. |
| Silencio y escalas | Ceros, cinco pares idénticos, tres repetidos y dos extremos, subnormales, escalas cerca de ε y amplitudes muy dispares. Verificar retorno directo, piso de δ y rechazo explícito ante pérdida de verificabilidad. |
| Geometría | Pares colineales, casi paralelos, opuestos, d = 0, d = δ y vecinos a ambos lados. Probar también el cálculo de dirección con H singular. Exigir protección de curvatura, ausencia de división por cero y comprobación independiente. |
| Estéreo y ramas | L silencioso, R silencioso, asimetrías, intercambio L/R y casos con una sola guía discrepante. Verificar simetría dentro del error contrastado, cinco aportes y Mix menos el consenso correcto. Cambiar solo los datos SDV y comprobar que SDI permanece idéntica, y viceversa. |
| Rechazos | NaN, ±Inf, formas inválidas, presupuesto agotado, intervalos inconclusos, fallo de entrega y cancelación. No producir resultado parcial ni promover otra receta. Comprobar diagnóstico e índice absoluto. |
| Determinismo y continuidad | Repetir con bloques de 1, tamaños primos, tamaño habitual y cola parcial. Colocar frames difíciles antes, sobre y después de cada corte. Comparar bits por índice contra bloque único en el mismo entorno, incluidos vecinos, recuento y orden. No suavizar saltos propios de las entradas. |
| Integración | Probar en memoria y después mediante fixtures sintéticos temporales de la CLI. Comparar weighted_mean y median con la base por bytes de muestras, ramas y estados. Forzar un fallo de rescate y comprobar conservación de salidas anteriores. No exigir igualdad de identificadores variables. |

Entre plataformas contrastar los veredictos y las cotas con la referencia; documentar diferencias de biblioteca, sin prometer identidad binaria entre compilaciones. Investigar todo cambio de clasificación respecto al control local.

## 7. Poco X6 Pro · Termux ARM64, Python 3.14 y NumPy

**Estimación analítica, sin medición en dispositivo.** Para B frames y K pendientes, la vía actual conserva su coste proporcional a cinco veces la suma de iteraciones por frame. Si una resolución secundaria requiere J direcciones y E evaluaciones adicionales, el trabajo adicional es del orden de 5K(J+E), más verificaciones de cinco términos. Cada dirección resuelve un sistema 2×2; las llamadas desde Python, la búsqueda y la aritmética de intervalos pueden dominar. K = 0 omite el rescate. En el peor caso K = B; no se presume que los pendientes sean raros.

- A 44.100 Hz, por segundo y rama, una fracción f de pendientes supone 44.100 f rescates. En 15.758.400 frames, un escenario **hipotético** de uno por cada 10.000 implicaría unos 1.576 rescates por rama. Estimar segundos adicionales como K por tiempo medio de rescate medido bajo la misma distribución, más costes de integración. No hay base para dar minutos reales.
- El tensor float64 de cinco pares consume 80B bytes; la salida, 16B. Para B = 4.096 son 320 y 64 KiB respectivamente, sin contar copias, máscaras, temporales, objetos Python ni el lector. Reutilizar los índices y puntos pendientes y resolver uno a uno inicialmente: espacio auxiliar constante por rescate y O(B) total. No guardar trazas por canción. Si K es alto, evaluar lotes acotados contra la misma referencia antes de vectorizar.
- Medir en el Poco con bloques sintéticos y proporciones controladas desde cero hasta todos difíciles. Separar calentamiento y repeticiones, registrar mediana, p95, peor latencia de bloque, frames/s, pendientes, pasos, retrocesos, rechazos y pico RSS del proceso en ejecuciones separadas. Controlar número de hilos, versiones y estado térmico. Comparar vía original, continuación de T y propuesta sobre los mismos vectores; para casos donde la base aborta medir coste hasta el fallo aparte. Repetir aumentando duración con B fijo para detectar crecimiento de memoria. No confundir asignaciones Python con RSS nativo.

## 8. Decisión y límites

Recomiendo autorizar primero un prototipo sintético aislado del rescate, condicionado a la auditoría. Su ventaja frente a prolongar T es atacar la dirección de baja curvatura sin cambiar el estimador; su coste y tasa de éxito aún se desconocen. Si continuar T consigue la misma cobertura verificada con menor coste, reconsiderar la complejidad antes de integrar. No desplegar si cambia un frame ya resuelto, falla el vector publicado, se aceptan candidatos sin verificar o el coste excede el presupuesto acordado.

La escala mínima, las transiciones, una dirección irrepresentable, intervalos demasiado amplios o un presupuesto insuficiente todavía pueden ocasionar fallo. Mantenerlo visible. No se afirma resolución de Tristania ni calidad perceptual. Esta entrega solo documenta el diseño; cualquier implementación o ensayo con material real requiere autorización posterior.
