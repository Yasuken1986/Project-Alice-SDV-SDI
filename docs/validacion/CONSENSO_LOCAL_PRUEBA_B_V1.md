<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1bbc7bbb5a178a9078ec3789725a7afac47a1b8df337b2a3bcaefc160e5b5d8d -->

# Prueba B: consenso lineal experimental en Termux

## Decisión y alcance

El método de consenso local es `weighted_mean`: una media ponderada en el dominio temporal con la base y las cuatro guías Core-4. Los pesos se declaran por canción y rama. El [diseño asistido, estrategia inicial](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/7571e29ba5d827aefa52898ce0cdbc23ae520297/docs/diseno_motores_adaptativos/ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) y el [núcleo DSP sintético](NUCLEO_DSP_SINTETICO_HITO_8_1.md) definen esta aritmética. La CLI comparte su validación de pesos y usa el ejecutor por bloques y el escritor WAV existentes.

| Ruta solicitada | Base obligatoria | Guías Core-4 obligatorias | Salida experimental |
|---|---|---|---|
| `sdv-consensus` | `rr_b`, instrumental Reverb Removal `mt_9` | `instrumental-full` | Mix − estimación instrumental ponderada |
| `sdi-consensus` | `k_e`, voz completa Karaoke `mt_8` | `vocals-full` | Mix − estimación vocal ponderada |

**Cambio autorizado para la vía local:** el diseño funcional V1, §4, exige S06 favorable para aprobar una fusión. Esta ruta experimental permite ejecutar una configuración elegida explícitamente por el propietario sin ese dictamen ni registros de acreditación. El informe devuelve `EXPERIMENTAL_LOCAL` y `acoustic_compatibility: NOT_VERIFIED`. La CLI acreditada conserva sus reglas. El rol de una guía es una declaración del operador, nunca una inferencia del nombre del archivo ni una prueba de lo que contiene.

## Alternativas examinadas

| Alternativa | Decisión inicial | Motivo |
|---|---|---|
| Base sola, S01 | Respaldo explícito: `rr-b` y `k-e`. | Permite evaluar cada base sola y comparar contra el consenso completo. |
| Lineal con ancla | Implementada en modo experimental. | Permite variar los pesos de las mismas guías por canción y rama, manteniendo las cinco contribuciones. No requiere FFT, nuevas dependencias ni ponderar las salidas finales. |
| Core-4 | Obligatorio para el consenso local. | Son `mt_171`, `mt_4`, `mt_163` y `mt_189`. El informe MATA de Elis describe diferencias; no demuestra mejora perceptual. |
| S02 o S03 automático | Aplazado. Adaptación inicial mediante configuración explícita. | MATA aporta contexto para decidir qué probar; las reglas y pesos automáticos requieren evidencia validada. No se deducen de RMS, espectro, nombre del modelo ni de puntuaciones externas. |
| S09 robusto | Aplazado. | El [informe integrado V1.1](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md) requiere al menos tres estimaciones comparables y diversidad justificada, además de definir distancia, representación y continuidad. El acuerdo de una mayoría puede borrar detalles legítimos o reforzar errores compartidos. |
| Máscaras, STFT compleja, Wiener o híbridos | Fuera de esta primera versión. | Requieren representaciones, evidencia o parámetros no demostrados en las guías disponibles. |

El encargo adjunto a Antigravity aportó preguntas sobre cardinalidad, redundancia, tratamiento L/R y la distinción entre plenitud y ausencia de bleed; es una propuesta de investigación. La selección del método anterior se fundamenta en el contrato de este repositorio, los documentos de Alice/Gemini sintetizados en V1.1, y el código y expedientes ya disponibles.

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

- La rama seleccionada necesita su base y exactamente las cuatro guías Core-4. Todos los numeradores deben ser enteros positivos y sumar exactamente el denominador común positivo. Si falta una contribución, hay un peso no positivo o aparece otro modelo, el consenso falla sin redistribuir pesos.
- Cada invocación lee el Mix, la base y las cuatro guías de la rama seleccionada. La otra rama puede omitirse del JSON. Sin `--route`, sigue disponible el lote de cuatro recetas individuales.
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

Para una comparación futura, contrastar cada consenso completo con su receta base individual. En SDV revisar timbre vocal, respiraciones y colas; en SDI revisar restos vocales, ataques y cuerpo instrumental. Las pruebas sintéticas verifican aritmética y el formato de salida; la escucha y la ejecución en Android quedan pendientes.

<!-- /coderabbit-ai-generated:v1 -->
