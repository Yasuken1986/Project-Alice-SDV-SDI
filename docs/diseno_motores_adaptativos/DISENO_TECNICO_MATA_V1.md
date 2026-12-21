<!-- coderabbit-ai-generated:v1 -->

# Diseño técnico MATA V1 — propuesta para revisión

**Estado:** propuesta documental. MATA no está implementado, probado ni validado. Requiere revisión de Cris y aprobación del propietario antes de implementarse. **Alcance de esta revisión:** lectura y análisis estático; no se ejecutaron los scripts, pruebas, modelos ni audio.

## 1. Propósito, fuentes y límites

MATA es un componente de **medición y comparación de solo lectura** de la mezcla original y de candidatos de separación. Produce evidencia reproducible y sus límites para los selectores independientes SDV y SDI; no selecciona ganadores, ejecuta modelos, corrige señales ni modifica originales, candidatos o archivos finales. No sustituye la escucha ni declara mejora perceptual.

Fuentes revisadas íntegramente mediante lectura e inventario estático de clases, funciones, llamadas y dependencias:

- [MVSEP_PRE_v2.py](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py), 4.444 líneas, blob Git `8ad5412bef52d99af9d010a2db9ec8aaaae20cda`.
- [sgm_audi_metrics_v2.py](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py), 3.152 líneas, blob Git `ad9018958fc9c80f24460cfd3b25b5afc19ca57c`.

Ambos son los únicos Python presentes en el `main` examinado, commit `077fbfa7399a3d5456b05ef1b37067d20a5734b0`. El checkout de trabajo parte de `4f4d5bc457a58a9faa041d7b947ab7bf10d2706e`; por ello las referencias anteriores apuntan explícitamente al `main` inspeccionado. También se consultó el código publicado de Fase 2 en [`cac7c7402c87aefe499a5bed835cc311a0373490`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi), cuya validación sigue pendiente. La propuesta acústica previa es [`1b96cb1c7056dbf0a9aa1cfd1be54f7614a8522d`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/1b96cb1c7056dbf0a9aa1cfd1be54f7614a8522d/docs/diseno_motores_adaptativos/PROPUESTA_ANALISIS_ACUSTICO_Y_SELECCION_ADAPTATIVA_FASE_2.md).

**Jerarquía fija:** MVSEP Reverb Removal es la base principal SDV y MVSEP Karaoke la base principal SDI; los métodos complementarios requieren justificación, y una sustitución requiere evidencia específica de la canción. Con evidencia insuficiente se conserva la base válida o se solicita revisión. No se declara equivalente un complemento ni se obliga a fusionar. Los archivos finales mantienen WAV float32, 44,1 kHz, estéreo real L/R; ese contrato no define los formatos de entrada de MATA. No usar Librosa ni importar código, decisiones o arquitecturas de otros proyectos sin justificación y autorización expresa. La presente clasificación identifica posibilidades conceptuales, **no autoriza copiar código**.

## 2. Arquitectura y flujo

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8bee1afcadd91da7da1f6aa5e93155d1921c8d71abe0a32321564ec36685137c -->

```mermaid
flowchart LR
    C[Coordinador / manifiesto maestro] -->|solicitud PRE| P[MATA PRE]
    P -->|evidencia PRE| C
    C -->|PRE completo| S[Selectores SDV y SDI independientes]
    S -->|decisiones y necesidades| C
    C -->|ejecución autorizada| E[Motores de base y complementos]
    E -->|referencias a candidatos| C
    C -->|solicitud POST| Q[MATA POST]
    Q -->|evidencia POST| C
    C -->|POST completo y comparación verificable| S
    S -->|decisiones y abstenciones| C
    C -->|registro| M[Manifiesto de ejecución]
```

<!-- /coderabbit-ai-generated:v1 -->

El diagrama describe **pasos temporales coordinados**, no dependencias de código circulares: MATA recibe solicitudes y devuelve resultados; no importa ni invoca el coordinador, motores o selectores. El manifiesto almacena referencias, decisiones y evidencia; la decisión operativa entre ejecutar una base, invocar un complemento o abstenerse pertenece a los selectores y al coordinador. El motor de ejecución definitivo y su integración quedan abiertos.

**PRE:** identifica archivo, decodificabilidad, representación, integridad y mediciones de la mezcla por canal y región. Puede sugerir *necesidades de observación*; una pista espectral o una correlación no identifica por sí sola voz, género, calidad o candidato óptimo. **POST:** mide cada candidato por separado y compara solo conjuntos con procedencia, representación y correspondencia suficientes para la operación. Los selectores interpretan evidencia diferenciada: naturalidad, timbre y espacialidad vocal para SDV; contaminación vocal y preservación instrumental para SDI. Una comparación técnica favorable no sustituye la evaluación auditiva.

## 3. Inventario y clasificación de las referencias

Las etiquetas significan: `REUTILIZABLE` = concepto o utilidad que podría emplearse tras comprobar licencia, autorización y pruebas; `REUTILIZABLE_CON_MODIFICACIONES` = requiere cambios identificados; `REDISEÑAR` = contrato o arquitectura inadecuados; `DESARROLLAR_DESDE_CERO` = capacidad ausente; `DESCARTAR` = no forma parte de MATA. Para clases de medición, la clasificación abarca sus constructores, `push`, `finish` y demás métodos internos salvo que se indique lo contrario; incluye gestión de bloques y casos límite. Las ubicaciones enlazan al inicio de cada elemento, no implican validación de resultados.

### 3.1 MVSEP PRE

