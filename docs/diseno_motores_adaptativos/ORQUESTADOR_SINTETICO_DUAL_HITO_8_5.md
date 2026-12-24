<!-- coderabbit-ai-generated:v1 -->

# Hito 8.5 — Orquestador sintético dual

`evaluate_dual(sdv=..., sdi=...)` aporta un punto de entrada para evaluar cero, una o dos ramas y conservar sus dos resultados en un solo objeto. La rama que no se solicita queda en `None`; no se ejecuta ni se etiqueta como abstención. Para evaluar una sola rama directamente se puede seguir usando `evaluate_trial` del Hito 8.2.

Cada `BranchInput` contiene su informe H2 (que incluye los planes), la huella del plan explícitamente elegido, el grafo V2 en formato JSON, el Mix y los stems sintéticos en memoria y la evidencia del fixture. Las ranuras `sdv` y `sdi` fijan la rama de cada evaluación. No se derivan valores de la otra rama ni se copia la lógica de validación, cálculo o selección. H8.2 aplica los contratos de base, rol, identidad y coeficientes de H8.1. Si no se indica `plan_sha256`, se respetan las alternativas o la abstención del adaptador; una recomendación H2 no activa un cálculo.

El resultado contiene los objetos `Trial` independientes, con `CALCULABLE`, `PRESENT_ALTERNATIVES`, `ABSTAIN` o `BLOCKED`. `CALCULABLE` solo indica aritmética sintética en memoria. Los dos permisos permanecen deshabilitados. Este orquestador no llama al puente de confianza ni al anfitrión del Hito 8.4: no evalúa la autorización operativa, no añade inventario ni proporciona un despliegue operativo.

Pruebas focalizadas: `python -B -m unittest discover -s tests -p test_synthetic_dual.py -v`. Usan los fixtures de H8.2 con arrays en memoria; los hitos anteriores no requieren cambios.
