# Informe de Integración y Selección de Consensos Adaptativos SDV-SDI (V1.0)

- **Proyecto:** `Project-Alice-SDV-SDI`
- **Responsable de dirección técnica:** Cris
- **Responsable del proyecto (autoridad final):** Will
- **Destinatario previsto (previa revisión de Cris):** CodeRabbit
- **Elaboración:** Gemini AI / Antigravity (integración técnica de las investigaciones independientes de Alice y Gemini)
- **Versión:** `V1.0`
- **Estado:** **Documento técnico y de diseño para revisión de Cris. NO aprobado. NO autoriza implementación de motores, descargas, inferencias ni pruebas de audio.**
- **Fecha de elaboración:** 2026-12-19 (referencia local del entorno de generación).

---

## 0. Convenciones de evidencia y disciplina documental

Para unificar de forma consistente las etiquetas usadas por Alice (`HD`, `RP`, `DT`, `HIP`, `DES`, `PVA`) y Gemini (`[DOC]`, `[RP]`, `[DT]`, `[HIP]`, `[NC]`), este informe emplea el siguiente esquema único:

| Etiqueta | Significado | Equivalencia Alice / Gemini |
| :--- | :--- | :--- |
| **`[HD]`** | **Hecho documentado:** verificado directamente en fuente primaria, repositorio oficial o documentación interna del proyecto. | `HD` / `[DOC]` |
| **`[RP]`** | **Resultado publicado:** métrica o hallazgo reportado por autores o terceros en literatura revisada o preprints, no reproducido en este proyecto. | `RP` / `[RP]` |
| **`[DT]`** | **Deducción técnica:** inferencia lógica derivada de principios matemáticos, DSP o teoría estadística estándar. | `DT` / `[DT]` |
| **`[HIP]`** | **Hipótesis:** propuesta razonada para estudio o validación posterior, sin evidencia experimental propia. | `HIP` / `[HIP]` |
| **`[DES]`** | **Desconocido / no comprobado:** sin evidencia suficiente verificable en las fuentes disponibles. | `DES` / `[NC]` |
| **`[PVA]`** | **Pendiente de validación auditiva:** requiere evaluación perceptual humana controlada en el proyecto. | `PVA` / (implícito en `[HIP]`) |

**Reglas estrictas de este documento:**

- **No se inventan umbrales, pesos, porcentajes, resultados acústicos ni ganadores.** Donde un futuro diseño o experimento requiera parámetros ajustables, se utilizan identificadores simbólicos (p. ej., $\theta_{\gamma}$, $\theta_{\phi}$, $\tau_{\max}$, $\theta_{D}$, $\delta_{\text{Huber}}$) marcados como `[DES]`/`[PVA]`.
- **Exclusión absoluta de `librosa`:** no se recomienda, presupone ni utiliza como dependencia en ningún módulo `[HD]`.
- **Independencia conceptual preservada:** no se importan los «seis consensos», nomenclaturas ni fórmulas de `SDV-SDI_SGM` ni de `MQR` `[HD]`.
- **Decisiones base preservadas del proyecto `[HD]`:**
  - Base **SDV**: *MVSEP Reverb Removal*.
  - Base **SDI**: *MVSEP Karaoke*.
  - Familias observadoras documentadas: *Mel-Band RoFormer* (vocal) y *HT-Demucs FT* (instrumental).
  - Audio objetivo del proyecto: estéreo, 44,1 kHz.

---

## 1. Objetivo y alcance

Este informe integra de manera crítica y selectiva las dos investigaciones independientes realizadas para `Project-Alice-SDV-SDI`:

- La **investigación de Alice** (rama `Project-Alice`, commit `c45be88c800ad9ef2f9726795a28caa8c006f306`).
- La **investigación de Gemini** (rama `main`, commit `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`).

El objetivo **no** es acumular todos los algoritmos mencionados en ambos trabajos ni imponer una cadena obligatoria que se ejecute sobre cada canción. El resultado es una **caja de herramientas modular y adaptativa**, con criterios explícitos de activación, rechazo y salvaguarda, para que **CodeRabbit** —una vez Cris revise y apruebe el documento— disponga de definiciones técnicas precisas y no tenga que reinterpretar dos investigaciones separadas ni inventar decisiones arquitectónicas.

### Alcance explícito

- **Incluido:** comparación crítica, selección individual justificada (evaluando `C01`–`C09`), resolución de las seis correcciones técnicas obligatorias (§5.A–F de las instrucciones), regla vinculante de integridad de archivos finales SDV/SDI, clasificación de métodos diferidos/excluidos, arquitectura modular conceptual, orden de diseño y requisitos verificables para CodeRabbit.
- **Excluido:** implementación de motores, modificación de código de producción, descarga de modelos, ejecución de inferencias, procesamiento de canciones, pruebas sintéticas o reales, declaración de ganadores definitivos y modificación de los documentos originales o del archivo maestro de continuidad `[HD]`.

---

## 2. Fuentes utilizadas

### 2.1 Investigación original de Alice (rama `Project-Alice`, HEAD `c45be88c800ad9ef2f9726795a28caa8c006f306`, fecha commit `2026-12-20T05:34:18Z`)

Los cuatro archivos originales fueron descargados y leídos íntegramente desde la rama `Project-Alice` `[HD]`:

1. `INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md` (`43.419 B`) — taxonomía plana `M01`–`M14`, respuestas `Q1`–`Q13`, análisis de compatibilidades y propuesta de prototipo mínimo.
2. `MATRIZ_COMPARATIVA_METODOS_CONSENSO_V1.csv` (`5.817 B`) — evaluación comparativa de `M01`–`M14` con etiquetas por celda.
3. `PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md` (`13.935 B`) — estrategias `SDV-S1..S5`, `SDI-S1..S6`, reglas interpretables `R1`–`R7` e hipótesis `H-A` a `H-E`.
4. `BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md` (`6.487 B`) — registro de referencias y convenciones de rigor.

### 2.2 Investigación original de Gemini (rama `main`, commit `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`)

Los cuatro documentos originales fueron consultados desde `docs/investigacion_consensos_gemini/` `[HD]`:

1. `INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md` (`57.347 B`) — taxonomía de 14 familias matemáticas/arquitectónicas, análisis de 10 indicadores y 3 niveles de adaptación, patologías de fase/transitorios/reverberación y veredicto en 6 puntos.
2. `MATRIZ_METODOS_FUSION_Y_SELECCION_GEMINI_V1.csv` (`7.574 B`) — evaluación comparativa de las 14 familias (`M01`–`M14`).
3. `PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md` (`12.642 B`) — esquema dual asimétrico Nivel 1, verificador WAV/alineamiento, pseudocódigo conceptual y hoja de ruta por etapas.
4. `FUENTES_Y_REFERENCIAS_GEMINI_V1.md` (`12.675 B`) — bibliografía verificada con etiquetas y tabla de exclusiones.

### 2.3 Verificación bibliográfica cruzada (hallazgos detectados sin alterar originales)

Al contrastar directamente las referencias primarias citadas por ambos trabajos, se detectaron **cuatro incidencias documentales** que se corrigen en este informe integrado (los archivos originales permanecen intactos) `[HD]`:

| Fuente original | Error detectado | Corrección verificada en esta integración |
| :--- | :--- | :--- |
| Alice — `BIBLIOGRAFIA` #1 | Cita `arXiv:2410.08055` para *Mel-Band RoFormer*. | `arXiv:2410.08055` corresponde a un capítulo de astrofísica (*Surfaces and Interiors*). El identificador real de *Mel-Band RoFormer* (Wang, Lu y Won, 2023) es **`arXiv:2310.01809`**. |
| Alice — `BIBLIOGRAFIA` #3 | Cita `arXiv:2211.00543` para *HT-Demucs*. | `arXiv:2211.00543` corresponde a *Geo-Information Harvesting from Social Media Data*. El identificador real de *HT-Demucs* (Rouard, Massa y Défossez, 2022/2023) es **`arXiv:2211.08553`**. |
| Alice — `BIBLIOGRAFIA` #6 | Cita `arXiv:2509.13302` para *PolarFormer* (audio). | `arXiv:2509.13302` corresponde a cosmología (*DESI quintessence*). El identificador arXiv real de *PolarFormer* (audio) queda marcado **`[DES]`** en este informe. |
| Alice — `M14` | Agrupa `PESQ`, `PEAQ` y `ViSQOL` bajo «métricas sin referencia». | **Incorrecto:** `PESQ`, `PEAQ` y `ViSQOL` son métricas perceptuales **con referencia completa (*full-reference*)**, no métricas sin referencia (véase §9.4). |

*(Nota: también se ratifican las exclusiones de IDs erróneos ya registradas en Gemini V1: `arXiv:2410.22350` no es TUSS sino diarización audiovisual —el ID real de TUSS es `arXiv:2410.23987`— y `arXiv:2010.02502` es DDIM.)*

### 2.4 Documentos rectores del proyecto consultados por contexto

- `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` — intacto; decisiones base preservadas.
- `docs/auditoria/correcciones/CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.2.md` y `PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.1.md` — intactos; aclaran *SubRoformer* (CLI oficial documenta salida de 48 kHz; Will observó exportaciones de 44,1 kHz en su flujo; causa e *internal rate* `[DES]`) y la precaución sobre `anvuew/dereverb_mel_band_roformer` (sin atribuir capacidades entre *checkpoints* no verificados).

---

## 3. Criterios de selección

Ningún método fue seleccionado por elegancia matemática ni por aparecer en ambas investigaciones. Cada candidato se evaluó frente a los nueve criterios exigidos por la dirección técnica:

