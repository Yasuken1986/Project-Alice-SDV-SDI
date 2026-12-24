<!-- coderabbit-ai-generated:v1 -->

# Prueba B · Laboratorio sintético de convergencia Huber

Base: `162b3d97562f2aa549ab51050784a484fb26308f` en `coderabbit/motor-practical-v1`. [Diseño rector](../../docs/validacion/DISENO_CONVERGENCIA_HUBER_PRUEBA_B.md) · [Incidencia](../../docs/validacion/INFORME_CONVERGENCIA_HUBER_TRISTANIA.md).

**Dictamen: pasar a auditoría del prototipo.** El método protegido resuelve el vector publicado y sus 20 vecinos, preserva la salida binaria de la vía original ensayada y supera la prueba de particiones. Merece evaluar una integración posterior, condicionada a revisar el verificador y medir en ARM64. No equivale a confirmar la causa particular de Tristania ni a autorizar un despliegue.

## Aislamiento y alcance

Solo se añaden este informe y cuatro archivos en esta carpeta:

- [solver.py](solver.py): reproducción en NumPy, máscara de pendientes, métodos secundarios y restauración de escala.
- [bounds.py](bounds.py): intervalos racionales y referencia Decimal independiente de Newton.
- [check.py](check.py): vectores en memoria, verificaciones y regresión binaria.
- [bench.py](bench.py): medición en proceso independiente por combinación.

No hay importaciones del motor ni desde el motor, conexiones con la CLI, dependencias nuevas, ficheros de audio ni lectura de entradas reales. Se utilizan exclusivamente NumPy y biblioteca estándar. No se modifican archivos previos, contratos, estimadores, resultados ni Prueba A. La prueba de regresión compara la reproducción aislada en modo original contra el modo de rescate; no ejecuta el motor ni compara WAV reales.

## Método y presupuestos experimentales

Datos float64 (5, B, 2). En cada frame se conserva la escala máxima absoluta a (1 si silencio), el origen o como mediana por coordenada de x/a y la dispersión s máxima absoluta respecto de o. Para s nula se devuelve el primer par. Para el resto, pᵢ=(xᵢ/a−o)/s y δ=max(mediana de las normas de pᵢ, ε) permanecen fijos. El peso radial es común a L/R, sin downmix. No se cambian roles ni se mezclan ramas.

Para dᵢ=‖z−pᵢ‖₂ se minimiza F=Σρδ(dᵢ), con ρ=d²/2 hasta δ y δ(d−δ/2) fuera. Desde cero se reproduce T(z)=Σwᵢpᵢ/W, wᵢ=δ/max(δ,dᵢ), W=Σwᵢ. Se congela el primer updated que cumple ‖updated−z‖∞ ≤ 64ε. Solo tras 256 pasos se ofrece rescate a los pendientes. Se comprueba la finitud del bloque restaurado (o+s·z)a. Los fallos se asocian al índice del bloque y lanzan excepción sin devolver un bloque parcial.

- **original:** rechaza todo pendiente. **continue:** sigue con T como control experimental. **gradient:** utiliza −g/5 por ser 5 una cota Lipschitz del gradiente. **newton:** intenta primero Newton y recurre a esa misma dirección de descenso si no hay dirección segura o avance aceptado.
- Hessiano por punto: I en el interior y en igualdad; fuera, (δ/d) vvᵀ con v perpendicular unitario al residuo. Se escala H y se descartan sistemas nulos o con λ mínima ≤ √(ε/2)·λ máxima. Cholesky y dos resoluciones, sin inversa; se exige descenso y residuo lineal pequeño respecto de |H|·|q|+|g|. Son protecciones de la dirección, no pruebas de optimalidad.
- Retroceso con pasos 1, 1/2, …; se contrasta una cota superior de F nueva contra la inferior anterior más t·gᵀq/4. La pendiente se calcula en float64. Si no cambia la representación se abandona esa dirección; nunca implica éxito. No se certifica la trayectoria de Newton.
- Presupuestos de laboratorio por pendiente: 512 pasos y 1.024 evaluaciones secundarias como límites de trabajo, sin calibrar para producción. Una evaluación es una visita al centro (incluye T y las comprobaciones aplicables) o un ensayo de búsqueda. No son operaciones de coste uniforme. El último candidato también requiere presupuesto. No se aumenta el límite original.

## Evidencia numérica observada

Vector: [(0.5, 2.375), (0.25, −2.875), (−0.25, 2.5), (0.25, −2.875), (−128, −0.3125)] dividido por 128 en ambos canales. Primero se exigió el agotamiento original. Después se activó el rescate.

