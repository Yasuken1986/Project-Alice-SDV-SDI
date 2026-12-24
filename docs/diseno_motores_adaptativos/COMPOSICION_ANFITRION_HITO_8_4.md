<!-- coderabbit-ai-generated:v1 -->

# Hito 8.4 — Composición del anfitrión sintético

El proceso anfitrión construye `HostSettings(snapshot_path, pinned_sha256, secret_dir)` desde su configuración de despliegue protegida y llama a `start_synthetic_host(settings)` antes de atender solicitudes. La huella se instala por un canal independiente del snapshot. No debe extraerse del propio fichero ni de una solicitud. El proceso lee el snapshot una vez al arrancar y H6 verifica su huella y los archivos privados de claves con sus reglas originales. Un fichero de snapshot ilegible impide el arranque. Un snapshot, huella o clave rechazados dejan el manejador bloqueado. Para recargar configuración se inicia un nuevo anfitrión.

La capa de servicio recibe únicamente el manejador de operaciones devuelto al arrancar. Su firma no admite ajustes de confianza, rutas de claves, huellas ni inventarios. Los datos de operación no se usan como configuración. El despliegue es responsable de proteger los ajustes de arranque y de no exponer esa función a peticiones.

El anfitrión conserva perfiles separados para SDV y SDI y no instala inventario. Aunque las verificaciones del anfitrión reconozcan una aprobación explícita, el resultado permanece `BLOCKED` con `execution_authorized=false` y `generation_authorized=false`. Este módulo no implementa un ejecutor.

## Pruebas

En la rama DSP: `python -B -m unittest discover -s tests -p test_synthetic_host.py -v`. Para ejecutar los cinco casos, usar la composición de checkouts descrita en [Frontera de confianza](FRONTERA_CONFIANZA_SINTETICA.md#pruebas) con `module="test_synthetic_host"`. El checkout original de H5/H6 sigue fijado en `7571e29ba5d827aefa52898ce0cdbc23ae520297`.

Los casos cubren arranque válido y lectura única, snapshot o huella incorrectos, claves ausentes o inválidas, intentos de sustituir la configuración desde la solicitud, separación entre perfiles y bloqueo sin inventario. Las pruebas usan los validadores originales de aprovisionamiento con claves efímeras. Una guarda de prueba falla ante cualquier llamada a S06, y otra ante cualquier comprobación de inventario. No se usa audio.
