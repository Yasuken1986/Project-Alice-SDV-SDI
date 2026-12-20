# AUDITORÍA TÉCNICA INDEPENDIENTE — SDV-SDI V1

**Proyecto:** Proyecto Alice SDV-SDI (revisión previa a la construcción del motor)
**Destinatarios:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**Auditoría realizada por:** Gemini AI / Antigravity
**Fecha:** 2026-12-19
**Rama y commit auditados:** `Yasuken1986/Project-Alice-SDV-SDI` · rama `main` · commit `219fe25f3f5d17bce5da34ee1bee4f783ff7522f`
**Documentos auditados:**
1. `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`
2. `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`
3. `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`
4. `docs/REGISTRO_DE_CAMBIOS_V3.1.md`

**Alcance y exclusiones:** auditoría documental y técnica independiente. Sin implementación de código, sin scripts de producción, sin descargas ni ejecuciones de modelos, sin pruebas de audio, sin declaración de ganadores experimentales, sin aprobación de P1 ni autorización para construir el motor. **Librosa queda absolutamente excluido** de cualquier recomendación o dependencia.

---

## Convenciones de evidencia

- **HECHO DOCUMENTADO (`[DOC]`):** confirmado directamente en papers originales, repositorios oficiales, fichas de checkpoints o documentación oficial consultada.
- **RESULTADO PUBLICADO (`[RP]`):** cifra o afirmación publicada por autores o releases oficiales; no comparable entre protocolos distintos.
- **DEDUCCIÓN TÉCNICA (`[DT]`):** inferencia razonada a partir de hechos documentados, no demostrada empíricamente en el material del proyecto.
- **HIPÓTESIS (`[HIP]`):** propuesta o conjetura pendiente de comprobación experimental/auditiva.
- **DESCONOCIDO / NO VERIFICADO (`[NC]`):** no confirmado con las fuentes consultadas.

---

## 1. VEREDICTO GENERAL

> **VEREDICTO: 2. APTO CON CORRECCIONES DOCUMENTALES**

La investigación V3.1 y su matriz comparativa **no requieren repetirse desde cero**: la taxonomía en tres niveles, el principio de roles (2 bases + observadores + extractores + horizonte), la cautela frente a métricas entre tablas distintas y la trazabilidad general de fuentes constituyen una base razonable para diseñar la fase experimental.

Sin embargo, **no es apto para cierre documental inmediato** porque existen **defectos concretos, verificables y delimitados** que comprometerían la validez de las comparaciones y la integridad acústica (especialmente la espacialidad estéreo L/R, la coherencia de los coros/backings entre bases, el muestreo de SubRoformer, la interpretación del residual entre familias distintas y un identificador de paper erróneo). Todas estas correcciones son abordables documentalmente **antes** de autorizar P1 o la construcción del motor.

**Esta auditoría NO aprueba P1 ni autoriza la construcción del motor.** La decisión final corresponde a Cris y Will.

---

## 2. HALLAZGOS CRÍTICOS

### HC-01 · Paper erróneo asignado a HT-Demucs (`arXiv:2211.00541`)
- **Tipo de evidencia:** `[DOC]` (verificado directamente en `arxiv.org`).
- **Dónde aparece:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§10.2 línea 334, §13 línea 407) y `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` (fila `Demucs4 / HT-Demucs`, columna 20).
- **Hallazgo:** `https://arxiv.org/abs/2211.00541` corresponde a *"Logic-Based Explainability in Machine Learning"*, **no** a HT-Demucs. El paper real de Hybrid Transformer Demucs (*"Hybrid Transformers for Music Source Separation"*, Rouard, Massa, Défossez) es **`https://arxiv.org/abs/2211.08553`**.
- **Impacto:** rompe la trazabilidad primaria del observador instrumental prioritario.

### HC-02 · Incompatibilidad semántica sin resolver sobre propiedad de coros/backings entre las dos bases
- **Tipo de evidencia:** `[DOC]` + `[DT]`.
- **Dónde aparece:** Maestro §2.1, §15.2, §16.2, §16.3 vs. V3.1 §6.1, §6.2, §8 y §11 (H4).
- **Hallazgo:** el Maestro (§2.1, §15.2) exige que **SDV** conserve coros, dobles y armonías deliberadas. En cambio, la base elegida para **SDI** (`MVSEP Karaoke`, V3.1 §6.1) está diseñada para separar solo el *lead vocal* dejando los coros en el lado instrumental (`Back-instrum`). Al mismo tiempo, §16.2 (`Reverb Removal`) ubica los coros/laterales en `C` (lado voz `E = C + D`).
- **Impacto:** si no se define formalmente **quién es dueño de los coros/backings** (SDV, SDI o un tercer stem `BV/Choir`), las comparaciones H1/H2/H3/H4 y el residual `R = Mix - (SDV + SDI)` carecen de referencia coherente: los coros pueden **duplicarse** o **desaparecer** según qué derivación o base se combine.

