<!-- coderabbit-ai-generated:v1 -->

# Recuperación de convergencia Huber en Prueba B

## Evidencia experimental de Android

**Ejecución del propietario, no de CodeRabbit:** Poco X6 Pro, Android 16, ARM64, Termux, Python 3.14.6 y NumPy 2.5.4. Laboratorio [8cbb925](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/8cbb92500a0b6964477bea79e5a78df6c416ed36/experiments/huber_lab), [guía 664a133](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/664a1331b00d2f6695030c3923ee8968c1f26463/experiments/huber_lab/VALIDACION_TERMUX_ARM64.md). Fueron 16 combinaciones de modo y K, con cinco repeticiones medidas tras el calentamiento. K cuenta los frames pendientes del bloque de 16. El método original no rescató ningún pendiente y rechazó 0, 1, 4 y 16 para K = 0, 1, 4 y 16 respectivamente, tras el límite de 256 iteraciones en los casos pendientes.

| Método | Rescates para K = 1, 4, 16 | Rechazos / errores | ms por rescate para K = 1, 4, 16 |
|---|---|---|---|
| Continue | 1, 4, 16 | 0 / 0 | 213,43; 198,95; 194,17 |
| Newton | 1, 4, 16 | 0 / 0 | 20,46; 7,51; 3,92 |
| Gradient | 1, 4, 16 | 0 / 0 | 377,14; 363,45; 357,78 |

Cada estrategia rescató 21/21 pendientes en su matriz. La métrica es tiempo mediano de bloque completo dividido por rescates, no latencia marginal. Newton fue el más rápido en esos casos sintéticos; las cifras no estiman el coste de una canción ni miden el motor integrado.

## Integración

[El estimador](../../alice_sdv_sdi/local_consensus.py) conserva el cálculo original de 256 iteraciones, sus operaciones y el umbral de 64 épsilon Float64. Solo si quedan frames pendientes, [el recuperador](../../alice_sdv_sdi/_huber_recovery.py) prueba Newton amortiguado. Conserva la dirección de descenso protegida del Newton del laboratorio para direcciones inseguras o sin avance. Si ese modo no certifica el resultado, Continue reinicia desde el último centro de la vía original. Cada intento tiene sus propios límites de 512 pasos y 1024 evaluaciones de centros o ensayos de paso por frame. No existe un modo Gradient principal.

Se conservan los cinco puntos L/R normalizados, el mismo delta y la pérdida radial. Se exige residuo de punto fijo dentro de la tolerancia; con fracciones exactas y cotas de raíces hacia fuera se comprueba el gradiente y el no aumento del objetivo frente al centro de partida, y se acota la suboptimalidad del problema normalizado. La restauración de escala debe dar muestras finitas. Si no se certifica el frame, se rechaza el bloque e informa su índice relativo; la ruta conserva su política de no entregar un WAV parcial. La única memoria adicional del recuperador corresponde al frame que está resolviendo. El laboratorio, sus referencias y la aritmética de las otras rutas permanecen intactos.

## Validación de la integración por CodeRabbit

Ubuntu 26.04.1 x86_64, Python 3.14.4 y NumPy 2.5.5. Ocho pruebas focalizadas: recuperación del vector y 20 vecinos, Continue cuando Newton no certifica, presupuestos y verificador inconcluso, candidato no estacionario, NaN/Inf, particiones y L/R, regresión Huber, y CLI por separado para SDV y SDI con WAV sintéticos temporales. Se verificó el hash publicado y la conservación de las entradas del fixture.

```sh
PYTHONPATH=tests python -B -m unittest -v test_huber_recovery \
  test_local_consensus.LocalConsensusTests.test_huber_satisfies_stereo_objective_and_is_independent_of_partitions \
  test_local_termux_cli.LocalCLI.test_huber_recovers_published_vector_in_each_local_branch
```

La comparación directa con el código base `664a133` encontró igualdad de bytes Float64 y de la resta sintética convertida a Float32 para 4099 frames que ya convergían. El vector publicado falló en esa base y el rescate integrado coincidió byte por byte con el candidato del laboratorio contrastado con la referencia multiprecisión. No se ejecutaron ni median ni weighted_mean.

**Pendiente:** medir el coste de la integración en Termux y verificar Tristania con una ejecución dirigida de Huber, tras revisión y autorización. Las cotas verifican la solución numérica normalizada, no la calidad acústica. Casos mal condicionados o con evidencia de descenso insuficiente pueden seguir rechazándose. No se ejecutó una campaña, se procesó audio real ni se modificaron resultados existentes.