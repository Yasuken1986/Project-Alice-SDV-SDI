<!-- coderabbit-ai-generated:v1 -->

# Informe técnico: convergencia de Huber en Prueba B

## Alcance y fuentes

Inspección de la rama `coderabbit/motor-practical-v1` en el commit [43e3c16e707bc05f2d72f8990373b4c014615f18](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/43e3c16e707bc05f2d72f8990373b4c014615f18). No se inspeccionaron muestras reales de Tristania ni se ejecutó una campaña. Las condiciones de la ejecución en el teléfono se conocen solo por los datos comunicados por el propietario.

Fuentes de código: [estimador y convergencia](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/43e3c16e707bc05f2d72f8990373b4c014615f18/alice_sdv_sdi/local_consensus.py#L13-L59), [ejecutor por bloques](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/43e3c16e707bc05f2d72f8990373b4c014615f18/alice_sdv_sdi/numeric_executor.py#L204-L219), [manejo de errores de campaña](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/43e3c16e707bc05f2d72f8990373b4c014615f18/alice_sdv_sdi/termux_cli.py#L470-L519), [contrato de métodos](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/43e3c16e707bc05f2d72f8990373b4c014615f18/docs/validacion/CONSENSO_LOCAL_PRUEBA_B_V1.md#L110-L116) y [pruebas previas](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/43e3c16e707bc05f2d72f8990373b4c014615f18/tests/test_local_consensus.py#L19-L37).

## 1. Resultado comunicado

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4c23c756188f061fc97330d03bb0da94b19604dffd2e42fa7d63b9f44c8907d1 -->

El resumen compartido de **Tristania – Lethean River** indica campaña `INCOMPLETE`, con cuatro de seis resultados completos. Declara 15.758.400 frames para cada WAV:

| Método | Rama | Estado reportado | SHA-256 de salida reportado |
|---|---|---|---|
| weighted_mean | SDV | COMPLETE | `2bb10b6e21f1be8f4f901842137e1221880e7213e9ca97a936d5b4d65f9144f6` |
| weighted_mean | SDI | COMPLETE | `3af5c645c7b8941b5f6fbbc4cef873ccc2acdc5491c46096bb7423396d969343` |
| median | SDV | COMPLETE | `e2825194d2cbd167c69fb9379a29d334a624d8663b7fd882661c7018aa67edee` |
| median | SDI | COMPLETE | `fb9ddd2b85444039548effc37bbbb16b15123b190bb6232b42795cc4a9092bc7` |
| huber | SDV | FAILED | No se reporta WAV |
| huber | SDI | FAILED | No se reporta WAV |

Huber informa en ambas ramas:

<!-- /coderabbit-ai-generated:v1 -->

```text
RouteIntegrationError: execution refused: Huber consensus did not converge
```

No se verificaron los WAV ni sus hashes de forma independiente. El propietario comunica que Elis – Die Stadt completó sus seis resultados, incluido Huber. No se dispone aquí de los manifiestos ni de la traza de las dos campañas para comparar las versiones, los hashes de los operandos o los frames que originaron el fallo.

Los dos JSON de configuración facilitados se compararon estructuralmente: solo cambia el nombre del Mix; los nombres relativos de base, guías, roles y pesos coinciden. Esos nombres se resuelven dentro de carpetas distintas; no prueban que los contenidos sean iguales ni que esos JSON fueran exactamente los empleados en ambas ejecuciones. Los pesos declarados corresponden a `weighted_mean`; Huber y median no los utilizan.

## 2. Criterio aplicado y causa inmediata

Por cada frame, SDV usa cinco pares L/R de estimaciones instrumentales y SDI cinco pares de estimaciones vocales completas. El Mix se resta **después** del consenso; no es una entrada del solver Huber. Las ramas se calculan por separado.

El estimador usa FLOAT64 y, por frame, escala las muestras mediante su máxima amplitud absoluta, toma la mediana por canal como origen y divide las desviaciones por su máxima magnitud absoluta. En esas coordenadas acotadas define `delta = max(mediana(distancia euclídea al origen), eps)`, con `eps = numpy.finfo(float64).eps`. Para cada par `p_i` calcula:

- `d_i = ||p_i - center||₂`
- `w_i = delta / max(delta, d_i)`
- `updated = sum(w_i * p_i) / sum(w_i)`

Estas iteraciones buscan un centro de pérdidas radiales Huber. Se comparte el peso de cada estimación entre L y R, sin convertir a mono.

El criterio implementado es `max(abs(updated - center)) <= 64 * eps` en las coordenadas acotadas, aproximadamente `1.4210854715202004e-14`. Es una prueba del **cambio de iteración**, no un certificado general de error o calidad acústica. El límite es de **256 iteraciones**. Si un único frame del bloque continúa pendiente al agotarlas, `_huber()` lanza `ValueError`; el ejecutor aborta el staging de esa rama y la campaña registra el fallo. No es una regla que determine si una canción es adecuada para Huber.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6e81a613d1686657c1d54902f731bc261585e82b5b4ee5f3e732315a202e2dae -->

**Confirmado:** ambas ramas reportaron ese mensaje; en la versión inspeccionada indica que al menos un frame agotó el límite. La versión exacta usada en el teléfono no se verificó. **Desconocido:**

<!-- /coderabbit-ai-generated:v1 --> el frame, sus cinco pares de muestras y la causa numérica particular en Tristania; el resumen no los registra. El error no demuestra que los stems sean incompatibles ni que el problema sea la calidad de la canción. En general, un marco de iteración insuficiente o un estancamiento numérico son posibles, pero el caso real no permite distinguirlos.

## 3. Reproducción sintética ya ejecutada

En una inspección anterior, sobre el mismo código, Ubuntu 26.04.1, CPython 3.14.4 y NumPy 2.5.5, se ejecutó un vector sintético de un único frame y cinco pares L/R:

```python
frame = [(0.5, 2.375), (0.25, -2.875), (-0.25, 2.5),
         (0.25, -2.875), (-128, -0.3125)]
x = [[(l / 128, r / 128)] for l, r in frame]
```

Todas las muestras son finitas y su valor absoluto máximo es 1. El estimador real lanzó `Huber consensus did not converge`. Una instrumentación en memoria de `_huber` observó 256 pasos finitos y un último cambio de `7.383611951017333e-14`, superior al límite. Esto demuestra que el solver puede agotar sus iteraciones con entradas válidas; no demuestra que el caso de Tristania tenga los mismos valores. Cambiar la primera coordenada del último par a `-8 / 128` produjo un resultado finito en ese control. La mediana también produjo un resultado finito para el vector original.

Reproducción sin crear audio desde la raíz del repositorio, con NumPy ya disponible:

```sh
python -B - <<'PYCODE'
from alice_sdv_sdi.local_consensus import block_estimator

frame = [(0.5, 2.375), (0.25, -2.875), (-0.25, 2.5),
         (0.25, -2.875), (-128, -0.3125)]
try:
    block_estimator("huber")([[(l / 128, r / 128)] for l, r in frame])
except ValueError as exc:
    assert str(exc) == "Huber consensus did not converge", exc
    print(exc)
else:
    raise AssertionError("No se reprodujo el fallo")
PYCODE
```

El entorno sintético de esa reproducción no demuestra el comportamiento de Termux/ARM64 ni valida acústicamente el resultado.

## 4. Evaluación y corrección recomendada

La dependencia de los valores concretos por frame permite que el fallo aparezca en unas señales y no en otras. No es posible predecir desde el título, género o metadatos si otra canción lo activará. No existe evidencia para concluir que las muestras reales de ambas ramas presentan el mismo patrón que el ejemplo sintético.

Se recomienda conservar la función objetivo radial, la escala `delta` y la vía actual para los frames que convergen; para los frames pendientes, estudiar una resolución alternativa de la **misma** función, por ejemplo Newton amortiguado con búsqueda de paso o un método de optimización convexo adecuado para las transiciones de Huber. La alternativa requiere validación: Hessiano singular o mal condicionado, discontinuidad de su derivada en la transición, escala casi nula, grandes diferencias de magnitud y posibles mesetas o soluciones no únicas. No hay garantía de convergencia para todos los casos solo por elegir Newton.

El criterio existente se define mediante la actualización de punto fijo `T(z)`. Como un paso de Newton es diferente, no debe compararse su longitud con `64 * eps` como si fuera el mismo criterio. Para preservar el comportamiento de aceptación, evaluar `max(abs(T(z)-z)) <= 64 * eps` en la solución candidata y contrastar además la función objetivo y la condición de primer orden con una referencia independiente, con tolerancias numéricas justificadas. El residuo de punto fijo por sí solo no certifica un error global ni una calidad perceptual. Si no puede verificarse la solución, mantener el fallo; no devolver silenciosamente una mediana, una media ni una iteración no convergida.

Comparación de alternativas:

| Alternativa | Ventaja | Limitación |
|---|---|---|
| Aumentar solamente las 256 iteraciones | Cambio reducido | Puede seguir sin resolver estancamientos y aumentar mucho el tiempo; no demuestra corrección. |
| Relajar la tolerancia | Podría terminar antes | Cambia el criterio aceptado y requiere justificar el error; no adoptarlo para ocultar el fallo. |
| Retornar la última iteración o usar mediana automáticamente | Evita una excepción | Entrega un resultado no verificado o cambia de método sin informarlo; no recomendado. |
| Solver alternativo para frames pendientes | Mantiene la vía rápida y permite abordar casos difíciles | Requiere validar el mismo objetivo, el criterio de aceptación y el coste; no garantiza resolución universal. |

Registrar, si persiste el fallo, rama, método, desplazamiento absoluto del bloque y primer frame pendiente, número de iteraciones, norma del cambio o residuo y causa. No es necesario registrar las muestras ni alterar los WAV.

## 5. Validación previa a una corrección

Antes de publicar cambios de código, probar:

1. El vector sintético que agotó las 256 iteraciones y casos próximos; contrastar el objetivo y su condición de primer orden frente a una referencia independiente.
2. Resultados equivalentes de los frames que ya convergían, con silencio, valores idénticos, discrepancias, escala muy pequeña, canales asimétricos y casos degenerados.
3. Integridad de las cinco entradas, separación L/R y de ramas, ausencia de valores no finitos y rechazo explícito si no se alcanza un resultado verificable.
4. Determinismo e invariancia ante distintas particiones, continuidad de bloques y coste de tiempo y memoria en casos difíciles.
5. Integración de la CLI y conservación de los cuatro WAV ya comunicados; no sobrescribir entregas anteriores. Las pruebas deben utilizar archivos sintéticos temporales.

Una futura ejecución con los archivos de Tristania podría confirmar el comportamiento concreto solo con autorización y en el dispositivo correspondiente. Por ahora no se ha demostrado una corrección en esa canción, ni se puede afirmar calidad acústica. El propietario decide la escucha y la aceptación.

## 6. Estado

Diagnóstico: **limitación del solver reproducida sintéticamente; causa numérica particular de Tristania pendiente de evidencia**. No se ha modificado ni ejecutado el motor para esta publicación. El informe no autoriza cambios de código ni procesamiento de audio real.