1. **Utilidad real ante canciones heterogéneas:** ¿resuelve diferencias acústicas reales entre pistas (voz seca vs. reverberante, arreglos ligeros vs. densos, coros, percusión compleja)?
2. **Capacidad de selección contextual:** ¿permite elegir modelo o estrategia según características de la mezcla sin aplicar una técnica ciega universal?
3. **Seguridad técnica de combinación:** ¿define condiciones verificables bajo las cuales combinar es seguro —y una ruta clara para *no* combinar?
4. **Compatibilidad de fase, polaridad, alineación y representación:** ¿evita cancelación destructiva, filtrado de peine, incompatibilidad semántica y errores de escala o resolución TF?
5. **Conservación perceptual diferenciada:** ¿protege naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación y espacialidad en SDV; y cuerpo, ataques, transitorios, colas instrumentales y estéreo en SDI?
6. **Riesgo de artefactos:** ¿qué fallos puede introducir (burbujeo/*musical noise*, bombeo tímbrico, *smearing* de transitorios, voces fantasma, amputación de colas)?
7. **Complejidad de implementación y coste operativo:** ¿es realizable sin entrenamiento masivo ni acceso a pesos internos de cajas negras remotas (MVSEP), y compatible con análisis ligero local sin `librosa`?
8. **Necesidad y viabilidad de validación perceptual:** ¿permite auditoría humana clara y trazable (`[PVA]`) sin delegar en métricas automáticas engañosas?
9. **Asimetría SDV/SDI:** ¿admite criterios, políticas y *fallbacks* distintos para cada rama sin sacrificar una para beneficiar a la otra?

---

## 4. Comparación crítica de las dos investigaciones

### 4.1 Mapeo de taxonomías (Alice `M01`–`M14` vs. Gemini `M01`–`M14`)

Las numeraciones coinciden en tamaño (14) de forma casual; **no** comparten índices ni enfoque. La tabla siguiente cruza ambas taxonomías con las líneas prioritarias `C01`–`C09`:

| Concepto / Línea | Alice (`Project-Alice`) | Gemini (`main`) | Convergencia / Diferencia clave |
| :--- | :--- | :--- | :--- |
| Línea base sin combinación | `M01` (`SDV-S1`, `SDI-S1`) | Implícita como *fallback* base en `PROPUESTA` | **Plena convergencia:** la base directa es obligatoria como referencia y *fallback*. |
| Selección por reglas / DCS-DES (`C01`) | `M02` (reglas acústicas interpretables) | `M06` (DCS/DES) + `M07` (*soft gating*) | **Complementarias:** Alice aporta reglas `R1`–`R7` auditables; Gemini aporta el marco formal DCS/DES y la distinción entre *training-free* vs. calibrado. |
| Selección aprendida | `M03` (clasificador ligero) + `M13` (MoE) | `M08` (MoE *top-k*) | **Plena convergencia:** ambas la **difieren** por falta de corpus etiquetado y ausencia de acceso interno en MVSEP. |
| Ponderación adaptativa / *soft gating* (`C09`) | Parcialmente implícita en `M02` + patrón líder-mayoría MVSEP (`M04`) | `M07` (*soft gating* interpretable) | **Aporte de Gemini**, integrado con la disciplina de interpretabilidad de Alice (`M02`). |
| Promedio de formas de onda (`avg_wave`) | `M04(b)` — **descartado** como fusión primaria | `M01` — propuesto como *baseline* si $\gamma$ es alta | **DIVERGENCIA REAL (resuelta en §4.2 y §7):** no debe ser mecanismo predeterminado. |
| Fusión espectral / máscaras (`C04`) | `M04(a)` + `M07` (máscaras suaves) | `M02` (`avg_fft`) + `M11` (señal vs. máscara vs. selección) | **Divergencia parcial (resuelta en §5-S07 y §9.2):** válida **solo** si hay compatibilidad semántica, espectral, temporal y de representación. |
| Fusión de potencia / Wiener (`C05`) | `M05` (Wiener como fusión primaria recomendada) | `M04` (MWF marcado inadecuado/prematuro por suma forzada y difusión) | **Divergencia real (resuelta en §5-S08 y §9.3):** ni simplificar Wiener ni imponer MWF completo en etapa inicial. |
| Estimadores robustos (`C06`) | `M06` (mediana/min/max por bin — descartado en SDV) | `M03` (min/max, descartado) + `M05` (mediana, trimmed, Huber, Weiszfeld complejo) | **Aporte clave:** separar los extremos `min`/`max` por bin (riesgosos) de Huber y la mediana geométrica compleja ($M \ge 3$ diversos). |
| Diagnóstico de desacuerdo (`C02`) | `M08` (mapas de acuerdo/desacuerdo) | `M09` (Krogh–Vedelsby / varianza inter-modelo) | **Plena convergencia:** observador puro, nunca votación mayoritaria ni prueba de acierto. |
| Auditoría del residual (`C03`) | `M09` (bandera diagnóstica, sin recuperación auto) | Monitor diagnóstico `R` en `PROPUESTA` | **Plena convergencia:** estrictamente solo lectura, sobre salidas congeladas (§9.7). |
| Adaptación global vs. secciones (`C08`) | `M10` (segmentos) + `M12` (marco híbrido 2 niveles) | `M12` (Nivel 1 global → Nivel 2 secciones → Nivel 3 excluido) | **Plena convergencia:** primero Nivel 1 global; Nivel 2 solo si se justifica; evitar cuadro a cuadro. |
| Multirresolución / fusión entre bandas | `M11` (experimental) | Subvariante multibanda de `M02` | **Plena convergencia:** experimental/diferida como estrategia principal. |
| Asimetría SDV vs. SDI (`C07`) | §2 principios, `Q11`, `SDV-S1..S5`, `SDI-S1..S6` | `M13` (enrutamiento asimétrico independiente) | **Plena convergencia:** pilar estructural obligatorio. |
| Coherencia de fase y *Mid/Side* | Advertencia cualitativa de fase (`Q6`, MVSEP) | `M14` (compuerta $|\gamma_{ab}|$ y *Mid/Side*) | **Hallazgo corregido (§9.1 y §9.5):** la **magnitud** de coherencia $|\gamma_{ab}|$ y la interpretación simple de *Side* eran insuficientes; ambos puntos quedan corregidos aquí. |
| Calibración *post-hoc* | No tratada | `M10` (*Temperature Scaling*, isotónica, *rank*) | Diferida hasta contar con datos de validación perceptual y puntajes calibrables. |
| Métricas automáticas como decisores | `M14` (error de clasificar PESQ/PEAQ/ViSQOL como NR) | Citación de Torcoli (2021) / Cano (2016) / MUSHRA | **Convergencia en veredicto, corrección en clasificación (§9.4).** |

### 4.2 Contradicciones reales y puntos fuertes/ciegos resueltos

1. **Contradicción `avg_wave` (Alice `M04(b)` vs. Gemini `M01`):**
   - Alice señaló correctamente el riesgo de cancelación de fase en producción (citando *phase-corrected instrumental* en MVSEP `[HD]`) `[DT]`.
   - Gemini se apoyó en `ZFTurbo/ensemble.py`, donde `avg_wave` igualó o superó en SDR en los experimentos del autor `[RP]`, pero asumió implícitamente que una magnitud de coherencia alta garantizaba seguridad.
   - **Resolución integrada:** la fusión directa de formas de onda **NO** será el mecanismo predeterminado. Queda clasificada como **opción experimental/condicionada** únicamente cuando se verifiquen simultáneamente compatibilidad semántica, polaridad, retardo, fase relativa (no solo magnitud de coherencia) y estabilidad local TF (§7 y §9.1).

2. **Contradicción sobre Wiener (Alice `M05` vs. Gemini `M04`):**
   - Alice recomendó Wiener como fusión primaria, describiendo de forma simplificada la combinación de espectrogramas de potencia + fase anclada.
   - Gemini advirtió correctamente contra la restricción aditiva forzada ($\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}} = X$), la distorsión de reverberación difusa y la complejidad del MWF completo.
   - **Resolución integrada:** el **Wiener multicanal completo (MWF)** queda **diferido** por complejidad inicial y tensiones con reverberación difusa y residual libre. La **fusión espectral/de potencia con fase coherente** se mantiene como módulo opcional acotado (`S08`), prohibiéndose reducirla a un promedio de potencias con una fase elegida arbitrariamente (§5-S08 y §9.3).

3. **Matiz sobre política asimétrica ante desacuerdo en SDI (Alice `Q11` vs. Gemini §5.3):**
   - Alice formuló: «SDV: conservar ante la duda; SDI: limpiar ante la duda, con salvaguarda de transitorios».
   - Gemini advirtió: «ante desacuerdo alto, **no promediar a ciegas**; degradar al *baseline* seguro o marcar para escucha».
   - **Resolución integrada:** se adopta la **formulación prudente unificada**: *ante desacuerdo alto o evidencia insuficiente, el selector puede rechazar la fusión y conservar un único candidato íntegro*. En SDV, la duda favorece el candidato más conservador respecto a voz, respiraciones y colas; en SDI, favorece reducir contaminación vocal **solo** si existe evidencia compatible de preservación de ataques, transitorios y cuerpo —nunca destruyendo transitorios por un «limpiar a ciegas» `[DT]` `[HIP]`.

4. **Observación valiosa de Alice preservada:**
   - El algoritmo llamado **`Bandit v2`** en MVSEP es un nombre de modelo cinematográfico (habla/música/SFX), **no** un algoritmo de selección tipo *multi-armed bandit* `[HD]`.
   - La familia **`dry/other`** entrega una partición ternaria (`voz seca` vs. `coros + reverb`), **no** `voz total` vs. `instrumental`, lo que impacta directamente la compatibilidad semántica (§9.2) `[RP]`.
   - El coste de cuota y tiempo en **MVSEP** es una restricción operativa real cuando se solicitan $M \ge 3$ separaciones `[HD]`.

5. **Puntos ciegos corregidos en ambas investigaciones:**
   - En Gemini: corregir suficiencia de $|\gamma_{ab}|$ (§9.1), sobre-interpretación de *Side* como reverberación (§9.5), y confianza implícita excesiva en alineamiento/niveles (§9.6).
   - En Alice: corregir los 3 IDs `arXiv` erróneos (§2.3), corregir la clasificación de `PESQ/PEAQ/ViSQOL` (§9.4), y evitar que la descripción simplificada de Wiener se interprete como especificación lista para implementar (§9.3).

---

## 5. Métodos seleccionados y justificación individual (caja de herramientas)

> **Principio operativo:** los **11 elementos seleccionados (`S01`–`S11`)** forman una **caja de herramientas modular**, **NO** una cadena obligatoria. Una canción sencilla puede resolverse con `S01` + observadores (`S04`, `S05`) sin activar ningún módulo de fusión (`S07`, `S08`, `S09`).

### Resumen rápido de la selección

| ID | Método / Módulo | Línea | Tipo | Prioridad | Rol en la caja de herramientas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`S01`** | Línea base directa por objetivo (sin fusión) | Base | Estructural | **P0 (Obligatorio)** | Referencia y *fallback* íntegro siempre disponible. |
| **`S02`** | Selección adaptativa por características + DCS/DES interpretable | `C01` | Decisión | **P1 (Núcleo)** | Enrutamiento explicable por canción (Nivel 1). |
| **`S03`** | Ponderación adaptativa y *soft gating* interpretable | `C09` | Decisión / Pesos | **P2 (Opcional)** | Pesos continuos auditables sin *deep learning*. |
| **`S04`** | Diagnóstico de acuerdo/desacuerdo e incertidumbre | `C02` | Observador | **P0 (Obligatorio)** | Mapa de incertidumbre (no produce audio). |
| **`S05`** | Auditoría diagnóstica del residual `R = Mix - (SDV + SDI)` | `C03` | Observador | **P0 (Obligatorio)** | Control posterior sobre salidas **congeladas**. |
| **`S06`** | Verificación de integridad, alineamiento, fase relativa y *Mid/Side* | §5.A/E/F | Salvaguarda | **P0 (Obligatorio)** | Compuerta previa de compatibilidad física y semántica. |
| **`S07`** | Fusión condicionada mediante máscaras o mapas espectrales compatibles | `C04` | Fusión opcional | **P2 (Opcional)** | Combina decisiones solo bajo compatibilidad demostrada. |
| **`S08`** | Fusión espectral / de potencia con tratamiento coherente de fase (marco acotado) | `C05` | Fusión opcional | **P2 (Experimental controlado)** | Alternativa rigurosa (no MWF completo ni simplificación engañosa). |
| **`S09`** | Estimadores robustos: Huber y mediana geométrica compleja ($M \ge 3$) | `C06` | Fusión opcional | **P2 (Opcional)** | Resistencia a *outlier* aislado con diversidad real. |
| **`S10`** | Arquitectura independiente y asimétrica SDV/SDI | `C07` | Estructural | **P0 (Obligatorio)** | Separa objetivos, criterios y *fallbacks*. |
| **`S11`** | Adaptación global (Nivel 1) con extensión condicionada por secciones (Nivel 2) | `C08` | Gobernanza | **P1 (N1) / P3 (N2)** | Evita conmutaciones innecesarias y cuadro a cuadro. |

---

### `S01` — Línea base directa por objetivo (sin combinación)

- **Identificador:** `S01`
- **Investigación de origen:** Alice `M01` (`SDV-S1`, `SDI-S1`) + Gemini *fallback* base (`PROPUESTA`).
- **Objetivo:** Producir SDV y SDI directamente desde las familias base establecidas sin fusión alguna.
- **Problema que resuelve:** Garantiza una referencia limpia, reproducible y libre de artefactos inducidos por combinación, además de un destino seguro cuando el selector rechaza una fusión.
- **Aplicabilidad a SDV:** Alta. Usa *MVSEP Reverb Removal* intacto `[HD]`.
- **Aplicabilidad a SDI:** Alta. Usa *MVSEP Karaoke* intacto `[HD]`.
- **Entradas y representaciones necesarias:** Salida estéreo original (objetivo 44,1 kHz) del modelo base de cada rama.
- **Condiciones de activación:** Siempre disponible como referencia; activa por defecto cuando solo hay 1 candidato, cuando la canción es simple o cuando cualquier salvaguarda rechaza la fusión.
- **Condiciones de rechazo:** No se rechaza salvo corrupción técnica del archivo de entrada (p. ej., truncamiento o lectura fallida).
- **Riesgos:** Conserva íntegramente los sesgos propios del modelo base (p. ej., atenuación de respiraciones o fugas vocales puntuales) `[DT]`.
- **Dependencias:** Ninguna (solo verificación de integridad de archivo en `S06`).
- **Prioridad:** **P0 — Obligatoria.**
- **Estado de evidencia:** `[HD]` existencia y operación de las bases en MVSEP; `[RP]` referencia comparativa frente a ensambles en MSS (`arXiv:2410.20773`); `[PVA]` calidad perceptual en las canciones del proyecto.

---

### `S02` — Selección adaptativa por características + DCS/DES interpretable (`C01`)

- **Identificador:** `S02`
- **Investigación de origen:** Alice `M02` (reglas `R1`–`R7`) + Gemini `M06` (DCS/DES conceptual) y análisis de 10 indicadores.
- **Objetivo:** Elegir un candidato individual (DCS) o un subconjunto competente (DES) por canción a partir de descriptores físicos y musicales interpretables, sin entrenamiento profundo.
- **Problema que resuelve:** Permite evitar un consenso único universal, reconociendo que canciones con perfiles distintos (voz seca vs. muy reverberante, arreglo ligero vs. denso, coros, percusión crítica, cambios de arreglo) pueden requerir estrategias diferentes.
- **Aplicabilidad a SDV:** Alta. Permite priorizar candidatos conservadores cuando se detecta ambiente largo, coros o voz expresiva `[HIP]`.
- **Aplicabilidad a SDI:** Alta. Permite distinguir mezclas densas con riesgo de fuga vocal frente a mezclas donde los transitorios instrumentales dominan `[HIP]`.
- **Entradas y representaciones necesarias:** Mezcla $X$ y (opcionalmente) estimaciones intermedias en `float32/float64` sin `librosa` (`numpy`, `scipy`, `soundfile`). Descriptores candidatos: densidad instrumental relativa, distribución espectral, indicios de reverberación/colas, indicios de coros/dobles voces, distribución estéreo (*sin confundir Side con reverberación*, §9.5), dinámica/cambios de arreglo y transitorios `[DT]`.
- **Condiciones de activación:** Disponibilidad de $\ge 2$ candidatos semánticamente válidos y descriptores calculables con estabilidad razonable en Nivel 1.
- **Condiciones de rechazo:** Descriptores ambiguos o ruidosos (p. ej., mezcla hipercomprimida que falsea densidad, o *pads*/guitarras sostenidas que falsean estimación ciega de reverberación vocal), o canciones claramente fuera de la cobertura de las reglas diseñadas. Ante rechazo → `S01`.
- **Riesgos:** Sobreajuste de reglas manuales a pocas canciones de referencia; dificultad para distinguir instrumentos espectralmente confundibles con la voz (violonchelo, *lead* de guitarra, oboe, coros sintéticos) sin clasificadores entrenados `[DT]`.
- **Dependencias:** `S06` (integridad y compatibilidad semántica); opcionalmente `S04` (desacuerdo) para auditar la decisión; `S11` (Nivel 1).
- **Prioridad:** **P1 — Núcleo adaptativo inicial (en modo basado en reglas interpretables).** *(La variante DCS/DES aprendida con corpus etiquetado queda **diferida** en §7.)*
- **Estado de evidencia:** `[RP]` Britto, Sabourin y Oliveira (2014) para el marco conceptual DCS/DES; `[RP]` evidencia indirecta de condicionamiento por actividad (`MRX-C`, Petermann et al.) y especialización por dominio/fuente (`hal-02379796`); `[DT]`/`[HIP]` selección por reglas sin entrenamiento; `[DES]` umbrales exactos y eficacia de cada descriptor; `[PVA]`.