### HC-03 · Riesgo de colapso mono y pérdida de espacialidad L/R en los modelos `anvuew` de `dereverb`
- **Tipo de evidencia:** `[DOC]` (ficha oficial de Hugging Face) + `[DT]`.
- **Dónde aparece:** Maestro §3 (`anvuew_v2_mt_3`) y V3.1 §5.3, §10.1, §10.5, §13.
- **Hallazgo:** la ficha oficial de `anvuew/dereverb_mel_band_roformer` declara que el entrenamiento se realizó con voces secas **mono** de una sola persona/hablante, por lo que **el modelo tiende a forzar la salida seca a mono** y puede degradar voces estéreo o dobladas (*double-tracked*). Además, `anvuew/dereverb_room` es explícitamente `Channels: mono`. Los checkpoints `sdr_19.1729` y `less_aggressive_sdr_18.8050` presentan además un bug de alineación reconocido por el autor (`mono_sdr_20.4029` lo corrige).
- **Impacto:** contradicción directa con el objetivo sonoro de máxima prioridad (**espacialidad estéreo e información independiente L/R**, Maestro §2.1 y auditoría §3A), especialmente grave en **metal sinfónico** (*Tristania*, *Epica*) con voces dobladas, panoramizadas y coros estéreo. Tampoco está verificado el mapeo entre `anvuew_v2_mt_3`/`sucial_mt_4` (Maestro §3) y los checkpoints actuales de HF (`[NC]`).

### HC-04 · Incompatibilidad de frecuencia de muestreo no evaluada en SubRoformer (48 kHz vs. 44,1 kHz)
- **Tipo de evidencia:** `[DOC]` (`ArchiMickey/SubRoformer/docs/checkpoints.md` y `README.md`).
- **Dónde aparece:** Maestro §14.1 (44,1 kHz estéreo) vs. V3.1 §4.4, §7.2, §8, §10.3, §11 (H4).
- **Hallazgo:** los dos checkpoints oficiales de `SubRoformer` (`subroformer_base_4stem_1400000_ema*.safetensors`, arquitectura GEGLU, y `...perceptual_finetuned_200000*.safetensors`, arquitectura SiLU) **operan y exportan a 48 kHz**, no a 44,1 kHz. La V3.1 solo menciona "48 kHz" de pasada sin evaluar el remuestreo necesario ni el cambio de arquitectura (`GEGLU` vs `SiLU`) entre el checkpoint base y el perceptual por defecto.
- **Impacto:** en una comparación H4 frente a extractores nativos de 44,1 kHz (SCNet, HT-Demucs FT), un remuestreo 44,1 → 48 → 44,1 kHz introduce filtrado/alteración de transitorios agudos y posibles desfases fraccionales, rompiendo la igualdad de condiciones si no se controla explícitamente.

### HC-05 · Mezcla de métricas y afirmación acústica inexacta en V3.1 §6.4 y §6.5
- **Tipo de evidencia:** `[DOC]` + `[DT]`.
- **Dónde aparece:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`, §6.4 línea 239 y §6.5 línea 245.
- **Hallazgos concretos:**
  1. **§6.4 línea 239:** bajo el encabezado **SCNet XL IHF**, el texto cita *"(18,64 el 124 bands; SCNet XL IHF Multisong instrumental ~18,4 según variantes de fullness de la página de algoritmos)"*. El valor **18,64** corresponde a **`BS Roformer 124 bands (ver. 2026.07)`** (ver §4.1), no a SCNet XL IHF. Mezclar ambos valores induce a sobrevalorar SCNet XL IHF o confundir familias.
  2. **§6.5 línea 245:** afirma que *"Aplicar Reverb Removal al stem vocal (no al mix) y reconstruir la instrumental por resta conserva la instrumental intacta y actúa solo sobre el canal vocal [DT]"*. **Esto es técnicamente falso si `noreverb` o la separación vocal contienen fugas, errores de fase o amplitud:** restar `noreverb` del `Mix` deja dentro de la supuesta instrumental cualquier componente que el modelo no haya atribuido a `noreverb` —incluidas colas alteradas, residuos de fase y posibles pérdidas instrumentales previas de la separación vocal.

### HC-06 · Definición incompleta de `R = Mix - (SDV + SDI)` cuando SDV y SDI provienen de modelos distintos
- **Tipo de evidencia:** `[DT]`.
- **Dónde aparece:** Maestro §4 y §16 vs. V3.1 §8 y §9.
- **Hallazgo:** el proyecto propone dos familias base distintas (**MVSEP Reverb Removal** para SDV y **MVSEP Karaoke** para SDI). Las fórmulas del Maestro §16 están pensadas **dentro de una misma ejecución de una misma familia**, pero no distinguen entre:
  - **`R_intra`:** residual dentro de una misma ejecución coherente de un único modelo/pipeline.
  - **`R_inter`:** residual al combinar `SDV` de *Reverb Removal* + `SDI` de *Karaoke*.
- **Impacto:** en `R_inter`, los errores de ganancia, fase, enmascaramiento y propiedad de coros **no son aditivos ni limpios**: `SDV + SDI` puede **duplicar coros** (produciendo energía negativa o cancelaciones en `R_inter`) o **omitir bandas compartidas**. Tratar `R_inter` como un "residuo de información perdida" llevaría a decisiones erróneas de reinyección.

---

## 3. HALLAZGOS IMPORTANTES

### HI-01 · Falta una cuarta estrategia de extracción instrumental (C4: híbrida por sensibilidad espectral)
- **Evidencia:** `[DT]`.
- **Análisis:** C1 (SDI sin limpieza), C2 (Mix original independientemente de SDI) y C3 (SDI procesado) tratan a **todos** los instrumentos por igual. Sin embargo, el grado de solapamiento espectral y perceptual con la voz varía drásticamente entre instrumentos en metal sinfónico:
  - **Bajo y batería (bombo/caja/platos):** suelen beneficiarse de minimizar pérdidas de SDI (baja colisión fundamental con la voz, salvo platos/transitorios agudos frente a sibilantes).
  - **Guitarras medias, piano, cuerdas, coros orquestales:** comparten directamente la banda crítica vocal (200 Hz–5 kHz).
- **Propuesta:** incorporar **C4 (enrutamiento híbrido por familia de instrumento)** a la evaluación conceptual de H4 (sin fijarla como ganadora).

### HI-02 · Confusión entre arquitectura/familia y checkpoint en SCNet, Mel-Band y §16
- **Evidencia:** `[DOC]` + `[DT]`.
- **Análisis:**
  - **SCNet:** se describe como "multifunción", pero las tareas citadas corresponden a **checkpoints distintos** entrenados por autores y datasets diferentes (`SCNet XL`, `SCNet XL IHF`, `SCNet XL bass`, `MVSep Team reverb`). No hay evidencia de que las propiedades del checkpoint de bajo se transfieran al de reverb. Nota verificada: el repositorio oficial `https://github.com/starrytong/SCNet` tiene licencia **MIT** (dato que V3.1 y CSV dejaban en `DESCONOCIDO`).
  - **Mel-Band RoFormer:** la mejora vocal `+0,43/+0,58 dB` y la nota *"voces más suaves"* corresponden al **modelo del paper de ByteDance sobre MUSDB18-HQ** (`arXiv:2310.01809`), no a los checkpoints comunitarios de MVSEP (`gabox`, `aufr33+viperx`, `becruily`).
  - **Stems A–E de §16:** en el Maestro §16.2 (`Reverb Removal`) aparecen 5 stems (`A, B, C, D, E`), mientras los checkpoints públicos de dereverb (`Sucial`/`anvuew`) solo devuelven 2 (`noreverb`/`reverb`). Esos 5 stems en MVSEP implican un **pipeline compuesto** (separación vocal + dereverb), no un solo paso algebraico limpio; V3.1 no documenta ese acoplamiento.

