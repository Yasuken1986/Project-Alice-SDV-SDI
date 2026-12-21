<!-- coderabbit-ai-generated:v1 -->

# Adaptador de plan a compuerta SDV/SDI V1

La [etapa 1 del plan](../docs/diseno_motores_adaptativos/PLAN_MOTOR_OPERATIVO_SDV_SDI_V1.md) se implementa en [`route_adapter.py`](route_adapter.py):

```python
from alice_sdv_sdi.route_adapter import PreparedRoute, prepare

result = prepare(binding, branch, candidate, attempt, host_registry)
if isinstance(result, PreparedRoute):
    request = result.operation
else:
    print(result.code, result.field, result.message)
```

- `binding`: resultado exitoso de `bind_m1_results()`. `branch` es el enum `Engine`; `candidate` es el objeto del catálogo de esa rama; `attempt` es un ID explícito, no vacío.
- `host_registry`: mapa de ID de candidato a `HostRoute`. Registra candidato, canción, ejecución, pasada y receta. La `Configuration` de la compuerta incluye proveedor, familia, modelo, checkpoint, versión y hash de configuración efectivo, que deben coincidir exactamente con el catálogo. El modo se representa como `"0"` o `"1"` para Karaoke y `None` si `add_opt2` no aplica. `path_revision` es una referencia explícita del anfitrión. `native_stem` usa los slots del plan, en su orden, unidos por comas: `B`, `A,D`, `E` o `C,D` para estas rutas.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1b5a9f24539bea53f11e99fea9e0d6c7bc9b1786509af5cd031d6d665fc8f6eb -->

- Las fuentes requeridas tienen exactamente un `HostSource` con `SourceReference` completo y referencia inmutable que coincide con la ubicación del manifiesto vinculada. El anfitrión declara esa ubicación inmutable desde el principio; esta versión no resuelve alias ni rutas mutables. El hash observado y la pasada se cotejan con la evidencia M1, incluidos los campos exactos del resultado. `provider_input` debe coincidir exactamente con el Mix original al que apunta `mix_source_id`: mismo ID, SHA-256 y referencia inmutable. En esta etapa no hay un contrato para sustituir la entrada mediante una transformación.

<!-- /coderabbit-ai-generated:v1 -->
- `PreparedRoute` conserva el plan del motor y una sola `compatibility_gate.Operation` por intento. La revisión usa `engines:v1:<recipe_id>`, como referencia a la receta existente. La traducción conserva orden, signos, dependencias, identidad y geometría. Para una derivación, el último paso referencia el paso interno por ID; no hay un artefacto intermedio materializado.

## Rechazos

La lista permitida es SDV `rr-b` y `rr-a-minus-d`, y SDI `k-e` y `k-c-plus-d`. No se reconstruyen reglas de recetas: el grafo vinculado se contrasta con `operations_for()` antes de traducirlo. Se rechazan candidatos ajenos, cambios de tipo o valor en el plan, signos y dependencias alterados, falta de evidencia M1 completa con hash, geometría fuera del alcance de compuerta V1 y referencias ausentes, duplicadas o discrepantes. La salida en esos casos es un `PreparationDiagnostic` sin operación. Los candidatos omitidos por el catálogo pueden consultarse en `catalog.omissions`. La validación comprueba únicamente las hojas de la ruta solicitada una vez que la vinculación global M1 ha pasado.

## Frontera de confianza

El anfitrión controla el registro, verifica la procedencia de los resultados M1, la inmutabilidad de las referencias y los datos nuevos que no están en el catálogo, como la entrada efectiva del proveedor y la revisión del camino. Una igualdad de campos no autentica esos datos. El adaptador no llama a la compuerta ni instala un verificador, no emite permisos y no procesa muestras. Si el llamador evalúa la solicitud con la compuerta pública vigente, esta se abstiene por defecto. La acreditación de pasos y la ejecución corresponden a etapas posteriores; las pruebas sintéticas no generan autorización operativa.