---

### `S03` — Ponderación adaptativa y *soft gating* interpretable (`C09`)

- **Identificador:** `S03`
- **Investigación de origen:** Gemini `M07` (*soft gating* interpretable) + patrón documentado de ponderación asimétrica líder/atenuadores de MVSEP en Alice `M04` `[HD]`.
- **Objetivo:** Calcular pesos continuos y auditables $w_m(\mathbf{z}) \ge 0$, $\sum w_m = 1$ entre candidatos compatibles a partir de funciones transparentes de los descriptores $\mathbf{z}$, evitando saltos bruscos de una selección puramente binaria.
- **Problema que resuelve:** En canciones intermedias (ni puramente secas ni puramente ambientales), una asignación graduada y explicable puede ser preferible a conmutaciones rígidas —siempre que la fusión sea segura (`S06`)—.
- **Aplicabilidad a SDV:** Media-Alta como evolución controlada (permite dar mayor peso al modelo base líder y peso moderado a un observador compatible).
- **Aplicabilidad a SDI:** Media-Alta bajo la misma condición de compatibilidad y protección de transitorios.
- **Entradas y representaciones necesarias:** Vector compacto de descriptores $\mathbf{z}$ normalizados, lista de candidatos aprobados por `S06` y forma funcional explícita (p. ej., reglas lineales o *softmax* de temperatura explícita `T`, sin red neuronal oculta).
- **Condiciones de activación:** Solo cuando ya se haya decidido que **sí** es seguro fusionar (superando `S06` y `S04`), existan $\ge 2$ candidatos de calidad comparable y la dirección técnica haya definido o revisado explícitamente la función de ponderación.
- **Condiciones de rechazo:** Cualquier fallo de compatibilidad en `S06`, desacuerdo alto no explicado (`S04`), presencia de un candidato de calidad claramente inferior, o ausencia de justificación auditable para la fórmula de pesos. Ante rechazo → selección discreta (`S02` o `S01`).
- **Riesgos:** Falsa sensación de precisión numérica (inventar pesos sin respaldo auditivo), sobreajuste a pocas pistas y modulación tímbrica si los pesos variaran en el tiempo (por ello inicialmente solo Nivel 1 constante por canción) `[DT]`.
- **Dependencias:** `S02`, `S04`, `S06`.
- **Prioridad:** **P2 — Opcional posterior a `S01`/`S02`.**
- **Estado de evidencia:** `[HD]` existencia en producción de ponderación asimétrica fija líder/atenuadores en MVSEP (BS-RoFormer, SCNet, Mel-Band); `[DT]`/`[HIP]` extensión adaptativa interpretable; `[DES]` valores óptimos de pesos o temperatura; `[PVA]`.

---

### `S04` — Diagnóstico de acuerdo y desacuerdo entre modelos (`C02`)

- **Identificador:** `S04`
- **Investigación de origen:** Alice `M08` + Gemini `M09` (solo componente de varianza/dispersión *training-free*; la incertidumbre heteroscedástica aprendida queda excluida por requerir entrenamiento interno).
- **Objetivo:** Construir mapas y resúmenes de acuerdo/desacuerdo inter-modelo (global y por región/banda **en modo solo observador**) para detectar incertidumbre epistémica, aislar zonas problemáticas y gobernar cuándo *rechazar* una fusión.
- **Problema que resuelve:** Evita promediar a ciegas cuando dos modelos interpretan la mezcla de forma contradictoria (p. ej., uno conserva un coro y otro lo elimina).
- **Aplicabilidad a SDV:** Alta (solo diagnóstico). Señala zonas donde podrían perderse respiraciones, vibrato, coros tenues o colas de reverberación.
- **Aplicabilidad a SDI:** Alta (solo diagnóstico). Señala zonas con posible fuga vocal residual o conflicto con solos instrumentales similares a la voz.
- **Entradas y representaciones necesarias:** Salidas candidatas ya verificadas y alineadas por `S06`, con documentación explícita de su parentesco arquitectónico (para advertir sobre correlación esperada de errores).
- **Condiciones de activación:** Siempre que existan $\ge 2$ candidatos semánticamente comparables para una rama.
- **Condiciones de rechazo:** No genera audio, por lo que no se «rechaza» salvo imposibilidad de comparar candidatos por incompatibilidad semántica grave (`S06`: comparar voz seca con voz reverberante *no* mide incertidumbre de separación, mide diferencia de definición de tarea).
- **Riesgos:** **Trampa crítica — votación mayoritaria y sesgo compartido:** por la descomposición de ambigüedad de Krogh y Vedelsby (1995) `[RP]`, si varios modelos comparten arquitectura o corpus de entrenamiento, pueden coincidir en el mismo error (*falso acuerdo / falsa confianza*). Asimismo, un desacuerdo alto **no indica cuál modelo acierta** `[DT]`.
- **Dependencias:** `S06` (alineamiento y etiquetado semántico/arquitectónico).
- **Prioridad:** **P0 — Obligatoria (observador puro).**
- **Estado de evidencia:** `[RP]` Krogh y Vedelsby (1995); Lakshminarayanan et al. (2017, `arXiv:1612.01474`) para dispersión de ensambles como *proxy* imperfecto de incertidumbre; `[DT]` necesidad de diversidad real; `[DES]` umbrales `θ_D`; `[PVA]`.

---

### `S05` — Auditoría diagnóstica del residual (`C03`)

- **Identificador:** `S05`
- **Investigación de origen:** Alice `M09` + Gemini monitor `R` (`PROPUESTA`).
- **Objetivo:** Evaluar el residual exacto $R = \text{Mix} - (\text{SDV}_{\text{final}} + \text{SDI}_{\text{final}})$ exclusivamente como **instrumento diagnóstico *post-hoc*** sobre las salidas ya congeladas (§9.7).
- **Problema que resuelve:** Permite detectar pérdidas simultáneas anómalas (contenido tonal, respiraciones, colas o transitorios no reclamados por ninguna rama) o duplicaciones/excesos de energía (valores que sugieren retención compartida o inversión de fase) sin necesidad de referencia limpia (*ground truth*).
- **Aplicabilidad a SDV:** Alta (solo alerta). Puede revelar amputación severa de colas o respiraciones que tampoco quedaron en SDI.
- **Aplicabilidad a SDI:** Alta (solo alerta). Puede revelar transitorios o cuerpo instrumental perdidos por ambas ramas.
- **Entradas y representaciones necesarias:** Mezcla original exacta `Mix` y archivos **finales, cerrados y congelados** `SDV` y `SDI` (con verificación de hash/checksum y formato idéntico para la resta).
- **Condiciones de activación:** Obligatorio **después** de cerrar y congelar SDV y SDI en el flujo final.
- **Condiciones de rechazo:** No aplica como fusión; si los formatos o longitudes difieren, registrar `AUDITORIA_RESIDUAL_NO_COMPUTABLE` **sin alterar** SDV ni SDI.
- **Riesgos:** **Prohibición estricta:** el residual mezcla causas legítimas (diferencias de definición entre tareas, reverberación difusa, ruido) y pérdidas reales. **Reintegrarlo automáticamente o modificar SDV/SDI para minimizarlo** destruye la calidad y viola la regla fundamental (§9.7) `[DT]` `[HD]`.
- **Dependencias:** Cierre y congelado inmutable de `SDV` y `SDI`; registro de decisiones (`Módulo 8` en §8).
- **Prioridad:** **P0 — Obligatoria (solo lectura / post-congelado).**
- **Estado de evidencia:** `[HD]`/`[DT]` propiedad algebraica exacta; `[HIP]` utilidad diagnóstica de su energía/estructura por banda y región; `[DES]` umbrales de alerta; `[PVA]`.

---

### `S06` — Verificación de integridad, alineamiento, compatibilidad semántica, fase relativa y *Mid/Side*

