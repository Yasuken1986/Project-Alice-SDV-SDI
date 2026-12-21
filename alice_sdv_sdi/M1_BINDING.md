<!-- coderabbit-ai-generated:v1 -->

# Adaptador de vinculación M1 V1

`alice_sdv_sdi.m1_binding.bind_m1_results(manifest, results_by_source_id)` comprueba que cada declaración M1 del [manifiesto V1](INPUT_MANIFEST.md) coincida con un objeto `mata.streaming.Result` y su `AudioInfo` suministrados por el anfitrión. No abre archivos ni invoca MATA. El anfitrión conserva por separado los resultados directamente devueltos por MATA y los asocia a sus fuentes.

## Entrada y resultado

- `manifest` es el objeto Python con el esquema V1. El adaptador toma una copia y ejecuta primero `ingest()`. Si es inválido, devuelve sus diagnósticos y no consulta los resultados.
- `results_by_source_id` puede ser un `dict` de IDs a resultados o una lista/tupla de pares `(source_id, result)`. La secuencia permite detectar IDs duplicados. Un diccionario ya construido no conserva claves duplicadas anteriores: el anfitrión debe usar pares si necesita detectarlas.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4dbaacae1c673f9f731adc21939f393056e44b9ce460173cfcea3161cc0a1ed0 -->

- Para cada fuente declarada se exige exactamente un `Result` del tipo exacto de MATA con un `AudioInfo` del tipo exacto cuando hay geometría. Se compara estrictamente el tipo y valor de todos los campos de ambas dataclasses, incluidos estado, cobertura, intervalos, motivo, frecuencia, hash y geometría. Se comprueban todas las fuentes aunque el catálogo no use alguna en una receta. Las fuentes extra y los duplicados se rechazan.
- En caso de éxito, `Binding.ingestion` es el resultado de `ingest()`, `Binding.catalog` accede a su catálogo, `evidence` contiene cada ID, pasada, referencia M1, hash observado por M1 (o `None`) y el `Result` suministrado, y `diagnostics` está vacío. Una discrepancia devuelve `ingestion=None`, `catalog=None`, evidencia vacía y diagnósticos ordenados; no entrega un catálogo parcialmente vinculado.
- Los diagnósticos `invalid_manifest`, `missing_result`, `extra_result`, `duplicate_result`, `invalid_type`, `field_mismatch`, `invalid_source_id`, `invalid_entry` e `invalid_results` identifican fuente, pasada cuando existe, campo y motivo. El orden de los pares no cambia el resultado.
- Los estados `incomplete`, `failed`, `interrupted` y `unknown` que coinciden se conservan. Para estos estados, se puede vincular una geometría o un hash ausente si la ausencia coincide en el objeto M1 y el campo correspondiente del manifiesto. El hash que declara el artefacto se conserva por separado en `ingestion.sources`; jamás rellena `Result.sha256` ni `BindingEvidence.sha256`. Si se declara un hash M1 y el objeto lo omite o trae otro, o si se omite en el manifiesto y el objeto sí trae uno, la vinculación falla. `complete` conserva el requisito de hash y geometría presentes y coincidentes. Un estado no completo vinculado sigue sin habilitar la planificación que exige una lectura completa.

<!-- /coderabbit-ai-generated:v1 -->

## Ejemplo válido

Con el manifiesto de ejemplo de [ingesta](INPUT_MANIFEST.md) y los objetos sintéticos `Result` correspondientes en un registro de prueba:

```python
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.orchestrator import orchestrate

# El anfitrión proporciona manifest y objetos Result para "mix", "rr-B" y "k-E".
binding = bind_m1_results(manifest, [
    ("mix", host_results["mix"]),
    ("rr-B", host_results["rr-B"]),
    ("k-E", host_results["k-E"]),
])
assert binding.diagnostics == ()
decisiones = orchestrate(binding.catalog)
# Sin evidencia sintética adicional, SDV y SDI se abstienen.
```

Este ejemplo presupone que los campos de cada objeto coinciden con el manifiesto. El registro de producción debe contener los objetos conservados por el anfitrión, no objetos construidos desde el manifiesto.

## Ejemplo rechazado

Si el anfitrión omite `rr-B` en el ejemplo anterior, el resultado es `catalog=None`, `ingestion=None` y:

```text
missing_result | source_id=rr-B | pass_id=rr | no M1 result supplied for source_id
```

## Límite de confianza

La igualdad de campos no autentica el productor, la ruta ni el archivo: un tercero podría construir un `Result` idéntico. La procedencia del registro y el vínculo entre fuente y resultado son responsabilidades del componente anfitrión. El adaptador no reemplaza esa frontera ni autoriza compatibilidad muestra a muestra, fidelidad de fase o una resta. Tampoco modifica estados, motores, MATA ni la compuerta.

## Pruebas sintéticas

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_m1_binding.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_input_manifest.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_motor_orchestrator.py' -v
```
