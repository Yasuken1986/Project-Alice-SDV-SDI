<!-- coderabbit-ai-generated:v1 -->

# Compuerta independiente de compatibilidad SDV/SDI

`compatibility_gate.py` evalúa los registros de una resta propuesta según el [contrato V1](../docs/diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md). No lee archivos, analiza señales, elige candidatos ni ejecuta restas. El módulo no depende de los motores ni de MATA.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9e087f7b787a662d500b9ead20009840353f7f2320704d0c762124d3f90ec1d6 -->

## Uso y frontera de confianza

- Construir una `Operation` inmutable con identidad de ejecución, pasada, receta, configuración efectiva, hashes y referencias verificables. Los `Step` referencian artefactos o pasos anteriores; la última operación debe ser Mix menos estimación. Cada registro de evidencia queda ligado a la operación completa, el paso, el intervalo y los canales. Un cambio de pasada, configuración, artefacto, operandos o signos exige evidencia aplicable a esa nueva operación.
- La API pública `evaluate(operation)` no acepta registros ni callbacks de la solicitud y se abstiene mientras no haya una integración operativa. Solo la composición confiable de una aplicación futura podrá seleccionar e instalar un verificador y llamar a la entrada interna `_evaluate_with_verifier`. No se debe exponer esa entrada ni permitir que datos de usuarios elijan el verificador, redefinan su fuente de evidencia o reclasifiquen fixtures como operativos.
- Cada paso requiere criterios independientes: identidad, semántica, estructura, índices temporales, polaridad, escala, fase del componente, acreditación del camino y verificación de la pasada. Las conclusiones positivas requieren cobertura completa de ambos canales. Un hallazgo negativo comprobado en una parte de la operación puede bloquear ese paso. Una pasada acreditada debe enlazar el registro exacto de acreditación del camino. Ni una observación MATA ni una coincidencia de rejilla reemplazan ningún otro criterio.
- `Decision` conserva los criterios, motivos, acciones de revisión y registros aceptados; lista los descartes de la frontera de evidencia. `INCOMPATIBLE` indica una violación demostrada por el verificador. Sin violación, todos los criterios deben quedar acreditados para `ADMISSIBLE`. Con carencias, una acción concreta y su fuente permiten `REVIEW_REQUIRED`; de lo contrario se devuelve `ABSTENTION`. Una solicitud fuera de alcance o mal formada no se autoriza. Cualquier futura aplicación deberá revalidar identidad, alcance y vigencia antes de usar una decisión.

## Conflictos y errores de evidencia

- Si varios registros válidos para la operación reclaman el mismo ID, `Decision.conflicts` conserva todos ellos con sus motivos y referencias. Ninguno cuenta como prueba positiva o negativa. El conflicto impide admitir la operación aunque haya otra acreditación positiva. Si hay una acción concreta de conciliación con su fuente, corresponde revisión; si no, abstención. Una violación acreditada por un registro independiente conserva la prioridad contractual. La conciliación requiere una nueva evaluación con evidencia válida.
- Los registros malformados se descartan de forma individual y se registra el motivo en `ignored_evidence`. Los identificadores deben ser cadenas `str` del tipo base y no vacías: una subclase de `str` no entra en el agrupamiento ni se interpreta como conflicto o hallazgo. Un fallo individual durante el agrupamiento también queda aislado. Los registros válidos conservan sus efectos. Si el verificador no puede entregar el lote completo, se registra un fallo del verificador y la operación se abstiene.
- Los conflictos se ordenan por ID y sus registros por sus campos de evidencia, incluidas cobertura, limitaciones, enlace PATH y acción de revisión con su fuente. Las acciones de cada criterio se deduplican y ordenan por el par (acción, fuente). Este orden canónico sirve para comparar resultados; no establece prioridad entre registros ni entre acciones.

## Aislamiento y autenticación pendiente

Ni `VerifiedEvidence`, ni `dataclass(frozen=True)`, ni la cadena `authority`, ni el dominio declarado, ni un callback autentican un registro. La entrada interna tampoco es una barrera de seguridad frente a código Python con control del proceso. El módulo no identifica emisores, valida autoridades ni acredita calibraciones por sí mismo. Por eso no instala ni expone un verificador en la API pública y mantiene la abstención por defecto.

Una futura integración debe autenticar la fuente original y comprobar la autoridad del emisor para cada propiedad, el método y su versión, el alcance acreditado, la vigencia y revocación del registro y su vínculo con las versiones inmutables de los artefactos exactos y la operación. Debe revalidar esas condiciones en el punto de uso. Construir otro objeto o cambiar la etiqueta a `OPERATIONAL` no es una acreditación y no debe ser una fuente aceptada por el verificador anfitrión. No se incluye aquí un autenticador, una autoridad ni un verificador operativo.

La simulación positiva vive en la suite. Los registros con forma operativa de las pruebas ejercitan únicamente el adaptador interno en memoria. Este descarta tipos de fixture y todo registro marcado `SYNTHETIC`; ningún resultado de la suite otorga un permiso para audio real.

<!-- /coderabbit-ai-generated:v1 -->

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_compatibility_gate.py' -v
```