- **Identificador:** `S06`
- **Investigación de origen:** Síntesis obligatoria de Gemini `M14` + `PROPUESTA` §3 + Alice `§1.1` / `§4-Q6` + correcciones obligatorias §5.A, §5.B, §5.E y §5.F.
- **Objetivo:** Actuar como compuerta previa (*gate*) que certifica si dos o más candidatos son **física, temporal, espectral, de fase y semánticamente compatibles** antes de permitir cualquier comparación cuantitativa o fusión.
- **Problema que resuelve:** Impide que diferencias ocultas de `sr`, longitud, polaridad, retardo, fase opuesta ($\Delta \phi \approx \pi$) o definición de tarea (seco vs. húmedo; `dry/other` vs. voz total) destruyan el audio al combinarse.
- **Aplicabilidad a SDV:** Alta (protege fase, espacialidad y evita mezclar voz seca con voz reverberante).
- **Aplicabilidad a SDI:** Alta (protege polaridad, ataques estéreo y evita mezclar modelos incompatibles).
- **Entradas y representaciones necesarias:** Cabeceras WAV reales (`sr`, canales, bits, muestras; nunca asumir `sr` por nombre del modelo —recordar caso *SubRoformer* 48 kHz CLI vs. 44,1 kHz observado `[HD]`/`[DES]`—), metadatos semánticos declarados por cada candidato, y análisis por bloques `float32/float64` (sin `librosa`): retardo por correlación cruzada, polaridad, coherencia compleja **incluyendo su ángulo/parte real** ($\arg(\gamma)$, $\text{Re}(\gamma)$) y estabilidad local en tiempo y frecuencia, además de distribución *Mid/Side* como descriptor neutro (sin asumir que *Side* = reverb).
- **Condiciones de activación:** Se ejecuta **siempre** antes de `S02`, `S03`, `S04`, `S07`, `S08` y `S09`.
- **Condiciones de rechazo (bloqueo de fusión):** Disparidad de formato no resuelta en intermedios, *drift* temporal o retardo variable, polaridad opuesta no justificada, fase relativa inestable o cercana a oposición ($\cos(\Delta \phi) \le 0$), incompatibilidad semántica no justificada (seco vs. con reverberación, solo *lead* vs. *lead+backing*, `dry/other` tratado como voz total), o falta de documentación de cualquier transformación intermedia. Ante bloqueo → impedir fusión y derivar a selección discreta (`S02`/`S01`).
- **Riesgos:** **Ningún chequeo de `S06` prueba que los modelos sean correctos ni independientes.** Además, la alineación temporal o la igualación de niveles **no** garantizan compatibilidad espectral ni de fase dependiente de frecuencia `[DT]`.
- **Dependencias:** Ninguna (módulo raíz).
- **Prioridad:** **P0 — Obligatoria.**
- **Estado de evidencia:** `[DT]` matemáticas de coherencia compleja, interferencia destructiva y descomposición *Mid/Side*; `[HD]` discrepancia real documentada de *SubRoformer* y naturaleza ternaria de `dry/other`; `[DES]` umbrales exactos $\theta_{\gamma}, \theta_{\phi}, \tau_{\max}$.

---

### `S07` — Fusión condicionada mediante máscaras o mapas espectrales compatibles (`C04`)

- **Identificador:** `S07`
- **Investigación de origen:** Alice `M07` (máscaras suaves) + Gemini `M11` (análisis de fusión de señales vs. máscaras vs. selección).
- **Objetivo:** Combinar mapas de ganancia o máscaras suaves *intermedias* únicamente cuando provienen de candidatos compatibles en significado, representación y geometría tiempo-frecuencia.
- **Problema que resuelve:** Reduce varianza de la decisión de atenuación/retención en el espacio acotado de máscaras, evitando mezclar directamente formas de onda con fases distintas.
- **Aplicabilidad a SDV:** Media (solo entre candidatos con máscara compatible respecto al mismo objetivo vocal y **respetando colas de reverberación**).
- **Aplicabilidad a SDI:** Media-Alta (entre candidatos instrumentales basados en máscara compatible).
- **Entradas y representaciones necesarias:** Máscaras o mapas de ganancia **compatibles** en:
  1. **Semántica:** mismo objetivo exacto (no mezclar máscara de voz seca con máscara de voz con reverberación).
  2. **Espectral:** misma banda de frecuencias, resolución y banco de filtros (o remapeo justificado y documentado).
  3. **Temporal:** misma longitud de ventana (`n_fft`), *hop*, tipo de ventana y alineación de *frames*.
  4. **Fase:** definición explícita de qué fase se usa en la reconstrucción y justificación de por qué es válida (recordar: heredar la fase de la mezcla original $X$ introduce contaminación de fase en solapamientos densos `[DT]`).
  5. **Representación:** misma convención (máscara real $[0,1]$, *ratio mask* acotada o máscara compleja real/imaginaria — **nunca** mezclar máscaras reales con complejas ni derivar máscaras forzadas de modelos latentes sin máscaras como *DeFormer* `arXiv:2612.27220` `[RP]`).
- **Condiciones de activación:** Todos los requisitos (1)–(5) verificados positivamente en `S06`, y candidatos con desempeño comparable.
- **Condiciones de rechazo:** Modelos que no exponen máscara nativa (o arquitecturas de dominio temporal/latente donde extraer una máscara artificial $\hat{Y}/X$ distorsiona la relación de fase), resoluciones TF incompatibles sin mapeo documentado, discrepancia semántica, o desacuerdo alto en `S04`. Ante rechazo → `S01`/`S02`.
- **Riesgos:** Si se aplica máscara real combinada sobre la mezcla $X$, se hereda la fase mezclada (limitación en coros, guitarras densas y transitorios); además, promediar máscaras ante alta discrepancia atenúa matices tenues (respiraciones y colas) `[DT]`.
- **Dependencias:** `S06`, `S04`.
- **Prioridad:** **P2 — Opcional condicionada.**
- **Estado de evidencia:** `[DT]` propiedades de máscaras TF y limitaciones de fase de mezcla; `[RP]` incompatibilidad conceptual con modelos latentes sin máscaras (`DeFormer`, `arXiv:2612.27220`); `[DES]` acceso real a máscaras nativas de modelos remotos MVSEP (las exportaciones WAV **no** entregan máscaras nativas); `[PVA]`.

---

### `S08` — Fusión espectral o de potencia con tratamiento coherente de fase — marco acotado (`C05`)

- **Identificador:** `S08`
- **Investigación de origen:** Alice `M04(a)` y `M05` + Gemini `M02` (STFT compleja/polar) y `M04` (crítica al MWF rígido).
- **Objetivo:** Definir de forma rigurosa y acotada cuándo podría estudiarse una fusión espectral/de potencia sin caer ni en un MWF completo prematuro ni en una simplificación inválida («promediar potencias y pegar una fase cualquiera»).
- **Problema que resuelve:** Permite estudiar combinaciones en dominio tiempo-frecuencia **solo** cuando se trate explícitamente la coherencia de fase y la reconstrucción compleja.
- **Aplicabilidad a SDV:** Experimental / cautelosa. Alto riesgo de *smearing* o pérdida de naturalidad si la reconstrucción de fase es inadecuada `[DT]`.
- **Aplicabilidad a SDI:** Experimental / cautelosa. Alto riesgo de reblandecer ataques/transitorios si la fase no coincide con los eventos temporales `[DT]`.
- **Entradas y representaciones necesarias (especificación de suficiencia — ver también §9.3):**
  - *Variante compleja coherente:* espectrogramas complejos alineados con STFT idéntica (equivalente a combinación lineal en dominio temporal salvo bordes cuando las ventanas cumplen reconstrucción perfecta `[DT]`), exigiendo aprobación previa de fase relativa en `S06`.
  - *Variante formulada tipo Wiener (referencia técnica, **NO** lista para implementación simple):* requiere explícitamente (a) estimación fiable de **todas** las fuentes complementarias en la mezcla (no solo una), (b) densidades espectrales de potencia (PSD) $v_j(f,\tau)$ consistentes, (c) para estéreo, matrices de covarianza espacial (SCM) $R_j(f,\tau) \in \mathbb{C}^{2\times 2}$ bien condicionadas con política de regularización documentada, (d) ponderación de fuentes e invariantes de reconstrucción (p. ej., `iSTFT` consistente), y (e) manejo explícito del hecho de que la reverberación difusa **no** es una fuente puntual y de que la restricción aditiva $\sum \hat{S}_j = X$ choca con la política de residual libre del proyecto.
- **Condiciones de activación:** Solo en fase experimental controlada, con documentación matemática completa de las estimaciones estadísticas, covarianzas, ponderaciones y reconstrucción antes de escribir código.
- **Condiciones de rechazo:** Cualquier propuesta simplificada que promedie magnitudes/potencias y asigne arbitrariamente la fase de una sola salida o de la mezcla sin justificación de coherencia; falta de fuentes complementarias para PSD/SCM; baja estabilidad local de fase (`S06`); o exigencia de minimizar el residual. Ante rechazo → `S01`/`S02`.
- **Riesgos:** Incoherencia de fase (*phasiness*), lavado de transitorios (*transient smearing*), distorsión de reverberación difusa y sobrecoste numérico `[DT]`.
- **Dependencias:** `S06`, `S04`, y especificación matemática detallada previa (sin ella, CodeRabbit **no** debe implementarla).
- **Prioridad:** **P2 — Experimental acotado** *(el MWF multicanal completo queda **diferido** en §7)*.
- **Estado de evidencia:** `[RP]` Nugraha, Liutkus y Vincent (2016) y Uhlich et al. (2017) sobre blending + MWF en SiSEC DSD100; `[DT]` requisitos formales de PSD/SCM/regularización y tensiones con reverberación difusa; `[DES]` desempeño perceptual en metal sinfónico / SDV-SDI; `[PVA]`.

---

### `S09` — Estimadores robustos: Huber y mediana geométrica compleja (`C06`)

- **Identificador:** `S09`
- **Investigación de origen:** Gemini `M05` (Huber, *trimmed mean*, mediana geométrica de Weiszfeld en $\mathbb{C}$), depurando los operadores extremos `min`/`max` por bin de Alice `M06`.
- **Objetivo:** Ofrecer una fusión resistente a artefactos aislados (*outliers*) **únicamente** cuando existen **$M \ge 3$** candidatos de calidad comparable y diversidad arquitectónica documentada.
- **Problema que resuelve:** En presencia de tres o más salidas alineadas y coherentes donde *un solo* modelo sufre un defecto puntual (*glitch* o fuga aislada), el promedio lineal arrastra ese defecto, mientras Huber y la mediana geométrica acotan su influencia.
- **Aplicabilidad a SDV:** Media-Alta potencial (por validar `[PVA]`) si $M \ge 3$ modelos diversos comparten compatibilidad semántica y de fase. *Huber* suaviza el comportamiento cuando los candidatos coinciden (evitando saltos discretos de la mediana pura).
- **Aplicabilidad a SDI:** Media-Alta potencial (por validar `[PVA]`) bajo las mismas condiciones.
- **Entradas y representaciones necesarias:** **$M \ge 3$** candidatos alineados, semánticamente equivalentes y verificados por `S06`; para mediana geométrica compleja (*Weiszfeld*), STFT idéntica en $\mathbb{C}$ (invariante ante rotaciones de fase globales, pero igualmente sensible a fases opuestas previas); para *Huber*, definición documentada del parámetro de transición $\delta_{\text{Huber}}$ (`[DES]`).
- **Condiciones de activación:** $M \ge 3$ candidatos + compatibilidad total en `S06` + registro explícito de diversidad arquitectónica (evitar 3 variantes del mismo *checkpoint*).
- **Condiciones de rechazo:** $M < 3$ (con $M = 2$, la mediana colapsa al promedio), ausencia de diversidad real (errores correlacionados), baja coherencia/fase opuesta (`S06`), o presencia de un candidato con calidad claramente inferior. Ante rechazo → `S02`/`S01`.
- **Riesgos:** **Ningún estimador robusto corrige un error mayoritario compartido**: si 2 de 3 modelos cometen el mismo fallo, Huber y la mediana geométrica *ratifican el error mayoritario* y descartan al único modelo acertado `[DT]`. No se afirma que sean superiores a `S01` o a la fusión lineal sin evidencia auditiva `[PVA]`.
- **Dependencias:** `S06`, `S04`, y presupuesto/disponibilidad operativa de $\ge 3$ inferencias remotas (coste real MVSEP señalado por Alice `[HD]`).
- **Prioridad:** **P2 — Opcional (sujeta a $M \ge 3$ diversos y validación auditiva).**
- **Estado de evidencia:** `[RP]` Huber (1964) y Weiszfeld (1937); `[HD]` nota de `ZFTurbo/ensemble.py` de que mediana en FFT requiere $\ge 3$ entradas; `[DT]` invarianza rotacional en $\mathbb{C}$ y vulnerabilidad a sesgo mayoritario; `[DES]` parámetro $\delta_{\text{Huber}}$ y ganancia perceptual real; `[PVA]`.

