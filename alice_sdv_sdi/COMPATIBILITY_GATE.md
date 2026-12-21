<!-- coderabbit-ai-generated:v1 -->

# Compuerta independiente de compatibilidad SDV/SDI

`compatibility_gate.py` evalúa los registros de una resta propuesta según el [contrato V1](../docs/diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md). No lee archivos, analiza señales, elige candidatos ni ejecuta restas. El módulo no depende de los motores ni de MATA.

## Uso y frontera de confianza

- Construir una `Operation` inmutable con identidad de ejecución, pasada, receta, configuración efectiva, hashes y referencias verificables. Los `Step` referencian artefactos o pasos anteriores; la última operación debe ser Mix menos estimación. Cada registro de evidencia queda ligado a la operación completa, el paso, el intervalo y los canales. Un cambio de pasada, configuración, artefacto, operandos o signos exige evidencia aplicable a esa nueva operación.
- Llamar a `evaluate(operation)` para evaluar sin acreditación instalada. La aplicación futura podrá instalar un `verifier` **de confianza, en la composición de la aplicación**, que consulte y verifique los registros originales, su autoridad, método y vigencia. La compuerta comprueba su tipo, dominio, identidad, enlace entre pasada y camino y cobertura. No pasarle cargas de usuario ni usar un verificador que se limite a copiar o reclasificar datos declarados. El módulo no verifica firmas, no acredita calibraciones, no revalida el contenido de archivos por sí mismo y no incluye un verificador operativo de MVSEP.
- Cada paso requiere criterios independientes: identidad, semántica, estructura, índices temporales, polaridad, escala, fase del componente, acreditación del camino y verificación de la pasada. Las conclusiones positivas requieren cobertura completa de ambos canales. Un hallazgo negativo comprobado en una parte de la operación puede bloquear ese paso. Una pasada acreditada debe enlazar el registro exacto de acreditación del camino. Ni una observación MATA ni una coincidencia de rejilla reemplazan ningún otro criterio.
- `Decision` conserva los criterios, motivos, acciones de revisión y registros aceptados; lista los descartes de la frontera de evidencia. `INCOMPATIBLE` indica una violación demostrada por el verificador. Sin violación, todos los criterios deben quedar acreditados para `ADMISSIBLE`. Con carencias, una acción concreta y su fuente permiten `REVIEW_REQUIRED`; de lo contrario se devuelve `ABSTENTION`. Una solicitud fuera de alcance o mal formada no se autoriza. Cualquier futura aplicación deberá revalidar identidad, alcance y vigencia antes de usar una decisión.

## Aislamiento de las pruebas

La simulación positiva vive en la suite y usa únicamente las reglas internas de clasificación. No crea un `Decision` operativo ni produce permiso. `evaluate` rechaza tipos de fixture y registros etiquetados `SYNTHETIC`, incluso si estos últimos tienen la estructura de un registro operativo. Los registros simulados con forma operativa se usan únicamente para probar descartes, revisión y rechazo; no acreditan ninguna configuración real. Sin un verificador instalado, el camino operativo se abstiene. La autenticación del emisor y la evidencia de calibración real quedan pendientes de una integración autorizada.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_compatibility_gate.py' -v
```
