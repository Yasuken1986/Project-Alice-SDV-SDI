<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:53735db446f7be97993e442bd0c773b08eaba260a9c9c07b861f7e2c155cca09 -->

# S02 · Selección interpretable por canción (Nivel 1)

**Entradas:** informes guardados de Prueba B en JSON. **Salida:** recomendación o abstención por rama, sin ejecutar operaciones. Se preservan las referencias de Prueba A: SDV MVSEP Reverb Removal (`rr-b`, `rr-a-minus-d`); SDI MVSEP Karaoke (`k-e`, `k-c-plus-d`).

El selector anterior se abstenía ante un empate o la falta de perfil auditivo aun si podía presentar alternativas. También exigía mediciones de la base para pasar a revisión y podía omitir una regla activa que no favorecía a nadie. El informe `S02-level1-report-v2` distingue la revisión técnica de la preferencia documentada. El esquema de entrada del perfil permanece en `S02-level1-v1`; el comando `prueba_b adjudicate` conserva sus criterios y su formato.

## Procedencia y alcance

Fuentes: [integración V1.1, S02/S06/S10](../integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.1.md), [Alice, propuesta original §4](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c45be88c800ad9ef2f9726795a28caa8c006f306/PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md), [Gemini, M06 y §3.1](../investigacion_consensos_gemini/INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md).

| Alice | Hallazgo revisado | SDV | SDI |
|---|---|---|---|
| R1 | `high_vocal_reverb` | Contrastar conservación de las colas vocales | Revisar reverberación con prioridad baja |
| R2 | `residual_backing_vocals` | Preservar coros deliberados | Revisar reducción selectiva de contaminación |
| R3 | `extensive_disagreement` | Escuchar antes de preferir | Escuchar antes de preferir |
| R4 | `localized_disagreement` | Registrar; acción regional diferida | Registrar; acción regional diferida |
| R5 | `base_transient_degradation` | No aplica | Contraste con observador temporal |
| R6 | `structured_tonal_residual` | Investigar pérdida de voz | Investigar voz residual |
| R7 | `major_density_changes` | Registrar; canción completa | Registrar; canción completa |

El **Mix original** es la referencia musical y técnica. El informe identifica su ruta guardada, SHA-256, geometría y mediciones PRE; verifica que coincidan el dossier, la revisión y, si se aporta, el diagnóstico. Los descriptores de Gemini enlazan observaciones verificadas respecto al registro del Mix: periodograma, potencia por bandas y distribución estéreo. S02 muestra por canal las diferencias de RMS y pico de muestra del candidato frente al Mix como datos descriptivos. Si existe un stem base con observaciones válidas, lo muestra por separado como comparador auxiliar; su ausencia no bloquea S02. Las diferencias entre un stem, el Mix completo o un comparador de distinto alcance no estiman calidad ni acreditan una resta. No se deduce la densidad instrumental del RMS ni la reverberación de Mid/Side. Complejidad vocal, densidad, reverberación, coros/dobles, dinámica/cambio de arreglo, timbres confundibles, desacuerdo, estabilidad regional y percusión permanecen sin evaluación automática en el selector. Pueden motivar una revisión cualitativa identificada; ni esa declaración ni las hipótesis R1–R7 constituyen calibración.

## Ejecución

```sh
python -B -m alice_sdv_sdi.s02 --mode DCS \
  --dossier docs/validacion/elis-prueba-b/dossier-integrado.json \
  --review evidencia/elis/elis-prueba-b-revision-tecnica.json \
  --output /tmp/elis-s02.json
```

El cargador compartido concilia dossier, revisión y, si se aporta con `--compatibility`, el diagnóstico JSON ya guardado. El diagnóstico debe corresponder a la revisión, el Mix, el candidato y L/R. Una compatibilidad parcial aceptada para revisión no pasa de C para una operación acreditada. El adaptador sintético `select_synthetic` recorre M1–M5 y S06 usando buffers en memoria: descarta incompatibilidades y conserva las trazas por rama. S06 A requiere comprobación de la operación exacta; B exige transformación intermedia y nueva verificación, queda excluido mientras espera; C impide la operación pero permite revisar individualmente si no hay incompatibilidad que lo descarte. Esta entrada nunca emite A a partir de un JSON de Prueba B ni de evidencia sintética. DES entrega un subconjunto de revisión y no expresa compatibilidad entre miembros. M4, M5 y S06 conservan sus propias decisiones.

