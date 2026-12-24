<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:30971cfcfddb6f28c39159a5aedb250332822fd45a575f053eae9dba047e8fe1 -->

# Prueba B: métodos de consenso experimental en Termux

## Decisión y alcance

El método predeterminado es `weighted_mean`. También se puede elegir `median` o `huber`. Los tres trabajan en el dominio temporal con la base y las cuatro guías Core-4. El [diseño asistido, estrategia inicial](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7571e29ba5d827aefa52898ce0cdbc23ae520297/docs/diseno_motores_adaptativos/ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) y el [núcleo DSP sintético](NUCLEO_DSP_SINTETICO_HITO_8_1.md) definen esta aritmética. La CLI comparte su validación de pesos y usa el ejecutor por bloques y el escritor WAV existentes.

| Ruta solicitada | Base obligatoria | Guías Core-4 obligatorias | Salida experimental |
|---|---|---|---|
| `sdv-consensus` | `rr_b`, instrumental Reverb Removal `mt_9` | `instrumental-full` | Mix − estimación instrumental |
| `sdi-consensus` | `k_e`, voz completa Karaoke `mt_8` | `vocals-full` | Mix − estimación vocal |

**Cambio autorizado para la vía local:** el diseño funcional V1, §4, exige S06 favorable para aprobar una fusión. Esta ruta experimental permite ejecutar una configuración elegida explícitamente por el propietario sin ese dictamen ni registros de acreditación. El informe devuelve `EXPERIMENTAL_LOCAL` y `acoustic_compatibility: NOT_VERIFIED`. La CLI acreditada conserva sus reglas. El rol de una guía es una declaración del operador, nunca una inferencia del nombre del archivo ni una prueba de lo que contiene.

## Alternativas examinadas

| Alternativa | Decisión inicial | Motivo |
|---|---|---|
| Base sola, S01 | Respaldo explícito: `rr-b` y `k-e`. | Permite evaluar cada base sola y comparar contra el consenso completo. |
| Lineal con ancla | Implementada en modo experimental. | Permite variar los pesos de las mismas guías por canción y rama, manteniendo las cinco contribuciones. No requiere FFT, nuevas dependencias ni ponderar las salidas finales. |
| Core-4 | Obligatorio para el consenso local. | Son `mt_171`, `mt_4`, `mt_163` y `mt_189`. El informe MATA de Elis describe diferencias; no demuestra mejora perceptual. |
| S02 o S03 automático | Aplazado. Adaptación inicial mediante configuración explícita. | MATA aporta contexto para decidir qué probar; las reglas y pesos automáticos requieren evidencia validada. No se deducen de RMS, espectro, nombre del modelo ni de puntuaciones externas. |
| Mediana y Huber | Referencias robustas experimentales. | Comparten las cinco entradas y no usan los pesos de la media. Su resultado acústico aún no se ha evaluado. |
| Máscaras, STFT compleja, Wiener o híbridos | Fuera de alcance. | Para Wiener/MMSE, véase el dictamen al final. |


<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:27bb3383ec065fd1249a8a79d258495c4041e53c29ff327f1016a37b8c4e270c -->

## Campaña completa por canción

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:eb8beac8f3db5606b622c674ae2e19eaf6f6aa7c9a3d5050a110e9dab4d8ff3f -->

Copia el [JSON de ejemplo](prueba-b-local.example.json) dentro de `CodeRabbit_Audios` con el nombre de la carpeta que la contiene. Por ejemplo, para `Tristania - Lethean River/CodeRabbit_Audios` usa `Tristania - Lethean River.json`. Con `campaign --song-dir`, si falta ese archivo se busca `trabajo.json`. Si indicas `--job`, se usa exclusivamente esa ruta.

Ajusta las rutas y conserva **las dos ramas y sus pesos** de la media ponderada. Mediana y Huber usan las mismas guías e ignoran esos pesos. La campaña requiere NumPy; si el Mix es FLAC, también requiere SoundFile.