---

### `S10` — Arquitectura independiente y asimétrica SDV/SDI (`C07`)

- **Identificador:** `S10`
- **Investigación de origen:** Alice §2 / `Q11` + Gemini `M13` (enrutamiento asimétrico independiente).
- **Objetivo:** Desacoplar estructuralmente las decisiones, candidatos, criterios de riesgo, fusiones opcionales y *fallbacks* de las ramas SDV y SDI.
- **Problema que resuelve:** Evita que una mejora en limpieza instrumental (SDI) degrade naturalidad vocal, respiraciones o reverberación (SDV), o viceversa, y elimina la obligación de repartir forzadamente el residual entre ambas salidas.
- **Aplicabilidad a SDV:** Estructural. Prioriza: **naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación y espacialidad**.
- **Aplicabilidad a SDI:** Estructural. Prioriza: **reducción de contaminación vocal preservando cuerpo instrumental, ataques, transitorios, colas, reverberación instrumental y estéreo**.
- **Entradas y representaciones necesarias:** Dos flujos de configuración independientes que pueden compartir el verificador físico (`S06`), los descriptores de mezcla (`S02`) y la auditoría final del residual (`S05`), pero **nunca** se obligan a compartir pesos, umbrales ni estrategia seleccionada.
- **Condiciones de activación:** Permanente (principio arquitectónico rector).
- **Condiciones de rechazo:** No aplica; es una decisión estructural.
- **Riesgos:** Si ambas ramas se desacoplan sin `S05`, podrían omitir la detección de pérdidas o duplicaciones simultáneas. Por ello se recomienda coordinación **exclusivamente diagnóstica** (solo lectura vía `S05`, sin corrección mutua).
- **Dependencias:** Ninguna (define el contrato sobre el cual operan los demás módulos).
- **Prioridad:** **P0 — Obligatoria (decisión estructural).**
- **Estado de evidencia:** `[HD]` alineación con decisiones base de Project Alice (*MVSEP Reverb Removal* vs. *MVSEP Karaoke*); `[RP]` analogía conceptual con `TUSS` (`arXiv:2410.23987`) y *Downstream-Task-Aware* (`arXiv:2609.11092`) sobre objetivos de separación contradictorios; `[DT]` eliminación del compromiso forzado del residual; `[PVA]` beneficios perceptuales exactos.

---

### `S11` — Adaptación global (Nivel 1) con extensión condicionada por secciones (Nivel 2) (`C08`)

- **Identificador:** `S11`
- **Investigación de origen:** Alice `M10` + `M12` (marco híbrido 2 niveles) + Gemini `M12` + §3.2 (Nivel 1 / Nivel 2 / Nivel 3).
- **Objetivo:** Establecer una gobernanza jerárquica temporal: **siempre iniciar con una decisión global por canción (Nivel 1)** y reservar la adaptación por secciones (Nivel 2) para una etapa posterior justificada por cambios musicales claros.
- **Problema que resuelve:** Evita tanto la rigidez de aplicar siempre la misma receta a todas las canciones como el parcheado audible y el bombeo tímbrico de cambiar de modelo continuamente.
- **Aplicabilidad a SDV:** Alta en Nivel 1 (mantiene un único «espacio acústico» coherente durante toda la voz). En Nivel 2, exige máxima precaución: **las colas de reverberación vocal cruzan fronteras de sección** `[DT]`.
- **Aplicabilidad a SDI:** Alta en Nivel 1. Nivel 2 solo resulta justificable si existen contrastes de arreglo muy marcados (p. ej., intro acústica vs. estribillo sinfónico denso) que fallen auditivamente con estrategia global `[HIP]`.
- **Entradas y representaciones necesarias:** Nivel 1: pista completa. Nivel 2 (etapa posterior): fronteras macro de sección justificadas por cambios sostenidos de arreglo/densidad y política de transición suave documentada (*crossfade* lineal para señales altamente correlacionadas vs. potencia constante para señales poco correlacionadas, evitando picos o caídas de nivel) `[DT]`.
- **Condiciones de activación:** Nivel 1: por defecto. Nivel 2: **desactivado inicialmente**; se habilita solo tras evidencia auditiva documentada (`[PVA]`) de que Nivel 1 resulta insuficiente en una clase concreta de canciones.
- **Condiciones de rechazo:** Rechazar Nivel 2 ante cambios dinámicos breves (un golpe de batería o *crescendo* corto no justifica conmutar estrategia), ante colas de reverberación activas en la frontera que quedarían cortadas, o si la transición introduce discontinuidad audible. **Adaptación cuadro a cuadro (Nivel 3) excluida del alcance inicial.**
- **Riesgos:** Bombeo tímbrico, escalones de nivel/espacialidad y multiplicación de decisiones auditables `[DT]`.
- **Dependencias:** `S02`, `S04`, `S06`, y aprobación posterior tras resultados de Nivel 1.
- **Prioridad:** **P1 (Nivel 1) / P3 (Nivel 2 diferido).**
- **Estado de evidencia:** `[HD]` práctica de *overlap* entre *chunks* en producción (MVSEP Demucs4 HT) demuestra viabilidad general de transiciones suaves; `[DT]` riesgo de colas cruzando fronteras y criterio de *crossfade*; `[HIP]` necesidad real de Nivel 2 en canciones mixtas; `[PVA]`.

---

## 6. Aplicabilidad diferenciada a SDV y SDI

| Dimensión | Rama **SDV** (voz) | Rama **SDI** (instrumental) |
| :--- | :--- | :--- |
| **Prioridades perceptuales `[HD]`** | Naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación original, colas y espacialidad. | Mínima contaminación vocal y reducción selectiva de reverb vocal, preservando cuerpo instrumental, ataques, transitorios, colas instrumentales y estéreo. |
| **Familia base y *fallback* (`S01`)** | *MVSEP Reverb Removal*. | *MVSEP Karaoke*. |
| **Tolerancia al error ante duda** | **Conservadora frente a pérdida vocal:** preferible un leve residuo ambiental antes que amputar respiraciones, sibilancias o colas. | **Prudente frente a fuga vocal y transitorios:** reducir contaminación vocal **solo** sin dañar ataques percusivos, plectro, armónicos ni estéreo. |
| **Qué ocurre si `S04` o `S06` bloquean fusión** | Rechaza fusión y devuelve candidato íntegro (`S01` o selección discreta `S02`). | Rechaza fusión y devuelve candidato íntegro (`S01` o selección discreta `S02`). |
| **Perfil: voz seca y centrada, arreglo ligero** | `S01` suele ser suficiente; fusión opcional solo si `S06` aprueba y aporta valor auditivo `[HIP]`. | `S01` o contraste con observador instrumental si `S06` aprueba `[HIP]`. |
| **Perfil: voz muy reverberante / atmosférica** | **Alta cautela:** priorizar selección discreta (`S01`/`S02`) que proteja colas; no fusionar con modelos secos (`S06` §9.2) `[HIP]`. | Vigilar colas de reverb vocal residual sin secar la reverberación propia de instrumentos `[HIP]`. |
| **Perfil: densidad sinfónica / guitarras saturadas** *(contexto ilustrativo; sin pruebas)* | Diagnóstico `S04` obligatorio; evitar promediar bajo desacuerdo; `S09` solo si $M \ge 3$ diversos y coherentes `[HIP]`. | Evaluar preservación de ataques y cuerpo; vigilar instrumentos confundibles con la voz (cuerdas, *leads*) `[HIP]`. |
| **Perfil: coros, dobles voces y armonías** | Selección discreta coherente según criterio editorial del proyecto; no mezclar candidatos que difieran sobre *lead* vs. *backing* `[HIP]`. | No promediar interpretaciones opuestas (evitar armonías «fantasma»); auditar `S05` por pérdidas `[HIP]`. |
| **Perfil: alta exigencia de transitorios percusivos** | Mantener criterios vocales independientes (no regir SDV por métricas de batería). | Evitar fusión polar de magnitudes o cualquier suavizado temporal; preferir selección discreta o señal plenamente coherente `[DT]`. |

*(Ninguna fila de perfiles representa un resultado medido ni un ganador acústico; todas son hipótesis operativas `[HIP]`/`[PVA]`.)*

---

## 7. Métodos diferidos, experimentales o excluidos del alcance inicial

| Método / Estrategia | Clasificación | Justificación técnica y operativa | Condición para reconsiderarlo en el futuro |
| :--- | :--- | :--- | :--- |
| **DCS / DES aprendidos** (Alice `M03`) | **Diferido** | Requieren corpus propio de canciones y etiquetas de preferencia auditiva humana que el proyecto aún no posee; riesgo de sobreajuste `[DT]`. | Disponer de un conjunto auditado representativo y protocolo de validación sin fuga de datos. |
| **Mixture of Experts (MoE) entrenado *end-to-end*** (Alice `M13`, Gemini `M08`) | **Diferido** | Exige cientos/miles de multipistas alineadas, GPU de entrenamiento y acceso interno a pesos/gradientes (inviable sobre cajas negras remotas MVSEP). `TF-MoE` (`arXiv:2606.07920`) proviene de *speech*, no de música densa `[RP]` `[DT]`. | Cambio mayor de infraestructura (entrenamiento propio con multipistas del género objetivo). |
| **Wiener multicanal completo (MWF)** (Gemini `M04` / parte de Alice `M05`) | **Diferido** | Alta complejidad inicial (estimación fiable de *todas* las fuentes complementarias, PSD + SCM $2\times 2$ + regularización), distorsión de reverberación difusa y tensión con la regla de no forzar $\sum \hat{S}_j = X$ `[DT]`. | Demostrar necesidad específica insatisfecha por `S01`/`S02`/`S07` y contar con estimación estable de todas las fuentes. |
| **Fusión directa de formas de onda como mecanismo predeterminado** (Alice `M04(b)`, matizando Gemini `M01`) | **Excluido como predeterminado** *(solo experimental acotado)* | Riesgo real de cancelación de fase y filtrado peine ante desfases dependientes de frecuencia o retardos entre modelos distintos (evidencia indirecta de producción: *phase-corrected instrumental* en MVSEP `[HD]`) `[DT]`. | Activable solo como contraste experimental si supera **todos** los controles de `S06` (fase relativa, polaridad, retardo, estabilidad TF y semántica). |
| **Fusión entre bandas / multirresolución como estrategia principal** (Alice `M11`, variante de Gemini `M02`) | **Experimental / Diferido** | Aunque la multirresolución en un mismo modelo está respaldada (`MRX`, `arXiv:2212.07327` `[RP]`), no hay evidencia directa suficiente de fusión cruzada por bandas entre modelos heterogéneos y añade riesgo en fronteras de cruce (`crossovers`) `[DT]` `[DES]`. | Validar primero Nivel 1 en banda completa y demostrar un problema concreto confinado a bandas específicas. |
| **Adaptación cuadro a cuadro (Nivel 3)** (Gemini §3.2) | **Excluido del alcance inicial** | Alto riesgo de bombeo tímbrico, cortes de reverberación, decisiones ruidosas y pérdida de cohesión perceptual de la frase musical `[DT]`. | No recomendable en el horizonte inicial; solo bajo arquitectura entrenada dedicada en una etapa lejana. |
| **Mínimos y máximos por *bin* como estrategia principal** (Alice `M06`, Gemini `M03`) | **Excluido como estrategia principal** | Operación no lineal discontinua por *bin*: genera *musical noise*/artefactos burbuja; `min` amputa colas, respiraciones y armónicos suaves (grave en SDV); `max` arrastra cualquier sangrado presente en al menos un modelo `[HD]` `[DT]`. | Solo eventual estudio exploratorio puntual aislado y **no** en SDV. |
| **Métricas automáticas como decisores únicos** (Alice `M14`, Gemini `M10` / citas Torcoli, Cano) | **Excluido como decisor** | `PESQ`, `PEAQ` y `ViSQOL` son **con referencia completa** (no NR) y **ninguna métrica aislada** demuestra naturalidad vocal ni limpieza instrumental en separación musical `[RP]` `[DT]`. Solo admisibles como indicadores secundarios de apoyo subordinados a escucha humana. | Mantener siempre subordinadas a evaluación perceptual ciega (p. ej., diseño tipo `ITU-R BS.1534 / MUSHRA`). |
| **Reinyección automática del residual** (`R → SDV/SDI`) | **Excluido** | Viola frontalmente la regla fundamental de integridad (§9.7), mezcla causas ambiguas y arriesga contaminar SDI con voz o SDV con instrumentos `[HD]` `[DT]`. | **No** autorizada; `R` se mantiene estrictamente como auditoría de solo lectura (`S05`). |