### HI-03 · Desconexión entre las hipótesis H1–H4 y criterios comprobables / falsables
- **Evidencia:** `[DT]`.
- **Análisis:**
  - **H1:** "mayoría de segmentos" y "tasa de discrepancia" carecen de definición de ventana, umbral y método para distinguir **discrepancia útil** de **artefacto**.
  - **H2:** no contempla que `other` en `Sucial`/`anvuew (19.1729/18.8050)` incluye armonías/residuos instrumentales ni evalúa cancelaciones de fase al reinyectar sobre voz seca, ni exige **igualación de sonoridad (*loudness matching*)** en la PVA ciega.
  - **H3:** compara `HT-Demucs FT` contra `Karaoke`, pero sus salidas no son semánticamente equivalentes (`HT-Demucs FT`: 4 stems; `Karaoke`: `lead` vs `back+instr`). Además, el README oficial de `facebookresearch/demucs` confirma que los modelos híbridos Transformer tienen una **longitud máxima de segmento de 7,8 s**, dato omitido en V3.1 y relevante para evitar discontinuidades al seleccionar/fusionar por segmento.
  - **H4:** al no fijar la propiedad de los coros (HC-02), "contaminación vocal" significa cosas distintas en C1 y C2. Tampoco fija igualación de frecuencia de muestreo para `SubRoformer` (HC-04).
  - **Herramientas de medición:** ningún documento especifica el stack ligero de análisis/métricas **sin Librosa** (p. ej., `numpy`/`scipy`/`soundfile` en Android/Termux) para ejecutar esas comprobaciones.

### HI-04 · Limitación de dominio en metal sinfónico (voces guturales, soprano operística, orquesta densa)
- **Evidencia:** `[DT]` + `[HIP]`.
- **Análisis:** el Maestro (§5) fija *Tristania — Lethean River* y *Epica — The Obsessive Devotion* como referencias auditivas. Los datasets citados (MUSDB18-HQ, Multisong, MoisesDB) carecen de representación suficiente de:
  - Voces guturales (*growls/screams*), cuya energía de banda ancha e inarmonicidad puede ser confundida por modelos de separación/karaoke con **guitarras distorsionadas**.
  - Voces soprano operísticas y coros SATB densos, cuyos formantes y armónicos altos colisionan con **cuerdas, maderas y metales**.
  - En **DeFormer**, los valores publicados en MoisesDB (`piano` 3,11; `strings` 2,36; `keys` 1,89; `pitched_perc` 0,33; `sfx` 0,66 cSDR) son **insuficientes** para respaldar expectativas altas sobre orquestación sinfónica, además de predecir espectrogramas complejos directamente (*sin máscaras*, `docs/deformer.md` de MSST, `44100 Hz`, `2 canales`).

### HI-05 · Frontera operativa difusa entre inferencia remota (MVSEP) y procesamiento local (Android/Termux)
- **Evidencia:** `[DOC]` + `[DT]`.
- **Análisis:** el Maestro (§9, §14) declara resueltas las condiciones de carga, formato estéreo, 44,1 kHz y alineación en Android/Termux. Sin embargo, V3.1 no separa explícitamente dos planos:
  1. **Inferencia de modelos pesados** (`BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT`, `DeFormer` con referencia H100 80 GB): inviable localmente en móvil estándar; depende de servicio remoto (MVSEP) o entorno externo GPU/CPU potente.
  2. **Postprocesamiento, algebra de stems, análisis y fusión ligera** (operaciones en `float32`/`float64`, análisis M/S, bandas, métricas sin Librosa): viable localmente en Android/Termux.
  Esta omisión genera ambigüedad sobre cuotas diarias (`5/día` en 124 bands), dependencia de red/servicio externo, reproducibilidad de versiones en MVSEP y viabilidad real de modelos locales como `SubRoformer` (que sí publica `.gguf` y `coreml`, además de `.safetensors`, pero a 48 kHz).

