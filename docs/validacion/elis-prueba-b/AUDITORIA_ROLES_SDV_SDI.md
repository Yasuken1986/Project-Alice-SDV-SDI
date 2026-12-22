<!-- coderabbit-ai-generated:v1 -->

# Auditoría de roles SDV y SDI en Prueba B

## Dictamen

La asignación de `_ROLES` no invierte las salidas. `Engine` identifica el resultado de la operación; `Role` y `required_role` identifican el **stem sustraído del Mix**.

| Motor | Stem que se resta | Resultado previsto |
|---|---|---|
| SDV | Instrumental (`instrumental_estimate`) | Voz: `Mix − instrumental` |
| SDI | Voz completa (`full_vocal_estimate`) | Instrumental: `Mix − voz completa` |

El [diseño funcional](../../diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md) y el [contrato de la compuerta](../../diseno_motores_adaptativos/CONTRATO_COMPUERTA_COMPATIBILIDAD_MUESTRA_A_MUESTRA_V1.md) establecen estas fórmulas. En [engines.py](../../../alice_sdv_sdi/engines.py), `_recipe` exige el rol del sustraendo y `_plan` aplica los signos `+1` al Mix y `−1` a la estimación. Intercambiar los roles de `_ROLES` contradiría el contrato y la validación de la receta directa.

[Prueba B](../../../alice_sdv_sdi/prueba_b.py) prepara y revisa candidatos por rol de entrada. El [dossier](../../../alice_sdv_sdi/prueba_b_dossier.py) registra `destination` como rama de destino y `role` como rol del stem. El [adjudicador](../../../alice_sdv_sdi/prueba_b_adjudication.py) toma B como referencia de la estimación instrumental para SDV y E como referencia de la estimación vocal para SDI. Una referencia técnica, un sufijo de candidato o una selección para revisión no representan audio generado.

## Verificación

- Pasaron 19 pruebas existentes de motores y adjudicación. Se comprobó el rol de las estimaciones, el signo de las fórmulas base y el rechazo de una política que cruza ramas.
- Con los JSON guardados de Elis se verificaron los ocho candidatos: cuatro instrumentales en la rama SDV y cuatro vocales en la rama SDI. Su procedencia sigue en `PARTIAL` y la compatibilidad muestra a muestra sigue en `NOT_VERIFIED`.
- Se regeneró la adjudicación en un directorio temporal y resultó idéntica byte a byte a la [adjudicación publicada](adjudicacion.json). El [dossier publicado](dossier-integrado.json) también coincide con el dossier verificado. Ambos motores conservan `ABSTAIN`, sin candidato elegido ni generación autorizada.

La aclaración es documental. No fue necesario cambiar la asignación ni sustituir los JSON publicados. No se generó WAV ni se volvió a medir audio.
