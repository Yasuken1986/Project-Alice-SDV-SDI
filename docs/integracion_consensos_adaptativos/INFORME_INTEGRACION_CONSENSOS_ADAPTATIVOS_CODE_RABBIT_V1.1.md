# Informe de Integración y Selección de Consensos Adaptativos SDV-SDI (V1.1)

- **Proyecto:** `Project-Alice-SDV-SDI`
- **Responsable de dirección técnica:** Cris
- **Responsable del proyecto (autoridad final):** Will
- **Destinatario previsto (tras auditoría final de Cris):** CodeRabbit
- **Elaboración:** Gemini AI / Antigravity (corrección técnica y documental final sobre la integración de las investigaciones independientes de Alice y Gemini)
- **Versión:** `V1.1` *(última ronda de corrección documental solicitada)*
- **Documento de origen:** `INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.0.md` (commit `2398920f702ed2cbc75ffe6412955ed6ace36930`, rama `main`; **preservado intacto**)
- **Estado:** **Especificación documental sometida a revisión independiente de Cris. NO constituye autorización operativa. NO autoriza implementación, ejecución, descargas, inferencias ni pruebas de audio.**
- **Fecha de elaboración:** 2026-12-19 (referencia local del entorno de generación).

> **Nota breve de versión (V1.0 → V1.1):** Esta versión aplica exclusivamente seis correcciones técnicas y documentales puntuales sobre `V1.0` (precisión matemática de la mediana geométrica en `S09`; tres estados explícitos de elegibilidad en `S06`; separación entre fusión lineal compleja `S08-A` y estimación tipo Wiener `S08-B`; naturaleza de los pesos en `S03`; protección diferenciada y procedencia de salidas base, candidatos e intermedios; y aclaración de que las prioridades `P0`–`P3` no equivalen a autorizaciones operativas), además de una auditoría de coherencia global entre todos los apartados. **No amplía el alcance, no introduce métodos ni módulos nuevos y mantiene intactas las decisiones válidas de `V1.0`.**

---

## 0. Convenciones de evidencia, prioridades y disciplina documental

### 0.1 Esquema unificado de evidencia

Para distinguir rigurosamente entre hechos matemáticos, resultados publicados, deducciones técnicas, hipótesis de diseño e incógnitas (unificando las convenciones previas de Alice `HD/RP/DT/HIP/DES/PVA` y Gemini `[DOC]/[RP]/[DT]/[HIP]/[NC]`), este informe emplea:

| Etiqueta | Significado | Equivalencia Alice / Gemini |
| :--- | :--- | :--- |
| **`[HM]`** | **Hecho matemático:** propiedad demostrable directamente desde definiciones formales de álgebra, análisis, geometría o DSP. | (Implícito en `DT`) / (implícito en `[DT]`) |
| **`[HD]`** | **Hecho documentado:** verificado directamente en fuente primaria, repositorio oficial o documentación interna del proyecto. | `HD` / `[DOC]` |
| **`[RP]`** | **Resultado publicado:** métrica o hallazgo reportado por autores o terceros en literatura revisada o preprints, **no reproducido** en este proyecto. | `RP` / `[RP]` |
| **`[DT]`** | **Deducción técnica:** inferencia lógica de ingeniería derivada de `[HM]`, `[HD]` o `[RP]`. | `DT` / `[DT]` |
| **`[HIP]`** | **Hipótesis de diseño:** propuesta razonada para estudio o validación posterior, sin evidencia experimental propia. | `HIP` / `[HIP]` |
| **`[DES]`** | **Desconocido / no comprobado:** sin evidencia suficiente verificable en las fuentes disponibles. | `DES` / `[NC]` |
| **`[PVA]`** | **Pendiente de validación auditiva:** requiere evaluación perceptual humana controlada en el proyecto. | `PVA` / (implícito en `[HIP]`) |

### 0.2 Significado estricto de las etiquetas de prioridad (`P0`–`P3`)

- **`P0`, `P1`, `P2` y `P3` representan únicamente prioridades o etapas propuestas de diseño** (véase §10).
- **Ninguna etiqueta de prioridad equivale a una autorización operativa** para implementar código, ejecutar procesos, descargar modelos, procesar audio o realizar pruebas sintéticas o reales.
- **Toda autorización operativa deberá ser concedida explícitamente y más adelante por Will**, previa revisión de Cris.

### 0.3 Reglas transversales preservadas

- **No se inventan umbrales, pesos, porcentajes, resultados acústicos ni ganadores.** Los parámetros ajustables futuros se expresan mediante identificadores simbólicos (p. ej., $\theta_{\gamma}$, $\theta_{\phi}$, $\tau_{\max}$, $\theta_{D}$, $\delta_{\text{Huber}}$) marcados como `[DES]`/`[PVA]`.
- **Exclusión absoluta de `librosa`:** no se recomienda, presupone ni utiliza como dependencia en ningún módulo `[HD]`.
- **Independencia conceptual:** no se importan los «seis consensos», nomenclaturas ni fórmulas de `SDV-SDI_SGM` ni de `MQR` `[HD]`.
- **Referencias base preservadas `[HD]`** *(como referencias de comparación y alternativas de respaldo; **no** declaradas ganadoras universales)*:
  - Base **SDV**: *MVSEP Reverb Removal*.
  - Base **SDI**: *MVSEP Karaoke*.
  - Familias observadoras documentadas: *Mel-Band RoFormer* (vocal) y *HT-Demucs FT* (instrumental).
  - Audio objetivo del proyecto: estéreo, 44,1 kHz.

---

## 1. Objetivo y alcance

Este informe integra de manera crítica y selectiva dos investigaciones independientes para `Project-Alice-SDV-SDI`:

- La **investigación de Alice** (rama `Project-Alice`, commit `c45be88c800ad9ef2f9726795a28caa8c006f306`).
- La **investigación de Gemini** (rama `main`, commit `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`).

El objetivo **no** es acumular todos los algoritmos encontrados ni imponer una cadena obligatoria que se ejecute sobre cada canción. El resultado es una **caja de herramientas modular y adaptativa**, con criterios explícitos de activación, condicionamiento, rechazo y salvaguarda, para que **CodeRabbit** —una vez Cris concluya su auditoría y Will autorice la etapa correspondiente— disponga de una especificación coherente y autosuficiente sin tener que reinterpretar dos investigaciones separadas ni inventar decisiones arquitectónicas.

### Alcance explícito

- **Incluido:** comparación crítica, selección individual justificada (`C01`–`C09`), seis correcciones técnicas obligatorias de `V1.1`, seis salvaguardas conceptuales (§9.1–§9.6), protección de salidas base y candidatos (§9.7), regla obligatoria de integridad de archivos finales (§9.8), clasificación de métodos diferidos/experimentales/excluidos (§7), arquitectura modular conceptual (§8), orden propuesto de diseño (§10) y requisitos contractuales para CodeRabbit (§11).
- **Excluido:** implementación de motores, modificación de código de producción, descarga de modelos, ejecución de inferencias, procesamiento de canciones, pruebas sintéticas o reales, declaración de ganadores definitivos, fijación de umbrales/pesos como valores validados y modificación de `V1.0`, de las investigaciones originales o del archivo maestro de continuidad `[HD]`.

---

## 2. Fuentes utilizadas

### 2.1 Investigación original de Alice (rama `Project-Alice`, HEAD `c45be88c800ad9ef2f9726795a28caa8c006f306`, `2026-12-20T05:34:18Z`)

Los cuatro archivos originales fueron consultados íntegramente desde `Project-Alice` `[HD]`:

1. `INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md` (`43.419 B`) — taxonomía plana `M01`–`M14`, respuestas `Q1`–`Q13`, compatibilidades y prototipo mínimo.
2. `MATRIZ_COMPARATIVA_METODOS_CONSENSO_V1.csv` (`5.817 B`) — evaluación comparativa de `M01`–`M14`.
3. `PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md` (`13.935 B`) — estrategias `SDV-S1..S5`, `SDI-S1..S6`, reglas `R1`–`R7` e hipótesis `H-A` a `H-E`.
4. `BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md` (`6.487 B`) — referencias y convenciones de rigor.

### 2.2 Investigación original de Gemini (rama `main`, commit `747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`)

Los cuatro archivos originales permanecen intactos en `docs/investigacion_consensos_gemini/` `[HD]`:

1. `INVESTIGACION_INDEPENDIENTE_CONSENSOS_ADAPTATIVOS_GEMINI_V1.md` (`57.347 B`) — taxonomía de 14 familias matemáticas/arquitectónicas, análisis de 10 indicadores, 3 niveles de adaptación, patologías de fase/transitorios/reverberación y veredicto en 6 puntos.
2. `MATRIZ_METODOS_FUSION_Y_SELECCION_GEMINI_V1.csv` (`7.574 B`) — matriz comparativa de las 14 familias.
3. `PROPUESTA_ARQUITECTURA_ADAPTATIVA_GEMINI_V1.md` (`12.642 B`) — esquema dual asimétrico Nivel 1, verificador previo y hoja de ruta conceptual.
4. `FUENTES_Y_REFERENCIAS_GEMINI_V1.md` (`12.675 B`) — bibliografía verificada y exclusiones.

### 2.3 Versión base integrada y hallazgos bibliográficos preservados (sin alterar originales)

- `docs/integracion_consensos_adaptativos/INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.0.md` (commit `2398920f702ed2cbc75ffe6412955ed6ace36930`) — **intacta**.
- Cuatro incidencias bibliográficas/conceptuales detectadas en los originales de Alice durante la integración (los archivos originales permanecen intactos) `[HD]`:

| Fuente original | Incidencia detectada | Corrección verificada preservada en V1.1 |
| :--- | :--- | :--- |
| Alice — `BIBLIOGRAFIA` #1 | Cita `arXiv:2410.08055` para *Mel-Band RoFormer*. | `arXiv:2410.08055` corresponde a un capítulo de astrofísica (*Surfaces and Interiors*). El identificador real de *Mel-Band RoFormer* (Wang, Lu y Won, 2023) es **`arXiv:2310.01809`**. |
| Alice — `BIBLIOGRAFIA` #3 | Cita `arXiv:2211.00543` para *HT-Demucs*. | `arXiv:2211.00543` corresponde a *Geo-Information Harvesting from Social Media Data*. El identificador real de *HT-Demucs* (Rouard, Massa y Défossez, 2022/2023) es **`arXiv:2211.08553`**. |
| Alice — `BIBLIOGRAFIA` #6 | Cita `arXiv:2509.13302` para *PolarFormer* (audio). | `arXiv:2509.13302` corresponde a cosmología (*DESI quintessence*). El identificador arXiv real de *PolarFormer* (audio) permanece marcado **`[DES]`**. |
| Alice — `M14` | Agrupa `PESQ`, `PEAQ` y `ViSQOL` bajo «métricas sin referencia». | **Incorrecto:** `PESQ`, `PEAQ` y `ViSQOL` son métricas perceptuales **con referencia completa (*full-reference*)**, no métricas sin referencia (véase §9.4). |

*(También se mantienen excluidos los identificadores erróneos `arXiv:2410.22350` —diarización audiovisual, no TUSS; TUSS real es `arXiv:2410.23987`— y `arXiv:2010.02502` —DDIM—.)*

### 2.4 Documentos rectores del proyecto consultados por contexto

- `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` — intacto; decisiones base preservadas.
- `docs/auditoria/correcciones/CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.2.md` y `PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.1.md` — intactos; aclaran *SubRoformer* (CLI oficial documenta salida de 48 kHz; Will observó exportaciones de 44,1 kHz en su flujo; causa y frecuencia interna `[DES]`) y la precaución sobre `anvuew/dereverb_mel_band_roformer` (sin atribuir capacidades entre *checkpoints* no verificados).

---

## 3. Criterios de selección

Cada método fue evaluado frente a nueve criterios, sin seleccionarlo por elegancia matemática ni por simple repetición entre informes:

