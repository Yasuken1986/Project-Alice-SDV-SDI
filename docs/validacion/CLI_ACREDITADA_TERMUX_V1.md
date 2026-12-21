<!-- coderabbit-ai-generated:v1 -->

# CLI acreditada SDV/SDI en Termux

## Estado

La CLI prepara las cuatro operaciones con MATA y usa el `TrustedHost` existente para comprobarlas. Para *Lethean River* falta la provisión auténtica descrita abajo. La confirmación del usuario de que los stems provienen del mismo FLAC es un dato de procedencia declarado; no acredita alineación, polaridad, escala ni fidelidad de fase. No se generan firmas, claves, permisos ni evidencias al ejecutar estos comandos.

## Uso

Desde la raíz del repositorio en Termux, con Python, los requisitos de MATA y los del anfitrión instalados conforme al repositorio, usa una carpeta privada de Termux para el trabajo, el registro y las salidas. El Mix y los stems pueden leerse desde el almacenamiento compartido si Termux tiene acceso de lectura. El destino de publicación debe existir y ser privado del usuario; los temporales se crean en el mismo sistema de archivos que el destino.

```sh
umask 077
mkdir -p "$HOME/alice-termux/salidas"
python -m alice_sdv_sdi.termux_cli --help
python -m alice_sdv_sdi.termux_cli prepare \
  --job "$HOME/alice-termux/trabajo.json" > "$HOME/alice-termux/operaciones.json"
```

Entrega al custodio del registro las operaciones exportadas para revisión, junto con la documentación y las mediciones que permitan acreditar los pasos. No conviertas el JSON exportado en una política aprobada sin revisión. Cuando el custodio entregue una vista vigente del registro en un directorio privado:

```sh
python -m alice_sdv_sdi.termux_cli check --job "$HOME/alice-termux/trabajo.json" \
  --registry "$HOME/alice-host/registro.json"
```

`prepare` calcula M1 local leyendo los siete originales y exporta operaciones sin autorización. `check` vuelve a comprobar los archivos y devuelve un estado por ruta sin producir WAV. Si falta alguna autorización devuelve 2. Los errores de entrada o ejecución devuelven 1 y una interrupción detectada devuelve 130. Usa `run` únicamente con las cuatro rutas acreditadas:

```sh
python -m alice_sdv_sdi.termux_cli run --job "$HOME/alice-termux/trabajo.json" \
  --registry "$HOME/alice-host/registro.json" --output "$HOME/alice-termux/salidas"
```

`run` verifica las cuatro rutas antes de calcular. El flujo existente vuelve a autorizar cada ruta y a revalidarla inmediatamente antes de calcular sobre las instantáneas. Los cuatro destinos son `SDV_rr-b.wav`, `SDV_rr-a-minus-d.wav`, `SDI_k-e.wav`, `SDI_k-c-plus-d.wav`. Cualquier destino existente, incluido un enlace colgante, impide iniciar. El publicador conserva la comprobación atómica sin reemplazo aunque aparezca un archivo después del precontrol. Si una ruta posterior falla, las anteriores ya publicadas se conservan: el lote no es una transacción. Si hay interrupción al publicar, el intento permite consultar si el WAV quedó confirmado.

## Esquema del trabajo

`trabajo.json` tiene exactamente `manifest` y `routes`. `manifest` sigue [el esquema M1 existente](../../alice_sdv_sdi/input_manifest.py) con un único cambio: en cada fuente (`mix` y `stems[].artifact`) especificar los campos `source_id, location, path, m1_reference`. La CLI sustituye `path` por los campos observados `sha256` y `m1`. `path` puede ser absoluto o relativo al directorio del trabajo; `location` es la referencia inmutable acordada con el custodio, no se deduce del nombre ni de la carpeta. `m1_reference` referencia el resultado M1 del archivo. El manifiesto conserva `schema_version: 1`, `song_id`, `run_id`, `passes`, `stems` y `derivations`, con los nombres exactos de campos de la implementación M1. Las pasadas deben tener sus metadatos de origen reales, incluido el hash SHA-256 del JSON canónico de su configuración y el `add_opt2` real en Karaoke. No inferirlos de los nombres de archivos.

`routes` contiene las cuatro claves siguientes, cada una con exactamente `attempt_id` (distinto para cada ruta), `pass_id` y `path_revision` (revisión del camino acordada con el custodio). Los IDs y referencias exportados deben mantenerse para que coincidan con las firmas.

| Ruta | Stems y roles exigidos en el manifiesto | Fórmula |
|---|---|---|
| `rr-b` | B: `instrumental_estimate` | M − B |
| `rr-a-minus-d` | A: `rr_restored_instrumental_plus_lead`; D: `rr_dry_voice` | M − (A − D) |
| `k-e` | E: `full_vocal_estimate` | M − E |
| `k-c-plus-d` | C: `karaoke_backing_voice`; D: `karaoke_lead_voice` | M − (C + D) |

Las rutas compuestas necesitan las correspondientes entradas `derivations` en el manifiesto; A y D deben pertenecer a una misma pasada, al igual que C y D. Los resultados son WAV IEEE Float32, estéreo L/R a 44.100 Hz, sin tratamiento posterior. La lectura y el cálculo usan los bloques del flujo existente.

## Provisión del registro de confianza

