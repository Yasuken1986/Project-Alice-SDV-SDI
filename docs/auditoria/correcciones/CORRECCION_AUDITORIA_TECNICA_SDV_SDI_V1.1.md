# CORRECCIÓN DE AUDITORÍA TÉCNICA — SDV-SDI V1.1

**Proyecto:** Proyecto Alice SDV-SDI
**Destinatarios:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**Responsable de la corrección:** Gemini AI / Antigravity
**Fecha:** 2026-12-19 (hora local `-08:00` / 2026-12-20 UTC)
**Base de referencia:** `Yasuken1986/Project-Alice-SDV-SDI` · rama `main` · commit `a4897cc18907cf3d720b6252c2f72bbd8eb5b5fe`
**Alcance:** corrección documental controlada sobre los hallazgos de `docs/auditoria/AUDITORIA_TECNICA_INDEPENDIENTE_SDV_SDI_V1.md`, sin sobrescribir documentos originales, sin ampliar familias/modelos, sin código, sin descargas ni ejecuciones de audio. **Librosa permanece absolutamente excluido.**

---

## Convenciones de evidencia

- **HECHO DOCUMENTADO (`[DOC]`):** confirmado en papers, repositorios oficiales, fichas de Hugging Face o registros verificables.
- **RESULTADO PUBLICADO (`[RP]`):** cifra o afirmación publicada por autores o releases; no comparable entre protocolos distintos.
- **OBSERVACIÓN DIRECTA DEL PROYECTO (`[USER]`):** comprobación realizada directamente por Will sobre el entorno o salidas reales.
- **DEDUCCIÓN TÉCNICA (`[DT]`):** inferencia razonada a partir de hechos documentados, no validada experimentalmente en el proyecto.
- **HIPÓTESIS (`[HIP]`):** propuesta pendiente de comprobación.
- **DESCONOCIDO / NO VERIFICADO (`[NC]`):** dato no confirmado con las fuentes disponibles.

---

## 1. CORRECCIONES OBLIGATORIAS (C-01 a C-06)

### C-01 · Referencia bibliográfica de HT-Demucs (antes `HC-01`)
- **Hallazgo corregido:** la cita `arXiv:2211.00541` en V3.1 (§10.2, §13) y en la matriz CSV (`Demucs4 / HT-Demucs`, columna 20) es errónea.
- **Corrección:** sustituir únicamente ese identificador por **`arXiv:2211.08553`** (*Hybrid Transformers for Music Source Separation*).
- **Fundamento:** verificación directa en `arxiv.org` `[DOC]`: `2211.00541` corresponde a *Logic-Based Explainability in Machine Learning*; `2211.08553` corresponde a *Hybrid Transformers for Music Source Separation* (Rouard, Massa, Défossez).
- **Alcance:** no se modifican otras referencias que no presenten errores demostrables.

### C-02 · Política de coros, voces secundarias y *backings* (revisión de `HC-02`)
- **Ajuste respecto a V1:** en la auditoría V1 se formuló `HC-02` como si la intención sonora de los coros no estuviera decidida. **Eso fue impreciso.**
- **Hecho documentado `[DOC]`:** el Archivo Maestro (`SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`, §15.2 A y §15.2 B) **ya establece la intención sonora**:
  - **SDV** debe preservar la voz principal, coros, dobles y armonías deliberadas.
  - **SDI** debe reducir la contaminación de voz principal, coros y voces secundarias cuando sea viable.
- **Qué es lo que sí debe aclararse `[DT]`:** cuando **SDV** y **SDI** proceden de familias o procedimientos distintos (`Reverb Removal` y `MVSEP Karaoke`), **no constituyen necesariamente componentes exclusivos ni complementarios**. En consecuencia:
  - No asumir que `Mix = SDV + SDI`.
  - No asumir que todos los coros deben asignarse exclusivamente a una única salida.
  - **No introducir un tercer stem coral obligatorio.**
  - Documentar que las fugas, duplicaciones y pérdidas de coros deben **evaluarse perceptualmente**, priorizando la identidad vocal y la conservación instrumental sin forzar una partición matemática artificial.

### C-03 · Riesgo estéreo de modelos `anvuew` (precisión sobre `HC-03`)
- **Hecho documentado `[DOC]`:** en la ficha oficial `https://huggingface.co/anvuew/dereverb_mel_band_roformer` se documentan **dos cuestiones distintas** que no deben confundirse:
  1. **Limitación por entrenamiento *mono*:** los datos de voz seca de entrenamiento corresponden a voz *mono* de una sola persona/hablante; por ello el modelo tiende a producir una voz seca *mono* y puede afectar voces estéreo, dobladas o panoramizadas. (Adicionalmente, `https://huggingface.co/anvuew/dereverb_room` es explícitamente `Channels: mono`).
  2. **Problema de alineación en entrenamiento (en dos checkpoints concretos):** `dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt` y `dereverb_mel_band_roformer_less_aggressive_anvuew_sdr_18.8050.ckpt` presentan una retirada parcial de residuos instrumentales y armonías no centrales atribuida en la propia ficha a un bug de alineación durante el entrenamiento en MSST.
  3. **Checkpoint con el bug de alineación corregido:** `dereverb_mel_band_roformer_mono_anvuew_sdr_20.4029.ckpt` corrige ese bug de alineación (mayor dereverb, menor retirada de residuos y armonías), **lo cual es independiente de la limitación *mono* derivada del conjunto de entrenamiento**.