1. **Utilidad real ante canciones heterogéneas** (voz seca vs. reverberante, arreglos ligeros vs. densos, coros, percusión compleja).
2. **Capacidad de selección contextual** (evitar una receta universal ciega).
3. **Seguridad técnica de combinación** (condiciones verificables de elegibilidad y ruta clara para rechazar fusiones).
4. **Compatibilidad de fase, polaridad, alineación, escala y representación** (y compatibilidad semántica).
5. **Conservación perceptual diferenciada** (SDV: naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación y espacialidad; SDI: reducción de contaminación vocal preservando cuerpo, ataques, transitorios, colas instrumentales y estéreo).
6. **Riesgo de artefactos** (*musical noise*, bombeo tímbrico, *smearing* de transitorios, voces fantasma, pérdida de colas).
7. **Complejidad de implementación y coste operativo** (compatibilidad con modelos remotos de caja negra como MVSEP y análisis local ligero sin `librosa`).
8. **Necesidad y viabilidad de validación perceptual** (`[PVA]`, sin delegar decisiones en métricas automáticas).
9. **Asimetría SDV/SDI** (criterios, prioridades y *fallbacks* independientes).

---

## 4. Comparación crítica de las dos investigaciones

### 4.1 Mapeo de taxonomías (Alice `M01`–`M14` vs. Gemini `M01`–`M14`) y cruce con `V1.1`

Las numeraciones de ambos informes coinciden en tamaño (14) de forma casual; **no** comparten índices. La columna final refleja los identificadores exactos vigentes en `V1.1`:

| Concepto / Línea | Alice (`Project-Alice`) | Gemini (`main`) | Integración en V1.1 |
| :--- | :--- | :--- | :--- |
| Línea base sin combinación | `M01` (`SDV-S1`, `SDI-S1`) | *Fallback* base en `PROPUESTA` | **`S01`** (referencia y respaldo; no ganador universal). |
| Selección por reglas / DCS-DES (`C01`) | `M02` (reglas `R1`–`R7`) | `M06` (DCS/DES) + análisis 10 indicadores | **`S02`** (DCS/DES interpretable sin entrenamiento). |
| Selección aprendida | `M03` + `M13` (MoE) | `M08` (MoE *top-k*) | **Diferida** (§7) por falta de corpus y acceso interno en MVSEP. |
| Ponderación adaptativa / *soft gating* (`C09`) | Implícita parcial + patrón MVSEP (`M04`) | `M07` (*soft gating* interpretable) | **`S03`** (herramienta experimental e interpretable subordinada a selectores; §5). |
| Promedio de formas de onda (`avg_wave`) | `M04(b)` — descartado como primaria | `M01` — *baseline* si $\gamma$ alta | **Excluido como predeterminado** (§4.2, §7). |
| Fusión por máscaras / mapas espectrales (`C04`) | `M04(a)` + `M07` (máscaras suaves) | `M11` (señal vs. máscara vs. selección) | **`S07`** (condicionada a compatibilidad completa y disponibilidad real). |
| Fusión lineal de espectrogramas complejos (`C05` parte A) | `M04(a)` (variante espectral) | `M02` (`avg_fft` complejo) | **`S08-A`** (separada explícitamente de Wiener; no predeterminada). |
| Estimación tipo Wiener / MWF (`C05` parte B) | `M05` (Wiener simplificado como primaria) | `M04` (MWF diferido/riesgoso) | **`S08-B`** (**diferida**; exige especificación matemática completa; §9.3). |
| Estimadores robustos (`C06`) | `M06` (mediana/min/max por bin) | `M03` (min/max) + `M05` (Huber, Weiszfeld) | **`S09`** (Huber y mediana geométrica compleja con $M \ge 3$ diversos; `min`/`max` excluidos como principal). |
| Diagnóstico de desacuerdo (`C02`) | `M08` (mapas de desacuerdo) | `M09` (Krogh–Vedelsby / varianza) | **`S04`** (observador puro; nunca votación mayoritaria). |
| Auditoría del residual (`C03`) | `M09` (bandera diagnóstica) | Monitor `R` en `PROPUESTA` | **`S05`** (solo lectura, tras congelado de finales; §9.8). |
| Adaptación global vs. secciones (`C08`) | `M10` + `M12` | `M12` (N1 / N2 / N3) | **`S11`** (N1 primero; N2 diferido; N3 excluido inicialmente). |
| Fusión entre bandas / multirresolución | `M11` (experimental) | Subvariante multibanda de `M02` | **Experimental / Diferida** (§7). |
| Asimetría SDV vs. SDI (`C07`) | §2, `Q11`, `SDV-S1..S5`, `SDI-S1..S6` | `M13` (enrutamiento asimétrico) | **`S10`** (pilar estructural obligatorio). |
| Coherencia de fase y *Mid/Side* | Advertencia cualitativa (`Q6`, MVSEP) | `M14` (compuerta $|\gamma|$ y *Mid/Side*) | **`S06`** (3 estados A/B/C; fase relativa y *Mid/Side* neutro; §9.1, §9.5). |
| Calibración *post-hoc* | No tratada | `M10` (*Temperature Scaling*, isotónica, *rank*) | **Diferida** (§7) por ausencia de datos y *logits* nativos en WAV. |
| Métricas automáticas como decisores | `M14` (clasificadas erróneamente como NR) | Torcoli (2021) / Cano (2016) / MUSHRA | **Excluido como decisor**; corregida clasificación *full-reference* (§9.4). |

### 4.2 Contradicciones reales y aportes preservados

1. **`avg_wave` (Alice `M04(b)` vs. Gemini `M01`):** no será el mecanismo predeterminado por riesgo de cancelación de fase y filtrado peine ante desfases o retardos dependientes de frecuencia `[DT]`. Solo podría contrastarse de forma experimental si supera `S06` (`Estado A` o `Estado B` re-verificado).
2. **Wiener y fusión compleja (Alice `M05` vs. Gemini `M04`):** en `V1.1` quedan **estrictamente separados** en **`S08-A`** (fusión lineal compleja compatible, no predeterminada) y **`S08-B`** (estimación basada en Wiener / MWF, **diferida** hasta contar con especificación matemática completa; §9.3).
3. **Política ante desacuerdo en SDI (Alice `Q11` vs. Gemini §5.3):** ante desacuerdo alto o evidencia insuficiente, el selector **rechaza la fusión y conserva un único candidato íntegro**. En SDV la duda favorece conservación vocal y de colas; en SDI la duda favorece reducción de contaminación vocal **solo** cuando no exista riesgo evidente de destruir ataques, transitorios o cuerpo `[DT]` `[HIP]`.
4. **Aportes verificados de Alice preservados `[HD]`/`[RP]`:**
   - `Bandit v2` en MVSEP es un nombre de modelo cinematográfico (habla/música/SFX), **no** un algoritmo de selección tipo *multi-armed bandit* `[HD]`.
   - La familia `dry/other` representa una **partición ternaria** (`voz seca` vs. `coros + reverb`), no `voz total` vs. `instrumental` `[RP]`/`[HD]`.
   - El coste de cuota y tiempo en MVSEP es una restricción operativa real al solicitar $M \ge 3$ separaciones `[HD]`.
5. **Aportes de rigor corregidos sobre ambos informes:** precisión de la mediana geométrica para $M = 2$ (`S09`), tres estados explícitos de elegibilidad (`S06`), insuficiencia de $|\gamma_{ab}|$ (§9.1), carácter neutro de *Mid/Side* (§9.5), límites de alineación y niveles (§9.6), naturaleza de los pesos en `S03`, protección de salidas base/candidatos (§9.7) y corrección de IDs `arXiv` y clasificación *full-reference* (§2.3, §9.4).

---

## 5. Métodos seleccionados y justificación individual (caja de herramientas)

> **Principio operativo:** los **12 ítems de especificación (`S01`–`S07`, `S08-A`, `S08-B`, `S09`–`S11`)** representan una **caja de herramientas modular**, **NO** una cadena obligatoria. Una canción sencilla puede resolverse únicamente con `S01` y los observadores `S04`, `S05` y `S06`. `S08-B` se mantiene documentada en esta sección para trazabilidad individual pero **clasificada como diferida** (no bloquea las fases iniciales).

### Resumen rápido de la selección

| ID | Método / Módulo | Línea | Tipo | Prioridad propuesta *(no autorización)* | Estado / Rol |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`S01`** | Línea base directa por objetivo (sin fusión) | Base | Estructural | **P0** | Referencia de comparación y respaldo (no ganadora universal). |
| **`S02`** | Selección adaptativa por características + DCS/DES interpretable | `C01` | Decisión | **P1** | Enrutamiento explicable Nivel 1 (sin entrenamiento). |
| **`S03`** | Ponderación adaptativa y *soft gating* interpretable | `C09` | Pesos intermedios | **P2** | Experimental e interpretable; subordinado a selectores. |
| **`S04`** | Diagnóstico de acuerdo/desacuerdo e incertidumbre | `C02` | Observador | **P0** | Mapa de incertidumbre (no produce audio). |
| **`S05`** | Auditoría diagnóstica del residual `R = Mix - (SDV + SDI)` | `C03` | Observador | **P0** | Solo lectura, tras congelado de finales (§9.8). |
| **`S06`** | Verificador de elegibilidad e integridad (Estados A / B / C) | §5.A/E/F | Salvaguarda | **P0** | Compuerta previa física, temporal, de fase y semántica. |
| **`S07`** | Fusión condicionada mediante máscaras o mapas espectrales compatibles | `C04` | Fusión opcional | **P2** | Solo bajo compatibilidad completa y disponibilidad real. |
| **`S08-A`** | Fusión lineal de representaciones complejas compatibles | `C05` | Fusión opcional | **P2** | Experimental acotada; **no** predeterminada y **no** es Wiener. |
| **`S08-B`** | Estimación basada en Wiener / Wiener multicanal (MWF) | `C05` | **Diferida** | **Diferida (sin bloqueo)** | Exige especificación matemática completa previa (§9.3). |
| **`S09`** | Estimadores robustos: Huber y mediana geométrica compleja ($M \ge 3$) | `C06` | Fusión opcional | **P2** | Condicionada a diversidad real y continuidad TF. |
| **`S10`** | Arquitectura independiente y asimétrica SDV/SDI | `C07` | Estructural | **P0** | Separa objetivos, criterios, prioridades y *fallbacks*. |
| **`S11`** | Adaptación global (Nivel 1) con extensión condicionada por secciones (Nivel 2) | `C08` | Gobernanza | **P1 (N1) / P3 (N2 diferido)** | Evita conmutaciones prematuras y cuadro a cuadro. |

---

### `S01` — Línea base directa por objetivo (sin combinación)

