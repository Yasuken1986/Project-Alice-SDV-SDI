<!-- coderabbit-ai-generated:v1 -->

# Hito 6 · Aprovisionamiento externo y control del contenido

API del anfitrión POSIX: [operational_provisioning.py](../../alice_sdv_sdi/operational_provisioning.py). El propietario controla la instalación, el reloj, el inventario, las identidades y el canal de distribución. Ninguno se toma de una petición. No hay emisor automático, claves incorporadas ni ejecutor.

## Instalación posterior por el propietario

1. Identificar fuera de banda al verificador operativo y a la autoridad que autenticará al usuario y recogerá su consentimiento explícito. Registrar sus identificadores distintos, los usuarios permitidos y la rama. Usar una configuración independiente por rama si se requiere aislar fallos de aprovisionamiento.
2. En el anfitrión, **fuera de cualquier repositorio**, reservar un directorio absoluto privado, por ejemplo `$HOME/.alice-private/keys` (propietario del proceso, modo 0700, padres confiables y sin enlaces). Mediante un gestor de secretos, generar por propósito y rama 32 bytes aleatorios independientes. Exportar cada secreto en binario crudo, sin salto de línea, como `<sha256-de-los-32-bytes>.key` (hexadecimal minúsculo, 0600 o 0400, sin enlaces). Entregar por canal seguro a cada emisor solo su secreto. Nunca usar claves de prueba, contraseñas, argumentos de consola, archivos del proyecto o registros para distribuir secretos. H4 usa HMAC-SHA256 compartido, no firma asimétrica: el anfitrión también podría firmar. No serializar el registro en memoria.
3. Construir el JSON público UTF-8 fuera del repositorio. Plantilla **no activa**: sustituir los marcadores y tiempos por valores reales (segundos Unix, inicio inclusivo y fin exclusivo). Los IDs de clave y de recibo son únicos y no se reciclan.

```json
{
  "schema": "alice-operational-trust-v1",
  "snapshot_id": "<revision>",
  "valid_until": 0,
  "revoked_receipts": [],
  "operational_evidence_sha256": [],
  "keys": [
    {"id":"<id-e>","issuer":"<verificador>","purpose":"EVIDENCE","branches":["SDV"],"valid_from":0,"valid_until":0,"state":"ACTIVE","key_sha256":"<huella-e>"},
    {"id":"<id-a>","issuer":"<autoridad>","purpose":"APPROVAL","branches":["SDV"],"valid_from":0,"valid_until":0,"state":"ACTIVE","key_sha256":"<huella-a>"}
  ],
  "branches": [
    {"branch":"SDV","evidence_key_id":"<id-e>","approval_key_id":"<id-a>","users":["<usuario>"]}
  ]
}
```

4. El verificador debe comprobar la procedencia operativa y conservar los registros fuente por paso antes de autenticar el recibo según [H4](CONTROL_EJECUCION_HITO_4.md). Tras verificar independientemente el origen, admitir en `operational_evidence_sha256` solo el SHA-256 del cuerpo exacto de ese recibo, nunca de una simulación o un informe histórico. Una lista vacía no admite evidencia. La autoridad de aprobación debe mostrar al usuario la rama y operación exactas y emitir su propio recibo H4 con actor, acción, huellas de plan, grafo y cuerpo de evidencia y plazo explícito. El grafo incluye rama, canción, intento, entradas y pesos. No hay aprobación por recomendación. Un MAC prueba autenticidad bajo la clave compartida, no la veracidad de la medición.
5. Fijar el SHA-256 de los bytes del JSON aprobado en la configuración protegida del anfitrión por un canal independiente. **No** calcular el pin a partir del documento recibido al verificarlo. Mantener únicamente la revisión vigente; impedir la reinstalación de pines antiguos. Para revocar, añadir IDs a `revoked_receipts` o desactivar la clave (`REVOKED` o `RETIRED`); un perfil con clave inactiva falla al cargarse. Para rotar, instalar nuevo material e ID, actualizar el perfil y retirar las entradas antiguas del registro activo antes de destruir el secreto. Conservar el historial público de revisiones. Renovar snapshot, vigencia y pin de forma coordinada, invalidar instancias anteriores y cargar de nuevo antes de cada comprobación. Una copia desconectada no descubre revocaciones posteriores a su instalación; si no hay estado vigente, bloquear.

```python
from alice_sdv_sdi.operational_provisioning import provision

host = provision(public_json, pinned_sha256=trusted_pin, secret_dir=private_path)
report = host.check(plan, graph, manifest, evidence=evidence, approval=approval)
```

El anfitrión suministra el [inventario H5](PREFLIGHT_OPERATIVO_HITO_5.md) y los dos `SignedReceipt` H4. Registrar solo la huella pública del snapshot, IDs y dictamen. Ante excepción o estado distinto de `READY_FOR_HANDOFF`, detenerse. Incluso ese estado solo describe el preflight: ejecución y generación siguen deshabilitadas.

## Contrato futuro del consumidor

`verify_content(plan, graph, manifest, descriptors)` es una comprobación **separada**, nunca invocada por el preflight. Recibe un diccionario exacto de ID de artefacto a descriptor entero ya abierto por el futuro anfitrión. Comprueba H4, inventario H5, identidad de cada descriptor y SHA-256 de todos los bytes por bloques con `pread`, sin cambiar su posición ni cerrarlo. Revisa de nuevo las identidades y el inventario. Devuelve la vinculación H4 o falla; no entrega permisos.

El futuro consumidor deberá garantizar descriptores exclusivos sobre una instantánea inmutable desde la verificación hasta el último uso, comparar la vinculación con la del preflight vigente y renovar la comprobación de confianza y consentimiento antes de consumir esos mismos descriptores. No reabrir por ruta. Si no puede garantizar inmutabilidad, bloquear: un hash previo no impide escrituras posteriores. Este hito no instala ese consumidor.

Pruebas: `python3 -B -m unittest discover -s tests -p 'test_operational_provisioning.py' -v`. Solo claves efímeras, recibos de prueba sin hallazgos acreditados y bytes de texto. No existe acreditación real.