<!-- /coderabbit-ai-generated:v1 -->

```sh
song="/ruta/de/la/canción/CodeRabbit_Audios"
python -B -m alice_sdv_sdi.termux_cli campaign --song-dir "$song"
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4241f0fd841e2b36b19291267671a96a65dc4d0e39f4ba53147e66f90179126e -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:61de75449a9feb5063de900f5c375af420627b31f173bf183984a5087f0c5687 -->

El comando calcula SDV y SDI en secuencia para cada método. Guarda los resultados bajo `CodeRabbit_Audios/Prueba_B/<Título de la canción>/<método>/`, usando exactamente el nombre de la carpeta que contiene `CodeRabbit_Audios`. Conserva los espacios y caracteres Unicode. Si el nombre no es válido para la salida, el comando lo rechaza. Una campaña no sobrescribe una carpeta de resultados existente.

<!-- /coderabbit-ai-generated:v1 -->

El progreso se muestra en `stderr`. El porcentaje global cuenta los WAV ya entregados con su manifiesto, de un total de seis. El porcentaje del WAV actual usa los frames escritos al temporal por el cálculo; al llegar al 100 % todavía falta verificar y entregar el archivo. La CLI muestra el primer avance, actualizaciones como máximo una vez por segundo durante el cálculo y el último bloque, además del estado final de cada resultado.

Cada método guarda su propio `execution_report.json` y `campaign_summary.json` reúne los seis estados en la raíz. El resumen final se imprime como JSON en `stdout`. Si falla una combinación, se conservan los resultados válidos y se continúa con las restantes. Una interrupción controlada marca las combinaciones posteriores como no ejecutadas. El código de salida es 0 si se entregan los seis WAV, 1 si hay fallos y 130 si se interrumpe.

<!-- /coderabbit-ai-generated:v1 -->

## Preparar y ejecutar una rama

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c008532e613c1e589d79fb7ae42d8a68efb98579827460b316de107839ab18e5 -->

1. Conserva los archivos de la canción dentro de su carpeta `CodeRabbit_Audios`. Para **SDV** necesitas el Mix original (WAV o FLAC), el WAV instrumental de Reverb Removal `mt_9` (`rr_b`) y los cuatro WAV instrumentales de Core-4. Para **SDI** necesitas el mismo Mix, el WAV de voz completa de Karaoke `mt_8` (`k_e`) y los cuatro WAV de voz completa de Core-4. Los cuatro modelos son `mt_171`, `mt_4`, `mt_163` y `mt_189`.
2. Desde la raíz del repositorio, copia el [JSON de ejemplo](prueba-b-local.example.json) como `trabajo.json` en `CodeRabbit_Audios`. Sustituye los nombres por tus rutas reales, relativas a esa carpeta. Puedes omitir la configuración y los archivos de la rama que no vayas a ejecutar.
3. Ejecuta una rama por comando:

```sh
song="/ruta/de/la/canción/CodeRabbit_Audios"
python -B -m alice_sdv_sdi.termux_cli run --song-dir "$song" --route sdv-consensus --method weighted_mean
python -B -m alice_sdv_sdi.termux_cli run --song-dir "$song" --route sdi-consensus --method huber
```

También puedes usar `--method median` o cambiar el método de cualquiera de las ramas. El ejemplo usa 50 % para la base y 12,5 % por guía como punto de partida editable; no es una recomendación universal. La media exige pesos positivos que sumen el 100 % en cada rama. Mediana y Huber aceptan el mismo JSON, pero no aplican sus pesos; requieren NumPy. La lectura FLAC requiere SoundFile y libsndfile. Con entradas WAV y `weighted_mean` no se requieren esos paquetes. Las versiones de referencia Linux están en [los requisitos existentes](../../mata/requirements.txt).

Con `--song-dir`, `--job` puede indicar otro JSON y las rutas de audio siguen siendo relativas a la carpeta de la canción. El comando anterior con solo `--job /ruta/trabajo.json` sigue interpretando las rutas relativas desde ese JSON y deduce la carpeta de la canción a partir del Mix. `prepare` y `check` del consenso registran formato, geometría, hashes y receta sin decodificar todas las muestras; `run` valida las muestras al consumirlas por bloques. Las recetas base conservan sus comandos y su `--output` obligatorio.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:20d0a91147c09e66dfd7254cbeb509585d6324a1f7f0ec803bfdf87aa077b806 -->

Cada `run` publica un WAV y un JSON con el mismo nombre base. SDV y SDI de un mismo método comparten directorio. Si ya existe el WAV o el manifiesto de la rama solicitada, el comando se detiene sin sobrescribirlo.

```text
Prueba_B/
└── Título de la canción/
    ├── weighted_mean/
    ├── median/
    └── huber/
        ├── Título de la canción_[SDV].wav
        ├── Título de la canción_[SDV].json
        ├── Título de la canción_[SDI].wav
        └── Título de la canción_[SDI].json
