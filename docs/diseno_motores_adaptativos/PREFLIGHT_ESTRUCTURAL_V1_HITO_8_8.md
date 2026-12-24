<!-- coderabbit-ai-generated:v1 -->

# Hito 8.8 — Preparación estructural de rutas V1

`route_preflight.prepare_route(binding, branch, candidate, attempt, host_registry)` devuelve `StructuralRoute` o `PreparationDiagnostic`. El candidato y el intento se indican explícitamente. La función conserva la separación del [adaptador de traducción](../../alice_sdv_sdi/ROUTE_ADAPTER.md): usa `route_adapter.prepare()` y, si este devuelve un plan, consulta exclusivamente `compatibility_gate.evaluate()`.

| Rama | Receta | Estimación que se resta del Mix |
|---|---|---|
| SDV | `rr-b` | RR B |
| SDV | `rr-a-minus-d` | RR A − RR D |
| SDI | `k-e` | Karaoke E |
| SDI | `k-c-plus-d` | Karaoke C + Karaoke D |

La traducción preserva el orden y los signos de las operaciones del motor. Para las rutas derivadas, la resta depende del paso de estimación por ID. El vínculo M1 exige identidad y hash, cobertura completa y geometría compatible en las fuentes utilizadas. La compuerta requiere 44.1 kHz y L/R. El anfitrión aporta los registros y referencias explícitos, incluidos la entrada del proveedor, la revisión del camino, los slots nativos y las referencias inmutables. El cotejo de metadatos no autentica esos registros ni inspecciona archivos.

Una preparación incompleta o una estructura rechazada devuelve un diagnóstico. Una estructura válida conserva la decisión pública original: `ABSTENTION`, criterios por paso no resueltos y evidencia acreditada vacía. La interfaz no recibe evidencia ni un verificador. Los indicadores de ejecución, generación y publicación son falsos. No se llama al coordinador operativo ni al ejecutor de audio.

Pruebas focalizadas: `PYTHONPATH=tests python3 -B -m unittest test_route_preflight test_route_adapter -v`. Solo se usan fixtures de metadatos.