- **Identificador:** `S01`
- **Investigación de origen:** Alice `M01` (`SDV-S1`, `SDI-S1`) + Gemini *fallback* base (`PROPUESTA`).
- **Objetivo:** Entregar la salida directa de la familia base de cada rama sin aplicar fusión, sirviendo como referencia de comparación y alternativa de respaldo intacta.
- **Problema que resuelve:** Garantiza un punto de comparación reproducible libre de artefactos de combinación y un respaldo inalterado cuando el selector rechaza una fusión. **No se declara ganadora universal.**
- **Aplicabilidad a SDV:** Alta como referencia/respaldo (*MVSEP Reverb Removal* `[HD]`).
- **Aplicabilidad a SDI:** Alta como referencia/respaldo (*MVSEP Karaoke* `[HD]`).
- **Entradas y representaciones necesarias:** Salida base original estéreo (objetivo 44,1 kHz) de cada rama, protegida contra sobrescritura (§9.7).
- **Condiciones de activación:** Siempre disponible; activa cuando solo hay 1 candidato, cuando una canción no justifica fusión o cuando `S06`/`S04`/el selector emiten rechazo (`Estado C`).
- **Condiciones de rechazo:** Corrupción técnica del archivo de entrada (lectura fallida o truncamiento).
- **Riesgos:** Conserva íntegramente los sesgos propios del modelo base `[DT]`.
- **Dependencias:** Verificación básica de integridad de cabecera (`M1`/`S06`).
- **Prioridad propuesta:** **P0** *(no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HD]` existencia de las bases en MVSEP; `[RP]` referencia comparativa frente a ensambles en MSS (`arXiv:2410.20773`, sin extrapolar resultados numéricos a este proyecto); `[PVA]` desempeño perceptual en canciones del proyecto.

---

### `S02` — Selección adaptativa por características + DCS/DES interpretable (`C01`)

- **Identificador:** `S02`
- **Investigación de origen:** Alice `M02` (reglas `R1`–`R7`) + Gemini `M06` (DCS/DES conceptual) y análisis de 10 indicadores.
- **Objetivo:** Elegir un candidato individual (DCS) o un subconjunto elegible (DES) por canción a partir de descriptores físicos y musicales interpretables, sin entrenamiento profundo.
- **Problema que resuelve:** Permite adaptar la estrategia a perfiles acústicos distintos (voz seca vs. reverberante, arreglo ligero vs. denso, coros, percusión crítica, cambios de arreglo) evitando imponer una única técnica a todos los casos.
- **Aplicabilidad a SDV:** Alta potencial (`[HIP]`/`[PVA]`) para elegir candidatos conservadores ante reverberación extensa, coros o voz expresiva.
- **Aplicabilidad a SDI:** Alta potencial (`[HIP]`/`[PVA]`) para priorizar limpieza vocal en mezclas densas o protección de transitorios cuando dominan batería/ataques.
- **Entradas y representaciones necesarias:** Mezcla $X$ y (opcionalmente) estimaciones intermedias en `float32/float64` sin `librosa` (`numpy`, `scipy`, `soundfile`). Descriptores candidatos: densidad instrumental relativa, distribución espectral, indicios de reverberación/colas, indicios de coros/dobles voces, distribución estéreo (*Mid/Side* neutro, §9.5), dinámica/cambios de arreglo y transitorios `[DT]`.
- **Condiciones de activación:** Al menos 2 candidatos semánticamente válidos registrados en `M1` y descriptores calculables con estabilidad razonable en Nivel 1.
- **Condiciones de rechazo:** Descriptores ambiguos o poco fiables (p. ej., mezcla hipercomprimida que falsea densidad, *pads*/guitarras sostenidas que confunden reverberación, o instrumentos confundibles con la voz) o canción fuera de la cobertura de las reglas. Ante rechazo → `S01` o selección documentada sin fusión.
- **Riesgos:** Sobreajuste de reglas manuales a pocas canciones de referencia; falsos positivos en análisis ciego `[DT]`.
- **Dependencias:** `S06` (integridad y compatibilidad semántica); `S04` (opcional para auditar discrepancia); `S11` (Nivel 1).
- **Prioridad propuesta:** **P1** *(no equivale a autorización operativa; la variante DCS/DES aprendida queda **diferida** en §7)*.
- **Estado de evidencia:** `[RP]` marco conceptual DCS/DES en Britto, Sabourin y Oliveira (2014); `[RP]` respaldo indirecto del condicionamiento por actividad (`MRX-C`, `arXiv:2212.07327`) y especialización por dominio/fuente (`hal-02379796`); `[DT]`/`[HIP]` reglas sin entrenamiento; `[DES]` umbrales y eficacia de descriptores; `[PVA]`.

---

### `S03` — Ponderación adaptativa y *soft gating* interpretable (`C09`)

- **Identificador:** `S03`
- **Investigación de origen:** Gemini `M07` (*soft gating* interpretable) + patrón documentado de ponderación asimétrica fija líder/atenuadores de MVSEP en Alice `M04` `[HD]`.
- **Objetivo:** Calcular pesos continuos y auditables $w_m(\mathbf{z}) \ge 0$, $\sum w_m = 1$ entre **estimaciones o representaciones intermedias elegibles** usando funciones explícitas y transparentes de los descriptores $\mathbf{z}$, como herramienta experimental e interpretable subordinada a los selectores `M4`/`M5`.
- **Problema que resuelve:** Permite ponderaciones graduadas entre candidatos compatibles cuando una selección binaria estricta resulte demasiado rígida y exista justificación previa para fusionar.
- **Aplicabilidad a SDV:** Experimental / media potencial (`[HIP]`/`[PVA]`), siempre subordinada al selector `M4`.
- **Aplicabilidad a SDI:** Experimental / media potencial (`[HIP]`/`[PVA]`), siempre subordinada al selector `M5`.
- **Entradas y representaciones necesarias:** Vector de descriptores $\mathbf{z}$ de `M2`, lista de candidatos elegibles (`Estado A`, o `Estado B` ya transformado y re-verificado en `S06`), y forma funcional explícita auditable (sin red neuronal oculta).
- **Condiciones de activación:** Decisión previa del selector (`M4` o `M5`) aprobando que **sí** procede fusionar; candidatos en `Estado A` (o `Estado B` re-verificado); fórmula y parámetros declarados como experimentales/pendientes de calibración.
- **Condiciones de rechazo:** Información insuficiente o descriptores ambiguos; `Estado C` en `S06`; desacuerdo alto no resuelto en `S04`; calidad claramente desigual entre candidatos; o intento de interpretar los pesos como puntuación de calidad absoluta. Ante rechazo → selección individual (`S02` o `S01`).
- **Riesgos y naturaleza obligatoria de los pesos `[DT]`:**
  1. Los pesos de *soft gating* son **parámetros de decisión sobre candidatos intermedios, NO mediciones directas de calidad perceptual**. Que un candidato reciba mayor peso **no demuestra** que suene mejor.
  2. Deben ser **interpretables y registrables** en `M8`.
  3. Sus reglas deben poder **auditarse** por humanos.
  4. Umbrales y parámetros permanecen **pendientes de calibración (`[DES]`)**; **no** se presentan como valores validados.
  5. **Prohibido** convertirlos en puntuaciones absolutas de naturalidad vocal o limpieza instrumental.
  6. Deben poder **rechazarse** cuando la evidencia sea insuficiente.
  7. Su utilidad deberá contrastarse mediante **evaluación auditiva posterior (`[PVA]`)**.
  8. **Nunca** autorizan normalizar ni modificar archivos finales `SDV`/`SDI` (§9.8).
- **Dependencias:** `S02`, `S04`, `S06` y aprobación explícita de `M4`/`M5`.
- **Prioridad propuesta:** **P2** *(herramienta experimental opcional; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HD]` existencia en producción de ponderación asimétrica fija en MVSEP (BS-RoFormer, SCNet, Mel-Band); `[DT]`/`[HIP]` extensión adaptativa interpretable; `[DES]` forma funcional y parámetros óptimos; `[PVA]`.

---

### `S04` — Diagnóstico de acuerdo y desacuerdo entre modelos (`C02`)

- **Identificador:** `S04`
- **Investigación de origen:** Alice `M08` + Gemini `M09` (solo dispersión/varianza *training-free*; la incertidumbre heteroscedástica aprendida queda excluida por requerir entrenamiento interno).
- **Objetivo:** Generar mapas y resúmenes diagnósticos de acuerdo/desacuerdo inter-modelo (en modo solo observador) para señalar incertidumbre epistémica, detectar zonas conflictivas y apoyar la decisión de rechazar fusiones o pedir revisión auditiva.
- **Problema que resuelve:** Evita promediar a ciegas cuando dos modelos interpretan de forma contradictoria la misma región musical.
- **Aplicabilidad a SDV:** Alta como observador puro (detecta regiones sensibles: respiraciones, vibrato, coros tenues, colas).
- **Aplicabilidad a SDI:** Alta como observador puro (detecta posible contaminación vocal residual o conflicto con solos similares a la voz).
- **Entradas y representaciones necesarias:** Candidatos verificados y etiquetados por `S06` (incluyendo **parentesco arquitectónico** declarado para advertir posible correlación de errores).
- **Condiciones de activación:** Existencia de $\ge 2$ candidatos semánticamente comparables para una rama.
- **Condiciones de rechazo:** No genera audio; solo se omite la comparación cuantitativa si `S06` declara incompatibilidad semántica grave (comparar voz seca con voz reverberante mide diferencia de definición de tarea, no incertidumbre).
- **Riesgos:** **No usar votación mayoritaria como sinónimo de calidad.** Según la descomposición de ambigüedad de Krogh y Vedelsby (1995) `[RP]`/`[HM]`, si varios modelos comparten arquitectura o corpus de entrenamiento pueden coincidir en el mismo error (*falso acuerdo / falsa confianza*). Además, el desacuerdo alto **no indica cuál modelo acierta** `[DT]`.
- **Dependencias:** `S06` (alineación, compatibilidad semántica y metadatos arquitectónicos).
- **Prioridad propuesta:** **P0** *(observador obligatorio; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HM]`/`[RP]` Krogh y Vedelsby (1995); `[RP]` Lakshminarayanan et al. (2017, `arXiv:1612.01474`) sobre dispersión de ensambles como *proxy* imperfecto de incertidumbre; `[DT]` límite por correlación de errores; `[DES]` umbrales $\theta_{D}$; `[PVA]`.

---

### `S05` — Auditoría diagnóstica del residual (`C03`)

- **Identificador:** `S05`
- **Investigación de origen:** Alice `M09` + Gemini monitor `R` (`PROPUESTA`).
- **Objetivo:** Calcular y analizar $R = \text{Mix} - (\text{SDV}_{\text{cerrado}} + \text{SDI}_{\text{cerrado}})$ exclusivamente como **diagnóstico posterior de solo lectura** sobre las salidas finales exactas y congeladas (§9.8).
- **Problema que resuelve:** Alerta sobre posibles pérdidas simultáneas (respiraciones, colas, transitorios o contenido tonal no reclamado por ninguna rama) o excesos/duplicaciones energéticas sin requerir referencia limpia (*ground truth*).
- **Aplicabilidad a SDV:** Alta como alerta (posible amputación de colas/respiraciones ausentes también en SDI).
- **Aplicabilidad a SDI:** Alta como alerta (posible pérdida de ataques o cuerpo instrumental).
- **Entradas y representaciones necesarias:** Mezcla original exacta `Mix` y archivos **finales, cerrados y congelados** `SDV` y `SDI` (verificados por hash SHA-256).
- **Condiciones de activación:** Obligatorio **después** de cerrar y congelar `SDV` y `SDI`.
- **Condiciones de rechazo:** Si formatos o longitudes no coinciden para la resta exacta, registrar `AUDITORIA_RESIDUAL_NO_COMPUTABLE` **sin alterar** `SDV` ni `SDI`.
- **Riesgos:** El residual mezcla causas legítimas y pérdidas reales. **Queda estrictamente prohibido reintegrarlo automáticamente o modificar `SDV`/`SDI` para minimizarlo** (§9.8) `[HD]` `[DT]`.
- **Dependencias:** Cierre y congelado inmutable de `SDV` y `SDI`; registro `M8`.
- **Prioridad propuesta:** **P0** *(solo lectura post-congelado; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HM]`/`[DT]` propiedad algebraica exacta; `[HIP]` utilidad diagnóstica por banda/región; `[DES]` umbrales de alerta; `[PVA]`.

---

### `S06` — Verificador de elegibilidad, integridad, compatibilidad semántica, fase relativa y *Mid/Side*

- **Identificador:** `S06`
- **Investigación de origen:** Síntesis de Gemini `M14` + `PROPUESTA` §3 + Alice `§1.1` / `§4-Q6` + correcciones obligatorias §5.A/B/E/F y corrección V1.1 §3.
- **Objetivo:** Funcionar como **verificador de elegibilidad para fusión** (permitir, condicionar o rechazar operaciones; **no** como corrector automático indiscriminado), clasificando cada par/grupo de candidatos en **exactamente tres estados**:
  - **Estado A — `APTO PARA FUSIÓN`:** cumple las condiciones semánticas, temporales, de representación, escala y compatibilidad de fase necesarias para la operación de fusión elegida.
  - **Estado B — `APTO TRAS TRANSFORMACIÓN INTERMEDIA`:** existe una incompatibilidad identificada que *podría* corregirse mediante una transformación técnicamente justificada **sobre representaciones intermedias**. Toda transformación debe: (1) estar permitida por las reglas del proyecto, (2) tener propósito explícito, (3) ser limitada y documentada en `M8`, (4) **no** modificar archivos finales ni sobrescribir la salida base (§9.7), y (5) ir seguida de una **nueva comprobación completa en `S06`** antes de pasar a `Estado A` o `Estado C`. *(No se asume que una transformación intermedia sea siempre posible o conveniente.)*
  - **Estado C — `NO APTO PARA FUSIÓN`:** la incompatibilidad no puede resolverse con seguridad o la evidencia disponible es insuficiente; el selector **debe rechazar la fusión** y recurrir a selección individual o *fallback* (`S02`/`S01`).