El custodio de confianza configura y actualiza `registro.json` independientemente del trabajo. En Termux debe estar en una carpeta privada propiedad del usuario (por ejemplo 0700) y ser un archivo regular sin permisos para grupo u otros (por ejemplo 0600). Esta protección es respecto de otras cuentas, no aísla procesos que ejecutan como ese mismo usuario. Mantén el equipo y el reloj bajo control del anfitrión. No uses archivos provenientes del mismo solicitante sin verificar su origen. Solo el custodio debe reemplazar el registro de forma atómica; debe mantener una vista completa, vigente y sin retrocesos. El lanzador rechaza un registro vencido o cambiado durante una comprobación y consulta de nuevo antes del cálculo. La vigencia y revocación son locales al momento de la última revalidación; no hay servicio remoto automático ni protección durable contra la reinstalación de una vista anterior todavía vigente.

Campos exactos de la raíz:

| Campo | Tipo y significado |
|---|---|
| `schema_version` | Entero 1. |
| `valid_from`, `expires` | Segundos Unix enteros, vigencia del snapshot en `[valid_from, expires)`. |
| `grants` | Lista de objetos `issuer, public_key, authority, domain, property, method_revision`. `public_key`: 32 bytes Ed25519 en hex minúsculo, verificados fuera del proceso de audio. `domain`: `operational`. Una concesión inequívoca para cada combinación exigida por el verificador. |
| `policies` | Lista de objetos `operation, branch, revision, reason, allow_alternative`. `operation`: objeto etiquetado exacto exportado; `branch`: `SDV` o `SDI`; `revision` y `reason`: textos de la aprobación; `allow_alternative`: booleano, verdadero solo cuando el custodio haya autorizado la alternativa. Una política aprobada por operación. |
| `claims` | Lista de objetos `claim, signature`. `claim`: objeto etiquetado `Claim`; `signature`: firma Ed25519 de 64 bytes en hex minúsculo sobre `signing_bytes(claim)`. La clave privada permanece con el emisor. |
| `revoked_signatures` | Lista de firmas revocadas en el mismo formato hex. Si se retira una concesión o registro también debe dejar de estar disponible en la siguiente vista. Una lista vacía requiere que el custodio haya confirmado que no hay revocaciones aplicables. |

Los objetos etiquetados se codifican como `["Tipo", {…campos…}]`, los enums como `["Tipo", "valor"]`, y las tuplas como `["tuple", …]`. Para el formato binario de firma usar [`signing_bytes`](../../alice_sdv_sdi/trusted_host.py), incluida su separación de dominio y codificación canónica. Los nombres de campos en los objetos etiquetados son:

- `Claim`: `issuer valid_from expires evidence`. Los tiempos son segundos Unix con fin exclusivo.
- `VerifiedEvidence`: `id operation step_id property finding authority method_revision record_ref reason interval channels domain limitations review path_evidence_id`. `property`: enum `Property`; `finding`: enum `Finding` (`accredited`, `violation` o `unresolved`); `domain`: enum `EvidenceDomain` con valor `operational`. `review`: null o `ReviewAction` con `action evidence_source`. `limitations`: tupla de textos; preservar las limitaciones reales.
- `Operation`: `song_id run_id attempt_id candidate_id engine estimate_role recipe_revision provider_pass_id configuration mix provider_input steps frame_count sample_rate channels contract_version`. Usar la exportación exacta.
- `Configuration`: `provider family model checkpoint version effective_config_sha256 path_revision native_stem mode`.
- `Artifact`: `id sha256 immutable_ref`. `Step`: `id operands materialized`. `Operand`: `source sign`. La tupla de pasos, el orden y los signos son los de la operación exportada.

Cada paso exige evidencia aplicable a estas nueve propiedades: `identity_and_provenance`, `stem_semantics`, `structure_and_integrity`, `sample_index_correspondence`, `polarity`, `amplitude_scale`, `component_phase_fidelity`, `configuration_path_accreditation` y `pass_and_artifact_verification`. Para acreditar el paso se requiere intervalo `[0, frame_count)` y ambos canales en orden L/R. La acreditación positiva de pasada debe señalar en `path_evidence_id` el ID de la acreditación positiva del camino del mismo paso. Son seis pasos para las cuatro recetas; no reutilizar una acreditación firmada de otro intento. Los registros negativos o no resueltos también pertenecen a la vista completa.

### Qué falta para Lethean River

- Identificar al custodio autorizado que va a mantener políticas y revocaciones, y al emisor o emisores con autoridad comprobable para las nueve propiedades, con sus claves públicas y revisiones de método verificadas.
- Recuperar metadatos de cada pasada: ID, modelo, checkpoint, versión, configuración efectiva, modo Karaoke y evidencia de que los archivos exactos corresponden a esa pasada. Acordar las referencias inmutables y obtener los SHA-256 y la geometría mediante `prepare` sobre el teléfono.
- Obtener la evidencia técnica revisada de índices, polaridad, escala y fidelidad de fase y las referencias trazables que la respaldan. Estos valores no se deducen de los SHA-256, de los sufijos A–E ni de que el FLAC sea el mismo.
- Obtener las acreditaciones firmadas para las operaciones y pasos exactos, sus concesiones, políticas aprobadas por intento, vigencia y estado de revocación. No hay una fuente auténtica provisionada en este repositorio.

## Validación

Se puede comprobar el punto de entrada en Android con `uname -m`, `python -m alice_sdv_sdi.termux_cli --help` y las pruebas focalizadas desde la raíz:

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_termux_cli
```

Las pruebas nuevas usan WAV desechables y ejercen preparación y abstención; no crean claves ni firmas. En el entorno de desarrollo Linux x86_64 no hay un Termux/ARM64 accesible. La ejecución de estas comprobaciones y la publicación sobre el dispositivo siguen pendientes; no equivalen a una prueba con música ni a una acreditación de las pasadas.