### HI-06 · Checkpoints existentes dentro de las mismas familias no referenciados
- **Evidencia:** `[DOC]` (verificado en API pública de Hugging Face, **sin ampliar familias**).
- **Hallazgo:** dentro de las familias **ya incluidas** en el proyecto (Roformer/BS/Mel-Band), existen repositorios públicos directos de desarrolladores ya citados en V3.1 que no se mapearon con URL ni licencia en §13:
  - `anvuew/karaoke_bs_roformer` (licencia `gpl-3.0`, README cita *"dataset by becruily"*).
  - Familia `becruily` en HF: `becruily/mel-band-roformer-vocals`, `becruily/mel-band-roformer-instrumental`, `becruily/mel-band-roformer-karaoke`, `becruily/bs-roformer-karaoke`, `becruily/mel-band-roformer-guitar`, `becruily/mel-band-roformer-invert-clean` (utilidad directa si se estudia *invert clean* y guitarra sin añadir nuevas familias).
  - `Sucial/Dereverb-Echo_Mel_Band_Roformer/resolve/main/dereverb-echo_mel_band_roformer_sdr_10.0169.ckpt` (referenciado directamente desde `docs/pretrained_models.md` de MSST).
  *(Nota: solo se documenta su existencia; no se recomienda añadirlos sin evaluación ni se cambia la selección actual.)*

---

## 4. HALLAZGOS MENORES

- **HM-01 · Etiqueta `[HD]` no definida en §0 de V3.1:** la leyenda de §0 define `[DOC]`, `[RP]`, `[DEV]`, `[3RD]`, `[USER]`, `[DT]`, `[HIP]`, `[NC]` y `[TEST]`, pero §3.1, §4, §10 y §13 usan ampliamente `[HD]` ("hecho documentado") sin incluirlo en §0.
- **HM-02 · Inconsistencia cronológica en `REGISTRO_DE_CAMBIOS_V3.1.md`:** Ronda 1 figura `19-12-2026`, Ronda 2 figura `20-12-2026` y Ronda 3 figura `19-12-2026` (diferencia de zona horaria/redacción que conviene aclarar).
- **HM-03 · Licencia de `starrytong/SCNet` marcada como `DESCONOCIDO`:** la API oficial de GitHub reporta licencia **`MIT`** para el repositorio `starrytong/SCNet` (mantener `DESCONOCIDO` para checkpoints comunitarios reempaquetados en MVSEP).
- **HM-04 · Preguntas de §14 (`NO LOCALIZADAS`):** siguen sin recuperarse; se recomienda registrarlas formalmente como cerradas/sustituidas o aportar el texto original si Will/Cris lo conservan.
- **HM-05 · Riesgo de términos de licencia incompatibles en caso de uso futuro comercial/redistribución:** conviven `MIT` (`HT-Demucs`, `SubRoformer`, repo `SCNet`), `GPL-3.0` (`anvuew`), `CC-BY-NC-SA 4.0` (`Sucial`) y `CC-BY-NC 4.0` (`DeFormer`). Para investigación privada no bloquea, pero debe mantenerse registrado en caso de distribución futura.
- **HM-06 · Confirmación de `mvsep.com/en/algorithms`:** en consulta read-only de la página estática aparecen `Karaoke`, `Choir`, `SATB Choir`, `Sub Roformer`, `PolarFormer`, `SCNet XL` y `Ensemble`, mientras términos como `Reverb Removal`, `Aspiration`, `Clean Inverted` o `DeEffect` no aparecieron en el volcado estático HTML (posible carga dinámica JS o subpágina separada; no se concluye ausencia, sino no verificación en HTML estático `[NC]`).

---

## 5. EVALUACIÓN DE LOS OBJETIVOS SONOROS (§3 del encargo)

### 5.1 SDV — Preservación y naturalidad vocal
| Atributo | Cobertura de las familias actuales | Procesos que podrían degradarlo | Nivel de riesgo |
|---|---|---|---|
| Timbre y carácter vocal original | Alta potencia nominal (`BS-RoFormer`, `Mel-Band` `[RP]`) | Modelos de dereverb agresivos, pérdida de armónicos medios/altos, *bleedless* extremo | Medio-Alto |
| Respiraciones, articulaciones y consonantes | No medido en ningún benchmark citado `[NC]` | *Gating* implícito, cuantización de 16 bits en pasajes suaves, eliminación de ruido/aspiraciones | **Alto** |
| Matices dinámicos y expresión | Observación cualitativa en `Mel-Band` (`"loudness más consistente"` — ¡ojo!) | **Alerta:** *"loudness más consistente"* puede significar **compresión perceptual no deseada** de la dinámica expresiva (`[DT]`) | Medio-Alto |
| Coros y voces secundarias | Comprometido por `Sucial`/`anvuew` y por conflicto con `Karaoke` (HC-02) | `Sucial` retira la mayoría de armonías `[DOC]`; `anvuew` 19.1729/18.8050 retira parte `[DOC]` | **Crítico** |
| Reverberación original y colas | Hipótesis de reinyección vía `dry/other` (H2) `[HIP]` | Reinyectar un `other` contaminado con coros/cuerdas o desfasado; `anvuew_room` limitado a reverb mono convolucional | **Alto** |
| Ambiente, profundidad y espacialidad estéreo | No evaluado en benchmarks citados `[NC]` | **Colapso mono** de `anvuew` `[DOC]` | **Crítico** |
| Información independiente L/R | No garantizado ni medido en ninguno de los checkpoints revisados `[NC]` | Tratamientos mono o *mid-only*; selección inconsistente por canal | **Crítico** |

