<!-- coderabbit-ai-generated:v1 -->

# Prueba B: preparación en Termux

Esta comprobación analiza el Mix de **Elis – Die Stadt**, los stems complementarios que indiques y, si los tienes a mano, los cuatro WAV publicados por tu Prueba A. Solo lee los archivos y escribe un informe JSON por la salida estándar. No ejecuta MVSEP, resta muestras, selecciona ganadores ni crea WAV. El informe tampoco concede permisos para una operación.

## Archivos y roles

Registra las salidas de cada pasada identificada. No uses un nombre de archivo como prueba de su semántica o su procedencia. Si desconoces un dato, omítelo: la CLI puede medir el archivo y te dirá qué falta.

| Clave de familia | Stem que alimentaría SDV | Stem que alimentaría SDI |
|---|---|---|
| `bs-roformer-124` · BS-Roformer 124 bands | instrumental completo | voz completa |
| `mel-band-roformer` · Mel-Band Roformer | instrumental completo | voz completa |
| `bs-polarformer` · BS-PolarFormer | instrumental completo | voz completa |
| `subroformer` · SubRoformer | instrumental completo | voz completa |

El motor ya tiene la receta `direct`: para SDV planifica `Mix − instrumental`; para SDI, `Mix − voz completa`. No se admiten como sustitutos una voz principal sola, coros solos, dereverb, ni un stem parcial o de semántica desconocida. El informe registra la semántica declarada; no la certifica. Si SubRoformer entrega 48 kHz, la lectura lo rechaza: aquí no se remuestrea. No se supone que cuatro variantes Roformer aporten cuatro errores independientes.

## Ejecutar el diagnóstico

Desde la raíz del checkout, usa un entorno Python con NumPy (MATA M3 se verificó con `numpy==2.5.5`); si hay FLAC, instala también los requisitos de lectura existentes en `mata/requirements.txt`. Reutiliza el Python de Termux que ejecutó la Prueba A. La versión concreta de NumPy disponible en tu dispositivo todavía no se probó con este comando.

Crea `elis-prueba-b.json` en tu directorio de trabajo. Este ejemplo muestra la estructura, con un solo stem declarado. Sustituye las rutas por archivos de Elis; las rutas relativas se interpretan desde el JSON. Añade las otras familias con las claves de la tabla y sus pares `instrumental` y `vocals` por separado. Puedes empezar solo con `song_id`, `mix` y `"families": {}` para verificar el Mix.

```json
{
  "song_id": "Elis - Die Stadt",
  "mix": "RUTA/Elis - Die Stadt.flac",
  "families": {
    "bs-roformer-124": {
      "instrumental": {"path": "RUTA/stem-instrumental.wav"}
    }
  },
  "prueba_a": {
    "rr-b": "RUTA/SDV_rr-b.wav",
    "rr-a-minus-d": "RUTA/SDV_rr-a-minus-d.wav",
    "k-e": "RUTA/SDI_k-e.wav",
    "k-c-plus-d": "RUTA/SDI_k-c-plus-d.wav"
  }
}
```

Para armar el plan canónico de cada candidato, completa bajo su familia: `pass_id`, `provider`, `model` (incluida la variante exacta), `checkpoint`, `version` y `config_sha256` (SHA-256 de la configuración efectiva). En cada stem, añade `slot` (identificador nativo) y `semantics_ref` (referencia al registro que identifica su rol completo). No rellenes estos campos con valores de otras canciones ni inventes metadatos. `prueba_a` es opcional y solo admite esos cuatro nombres.

```sh
job="$HOME/elis-prueba-b.json"
report="$HOME/elis-prueba-b-informe.json"
( set -C; python -m alice_sdv_sdi.prueba_b --job "$job" > "$report" )
```

`set -C` evita truncar un informe anterior. Si el archivo ya existe, usa un nombre nuevo. Un código 0 indica que se pudo producir el diagnóstico del Mix; revisa los estados por fuente y candidato. Un Mix inválido sale con código 1 y deja un diagnóstico de esa fuente; Ctrl-C sale con 130. Si el comando falla, el archivo de redirección puede quedar vacío.

## Qué mide y qué decide

- **MATA M1 y M3:** un análisis PRE del Mix y POST individual por stem o referencia A. En cada fuente, M3 reutiliza su propia lectura M1 por bloques, conserva cobertura y SHA-256 y reporta nivel, estéreo L/R y Mid/Side, pico, DC y espectro por canal. El ajuste espectral inicial es una ventana seno de 2.048 frames, salto de 1.024 frames y FFT de 2.048 a 44.100 Hz; son parámetros de medida, no umbrales de calidad. Se comprueban dos canales y los mismos frames que el Mix. Las referencias A deben ser WAV IEEE Float32. Los originales y referencias se abren en solo lectura.
- **Consenso:** S10 mantiene SDV y SDI independientes. S01 identifica `rr-b` y `k-e` como referencias de sus ramas; las otras rutas A también pueden añadirse al informe. S02 aporta la estrategia de selección individual, pero sus reglas para cambiar de base siguen sin validar. Un candidato técnicamente incompatible se bloquea; ningún indicador descriptivo o coincidencia de geometría autoriza una resta ni demuestra mejora.
- **Abstenciones:** si faltan archivos o datos de la pasada, el informe indica dónde. Si el motor construye la operación, queda `UNACCREDITED` hasta verificar su compatibilidad muestra a muestra. No se habilitan la calibración operativa M2, las comparaciones admisibles M4, la consolidación M5, la dispersión entre candidatos S04, ni pesos o fusiones. Las observaciones individuales permiten orientar qué escuchar en SDV y SDI, sin atribuir diferencias a fugas, colas, fase o timbre por sí solas.

**Pendiente para producir WAV adaptativos B:** además de tener los stems reales y sus roles confirmados, falta evidencia de compatibilidad de cada resta (rejilla de muestras, escala, polaridad y fase, vinculadas al Mix y a la pasada) y una regla S02 por rama respaldada por escucha, o una decisión explícita de qué candidato individual evaluar en vez de una regla automática. Incorporar cuatro variantes para observarlas no implica fusionarlas. Conserva los WAV de A como referencias para la escucha; ningún resultado de este diagnóstico los reemplaza.

Referencias: [Integración de consensos V1.1, S01–S04 y S06](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md), [Arquitectura Gemini](../investigacion_consensos_gemini/PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md), [Contrato MATA–motores](../diseno_motores_adaptativos/CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md) y [recetas del motor](../../alice_sdv_sdi/README.md). El observador M3 se incorpora sin modificaciones desde el commit `e9305350d9df9b59ae1ac1f5f0dd39a54586318f`.
