<!-- coderabbit-ai-generated:v1 -->

# Manifiesto de ingesta SDV/SDI V1

La función `ingest(manifest)` recibe un objeto Python equivalente a JSON, de una sola canción. No abre rutas ni calcula lecturas M1: transforma registros M1 aportados por el llamador a los tipos existentes `Result`, `AudioInfo` y `Status`. Las referencias y los resultados son declaraciones: la ingesta comprueba su coherencia, pero no autentica la procedencia ni verifica los bytes.

## Esquema completo

Todos los objetos tienen los campos indicados exactamente; campos omitidos o adicionales se rechazan. Los identificadores, referencias y cadenas requeridas deben ser no vacíos. Los enteros son enteros JSON, sin booleanos, y las profundidades y geometría son positivas.

- Raíz: `schema_version` (entero 1), `song_id`, `run_id`, `mix` (artefacto), `passes`, `stems` y `derivations` (tres arrays).
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:abae4c4d42e794fe044732422c775af1de551b05d429b0585e87bb2bc768ca95 -->

- Artefacto: `source_id`, `location`, `sha256`, `m1_reference`, `m1`. Las referencias son opacas y no se abren. Si se declara un hash, debe contener 64 caracteres hexadecimales minúsculos. En estado `complete` ambos hashes son obligatorios. En los demás estados, `m1.sha256` puede ser null y el hash del artefacto queda como declaración separada, también nullable. Si M1 trae un hash, el hash del artefacto debe coincidir. Los `source_id` del Mix y de los stems deben ser únicos.
- `m1`: `status` (valor textual de `mata.streaming.Status`: `complete`, `incomplete`, `interrupted`, `failed` o `unknown`), `expected_frames`, `completed_frames`, `completed_blocks`, `affected_block`, `affected_start`, `affected_end`, `reason`, `sample_rate`, `sha256` e `info`. Los campos `expected_frames`, `affected_block`, `affected_start`, `affected_end` y `sample_rate` admiten entero no negativo o null; `reason` es cadena no vacía o null; `completed_frames` y `completed_blocks` son enteros no negativos. Para estados distintos de `complete`, se permite `info: null` cuando M1 no produjo geometría. Una frecuencia ausente se conserva como null cuando no hay geometría; si se declara `info`, las dos frecuencias deben coincidir. Para `complete`, se exigen geometría, frecuencia y SHA-256 de M1; frames esperados y leídos deben igualar la geometría, con al menos un bloque y sin datos de fallo. Lecturas incompletas se conservan con su estado; el orquestador no las convierte en candidatas admisibles.
- `info`: `container`, `subtype`, `bits`, `sample_rate`, `channels`, `frames`, `size_bytes`, `storage_bits`, `numeric_type`. Cadenas no vacías; los números son enteros no negativos y, salvo `size_bytes`, positivos. `m1.sample_rate` debe coincidir con `info.sample_rate`.

<!-- /coderabbit-ai-generated:v1 -->
- Cada pasada: `pass_id`, `mix_source_id`, `provider`, `family`, `model`, `checkpoint`, `version`, `configuration`, `configuration_sha256`, `add_opt2`. El ID de pasada es único y el Mix debe ser el original. `family` usa el valor exacto del enum `Family`; `add_opt2` es 0, 1 o null, y es obligatorio para Karaoke.
- `configuration` es un objeto JSON con números finitos y claves de texto. Su hash SHA-256 se calcula sobre UTF-8 ASCII de `json.dumps(config, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)`. El serializador Python establece la representación numérica de V1. La salida conserva la configuración canónica por pasada.
- Cada stem: `stem_id` único, `pass_id`, `origin_pass_id` (declaración de procedencia que debe coincidir con la pasada asignada), `slot`, `role` (valor exacto del enum `Role`), `semantics_ref` y `artifact`. No se admiten dos stems para el mismo slot de una pasada.
- Cada derivación: `derivation_id` único, `pass_id`, `recipe_id`, `stem_ids` (array sin duplicados) y `semantics_ref`. La receta debe existir en el motor para esa familia y ser derivada; los stems deben pertenecer a esa misma pasada y corresponder exactamente a sus slots y roles. Solo se admite una declaración por par pasada/receta.

## Resultado y reglas

`Ingestion.catalog` contiene el resultado de `build_catalog` solo si todo el manifiesto es válido. `accepted` enumera los IDs aplicados con prefijos `mix:`, `pass:`, `stem:` y `derivation:`. Si hay errores, `catalog` es null y `accepted`, `sources` y `configurations` están vacíos: ningún registro se aplica parcialmente. `rejected` contiene diagnósticos ordenados por tipo, ID, pasada y motivo. Una omisión de un stem que no está referenciado por una derivación no invalida el manifiesto: `catalog.omissions` explica qué ruta no puede construirse.

`sources` conserva la ubicación, referencia M1 y hash; `configurations` conserva cada configuración canónica. No se infiere semántica de los nombres ni se mezclan pasadas. Los candidatos no representan acreditación de compatibilidad: el selector se abstiene sin evidencia adicional, y las simulaciones no habilitan audio real.

## Ejemplo válido sintético

Los hashes y resultados M1 siguientes son fixtures de prueba; no corresponden a lecturas reales.