### 5.2 SDI — Instrumental limpia sin destrucción
| Atributo | Cobertura de las familias actuales | Riesgo de daño colateral | Nivel de riesgo |
|---|---|---|---|
| Cuerpo y timbre instrumental | `SCNet` (subbandas con compresión diferenciada en graves) y `HT-Demucs FT` (híbrido tiempo-frecuencia) `[RP]` | `Mel-Band` empeora el bajo `[RP]`; `SubRoformer` tiene bajo débil (9,18 dB) `[RP]` | Medio |
| Ataques y transitorios | Hipótesis favorable para `HT-Demucs FT` y resta de fase `[DT/HIP]` | Pre-ringing de máscaras espectrales, artefactos de *vocal subtraction* en sibilantes/platos | Medio-Alto |
| Colas y reverberaciones instrumentales | No diferenciadas de la reverb vocal en ninguna base actual `[NC]` | Aplicar dereverb agresivo post-SDI destruye la sala de batería, cuerdas y guitarras | **Alto** |
| Espacialidad y separación estéreo | Sin métricas estéreo en V3.1 `[NC]` | Procesamientos mono en dereverb o cambios abruptos de modelo entre segmentos | **Alto** |
| Bajo, batería, guitarras, teclados y otros | Cobertura parcial por especialistas (`SCNet` bajo/piano, `SubRoformer` batería, `MDX23C` guitarras) | Cuerdas/teclados/guitarras medias colisionan espectralmente con voz y soprano; guturales colisionan con guitarras distorsionadas | **Alto** |

### 5.3 Estrategias para futuros stems instrumentales (C1 / C2 / C3 / propuesta C4)
- **C1 (desde SDI sin limpieza adicional):** evita colisión con voz principal si SDI es bueno, pero propaga irreversibles de SDI y **es ambigua respecto a los coros** si SDI usa `Karaoke` (HC-02).
- **C2 (desde Mix original independientemente de SDI):** preserva intactos cuerpo/transitorios/espacialidad al entrar al extractor (hipótesis inicial, no ganadora), pero obliga a cada extractor a resolver voz + coros + orquesta por sí solo.
- **C3 (limpiar SDI y extraer desde SDI procesado):** solo justificable si la voz residual en SDI degrada de forma medible al extractor; añade mayor riesgo de **pérdida irreversible acumulativa** en guitarras medias, cuerdas y colas.
- **C4 (propuesta adicional — enrutamiento híbrido por familia de instrumento):** permite evaluar en H4 si instrumentos de baja colisión vocal (bajo/batería) rinden mejor desde el **Mix original** mientras instrumentos de banda vocal (guitarras medias, piano/cuerdas) se contrastan entre **SDI** y **Mix** (siempre sin declararla ganadora antes de probarla).
- **Nota sobre cascadas:** cada etapa adicional tiene tres efectos posibles (acumulación de degradación, atenuación parcial de un residuo o pérdida irreversible no recuperable). No debe aprobarse profundidad >1 sin evidencia auditiva neta.

---

## 6. EVALUACIÓN DE LAS FAMILIAS Y CHECKPOINTS (§4 del encargo)

