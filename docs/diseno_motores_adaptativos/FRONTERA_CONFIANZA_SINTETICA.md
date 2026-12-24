<!-- coderabbit-ai-generated:v1 -->

# Frontera de confianza del flujo sintético

El puente usa los contratos originales H5/H6 del commit `7571e29ba5d827aefa52898ce0cdbc23ae520297`. No están en la rama del DSP. Se entrega un módulo de composición, sin copiar esos contratos ni modificar los módulos de los hitos anteriores.

El anfitrión crea `SyntheticTrustBoundary` con un snapshot, una huella fijada por separado y un directorio privado de claves. La clase llama a `operational_provisioning.provision()` con un inventario vacío que el solicitante no puede cambiar. Si los módulos originales no están disponibles, devuelve `ORIGINAL_CONTRACTS_UNAVAILABLE` y no sustituye sus comprobaciones.

El adaptador 8.2 recibe la representación JSON del grafo V2 original y controla la rama, el rol, la procedencia y la evidencia del fixture antes de invocar el DSP. En un canal separado, H6 recibe solamente recibos de tipo `SignedReceipt` y verifica su admisión. H5/H4 comprueban la vigencia, la revocación, el ámbito y la aprobación vinculada al plan, al grafo y a la evidencia autenticada. No se traduce evidencia sintética en recibos. Una aprobación que pasa las verificaciones originales se muestra en el informe nativo, pero sin inventario no hay `READY_FOR_HANDOFF`. Ambas banderas de autorización siguen en falso.

## Pruebas

En el checkout del DSP, ejecutar `python -B -m unittest discover -s tests -p test_synthetic_trust_boundary.py -v`. Solo se ejecuta el caso de contratos ausentes.

Para la integración, montar dos checkouts confiables, con `H6` apuntando al checkout original fijado y `DSP` a este checkout. Desde un directorio neutro:

```sh
ALICE_SYNTHETIC_CHECKOUT="$DSP" PYTHONPATH="$H6:$H6/tests:$DSP/tests" python -B -c '
import os, unittest, alice_sdv_sdi
alice_sdv_sdi.__path__.append(os.environ["ALICE_SYNTHETIC_CHECKOUT"] + "/alice_sdv_sdi")
unittest.main(module="test_synthetic_trust_boundary", verbosity=2)
'
```

La ruta del paquete original tiene precedencia; esto evita sustituir sus módulos compartidos por los de la rama DSP. Solo el lanzador de pruebas compone las rutas; no se aceptan rutas de código ni inventarios desde solicitudes. Se usan arrays, claves efímeras y recibos de prueba en un entorno aislado. Aunque el contrato original reconozca una aprobación exacta en ese entorno, el resultado no acredita audio real ni otorga permisos. No se llama a la comprobación de contenido ni a ningún ejecutor. Para un despliegue con los contratos originales falta una composición confiable del anfitrión; no se añade a la rama del DSP en este cambio.
