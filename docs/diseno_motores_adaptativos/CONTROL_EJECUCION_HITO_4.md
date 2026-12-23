<!-- coderabbit-ai-generated:v1 -->

# Hito 4 · Vinculación, verificación y aprobación

`alice_sdv_sdi.controlled_execution` conecta el [plan del Hito 2](EVALUACION_ASISTIDA_HITO_2.md) y el [grafo S06 V2](GRAFO_CONSENSO_S06_HITO_3.md) sin abrir archivos de audio. No añade un comando de ejecución.

1. **Vincular:** `bind(plan, graph)` comprueba la huella y el esquema del plan y reconstruye el grafo canónico. Exige Mix, rama, rol, alcance, receta, ID, hash, modelo, pasada, configuración, slots y orden coincidentes. Una base sola requiere su propio plan y grafo. Para una alternativa de un auxiliar, `parameters` debe declarar exactamente los enteros `base_numerator`, `auxiliary_numerator` y `denominator`. Una proporción en texto, una estimación de pesos o un plan histórico sin procedencia exacta no se traducen automáticamente. El adaptador conserva el alcance representable por Hito 2 (base directa y, como máximo, un auxiliar); las recetas derivadas y consensos de varios auxiliares siguen siendo representables por V2 pero no por este adaptador.
2. **Verificar:** el anfitrión instala `HostTrust` fuera de banda, con identidades de emisores y claves independientes para evidencia y aprobación, usuarios habilitados y un estado vigente de revocación. Sin esa configuración el sistema se abstiene. El anfitrión entrega cada recibo como `SignedReceipt(body, mac)`: bytes JSON UTF-8 y HMAC-SHA256 binario sobre esos bytes exactos. No se permite elegir verificadores, callbacks, claves ni emisores confiables desde una solicitud. El emisor de evidencia es responsable de comprobar el origen operativo antes de firmar; el componente no firma recibos ni ofrece un emisor que acepte declaraciones del cliente. Cambiar la etiqueta de un recibo sintético invalida su autenticación; incluso firmado, un recibo con dominio sintético se rechaza.
3. **Aprobar:** la autoridad de aprobación autentica externamente al usuario y registra su acción explícita. El controlador valida emisor, actor, acción, revocación, fechas y alcance exacto. Requiere la huella del paquete de evidencia aceptado y una decisión S06 `ADMISSIBLE`. Una recomendación del selector no satisface este contrato. Un recibo aprobado para otra rama, canción, configuración o grafo no se transfiere.
4. **Bloquear la ejecución:** `Controller.check()` devuelve por separado vinculación, verificación y estado de aprobación. Incluso si la aprobación coincide, `generation_authorized` y `execution_authorized` permanecen en falso. `Controller.execute()` vuelve a comprobar los recibos y siempre rechaza la ejecución. El estado `APPROVED_FOR_EXACT_SCOPE` reconoce un consentimiento comprobado, no una orden de generar.

## Recibos del anfitrión

La cabecera común contiene `schema`, `issuer`, `id`, `issued_at`, `expires_at`, `plan_sha256` y `graph_sha256`. Los tiempos son segundos Unix enteros y la validez es `[issued_at, expires_at)`. El anfitrión debe actualizar los IDs revocados y la caducidad de ese estado; si caduca, no se acepta ningún recibo. Las claves HMAC son secretas para el anfitrión y su emisor respectivo; un poseedor de una clave podría emitir en su nombre.

- **Evidencia:** `alice-operational-evidence-v1` añade `domain: "operational"` y `records`. Cada registro contiene `id`, `step_id`, `property`, `finding`, `method_revision`, `record_ref`, `reason`, `interval`, `channels`, `limitations`, `review` (nulo o acción y fuente) y `path_evidence_id` (nulo cuando no aplica). S06 valida cada nodo y sus dependencias; la autenticación de un recibo no acredita propiedades ausentes.
- **Aprobación:** `alice-user-operation-approval-v1` añade `actor`, `action: "AUTHORIZE_EXACT_OPERATION"` y `evidence_sha256` de los bytes autenticados del recibo de evidencia. Ni una clave de evidencia ni un recibo de otro propósito sustituyen a la autoridad de aprobación.

## Estado antes de una prueba con audio real

Hay que provisionar emisores reales, autenticar al usuario, aportar procedencia y evidencia operativa válida para una operación exacta, y conectar un ejecutor controlado que vuelva a comprobar revocación, vigencia y los archivos inmutables inmediatamente antes de usarlos. El repositorio no proporciona ese ejecutor, el servicio de autenticación ni las claves. Las pruebas del límite de ejecución simulan el estado positivo de S06 sin elevar evidencias sintéticas a operativas. No se autorizó ni se ejecutó audio.

Prueba focalizada: `python3 -B -m unittest discover -s tests -p 'test_controlled_execution.py' -v`.