| Candidato | 1. ¿Función fundada? | 2. ¿Solapamiento? | 3. ¿Arq. vs checkpoint? | 4. ¿Checkpoints relevantes no considerados? | 5. Limitaciones para metal sinfónico | 6. ¿Justifica su complejidad? |
|---|---|---|---|---|---|---|
| **BS-RoFormer (bases)** | Sí (ancla/base SDV-SDI) | Con Mel-Band/Polar/Sub (mismo tronco) | Mix de catálogo MVSEP vs paper original | `becruily/bs-roformer-karaoke`, `anvuew/karaoke_bs_roformer` | Cuota 5/día en 124 bands; correlación con familia Roformer | Sí (referencia base) |
| **Mel-Band RoFormer** | Sí (observador vocal prioritario) | Alto con BS-RoFormer (mismo tronco) | **Sí:** `+0,43/+0,58` es del paper, no de `gabox`/`becruily` | `becruily/mel-band-roformer-vocals`, `-karaoke`, `-invert-clean` | Bajo peor `[RP]`; *"loudness más consistente"* puede comprimir dinámica | Sí, como observador único acotado |
| **SCNet** | Sí (nivel 1 distinto, candidato multifunción) | Medio con HT-Demucs en bajo | **Sí:** tareas distintas = checkpoints distintos | Verificar licencia MIT del repo vs MVSEP | Sin métricas en metal sinfónico; **no** mezclar `18,64` de BS-RoFormer | Sí, por contraste arquitectónico real |
| **HT-Demucs FT** | Sí (observador instrumental prioritario) | Bajo (único híbrido tiempo-frecuencia) | Correcto (`htdemucs_ft`), pero citar **`arXiv:2211.08553`** | Evaluar límites de `htdemucs_6s` si se miran guitarras/piano | Segmento máx. 7,8 s; peor voz que Roformer; fase/transitorios son `[HIP]` | Sí, mejor contraste nivel 1 en SDI |
| **MDX23C** | Parcial (reevaluable guitarras) | Con HT-Demucs/Roformer `other` | Distinguir `MDX23` (ensamble) de `MDX23C` (red) | URLs de reverb `aufr33`/`jarredou` `[NC]` | Sin ventaja vocal publicada | Solo si falla `other` en guitarras |
| **PolarFormer** | Débil actualmente (hipótesis de colas `[HIP]`) | Alto con BS-RoFormer (solo cambia RoPE→PoPE) | Release v1.0.20 (`float16`) vs catálogo MVSEP | — | PoPE validado en autorregresión, no en separación; cuota `[NC]` | No hoy; mantener **condicionado** |
| **SubRoformer** | Sí en batería (`10,60` > `9,66` `[RP]`) | Tronco axial tiempo-banda (Roformer) | **Sí:** `base` (GEGLU) ≠ `perceptual` (SiLU); MVSEP community `[NC]` | Checkpoints `.gguf`/CoreML en HF (no probados en Android) | **48 kHz nativo** (requiere remuestreo vs 44,1 kHz); bajo débil (9,18 dB) | Reserva razonable (no prioritario) |
| **DeFormer** | Conceptual (horizonte 12 stems) | No (único latente sin máscaras, 12 stems) | 4 checkpoints HF verificados | — | MoisesDB bajo en cuerdas (2,36)/piano (3,11)/keys (1,89); ref. H100; `CC-BY-NC 4.0`; formulario `extra_gated_fields` | No operativo hoy; mantener horizonte |
| **dry/other y dereverb (`Sucial`/`anvuew`)** | Sí como observador experimental (H2), no como "reverb pura" | Solapan parcialmente con *Reverb Removal* base | **Sí:** `anvuew` `19.1729`/`18.8050` (bug alineación) ≠ `mono_20.4029` | `dereverb-echo_mel_band_roformer_sdr_10.0169.ckpt` (MSST docs); `anvuew_v2_mt_3`/`sucial_mt_4` sin mapear | **Colapso mono (`anvuew`)**; retirada de armonías (`Sucial` y `anvuew` bug); no separan reverb vocal de instrumental | Solo como observador acotado H2 |
| **Checkpoints de coros/SATB/backings** | Sí (única herramienta dirigida a coros) | Con `Karaoke` (decisión HC-02 pendiente) | Sin checkpoints individuales verificados fuera de catálogo MVSEP `[NC]` | — | Etapa adicional con riesgo de dañar orquesta/cuerdas en metal sinfónico | Condicionado a definir política de coros |
| **Bases MVSEP Reverb Removal y Karaoke** | Sí (bases establecidas por dirección) | **Conflicto semántico en coros (HC-02)** | Sin trazabilidad directa de checkpoint interno MVSEP (`[NC]`) | — | Dependencia de servicio externo y cuotas; mapeo de 5 stems de §16 no documentado | Sí (decisiones vigentes respetadas) |

*Nota sobre búsqueda de nuevas familias:* **no se recomienda añadir nuevas familias arquitectónicas** en esta etapa. El conjunto actual ya cubre cuatro núcleos realmente distintos (Roformer multi-banda, SCNet disperso-convolucional, HT-Demucs híbrido tiempo-frecuencia, MDX23C convolucional denso) más un horizonte latente (DeFormer). Añadir más modelos hoy solo aumentaría complejidad y deuda de validación.

---

## 7. EVALUACIÓN DE LA ESTRATEGIA DE COMBINACIÓN (§5 del encargo)

1. **Bases frente a observadores:** la distinción conceptual es correcta y evita acumulación ciega. Sin embargo, el **protocolo operativo de un "observador"** no está definido: ¿el observador solo señala zonas de desacuerdo para escucha humana, o tiene permiso para sustituir/fusionar audio?
2. **Sustitución vs. fusión:** la **sustitución por stem completo** (elegir un modelo por rol) es de menor riesgo de fase que la **fusión/promediado espectral o temporal** entre modelos con distintos entrenamientos y ventanas. V3.1 advierte contra asumir independencia, pero aún no fija prohibición de promediar stems no alineados en fase.
3. **Selección por segmentos:** cambiar entre `Karaoke` y `HT-Demucs FT` segmento a segmento (H3) introduce riesgo de **saltos bruscos de timbre, volumen de sala y discontinuidades de fase** en las fronteras. Exige *crossfade* con alineación muestral y verificación de que ambos stems representen el mismo objetivo (con o sin coros).
4. **Fusión por canal estéreo (L/R o M/S):** no está diseñada ni evaluada en V3.1. Procesar L y R independientemente o aplicar una máscara *Mid-only* puede desplazar la imagen estéreo o destruir reverberación lateral; **debe tratarse como hipótesis con riesgo alto** si se llegara a proponer, verificando siempre correlación de fase L/R.
5. **Reinyectar residuos (H2):** solo es seguro si el residuo se inspecciona primero en **ganancia, alineación, banda y M/S**. No debe asumirse que `other = reverb`.
6. **Reverberación vocal vs. reverberación instrumental:** **ningún modelo auditado separa de forma verificada "reverb vocal" de "reverb instrumental" cuando comparten sala o envío global.** Debe declararse explícitamente como limitación física/técnica del problema.
7. **Conflictos de fase, alineación y contenido entre modelos:** aunque el Maestro (§14) declara resuelta la preparación/alineación en el flujo habitual del usuario, el propio Maestro (§14.2 línea 574) advierte que **no se presume correspondencia automática entre modelos diferentes**; en una futura fusión o resta inter-modelo siguen siendo obligatorios el test de nulidad/fase y la verificación de retardo relativo.

---