- **Problema que resuelve:** Evita fusiones destructivas causadas por incompatibilidad semántica, diferencias ocultas de `sr`/duración/escala/representación, polaridad opuesta, retardos o inestabilidad local de fase —sin bloquear artificialmente casos cuya diferencia intermedia sea legítima y corregible de forma controlada—.
- **Aplicabilidad a SDV:** Alta (protege fase, espacialidad, colas y evita mezclar voz seca con voz reverberante).
- **Aplicabilidad a SDI:** Alta (protege polaridad, ataques estéreo y evita mezclar objetivos incompatibles).
- **Entradas y representaciones necesarias:** Cabeceras WAV reales (`sr`, canales, bits, muestras; nunca asumir `sr` por nombre del modelo —recordar *SubRoformer* 48 kHz CLI vs. 44,1 kHz observado `[HD]`/`[DES]`—), etiquetas semánticas declaradas por cada candidato y análisis ligero en `float32/float64` (sin `librosa`): **fase relativa**, **polaridad**, **retardo residual**, **estabilidad local en tiempo y frecuencia**, **compatibilidad semántica**, **escala y representación**, y *Mid/Side* como descriptor espacial neutro (§9.5).
- **Condiciones de activación:** Se ejecuta **siempre** antes de `S02`, `S03`, `S04`, `S07`, `S08-A` y `S09`.
- **Condiciones de rechazo (`Estado C`):** Incompatibilidad semántica no resuelta, *drift* temporal o desfase dependiente de frecuencia no corregible de forma segura, representación incompatible sin mapeo válido, falta de evidencia suficiente, o fracaso de la re-verificación tras una transformación intermedia `Estado B`.
- **Riesgos y aclaración sobre criterios de fase:**
  - Expresiones como `cos(Δφ) ≤ 0` o cualquier criterio de fase, coherencia o retardo son **criterios potenciales de diseño, NO límites universales demostrados**. No se fijan umbrales numéricos definitivos (`[DES]`).
  - **Una coherencia elevada (en magnitud o incluso con fase próxima a cero) NO demuestra calidad, independencia ni ausencia de errores compartidos** `[DT]`.
  - La alineación temporal o la igualación de niveles **no** garantizan compatibilidad automática (§9.6).
- **Dependencias:** Ninguna (módulo raíz).
- **Prioridad propuesta:** **P0** *(no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HM]` propiedades de coherencia compleja e interferencia destructiva (p. ej., fase opuesta $\Delta\phi=\pi$ produce $|\gamma|=1$ y cancelación total); `[HD]` discrepancia *SubRoformer* y partición ternaria `dry/other`; `[DT]` clasificación operativa en tres estados; `[DES]` umbrales definitivos $\theta_{\gamma}, \theta_{\phi}, \tau_{\max}$.

---

### `S07` — Fusión condicionada mediante máscaras o mapas espectrales compatibles (`C04`)

- **Identificador:** `S07`
- **Investigación de origen:** Alice `M07` (máscaras suaves) + Gemini `M11` (señal vs. máscara vs. selección).
- **Objetivo:** Combinar máscaras suaves o mapas de ganancia **intermedios** únicamente cuando procedan de candidatos compatibles en significado, representación y geometría tiempo-frecuencia.
- **Problema que resuelve:** Reduce varianza de las decisiones de atenuación/retención en el espacio de máscaras cuando estas son nativas y compatibles.
- **Aplicabilidad a SDV:** Media potencial (`[HIP]`/`[PVA]`), solo con el mismo objetivo vocal y protegiendo colas de reverberación.
- **Aplicabilidad a SDI:** Media-Alta potencial (`[HIP]`/`[PVA]`), solo entre candidatos instrumentales de máscara compatible.
- **Entradas y representaciones necesarias:** Máscaras o mapas de ganancia que cumplan simultáneamente compatibilidad: (1) **semántica**, (2) **espectral**, (3) **temporal** (`n_fft`, *hop*, ventana y alineación de *frames*), (4) **de fase** (explicitando y justificando qué fase se usa en reconstrucción; heredar la fase de la mezcla $X$ contamina solapamientos densos `[DT]`) y (5) **de representación** (no mezclar máscaras reales con complejas ni forzar máscaras desde modelos latentes sin máscaras como *DeFormer*, `arXiv:2612.27220` `[RP]`).
- **Condiciones de activación:** `S06` en `Estado A` (o `Estado B` transformado y re-verificado a `Estado A`) verificando las cinco compatibilidades anteriores, y disponibilidad real de máscaras nativas.
- **Condiciones de rechazo:** Ausencia de máscaras nativas (p. ej., solo exportaciones WAV de caja negra MVSEP donde $\hat{Y}/X$ introduce supuestos de fase), incompatibilidad TF/semántica/de representación (`Estado C`), o desacuerdo alto en `S04`. Ante rechazo → `S02`/`S01`.
- **Riesgos:** Contaminación por fase de mezcla y atenuación de matices tenues (respiraciones/colas) en *bins* discrepantes `[DT]`.
- **Dependencias:** `S06`, `S04`, aprobación de `M4`/`M5`.
- **Prioridad propuesta:** **P2** *(opcional condicionada; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[DT]` condiciones TF/fase/representación; `[RP]` existencia de modelos latentes sin máscaras (`DeFormer`, `arXiv:2612.27220`); `[DES]` acceso real a máscaras nativas en MVSEP; `[PVA]`.

---

### `S08-A` — Fusión lineal de representaciones complejas compatibles (`C05` — modalidad A)

- **Identificador:** `S08-A` *(separada explícitamente de `S08-B`)*
- **Investigación de origen:** Gemini `M02` (variante compleja cartesiana) + Alice `M04(a)` (variante espectral, corrigiendo que **no** equivale a Wiener).
- **Objetivo:** Evaluar, de manera experimental y controlada, la combinación lineal ponderada de espectrogramas complejos STFT $\hat{Y} = \sum_m w_m Y^{(m)}$ cuando los candidatos son plenamente compatibles.
- **Problema que resuelve:** Ofrece una vía explícita en dominio complejo cuando se desea inspeccionar o combinar representaciones STFT compatibles (con pesos auditables provenientes de `S03` o fijos declarados) **sin confundirla jamás con un filtro de Wiener**.
- **Aplicabilidad a SDV:** Experimental / cautelosa (`[HIP]`/`[PVA]`). **No debe ser el comportamiento predeterminado.**
- **Aplicabilidad a SDI:** Experimental / cautelosa (`[HIP]`/`[PVA]`). **No debe ser el comportamiento predeterminado.**
- **Entradas y representaciones necesarias:** Espectrogramas complejos con parámetros STFT idénticos (ventana, `n_fft`, `hop`, reconstrucción consistente), obtenidos de candidatos que persigan el **mismo objetivo semántico**, con **representación compatible**, **fase relativa y alineación adecuadas**, **escala comparable** y **justificación explícita** para combinarlos.
- **Condiciones de activación:** `S06` en `Estado A` (o `Estado B` re-verificado a `Estado A`), desacuerdo controlado (`S04`) y decisión explícita de `M4` o `M5`.
- **Condiciones de rechazo:** Cualquier `Estado C` en `S06`, incompatibilidad STFT o semántica, escala no comparable, desacuerdo alto en `S04`, o ausencia de justificación registrada en `M8`. Ante rechazo → `S02`/`S01`.
- **Riesgos:** **Una combinación compleja lineal NO equivale automáticamente a una fusión de calidad** `[DT]`: puede atenuar detalles idiosincráticos (respiraciones, colas), suavizar transitorios o generar artefactos de borde/reconstrucción si las representaciones difieren mínimamente. *(Nota matemática `[HM]`: si la STFT es idéntica, lineal y de reconstrucción perfecta, la combinación lineal compleja coincide con la combinación lineal temporal salvo efectos de borde; por ello hereda riesgos de fase si `S06` no es riguroso.)*
- **Dependencias:** `S06`, `S04`, aprobación explícita de `M4`/`M5`.
- **Prioridad propuesta:** **P2** *(experimental acotada, no predeterminada; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HM]` linealidad de la STFT/iSTFT con reconstrucción perfecta; `[DT]` condiciones necesarias y ausencia de garantía automática de calidad; `[DES]` mejora perceptual frente a `S01`/`S02`; `[PVA]`.

---

### `S08-B` — Estimación basada en Wiener / Wiener multicanal (`C05` — modalidad B, **diferida**)

- **Identificador:** `S08-B` *(separada explícitamente de `S08-A`)*
- **Investigación de origen:** Alice `M05` (resumen simplificado corregido) + Gemini `M04` (análisis de MWF y tensiones con reverberación difusa y residual).
- **Objetivo:** Documentar y mantener **diferida** la línea de filtrado de Wiener / Wiener multicanal (MWF) hasta contar con una especificación matemática completa y justificación empírica de que las opciones más simples no bastan.
- **Problema que resuelve:** Proyección estadística MMSE coherente cuando se dispone de estimaciones fiables de todas las fuentes complementarias y de su estructura espacial.
- **Aplicabilidad a SDV:** No activa en etapas iniciales; tensión conceptual con reverberación difusa y residual libre `[DT]`.
- **Aplicabilidad a SDI:** No activa en etapas iniciales; misma salvedad sobre reverberación difusa y restricción aditiva `[DT]`.
- **Entradas y representaciones necesarias (especificación mínima obligatoria previa a cualquier implementación — véase §9.3):**
  1. Modelo de mezcla explícito (cobertura de **todas** las fuentes complementarias).
  2. Estimación de densidades espectrales de potencia (**PSD**).
  3. **Covarianzas espaciales (SCM)** (en estéreo multicanal, $R_j(f,\tau) \in \mathbb{C}^{2\times 2}$).
  4. Política de **regularización** y condicionamiento numérico.
  5. **Ponderaciones** entre estimaciones múltiples.
  6. **Tratamiento de fase** formal (no elegir una fase arbitraria tras promediar potencias).
  7. Parámetros de **reconstrucción STFT/iSTFT** consistente.
  8. Tratamiento explícito de **fuentes difusas y reverberación**.
  9. Análisis de las **consecuencias sobre la relación entre fuentes estimadas y el residual** (la restricción $\sum \hat{S}_j = X$ entra en tensión con la política de residual exclusivamente diagnóstico del proyecto).
- **Condiciones de activación:** **No activa** en las primeras fases. Solo podrá reconsiderarse tras cerrar una especificación matemática completa aprobada por Cris y demostrar una carencia concreta en `S01`/`S02`/`S07`/`S08-A`/`S09`.
- **Condiciones de rechazo:** Cualquier intento de implementarla como «promedio de potencias + fase elegida arbitrariamente» o sin los 9 elementos anteriores.
- **Riesgos:** Distorsión de colas difusas, reparto indebido de energía ante PSD/SCM erróneas, sobrecoste numérico y acoplamiento forzado del residual `[DT]`.
- **Dependencias:** Especificación matemática formal independiente (**no bloquea** las Fases 1–4 ni el diseño inicial).
- **Prioridad propuesta:** **Diferida (no bloquea primeras fases; no equivale a autorización operativa).**
- **Estado de evidencia:** `[RP]` Nugraha, Liutkus y Vincent (2016) y Uhlich et al. (2017) en benchmarks clásicos de 4 *stems*; `[DT]` requisitos formales y tensiones con el proyecto; `[DES]` desempeño perceptual en SDV-SDI; `[PVA]`.

---

### `S09` — Estimadores robustos: Huber y mediana geométrica compleja (`C06`)

- **Identificador:** `S09`
- **Investigación de origen:** Gemini `M05` (Huber y mediana geométrica de Weiszfeld en $\mathbb{C}$), separada de los extremos `min`/`max` por *bin* (Alice `M06`, Gemini `M03`).
- **Objetivo:** Proveer una opción de fusión resistente a artefactos aislados (*outliers*) **exclusivamente** cuando existan **$M \ge 3$ candidatos comparables y suficientemente diversos**.
- **Problema que resuelve:** Acota la influencia de un defecto puntual presente en *un solo* modelo cuando las demás estimaciones coinciden.
- **Aplicabilidad a SDV:** Experimental / condicional (`[HIP]`/`[PVA]`). **No se afirma que Huber o la mediana geométrica mejoren automáticamente la calidad perceptual.**
- **Aplicabilidad a SDI:** Experimental / condicional (`[HIP]`/`[PVA]`), con la misma salvedad perceptual.
- **Entradas y representaciones necesarias:**
  - **$M \ge 3$** candidatos comparables, en `Estado A` (o `Estado B` re-verificado en `S06`), con documentación explícita de su **diversidad arquitectónica**. *(Advertencia obligatoria: tres checkpoints distintos **NO** garantizan tres fuentes de información independientes.)*
  - **Definición geométrica y dimensional obligatoria para representaciones complejas:** especificar exactamente (a) qué **distancia** se minimiza (p. ej., norma euclídea $L_2$ en $\mathbb{C} \cong \mathbb{R}^2$ frente a métricas por componente real/imaginario —esta última no es invariante ante rotaciones de fase—), (b) qué **representación** se emplea (STFT idéntica, parámetros explícitos o dominio temporal) y (c) el **tratamiento de dimensiones** (por *bin* escalar de cada canal $L/R$, vector acoplado estéreo $\mathbb{C}^2 \cong \mathbb{R}^4$, o bloque/región TF).
  - Para **Huber**, definición explícita y no validada del parámetro de transición $\delta_{\text{Huber}}$ (`[DES]`).
- **Precisión matemática obligatoria para $M = 2$ (`[HM]`):**
  - Para **dos puntos distintos** $a \neq b$, la suma de distancias $\|z - a\|_2 + \|z - b\|_2$ se minimiza en **cualquier punto del segmento cerrado** que los une. Por tanto, **la mediana geométrica NO tiene solución única para dos candidatos distintos**.
  - El punto medio $(a + b)/2$ puede adoptarse como una **convención específica**, pero **no** debe presentarse como la definición general de la mediana geométrica (ni decirse que esta «colapsa al promedio»).
  - Por este motivo y para disponer de mayoría real frente a un *outlier*, `S09` mantiene como condición estricta **$M \ge 3$**.
- **Condiciones de activación:** $M \ge 3$ + `Estado A` en `S06` + diversidad documentada + especificación explícita de distancia, representación, dimensiones y política de continuidad TF.
- **Condiciones de rechazo:** $M < 3$, ausencia de diversidad real (riesgo de errores correlacionados), `Estado C` en `S06`, candidato de calidad inferior, o falta de especificación geométrica/continuidad. Ante rechazo → `S02`/`S01`.
- **Riesgos:**
  1. **Aplicación independiente por *bin*:** operar *bin a bin* sin atender continuidad temporal y espectral puede introducir **discontinuidades, *musical noise*, alteraciones de transitorios o pérdida de colas** `[DT]`. Cualquier aplicación por regiones debe considerar continuidad temporal y espectral (sin inventar una solución universal `[DES]`).
  2. **Error mayoritario compartido:** si 2 de 3 modelos comparten el mismo error, Huber y la mediana geométrica **ratifican el error mayoritario** y descartan al único candidato acertado `[DT]`.
  3. **Sin promesa de mejora perceptual:** su eventual ventaja frente a `S01`/`S02` es estrictamente `[PVA]`.
- **Dependencias:** `S06`, `S04`, y coste operativo/cuota de $\ge 3$ separaciones remotas (MVSEP `[HD]`).
- **Prioridad propuesta:** **P2** *(opcional condicionada; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HM]` no unicidad de la mediana geométrica para $M = 2$ puntos distintos; `[RP]` Huber (1964) y Weiszfeld (1937); `[HD]` nota de `ZFTurbo/ensemble.py` de que `median_fft` requiere $\ge 3$ entradas; `[DT]` riesgos *bin a bin* y error mayoritario; `[DES]` $\delta_{\text{Huber}}$ y política de continuidad; `[PVA]`.

