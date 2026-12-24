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


## Preparar y ejecutar una rama

Ejemplo de `trabajo.json` con la distribución inicial de referencia: 50 % para la base y 12,5 % para cada guía. Los pesos se declaran por separado para cada rama; no hay valores predeterminados ni una ponderación recomendada para todas las canciones. Las rutas relativas se resuelven desde el JSON.

```json
{
  "mix": "Mix.flac",
  "rr_b": "RR-B.wav",
  "k_e": "Karaoke-E.wav",
  "consensus": {
    "SDV": {
      "base_numerator": 4,
      "denominator": 8,
      "guides": {
        "mt_171": {"path": "mt_171-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_4": {"path": "mt_4-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_163": {"path": "mt_163-I.wav", "role": "instrumental-full", "numerator": 1},
        "mt_189": {"path": "mt_189-I.wav", "role": "instrumental-full", "numerator": 1}
      }
    },
    "SDI": {
      "base_numerator": 4,
      "denominator": 8,
      "guides": {
        "mt_171": {"path": "mt_171-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_4": {"path": "mt_4-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_163": {"path": "mt_163-V.wav", "role": "vocals-full", "numerator": 1},
        "mt_189": {"path": "mt_189-V.wav", "role": "vocals-full", "numerator": 1}
      }
    }
  }
}
```

- La rama seleccionada necesita su base y exactamente las cuatro guías Core-4. En `weighted_mean`, los numeradores son enteros positivos y suman exactamente el denominador común positivo. Si falta una contribución, hay un peso no positivo o aparece otro modelo, el consenso falla sin redistribuir pesos.
- `median` y `huber` aceptan el mismo JSON para comparar las entradas sin cambios: validan los pesos declarados, pero no los aplican. Como alternativa, la configuración de la rama puede contener solo `guides`, con `path` y `role` en cada guía. Ambos métodos usan NumPy de los requisitos existentes de MATA para el cálculo por bloques.
- Cada invocación lee el Mix, la base y las cuatro guías de la rama seleccionada. La otra rama puede omitirse del JSON. Sin `--route`, sigue disponible el lote de cuatro recetas individuales.
- Usa el mismo Mix preparado para todos los operandos de esa rama. Acepta Mix WAV o FLAC según el lector disponible; entrega las guías como WAV con el alcance semántico indicado. La CLI conserva los controles de integridad de lectura y de viabilidad numérica: 44.100 Hz, dos canales, el mismo número de frames, valores finitos, límite vigente de 100.000.000 bytes por entrada y publicación sin reemplazo. Igualdad de frames no demuestra alineación o fase.

```sh
job="$HOME/alice-termux/trabajo.json"
out=$(mktemp -d "$HOME/alice-prueba-b.XXXXXX") || exit 1
python -m alice_sdv_sdi.termux_cli run --route sdv-consensus --job "$job" --output "$out"
python -m alice_sdv_sdi.termux_cli run --route sdi-consensus --method weighted_mean --job "$job" --output "$out"
python -m alice_sdv_sdi.termux_cli run --route sdv-consensus --method median --job "$job" --output "$out"
python -m alice_sdv_sdi.termux_cli run --route sdi-consensus --method huber --job "$job" --output "$out"
```

Usa `prepare` o `check` con las mismas opciones para inspeccionar archivos, hashes y método sin publicar WAV. La media conserva los nombres `SDV_sdv-consensus.wav` y `SDI_sdi-consensus.wav`; los otros métodos añaden `_median` o `_huber` antes de `.wav`. Cualquiera de los tres métodos admite ambas ramas. Las recetas base `rr-b` y `k-e` se ejecutan por separado sin `--method`.

El cálculo recorre muestras L/R por bloques en FLOAT64, con la base primero y las guías en orden de ID. Los resultados se convierten a WAV IEEE Float32 al escribir; no se normalizan, remuestrean, ecualizan ni limitan. Las copias de trabajo de las entradas se guardan en disco privado durante la operación; su espacio crece con el tamaño de los archivos, la memoria no necesita una copia completa de las señales.

## Qué calcula cada método

- **Media ponderada.** Conserva la fórmula anterior: base primero, luego guías ordenadas por ID, con los mismos coeficientes de cada rama.
- **Mediana.** Usa la tercera de las cinco muestras **con signo** de cada canal e instante. Conserva la retícula de muestras y no usa reconstrucción espectral ni inventa fase. Los canales pueden elegir valores de guías distintas; un cambio de rango entre muestras puede alterar la envolvente, los ataques, los armónicos o la imagen estéreo. Una guía participa en el cálculo del rango, aunque su valor no sea la mediana. Es una referencia experimental, sin correcciones ni suavizado.
- **Huber estéreo.** Por frame minimiza la suma de cinco pérdidas radiales de Huber sobre pares L/R. Parte de la mediana por canal y estima la escala como la mediana de las cinco distancias euclídeas a ese punto. Esa distancia es la transición cuadrática/lineal: el núcleo llega hasta la discrepancia central observada. La influencia de una guía es proporcional a `delta / max(delta, distancia)`, con el mismo factor en L/R. Cuando la mediana radial es cero y hay discrepancia, usa como piso la precisión de FLOAT64 relativa a la dispersión local, sin excluir términos; si las cinco coinciden, devuelve ese par. El cálculo se hace en coordenadas acotadas y recupera las unidades originales. El criterio de parada (64 épsilon en esas coordenadas, máximo 256 iteraciones) es numérico: si no converge, la ruta falla sin publicar resultado. La regla de escala es experimental, sin umbrales acústicos calibrados. Los pesos pueden variar entre frames; por tanto, no garantiza continuidad perceptual, fase o preservación de transitorios.

Los métodos robustos usan memoria proporcional al bloque, sin FFT ni matrices de la canción completa. No se midió rendimiento en Termux/ARM64 ni se hizo una escucha. Las comprobaciones sintéticas contrastan resultados exactos, el gradiente del objetivo Huber y la invariancia ante cambios de partición.

## Wiener/MMSE: evidencia insuficiente

Las cinco señales estiman **el mismo componente**, no cinco fuentes distintas del Mix. Si se modelan como `yᵢ = s + eᵢ`, el LMMSE requiere covarianza de las observaciones y covarianza cruzada con el componente de referencia `s`; para deducirlas de errores, hacen falta estimaciones de sesgo, varianzas y correlaciones de esos errores. Se puede medir la covarianza de los stems, pero no separar de ella el componente verdadero y el error compartido. La similitud entre modelos y el Mix común no justifican asumir errores independientes ni sin sesgo. Mezclar cinco estimaciones con pesos fijos no es una implementación de Wiener.

En STFT compleja, un Wiener multicanal sobre el Mix también necesitaría modelos del componente objetivo y del resto, potencias y covarianzas espaciales estéreo regularizadas, más reconstrucción consistente. Adoptar una fase arbitraria desde magnitudes, o estimar el resto a partir de una resta no validada, arriesga cancelar transitorios, dejar filtraciones, suprimir colas o deformar el estéreo. Para reconsiderarlo se necesitan referencias con componentes conocidos o un modelo de mezcla verificable, y evidencia de que el método mejora una limitación concreta de los tres métodos actuales, conforme a [S08-B y §9.3 del informe V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md#93-corrección-c--separación-s08-a-vs-s08-b-y-especificación-de-wiener-filtering). No se implementa ni se ofrece como opción.


<!-- /coderabbit-ai-generated:v1 -->