## 8. EVALUACIÓN DEL RESIDUAL Y LA RECONSTRUCCIÓN (§6 del encargo)

Sobre `Mix = SDV + SDI + R`, donde `R = Mix - (SDV + SDI)`:

1. **Separación obligatoria entre `R_intra` y `R_inter`:**
   - **`R_intra`:** calculado dentro de una misma ejecución coherente (mismo modelo/pipeline). Refleja pérdidas y errores internos de esa separación.
   - **`R_inter`:** calculado cuando `SDV` viene de *Reverb Removal* y `SDI` de *Karaoke*. Puede incluir **duplicación de coros, cancelaciones de fase y diferencias de nivel** entre dos algoritmos independientes. No debe interpretarse como "lo que falta en el Mix".
2. **Taxonomía diagnóstica necesaria para `R` antes de decidir su uso:**
   - Energía relativa global (RMS/pico) y por bandas (sub `<120 Hz`, bajo-medio `120–400 Hz`, banda vocal `400 Hz–4 kHz`, presencia/sibilancia `4–10 kHz`, aire `>10 kHz`).
   - Descomposición **Mid/Side** (detectar si `R` concentra información estéreo lateral —coros/colas/guitarras panoramizadas— o centro —lead/bombo/bajo).
   - Detección de **doble asignación** (correlación cruzada local `SDV`↔`SDI` en ventanas cortas: si ambos tienen la misma voz/coro, el residual puede mostrar cancelación).
   - Escucha crítica de muestras de `R` para distinguir **información musical útil** (respiraciones, ataques, colas) frente a **artefactos** (*musical noise*, *watery artifacts*).
3. **Principio confirmado:** se ratifica la directriz del Maestro (§4): **nunca forzar `R → 0` ni una reconstrucción matemática exacta** si ello degrada la naturalidad vocal o la integridad instrumental.

---

## 9. EVALUACIÓN DE LAS HIPÓTESIS Y DE P1 (§7 del encargo)

| Hipótesis | ¿Comprobable hoy? | Defecto principal detectado | Ajuste mínimo necesario |
|---|---|---|---|
| **H1** (Mel-Band vs base SDV) | Parcialmente | Sin tamaño de ventana, umbral de discrepancia ni distinción entre mejora vs artefacto | Fijar ventanas, análisis de energía/M-S sin Librosa y PVA ciega igualada en sonoridad (*loudness*) |
| **H2** (reinyección de `dry/other`) | No (incompleta) | Ignora armonías/residuos en `other`, riesgo de colapso mono (`anvuew`) y cancelación de fase | Especificar checkpoint exacto (ej. distinguir `mono_20.4029` vs `19.1729` vs `Sucial`), añadir escucha de `other` aislado y prueba de fase L/R |
| **H3** (`HT-Demucs FT` vs `Karaoke`) | Parcialmente | Compara modelos con salidas semánticamente distintas; omite límite de 7,8 s de `htdemucs_ft` y riesgo de saltos en frontera | Alinear objetivo de comparación (con o sin coros) y restringir inicialmente a diagnóstico por segmento, no fusión automática |
| **H4** (C1 vs C2; C3 adicional) | Parcialmente | Ambigüedad sobre propiedad de coros (HC-02); falta `C4` (híbrido por instrumento); no controla remuestreo 48↔44,1 kHz de `SubRoformer` | Resolver política de coros, añadir `C4` como alternativa evaluable y fijar protocolo idéntico de *sample rate* y sonoridad |

**Riesgos de sesgo en la selección de segmentos:**
- Elegir solo segmentos con voz solista limpia oculta el fallo real en **coros densos, guturales, finales con reverb y transitorios de batería**. Se recomienda un conjunto mínimo estratificado sobre *Lethean River* y *The Obsessive Devotion* (1) voz suave/respiraciones, (2) voz con cola de reverb, (3) voz principal + coros/orquesta densa, (4) guturales + guitarras distorsionadas (si aplica), (5) pasaje instrumental con ataques/transitorios.

**Estado de P1:** **NO APROBADA.** No se autoriza su implementación ni ejecución.

---

## 10. VIABILIDAD TÉCNICA Y COMPLEJIDAD (§8 del encargo)

*Se respetan las condiciones operativas ya resueltas en el Maestro (§14): estéreo, 44,1 kHz, preparación/carga/alineación verificadas por el usuario en Android/Termux. No se reabren esas comprobaciones.*

- **Separación de planos de ejecución:** Android/Termux es plenamente viable para análisis ligero, operaciones algebraicas en flotante (`float32`/`float64`), descomposición M/S, RMS por bandas y gestión de resultados (**sin Librosa**). En cambio, la **inferencia de modelos pesados** (`BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT`, `DeFormer` con referencia H100 80 GB) **no debe asumirse ejecutable localmente en móvil**; hoy depende de servicios remotos (MVSEP) o hardware externo.
- **Cuotas y reproducibilidad en MVSEP:** la cuota de `5/día` en `124 bands` y la opacidad de los checkpoints internos de MVSEP (`[NC]`) limitan la repetibilidad a largo plazo si los algoritmos del servicio se actualizan silenciosamente. Conviene registrar fecha, nombre exacto de opción/algoritmo y configuración de cada salida generada.
- **SubRoformer y formatos locales:** aunque `archimickey/SubRoformer` publica variantes `.safetensors` (`fp16`), `.gguf` (`f16`/`q8_0`) y CoreML, **su ejecución en Android/Termux ARM64 no está probada (`[NC]`)** y opera a **48 kHz**.
- **Dependencias:** se excluye **Librosa** de forma absoluta. Cualquier futura herramienta de análisis/métricas deberá apoyarse en alternativas ligeras compatibles con Termux (p. ej. `numpy`, `scipy`, `soundfile`).
- **Licencias y acceso:** `DeFormer` (`CC-BY-NC 4.0`, formulario `extra_gated_fields`, bloqueo en servidor no probado por descarga), `Sucial` (`CC-BY-NC-SA 4.0`), `anvuew` (`GPL-3.0`), `SubRoformer` (`MIT`), `HT-Demucs` (`MIT`), `SCNet` repo (`MIT`). Ninguna bloquea investigación privada no comercial, pero deben mantenerse registradas.

