<!-- coderabbit-ai-generated:v1 -->

# Planificador asistido SDV–SDI · Hito 1

Implementa el inventario de solo lectura de la [arquitectura aprobada](ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md). Usa únicamente la biblioteca estándar de Python. El comando escribe el informe JSON en stdout; ninguna ruta mencionada dentro de un informe se abre.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ad778b8241869191091e6ca439f2557eebf03115c7e82b1931dee7cdf33e7cd4 -->

```sh
python -B -m alice_sdv_sdi.assisted_planner \
  --dossier /ruta/dossier-integrado.json \
  --review /ruta/revision-tecnica.json > inventario-asistido.json
```

<!-- /coderabbit-ai-generated:v1 -->

## Contratos V1

- **Entrada obligatoria:** `alice-prueba-b-dossier-v1`. Conserva las observaciones en su informe de origen y las referencia por hash y JSON Pointer. No recalcula evidencia.
- **Revisión opcional:** `alice-prueba-b-technical-review-v1`. Debe coincidir el identificador de canción y el hash del Mix; los conflictos de un candidato se registran en su rama.
- **Declaraciones opcionales:** `alice-assisted-declarations-v1`, con `song_id`, `mix_sha256` y `artifacts` indexado por `source_id` del dossier. Cada entrada declara `sha256` del artefacto, `mix_sha256`, `model_id`, `semantic_scope` y `semantics_ref`. Los alcances directos son `INSTRUMENTAL_ESTIMATE` y `FULL_VOCAL_ESTIMATE`. Solo añadir declaraciones explícitas respaldadas por documentación; el adaptador coteja la asociación con el dossier, no autentica al proveedor ni certifica lo que suena. Pasar este JSON con `--declarations`.
- **Salida:** `alice-assisted-inventory-v1` con `catalog_version`, identidad y referencia del Mix, huellas de entrada y resultados SDV/SDI independientes. Cada rama presenta su base, ruta individual prevista, auxiliares, motivos y referencias. `INVENTORIED` significa que la base directa está documentada, no que sea admisible para ejecutar. `BLOCKED` señala una base directa desconocida, incompleta o contradictoria. `DOCUMENTED`, `UNKNOWN` y `EXCLUDED` son estados de inventario; no sustituyen el estado original de procedencia o evaluación. Un catálogo `RECORDED` indica que el modelo aparece en el expediente, no que su stem sea admisible.

Los informes históricos pueden importarse sin declaraciones y sin `mt_81`. Mantener la procedencia parcial y la decisión guardada. Los componentes derivados aparecen como registros de base, pero esta fase no evalúa fórmulas ni elige rutas alternativas. No hay evaluación perceptual, recomendación, consenso, S06 nuevo ni generación autorizada.

Validación focalizada: `python3 -B -m unittest discover -s tests -p 'test_assisted_planner.py' -v`.