---

### `S10` — Arquitectura independiente y asimétrica SDV/SDI (`C07`)

- **Identificador:** `S10`
- **Investigación de origen:** Alice §2 / `Q11` + Gemini `M13` (enrutamiento asimétrico independiente).
- **Objetivo:** Separar estructuralmente los selectores, criterios de riesgo, prioridades, parámetros, módulos de fusión opcionales y *fallbacks* de SDV y SDI.
- **Problema que resuelve:** Evita que decisiones pensadas para mejorar la limpieza instrumental (SDI) deterioren la naturalidad vocal o la reverberación (SDV), o viceversa, y evita imponer un reparto forzado del residual.
- **Aplicabilidad a SDV:** Estructural. Prioriza: **naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación y espacialidad**.
- **Aplicabilidad a SDI:** Estructural. Prioriza: **reducción de contaminación vocal preservando cuerpo instrumental, ataques, transitorios, colas, reverberación instrumental y estéreo**.
- **Entradas y representaciones necesarias:** Dos configuraciones/flujos de decisión independientes. Pueden compartir utilidades neutras (`S06`, `M2`, `M8`, `M9`/`S05`), pero **no** deben verse obligados a usar la misma estrategia, pesos ni fusión.
- **Condiciones de activación:** Permanente (principio estructural).
- **Condiciones de rechazo:** No aplica.
- **Riesgos:** Pérdida de visión global si se omite la auditoría diagnóstica del residual (`S05`/`M9`).
- **Dependencias:** Ninguna (contrato marco).
- **Prioridad propuesta:** **P0** *(decisión estructural; no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HD]` coherencia con las familias base del proyecto; `[RP]` analogía conceptual con `TUSS` (`arXiv:2410.23987`) y *Downstream-Task-Aware* (`arXiv:2609.11092`) sobre objetivos distintos/contradictorios; `[DT]` desacoplo de criterios; `[PVA]` magnitud perceptual de la mejora.

---

### `S11` — Adaptación global (Nivel 1) con extensión condicionada por secciones (Nivel 2) (`C08`)

- **Identificador:** `S11`
- **Investigación de origen:** Alice `M10` + `M12` + Gemini `M12` + §3.2 (Nivel 1 / Nivel 2 / Nivel 3).
- **Objetivo:** Gobernar el alcance temporal en dos escalones ordenados: iniciar siempre en **Nivel 1 (global por canción)** y diferir **Nivel 2 (por secciones)** hasta demostrar que existen cambios musicales que hacen insuficiente la estrategia global.
- **Problema que resuelve:** Evita tanto la rigidez de una receta única como las discontinuidades audibles y el bombeo tímbrico de conmutar estrategias con demasiada frecuencia.
- **Aplicabilidad a SDV:** Alta en Nivel 1 (mantiene cohesión tímbrica y espacial de la voz). En Nivel 2 exige especial cuidado con **colas de reverberación vocal que cruzan fronteras de sección** `[DT]`.
- **Aplicabilidad a SDI:** Alta en Nivel 1. Nivel 2 solo se justifica ante contrastes de arreglo muy marcados no resueltos en Nivel 1 `[HIP]`.
- **Entradas y representaciones necesarias:** Nivel 1: pista completa. Nivel 2 (etapa futura): fronteras macro de sección justificadas y política documentada de transición suave (*crossfade* lineal para señales altamente correlacionadas vs. potencia constante para señales poco correlacionadas `[HM]`/`[DT]`).
- **Condiciones de activación:** Nivel 1: por defecto. Nivel 2: **desactivado inicialmente**; se habilita solo tras evidencia auditiva (`[PVA]`) de insuficiencia de Nivel 1 en casos concretos.
- **Condiciones de rechazo:** Cambios dinámicos breves que no constituyen cambio sostenido de arreglo, colas activas en la frontera que quedarían cortadas, o transiciones con discontinuidad audible. **Adaptación cuadro a cuadro (Nivel 3) excluida del alcance inicial.**
- **Riesgos:** Bombeo tímbrico, escalones de nivel/espacio y mayor complejidad de auditoría `[DT]`.
- **Dependencias:** `S02`, `S04`, `S06`.
- **Prioridad propuesta:** **P1 (Nivel 1) / P3 (Nivel 2 diferido)** *(no equivale a autorización operativa)*.
- **Estado de evidencia:** `[HD]` uso de *overlap* entre *chunks* en producción (MVSEP Demucs4 HT) como precedente de transición suave; `[DT]` riesgo de colas cruzando fronteras y criterios de *crossfade*; `[HIP]` necesidad real de Nivel 2; `[PVA]`.

---

## 6. Aplicabilidad diferenciada a SDV y SDI

No existe ninguna regla que obligue a fusionar o seleccionar ambas ramas del mismo modo (`S10`):

| Dimensión | Rama **SDV** (voz) | Rama **SDI** (instrumental) |
| :--- | :--- | :--- |
| **Prioridades perceptuales `[HD]`** | Naturalidad vocal, timbre, respiraciones, articulación, expresión, reverberación original, colas y espacialidad. | Reducción de contaminación vocal preservando cuerpo instrumental, ataques, transitorios, colas instrumentales y estéreo. |
| **Referencia base / respaldo (`S01`)** | *MVSEP Reverb Removal* *(no ganadora universal)*. | *MVSEP Karaoke* *(no ganadora universal)*. |
| **Política ante duda o `Estado C`** | Rechazar fusión y devolver candidato íntegro (`S01` o selección `S02`), favoreciendo conservación vocal y de colas. | Rechazar fusión y devolver candidato íntegro (`S01` o selección `S02`), evitando reducir voz a costa de destruir ataques, transitorios o cuerpo. |
| **Voz seca y centrada, arreglo ligero** | `S01` o selección `S02` suele bastar; fusión solo si `S06` = `Estado A` (o `B` re-verificado) y aporta valor `[HIP]`. | Independiente: `S01` o contraste con observador instrumental si procede `[HIP]`. |
| **Voz muy reverberante / atmosférica** | Priorizar candidatos que protejan colas; **no** fusionar con modelos secos (`§9.2`) `[HIP]`. | Vigilar colas de reverb vocal residual sin secar la reverberación propia de los instrumentos `[HIP]`. |
| **Arreglo sinfónico denso / guitarras saturadas** *(perfil ilustrativo; sin pruebas)* | `S04` obligatorio; no promediar bajo desacuerdo; `S09` solo con $M \ge 3$ diversos y continuidad TF `[HIP]`. | Cuidar ataques y cuerpo frente a instrumentos confundibles con la voz (cuerdas, *leads*) `[HIP]`. |
| **Coros, dobles voces y armonías** | Selección discreta coherente; no mezclar candidatos que discrepen sobre *lead* vs. *backing* `[HIP]`. | Evitar promediar interpretaciones opuestas (armonías «fantasma»); auditar pérdidas con `S05` `[HIP]`. |
| **Alta exigencia de transitorios percusivos** | No subordinar decisiones vocales a criterios percusivos. | Evitar suavizado temporal/espectral que emborrone ataques; preferir selección individual o `Estado A` muy sólido `[DT]`. |

*(Todas las filas de perfiles son hipótesis operativas `[HIP]`/`[PVA]`, no resultados medidos ni ganadores.)*

---

## 7. Métodos diferidos, experimentales o excluidos del alcance inicial

| Método / Estrategia | Clasificación | Justificación técnica y operativa | Condición para reconsiderarlo |
| :--- | :--- | :--- | :--- |
| **DCS / DES aprendidos** (Alice `M03`) | **Diferido** | Requieren corpus propio y etiquetas de preferencia auditiva humana aún inexistentes; riesgo de sobreajuste `[DT]`. | Disponer de dataset auditado representativo y validación rigurosa. |
| **Mixture of Experts (MoE) entrenado *end-to-end*** (Alice `M13`, Gemini `M08`) | **Diferido** | Exige grandes corpus multipista, GPU de entrenamiento y acceso interno a pesos (inviable en cajas negras MVSEP). `TF-MoE` (`arXiv:2606.07920`) proviene de *speech* `[RP]` `[DT]`. | Cambio mayor de infraestructura con entrenamiento propio. |
| **Estimación basada en Wiener / MWF completo (`S08-B`)** | **Diferido** *(no bloquea Fases 1–4)* | Complejidad inicial elevada (modelo completo de fuentes, PSD, SCM, regularización, ponderaciones, fase, STFT/iSTFT, fuentes difusas/reverb y efecto sobre el residual; §9.3) `[DT]`. | Especificación matemática completa aprobada por Cris y necesidad no resuelta por opciones más simples. |
| **Fusión directa de formas de onda como mecanismo predeterminado** (Alice `M04(b)`, matizando Gemini `M01`) | **Excluido como predeterminado** *(solo experimental acotado)* | Riesgo de cancelación de fase y filtrado peine ante desfases o retardos dependientes de frecuencia (precedente operativo: *phase-corrected instrumental* en MVSEP `[HD]`) `[DT]`. | Solo contraste experimental si supera `S06` (`Estado A`, o `B` re-verificado). |
| **Fusión entre bandas / multirresolución como estrategia principal** (Alice `M11`, variante de Gemini `M02`) | **Experimental / Diferido** | Aunque la multirresolución *interna* está respaldada (`MRX`, `arXiv:2212.07327` `[RP]`), no existe evidencia directa suficiente para fusión cruzada entre bandas de modelos heterogéneos `[DT]` `[DES]`. | Validar antes Nivel 1 en banda completa y demostrar un problema confinado por bandas. |
| **Adaptación cuadro a cuadro (Nivel 3)** (Gemini §3.2) | **Excluido del alcance inicial** | Alto riesgo de bombeo tímbrico, cortes de reverberación, decisiones ruidosas y fragmentación perceptual `[DT]`. | Solo reconsiderable en un marco entrenado dedicado futuro. |
| **Mínimos y máximos por *bin* como estrategia principal** (Alice `M06`, Gemini `M03`) | **Excluido como estrategia principal** | Discontinuidades por *bin*, *musical noise*; `min` amputa colas, respiraciones y armónicos suaves; `max` arrastra sangrados `[HD]` `[DT]`. | Eventual exploración aislada puntual; **no** como principal ni en SDV. |
| **Métricas automáticas como decisores únicos** (Alice `M14`, Gemini `M10`) | **Excluido como decisor** | `PESQ`, `PEAQ` y `ViSQOL` son **con referencia completa (*full-reference*)**, no NR, y ninguna métrica aislada prueba naturalidad vocal ni limpieza instrumental `[RP]` `[DT]`. | Siempre subordinadas a escucha humana ciega (p. ej., tipo `ITU-R BS.1534 / MUSHRA`). |
| **Reinyección automática del residual** (`R → SDV/SDI`) | **Excluido** | Viola la regla obligatoria de integridad (§9.8) y mezcla causas ambiguas con riesgo de contaminación `[HD]` `[DT]`. | No autorizada; `R` es exclusivamente diagnóstico (`S05`/`M9`). |
| **Calibración *post-hoc*** (*Temperature Scaling* `arXiv:1706.04599`, Gemini `M10`) | **Diferido** | Sin dataset perceptual ni *logits* nativos en exportaciones WAV `[DT]`. | Contar con datos auditivos etiquetados y puntajes proxy por calibrar. |

---

## 8. Arquitectura modular propuesta (base para CodeRabbit)

Distinción obligatoria entre:
- **Decisiones estructurales propuestas (estables):** los 9 módulos (`M1`–`M9`), independencia asimétrica SDV/SDI (`S10`), tres estados de elegibilidad en `S06` (`Estado A/B/C`), protección de salidas base y candidatos (§9.7), ruta obligatoria de rechazo de fusiones, secuencia **generar → cerrar y congelar → calcular residual → registrar → preservar** (§9.8), y exclusión de `librosa`.
- **Hipótesis pendientes (NO cerradas):** valores numéricos de umbrales y pesos (`[DES]`), eficacia perceptual comparada de `S02`/`S03`/`S07`/`S08-A`/`S09` frente a `S01` (`[PVA]`), continuidad TF óptima en `S09`, futura especificación completa de `S08-B` y eventual activación de `M7` (Nivel 2).

### 8.1 Diagrama de flujo modular (Mermaid)

```mermaid
flowchart TD
    MIX["Mezcla original X (estéreo 44,1 kHz)"] --> M1["M1. Integridad, procedencia y elegibilidad (S06)<br/>Estados: A (APTO) | B (TRAS TRANSFORM. INTERM.) | C (NO APTO)"]
    BASE_SDV["Salida base original SDV (intacta)<br/>+ candidatos adicionales SDV"] --> M1
    BASE_SDI["Salida base original SDI (intacta)<br/>+ candidatos adicionales SDI"] --> M1

    M1 -->|"Estado B: transf. interm. permitida<br/>(sin sobrescribir base) + re-chequeo"| M1
    M1 --> M2["M2. Caracterización ligera Nivel 1<br/>(sin Librosa; Mid/Side neutro)"]
    M1 --> M3["M3. Diagnóstico acuerdo/desacuerdo (S04)<br/>+ fase relativa / estabilidad TF (S06)"]

    M2 --> M4["M4. Selector independiente SDV (S10)<br/>(S02; opcional S03; puede rechazar fusión)"]
    M3 --> M4
    M2 --> M5["M5. Selector independiente SDI (S10)<br/>(S02; opcional S03; puede rechazar fusión)"]
    M3 --> M5

    M4 -->|"Estado C / rechazo / fallback"| OUT_SDV["CIERRE Y CONGELADO SDV<br/>(inmutable, hash registrado, picos intactos)"]
    M4 -->|"Estado A + fusión aprobada"| M6_SDV["M6. Fusiones opcionales SDV<br/>(S07 | S08-A | S09 si M>=3 diversos)<br/>[S08-B Wiener: DIFERIDA]"]
    M6_SDV --> OUT_SDV

    M5 -->|"Estado C / rechazo / fallback"| OUT_SDI["CIERRE Y CONGELADO SDI<br/>(inmutable, hash registrado, picos intactos)"]
    M5 -->|"Estado A + fusión aprobada"| M6_SDI["M6. Fusiones opcionales SDI<br/>(S07 | S08-A | S09 si M>=3 diversos)<br/>[S08-B Wiener: DIFERIDA]"]
    M6_SDI --> OUT_SDI

    M7["M7. Adaptación por secciones Nivel 2 (S11)<br/>[DIFERIDO / DESACTIVADO INICIALMENTE]"] -.-> M4
    M7 -.-> M5

    OUT_SDV --> M9["M9. Auditoría residual (S05, solo lectura)<br/>R = X - (SDV_cerrado + SDI_cerrado)"]
    OUT_SDI --> M9
    MIX --> M9

    M1 -.-> M8["M8. Registro trazable: procedencia, hashes,<br/>estados A/B/C, transformaciones, rechazos y M9"]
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
 [Mix X] + [Bases originales SDV/SDI intactas + candidatos adicionales]
                                  |
                                  v
 [M1. Integridad, procedencia y elegibilidad (S06)]
   -> Estado A: APTO PARA FUSIÓN
   -> Estado B: APTO TRAS TRANSFORMACIÓN INTERMEDIA (+ nueva verificación obligatoria)
   -> Estado C: NO APTO PARA FUSIÓN (rechazo -> selección individual / fallback)
                                  |
                    +-------------+-------------+
                    v                           v
 [M2. Caracterización Nivel 1]    [M3. Acuerdo/desacuerdo (S04)
  (sin Librosa, M/S neutro)        + fase relativa / estabilidad TF (S06)]
                    |                           |
                    +-------------+-------------+
                                  |
                +-----------------+-----------------+
                v                                   v
 [M4. Selector SDV (S10)]            [M5. Selector SDI (S10)]   <-- [M7. Nivel 2: DIFERIDO]
    |              |                    |              |
    | rechazo/C    | A + fusión         | rechazo/C    | A + fusión
    v              v                    v              v
 [Intacto]   [M6. Opcionales SDV]    [Intacto]   [M6. Opcionales SDI]
              (S07 | S08-A | S09)                 (S07 | S08-A | S09)
              [S08-B: DIFERIDA]                   [S08-B: DIFERIDA]
    +-------+------+                    +-------+------+
            v                                   v
 [SDV CERRADO Y CONGELADO]           [SDI CERRADO Y CONGELADO]   <-- INMUTABLE (§9.8)
            \                                   /
             +---> [M9. Auditoría Residual R = X - (SDV + SDI)] (SOLO LECTURA)

 [M8. Registro completo: las 6 clases de artefactos (§9.7), hashes, reglas, rechazos y M9]