```

El manifiesto conserva el ID del intento, las entradas, sus hashes y la receta. La CLI imprime la ruta al completar el manifiesto. Un WAV sin manifiesto válido con estado `COMPLETE` no cuenta como resultado terminado.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:83e543a4f58c83d3c4328a83236977d04cf588eea07b22475b721868fd0831e7 -->

## Migrar un par de entregas anteriores

Detén otros procesos que escriban en la carpeta de la canción. Desde la raíz del repositorio, indica los dos IDs de las carpetas antiguas. Por ejemplo:

```sh
python -B -m scripts.migrate_prueba_b \
  --song-dir "/ruta/Tristania - Lethean River/CodeRabbit_Audios" \
  --method huber \
  --sdv-run a21a2d8d32db46978198728d97c0c8a6 \
  --sdi-run 0ad28907e89a42eb93157ed44c71b8a9
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:39e7d053db6b4597abbd370fa20febfe0531631a892bd82e4675e67b757a91f8 -->

Se comprueban ambos manifiestos, sus IDs y hashes, y las cuatro rutas antes de mover archivos. La salida muestra el SHA-256 anterior y posterior por rama. El comando verifica el nombre histórico en el manifiesto de origen y cambia únicamente `result.file` al nombre canónico del WAV en el manifiesto de destino. Los demás valores del JSON se conservan. Los resultados de otros métodos se quedan en sus ubicaciones originales. Si se interrumpe el traslado, repite el mismo comando para completarlo; una colisión con un archivo distinto se rechaza. En Termux la migración requiere que el montaje admita `renameat2(RENAME_NOREPLACE)`; si no lo admite, el comando se detiene. No se decodifica ni se vuelve a escribir audio.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4b883836f15c071773490158c7dbbc4726848b6718335343306222bdd6c40d2b -->

La CLI local ejecuta la rama explícitamente solicitada. No consulta TrustedHost ni S06 y no convierte los hashes o las declaraciones del usuario en acreditación. Exige 44.100 Hz, estéreo, igual número de frames, muestras finitas y hasta 100.000.000 bytes por entrada. La preparación y la alineación de los stems corresponden al usuario.

El cálculo conserva FLOAT64 y L/R por bloques hasta escribir el WAV IEEE Float32, sin procesamiento posterior. Se verifica el WAV cerrado y se copia desde el espacio privado al destino canónico. Reserva espacio para los seis archivos elegidos, el WAV temporal y el WAV de destino. `--output` permite seleccionar un directorio privado de temporales fuera de `Prueba_B`. Los temporales propios se eliminan tras un éxito o fallo controlado; un cierre forzado puede dejar una entrega incompleta. Evita que otros procesos escriban en la carpeta durante la entrega o la migración.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->

## Qué calcula cada método

