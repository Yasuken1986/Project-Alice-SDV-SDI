<!-- coderabbit-ai-generated:v1 -->

# Hito 8.6 — Integración dual con el anfitrión

El proceso confiable llama a `start_dual_synthetic_host(settings)` con los mismos `HostSettings` del Hito 8.4. La función devuelve un manejador que solo recibe `sdv` y/o `sdi`, cada uno como `TrustedBranchInput`. No admite configuración de confianza ni inventario desde la solicitud. El contenedor separa el informe H2, la huella del plan, el grafo V2 tipado, los arrays sintéticos, la evidencia de fixtures y los recibos de evidencia y aprobación H6.

Una rama sin huella seleccionada recibe un diagnóstico de revisión mediante `evaluate_dual()`. No se presentan sus recibos al anfitrión sin un plan seleccionado. Para una operación explícita se usa el manejador instalado por `start_synthetic_host()`, que delega en `SyntheticTrustBoundary.check()`. Esa ruta ya incorpora el adaptador sintético y la validación original H5/H6. Así no se repite el cálculo ni se convierte un diagnóstico de revisión en una decisión de confianza.

El resultado dual registra cada rama por separado. `None` indica una rama omitida. El resultado de confianza es `BLOCKED` y puede incluir un diagnóstico `PRESENT_ALTERNATIVES`, `ABSTAIN` o `CALCULABLE` por separado. No se instala inventario y ambos permisos se mantienen en falso. Si faltan los contratos originales, una operación explícita se bloquea. El manejador no añade ejecutor ni despliegue operativo.

## Validación focalizada

En el checkout DSP: `python -B -m unittest discover -s tests -p test_synthetic_dual_host.py -v`. Para los cinco casos, seguir la [composición de checkouts del anfitrión](FRONTERA_CONFIANZA_SINTETICA.md#pruebas) con `module="test_synthetic_dual_host"` y H5/H6 fijados en `7571e29ba5d827aefa52898ce0cdbc23ae520297`.

Se probaron las ranuras juntas y por separado, el rechazo aislado de planes/grafos cruzados, recibos de otra operación sin admisión, evidencia de fixtures presentada como recibo, configuración no sustituible, inventario ausente y contratos ausentes. La prueba de recibos cruzados se detiene en la admisión H6; no vuelve a probar por sí sola las comprobaciones posteriores de firma y alcance de H5/S06. Las guardas rechazan cualquier llamada a S06 y cualquier consulta de inventario en esta campaña. Se usaron únicamente arrays y claves efímeras; falta la composición real de despliegue con los contratos originales y este hito no autoriza ninguna ejecución.