| Elemento y algoritmo | Clasificación | Decisión y modificación necesaria |
|---|---|---|
| [`_round_or_none`, `_safe_div`, `_db`, `_sanitize_json`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L214) | REUTILIZABLE_CON_MODIFICACIONES | Utilidades numéricas y JSON; distinguir cero, no finito, ausencia y magnitud indefinida, sin pisos que oculten silencio ni tratar nulo como cero. |
| [`sha256_file`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L274) | REUTILIZABLE_CON_MODIFICACIONES | Identificación por contenido; registrar errores y comprobar estabilidad entre lectura y cálculo, sin asumir que un hash prueba calidad o semántica. |
| [`SegmentStream`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L343) | REUTILIZABLE_CON_MODIFICACIONES | Segmentación por bloques con cola; añadir coordenadas absolutas, canales y cobertura para ventanas o solapes variables. |
| [`build_polyphase_tp_bank`, `TruePeakMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L305) | REUTILIZABLE_CON_MODIFICACIONES | Estimación por interpolación sinc polifásica por canal; parámetros del script 16× y 48 taps son referencias, no requisitos MATA. Verificar precisión, bordes, tasas y continuidad; la afirmación de validación del script no ha sido comprobada aquí. |
| [`SamplePeakMeter`, `ClippingDetector`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L439) | REUTILIZABLE_CON_MODIFICACIONES | Picos y mesetas por canal. Guardar ubicación y criterios, tratar mesetas como indicios y no certeza universal; no copiar umbrales ni concluir que float > 1 prueba clipping. Revisar continuidad entre bloques y contadores. |
| [`DCMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L586) | REUTILIZABLE_CON_MODIFICACIONES | Media global y por ventanas, dispersión y signo. Conservar intervalos; distinguir desplazamiento persistente de bajas frecuencias y señales cortas; ninguna corrección. |
| [`TTDRMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L633) | REUTILIZABLE_CON_MODIFICACIONES | Bloques contiguos, RMS calibrada y picos: conservar definición y parámetros; tratar vacío y silencio como indefinidos, no como DR cero, y no afirmar conformidad oficial sin validación independiente. |
| [`_bs1770_k_weighting`, `LoudnessMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L701) | REUTILIZABLE_CON_MODIFICACIONES | Ponderación y compuertas para sonoridad; registrar ventanas, tasas, canales y comportamiento en fragmentos cortos. Contrastarla con referencia apropiada antes de afirmar conformidad. No usar para aplicar ganancia. |
| [`NoiseFloorMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L795) | REUTILIZABLE_CON_MODIFICACIONES | Percentiles RMS de bloques representan pasajes tenues, no demuestran piso de ruido. Registrar exclusiones, silencio y ventanas; la atribución a ruido necesita evidencia adicional. |
| [`TransientMeter`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L850) | REUTILIZABLE_CON_MODIFICACIONES | Crest local por canal es indicador indirecto, no detector suficiente de transitorios ni calidad; conservar eventos y regiones, y validar reglas de actividad. |
| [`SpectralAccumulator`, `_band_power_percent`, `_analyze_spectrum`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L927) | REUTILIZABLE_CON_MODIFICACIONES | Potencia FFT por canal y bandas; preservar ventanas, salto real y regiones muestreadas; no llamar energía a magnitud ni presentar percentil espectral como corte físico demostrado. No extrapolar tramas omitidas. |
| [`_analyze_hum`, `_analyze_hum_once`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L1045) | REUTILIZABLE_CON_MODIFICACIONES | Pico y flancos espectrales sugieren componente tonal; no confirmar zumbido ni aplicar límites heredados sin evidencias y calibración. |
| [`StereoAccumulator`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L1104) | REUTILIZABLE_CON_MODIFICACIONES | RMS L/R, correlación no centrada y Mid/Side; conservar resultados por región, convenciones y valores indefinidos. La correlación no mide calidad espacial. |
| [`ForensicAnalyzer`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L1216): `get_file_info`, `get_file_size`, `get_file_hash`, `validate_input`, `iter_blocks`, `_flac_tags_pure_python`, `_wav_tags_pure_python`, `extract_embedded_tags`, `_tags_via_metaflac`, `extract_identity_from_tags`, `read_lateral_sidecar`, `analyze_full`, `_mid_side_spectrum`, `measure_quick_integrity` | REDISEÑAR | Mezcla lectura, formato, metadatos, análisis y juicios; separar lectores y observadores. Evitar restricciones de entrada propias de MVSEP y rutas fijas; verificar identidad y procedencia sin deducir semántica del nombre. |
| [`Auditor._delta`, `build_comparison`, `check_mvsep_compatibility`, `validate`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L3014) | REDISEÑAR | Comparaciones de reportes y comprobaciones del flujo MVSEP no son comparación de señales y no garantizan correspondencia temporal. Diseñar comparación específica con cobertura y abstención. |
| [`DecisionEngine`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L1850): `decide_src`, `decide_dc_correction`, `decide_gain`, `decide_format`, `_hierarchy`, `decide_bit_exact_bypass`, `build_plan` | DESCARTAR | Planifica modificaciones y decisiones de preparación; están fuera de MATA. |
| [`build_resample_bank`, `_polyphase_rows`, `_src_taps_for_rate`, `polyphase_resample`, `SRCEngine.resample_array`, `processor_stream_resample`, `TPDFDither.apply`, `_bit_depth_reduction_cause`, `ProcessorAndAuditor`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L2183) | DESCARTAR | Remuestreo, dither, escritura y modificación no son funciones de MATA. La interpolación temporal interna para estimar True Peak no exporta audio y se evalúa por separado. |
| [`GenreContextHelper`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L3204): `_load`, `_num`, `_normalize_genre`, `detect_genre`, `detect_era`, `classify_sonic_character`, `difficulty_factors` | DESCARTAR | Inferencias de género, época y dificultad no se convierten en evidencia acústica ni calidad automáticamente. |
| [`ReportBuilder.build_json`, `build_txt`, `BatchOrchestrator._reserve_triplet`, `process_single`, `_write_reports`, `process_batch`, `CLI`, `main`, `_which`, `_fold_text`, `human_duration`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/MVSEP_PRE_v2.py#L3424) | DESCARTAR | Reportes, rutas, presentación, orquestación y CLI son ajenos al contrato de análisis; el coordinador gestiona la persistencia. |

### 3.2 SGM audio metrics

| Elemento y algoritmo | Clasificación | Decisión y modificación necesaria |
|---|---|---|
| [`SGMAuditor.get_file_hash`, `validate_input`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1302) | REUTILIZABLE_CON_MODIFICACIONES | Hash y metadatos son útiles; la caché basada en ruta/tamaño/mtime no prueba inmutabilidad y los límites de formato/tasa del script no son contrato MATA. |
| [`SGMAuditor.analyze_digital_integrity`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1402) | REUTILIZABLE_CON_MODIFICACIONES | Mide pico de muestra, estimación de pico interpolado y media DC por canal; retirar etiquetas y límites automáticos de clipping, validar bordes y evitar declarar TP > 0 como recorte. |
| [`SGMAuditor.calculate_loudness`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1373) | REUTILIZABLE_CON_MODIFICACIONES | Interfaz opcional a medidor externo; documentar versión, canales, región, fallos y validación. No aplicar ganancia. |
| [`SGMAuditor.calculate_dr14`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1383) | REDISEÑAR | Elimina muestras inactivas antes de formar bloques y puede discontinuar el tiempo; no equiparar su salida a la de `TTDRMeter` ni a DR oficial. |
| [`SGMAuditor.analyze_spectral_stft`, `check_hum`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1432) | REDISEÑAR | Promedian canales en mono; su distribución suma magnitudes, no potencia. MATA preservará L/R, definirá energía y frecuencia y no confirmará hum por un umbral aislado. |
| [`SGMAuditor.analyze_transients`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1489) | REDISEÑAR | Usa solo el primer canal y asigna etiquetas con un límite fijo. Requiere L/R, regiones, parámetros y evidencia sin diagnóstico automático. |
| [`SGMAuditor.perform_null_test`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1508) | REDISEÑAR | Resta únicamente el primer canal, trunca a la longitud mínima y atribuye causas con límites; no verifica correspondencia. MATA no recortará ni atribuirá causas silenciosamente. |
| [`SGMAuditor.calculate_stereo_dynamics`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1526) | REUTILIZABLE_CON_MODIFICACIONES | RMS, crest, correlación centrada y Mid/Side; preservar canales y regiones, tratar silencio/varianza cero como indefinidos y registrar que la fórmula difiere de la correlación no centrada del otro script. |
| [`SGMAuditor.analyze_file`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L2067) | REDISEÑAR | Acopla lectura completa, métricas, documentos, clasificación e informes; su percentil de amplitud mono no identifica ruido. Separar observadores, cobertura y persistencia. |
| [`SGMAuditor.extract_log_data`, `extract_embedded_tags`, `_extract_artist_title_from_path`, `_combined_source_parts`, `_combined_source_text`, `_detect_artist_override_from_text`, `_detect_ripper`, `_detect_edition`, `_detect_provenance`, `_detect_ripper_detailed`, `_detect_edition_detailed`, `_classify_detection`, `_determine_identity`, `_detect_vinyl`, `_detect_dcp`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1358) | DESCARTAR | La procedencia MATA procede de referencias y manifiestos explícitos; heurísticas de edición, ruta o documentos no prueban semántica del stem. |
| [`PsychoacousticProfiles`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L138): carga y mezcla de perfiles, normalización, detección de género/compilación/remaster/era, `resolver_perfil`, `score_metric`, `_evaluate_consistency`, `compute_quality_estimate`, `_component_score` | DESCARTAR | Sus perfiles, umbrales, puntuaciones y diagnósticos por género o época no son medición objetiva ni política del proyecto. |
| [`MusicBrainzGenreResolver`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L781) y [`DocumentEvidenceAnalyzer`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L990), todos sus métodos | DESCARTAR | Búsquedas de red, caché y análisis de logs/documentos no son análisis acústico y no demuestran calidad ni identidad de candidatos. |
| [`SGMAuditor._detect_prestige_tier`, `_compute_ranking`, `_classify_sonic_character`, `get_bars`, `save_reports`, `_build_context_dict`, `save_context_json`, `process_all`, `process_catalog`, `main`, `_run_audit`, `_fold_text`, `_check_optional_dependencies`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/077fbfa7399a3d5456b05ef1b37067d20a5734b0/sgm_audi_metrics_v2.py#L1845) | DESCARTAR | Ranking, UI, escritura y orquestación ajenos a MATA. El control de disponibilidad se diseñará para cada observador. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e791cead32e1c5e6ed8f1f9d94d66bbaa6c735916938e30cb39145be3ef8b835 -->

En ambas tablas, los `__init__` de las clases siguen la clasificación de su clase; no se incorpora ninguna clase completa por defecto.

Para que el descarte sea verificable por método: `PsychoacousticProfiles` incluye `_cargar_perfiles`, `_merge_embebidos`, `_cargar_embebidos`, `_normalizar_genero`, `detectar_genero`, `_inferir_genero_por_metricas`, `resolver_perfil`, `score_metric`, `detectar_compilacion`, `detectar_remaster`, `extract_mastering_year`, `detectar_era_contextual`, `_year_to_era`, `_metrics_to_era`, `_evaluate_consistency`, `compute_quality_estimate` y `_component_score`. `MusicBrainzGenreResolver` incluye `load_cache`, `save_cache`, `_safe_get`, `resolve`, `query_musicbrainz`, `_first_valid_genre`, `_extract_release_group_id`, `_extract_artist_id`, `_search_artist_mbid`, `_query_artist_genre` y `_query_release_group_genre`. `DocumentEvidenceAnalyzer` incluye `_scan`, `parse_all`, `_dedupe_claims`, `_read_text_robust`, `_parse_log`, `_is_log_complete`, `_extract_eac`, `_extract_xld`, `_extract_generic_log`, `_parse_cue`, `_parse_text` y `_update_status`. Todos se clasifican como DESCARTAR por los motivos indicados. El conjunto `SGMAuditor` y su constructor se clasifican como REDISEÑAR por su acoplamiento; las funciones individuales conservan la clasificación de sus filas.

<!-- /coderabbit-ai-generated:v1 --> `CLI` incluye `_sep`, `_human_duration`, `scan_folder`, `_list_files`, `_print_table`, `_parse_selection`, `_storage_root_candidates`, `_resolve_default_output_root`, `_ask_output_dir`, `_check_dependencies` y `run`: todos descartados. En `ProcessorAndAuditor` se descartan igualmente `_subtype_for`, `_peak_for_subtype`, `write_audio`, `measure_file_integrity`, `stream_resample_to_temp`, `_stream_export`, `execute`, `_reserve_path` y `_load_float64` como conjunto acoplado; una medición aislada se contempla en las filas anteriores.

### 3.3 Dependencias examinadas

| Dependencia | Clasificación | Motivo |
|---|---|---|
| `numpy`, `scipy.signal`, `scipy.special`, `numpy.lib.stride_tricks` | REUTILIZABLE_CON_MODIFICACIONES | Primitivas numéricas posibles; elegir operaciones, versiones, precisión y validación en implementación futura, sin importar el diseño de los scripts. |
| `soundfile` | REUTILIZABLE_CON_MODIFICACIONES | Posible lectura por bloques; comprobar capacidad real de formato, canales y errores sin imponer el formato final a las entradas. |
| `pyloudnorm` | REUTILIZABLE_CON_MODIFICACIONES | Opcional para sonoridad; ausencia o error debe ser explícito y la versión verificarse. |
| `hashlib`, `json`, `pathlib`, `typing`, `math`, `struct`, `os`, `datetime`, `unicodedata`, `copy`, `sys`, `time`, `csv`, `re`, `io` | REUTILIZABLE | Bibliotecas estándar para identidad, contratos y utilidades generales solo donde se justifiquen; no trasladar políticas de los scripts. |
| `soxr`, `sox`, `ffmpeg`, `shutil`, `subprocess`, `tempfile` | DESCARTAR | Las rutas identificadas facilitan preparación, herramientas externas o exportación; no se necesitan para el contrato propuesto de solo lectura. |
| `requests`, `mutagen`, `metaflac` | DESCARTAR | Las búsquedas externas y la extracción heurística de etiquetas no son necesarias para MATA; la procedencia viene del coordinador. |
| Librosa | DESCARTAR | Prohibida por las restricciones del proyecto; no aparece entre los imports inspeccionados. |

## 4. MATA PRE: medidas propuestas

| Evidencia por canal y región | Método posible y unidad | Limitación y uso legítimo |
|---|---|---|
| Legibilidad, longitud, canales, tasa, muestras no finitas | Lector de solo lectura; número de frames, Hz y estado por canal | Metadatos declarados no demuestran correspondencia ni calidad; error o parcialidad se registra. |
| Pico, pico interpolado y mesetas | Máximo absoluto y estimación interpolada en lineal/dBFS o dBTP; ubicaciones y método | Un pico no identifica clipping; mesetas son indicio, no prueba universal. |
| DC | Media y medias por ventana, dispersión y signo, por canal | Actividad de baja frecuencia o fragmento corto puede parecer DC; nunca corregir automáticamente. |
| Nivel, dinámica y transitorios | RMS y crest por ventanas, percentiles de ventanas válidas y cambios de energía; unidades explícitas | Crest y DR no miden naturalidad ni identifican un ataque por sí solos. Silencio/denominador cero es indefinido. |
| Espectro y distribución | STFT por canal, potencia normalizada según ventana, energía por bandas, centroide y configuración | El resultado depende de frecuencia de muestreo, escala, ventana y cobertura; no identifica fuente ni preservación perceptual. |
| Estéreo, Mid/Side y fase | Estadísticas L/R y, solo como representación interna de análisis, M=(L+R)/2 y S=(L−R)/2; correlación o espectro cruzado documentados | No convertir la entrada ni el archivo a mono; una representación interna M/S no cambia ni reemplaza canales. Correlación no es calidad espacial; silencio o ausencia de energía produce resultado indefinido. |
| Regiones potencialmente relevantes | Intervalos definidos por el coordinador o propuestos por cambios observables, preservando origen | Una región sugerida no demuestra voz, ruido o evento musical; registrar segmentos no analizados. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6d7af3f0c035f8f6afb7332fb2661d3cb0875cf448325e7a1b0e670ddcae66cc -->

No se adoptan límites, pesos ni puntuaciones de referencia como criterios de decisión. Las características vocales, fugas o conservación tímbrica inferidas desde la mezcla son hipótesis; necesitan datos adicionales y escucha cuando corresponda. Los valores y calibraciones quedan **pendientes de validación**.

### 4.1 Contrato común de observación

Entrada: muestras finitas en la escala documentada por el lector, con frecuencia nativa, orden de canales, fuente y región solicitada. Los observadores por canal no mezclan L y R; los de par requieren ambos canales con coordenadas comunes. PRE mide la mezcla y POST vuelve a aplicar estos contratos a cada candidato. Un valor individual describe solo su archivo; comparar exige método, versión, unidades, parámetros, canal o par y soporte temporal equivalentes, además de las condiciones de §5. La normalización matemática de una medida (por ventana, tiempo o referencia de escala) no modifica las muestras.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c1be6b429c3199b881ffda59c4404bde0e70166b0754e1c7da0fa06720185bb6 -->

En observadores con ventanas, registrar longitud N, salto H, ventana, origen de rejilla y solapamiento en muestras. Para mediciones obligatorias, el soporte real de la rejilla y su política de bordes deben cubrir todo el intervalo: no dejar huecos por salto ni omitir una cola corta. Declarar y validar el tratamiento aplicable (por ejemplo, una ventana final anclada al último frame o una ventana más corta con normalización explícita). No contar relleno como soporte real ni inventar datos en discontinuidades. Registrar el recuento y soporte de ventanas; si el método obligatorio no puede completarse, se aplica §4.2. Las reducciones sin ventana incluyen todas las muestras válidas, incluida la cola.

<!-- /coderabbit-ai-generated:v1 -->

| Observador | Algoritmo, escala y agregación | Condiciones y límites |
|---|---|---|
| Integridad y metadatos | Contrastar metadatos del lector con frames efectivamente decodificados; contar frames válidos y anomalías por canal (no finitos, huecos, truncamiento) y registrar sus intervalos. Tasa en Hz, duración observada en frames y segundos. | Fallo de lectura no equivale a silencio. Los metadatos solos no cubren las muestras, ni demuestran semántica o correspondencia. |
| Pico, True Peak y mesetas | Por canal: máximo de valor absoluto y coordenada; dBFS = 20 log10(pico/referencia de escala), si positivo y con referencia conocida. True Peak: estimar máximos entre muestras con un interpolador local solo para medición; declarar banco, factor, soporte y bordes antes de reportar dBTP. Registrar mesetas por nivel, duración y ubicación; mantener su estado al cruzar bloques. | No remuestrear ni generar una señal utilizable. Cero tiene pico lineal cero y representación logarítmica sin valor finito. Bordes sin soporte se declaran; tolerancias para mesetas y método de True Peak quedan pendientes. Una meseta o un pico alto es indicio, no diagnóstico de clipping. |
| DC, nivel y dinámica | Por canal y región o ventana: media, suma de cuadrados E, potencia media E/n, RMS = √(E/n), crest = pico/RMS cuando RMS > 0. E se expresa en amplitud²·muestra; si se integra en tiempo, E/fs en amplitud²·s. Reportar distribución de RMS por ventana (cuantiles con método declarado) y estabilidad de media DC. Para RMS global acumular E y n, nunca promediar dB ni RMS de bloques. | En silencio válido, media y potencia pueden ser cero; crest es indefinido. Sin muestras válidas no hay medida. Una tendencia lenta puede parecer DC; un cuantil bajo no identifica ruido. Cuantiles, escalas temporales y, si procede, método de sonoridad o DR quedan pendientes de validación. |
| Potencia espectral y bandas | STFT/periodograma por canal con ventana w y rejilla declarada. Para DFT sin factor de escala, densidad unilateral P[k] = d[k]·\|X[k]\|²/(fs·Σw²): d vale 2 en bins positivos con par negativo y 1 en DC y en Nyquist si existe. Unidades amplitud²/Hz. Promediar periodogramas válidos por región con peso explícito (propuesta: igual para ventanas completas iguales). Integrar P·Δf en bins de banda de acuerdo con una regla de fronteras común; reportar potencia de banda en amplitud² y fracción solo con denominador positivo. Si se requiere energía temporal por banda, definir integración y ponderar para evitar contar dos veces el solapamiento. | Registrar N, longitud FFT, H, ventana, Δf, fronteras y bandas cubiertas; fuera de Nyquist: no aplicable. Silencio válido da potencia cero; centroide y fracciones sin potencia son indefinidos. Comparar espectros con la misma rejilla y definición; sumar potencias L/R solo con etiqueta explícita, nunca sumar señales para reemplazarlas. Una banda no identifica una fuente. |
| Transitorios y regiones sugeridas | Con características por ventana (RMS, crest o flujo espectral positivo entre tramas consecutivas) localizar cambios y guardar coordenada, soporte, canal y medida. En POST contrastar envolvente, tiempo y magnitud del cambio en los mismos pasajes verificables. Conservar la trama anterior solo si es contigua. | Longitudes y saltos dependen de resolución temporal y frecuencia; suavizado de la medida y detector de eventos quedan pendientes. Silencio, primer frame sin antecedente o una discontinuidad no implican ausencia de ataque. La mezcla no distingue consonantes, percusión u otros eventos. |
| Estéreo y Mid/Side | Por par sincronizado, M=(L+R)/2, S=(L−R)/2 solo dentro del observador. Acumular energías de L, R, M y S y productos L·R. Reportar RMS, balance y proporción E(S)/(E(M)+E(S)) si el denominador es positivo. Correlación no centrada: ΣLR/√(ΣL²·ΣR²); si se usa Pearson, registrarla como otra medida. Se puede aplicar el contrato espectral a M y S sin reemplazar L/R. | Pares ausentes, energía nula o, para Pearson, varianza nula dejan el cociente indefinido. No usar valores sustitutos. El balance, la correlación y el contenido lateral no miden calidad espacial ni identifican reverberación. |
| Fase y coherencia | Con ventanas pareadas y misma rejilla, promediar espectros auto y cruzados complejos Cxy = promedio(X·conj(Y)), con la misma escala espectral; fase relativa = arg(Cxy) en radianes, indicando orientación del par; coherencia cuadrática = \|Cxy\|²/(Pxx·Pyy). Conservar sumas complejas antes de convertir a fase. PRE usa L/R de la mezcla; POST admite L/R propios o el mismo canal entre candidatos con correspondencia verificada. | Fase indefinida cuando el cruzado es nulo, coherencia indefinida con denominador nulo y no informativa con una sola ventana. Informar ventanas comunes y solapamiento; los criterios de energía suficiente y soporte estadístico quedan pendientes. Ni fase ni coherencia autorizan corrección de señales ni atribución causal. |

### 4.2 Memoria acotada y continuidad

Leer por bloques con un presupuesto de memoria declarado. Cada bloque lleva identificador de fuente, primer frame absoluto, cantidad de frames y canales. Conservar el siguiente índice esperado, el origen de la rejilla y una cola de soporte acotada (ventana solapada, contexto del interpolador, trama previa o meseta en curso). Completar una ventana que cruce bloques una sola vez; el bloque físico no cambia las ventanas analíticas. Ante hueco, salto de coordenadas, error o cambio de fuente, cerrar el tramo válido, registrar el intervalo afectado y reiniciar los estados de continuidad; nunca enlazar ni rellenar el hueco silenciosamente.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3de533d6ef25a7879eeeca701a4a207a82280fc4e9d5047ec45fe5b3e7f6529b -->

Usar acumuladores incrementales por región y canal/par: recuentos, sumas, productos, máximos y espectros agregados por bin o banda. Para distribuciones usar resúmenes acotados con error declarado o pasadas adicionales de solo lectura. POST mantiene solo los bloques necesarios para la operación (dos candidatos o A/B/D); no carga PCM completo, matrices tiempo–frecuencia completas ni exporta Δ.

**Cobertura completa obligatoria; política FAIL-CLOSED.** PRE y POST deben abarcar la canción completa, desde el primer hasta el último frame del Mix, con cada medición obligatoria declarada antes de iniciar. Los cortes por sección son vistas del análisis completo. Registrar por fuente, canal/par y medición los frames esperados, los tramos efectivamente cubiertos, el último bloque e índice absoluto, el avance y el estado de cada acumulador. El silencio leído y medido cuenta como cobertura; un cociente indefinido se registra como tal y no se usa como valor. Antes de publicar evidencia operativa, el coordinador debe comprobar cobertura completa y finalización de cada medición obligatoria; no rebajar requisitos después de un fallo.

Si una interrupción, error de lectura, falta de recursos u otro fallo impide completar una medición obligatoria, detener el análisis operativo e impedir que los selectores consuman ese análisis. Emitir un informe de fallo con causa, fuente, bloque o intervalo alcanzado y mediciones completadas o pendientes. Los resultados parciales, si se conservan, son solo diagnóstico interno marcado como incompleto, sin ruta hacia decisiones adaptativas. No se escribe audio.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

## 5. MATA POST: candidatos y diferencias

Medir cada archivo individualmente mediante PRE sobre su propia procedencia; añadir rol, modelo, checkpoint, componente, configuración y origen declarados por el coordinador. Para comparar, exigir que los candidatos y la operación tengan semántica pertinente, escala y representación conocidas, intervalos y canales comparables y correspondencia temporal suficiente. Validación individual de un candidato no implica compatibilidad para comparación o fusión. La evaluación de compatibilidad de una eventual fusión pertenece a S06 y no equivale a calidad.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b180784a42dc4fd29e9bd7964502d90aa47843286a3f04c1bae78fdad21f9d98 -->

**Verificación temporal respecto al Mix original.** Antes de admitir una salida en POST, verificar cada archivo contra el Mix identificado en el manifiesto. La referencia declarada describe la procedencia y la rejilla temporal; no acredita correspondencia.

1. Contrastar frecuencia nativa, número y orden de canales, frames y duración (frames/fs), con metadatos y lectura efectiva. Registrar discrepancias; la coincidencia de cabeceras no acredita alineación y una geometría incompatible no se corrige.
2. Estimar el lag a partir de envolventes RMS calculadas con la misma ventana y salto sobre canales correspondientes, sin alterar las muestras. Comparar descriptores mediante correlación sobre ventanas informativas distribuidas en inicio, centro y final; declarar el margen de lags y usar soporte comparable para los lags evaluados. Registrar el signo (positivo: la salida llega después del Mix), la resolución temporal (el salto de la envolvente), el lag por canal o región cuando proceda, y si hay picos ambiguos, falta de actividad o discrepancias que sugieran deriva. La separación puede cambiar la envolvente: una correlación débil por sí sola no demuestra desfase.
3. Registrar **verificada** si la evidencia confirma correspondencia para la operación a la resolución requerida; **no verificada** si hay evidencia de desplazamiento incompatible, geometría incompatible o discrepancias reproducibles; **evidencia insuficiente** si el método no puede discriminar (por ejemplo, un pico ambiguo o regiones sin contenido común). Un lag cero en una rejilla gruesa no prueba identidad muestra a muestra. Aumentar resolución solo si la operación lo justifica, por ejemplo para una resta o comparación de fase; no exigir resolución submuestral por defecto.
4. Conservar la evidencia en el manifiesto: identidades y hashes del Mix y la salida, geometría, método y versión, resolución, ventana, salto y margen de búsqueda, canales y regiones, lag obtenido, estado y limitaciones. Las comparaciones posteriores deben referenciar esas comprobaciones para cada salida y verificar que basten para su operación. En caso contrario marcar `NO_COMPARABLE` y comunicar la limitación al coordinador.

La comprobación histórica por envolvente RMS con archivos MVSEP de Epica reportó lag cero para ese caso; no garantiza el comportamiento de otras salidas. La comprobación solo estima y registra: nunca desplaza muestras, aplica SRC, corrige fase ni alinea archivos. La cobertura de la comprobación de lag no sustituye la cobertura acústica completa de §4.2.

<!-- /coderabbit-ai-generated:v1 -->

Para señales efectivamente comparables, calcular diferencias en memoria solo como representaciones temporales de análisis; no exportar un nuevo candidato. Por canal y región, informar pico absoluto, RMS, energía y distribuciones con unidades y referencia. Espectros de diferencia por banda usan idéntica ventana, escala y fronteras; frecuencias no disponibles por Nyquist son no aplicables. Para fase relativa usar espectro cruzado solo con energía suficiente y correspondencia verificada; para coherencia se requieren varias ventanas o promedios apropiados, pues una trama aislada no aporta una coherencia informativa. Marcar silencio, divisiones indefinidas y estimaciones de baja confianza. Comparar cambios temporales o transitorios sin declarar pérdida de ataque automáticamente.

### 5.1 Relación prioritaria A, B y D

En el caso declarado por el usuario: **A = Restored, B = Instrument, D = Noreverb**. Son etiquetas declaradas, no garantía de semántica ni de identidad matemática. La relación hipotética `B ≈ A − D` solo es interpretable si los tres archivos pertenecen a la misma ejecución o fuente pertinente y sus canales, frecuencias, unidades, escala, intervalos y correspondencia temporal se han comprobado para esta operación. Si faltan datos o resultan incompatibles, registrar abstención y evidencias ausentes; no remuestrear, ajustar ganancias, corregir fase ni alinear automáticamente.

Para cada región y canal comparables, calcular internamente `Δ[t,c] = B[t,c] − (A[t,c] − D[t,c])`. Registrar límites reales, muestras ausentes, métodos, pico de `|Δ|`, RMS y energía, junto con valores de referencia y denominadores. Mostrar magnitudes absolutas y, solo si son definibles, relativas; no escoger tolerancias de aceptación sin calibración. Por bandas y ventanas, describir potencia de `Δ` y comparar con las de A, B y D; analizar espectro cruzado y fase cuando correspondan. Identificar cambios de energía, envolvente o crest alrededor de eventos observados; listar pasajes para revisión auditiva sin inferir fuente ni relevancia musical de forma automática. Diferencia alta o baja, correlación o coherencia no prueban error, reverberación, fuga, contenido instrumental ni calidad. La escucha puede aportar evidencia separada y trazable, sin modificar los stems.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6d72d540fe0e896b204eed30f59de5fe6b3ab2a47c94b68cacbecdfbd859f4c4 -->

El residual del proyecto `R = Mix − (SDV + SDI)`, si se calcula fuera de MATA, es diagnóstico y diferente de `Δ`; ninguno autoriza forzar reconstrucción, optimizar residuos ni modificar finales.

### 5.2 Contrato comparativo POST y prioridades perceptuales

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7844c97d9810e50d288909a15d6f333f30333195d9a6129212e886b7af43b735 -->

En comparaciones entre candidatos, vincular cada resultado al conjunto exacto de fuentes y a las ventanas efectivamente comunes. Para medidas escalares, registrar valores individuales y diferencia en la misma escala; un cociente requiere referencia explícita y denominador válido. Para diferencias de señal, restar únicamente frames verificados de igual canal y escala; aplicar a la diferencia los mismos acumuladores de nivel, bandas y cambios temporales. En A/B/D, el cruzado entre B y A−D informa su relación donde tiene soporte; no se puede derivar el espectro de Δ restando potencias. Las diferencias se conservan como evidencia de esa operación, no como medidas de una fuente identificada. Las vistas por región solo derivan de análisis completos admitidos por §4.2; un subconjunto con cobertura insuficiente no se admite como comparación adaptativa.

<!-- /coderabbit-ai-generated:v1 -->

| Rama y prioridad protegida | Evidencia MATA útil | Comparación entre candidatos | Escucha humana y límite de atribución |
|---|---|---|---|
| SDV: naturalidad y timbre | Espectros y balance de bandas por canal, dinámica y eventos locales. | Comparar los mismos pasajes, bandas y condiciones para observar cambios de color o nivel. | Escuchar naturalidad, identidad vocal y artefactos; un cambio espectral no prueba cambio en la voz, ni distingue pérdida vocal de reducción de otro contenido. |
| SDV: respiración y articulación | Envolvente, cambios de energía, transitorios y cobertura de pasajes anotados. | Comparar detalle y continuidad en los fragmentos identificados para escucha. | Confirmar si el evento es respiración, consonante u otro sonido y si se preserva; una caída de energía no identifica respiración perdida. |
| SDV: reverberación original, colas y espacio vocal | Evolución de nivel al final de eventos, potencia multibanda, L/R, Mid/Side, fase y coherencia. | Comparar mismas colas y canales; usar la mezcla solo como contexto si su semántica no es equivalente. | Escuchar continuidad, espacio y carácter de las colas; lateralidad, coherencia o decaimiento no distinguen reverberación vocal, instrumental o ruido. |
| SDI: fuga de voz principal, de coros y de reverberación vocal | Nivel por región, espectro, envolventes y diferencias en pasajes anotados con actividad vocal. | Comparar los candidatos SDI en esos pasajes, incluidos controles sin voz anotada; cuantificar cambios sin etiquetar los residuos. | Escuchar si queda voz principal, coros o sus colas; ni una diferencia ni una coincidencia temporal demuestran fuga vocal o su reducción. |
| SDI: cuerpo y timbre instrumental | RMS y potencia por bandas, contorno espectral y dinámica por región. | Contrastar pasajes instrumentales equivalentes; comprobar cambios simultáneos al intentar reducir fuga. | Escuchar pérdidas de cuerpo, timbre y artefactos; energía distinta no demuestra pérdida de instrumentación. |
| SDI: ataques y transitorios | Pico, crest, cambios de envolvente y flujo por canal. | Contrastar mismos eventos en pasajes verificados. | Confirmar que se trata de ataques instrumentales y si se conservan; picos o cambios aislados también pueden pertenecer a voz o artefactos. |
| SDI: colas, reverberación y espacio instrumental | Decaimiento por bandas, balance L/R, Mid/Side y espectros cruzados con soporte. | Contrastar mismas regiones y canales; registrar colas cortadas o no observadas como límites de evidencia según el caso. | Escuchar continuidad y espacialidad instrumental; las medidas no separan automáticamente colas instrumentales de reverberación vocal ni demuestran mejor espacio. |

PRE orienta qué pasajes investigar; una medición POST individual describe el candidato; las afirmaciones de cambio requieren comparación. La escucha contextual y documentada es necesaria para atribuciones perceptuales. Los selectores mantienen prioridades y conclusiones independientes, sin pesos ni ganadores por métricas aisladas.

<!-- /coderabbit-ai-generated:v1 -->

## 6. Contratos y metadatos propuestos

| Interfaz conceptual | Entrada | Salida y responsabilidad |
|---|---|---|
| `AnalysisRequest` | ID de ejecución, PRE/POST, referencias de solo lectura a archivos o bloques, roles declarados, intervalos, canales, observadores y parámetros | Solicitud inmutable; el coordinador es responsable de identidad y permisos. |
| `SourceDescriptor` | Identidad verificable o hash, tamaño, formato, duración, frecuencia, orden de canales, canción, modelo/checkpoint/componente/configuración si se conocen | Declarado y verificado en campos separados; faltantes explícitos; no descubrir candidatos por nombres ni carpetas fijas. |
| `Region` y `Coverage` | Intervalos temporales o de muestras con referencia temporal y canales | Cobertura observada y huecos; comparación evalúa equivalencia de fuente, región, métodos y canales; revisión auditiva registra pasajes y prioridades escuchadas por separado. |
| `Observer` PRE/POST | Fuente y región, método y versión | Observaciones de un solo tipo con unidad, estado y procedencia; no escribe audio ni ejecuta decisiones. |
| `ComparisonRequest` / `ComparisonEvidence` | IDs de observaciones y archivos, operación, referencia y prueba de correspondencia | Diferencias y compatibilidad de la comparación o `NO_COMPARABLE`; no decide fusión. |
| `ManifestAdapter` | Resultados tipados y decisión externa | Referencias de evidencia, incertidumbre, revisiones y decisiones. El coordinador persiste; el adaptador no dirige motores ni selectores. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:54caeeac798be22fe0c96abe7bb434c75022b8277dc91be23fb9459e5a54d451 -->

Una observación debe incluir `run_id`, `source_id`, hash o estado desconocido, método/versión, parámetros, unidad y escala, canales, inicio/fin, tasa y coordenadas, valor o ausencia, cobertura, incertidumbre, advertencias, configuración y origen. Indicar algoritmo, ventana, salto, banda, agregación, precisión y política de bordes si aplican. PARCIAL se registra únicamente para diagnóstico interno cuando falta cobertura obligatoria (§4.2). Los estados propuestos son `OK`, `PARCIAL`, `NO_DISPONIBLE`, `NO_APLICABLE`, `NO_COMPARABLE` y `ERROR`, con motivo; no serializar NaN o infinito como valores válidos. El manifiesto registra también cobertura no observada, versión del esquema, fecha y referencia de comparación; las rutas son proporcionadas, no inferidas.

<!-- /coderabbit-ai-generated:v1 -->

La revisión auditiva consigna revisor o identificador, fecha, candidato, pasajes y canales, prioridades SDV/SDI evaluadas, contexto y resultado; su cobertura no se sustituye por métricas ni por una supuesta revisión de la canción completa. La evidencia incompleta o no comparable conduce a abstención, revisión o conservación de la base válida, nunca a declarar superior un complemento.

## 7. Integración con Fase 2

La implementación publicada de Fase 2 ofrece tipos `Source`, `Region`, `Observation`, protocolo `Observer`, `StereoEnergyObserver` y `observe_wav`; `coverage.py` contiene `Requirement`, `Coverage`, `observation_coverage`, `Comparison`, `compare_coverage` y `ListeningReview`. `adaptive.py` ofrece `DecisionContext`, `Strategy` y `decide`. Son puntos de integración **existentes en ese commit**, no evidencia de que MATA o los análisis de este documento ya funcionen. Su alcance y pruebas siguen pendientes de evaluación; no presumir que su cobertura o validación actual prueba correspondencia temporal efectiva ni calidad acústica.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:d18aaa2d0b51dcec8263eda39ee28e2bd9dfdd124b0efcf041cf490b971d5607 -->

**Propuesta:** adaptar observadores y cobertura a dichos contratos cuando sea compatible; ampliar o versionar contratos para parámetros, múltiples fuentes, cobertura incompleta, correspondencia verificada y evidencia por banda. Desarrollar desde cero: coordinador de solicitudes de análisis, registro detallado de métodos, comparación multifuente y multicanal `Δ`, verificador de correspondencia para la operación, representación de revisión auditiva granular e interfaz de manifiesto. Evitar duplicar el catálogo, descubrimiento, validación individual y selectores ya existentes; cualquier cambio concreto requiere revisión de compatibilidad. No se define aún una integración definitiva ni se ejecuta procesamiento.

### 7.1 Ambigüedad actual y contrato de cobertura esperado

En la revisión publicada [`cac7c7402c87aefe499a5bed835cc311a0373490`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/tree/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi), [`observation.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi/observation.py#L88) conserva el intervalo realmente leído cuando hay algún frame, y marca la observación `INCOMPLETE` si la lectura es corta. Con cero frames el objeto usa el intervalo solicitado y valor nulo; esa región no acredita lectura. En [`coverage.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi/coverage.py#L49), `observation_coverage()` incluye en `unknown` los intervalos de observaciones que no sean `OBSERVED` y calcula `missing` a partir únicamente de las que sí lo son. Por eso el tramo de una observación parcial puede figurar en ambas listas. `compare_coverage()` exige cobertura completa y coincidencias declaradas, no demuestra correspondencia efectiva. [`adaptive.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/cac7c7402c87aefe499a5bed835cc311a0373490/alice_sdv_sdi/adaptive.py#L120) vuelve a exigir cobertura completa para sus requisitos, comprueba identidad y requiere escucha humana antes de considerar una alternativa.

**Contrato propuesto para una futura integración:** registrar por separado el intervalo solicitado y el soporte observado, con recuentos, referencia, fuente, canal/par, característica, método, parámetros, unidad y motivo del estado. Particionar cada requisito en tramos semiabiertos no solapados usando los límites de los soportes conocidos. Cada tramo tendrá un solo estado:

| Estado | Significado |
|---|---|
| No observado | Se sabe que no hay observación en ese tramo para el requisito (por ejemplo, cola tras EOF confirmado o tramo fuera de las ventanas aplicadas). No equivale a ausencia de señal. |
| Parcialmente observado | Hay soporte verificable en el tramo, pero falta parte del soporte requerido por el observador o el resultado solo es válido para una observación parcial. Conservar el soporte y recuentos sin promover el resultado parcial a cobertura completa. |
| Observado completamente | Se acredita todo el soporte exigido para ese tramo y método. Un valor matemáticamente indefinido, por ejemplo crest en silencio, se indica por separado; cobertura completa no hace utilizable ese valor. |
| Desconocido | No se puede determinar el soporte o el estado con la evidencia disponible (lectura fallida sin extensión conocida, coordenadas no fiables o registros incompatibles sin resolver). No clasificar además como hueco confirmado. |

Ejemplo: para `[0,100)`, la lectura corta de 60 frames con EOF confirmado puede aportar una observación parcial sobre `[0,60)` y ausencia confirmada en `[60,100)`. Si el método permite un resultado completo para el prefijo y queda registrado como tal, solo el prefijo se puede marcar completo; el requisito total sigue incompleto. Si el motivo o extensión restante se desconoce, marcar la cola como desconocida, no ausente. Una lectura de cero frames solo se clasifica como no observada cuando la ausencia se confirma. Fusionar soportes solo si son compatibles y acreditan el requisito; solapamientos incompatibles deben quedar explícitos como incertidumbre.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1a93f828d716b50851506d4a27f02fce0507fab79cccb6ca6696338dc4adadc1 -->

Conservar tres registros distintos: cobertura de observación por fuente, cobertura de comparación en la intersección válida para la operación y cobertura de escucha humana. Los estados parciales y desconocidos del contrato anterior sirven para diagnosticar el soporte. En la integración con Fase 2, aplicar el control de canción completa de §4.2 antes de entregar cualquier análisis a los selectores. Solo un análisis completo puede alimentar una decisión; si la comparación carece de mediciones utilizables o correspondencia suficiente (§5), registrar la limitación y abstenerse de respaldar una alternativa. La cobertura de escucha sigue siendo evidencia humana independiente.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

## 8. Validación futura y decisiones abiertas

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6eb3fe7ab5fb45546fa1e6f2415f3d05dc66c773092cb6b9e74e49a615d79d37 -->

**Protocolo de calibración y validación (futuro, no ejecutado).** Los métodos de referencia se definen a continuación; la implementación no se ha seleccionado, la validación ejecutada para MATA es **ninguna** y la validación indicada permanece **pendiente**. La clasificación de §3.1 identifica candidatos para reutilización selectiva de MVSEP_PRE_v2.py. Inspeccionar entrada, estado entre bloques, escala, tratamiento de bordes y dependencias de cada medidor antes de escogerlo. No incorporar el script completo ni funciones de procesamiento.

| Medición | Método y referencia de contraste | Candidato y comprobación futura |
|---|---|---|
| Sample Peak | Máximo absoluto de las muestras por canal; comparar con el máximo calculado directamente. | `SamplePeakMeter`: impulsos positivos/negativos y picos al borde de bloques. |
| True Peak | Estimar el máximo intersample por sobremuestreo interno del medidor en dBTP; contrastar con vectores de referencia y un medidor independiente apropiado (véase [ITU-R BS.1770](https://www.itu.int/rec/R-REC-BS.1770/en)). | `TruePeakMeter`: revisar interpolador, factor, retardo y bordes; usar tonos de fase controlada con picos entre muestras y eventos en los límites. No producir audio remuestreado. |
| RMS | Raíz de la media cuadrática por canal e intervalo; contrastar con cálculo analítico o directo a partir de la suma de cuadrados y el recuento. | `StereoAccumulator`: silencio, tonos de nivel controlado, niveles escalonados y bloques de tamaños distintos. |
| Loudness integrado | ITU-R BS.1770 cuando aplique: ponderación K, pesos por canal y compuertas de la edición documentada; comparar LUFS con vectores o medidor independiente. | `LoudnessMeter`: niveles controlados, silencio y continuidad del estado del filtro; inspeccionar ponderación y compuertas. |
| Loudness Range | [EBU R128](https://tech.ebu.ch/publications/r128) y método [EBU Tech 3342](https://tech.ebu.ch/publications/tech3342) cuando apliquen: sonoridad de corto plazo, compuertas y diferencia de percentiles especificadas, en LU. | No inferir LRA de loudness integrado ni de crest. Selección pendiente; contrastar con secuencias de niveles y referencia independiente conforme a Tech 3342. |
| Potencia espectral | Periodograma por canal con ventana, escala y unidades de §4.1; contrastar con DFT de referencia y balance de potencia según esa normalización. | `SpectralAccumulator`: tonos dentro y fuera del centro de un bin, impulsos y señales multibanda; revisar cobertura, escala unilateral y banda en Nyquist. |
| Estéreo / Mid/Side | L/R independientes; comprobar las sumas y diferencias analíticas de §4.1 y sus potencias. | `StereoAccumulator`: solo L, solo R, L=R, L=−R y canal silencioso sin reducir a mono. |
| Transitorios y dinámica | Contrastar envolventes y crest con cálculos directos sobre ventanas documentadas; usar posiciones y cambios conocidos para verificar los descriptores temporales. | `TransientMeter`: impulsos, ataques y niveles escalonados en bordes de bloques. Distinguir descriptor reproducible de percepción. |

En cada validación futura, registrar medidor y versión, referencia independiente o resultado analítico, configuración, señal y resultado esperado y observado. Justificar tolerancias a partir de la referencia, resolución, precisión numérica y resultados reproducibles; no fijarlas por conveniencia ni ajustar la aceptación para ocultar discrepancias. Comprobar invariancia frente a tamaños de bloque, correspondencia contra el Mix con retardos conocidos y evidencia ambigua, comportamiento A/B/D, inmutabilidad de entradas/salidas y bloqueo de selectores ante interrupciones, huecos y lecturas truncadas.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1654a13419d5e2ed22aaa11dc972952959e9ea079812df4a741b22b0e7f62fba -->

Antes de una futura evaluación con audio real se necesitarán aprobación, pruebas sintéticas aprobadas, trazabilidad y cobertura de la canción completa, comprobación de ausencia de escrituras de audio y protocolo de escucha que diferencie SDV y SDI. No se fija un umbral de calidad.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a6e199ea956c21a88aca03efff5c3e2428f1738d54227c47af5ec640568bc14b -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f36bf7c4064bd003c284e2a4dd927db9ab85f466b3ab6f6614f51a0ffe96f1fd -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5d09c8694360d91de3e3234b788740b7c577a45e836b564c17e27e131a92c36d -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2142e11b27807646f5523b386fe5ddd93666732a0af4181ba989f1cc8d0f303f -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:878b5530aa2452851a24b2ff531c047d795d9a5a3d1881b5323f823a80bdf434 -->

**Para Cris y el propietario:** revisar la selección y licencia de medidores, parámetros y precisión exigible por operación, tolerancias justificadas, presupuesto de memoria, versiones del esquema y semántica/procedencia de A/B/D. El [Módulo 2](../../mata/README.md#mata--módulo-2-correspondencia-temporal) implementa la comparación RMS contra el Mix con cobertura de lectura completa y validación sintética. Siguen pendientes la calibración con audio real, la correspondencia estricta para operaciones muestra a muestra y los demás observadores de MATA. La auditoría del Módulo 2 exige distinguir cobertura leída de soporte comparado: la cola parcial se coteja aparte al lag cero. Las pruebas sintéticas producen un diagnóstico separado; el estado operativo se abstiene con evidencia insuficiente mientras falte calibración validada y autorizada. El [Módulo 4](../../mata/COMPARACIONES.md) compara observaciones estructuradas y se abstiene sin correspondencia operativa suficiente; sus pruebas sintéticas no suplen calibración real. El [Módulo 5](../../mata/DIAGNOSTICO.md) reúne la evidencia existente de M1–M4 sin repetir cálculos, registra la cobertura y distingue la integridad del informe de la autorización operativa.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->