- **Media ponderada.** Conserva la fórmula anterior: base primero, luego guías ordenadas por ID, con los mismos coeficientes de cada rama.
- **Mediana.** Usa la tercera de las cinco muestras **con signo** de cada canal e instante. Conserva la retícula de muestras y no usa reconstrucción espectral ni inventa fase. Los canales pueden elegir valores de guías distintas; un cambio de rango entre muestras puede alterar la envolvente, los ataques, los armónicos o la imagen estéreo. Una guía participa en el cálculo del rango, aunque su valor no sea la mediana. Es una referencia experimental, sin correcciones ni suavizado.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2c8543f18c5971d53d5120d96eec0d9b0b28bde4191bd5c4469f62450db32244 -->

- **Huber estéreo.** Por frame minimiza la suma de cinco pérdidas radiales de Huber sobre pares L/R. Parte de la mediana por canal y estima la escala como la mediana de las cinco distancias euclídeas a ese punto. Esa distancia es la transición cuadrática/lineal: el núcleo llega hasta la discrepancia central observada. La influencia de una guía es proporcional a `delta / max(delta, distancia)`, con el mismo factor en L/R. Cuando la mediana radial es cero y hay discrepancia, usa como piso la precisión de FLOAT64 relativa a la dispersión local, sin excluir términos; si las cinco coinciden, devuelve ese par. El cálculo se hace en coordenadas acotadas y recupera las unidades originales. El criterio de parada (64 épsilon en esas coordenadas, máximo 256 iteraciones) es numérico: si quedan frames pendientes, intenta Newton amortiguado y luego continúa la iteración de punto fijo si Newton no certifica una solución. Ambas vías comprueban residuo, gradiente y objetivo mediante las cotas del laboratorio. Si falla la certificación de un frame, la ruta falla sin publicar resultado. La regla de escala es experimental, sin umbrales acústicos calibrados. Los pesos pueden variar entre frames; por tanto, no garantiza continuidad perceptual, fase o preservación de transitorios.

Los métodos robustos usan memoria proporcional al bloque, sin FFT ni matrices de la canción completa. El propietario midió el laboratorio sintético en Termux/ARM64; el motor integrado aún no se ha medido allí ni se ha evaluado mediante escucha. Véase el [informe de recuperación](INFORME_RECUPERACION_HUBER_ARM64.md). Las comprobaciones sintéticas contrastan resultados exactos, el gradiente del objetivo Huber y la invariancia ante cambios de partición.

<!-- /coderabbit-ai-generated:v1 -->

## Wiener/MMSE: evidencia insuficiente

Las cinco señales estiman **el mismo componente**, no cinco fuentes distintas del Mix. Si se modelan como `yᵢ = s + eᵢ`, el LMMSE requiere covarianza de las observaciones y covarianza cruzada con el componente de referencia `s`; para deducirlas de errores, hacen falta estimaciones de sesgo, varianzas y correlaciones de esos errores. Se puede medir la covarianza de los stems, pero no separar de ella el componente verdadero y el error compartido. La similitud entre modelos y el Mix común no justifican asumir errores independientes ni sin sesgo. Mezclar cinco estimaciones con pesos fijos no es una implementación de Wiener.

En STFT compleja, un Wiener multicanal sobre el Mix también necesitaría modelos del componente objetivo y del resto, potencias y covarianzas espaciales estéreo regularizadas, más reconstrucción consistente. Adoptar una fase arbitraria desde magnitudes, o estimar el resto a partir de una resta no validada, arriesga cancelar transitorios, dejar filtraciones, suprimir colas o deformar el estéreo. Para reconsiderarlo se necesitan referencias con componentes conocidos o un modelo de mezcla verificable, y evidencia de que el método mejora una limitación concreta de los tres métodos actuales, conforme a [S08-B y §9.3 del informe V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md#93-corrección-c--separación-s08-a-vs-s08-b-y-especificación-de-wiener-filtering). No se implementa ni se ofrece como opción.


<!-- /coderabbit-ai-generated:v1 -->
