# CORRECCIÓN DE AUDITORÍA TÉCNICA — SDV-SDI V1.2

**Proyecto:** Proyecto Alice SDV-SDI
**Destinatarios:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**Responsable de la corrección:** Gemini AI / Antigravity
**Fecha de elaboración:** 2026-12-19 (`-08:00`, metadato de sesión)
**Base de referencia:** `Yasuken1986/Project-Alice-SDV-SDI` · rama `main` · commit `465c9da852d92fc086f0043a5368dd290bbc51e6` (`2026-12-20T05:05:26Z`, publicación V1.1)
**Alcance:** cierre documental V1.2 limitado exclusivamente a **dos ajustes** solicitados tras la revisión de Cris (SubRoformer/frecuencias y fechas/zonas horarias), más las referencias internas mínimas de coherencia. Las demás secciones ya aceptadas en V1.1 se conservan intactas. Sin sobrescribir V1.1 ni documentos originales, sin ampliar familias/modelos, sin código, sin descargas ni ejecuciones de audio. **Librosa permanece absolutamente excluido.**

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

### C-04 · SubRoformer y frecuencias de muestreo *(ajuste V1.2)*
- **Distinción obligatoria entre tres conceptos:**
  1. **Frecuencia de muestreo documentada por la implementación oficial `[DOC]`:** el `README.md` y `docs/checkpoints.md` de `ArchiMickey/SubRoformer` documentan una **salida CLI de 48 kHz**.
  2. **Frecuencia de salida observada y comprobada directamente por Will `[USER]`:** en el flujo utilizado y comprobado por Will se obtuvieron **archivos exportados a 44,1 kHz**.
  3. **Frecuencia interna de procesamiento `[NC]`:** no se afirma ni se presupone un remuestreo interno específico sin evidencia técnica verificada.
- **Precisión documental V1.2:**
  - La CLI oficial documenta salida a **48 kHz**.
  - En el flujo utilizado y comprobado por Will se obtuvieron archivos exportados a **44,1 kHz**.
  - Esto no invalida la observación de Will, pero tampoco permite generalizar que todas las implementaciones exporten a 44,1 kHz (ni que todas exporten a 48 kHz).
  - **No se ha determinado documentalmente la causa de la diferencia** (`[NC]`).
  - **No se debe afirmar que existe un remuestreo interno específico sin evidencia** (`[NC]`).
  - **Esta diferencia no constituye un bloqueo ni justifica descartar SubRoformer.**
- **Identificación de checkpoints `[DOC]`:** se mantiene la distinción `base` 1,4M EMA (`GEGLU`, `sbroformer_base_4stem.yaml`) frente a `perceptual_finetuned` +200k EMA (`SiLU`, `sbroformer_base_4stem_silu.yaml`) únicamente para identificar correctamente los checkpoints.
- **Clasificación vigente:** se conserva **SubRoformer como reserva para batería**.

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

## 2. MEJORAS DOCUMENTALES SECUNDARIAS (§3 de la instrucción V1.1; punto #6 ajustado en V1.2)