*(Nota: la **calibración post-hoc** de Gemini `M10`, como *Temperature Scaling* `arXiv:1706.04599`, también queda **diferida** hasta que existan datos de validación perceptual y puntajes proxy que calibrar, ya que las exportaciones WAV no exponen *logits* nativos `[DT]`.)*

---

## 8. Arquitectura modular propuesta (base para CodeRabbit)

La arquitectura propuesta separa explícitamente:
- **Decisiones estructurales recomendadas (estables):** los 9 módulos, la separación independiente SDV/SDI (`S10`), la capacidad obligatoria de rechazar fusiones (`S06`/`S04`), el orden **congelar → auditar residual** (`S05`), y la ausencia de `librosa`.
- **Hipótesis pendientes (NO cerradas):** valores de umbrales, elección definitiva de qué estimador/fusión supera a la base en cada perfil de canción, fórmulas concretas de `S03`, y la eventual activación de Nivel 2 (`Módulo 7`).

### 8.1 Diagrama de flujo modular (Mermaid)

```mermaid
flowchart TD
    MIX["Mezcla original X (estéreo 44,1 kHz)"] --> M1["M1. Integridad y compatibilidad<br/>(FS real, canales, alineamiento, polaridad, semántica)"]
    CAND_SDV["Candidatos intermedios SDV<br/>(Base: MVSEP Reverb Removal + observadores)"] --> M1
    CAND_SDI["Candidatos intermedios SDI<br/>(Base: MVSEP Karaoke + observadores)"] --> M1

    M1 --> M2["M2. Caracterización ligera de canción<br/>(Nivel 1, sin Librosa, Mid/Side neutro)"]
    M1 --> M3["M3. Diagnóstico acuerdo/desacuerdo<br/>y fase relativa / estabilidad TF"]

    M2 --> M4["M4. Selector independiente SDV<br/>(puede rechazar fusión)"]
    M3 --> M4
    M2 --> M5["M5. Selector independiente SDI<br/>(puede rechazar fusión)"]
    M3 --> M5

    M4 -->|"Selección directa / fallback"| OUT_SDV["CIERRE Y CONGELADO SDV<br/>(inmutable, hash registrado)"]
    M4 -->|"Fusión aprobada"| M6_SDV["M6. Módulo opcional de fusión SDV<br/>(S07 / S08 acotado / S09 si M>=3)"]
    M6_SDV --> OUT_SDV

    M5 -->|"Selección directa / fallback"| OUT_SDI["CIERRE Y CONGELADO SDI<br/>(inmutable, hash registrado)"]
    M5 -->|"Fusión aprobada"| M6_SDI["M6. Módulo opcional de fusión SDI<br/>(S07 / S08 acotado / S09 si M>=3)"]
    M6_SDI --> OUT_SDI

    M7["M7. Adaptación por secciones (Nivel 2)<br/>[DESACTIVADO INICIALMENTE / FUTURO]"] -.-> M4
    M7 -.-> M5

    OUT_SDV --> M9["M9. Auditoría del residual (solo lectura)<br/>R = X - (SDV_congelado + SDI_congelado)"]
    OUT_SDI --> M9
    MIX --> M9

    M1 -.-> M8["M8. Registro trazable de decisiones,<br/>justificaciones, hashes y alertas"]
    M2 -.-> M8
    M3 -.-> M8
    M4 -.-> M8
    M5 -.-> M8
    M6_SDV -.-> M8
    M6_SDI -.-> M8
    M9 -.-> M8
```

### 8.2 Vista ASCII de respaldo

```text
 [Mix X] + [Candidatos SDV] + [Candidatos SDI]
                 |
                 v
 [M1. Integridad y compatibilidad semántica/física (S06)]
                 |
        +--------+--------+
        v                 v
 [M2. Caracteriz.   [M3. Acuerdo/desacuerdo (S04)
  ligera Nivel 1]    + fase relativa / estabilidad TF]
        |                 |
        +--------+--------+
                 |
     +-----------+-----------+
     v                       v
 [M4. Selector SDV (S10)] [M5. Selector SDI (S10)]   <--- [M7. Secciones Nivel 2: DIFERIDO]
     |         |             |         |
     | rechazo | aprobado    | rechazo | aprobado
     v         v             v         v
 [Intacto] [M6. Fusión]  [Intacto] [M6. Fusión]
     +----+----+             +----+----+
          v                       v
 [SDV CONGELADO]          [SDI CONGELADO]            <--- PROHIBIDO POST-PROCESAR (§9.7)
          \                       /
           +-----> [M9. Auditoría Residual R = X - (SDV + SDI)] (SOLO LECTURA)

 [M8. Registro completo de decisiones, rechazos, parámetros, versiones y hashes]
```

### 8.3 Especificación de los 9 módulos requeridos

| Módulo | Naturaleza | Responsabilidad exacta | Salida / Efecto |
| :--- | :--- | :--- | :--- |
| **M1. Integridad y compatibilidad de candidatos** | Estructural (**P0**) | Lee cabeceras reales (`sr`, canales, bits, muestras), verifica longitud, estima retardo y polaridad, valida **etiqueta semántica** (seco vs. húmedo, *lead* vs. *backing*, ternario `dry/other`) y registra toda transformación intermedia permitida. | Manifiesto de elegibilidad por par/grupo de candidatos (`APTO_PARA_COMPARAR`, `APTO_PARA_FUSION`, `SOLO_SELECCION`, `RECHAZADO`). |
| **M2. Caracterización de la canción** | Hipótesis parametrizable (**P1**) | Extrae descriptores globales ligeros (sin `librosa`): energía relativa por banda, densidad aproximada, indicios de reverberación/colas, indicios de coros, *Mid/Side* neutro, dinámica y transitorios. Marca explícitamente baja confianza del descriptor cuando haya riesgo de falso positivo. | Perfil descriptivo de Nivel 1 con indicadores de fiabilidad (`no verdad absoluta`). |
| **M3. Diagnóstico de acuerdo, desacuerdo y compatibilidad de fase** | Estructural (**P0**) | Calcula `S04` (mapas/resúmenes de dispersión inter-modelo) y `S06` (coherencia compleja **con fase relativa $\arg(\gamma)$ y $\text{Re}(\gamma)$**, estabilidad local TF, polaridad y parentesco arquitectónico). | Diagnóstico de incertidumbre y compuerta booleana/graduada de seguridad de fusión. |
| **M4. Selector independiente SDV** | Estructural + reglas (**P0/P1**) | Evalúa reglas de `S02` (y opcionalmente pesos de `S03`) con prioridades exclusivas de SDV. **Puede rechazar toda fusión** y devolver intacto el candidato elegido o la base (`S01`). | Decisión SDV (`SELECCION_UNICA` / `FALLBACK_BASE` / `FUSION_OPCIONAL`) + justificación. |
| **M5. Selector independiente SDI** | Estructural + reglas (**P0/P1**) | Análogo a M4 pero totalmente desacoplado, con prioridades y tolerancias exclusivas de SDI. **Puede rechazar toda fusión** y devolver intacto el candidato elegido o la base (`S01`). | Decisión SDI (`SELECCION_UNICA` / `FALLBACK_BASE` / `FUSION_OPCIONAL`) + justificación. |
| **M6. Módulos opcionales de fusión** | Opcional (**P2**) | Implementaciones intercambiables y aisladas que **solo** se invocan cuando M4 o M5 lo aprueban explícitamente: `S07` (máscaras compatibles), `S08` (espectral/potencia coherente acotada, si se especifica por completo) y `S09` (Huber / mediana geométrica compleja con $M \ge 3$ diversos). | Estimación intermedia candidata para cierre de la rama correspondiente. |
| **M7. Adaptación por secciones** | **Diferido (P3)** | Extensión futura de Nivel 2 (`S11`), desactivada por defecto. Solo se activará con evidencia auditiva de insuficiencia de Nivel 1 y con política validada de *crossfade* respetando colas de reverberación. | Plan macro por secciones con rampas de transición controladas. |
| **M8. Registro de decisiones y justificaciones** | Estructural (**P0**) | Bitácora auditable por canción y por rama: versiones exactas de modelos/checkpoints, estado de M1, perfil M2, alertas M3, reglas activadas/rechazadas, motivo de cualquier *fallback*, parámetros simbólicos usados, hashes de archivos congelados y resultado de M9. | Archivo de registro estructurado (p. ej., JSON/YAML) listo para auditoría humana. |
| **M9. Auditoría del residual** | Estructural (**P0**) | Calcula $R = \text{Mix} - (\text{SDV}_{\text{congelado}} + \text{SDI}_{\text{congelado}})$ en solo lectura, tras el cierre e inmutabilidad de ambas salidas, registrando anomalías energéticas/tonales/temporales por banda y sección. **Nunca** modifica SDV ni SDI. | Reporte diagnóstico anexado a M8 (+ archivo residual opcional estrictamente diagnóstico). |

---

## 9. Salvaguardas técnicas y regla fundamental de integridad

### 9.1 Corrección A — Coherencia de fase (insuficiencia de la magnitud $|\gamma|$)

- **Error corregido:** la magnitud de una coherencia cruzada compleja $|\gamma_{ab}(f,\tau)| \in [0, 1]$ **no basta** para autorizar una fusión segura `[DT]`.
- **Contraejemplo exacto:** si $Y^{(b)} = -Y^{(a)}$ (fase opuesta exacta, $\Delta \phi = \pi$), entonces $|\gamma_{ab}| = 1$ (coherencia máxima en magnitud), y sin embargo **promediarlas produce cancelación total** ($Y^{(a)} + Y^{(b)} = 0$) `[DT]`.
- **Requisito obligatorio para `M3`/`S06`:** evaluar conjuntamente:
  1. **Fase relativa** ($\arg(\gamma_{ab})$ o parte real normalizada $\text{Re}(\gamma_{ab})$ / $\cos(\Delta \phi)$).
  2. **Polaridad global y por banda.**
  3. **Retardo residual ($\Delta t$)** y verificación de ausencia de *drift* temporal.
  4. **Estabilidad local en tiempo y frecuencia** (una media global puede ocultar inversiones locales de fase).
- **Límite epistémico:** incluso una coherencia alta **con fase próxima a cero** solo indica que mezclar las dos señales no se cancelará; **no demuestra que los modelos estén correctos ni que sean independientes** (pueden compartir sesgo o error de corpus) `[DT]`.

### 9.2 Corrección B — Compatibilidad semántica

- **Regla obligatoria:** queda **prohibido fusionar directamente estimaciones que persiguen objetivos semánticos distintos** sin justificación técnica previa registrada en `M1`/`M8` `[HD]` `[DT]`.
- **Ejemplos concretos de incompatibilidad semántica en este proyecto:**
  - Voz seca (*dry*) frente a voz con reverberación (*wet* / *Reverb Removal*).
  - Voz principal aislada (*lead*) frente a voz total (*lead + backing/coros*).
  - Salida de familia `dry/other` (partición ternaria: voz seca vs. coros + reverb) tratada erróneamente como salida binaria (voz total vs. instrumental) `[RP]`/`[HD]`.
  - Instrumental de karaoke (diseñado para conservar coros o no) frente a instrumental sin voces en absoluto (*all vocals removed*).