- **Desconocido `[NC]` (salvaguarda explícita):** **NO** debe atribuirse automáticamente ninguna de esas características a **`anvuew_v2_mt_3`** ni a **`sucial_mt_4`** (mencionados en Maestro §3). La correspondencia exacta entre esos identificadores previos y los checkpoints públicos actuales de Hugging Face **sigue sin estar verificada (`[NC]`)**.
- **Requisito de evaluación derivado `[DT/TEST]`:** no se descarta automáticamente toda la familia; la advertencia se traduce en evaluar específicamente: **(a)** imagen estéreo, **(b)** diferencias L/R, **(c)** voces dobladas y coros, **(d)** timbre y naturalidad, y **(e)** ambiente y colas de reverberación.

### C-04 · SubRoformer y frecuencias de muestreo (rectificación sustantiva de `HC-04`)
- **Rectificación respecto a V1:** en la auditoría V1 se afirmó que SubRoformer *"exporta a 48 kHz"* y se planteó como problema crítico / posible bloqueo por remuestreo frente a los 44,1 kHz del proyecto. **Se corrige esa afirmación para respetar la comprobación directa del propietario del proyecto.**
- **Distinción obligatoria de tres conceptos distintos:**
  1. **Frecuencia asociada a los checkpoints / configuración publicada `[DOC]`:** la documentación pública consultada (`ArchiMickey/SubRoformer/README.md` y `docs/checkpoints.md`) asocia los checkpoints/configuraciones publicados a **48 kHz**.
  2. **Frecuencia utilizada internamente durante la inferencia `[NC]`:** no se inventa ni se presupone un remuestreo interno que no haya sido verificado en la ejecución concreta.
  3. **Frecuencia efectiva del archivo exportado `[USER]`:** **Will ha comprobado personalmente que SubRoformer genera archivos de salida a 44,1 kHz.** Esta observación directa del proyecto se conserva como dato comprobado.
- **Identificación de checkpoints `[DOC]`:** se mantiene la distinción `base` 1,4M EMA (`GEGLU`, `sbroformer_base_4stem.yaml`) frente a `perceptual_finetuned` +200k EMA (`SiLU`, `sbroformer_base_4stem_silu.yaml`) únicamente para identificar correctamente los checkpoints.
- **Impacto:** **no constituye un bloqueo para el proyecto.** Tampoco se asume ni se inventa una conversión interna o de salida no verificada.

### C-05 · Errores de atribución (§6.4) y afirmaciones sobre sustracción (§6.5) (antes `HC-05`)
- **V3.1 §6.4 (`[DOC]`):** separar la cifra **`18,64`** (correspondiente a `BS Roformer 124 bands (ver. 2026.07)`, no a `SCNet XL IHF`) del punto dedicado a `SCNet XL IHF`.
- **V3.1 §6.5 (`[DT]`):** retirar la afirmación de que restar `noreverb` del `Mix` *"conserva la instrumental intacta"*. Una sustracción **no es una operación acústicamente transparente** y puede introducir:
  - Fugas de voz.
  - Pérdidas instrumentales.
  - Errores de fase.
  - Alteraciones de amplitud.
  - Artefactos transitorios.

### C-06 · Diferenciación sencilla entre `R_intra` y `R_inter` (antes `HC-06`)
- **Definiciones simples adoptadas `[DT]`** (sin crear una arquitectura compleja de análisis residual en esta etapa):
  - **`R_intra`:** discrepancia residual entre salidas asociadas a una **misma familia o procedimiento de separación**, bajo condiciones comparables.
  - **`R_inter`:** discrepancia algebraica al combinar salidas provenientes de **familias o procedimientos independientes**.
- **Reglas operativas:**
  - No asumir que `R_inter` representa contenido musical perdido y recuperable.
  - No autorizar **reinyección automática** del residual.
  - Evaluar conceptualmente el residual considerando: contenido vocal e instrumental, reverberación, coros, fase y correlación, diferencias L/R, artefactos y escucha crítica.

---

## 2. MEJORAS DOCUMENTALES SECUNDARIAS (§3 de la instrucción)

