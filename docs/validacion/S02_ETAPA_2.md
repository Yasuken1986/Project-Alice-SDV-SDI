<!-- coderabbit-ai-generated:v1 -->

# S02 · Selección interpretable por canción (Nivel 1)

**Entradas:** Prueba B en JSON. **Salida:** recomendación de revisión DCS de un candidato, subconjunto de revisión DES o `ABSTAIN`. La recomendación no inicia ninguna operación. Se preservan las referencias de Prueba A: SDV MVSEP Reverb Removal (`rr-b`, `rr-a-minus-d`); SDI MVSEP Karaoke (`k-e`, `k-c-plus-d`).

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

Los descriptores guardados de Gemini se registran como referencias descriptivas a observaciones PRE MATA: periodograma/potencia por bandas y distribución estéreo. No se deduce la densidad instrumental del RMS ni la reverberación de Mid/Side. Complejidad vocal, densidad, reverberación, coros/dobles, dinámica/cambio de arreglo, timbres confundibles, desacuerdo, estabilidad regional y percusión permanecen sin evaluación automática en el selector. Pueden motivar una revisión cualitativa identificada; ni esa declaración ni las hipótesis R1–R7 constituyen calibración.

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

Se necesitan al menos dos candidatos válidos para revisión y un contraste de cada alternativa elegible por regla activa de canción completa. Las reglas R4 y R7 no ejecutan su acción regional. Cuando coinciden varias reglas, se conservan los candidatos apoyados por todas y se registra contradicción si sus preferencias son disjuntas o si una rechaza o excluye lo que otra prefiere. En DCS, si no hay opción única, el selector se abstiene. En DES el orden es de presentación por ID, no de calidad.

**Elis:** los JSON publicados aportan espectro y Mid/Side descriptivos, pero no incluyen un perfil revisado por rama ni diagnóstico de compatibilidad vinculado para los complementos. SDV y SDI quedan `ABSTAIN`, con sus referencias S01. Quedan pendientes la cobertura de las reglas, la calibración de detectores acústicos y la eficacia perceptual frente a S01. No se usaron umbrales ni pesos, ni se ejecutaron WAV, MVSEP, selección regional o fusión.