```json
{
  "schema_version": 1,
  "song_id": "song",
  "run_id": "run",
  "mix": {
    "source_id": "mix",
    "location": "fixture:mix",
    "sha256": "2f907a6de331cc77376c52e70ba55765a30be18cd9bc69587585fbb71b80de1d",
    "m1_reference": "fixture:m1:mix",
    "m1": {
      "status": "complete",
      "expected_frames": 8,
      "completed_frames": 8,
      "completed_blocks": 1,
      "affected_block": null,
      "affected_start": null,
      "affected_end": null,
      "reason": null,
      "sample_rate": 44100,
      "sha256": "2f907a6de331cc77376c52e70ba55765a30be18cd9bc69587585fbb71b80de1d",
      "info": {
        "container": "SYNTHETIC",
        "subtype": "FLOAT64",
        "bits": 64,
        "sample_rate": 44100,
        "channels": 2,
        "frames": 8,
        "size_bytes": 128,
        "storage_bits": 64,
        "numeric_type": "float64"
      }
    }
  },
  "passes": [
    {
      "pass_id": "rr",
      "mix_source_id": "mix",
      "provider": "fixture",
      "family": "MVSEP Reverb Removal",
      "model": "fixture-model",
      "checkpoint": "fixture-cp",
      "version": "fixture-v1",
      "configuration": {
        "model_mode": "fixture",
        "parameter": 2
      },
      "configuration_sha256": "8490b7e73ebdc8ff89fd62eb1808bd6b26339782ae03f4b32c21b60cf611837c",
      "add_opt2": null
    },
    {
      "pass_id": "k",
      "mix_source_id": "mix",
      "provider": "fixture",
      "family": "MVSEP Karaoke",
      "model": "fixture-model",
      "checkpoint": "fixture-cp",
      "version": "fixture-v1",
      "configuration": {
        "model_mode": "fixture",
        "parameter": 2
      },
      "configuration_sha256": "8490b7e73ebdc8ff89fd62eb1808bd6b26339782ae03f4b32c21b60cf611837c",
      "add_opt2": 0
    }
  ],
  "stems": [
    {
      "stem_id": "rr-B",
      "pass_id": "rr",
      "origin_pass_id": "rr",
      "slot": "B",
      "role": "instrumental_estimate",
      "semantics_ref": "fixture:semantic:rr-B",
      "artifact": {
        "source_id": "rr-B",
        "location": "fixture:rr-B",
        "sha256": "8300cf1643608d78361066afbc68a6cbe729d734e59071a9287fb1fed4813d5b",
        "m1_reference": "fixture:m1:rr-B",
        "m1": {
          "status": "complete",
          "expected_frames": 8,
          "completed_frames": 8,
          "completed_blocks": 1,
          "affected_block": null,
          "affected_start": null,
          "affected_end": null,
          "reason": null,
          "sample_rate": 44100,
          "sha256": "8300cf1643608d78361066afbc68a6cbe729d734e59071a9287fb1fed4813d5b",
          "info": {
            "container": "SYNTHETIC",
            "subtype": "FLOAT64",
            "bits": 64,
            "sample_rate": 44100,
            "channels": 2,
            "frames": 8,
            "size_bytes": 128,
            "storage_bits": 64,
            "numeric_type": "float64"
          }
        }
      }
    },
    {
      "stem_id": "k-E",
      "pass_id": "k",
      "origin_pass_id": "k",
      "slot": "E",
      "role": "full_vocal_estimate",
      "semantics_ref": "fixture:semantic:k-E",
      "artifact": {
        "source_id": "k-E",
        "location": "fixture:k-E",
        "sha256": "3d7ad35f28c6c7631096f8f61bd22469d144bc30327b748fa915a69da1cd74e2",
        "m1_reference": "fixture:m1:k-E",
        "m1": {
          "status": "complete",
          "expected_frames": 8,
          "completed_frames": 8,
          "completed_blocks": 1,
          "affected_block": null,
          "affected_start": null,
          "affected_end": null,
          "reason": null,
          "sample_rate": 44100,
          "sha256": "3d7ad35f28c6c7631096f8f61bd22469d144bc30327b748fa915a69da1cd74e2",
          "info": {
            "container": "SYNTHETIC",
            "subtype": "FLOAT64",
            "bits": 64,
            "sample_rate": 44100,
            "channels": 2,
            "frames": 8,
            "size_bytes": 128,
            "storage_bits": 64,
            "numeric_type": "float64"
          }
        }
      }
    }
  ],
  "derivations": []
}
```

El resultado tiene `rejected=()`, un catálogo con `rr-b` para SDV y `k-e` para SDI. Sin evidencia sintética de correspondencia, ambos selectores se abstienen.

## Ejemplo rechazado

Cambiar el stem `rr-B` anterior a `"origin_pass_id": "otra-pasada"` produce `catalog=None` y:

```text
stem | rr-B | pasada=rr | origin_pass_id conflicts with pass_id
```

## Pruebas sintéticas

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_input_manifest.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_motor_orchestrator.py' -v
```

No hay exploración de carpetas, lectura de audio, inferencia, conversión ni render. Las referencias de archivo, resultados M1 y semánticas aún requieren verificación por una integración confiable.