1. **Etiqueta `[HD]`:** definir `[HD]` en §0 de V3.1 como equivalente histórico de `[DOC]` (o unificar progresivamente a `[DOC]`). `[DOC]`
2. **Licencia oficial de `SCNet`:** precisar que el repositorio oficial `https://github.com/starrytong/SCNet` tiene licencia **`MIT`** (API de GitHub), diferenciándola claramente de las licencias de checkpoints comunitarios alojados en MVSEP (`[NC]` / `DESCONOCIDO`). `[DOC/NC]`
3. **Papers frente a checkpoints concretos:** explicitar en V3.1 que métricas como `+0,43/+0,58 dB` (`Mel-Band`, `arXiv:2310.01809`) o `10,60 dB` en batería (`SubRoformer`, `arXiv:2611.08130`) pertenecen al **modelo del paper**, no necesariamente a checkpoints comunitarios homónimos en MVSEP (`gabox`, `aufr33+viperx`, `becruily`). `[DOC/DT]`
4. **Frontera inferencia remota vs. local:** separar explícitamente la **inferencia remota (MVSEP)** del **procesamiento local en Android/Termux** (análisis y operaciones en flotante sin Librosa). `[DOC/DT]`
5. **Límite de recursos móviles:** dejar explícito que el dispositivo móvil **no** debe considerarse capaz de ejecutar automáticamente cualquier modelo pesado (`BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT`, `DeFormer` con ref. H100). `[DT]`
6. **Fechas y autoría en registros:** aclarar la discrepancia cronológica entre Ronda 2 (`20-12-2026`, UTC) y Ronda 3 (`19-12-2026`, hora local `-08:00`) en `REGISTRO_DE_CAMBIOS_V3.1.md`, manteniendo la autoría de cada ronda (`Alice AI` rondas 1–2; `Gemini AI / Antigravity` ronda 3, auditoría V1 y corrección V1.1). `[DOC]`

---

## 3. ELEMENTOS MANTENIDOS INTACTOS (§4 de la instrucción)

- Base SDV: **MVSEP Reverb Removal** · Base SDI: **MVSEP Karaoke**.
- Observador vocal: **Mel-Band RoFormer** · Observador instrumental: **HT-Demucs FT**.
- Multifunción: **SCNet**, según checkpoint.
- **PolarFormer:** condicionado · **SubRoformer:** reserva para batería · **MDX23C:** reevaluable para guitarras · **DeFormer:** horizonte futuro.
- **C1** (SDI sin limpieza adicional), **C2** (directamente desde Mix; hipótesis inicial, no ganadora), **C3** (SDI procesado).
- **C4:** **NO** se incorpora como requisito; queda únicamente como posible hipótesis futura opcional.
- **P1:** sigue **sin aprobación** · **Librosa:** **absolutamente excluido**.
- No se añadieron nuevos modelos ni familias.

---

## 4. VEREDICTO Y ESTADO (§8 de la instrucción)

- **CORRECCIONES COMPLETADAS (en esta entrega documental `docs/auditoria/correcciones/`):**
  - C-01 (`arXiv:2211.08553`), C-02 (alineada con Maestro §15.2, sin tercer stem obligatorio), C-03 (distinción mono vs bug de alineación y salvaguarda de `anvuew_v2_mt_3`/`sucial_mt_4`), C-04 (SubRoformer rectificado respetando salida **44,1 kHz** observada por Will), C-05 (§6.4 `18,64` y §6.5 sustracción no transparente), C-06 (`R_intra`/`R_inter` simplificado), y mejoras secundarias 1–6.
- **CORRECCIONES PARCIALES:**
  - Las propuestas de texto para `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`, `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`, `REGISTRO_DE_CAMBIOS_V3.1.md` y `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` quedan **redactadas en `PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.md`**, sin aplicarse aún a los archivos originales hasta aprobación de Cris y Will.
- **PUNTOS NO VERIFICADOS (`[NC]`):**
  - Correspondencia exacta entre `anvuew_v2_mt_3` / `sucial_mt_4` y los checkpoints públicos actuales de Hugging Face.
  - Frecuencia interna exacta durante la inferencia de SubRoformer en la herramienta ejecutada por Will (no se inventa remuestreo interno ni conversión de salida).
  - Correspondencia y licencias de redistribución de checkpoints comunitarios internos de MVSEP (incl. `Sub Roformer high fullness by becruily`, variantes `Mel-Band`, `MDX23C` reverb y `dry/other`).
  - Bloqueo efectivo en servidor de `facebook/DeFormer` (`extra_gated_fields` frente a API `gated: false`, no probado por descarga).
  - Enlace directo de la tabla primaria de `SCNet XL bass` (13,81 dB) en MSST Bible.
  - Cuota efectiva de PolarFormer en MVSEP y métricas perceptuales en metal sinfónico (pendientes de pruebas auditivas autorizadas).
- **CAMBIOS DOCUMENTALES PROPUESTOS:** detallados sección por sección en `PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.md`.
- **POSIBLES BLOQUEOS REALES PARA LA CONSTRUCCIÓN:**
  - No se identifica ningún bloqueo técnico insalvable para diseñar un prototipo acotado una vez aprobadas estas correcciones. Los únicos puntos previos a considerar antes de **construir/ejecutar** pruebas son: **(1)** aprobación explícita de Cris/Will sobre los cambios V3.2 y sobre P1, **(2)** definición operativa de evaluación perceptual de coros y espacialidad L/R (especialmente si se prueban checkpoints `anvuew`/`Sucial`), y **(3)** confirmación de qué ejecuciones dependen de servicio remoto MVSEP (y sus cuotas) frente a procesamiento local Android/Termux sin Librosa.

**No se declara cerrada la fase documental ni se autoriza la construcción del motor.** A la espera de la revisión de Cris y la decisión final de Will.