1. **Etiqueta `[HD]`:** definir `[HD]` en §0 de V3.1 como equivalente histórico de `[DOC]` (o unificar progresivamente a `[DOC]`). `[DOC]`
2. **Licencia oficial de `SCNet`:** precisar que el repositorio oficial `https://github.com/starrytong/SCNet` tiene licencia **`MIT`** (API de GitHub), diferenciándola claramente de las licencias de checkpoints comunitarios alojados en MVSEP (`[NC]` / `DESCONOCIDO`). `[DOC/NC]`
3. **Papers frente a checkpoints concretos:** explicitar en V3.1 que métricas como `+0,43/+0,58 dB` (`Mel-Band`, `arXiv:2310.01809`) o `10,60 dB` en batería (`SubRoformer`, `arXiv:2611.08130`) pertenecen al **modelo del paper**, no necesariamente a checkpoints comunitarios homónimos en MVSEP (`gabox`, `aufr33+viperx`, `becruily`). `[DOC/DT]`
4. **Frontera inferencia remota vs. local:** separar explícitamente la **inferencia remota (MVSEP)** del **procesamiento local en Android/Termux** (análisis y operaciones en flotante sin Librosa). `[DOC/DT]`
5. **Límite de recursos móviles:** dejar explícito que el dispositivo móvil **no** debe considerarse capaz de ejecutar automáticamente cualquier modelo pesado (`BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT`, `DeFormer` con ref. H100). `[DT]`
6. **Fechas y zonas horarias en registros *(ajuste V1.2)*:**
   - **No se atribuye UTC ni ninguna otra zona horaria cuando no existe una marca temporal verificable.**
   - **Ronda 1 (`REGISTRO_DE_CAMBIOS_V3.1.md`):** conservar la fecha documentada **`19-12-2026`** (sin zona horaria atribuida en el documento original). `[DOC]`
   - **Ronda 2 (`REGISTRO_DE_CAMBIOS_V3.1.md`):** conservar la fecha documentada **`20-12-2026`** tal como figura en el registro original, **sin inventar ni atribuir UTC u otra zona horaria** (en V1.1 se añadió erróneamente `(UTC)` a Ronda 2; se rectifica aquí). `[DOC]`
   - **Ronda 3 (`REGISTRO_DE_CAMBIOS_V3.1.md`):** conservar la fecha del registro **`19-12-2026`**, indicando la marca temporal verificable **solo donde existe evidencia**: metadato de sesión **`2026-12-19T20:36:05-08:00`** y publicación en GitHub (commit `219fe25f3f5d17bce5da34ee1bee4f783ff7522f`) el **`2026-12-20T04:40:05Z`**. No se confunde la fecha del registro documental con la hora local del proyecto ni se alteran fechas históricas para hacerlas coincidir artificialmente. `[DOC]`
   - **Autoría por ronda:** `Alice AI` (rondas 1–2); `Gemini AI / Antigravity` (ronda 3, auditoría V1, corrección V1.1 y cierre documental V1.2). `[DOC]`

---

## 3. ELEMENTOS MANTENIDOS INTACTOS

- Base SDV: **MVSEP Reverb Removal** · Base SDI: **MVSEP Karaoke**.
- Observador vocal: **Mel-Band RoFormer** · Observador instrumental: **HT-Demucs FT**.
- Multifunción: **SCNet**, según checkpoint.
- **PolarFormer:** condicionado · **SubRoformer:** reserva para batería · **MDX23C:** reevaluable para guitarras · **DeFormer:** horizonte futuro.
- **C1** (SDI sin limpieza adicional), **C2** (directamente desde Mix; hipótesis inicial, no ganadora), **C3** (SDI procesado).
- **C4:** **NO** se incorpora como requisito; queda únicamente como posible hipótesis futura opcional.
- **P1:** sigue **sin aprobación** · **Librosa:** **absolutamente excluido**.
- No se añadieron nuevos modelos ni familias.

---

## 4. ESTADO DE CIERRE DOCUMENTAL V1.2

- **Ajustes V1.2 incorporados:**
  1. Redacción precisa y no generalizante sobre **SubRoformer** (CLI oficial 48 kHz vs. salida observada por Will 44,1 kHz; causa no determinada documentalmente; sin afirmar remuestreo interno; no es bloqueo; reserva para batería).
  2. Rectificación de **fechas y zonas horarias** (sin atribuir UTC a Ronda 2 ni inventar zonas horarias sin marca verificable; fechas históricas preservadas intactas).
- **Propuesta sincronizada:** `PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.1.md` y `REGISTRO_CORRECCIONES_V1.2.md`.
- **Puntos que permanecen `[NC]`:** causa de la diferencia de frecuencia en SubRoformer y frecuencia interna de procesamiento; correspondencia exacta de `anvuew_v2_mt_3`/`sucial_mt_4` con checkpoints HF actuales; correspondencia y licencias de checkpoints comunitarios en MVSEP; bloqueo efectivo en servidor de `facebook/DeFormer`; enlace directo de tabla `SCNet XL bass` (13,81 dB) en MSST Bible; cuota efectiva de PolarFormer; métricas perceptuales.

**No se declara aprobado P1, no se declara ganador acústico y no se autoriza la construcción del motor.** Este es el último ajuste documental solicitado para esta etapa; la siguiente dirección técnica corresponde a Cris y la eventual construcción se organizará con CodeRabbit previa autorización de Will.