### 9.3 Corrección C — Especificación rigurosa de *Wiener filtering*

- Una explicación resumida («promediar potencias y conservar la fase de un modelo o de la mezcla») **NO** es una especificación suficiente ni correcta para implementar *Wiener filtering* `[DT]`.
- Cualquier futura propuesta de filtro de Wiener / MWF deberá especificar formalmente antes de codificarse:
  1. **Modelo de mezcla y cobertura:** lista completa de fuentes complementarias estimadas.
  2. **Estadísticas requeridas:** estimación de densidades espectrales de potencia (PSD) $v_j(f,\tau)$ y, en estéreo multicanal, matrices de covarianza espacial (SCM) $R_j(f,\tau) \in \mathbb{C}^{2\times 2}$.
  3. **Condicionamiento y ponderación:** regularización de la inversión matricial, suavizado temporal/espectral y ponderaciones entre estimaciones múltiples.
  4. **Reconstrucción compleja y consistencia:** parámetros exactos de STFT/iSTFT, tratamiento de fase compleja y manejo explícito de fuentes difusas (reverberación).
  5. **Impacto sobre el residual:** evaluación explícita de cómo una proyección que impone $\sum \hat{S}_j = X$ interactúa con las prioridades del proyecto.

### 9.4 Corrección D — Métricas objetivas y perceptuales

- **`PESQ` (ITU-T P.862), `PEAQ` (ITU-R BS.1387) y `ViSQOL` son métricas *full-reference* (con referencia completa), NO métricas sin referencia** `[HD]` `[RP]`.
- **Ninguna de ellas ni ninguna otra métrica aislada** (`SDR`, `SIR`, `SAR`, `ISR`, `SI-SDR`, `PEASS`, etc.) puede actuar como **juez autónomo** ni demostrar por sí sola naturalidad vocal o limpieza instrumental en separación musical `[RP]` (Cano et al., 2016; Torcoli et al., 2021).
- Toda decisión de calidad o validación de estrategias permanece sujeta a **evaluación auditiva humana ciega** (`[PVA]`), con diseño sugerido inspirado en **`ITU-R BS.1534` (MUSHRA)** `[RP]`.

### 9.5 Corrección E — Interpretación correcta de *Mid/Side*

- El canal **Side** ($S = (L - R)/\sqrt{2}$) **no equivale a reverberación** `[DT]`.
- También contiene guitarras dobladas o panoramizadas, teclados/pads estéreo, coros abiertos, *overheads* y *toms* de batería, arreglos orquestales y cualquier elemento musical con diferencia entre canales $L$ y $R$.
- Por tanto, *Mid/Side* se usa **exclusivamente como descriptor espacial neutro** (proporción de energía centrada vs. lateral), nunca como detector directo de reverberación vocal ni como justificación automática para suprimir o proteger un tipo de fuente `[DT]`.

### 9.6 Corrección F — Alineación temporal y niveles en intermedios

- Igualar niveles o alinear temporalmente por correlación cruzada **no resuelve automáticamente la compatibilidad entre candidatos** `[DT]`: pueden persistir desfases dependientes de frecuencia, diferencias de respuesta en fase por arquitectura/ventana, diferencias de inclinación espectral, artefactos no lineales o incompatibilidad semántica.
- Toda operación permitida sobre **representaciones intermedias** (conversión a *float*, recorte de *padding* de borde, compensación de retardo o ajuste temporal de referencia para análisis) debe quedar **justificada, acotada y documentada en `M8`**.

### 9.7 Regla fundamental obligatoria: **INTEGRIDAD DE LOS RESULTADOS FINALES SDV y SDI**

> **CONDICIÓN OBLIGATORIA Y NO NEGOCIABLE**

**Permitido únicamente en etapas intermedias** (siempre justificado y registrado en `M8`):
- Analizar, procesar, ponderar o fusionar estimaciones intermedias, candidatos de separación, máscaras, mapas de ganancia, representaciones espectrales, guías, diagnósticos y otros resultados auxiliares técnicamente justificados.

**PROHIBIDO una vez generados y cerrados los archivos finales `SDV` y `SDI`:**
- Normalización de ningún tipo.
- Modificación de ganancia.
- Compresión o limitación.
- *Clipping* deliberado.
- Ecualización.
- Filtrado posterior.
- Reducción de ruido posterior.
- Modificación de reverberación.
- *Dither*.
- Conversión con pérdida (*lossy*).
- Alteraciones de fase, polaridad, retardo o imagen estéreo.

**Preservación de picos sobre *headroom*:**
- Los picos que excedan el margen de *headroom* **deben conservarse íntegros**. Queda prohibido corregirlos mediante procesamiento posterior (p. ej., limitador, normalización de pico o reducción de ganancia). *(En términos de formato de exportación intermedia/final, corresponde a CodeRabbit garantizar un contenedor que no trunque/clipe silenciosamente al serializar.)*

**Secuencia obligatoria de cierre:**

1. Generar `SDV` y `SDI` mediante las estrategias seleccionadas por `M4` y `M5` (incluyendo la opción de conservar un candidato intacto si la fusión es rechazada).
2. **Cerrar y congelar** ambas salidas exactas (inmutables; registrar *checksum*/hash SHA-256).
3. Calcular el residual $R = \text{Mix} - (\text{SDV} + \text{SDI})$ **a partir de esas versiones exactas y congeladas**.
4. Registrar en `M8` las versiones utilizadas, decisiones, rechazos, hashes y resultados del diagnóstico `M9`.
5. **Mantener inalterados los archivos finales** `SDV` y `SDI`.

El residual **no** debe reintegrarse ni utilizarse para modificar las salidas. **La integridad de SDV y SDI tiene prioridad absoluta sobre la minimización artificial del residual.**

---

## 10. Orden recomendado de diseño (sin convertir secundarios en bloqueos)

El diseño de motores por CodeRabbit debería seguir un orden incremental donde cada etapa entrega utilidad auditable sin depender de piezas experimentales:

| Fase | Módulos a diseñar primero | Resultado habilitado | Bloquea / No bloquea |
| :--- | :--- | :--- | :--- |
| **Fase 1 — Cimientos e integridad** | `M1` (integridad/compatibilidad), `M8` (registro), `M9` (auditoría de residual *post-congelado*) y contrato de inmutabilidad §9.7. | Flujo seguro incluso operando solo con `S01` (línea base). Garantiza reproducibilidad, trazabilidad y protección de archivos finales. | **Prerrequisito indispensable** antes de cualquier fusión. |
| **Fase 2 — Observadores y diagnóstico** | `M2` (caracterización ligera Nivel 1 sin `librosa`) y `M3` (acuerdo/desacuerdo `S04` + fase relativa/estabilidad TF `S06`). | Visibilidad objetiva de dónde divergen los candidatos y cuándo fusionar sería peligroso, sin alterar audio. | No bloquea `S01`; habilita decisiones auditables en Fase 3. |
| **Fase 3 — Selectores independientes (Nivel 1)** | `M4` (selector SDV) y `M5` (selector SDI) con política `S10`, reglas `S02` y **ruta obligatoria de rechazo / *fallback* a `S01`**. | Primera caja de herramientas adaptativa funcional **sin** riesgo de fusiones prematuras. | Ya produce valor real por canción antes de añadir fusiones. |
| **Fase 4 — Módulos opcionales de fusión (`M6`)** | Diseñar como *plugins* desactivables: primero `S09` (Huber / mediana geométrica compleja si $M \ge 3$ diversos) o `S07` (si existen máscaras nativas compatibles) o `S03` (pesos auditables); dejar `S08` (espectral/potencia coherente) sujeto a especificación matemática completa previa. | Comparaciones controladas (`[PVA]`) frente a `S01`/`S02` sin tocar los cimientos. | **No debe bloquear** la entrega de Fases 1–3. |
| **Fase 5 — Extensión condicionada Nivel 2** | `M7` (adaptación por secciones con política validada de *crossfade*). | Solo si la evidencia auditiva de Fases 3–4 demuestra insuficiencia de Nivel 1 en canciones mixtas concretas. | **Diferida; no bloquear etapas previas.** |

---

## 11. Requisitos que deberá cumplir CodeRabbit

Los siguientes requisitos son contractuales para la futura etapa de diseño (cuando Cris y Will lo autoricen):

1. **Respeto estricto a `§9.7` (inmutabilidad final):** ningún paso posterior al cierre de `SDV` y `SDI` puede normalizar, ganar, limitar, comprimir, ecualizar, filtrar, reducir ruido, alterar reverberación, aplicar *dither*, recodificar con pérdida ni modificar fase/polaridad/estéreo/picos sobre *headroom*.
2. **Secuencia exacta de cierre:** generar → cerrar/congelar (con hash) → auditar residual `M9` → registrar en `M8` → preservar inalterados.
3. **Independencia SDV/SDI (`S10`):** interfaces, configuraciones, criterios de selección, tolerancias y *fallbacks* separados para ambas ramas.
4. **Ruta obligatoria de rechazo:** `M4` y `M5` deben poder rechazar toda fusión y entregar intacto un candidato individual (`S01` o ganador de `S02`).
5. **Compuerta de fase y semántica completa (`S06`):** prohibido aprobar fusiones usando únicamente $|\gamma_{ab}|$, correlación temporal simple o igualación de niveles; exigir fase relativa, polaridad, retardo, estabilidad local TF y compatibilidad semántica explícita.
6. **Cero `librosa`:** cualquier diseño de análisis local ligero debe basarse en `numpy`/`scipy`/`soundfile` (o equivalentes numéricos básicos) y considerar operación por bloques para entornos con memoria acotada (`Android/Termux`), separando inferencia remota pesada (MVSEP/GPU externa) de análisis ligero local.
7. **Sin parámetros mágicos inventados:** todo umbral, peso o parámetro configurable ($\theta_{\gamma}, \theta_{\phi}, \tau_{\max}, \theta_{D}, \delta_{\text{Huber}}$) debe externalizarse en configuración explícita marcada como pendiente de calibración `[DES]`/`[PVA]`, sin incrustar constantes presentadas como verdades validadas.
8. **Registro auditable (`M8`):** toda decisión, rechazo, advertencia de correlación de errores, transformación intermedia aplicada, hash de archivo congelado y reporte `M9` debe persistirse en un registro estructurado e interpretable por humanos.
9. **Modularidad de fusiones (`M6`):** cada operador opcional (`S03`, `S07`, `S08`, `S09`) debe poder habilitarse o deshabilitarse individualmente sin afectar `M1`–`M5` ni `M8`–`M9`.
10. **Sin métricas automáticas como juez único ni reinyección de residual:** `M9` es estrictamente de solo lectura y ninguna métrica (`PESQ`, `PEAQ`, `ViSQOL`, `SDR`, etc.) puede decidir de forma autónoma el ganador final.
11. **Sin Wiener simplificado:** prohibido implementar un módulo etiquetado como «Wiener» si no cumple la especificación estadística completa de §9.3.
12. **No asumir `sr` ni capacidades por nombre de modelo:** leer siempre metadatos reales de cabecera WAV y verificar compatibilidad del *checkpoint* exacto (sin heredar propiedades entre *checkpoints* distintos).

---

## 12. Incertidumbres que necesitarán validación posterior