### Perfil revisado opcional

`--profile` recibe JSON con `schema: "S02-level1-v1"`, `song_id`, `inputs` (mapa de SHA-256 de los archivos exactos `dossier`, `review` y, si existe, `compatibility`), `review_ref` y `branches` (SDV y SDI opcionales). Cada rama contiene:

- `profile: {"state": "IN_SCOPE|OUT_OF_SCOPE|AMBIGUOUS", "refs": [...]}`.
- `facts` indexado por los identificadores de la tabla. Cada entrada contiene `state: "PRESENT|ABSENT|AMBIGUOUS"` y `refs`; una clave omitida queda `MISSING`.
- `contrasts` indexado por regla activa y candidato (por ejemplo `bs-roformer-124:instrumental`). Cada registro contiene `state: "PREFERRED|REJECTED|UNCERTAIN|OUT_OF_SCOPE"`, `refs` y una `priority` de la rama (ver `PRIORITIES` en el selector). Los valores con barras describen alternativas, no valores literales. Referencias y prioridades deben reflejar el juicio documentado del revisor, sin inventar cobertura ni conclusiones.

### Estados del informe v2

| Estado | Condición |
|---|---|
| `SELECT_FOR_REVIEW` | DCS, con al menos dos candidatos técnicamente revisables: un único candidato recibe respaldo consistente de todas las reglas activas de canción completa, con contrastes revisados para cada alternativa elegible. `selected` identifica ese candidato. |
| `PRESENT_ALTERNATIVES` | Hay al menos dos candidatos técnicamente revisables y ningún hallazgo revisado impide compararlos; sin respaldo para una preferencia única, se muestran sin orden de calidad. Si varias reglas revisadas respaldan varias opciones, se muestra su intersección. DES solo devuelve un subconjunto (puede quedar una sola opción respaldada) y nunca asigna `selected`. |
| `ABSTAIN` | Menos de dos candidatos técnicamente revisables, perfil ambiguo o fuera de alcance, contraste activo incompleto, incierto, sin respaldo o contradictorio. Se conservan los motivos, las exclusiones y la alternativa de Prueba A de esa rama. |

El orden de presentación es por ID. `basis` separa `TECHNICAL_COMPARISON` de `REVIEWED_CONTRASTS`. `excluded_candidates` explica cada exclusión y `rules` distingue hallazgos ausentes, negativos y ambiguos. Las reglas R4 y R7 no ejecutan acciones regionales. Una regla activa sin respaldo positivo no se puede omitir para que otra decida. El perfil sigue siendo una declaración humana vinculada por hash a los informes: S02 verifica el vínculo y la coherencia del esquema, sin verificar por sí solo el contenido de las referencias auditivas.

La procedencia `PARTIAL` puede bastar para revisión si están declarados proveedor, modelo, ID y rol y concuerdan con el expediente. Una discrepancia o un diagnóstico faltante excluyen al candidato de la comparación. S06 B requiere nueva verificación y una incompatibilidad explícita excluye al candidato; S06 C sin incompatibilidad permite solamente revisión individual. Un resultado S02, incluso con `selected`, conserva `generation_authorized: false` y requiere escucha crítica. No autoriza restas, fusiones ni generación.

**Elis:** los JSON publicados aportan espectro y Mid/Side descriptivos, pero no incluyen un perfil revisado por rama ni diagnóstico de compatibilidad vinculado para los complementos. SDV y SDI quedan `ABSTAIN`, con sus referencias S01. Quedan pendientes la cobertura de las reglas, la calibración de detectores acústicos y la eficacia perceptual frente a S01. No se usaron umbrales ni pesos, ni se ejecutaron WAV, MVSEP, selección regional o fusión.


<!-- /coderabbit-ai-generated:v1 -->