```

### 8.3 Especificación de los 9 módulos (`M1`–`M9`)

| Módulo | Naturaleza / Prioridad propuesta *(no autorización)* | Responsabilidad exacta | Salida / Efecto |
| :--- | :--- | :--- | :--- |
| **M1. Integridad y compatibilidad de candidatos** | Estructural (**P0**) | Lee cabeceras WAV reales (`sr`, canales, bits, muestras), valida procedencia y hash de las 6 clases de artefactos (§9.7), protege salidas base contra sobrescritura, comprueba compatibilidad semántica/escala/representación y aplica `S06` asignando **exactamente** `Estado A`, `Estado B` (con transformación intermedia permitida + **re-verificación obligatoria**) o `Estado C`. *(Un archivo corrupto o ilegible se marca como inválido y se excluye.)* | Manifiesto de procedencia y elegibilidad (`Estado A` / `Estado B` / `Estado C`). |
| **M2. Caracterización de la canción** | Hipótesis parametrizable (**P1**) | Extrae descriptores ligeros de Nivel 1 (sin `librosa`): energía por banda, densidad relativa, indicios de reverberación/colas, coros, *Mid/Side* neutro (§9.5), dinámica y transitorios, con aviso de incertidumbre cuando haya riesgo de falso positivo. | Perfil descriptivo Nivel 1 (no verdad absoluta). |
| **M3. Diagnóstico de acuerdo, desacuerdo y compatibilidad de fase** | Estructural (**P0**) | Ejecuta `S04` (dispersión inter-modelo y aviso de parentesco arquitectónico) y los controles de fase de `S06` (**fase relativa, polaridad, retardo residual y estabilidad local TF**; nunca solo $|\gamma|$). | Mapa/resumen de incertidumbre y veredicto técnico de fase para `Estado A/B/C`. |
| **M4. Selector independiente SDV** | Estructural + reglas (**P0/P1**) | Opera con `S02` (y opcionalmente `S03` como pesos experimentales subordinados) bajo prioridades exclusivas de SDV (`S10`). **Puede rechazar toda fusión** y recuperar intacto el candidato seleccionado o la salida base (`S01`). | Decisión SDV (`SELECCION_UNICA` / `FALLBACK_BASE` / `FUSION_OPCIONAL`) + justificación. |
| **M5. Selector independiente SDI** | Estructural + reglas (**P0/P1**) | Totalmente desacoplado de `M4`, con prioridades y tolerancias exclusivas de SDI (`S10`). **Puede rechazar toda fusión** y recuperar intacto el candidato seleccionado o la salida base (`S01`). | Decisión SDI (`SELECCION_UNICA` / `FALLBACK_BASE` / `FUSION_OPCIONAL`) + justificación. |
| **M6. Módulos opcionales de fusión** | Opcional (**P2**) | *Plugins* desactivables aislados, invocados solo con `Estado A` (o `Estado B` re-verificado) y aprobación de `M4`/`M5`: **`S07`** (máscaras compatibles), **`S08-A`** (fusión lineal compleja compatible, no predeterminada) y **`S09`** (Huber / mediana geométrica compleja con $M \ge 3$ diversos y continuidad TF). **`S08-B`** (Wiener / MWF) permanece **diferida** y no bloquea `M6` ni fases previas. | Resultado intermedio de fusión (sin tocar la salida base original ni finales cerrados). |
| **M7. Adaptación por secciones** | **Diferido (P3)** | Extensión futura de Nivel 2 (`S11`), desactivada por defecto. Solo se activará si evidencia auditiva posterior demuestra insuficiencia de Nivel 1 y con política validada de *crossfade* respetando colas. | Plan macro por secciones con rampas controladas. |
| **M8. Registro de decisiones y justificaciones** | Estructural (**P0**) | Registra de forma auditable: las 6 clases de artefactos y sus relaciones de procedencia (§9.7), hashes SHA-256, modelos/*checkpoints*, estados `A/B/C`, transformaciones intermedias y re-verificaciones, perfil `M2`, alertas `M3`, reglas/pesos experimentales `S03` usados o rechazados, motivo de cada *fallback* y reporte `M9`. | Bitácora estructurada e interpretable por humanos. |
| **M9. Auditoría del residual** | Estructural (**P0**) | Calcula $R = \text{Mix} - (\text{SDV}_{\text{cerrado}} + \text{SDI}_{\text{cerrado}})$ en **solo lectura** tras el cierre e inmutabilidad de ambas salidas, reportando anomalías por banda/región. **Nunca** modifica `SDV` ni `SDI`. | Reporte diagnóstico anexado a `M8`. |

---

## 9. Salvaguardas técnicas, protección de candidatos e integridad final

### 9.1 Corrección A — Coherencia de fase y tres estados de elegibilidad (`S06`)

- **Insuficiencia de la magnitud $|\gamma|$ (`[HM]`):** una fase opuesta exacta ($Y^{(b)} = -Y^{(a)}$, $\Delta\phi = \pi$) produce $|\gamma_{ab}| = 1$ (coherencia máxima en magnitud) y, sin embargo, promediarlas **cancela completamente la señal** ($Y^{(a)} + Y^{(b)} = 0$).
- **Evaluación conjunta obligatoria:** fase relativa ($\arg(\gamma_{ab})$ / $\text{Re}(\gamma_{ab})$), polaridad, retardo residual, estabilidad local en tiempo y frecuencia, compatibilidad semántica, escala y representación.
- **Sin umbrales universales inventados:** criterios como `cos(Δφ) ≤ 0` o cualquier umbral de fase, coherencia o retardo son **criterios potenciales de diseño, no límites universales demostrados** (`[DES]`).
- **Límite epistémico:** una coherencia elevada (incluso con fase próxima a cero) **no demuestra calidad, independencia ni ausencia de errores compartidos** `[DT]`.
- **Salida estricta en tres estados:** `Estado A` (`APTO PARA FUSIÓN`), `Estado B` (`APTO TRAS TRANSFORMACIÓN INTERMEDIA`, sujeta a reglas permitidas, propósito explícito, alcance limitado, documentación, no alteración de finales y **nueva verificación** en `S06`) y `Estado C` (`NO APTO PARA FUSIÓN` → selección individual o *fallback*).

### 9.2 Corrección B — Compatibilidad semántica

- **Regla obligatoria:** no fusionar directamente estimaciones con objetivos semánticos distintos sin justificación técnica previa registrada en `M1`/`M8` `[HD]` `[DT]`.
- **Ejemplos críticos del proyecto:** voz seca (*dry*) frente a voz con reverberación (*wet*); *lead* frente a *lead + backing*; familia `dry/other` (partición ternaria: voz seca vs. coros + reverb) frente a binario voz/instrumental `[RP]`/`[HD]`; karaoke que conserva coros frente a instrumental sin voces.

### 9.3 Corrección C — Separación `S08-A` vs. `S08-B` y especificación de *Wiener filtering*

- **Prohibición explícita:** nunca presentar una fusión lineal de espectrogramas complejos (`S08-A`) como si fuera un filtro de Wiener (`S08-B`), ni reducir Wiener a «promediar potencias y asignar una fase arbitraria» `[DT]`.
- **Requisitos previos para cualquier futura implementación de `S08-B` (diferida):** especificación matemática completa que cubra modelo de mezcla, PSD, covarianzas espaciales (SCM), regularización, ponderaciones, tratamiento de fase, reconstrucción STFT/iSTFT, tratamiento de fuentes difusas y reverberación, y consecuencias sobre la relación entre fuentes estimadas y residual.

### 9.4 Corrección D — Métricas objetivas y perceptuales

- **`PESQ` (`ITU-T P.862`), `PEAQ` (`ITU-R BS.1387`) y `ViSQOL` son métricas *full-reference* (con referencia completa), NO métricas sin referencia** `[HD]` `[RP]`.
- **Ninguna métrica aislada** puede actuar como juez autónomo ni demostrar naturalidad vocal o limpieza instrumental en separación musical `[RP]` (Cano et al., 2016; Torcoli et al., 2021).
- Toda validación perceptual permanece sujeta a escucha humana ciega (`[PVA]`), con diseño sugerido inspirado en **`ITU-R BS.1534` (MUSHRA)** `[RP]`.

### 9.5 Corrección E — Interpretación correcta de *Mid/Side*

- El canal **Side** ($S = (L - R)/\sqrt{2}$) **no equivale a reverberación** `[DT]`: contiene también guitarras dobladas o panoramizadas, *pads*/teclados estéreo, coros abiertos, *overheads*, *toms*, arreglos orquestales y demás elementos estéreo.
- Se utiliza únicamente como descriptor espacial neutro.

### 9.6 Corrección F — Alineación temporal y niveles en intermedios

- La correlación temporal o la igualación de niveles **no resuelven automáticamente la compatibilidad entre candidatos** `[DT]` (pueden subsistir desfases dependientes de frecuencia, diferencias de inclinación espectral, respuesta no lineal o incompatibilidad semántica).
- Toda transformación permitida sobre **representaciones intermedias** debe justificarse, acotarse y documentarse en `M8`, sin modificar nunca salidas base originales ni finales cerrados.

### 9.7 Protección de salidas base, candidatos y trazabilidad de procedencia *(Corrección 5 de V1.1)*

Las referencias base del proyecto (**SDV: *MVSEP Reverb Removal***; **SDI: *MVSEP Karaoke***) se conservan como **referencias de comparación y alternativas de respaldo**, **no** como ganadoras universales. Se distinguen explícitamente **seis clases de artefactos**:

1. **Salida base original:** exportación intacta del modelo base de cada rama.
2. **Candidatos adicionales:** exportaciones intactas de observadores u otros modelos candidatos.
3. **Candidatos seleccionados:** referencia al candidato elegido por `M4`/`M5` (sin alterar su copia original).
4. **Representaciones intermedias transformadas:** copias derivadas creadas en `Estado B` (p. ej., ajuste temporal o formato intermedio documentado) para permitir evaluación/fusión.
5. **Resultados intermedios de fusión:** salida generada por `M6` (`S07`, `S08-A` o `S09`) antes del cierre final.
6. **Archivos finales `SDV` y `SDI` cerrados:** copias definitivas congeladas e inmutables (§9.8).

**Reglas obligatorias de protección y trazabilidad:**
- Ninguna operación destinada a crear un candidato derivado o representación intermedia puede **sobrescribir la salida base original**.
- Los **candidatos originales** deben permanecer disponibles intactos para comparación y *fallback*.
- El **rechazo de una fusión** (`Estado C` o decisión de `M4`/`M5`) debe permitir recuperar el candidato seleccionado **sin modificaciones**.
- Ninguna operación intermedia puede **modificar retroactivamente** un archivo final ya cerrado.
- Los **hashes (p. ej., SHA-256) y relaciones de procedencia** registrados en `M8` deben identificar exactamente qué archivos y transformaciones participaron en cada decisión.

### 9.8 Regla fundamental obligatoria: **Integridad de los resultados finales SDV y SDI**

> **CONDICIÓN OBLIGATORIA Y NO NEGOCIABLE**

**Permitido únicamente sobre elementos intermedios** (justificado y registrado en `M8`, sin sobrescribir originales §9.7):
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
- Los picos que excedan el margen de *headroom* **deben conservarse sin *clipping* ni limitación**. El diseño futuro deberá elegir una representación de almacenamiento que **no trunque silenciosamente las muestras** (p. ej., formato *float* sin pérdida cuando corresponda; `U10`).

**Secuencia obligatoria de cierre (sin excepciones):**

> **Generar → cerrar y congelar → calcular residual → registrar → preservar**

1. **Generar** `SDV` y `SDI` mediante las estrategias elegidas por `M4` y `M5` (incluyendo selección individual o *fallback* intacto si la fusión es rechazada).
2. **Cerrar y congelar** ambas salidas exactas (inmutables; hash registrado).
3. **Calcular el residual** $R = \text{Mix} - (\text{SDV} + \text{SDI})$ **a partir de esas versiones exactas y congeladas**.
4. **Registrar** en `M8` las versiones, hashes, procedencia, decisiones y resultados del diagnóstico `M9`.
5. **Preservar** inalterados los archivos finales `SDV` y `SDI`.

El residual es **exclusivamente diagnóstico** y no se reintegra ni se usa para modificar las salidas. **La integridad de SDV y SDI tiene prioridad absoluta sobre la minimización artificial del residual.**

---

## 10. Orden recomendado de diseño *(propuesta de etapas; NO es autorización operativa)*

Cada etapa inicial entrega utilidad real sin depender de módulos experimentales ni diferidos:

| Fase | Prioridad propuesta | Módulos involucrados | Resultado habilitado | Relación de bloqueo |
| :--- | :--- | :--- | :--- | :--- |
| **Fase 1 — Cimientos, protección e integridad** | **P0** | `M1` (`S06` con Estados A/B/C y §9.7), `M8` (procedencia y hashes), `M9` (`S05` post-congelado) y contrato §9.8. | Flujo seguro y trazable incluso operando solo con `S01` (sin fusión). | **Prerrequisito estructural** para cualquier etapa posterior. |
| **Fase 2 — Observadores y diagnóstico** | **P0 / P1** | `M2` (caracterización ligera Nivel 1 sin `librosa`) y `M3` (`S04` + controles de fase de `S06`). | Visibilidad auditable de desacuerdo, fase relativa y elegibilidad sin alterar audio. | No bloquea `S01`; habilita `M4`/`M5`. |
| **Fase 3 — Selectores independientes (Nivel 1)** | **P0 / P1** | `M4` (SDV) y `M5` (SDI) con `S10`, `S02` y **ruta obligatoria de rechazo / recuperación intacta (`S01`)**. | Selección adaptativa funcional **sin necesitar ningún módulo de fusión**. | Entrega valor completo de selección antes de experimentar con fusiones. |
| **Fase 4 — Módulos opcionales de fusión (`M6`)** | **P2** | *Plugins* independientes desactivables: `S03` (pesos experimentales subordinados), `S07` (máscaras nativas compatibles), `S08-A` (fusión lineal compleja compatible, no predeterminada) y `S09` (Huber / mediana geométrica compleja con $M \ge 3$ diversos y continuidad TF). | Comparaciones controladas `[PVA]` frente a `S01`/`S02` sin alterar cimientos. | **No bloquea Fases 1–3.** **`S08-B` (Wiener/MWF) queda diferida y no bloquea esta fase.** |
| **Fase 5 — Extensión condicionada Nivel 2** | **P3** | `M7` (`S11` Nivel 2 por secciones con *crossfade* validado). | Solo si `[PVA]` demuestra insuficiencia de Nivel 1 en canciones mixtas concretas. | **Diferida; no bloquea fases previas.** |

---

## 11. Requisitos que deberá cumplir CodeRabbit *(cuando Will autorice la etapa correspondiente)*

1. **Inmutabilidad final (`§9.8`):** prohibido normalizar, cambiar ganancia, comprimir, limitar, *clipear*, ecualizar, filtrar, reducir ruido, alterar reverberación, aplicar *dither*, recodificar con pérdida o alterar fase/polaridad/retardo/estéreo tras el cierre de `SDV` y `SDI`. Elegir una representación de almacenamiento que **no trunque silenciosamente** picos sobre *headroom*.
2. **Secuencia obligatoria de cierre:** `Generar → cerrar y congelar → calcular residual → registrar → preservar`.
3. **Protección y trazabilidad de las 6 clases de artefactos (`§9.7`):** prohibido sobrescribir salidas base originales; conservar candidatos originales para comparación y *fallback*; recuperar sin modificaciones el candidato seleccionado ante rechazo de fusión; registrar hashes SHA-256 y relaciones de procedencia en `M8`.
4. **Independencia asimétrica SDV/SDI (`S10`):** selectores, configuraciones, criterios, prioridades y *fallbacks* separados para ambas ramas; nunca forzar que ambas se fusionen igual.
5. **Tres estados exactos de elegibilidad en `S06` (`M1`/`M3`):** implementar explícitamente `Estado A` (`APTO PARA FUSIÓN`), `Estado B` (`APTO TRAS TRANSFORMACIÓN INTERMEDIA` con re-verificación obligatoria y registro) y `Estado C` (`NO APTO PARA FUSIÓN` → rechazo y selección individual o *fallback*). No aplicar correcciones automáticas indiscriminadas.
6. **Criterios de fase completos (`§9.1`):** evaluar fase relativa, polaridad, retardo residual, estabilidad local TF, semántica, escala y representación; prohibido autorizar fusiones solo por $|\gamma_{ab}|$, correlación temporal simple o igualación de niveles.
7. **Separación estricta `S08-A` vs. `S08-B` (`§9.3`):** no presentar ni etiquetar una combinación lineal compleja (`S08-A`) como filtro de Wiener; no implementar `S08-B` hasta que exista una especificación matemática completa aprobada; no permitir que `S08-B` bloquee Fases 1–4.
8. **Disciplina de `S03` (`§5`):** pesos interpretables, registrables, auditables, pendientes de calibración, nunca tratados como puntuación absoluta de calidad perceptual y siempre subordinados a `M4`/`M5` con capacidad de rechazo.
9. **Disciplina de `S09` (`§5`):** exigir $M \ge 3$ candidatos comparables y diversos documentados, no asumir independencia por número de *checkpoints*, especificar distancia, representación y dimensiones complejas, contemplar continuidad temporal/espectral y no asumir mejora perceptual sin `[PVA]`.
10. **Cero `librosa`:** diseñar análisis local ligero con `numpy`/`scipy`/`soundfile` (o equivalentes numéricos básicos) por bloques para memoria acotada (`Android/Termux`), separando inferencia pesada remota (MVSEP/GPU externa) del análisis local.
11. **Sin parámetros mágicos validados:** externalizar todo umbral o parámetro simbólico ($\theta_{\gamma}, \theta_{\phi}, \tau_{\max}, \theta_{D}, \delta_{\text{Huber}}$) marcándolo como `[DES]`/`[PVA]`.
12. **Sin métricas automáticas como decisores ni reinyección de residual:** `M9` es estrictamente de solo lectura y ninguna métrica (`PESQ`, `PEAQ`, `ViSQOL`, `SDR`, etc.) decide de forma autónoma.
13. **Sin suposiciones por nombre de modelo:** leer siempre cabeceras WAV reales y verificar compatibilidad del *checkpoint* exacto.

---

## 12. Incertidumbres que necesitarán validación posterior

| ID | Incertidumbre abierta | Tipo | Por qué sigue abierta |
| :--- | :--- | :--- | :--- |
| **U01** | Valores de umbrales y parámetros simbólicos ($\theta_{\gamma}, \theta_{\phi}, \tau_{\max}, \theta_{D}, \delta_{\text{Huber}}$, parámetros de `S03`). | `[DES]` / `[PVA]` | No existen datos ni escuchas ciegas del proyecto aún. |
| **U02** | Correlación real de errores entre las familias y *checkpoints* concretos de MVSEP (incluso con $M \ge 3$). | `[DES]` / `[PVA]` | Solo comprobable comparando salidas reales sobre el mismo panel de pistas. |
| **U03** | Si la selección adaptativa Nivel 1 (`S02`) supera perceptiblemente a las bases (`S01`). | `[PVA]` | Sin pruebas de audio realizadas. |
| **U04** | Si `S09` (Huber / mediana geométrica compleja con $M \ge 3$ diversos) o `S08-A` aportan mejora perceptual que justifique coste operativo y riesgo frente a `S01`/`S02`, y cuál es la política adecuada de continuidad temporal/espectral. | `[DES]` / `[PVA]` | Requiere evaluación auditiva real y especificación geométrica/regional previa. |
| **U05** | Disponibilidad real de máscaras nativas o representaciones internas en MVSEP para aplicar `S07` rigurosamente. | `[DES]` | Las exportaciones WAV estándar no exponen máscaras nativas. |
| **U06** | Fiabilidad de los descriptores ligeros de `M2` (sin `librosa`) en mezclas densas o muy comprimidas (reverberación vocal vs. *pads*/guitarras; voz vs. instrumentos confundibles). | `[DES]` / `[PVA]` | Alto riesgo de falsos positivos sin validación empírica. |
| **U07** | Frecuencia de muestreo interna y causa de la diferencia en *SubRoformer* (CLI oficial: 48 kHz; observación directa de Will: 44,1 kHz). | `[DES]` | No bloqueante; exige leer cabecera real en `M1`. |
| **U08** | Correspondencia exacta de `anvuew/dereverb_mel_band_roformer` con variantes nombradas en MVSEP (`anvuew_v2_mt_3`, `sucial_mt_4`). | `[DES]` | Sin evidencia primaria cerrada; no heredar propiedades entre *checkpoints*. |
| **U09** | Necesidad real de `M7` (`S11` Nivel 2) y manejo de colas de reverberación que cruzan fronteras de sección. | `[PVA]` | Determinable solo tras evaluar Nivel 1. |
| **U10** | Representación/formato de almacenamiento exacto para preservar picos por encima de *headroom* sin truncamiento ni *clipping* silencioso (`§9.8`). | Ingeniería pendiente | A definir en el diseño técnico de `M1`/exportación de CodeRabbit respetando compatibilidad de escucha de Will. |
| **U11** | Especificación matemática completa para una eventual reactivación de `S08-B` (Wiener/MWF diferida) si en el futuro se demuestra insuficiente el conjunto `S01`–`S07`/`S08-A`/`S09`. | `[DES]` | Fuera del alcance inicial; no bloquea Fases 1–4. |

---

## 13. Bibliografía y referencias verificables

### 13.1 Referencias verificadas directamente (URLs/IDs confirmados)

- **`[HD]` ZFTurbo / Roman Solovyev — `Music-Source-Separation-Training` (`docs/ensemble.md` / `ensemble.py`):** `https://github.com/ZFTurbo/Music-Source-Separation-Training` — taxonomía práctica (`avg_wave`, `median_fft` para $\ge 3$, `min_fft`, `max_fft`) y advertencia de degradación con modelos débiles.
- **`[RP]` Wang, J.-C., Lu, W.-T., & Won, M. (2023) — Mel-Band RoFormer:** *Mel-Band RoFormer for Music Source Separation*, `arXiv:2310.01809` — `https://arxiv.org/abs/2310.01809` *(corrige `arXiv:2410.08055` de Alice V1)*.
- **`[RP]` Rouard, S., Massa, F., & Défossez, A. (2022/2023) — HT-Demucs:** *Hybrid Transformers for Music Source Separation*, `arXiv:2211.08553` — `https://arxiv.org/abs/2211.08553` (ICASSP 2023) *(corrige `arXiv:2211.00543` de Alice V1 y `2211.00541` de V3.1)*.
- **`[RP]` Défossez, A., Usunier, N., Bottou, L., & Bach, F. (2019) — Demucs (dominio temporal):** *Music Source Separation in the Waveform Domain*, `hal-02379796`.
- **`[RP]` Tong, W., et al. (2024) — SCNet:** *Sparse Compression Network for Music Source Separation*, `arXiv:2401.13276` — `https://arxiv.org/abs/2401.13276`.
- **`[RP]` Wu, C., Ding, C., Smaragdis, P., & Kong, Q. (2026) — SubRoformer:** *SubRoformer: Subband Time-Domain Representation for Music Source Separation*, `arXiv:2611.08130` — `https://arxiv.org/abs/2611.08130`.
- **`[RP]` Vardhan, S., et al. (2024):** *An Ensemble Approach to Music Source Separation: A Comparative Analysis of Conventional and Hierarchical Stem Separation*, `arXiv:2410.20773` — `https://arxiv.org/abs/2410.20773`.
- **`[RP]` Petermann, D., et al. (2022) — Cocktail Fork / MRX:** *Tackling the Cocktail Fork Problem for Separation and Transcription of Real-World Soundtracks*, `arXiv:2212.07327` — `https://arxiv.org/abs/2212.07327`.
- **`[RP]` DeFormer (2026):** *Latent-Based Music Source Separation Beyond Four Stems*, `arXiv:2612.27220` — `https://arxiv.org/abs/2612.27220` *(no se afirma descarga ni prueba)*.
- **`[RP]` Saijo, K., et al. (2024/2025) — TUSS:** *Task-Aware Unified Source Separation*, `arXiv:2410.23987` — `https://arxiv.org/abs/2410.23987` (ICASSP 2025) *(descartado `arXiv:2410.22350`)*.
- **`[RP]` Downstream-Task-Aware Unified Source Separation (2026):** `arXiv:2609.11092` — `https://arxiv.org/abs/2609.11092`.
- **`[RP]` TF-MoE (2026):** *Time-Frequency Mixture-of-Experts for Efficient Speech Separation*, `arXiv:2606.07920` — `https://arxiv.org/abs/2606.07920` *(dominio speech, no validado en música densa)*.
- **`[RP]` Kim, S., et al. (2025) — MoHAVE:** *MoHAVE: Mixture of Hierarchical Audio-Visual Experts for Robust Speech Recognition*, `arXiv:2502.10447` — `https://arxiv.org/abs/2502.10447` *(contexto ASR audiovisual, no MSS)*.
- **`[RP]` Lakshminarayanan, B., Pritzel, A., & Blundell, C. (2017) — Deep Ensembles:** *Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles*, `arXiv:1612.01474` — `https://arxiv.org/abs/1612.01474` (NeurIPS 2017).
- **`[RP]` Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017) — Temperature Scaling:** *On Calibration of Modern Neural Networks*, `arXiv:1706.04599` — `https://arxiv.org/abs/1706.04599` (ICML 2017).
- **`[RP]` Stöter, F.-R., Liutkus, A., & Ito, N. (2018) — SiSEC 2018 / MUSDB18 / BSSEval v4:** *The 2018 Signal Separation Evaluation Campaign*, `arXiv:1804.06267` — `https://arxiv.org/abs/1804.06267`.

