<!-- coderabbit-ai-generated:v1 -->

# Publicación sintética SDV/SDI V1

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:de2b8d76bcb6af8a5e8542bbe32161ca34946cd261bd39bb29e0cd779c64ce88 -->

## WAV sintético en disco

La [integración privada](ROUTE_INTEGRATION.md) exige que el anfitrión controle el directorio de destino y excluya cambios externos al temporal. Crea el staging privado dentro de ese directorio. Tras sincronizar y cerrar el WAV, `_publish_file` comprueba recibo sintético completo, formato, geometría, SHA-256 por bloques e identidad del archivo. Construye los metadatos **antes** del punto atómico: si fallan, no se publica.

[`_atomic_publish.commit`](_atomic_publish.py) usa `os.link` si está disponible. Solo en Android sin esa función intenta `renameat2(RENAME_NOREPLACE)`, previo sondeo en el mismo montaje. Un error de cualquiera de las dos operaciones se propaga sin cambiar de mecanismo. El enlace deja dos nombres hasta la limpieza; el movimiento consume el nombre temporal.

Conservar el error original y sus notas. Si la publicación pudo completarse, cotejar el destino con el hash y la geometría esperados antes de cerrar el intento; nunca borrarlo ni sobrescribirlo al reintentar. Un error de limpieza puede dejar temporales propios. No se sincroniza el directorio ni se garantiza recuperación tras pérdida de energía. Véase el [informe de implementación](../docs/validacion/IMPLEMENTACION_PUBLICADOR_ANDROID_TERMUX_V1.md).

## Almacén sintético en memoria

`publish(output, target, store)` realiza una publicación simulada dentro de `SyntheticStore`, exclusivamente en memoria. Una publicación `PUBLISHED_SYNTHETIC` no es un WAV, un resultado musical ni una autorización operativa. `numeric_executor.execute()` continúa devolviendo `ABSTENTION`.

<!-- /coderabbit-ai-generated:v1 -->

## Entradas y límite de confianza

`SyntheticOutput` contiene el `ExecutionReceipt` existente, `PreparedRoute`, referencias declaradas al recibo, origen y evidencia, bloques `(frame_inicial, bytes)` de float32 little-endian L/R, y un SHA-256 esperado. `BranchTarget` identifica la rama y el destino sintético. La composición de prueba enlaza esas entradas; la función comprueba el estado `SYNTHETIC_COMPLETE`, el dominio, la rama, la geometría y los frames del recibo, pero no autentica sus declaraciones.

**Limitación:** `ExecutionReceipt` de la Etapa 3 no incluye identidad de canción, intento, ruta, fuente, hash ni referencia a los bytes. El publicador conserva el recibo y la ruta aportados, pero no puede demostrar que el recibo se generó para esa ruta o esos bytes. El hash esperado también lo proporciona el anfitrión de prueba. Antes de un uso operativo se necesita un contrato autenticado que vincule esos valores al origen, además de un anfitrión que valide vigencia y procedencia. Las dataclasses, etiquetas y límites privados de Python no autentican datos ni aíslan código que controla el proceso.

## Ciclo

1. Reservar el destino por rama e intento, rechazando destinos ocupados o reservados.
2. Copiar bloques sintéticos a un temporal propio y verificar continuidad, cobertura, geometría estéreo, finitud y hash contra el declarado.
3. Cerrar el temporal como bytes inmutables y comprobar de nuevo longitud y hash.
4. Preparar el registro y confirmar registro y bytes juntos en una sección crítica. `get()` solo devuelve un objeto completo y verificado. Se rechaza cualquier sobrescritura.

El registro conserva canción, ejecución, intento, rama, candidato, receta, referencias de recibo, fuente y evidencia, hash calculado y estados sintéticos. Las referencias describen asociaciones suministradas, sin certificar el origen. Los errores devuelven `PublicationFailure`, con causa, estado y detalle de limpieza; también se registran en el almacén. Si una interrupción abandona el ciclo, se intenta liberar solo la reserva y publicación de su token y se vuelve a propagar la interrupción. Si la limpieza falla, se encadena el error y la reserva puede permanecer ocupada. No se toca un destino o reserva ajena.

`SyntheticStore` usa un bloqueo para exclusión en un mismo proceso. Es una simulación volátil: no ofrece durabilidad, recuperación ante caída, exclusión entre procesos ni garantías frente a mutaciones arbitrarias del proceso. Los controles de fallo sirven solo a las pruebas. La publicación real requiere una transacción duradera que una registro y artefacto, publicación sin reemplazo, verificación tras cierre y recuperación de interrupciones; nada de ello queda acreditado por esta prueba.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_publication.py' -v
```
