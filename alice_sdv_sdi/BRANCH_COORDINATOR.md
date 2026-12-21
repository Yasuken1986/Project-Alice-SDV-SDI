<!-- coderabbit-ai-generated:v1 -->

# Coordinación de acreditación operativa SDV/SDI V1

[Etapa 2 del plan](../docs/diseno_motores_adaptativos/PLAN_MOTOR_OPERATIVO_SDV_SDI_V1.md). El coordinador evalúa una sola ruta preparada y revisada por invocación. No selecciona candidatos ni combina resultados de distintas pasadas.

## Interfaz

La composición confiable del anfitrión crea `BranchCoordinator(service=servicio)`. El puerto `HostAccreditationService.current_evidence(operation)` devuelve los registros `VerifiedEvidence` auténticos, vigentes y no revocados para esa operación. La solicitud de autorización no admite un servicio, un callback ni un lote de evidencia como argumento.

```python
from alice_sdv_sdi.branch_coordinator import BranchCoordinator, BranchPolicy

coordinator = BranchCoordinator(service=host_service)
# reviewed_route y los datos de política provienen del registro aprobado del anfitrión.
policy = BranchPolicy(branch, reviewed_route, revision, reason, allow_alternative=False)
outcome = coordinator.authorize(prepared_route, policy)
```

- `BranchPolicy` vincula la revisión y el motivo de selección al plan revisado completo, incluida la operación y su intento. El coordinador compara tipos y valores, rama, candidato, receta, pasada y configuración. Una alternativa requiere `allow_alternative=True` y pasa por la misma evaluación que una ruta base. El anfitrión debe entregar la política desde su registro confiable; un valor declarado en la solicitud no sustituye la revisión.
- Tras validar la política, el coordinador usa la integración interna de la [compuerta vigente](COMPATIBILITY_GATE.md). `BranchOutcome.decision` conserva el resultado íntegro, incluidos criterios por paso, acciones de revisión, conflictos y descartes. Sin una política válida se devuelve `ABSTENTION` con motivo, sin consultar el servicio. Sin servicio, con un fallo del servicio o sin evidencia suficiente, no se emite autorización. Si hay una acción de revisión acreditada, se conserva `REVIEW_REQUIRED`. Una incompatibilidad confirmada se conserva como `INCOMPATIBLE`.
- Solo `ADMISSIBLE` genera `BranchOutcome.authorization`. El recibo interno vincula la decisión exacta, el plan, el intento, la revisión de política y la instancia que lo emitió. `revalidate(authorization, prepared_route, branch_policy)` rechaza cambios de ámbito y pide nuevamente evidencia vigente para el mismo caso. El futuro consumidor debe usar un resultado fresco de esa llamada, con la política vigente del anfitrión. El recibo no es un permiso transferible ni una credencial serializable.
- Cada llamada se refiere solo a SDV o SDI; sus políticas, intentos y resultados no comparten decisiones. La acreditación de una estimación interna nunca sustituye la de la resta final: la compuerta sigue aplicando sus criterios y cobertura para cada paso del grafo completo.

## Frontera de confianza

El coordinador no autentica evidencias. El anfitrión debe comprobar emisores, autoridad para cada propiedad, método y versión, cobertura, vigencia, revocación y vínculo con las referencias inmutables. Si no puede confirmar la procedencia o vigencia, el servicio debe retener esos registros; un fallo completo debe informarse como excepción. Este repositorio no aporta una implementación operativa de ese servicio ni un mecanismo de autenticación. Los objetos Python y la identidad local de la instancia no son un límite de seguridad frente a código con acceso al proceso.

El dominio sintético no se convierte ni se promociona. Las pruebas simulan al anfitrión en memoria, incluidos registros con forma operativa para probar los cuatro estados y la revalidación bajo una instancia de prueba. Esos recibos no pertenecen a una instancia operativa y las pruebas no demuestran autenticidad. Sin servicio instalado, la vía predeterminada se abstiene. No hay lector de audio, cálculo, escritor ni publicación de muestras.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_branch_coordinator.py' -v
```
