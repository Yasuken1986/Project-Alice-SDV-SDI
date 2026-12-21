<!-- coderabbit-ai-generated:v1 -->

# Etapa 5A · Acreditación del host

Instalar en el entorno del anfitrión con `python -m pip install -r alice_sdv_sdi/requirements-host.txt`. Solo este componente requiere `cryptography`. El proceso confiable construye una instancia de `TrustedHost(registry)`. La solicitud entrega exclusivamente una ruta preparada; nunca deserializar objetos Python arbitrarios ni exponer el registro, el servicio o el coordinador al cliente.

1. `host.authorize(route)` obtiene la política vigente del registro por operación. Debe ser el plan aprobado en el almacén independiente del host, nunca un eco de la solicitud. El coordinador conserva sus validaciones de revisión, alternativa, rama y alcance.
2. El puerto interno del coordinador solicita el lote completo. Se verifica el Mix como entrada efectiva, las referencias inmutables y SHA-256 de los bytes exactos del registro para cada hoja y materialización. En las pruebas son etiquetas binarias pequeñas, sin formatos de audio.
3. Por cada `SignedClaim`, el servicio exige una única concesión de clave pública Ed25519 de 32 bytes para la combinación exacta emisor, autoridad, dominio, propiedad y método versionado (`method_revision`, identificador indivisible). La firma cubre emisor, vigencia y todos los campos del registro, incluida la operación completa con receta, intento, pasada, configuración, pasos, signos y artefactos. No se acepta una clave propuesta en el mensaje ni se promueve el dominio sintético. El registro debe conservar el original firmado y su identificador para auditoría; la decisión de la compuerta retiene los registros verificados, no las firmas.
4. `active(record)` debe confirmar explícitamente la vigencia y ausencia de revocación del registro firmado exacto y su emisor. El reloj UTC del host debe situarse en [valid_from, expires), segundos Unix enteros. Un fallo invalida el lote; la compuerta conserva las reglas de contradicción, cobertura, PATH/PASSAGE y abstención.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0d575024cc9ac56c9ab59d9bbee5265a50d01697cb574e326c7cc39e8ca8e75d -->

5. Inmediatamente antes de cualquier uso autorizado, pedir `host.revalidate(authorization, route)` en la misma instancia y exigir una nueva autorización. Nunca utilizar el recibo anterior si falla. Se repiten las consultas y verificaciones. El [enlace acreditado de archivos](ROUTE_INTEGRATION.md#ruta-de-archivos-acreditada) reutiliza esta revalidación. `execute()` sigue cerrado.

<!-- /coderabbit-ai-generated:v1 -->

## Formato firmado V1

`signing_bytes(Claim(...))` define los bytes exactos: prefijo ASCII Alice.SDV-SDI.evidence.v1 seguido de NUL y JSON UTF-8 compacto, claves ordenadas, sin normalización Unicode. Cada dataclass se representa como [nombre, campos], cada enum como [nombre, valor], cada tupla como [“tuple”, ...]; solo se admiten además enteros, cadenas y null. Cambiar el esquema requiere versionar el formato. La clave privada permanece en el emisor.

## Límites

El host verifica firmas contra claves fijadas externamente. No se incluyen emisores reales, claves permanentes ni una implementación desplegada del registro. La procedencia de las claves, el alta de autoridades y métodos, la completitud del lote (incluidas violaciones), el reloj, la actualización y revocación sin retrocesos y el acceso inmutable a los bytes son responsabilidades de la infraestructura confiable. El registro debe servir una vista coherente y fallar si su frescura es incierta. No hay atomicidad con un futuro ejecutor ni aislamiento ante código que controla el proceso. El puerto actual recibe bytes en memoria; no es un lector de archivos.

Las pruebas usan claves efímeras y registros de forma operativa firmados solo en un contexto aislado. Demuestran verificación y vinculación dentro de ese contexto. No prueban identidad institucional, calibración, veracidad acústica, compatibilidad musical ni autorización para procesar canciones.