### 13.2 Referencias clásicas y estándares (citados sin inventar URLs)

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
- **`[RP]` Estándares ITU:** `ITU-R BS.1534` (**MUSHRA**), `ITU-R BS.1387` (**PEAQ**, *full-reference*) e `ITU-T P.862` (**PESQ**, *full-reference*).

### 13.3 Fuentes integradas preservadas intactas y exclusiones

- Rama `Project-Alice` (`c45be88c800ad9ef2f9726795a28caa8c006f306`): 4 documentos de Alice (§2.1).
- Rama `main` (`747a41fb47d1ed1132edf32cf6ae2342fff3b7c5`): 4 documentos de Gemini (§2.2).
- Rama `main` (`2398920f702ed2cbc75ffe6412955ed6ace36930`): `INFORME_INTEGRACION_CONSENSOS_ADAPTATIVOS_CODE_RABBIT_V1.0.md` (§2.3).
- Exclusiones mantenidas: **`librosa`**, **`SDV-SDI_SGM` (seis consensos)**, **`MQR`**, y los IDs descartados (`2410.08055`, `2211.00543`, `2211.00541`, `2509.13302`, `2410.22350`, `2010.02502`).

---

## 14. Veredicto y límites de autorización

### Veredicto integrado (`V1.1`)

La integración de las investigaciones de Alice y Gemini converge en una arquitectura modular, auditable e incremental: **dos ramas independientes y asimétricas (`S10`: SDV y SDI) gobernadas inicialmente a Nivel 1 (`S11`), protegidas por una compuerta de elegibilidad de tres estados (`S06`: `Estado A`, `Estado B` con transformación intermedia re-verificada, `Estado C` de rechazo), protección explícita de las seis clases de artefactos (§9.7), observador de desacuerdo (`S04`), registro trazable (`M8`) y auditoría diagnóstica del residual sobre salidas congeladas (`S05`/`M9`), con capacidad obligatoria de rechazar fusiones y conservar intacto el candidato seleccionado o la salida base (`S01`/`S02`)**.