| Magnitud | Resultado aproximado |
|---|---:|
| Último cambio original, 256 pasos | 7,383611951017333·10⁻¹⁴ |
| Tolerancia original 64ε | 1,4210854715202004·10⁻¹⁴ |
| Pasos Newton / evaluaciones secundarias | 1 / 3 |
| Residuo recalculado de T | 3,2526065174565133·10⁻¹⁸ |
| Cota superior del gradiente infinito | 6,47463·10⁻¹⁸ |
| Límite de gradiente | 1,49538·10⁻¹⁵ |
| Disminución mínima de F frente al centro tras 256 pasos | 1,20016·10⁻²⁵ |
| Brecha máxima por convexidad en el candidato | 6,44286·10⁻¹⁸ |
| Brecha máxima frente a la cota inferior independiente | 7,37071·10⁻³⁵ |
| Centro de referencia normalizado L/R | (−0,005884103385664401; 0,000977225584219719) |
| Par restaurado del rescate, redondeado para lectura | (−0,00394247; −0,00146227) |

### Qué se certifica

1. Se exige el residuo original float64 en el candidato. Independientemente se encierran las contribuciones recortadas del gradiente usando la distancia exacta al cuadrado para elegir la rama. Para cada raíz exterior se calcula n=floor(2^b·√q) por raíz entera del radicando escalado y truncado. Los extremos n/2^b y (n+1)/2^b encierran la raíz. El resto se opera con fracciones exactas, incluida la inversión de extremos para pesos y el orden por signo de cada coordenada. Se prueban 128, 256 y 512 bits si es necesario.
2. Con p, δ y z binarios exactos, exigir G ≥ ‖g‖∞ calculado como máximo absoluto de extremos, G ≤ 64ε·min(W inferior,5δ), y F superior final ≤ F inferior inicial (o idéntico centro). Esto es más conservador que aceptar solapamientos. La cota G·maxᵢ‖z−pᵢ‖₁ acota F(z)−F* por convexidad y porque el mínimo pertenece a la envolvente de los puntos. Si no se demuestra el criterio, no se acepta.
3. **Referencia separada:** iteración decimal desde el centroide, sin Hessiano ni trayectoria de Newton, con los mismos datos binarios convertidos exactamente; 24, 48 y hasta 96 dígitos, máximo 4.096 pasos por nivel. La aproximación decimal por sí sola no certifica nada. Para su punto y, construir [F inferior(y)−G(y)·radio(y), F superior(y)] que encierra F*. Requerir anchura ≤ 2⁻¹¹⁰ (más de dos mantisas binarias de 53 bits, objetivo de laboratorio) y que la brecha superior del candidato frente a ese intervalo esté dentro de la cota del punto 2. Con 48 dígitos y 1.118 pasos en ese nivel la anchura fue aproximadamente 3,44·10⁻⁴⁵. Restringir a 12 dígitos produjo el indeterminado esperado. La referencia comparte las primitivas de cotas, no constituye una segunda auditoría de esas primitivas.
4. **Alcance:** certificado de pérdida y primer orden del subproblema normalizado en los casos comprobados. No certifica distancia global en coordenadas, exactitud de la normalización previa, conversión de audio, calidad acústica ni todos los casos futuros. La referencia multiprecisión se ejecuta en check, fuera del cronometraje.

## Regresión y rechazos

- Las 20 variaciones (un float64 adyacente por encima y por debajo de cada coordenada) requirieron rescate y superaron la referencia. El control con −8/128 en lugar de −128/128 convergió por la vía original.
- Semilla 31, distribución t de dos grados de libertad y los dos casos iniciales del conjunto histórico: 4.099 frames, cero rescates. Igualdad exacta de bytes float64 y de la resta sintética (0,25; −0,125) menos resultado convertida a Float32 little endian.
- Bloque mixto de 4.101 frames, pendientes en índices 13 y 4.100 desde cero. Mismos bytes al recorrer en orden inverso y restaurar índices, o particionar en 1, 17, 257 y 4.096 con colas. Se comprueba continuidad de índices, no suavidad perceptual.
- Pasaron silencio, idénticos, subnormales idénticos, escala 2⁻⁹⁰⁰, colinealidad, casi paralelismo, oposición, ceros, canal silencioso, intercambio L/R, discrepancia aislada y ambos lados de δ. Las pruebas directas de H singular y mal condicionado descartaron Newton. Se probó el descenso por separado; el vector principal no necesitó activar esa protección.
- Se rechazaron NaN, ±Inf, presupuestos nulos y un candidato no estacionario. Un rechazo no cambia de estimador. No se ha demostrado recuperación universal ni cobertura de todas las ramas de retroceso.

