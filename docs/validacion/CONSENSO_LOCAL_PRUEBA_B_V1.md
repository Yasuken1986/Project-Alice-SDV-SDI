<!-- coderabbit-ai-generated:v1 -->

# Prueba B: consenso lineal experimental en Termux

## Decisión y alcance

La CLI práctica ya producía las cuatro recetas individuales. Esta ampliación añade un único método de fusión: ponderación lineal en tiempo, anclada a la base, con pesos explícitos para una canción. El [diseño asistido, estrategia inicial](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7571e29ba5d827aefa52898ce0cdbc23ae520297/docs/diseno_motores_adaptativos/ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) y el [núcleo DSP sintético](NUCLEO_DSP_SINTETICO_HITO_8_1.md) definen esta aritmética. La CLI comparte su validación de pesos y usa el ejecutor por bloques y el escritor WAV existentes.

| Ruta solicitada | Base obligatoria | Guías activas | Salida experimental |
|---|---|---|---|
| `sdv-consensus` | `rr_b`, instrumental Reverb Removal `mt_9` | `instrumental-full` | Mix − estimación instrumental ponderada |
| `sdi-consensus` | `k_e`, voz completa Karaoke `mt_8` | `vocals-full` | Mix − estimación vocal ponderada |

**Cambio autorizado para la vía local:** el diseño funcional V1, §4, exige S06 favorable para aprobar una fusión. Esta ruta experimental permite ejecutar una configuración elegida explícitamente por el propietario sin ese dictamen ni registros de acreditación. El informe devuelve `EXPERIMENTAL_LOCAL` y `acoustic_compatibility: NOT_VERIFIED`. La CLI acreditada conserva sus reglas. El rol de una guía es una declaración del operador, nunca una inferencia del nombre del archivo ni una prueba de lo que contiene.

## Alternativas examinadas

| Alternativa | Decisión inicial | Motivo |
|---|---|---|
| Base sola, S01 | Respaldo explícito: `rr-b` y `k-e`. | Permite evaluar cada base sola y continuar si ninguna guía disponible está justificada. |
| Lineal con ancla | Implementada en modo experimental. | Permite variar las guías y sus pesos por canción y rama, empezando por base más una guía. No requiere FFT, nuevas dependencias ni ponderar las salidas finales. |
| Core-4 o especialista | Catálogo de opciones; selección explícita por canción y rama. | La [comparación MATA de Elis](elis-prueba-b/COMPARACION_DESCRIPTIVA_HITO_7_3.md) documenta diferencias de descriptores para `mt_171`, `mt_4`, `mt_163` y `mt_189`, pero no demuestra compatibilidad, diversidad de errores ni ganancia perceptual. `mt_81` puede declararse para otra canción si el operador dispone de esa salida. No está disponible en la evidencia publicada de Elis. |
| S02 o S03 automático | Aplazado. Adaptación inicial mediante configuración explícita. | MATA aporta contexto para decidir qué probar; las reglas y pesos automáticos requieren evidencia validada. No se deducen de RMS, espectro, nombre del modelo ni de puntuaciones externas. |
| S09 robusto | Aplazado. | El [informe integrado V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) requiere al menos tres estimaciones comparables y diversidad justificada, además de definir distancia, representación y continuidad. El acuerdo de una mayoría puede borrar detalles legítimos o reforzar errores compartidos. |
| Máscaras, STFT compleja, Wiener o híbridos | Fuera de esta primera versión. | Requieren representaciones, evidencia o parámetros no demostrados en las guías disponibles. |

El encargo adjunto a Antigravity aportó preguntas sobre cardinalidad, redundancia, tratamiento L/R y la distinción entre plenitud y ausencia de bleed; es una propuesta de investigación. La selección del método anterior se fundamenta en el contrato de este repositorio, los documentos de Alice/Gemini sintetizados en V1.1, y el código y expedientes ya disponibles.

## Preparar y ejecutar una rama

Ejemplo ilustrativo de `trabajo.json`. Los pesos y nombres se muestran solo para explicar el formato; no son una recomendación para Elis ni otra canción. Las rutas relativas se resuelven desde el archivo JSON.

```json
{
  "mix": "Mix.flac",
  "rr_b": "RR-B.wav",
  "k_e": "Karaoke-E.wav",
  "consensus": {
    "SDV": {
      "base_numerator": 3,
      "denominator": 4,
      "guides": {
        "mt_4": {"path": "MelBand-I.wav", "role": "instrumental-full", "numerator": 1}
      }
    },
    "SDI": {
      "base_numerator": 3,
      "denominator": 4,
      "guides": {
        "mt_163": {"path": "PolarFormer-V.wav", "role": "vocals-full", "numerator": 1}
      }
    }
  }
}
```

- Incluye solo las guías elegidas para esa canción. Los numeradores son enteros no negativos; el de la base es positivo y la suma debe igualar exactamente al denominador positivo. Un término de peso cero, por ejemplo `"mt_189": {"numerator": 0}`, no necesita archivo y no se lee. Si se seleccionó una guía activa y falta, el comando falla. El operador puede corregir la configuración o ejecutar la base por separado: no se cambian pesos ni receta en silencio.
- Cada invocación analiza solo el Mix, la base de la rama seleccionada y sus guías activas. El mismo JSON admite ambas ramas; sus pesos y guías pueden ser completamente distintos. Sin `--route`, el lote de las cuatro recetas individuales conserva su comportamiento.
- Usa el mismo Mix preparado para todos los operandos de esa rama. Acepta Mix WAV o FLAC según el lector disponible; entrega las guías como WAV con el alcance semántico indicado. La CLI conserva los controles de integridad de lectura y de viabilidad numérica: 44.100 Hz, dos canales, el mismo número de frames, valores finitos, límite vigente de 100.000.000 bytes por entrada y publicación sin reemplazo. Igualdad de frames no demuestra alineación o fase.

```sh
job="$HOME/alice-termux/trabajo.json"
out=$(mktemp -d "$HOME/alice-prueba-b.XXXXXX") || exit 1
python -m alice_sdv_sdi.termux_cli run --route sdv-consensus --job "$job" --output "$out"
python -m alice_sdv_sdi.termux_cli run --route sdi-consensus --job "$job" --output "$out"
```

Usa `prepare` o `check` en lugar de `run` para ver archivos, hashes, fórmula y pesos sin publicar WAV. Se generan `SDV_sdv-consensus.wav` y `SDI_sdi-consensus.wav`; la prueba de comparación puede generar la base correspondiente por separado con `--route rr-b` o `--route k-e`.

El cálculo recorre muestras L/R por bloques en FLOAT64, con la base primero y las guías en orden de ID. Los resultados se convierten a WAV IEEE Float32 al escribir; no se normalizan, remuestrean, ecualizan ni limitan. Las copias de trabajo de las entradas se guardan en disco privado durante la operación; su espacio crece con el tamaño de los archivos, la memoria no necesita una copia completa de las señales.

## Ampliación y validación

Conservar el catálogo y la aritmética separados de la elección por canción. Antes de incorporar una segunda familia, comparar primero la base con base más una única guía en un pasaje documentado; buscar en SDV pérdidas de timbre, respiraciones y colas, y en SDI restos vocales o pérdida de ataques y cuerpo. Incorporar varios auxiliares solo si aportan efectos útiles diferenciados; conservar la base si el beneficio es incierto. Las pruebas sintéticas comprueban aritmética y contratos de lectura/escritura. La escucha y el ensayo en Android siguen pendientes.
