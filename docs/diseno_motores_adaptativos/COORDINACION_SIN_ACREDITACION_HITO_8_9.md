<!-- coderabbit-ai-generated:v1 -->

# Hito 8.9 — Coordinación V1 sin acreditación

`route_coordination.coordinate_route(preflight, policy)` conecta [el preflight estructural](PREFLIGHT_ESTRUCTURAL_V1_HITO_8_8.md) con [el coordinador existente](../../alice_sdv_sdi/BRANCH_COORDINATOR.md). El resultado del preflight retiene el `PreparedRoute` original, incluido el plan, sin reconstruirlo a partir de la política. La integración coteja exactamente las operaciones del preflight, el plan preparado y el dictamen estructural. Un diagnóstico de preparación se devuelve sin cambios. Un resultado previo que no conserve el plan debe prepararse de nuevo.

Para cada rama, el llamador elige el candidato y suministra por separado una `BranchPolicy` del registro revisado del anfitrión, vinculada al plan completo y al intento. El coordinador valida ese vínculo, comprueba rama y configuración, y exige `allow_alternative=True` para RR A−D y Karaoke C+D. Una política válida habilita la evaluación del caso, pero no autoriza su ejecución. Las ramas no comparten políticas ni dictámenes.

La integración usa `BranchCoordinator()` sin servicio. El dictamen estructural no se utiliza como evidencia: el coordinador calcula y devuelve su propio `BranchOutcome`, con sus criterios o su diagnóstico original. En este modo la decisión es `ABSTENTION` y `authorization` es `None`. La validación de vigencia y acreditación del anfitrión queda fuera de esta etapa. El flujo sintético de H8.7 sigue separado; no se llama a un lector, un ejecutor o un publicador de resultados.

Pruebas: `PYTHONPATH=tests python3 -B -m unittest test_route_coordination test_route_preflight -v`. Los fixtures son declaraciones en memoria; no se crea evidencia con forma operativa ni se instala un servicio simulado.
