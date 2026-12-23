<!-- coderabbit-ai-generated:v1 -->

# Evaluación asistida SDV–SDI · Hito 2

[Arquitectura aprobada](ARQUITECTURA_MOTOR_SELECTIVO_ASISTIDO_SDV_SDI_V1.md) · [Inventario del Hito 1](PLANIFICADOR_ASISTIDO_HITO_1.md)

```sh
python3 -B -m alice_sdv_sdi.assisted_evaluation \
  --dossier dossier-integrado.json --review revision-tecnica.json \
  --declarations declaraciones.json --s02 s02-guardado.json \
  --contrasts contrastes-revisados.json > evaluacion-asistida.json
```

Solo es obligatorio el dossier. Los demás argumentos aceptan informes guardados. Se importa el inventario del Hito 1 y se conserva su procedencia, exclusiones y referencias. MATA PRE del Mix y POST de los artefactos se consultan por hash y puntero; sus métodos y estados se muestran como descriptores, sin reinterpretar RMS, espectro o estéreo como calidad. La cobertura corresponde a lo registrado por M1: canción completa, 44.100 Hz y dos canales según el contrato L/R. No se vuelve a comprobar audio.

El adaptador acepta un informe `S02-level1-report-v2` que coincida con el Mix y con las huellas del dossier y de la revisión si se proporcionó. Conserva reglas y decisión como contexto. Las preferencias de ese informe se refieren a stems; no acreditan un contraste de base sola frente a base más auxiliar. Para transferir un hallazgo, registrar un contraste revisado que identifique las dos configuraciones concretas y su referencia. El evaluador no vuelve a ejecutar S02 ni activa rutas regionales.

## Contrastes guardados

El documento `alice-assisted-contrasts-v1` contiene `song_id`, `mix_sha256` y `branches`. Cada rama (`SDV` o `SDI`) indexa un contraste por `source_id` del auxiliar, tal como aparece en el inventario. Cada contraste declara:

- `review_ref`: referencia de la revisión humana. `mix_sha256`, `base_sha256`, `auxiliary_sha256`: identidad exacta del contraste. `scope`: `start_frame: 0`, `end_frame` con el total del Mix y `channels: ["L","R"]`. Las referencias pueden identificar pasajes revisados dentro de esa cobertura; no habilitan cambios de ruta por región.
- `configuration`: `method: "ANCHORED_LINEAR_EXPERIMENT_V1"` identifica una propuesta de investigación; `parameters` conserva los parámetros declarados y `fixed_conditions` (objeto no vacío) identifica el protocolo común a la base sola y la alternativa. Los parámetros se sellan en el plan, no se calculan ni se validan como coeficientes ejecutables en este hito.
- `criteria`: objetos con `state`, `for`, `against` y `gaps`. En SDV: `instrumental_leakage`, `vocal_identity` (incluye naturalidad, timbre, respiraciones, articulación y expresión) y `vocal_tails_and_space`. En SDI: `vocal_contamination`, `instrumental_body_and_attacks` (incluye timbre y transitorios) e `instrumental_tails_and_stereo`.
- Cada entrada de evidencia tiene `kind`, `note` y `ref` (se puede omitir la referencia solo para `UNKNOWN`). Los tipos son `MEASURED_FACT`, `DOCUMENTED_FACT`, `LISTENING_OBSERVATION`, `HYPOTHESIS` y `UNKNOWN`. Por ejemplo, un criterio podría registrar `{"state":"SUPPORTS_REVIEW","for":[{"kind":"LISTENING_OBSERVATION","ref":"informe#pasaje-3","note":"Contraste documentado de ambas configuraciones"}],"against":[],"gaps":[]}`. El adaptador coteja identidad y alcance contra el expediente, pero no autentica al revisor ni verifica el contenido de una referencia auditiva.

## Decisión y límites

- `SUPPORTS_REVIEW` requiere respaldo auditivo revisado y ningún vacío declarado en ese criterio. Contraevidencia material o riesgo declarado bloquean la decisión; evidencia insuficiente conserva `UNKNOWN`. No se inventan pesos ni se asignan puntuaciones.
- `SELECT_FOR_REVIEW` identifica la única alternativa respaldada en el conjunto declarado, comparada contra la base. `PRESENT_ALTERNATIVES` presenta dos o más opciones defendibles bajo las mismas condiciones fijas, sin ranking. Una propuesta pendiente, contradictoria o fuera de ámbito en ese conjunto da `ABSTAIN`. Los auxiliares sin propuesta se registran sin inferir que sean mejores o peores.
- Se conserva visible la base documentada con lectura completa guardada; si falta, se conserva su inventario y el motivo del bloqueo. Cada alternativa contiene un único auxiliar y un grafo declarativo. La huella SHA-256 identifica entradas, miembros, método, parámetros, alcance y contraste, mediante JSON canónico del plan. Los hashes de los informes completos se conservan separados, en la cabecera, de las huellas de cada plan.
- S06 sigue `NOT_VERIFIED` para la base y `UNREPRESENTABLE_OPERATION` para el consenso de varias pasadas. No se resuelve S06 a partir de etiquetas declaradas ni se ejecuta ninguna fusión. Los informes no autorizan generación ni ejecución. La elección final permanece en manos del usuario.

Pruebas nuevas: `python3 -B -m unittest discover -s tests -p 'test_assisted_evaluation.py' -v`. Los contrastes de las pruebas son sintéticos; no acreditan calidad perceptual.