---

## 11. FUENTES Y REFERENCIAS VERIFICADAS EN ESTA AUDITORÍA

- `arXiv:2309.02612` — *Music Source Separation with Band-Split RoPE Transformer* (`[RP]`, título verificado HTTP 200).
- `arXiv:2310.01809` — *Mel-Band RoFormer for Music Source Separation* (`[RP]`, título verificado HTTP 200).
- `arXiv:2611.08130` — *SubRoformer: Subband Time-Domain Representation for Music Source Separation* (`[RP]`, título verificado HTTP 200).
- `arXiv:2401.13276` — *SCNet: Sparse Compression Network for Music Source Separation* (`[RP]`, título verificado HTTP 200).
- `arXiv:2211.08553` — *Hybrid Transformers for Music Source Separation* (**ID correcto de HT-Demucs**, `[RP]`, verificado HTTP 200). *Contrastado contra `arXiv:2211.00541` ("Logic-Based Explainability in Machine Learning", cita errónea detectada).*
- `arXiv:2305.07489` — *Benchmarks and leaderboards for sound demixing tasks* (`[RP]`, título verificado HTTP 200).
- `arXiv:2509.10534` — *Decoupling the "What" and "Where" With Polar Coordinate Positional Embeddings* (`[RP]`, título verificado HTTP 200).
- `arXiv:2612.27220` — *DeFormer: Latent-Based Music Source Separation Beyond Four Stems* (`[RP]`, título verificado HTTP 200).
- `https://github.com/facebookresearch/demucs` (`README.md`: límite máx. de segmento **7,8 s** en HT-Demucs, salida estéreo **44,1 kHz**, licencia MIT) (`[DOC]`).
- `https://github.com/ArchiMickey/SubRoformer` y `docs/checkpoints.md` (salida **48 kHz**, `GEGLU` vs `SiLU`, licencia MIT) y `https://huggingface.co/archimickey/SubRoformer` (`[DOC]`).
- `https://github.com/starrytong/SCNet` (API GitHub: licencia **`MIT`**) (`[DOC]`).
- `https://github.com/facebookresearch/DeFormer` (README + `LICENSE`: **CC-BY-NC 4.0**, referencia **NVIDIA H100 80GB**; API GitHub `NOASSERTION`) y `https://huggingface.co/facebook/DeFormer` (`extra_gated_fields`, API `gated: false`, no probado por descarga) (`[DOC/NC]`).
- `https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/main/docs/deformer.md` (`No masks`, espectrogramas complejos, `44100 Hz`, `2 canales`) (`[DOC]`).
- `https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/main/docs/pretrained_models.md` (SCNet releases v1.0.9–v1.0.17, PolarFormer v1.0.20, `dereverb-echo_mel_band_roformer_sdr_10.0169.ckpt`, `dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt`) (`[DOC]`).
- `https://huggingface.co/Sucial/Dereverb-Echo_Mel_Band_Roformer` (`cc-by-nc-sa-4.0`, cita literal sobre retirada de la mayoría de armonías) (`[DOC]`).
- `https://huggingface.co/anvuew/dereverb_mel_band_roformer` (`gpl-3.0`, entrenamiento **mono**, bug de alineación en `19.1729`/`18.8050`, corregido en `mono_20.4029`) y `https://huggingface.co/anvuew/dereverb_room` (`gpl-3.0`, mono convolucional) (`[DOC]`).
- `https://huggingface.co/anvuew/karaoke_bs_roformer` (`gpl-3.0`, dataset by `becruily`) y listado público de modelos `becruily` en Hugging Face (`[DOC]`).
- `https://mvsep.com/en/algorithms` (solo evidencia de catálogo estático; **no** prueba ejecución individual) (`[DOC/NC]`).

---

## 12. CONCLUSIONES

1. **Veredicto final:** **2. APTO CON CORRECCIONES DOCUMENTALES.**
2. No es necesario rehacer la investigación ni ampliar el número de familias arquitectónicas. Las decisiones técnicas vigentes (§11 del encargo) permanecen intactas y siguen siendo razonables como punto de partida.
3. Antes de cerrar la fase documental, aprobar P1 o construir el motor, deben resolverse las correcciones delimitadas de la **Categoría A** detalladas en `PROPUESTA_OPTIMIZACION_DOCUMENTAL_SDV_SDI_V1.md` (en particular: corrección de `arXiv:2211.08553`, limpieza de §6.4/§6.5, política explícita de propiedad de coros/backings, advertencia de colapso mono en `anvuew`, nota de remuestreo 48↔44,1 kHz en `SubRoformer`, separación `R_intra`/`R_inter`, inclusión conceptual de C4 y operacionalización de H1–H4 sin Librosa).
4. **No se autoriza la construcción del motor ni se aprueba P1.** Quedo detenido a la espera de la auditoría independiente de Cris y la decisión final de Will.