Las fusiones opcionales (`S03`, `S07`, `S08-A` —fusión lineal compleja compatible, no predeterminada— y `S09` —Huber / mediana geométrica compleja con $M \ge 3$ diversos y continuidad TF—) quedan aisladas en `M6` como *plugins* desactivables que **no bloquean las Fases 1–3**. **`S08-B` (Wiener / MWF)** permanece **diferida** hasta contar con una especificación matemática completa.

### Interpretación de prioridades y límites estrictos de autorización

- **`P0`, `P1`, `P2` y `P3` representan exclusivamente prioridades o etapas propuestas de diseño.** Ninguna etiqueta de prioridad equivale a autorización para implementar, ejecutar, procesar audio o realizar pruebas.
- **El presente informe solo constituye una especificación documental sometida a la última auditoría independiente de Cris antes de su eventual entrega a CodeRabbit.**
- **La autorización operativa deberá ser concedida posteriormente por Will.**
- La publicación de `V1.1` **NO**:
  - Implementa motores ni modifica código de producción.
  - Descarga modelos ni ejecuta inferencias.
  - Procesa canciones ni ejecuta pruebas sintéticas o reales.
  - Declara ganadores definitivos ni establece umbrales o pesos como valores validados.
  - Modifica archivos `SDV` o `SDI`, `V1.0`, los documentos originales de Alice/Gemini ni el archivo maestro de continuidad.