| ID | Incertidumbre abierta | Tipo | Por qué no puede resolverse documentalmente |
| :--- | :--- | :--- | :--- |
| **U01** | Valores adecuados de umbrales y parámetros simbólicos ($\theta_{\gamma}, \theta_{\phi}, \tau_{\max}, \theta_{D}, \delta_{\text{Huber}}$, pesos de `S03`). | `[DES]` / `[PVA]` | Dependen de distribución real de canciones del proyecto y escucha ciega humana. |
| **U02** | Grado real de correlación de errores entre las familias concretas disponibles en MVSEP (p. ej., variantes de RoFormer vs. HT-Demucs FT). | `[DES]` / `[PVA]` | Solo medible comparando salidas reales del proyecto sobre el mismo panel de pistas. |
| **U03** | Si dos o más estrategias adaptativas a Nivel 1 superan perceptiblemente a `S01` (*MVSEP Reverb Removal* / *Karaoke*) en escucha ciega. | `[PVA]` | Es la hipótesis central del proyecto; aún no existen pruebas de audio. |
| **U04** | Si `S09` (Huber / mediana geométrica compleja con $M \ge 3$ diversos) aporta mejora real frente a `S01`/`S02` que compense el coste de cuota y tiempo en MVSEP. | `[PVA]` / Operativa | Requiere contraste auditivo real con $\ge 3$ modelos verdaderamente diversos. |
| **U05** | Disponibilidad real de máscaras nativas o representaciones internas en modelos ejecutados vía MVSEP (necesarias para `S07` riguroso). | `[DES]` | Las exportaciones estándar WAV no entregan máscaras nativas; reconstruirlas como $\hat{Y}/X$ introduce supuestos de fase. |
| **U06** | Fiabilidad de los descriptores ligeros de `M2` (sin `librosa`) para separar reverberación vocal de *pads*/guitarras, y voz aguda de instrumentos confundibles. | `[DES]` / `[PVA]` | Alta probabilidad de falsos positivos en mezclas densas o muy comprimidas. |
| **U07** | Frecuencia de muestreo interna y causa exacta de la diferencia en *SubRoformer* (CLI oficial documenta 48 kHz; flujo comprobado por Will exportó 44,1 kHz). | `[DES]` | No bloqueante; obliga a leer siempre la cabecera real del WAV (`S06`/`M1`). |
| **U08** | Correspondencia exacta del *checkpoint* `anvuew/dereverb_mel_band_roformer` con variantes nombradas en MVSEP (p. ej., `anvuew_v2_mt_3`, `sucial_mt_4`). | `[DES]` | Sin evidencia primaria cerrada; no deben atribuirse capacidades entre *checkpoints*. |
| **U09** | Si existen canciones del proyecto con cambios de arreglo tan extremos que obliguen a activar `M7` (Nivel 2) y cómo gestionar colas de reverberación que cruzan fronteras de sección. | `[PVA]` | Solo determinable tras evaluar Nivel 1 (`S11`). |
| **U10** | Contenedor/formato numérico exacto de salida para preservar picos que excedan *headroom* sin truncamiento ni *clipping* silencioso en la futura implementación. | Ingeniería pendiente | Debe definirse en el diseño de `M1`/exportación de CodeRabbit (p. ej., decisión de formato *float* sin pérdida vs. restricciones del flujo de escucha de Will). |

---

## 13. Bibliografía y referencias verificables

### 13.1 Referencias verificadas directamente (URLs/IDs confirmados)

- **`[HD]` ZFTurbo / Roman Solovyev — `Music-Source-Separation-Training` (`docs/ensemble.md` / `ensemble.py`):** `https://github.com/ZFTurbo/Music-Source-Separation-Training` — taxonomía práctica de ensambles (`avg_wave`, `median_fft` para $\ge 3$, `min_fft`, `max_fft`) y advertencia de degradación con modelos débiles.
- **`[RP]` Wang, J.-C., Lu, W.-T., & Won, M. (2023) — Mel-Band RoFormer:** *Mel-Band RoFormer for Music Source Separation*, `arXiv:2310.01809` — `https://arxiv.org/abs/2310.01809` *(corrige `arXiv:2410.08055` citado erróneamente en Alice V1)*.
- **`[RP]` Rouard, S., Massa, F., & Défossez, A. (2022/2023) — HT-Demucs:** *Hybrid Transformers for Music Source Separation*, `arXiv:2211.08553` — `https://arxiv.org/abs/2211.08553` (ICASSP 2023) *(corrige `arXiv:2211.00543` citado erróneamente en Alice V1 y `2211.00541` de V3.1)*.
- **`[RP]` Défossez, A., Usunier, N., Bottou, L., & Bach, F. (2019) — Demucs (dominio temporal):** *Music Source Separation in the Waveform Domain*, `hal-02379796`.
- **`[RP]` Tong, W., et al. (2024) — SCNet:** *Sparse Compression Network for Music Source Separation*, `arXiv:2401.13276` — `https://arxiv.org/abs/2401.13276`.
- **`[RP]` Wu, C., Ding, C., Smaragdis, P., & Kong, Q. (2026) — SubRoformer:** *SubRoformer: Subband Time-Domain Representation for Music Source Separation*, `arXiv:2611.08130` — `https://arxiv.org/abs/2611.08130`.
- **`[RP]` Vardhan, S., et al. (2024):** *An Ensemble Approach to Music Source Separation: A Comparative Analysis of Conventional and Hierarchical Stem Separation*, `arXiv:2410.20773` — `https://arxiv.org/abs/2410.20773`.
- **`[RP]` Petermann, D., et al. (2022) — Cocktail Fork / MRX:** *Tackling the Cocktail Fork Problem for Separation and Transcription of Real-World Soundtracks*, `arXiv:2212.07327` — `https://arxiv.org/abs/2212.07327`.
- **`[RP]` DeFormer (2026):** *Latent-Based Music Source Separation Beyond Four Stems*, `arXiv:2612.27220` — `https://arxiv.org/abs/2612.27220` (ejemplo de modelo latente sin máscaras; no se afirma descarga ni prueba).
- **`[RP]` Saijo, K., et al. (2024/2025) — TUSS:** *Task-Aware Unified Source Separation*, `arXiv:2410.23987` — `https://arxiv.org/abs/2410.23987` (ICASSP 2025) *(descartado `arXiv:2410.22350`, diarización audiovisual)*.
- **`[RP]` Downstream-Task-Aware Unified Source Separation (2026):** `arXiv:2609.11092` — `https://arxiv.org/abs/2609.11092`.
- **`[RP]` TF-MoE (2026):** *Time-Frequency Mixture-of-Experts for Efficient Speech Separation*, `arXiv:2606.07920` — `https://arxiv.org/abs/2606.07920` *(dominio speech, no validado en música densa)*.
- **`[RP]` Kim, S., et al. (2025) — MoHAVE:** *MoHAVE: Mixture of Hierarchical Audio-Visual Experts for Robust Speech Recognition*, `arXiv:2502.10447` — `https://arxiv.org/abs/2502.10447` *(referencia contextual ASR audiovisual, no MSS)*.
- **`[RP]` Lakshminarayanan, B., Pritzel, A., & Blundell, C. (2017) — Deep Ensembles:** *Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles*, `arXiv:1612.01474` — `https://arxiv.org/abs/1612.01474` (NeurIPS 2017).
- **`[RP]` Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017) — Temperature Scaling:** *On Calibration of Modern Neural Networks*, `arXiv:1706.04599` — `https://arxiv.org/abs/1706.04599` (ICML 2017).
- **`[RP]` Stöter, F.-R., Liutkus, A., & Ito, N. (2018) — SiSEC 2018 / MUSDB18 / BSSEval v4:** *The 2018 Signal Separation Evaluation Campaign*, `arXiv:1804.06267` — `https://arxiv.org/abs/1804.06267`.

### 13.2 Referencias clásicas y estándares citados por autor/sede/año (sin inventar URLs)

- **`[RP]` Uhlich, S., et al. (2017):** *Improving Music Source Separation Based on Deep Neural Networks through Data Augmentation and Network Blending*, IEEE ICASSP 2017.
- **`[RP]` Nugraha, A. A., Liutkus, A., & Vincent, E. (2016):** *Multichannel Audio Source Separation With Deep Neural Networks*, IEEE/ACM TASLP.
- **`[RP]` Krogh, A., & Vedelsby, J. (1995):** *Neural Network Ensembles, Cross Validation, and Active Learning*, NeurIPS 1995.
- **`[RP]` Britto, A. S., Sabourin, R., & Oliveira, L. E. S. (2014):** *Dynamic selection of classifiers — A comprehensive review*, Pattern Recognition.
- **`[RP]` Jacobs, R. A., Jordan, M. I., Nowlan, S. J., & Hinton, G. E. (1991):** *Adaptive Mixtures of Local Experts*, Neural Computation.
- **`[RP]` Shazeer, N., et al. (2017):** *Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer*, ICLR 2017.
- **`[RP]` Huber, P. J. (1964):** *Robust Estimation of a Location Parameter*, Annals of Mathematical Statistics.
- **`[RP]` Weiszfeld, E. (1937):** *Sur le point pour lequel la somme des distances de n points donnés est minimum*, Tohoku Mathematical Journal.
- **`[RP]` Emiya, V., Vincent, E., Harlander, N., & Hohmann, V. (2011) — PEASS:** *Subjective and Objective Quality Assessment of Audio Source Separation*, IEEE TASLP, vol. 19, no. 7, pp. 2046–2057.
- **`[RP]` Cano, E., Fitzgerald, D., & Brandenburg, K. (2016):** *Evaluation of quality of sound source separation algorithms: Human perception vs quantitative metrics*, EUSIPCO / IEEE.
- **`[RP]` Ward, D., et al. (2018):** *Predicting the Perception of Singing-Voice Separation*, literatura de evaluación perceptual en voz cantada.
- **`[RP]` Torcoli, M., Kastner, T., & Herre, J. (2021):** *Objective Measures of Perceptual Audio Quality Reviewed: An Evaluation of Their Application Domain Dependence*, IEEE/ACM TASLP.
- **`[RP]` Estándares ITU:** `ITU-R BS.1534` (**MUSHRA**, evaluación subjetiva intermedia con referencia oculta y anclas), `ITU-R BS.1387` (**PEAQ**, *full-reference*) e `ITU-T P.862` (**PESQ**, *full-reference*).

### 13.3 Fuentes de origen integradas (preservadas intactas)

- Rama `Project-Alice` (SHA `c45be88c800ad9ef2f9726795a28caa8c006f306`): los 4 documentos de Alice listados en §2.1.
- Rama `main` (commit `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`): los 4 documentos de Gemini en `docs/investigacion_consensos_gemini/` listados en §2.2.
- Exclusiones expresas mantenidas: **`librosa`**, **`SDV-SDI_SGM` (seis consensos)**, **`MQR`**, y los IDs descartados (`2410.08055`, `2211.00543`, `2211.00541`, `2509.13302`, `2410.22350`, `2010.02502`).

---

## 14. Veredicto y límites de autorización

### Veredicto integrado

Las investigaciones de Alice y Gemini convergen en la arquitectura fundamental: **dos ramas independientes y asimétricas (SDV y SDI) gobernadas inicialmente a Nivel 1 (global por canción), apoyadas en un verificador estricto de integridad/compatibilidad (`S06`), un observador de desacuerdo (`S04`), un registro trazable (`M8`) y una auditoría diagnóstica del residual sobre salidas congeladas (`S05`/`M9`), con capacidad explícita de rechazar fusiones y conservar un candidato íntegro (`S01`/`S02`)**. Los mecanismos más complejos o riesgosos (DCS/DES aprendidos, MoE *end-to-end*, MWF completo, `avg_wave` por defecto, fusión entre bandas principal, cuadro a cuadro, `min`/`max` por *bin*, métricas automáticas como decisores y reinyección del residual) quedan diferidos, experimentales o excluidos del alcance inicial.

### Límites estrictos de autorización

Este documento será **revisado por Cris antes de entregarse a CodeRabbit**. Su publicación **NO**:

- Implementa motores ni modifica código de producción.
- Descarga modelos ni ejecuta inferencias.
- Procesa canciones ni ejecuta pruebas sintéticas o reales.
- Declara ganadores definitivos ni aprueba `P1`.
- Fija umbrales numéricos o pesos definitivos.
- Modifica SDV, SDI, los documentos originales de Alice/Gemini ni el archivo maestro de continuidad.