## Mediciones Linux y repetición en Termux

Ubuntu 26.04.1 x86_64, Python 3.14.4, NumPy 2.5.5. Un proceso por fila, un calentamiento y cinco bloques medidos de 16 frames. K repeticiones del vector difícil y 16−K del control; son escenarios de carga, no muestras estadísticas de canciones. Los conteos son por bloque. La mediana dividida por rescates incluye trabajo original, verificación y registro; no es latencia marginal. RSS máximo del proceso en KiB, incluye intérprete y bibliotecas.

| Modo | K | Resueltos por rescate / rechazados | T originales | Pasos / eval. secundarios | ms mediana / p95 / peor | ms por rescate | RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| original | 0 | 0/0 | 2352 | 0/0 | 4.78 / 4.83 / 4.83 | — | 42580 |
| original | 1 | 0/1 | 2461 | 0/0 | 9.40 / 11.03 / 11.06 | — | 42604 |
| original | 4 | 0/4 | 2788 | 0/0 | 8.16 / 9.36 / 9.63 | — | 42500 |
| original | 16 | 0/16 | 4096 | 0/0 | 8.71 / 8.83 / 8.84 | — | 42428 |
| continue | 0 | 0/0 | 2352 | 0/0 | 8.33 / 8.54 / 8.56 | — | 42448 |
| continue | 1 | 1/0 | 2461 | 66/67 | 108.30 / 113.41 / 114.62 | 108.30 | 42636 |
| continue | 4 | 4/0 | 2788 | 264/268 | 409.68 / 411.61 / 411.70 | 102.42 | 42608 |
| continue | 16 | 16/0 | 4096 | 1056/1072 | 1627.48 / 1700.58 / 1710.97 | 101.72 | 42664 |
| newton | 0 | 0/0 | 2352 | 0/0 | 4.89 / 5.10 / 5.15 | — | 42388 |
| newton | 1 | 1/0 | 2461 | 1/3 | 9.46 / 9.48 / 9.48 | 9.46 | 43548 |
| newton | 4 | 4/0 | 2788 | 4/12 | 14.21 / 14.59 / 14.64 | 3.55 | 43628 |
| newton | 16 | 16/0 | 4096 | 16/48 | 30.73 / 32.01 / 32.08 | 1.92 | 43688 |
| gradient | 0 | 0/0 | 2352 | 0/0 | 4.89 / 5.07 / 5.08 | — | 42692 |
| gradient | 1 | 1/0 | 2461 | 84/169 | 193.08 / 200.11 / 201.65 | 193.08 | 42736 |
| gradient | 4 | 4/0 | 2788 | 336/676 | 726.41 / 730.18 / 730.19 | 181.60 | 42696 |
| gradient | 16 | 16/0 | 4096 | 1344/2704 | 2884.17 / 2891.12 / 2891.91 | 180.26 | 42676 |

**Repetición futura en Poco X6 Pro**, desde la raíz, con Python 3.14 y NumPy disponibles. En Linux se utilizó el mismo procedimiento con `/tmp/alice-huber-investigation/bin/python` en lugar de `python`.

```sh
python -B experiments/huber_lab/check.py
set -e
for mode in original continue newton gradient; do
  for k in 0 1 4 16; do
    OPENBLAS_NUM_THREADS=1 python -B experiments/huber_lab/bench.py "$mode" "$k"
  done
done
```

Registrar versiones, arquitectura, temperatura y carga. Repetir con --repeats 30 y variar --size y K manteniendo K ≤ tamaño. Cinco repeticiones solo dan un p95 exploratorio. Aumentar la duración a tamaño fijo y observar RSS en procesos frescos. El espacio de trabajo depende del bloque y del registro de pendientes; las fracciones y los diccionarios tienen coste adicional. No hay mediciones en el teléfono.

**Interpretación y límites.** En este conjunto Newton necesitó un paso por pendiente frente a 66 de continuación y 84 de descenso. Los tiempos incluyen intentos de certificación racional repetidos; no extrapolar la ventaja a un solver optimizado ni a otro dispositivo. Antes de integrar, auditar las cotas y el rechazo por precisión, ampliar geometrías difíciles no usadas en el diseño, verificar retrocesos y sustitución de dirección en conjunto, medir en ARM64 y acordar presupuestos. La autorización del propietario sigue pendiente.