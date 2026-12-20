# PROPUESTA DE OPTIMIZACIÓN DOCUMENTAL — SDV-SDI V1

**Proyecto:** Proyecto Alice SDV-SDI (revisión previa a la construcción del motor)
**Destinatarios:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**Autoría:** Gemini AI / Antigravity
**Fecha:** 2026-12-19
**Referencia:** `AUDITORIA_TECNICA_INDEPENDIENTE_SDV_SDI_V1.md` · `MATRIZ_RIESGOS_Y_MEJORAS_SDV_SDI_V1.csv`

> **Regla de control de cambios:** este documento **no modifica** ni sobrescribe `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`, `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`, `docs/REGISTRO_DE_CAMBIOS_V3.1.md` ni `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`. Cualquier edición sobre esos archivos requiere aprobación explícita de Cris y Will. **Librosa queda absolutamente excluido.**

---

## CATEGORÍA A — Correcciones necesarias antes de construir el motor

Problemas que comprometen la validez técnica, la comparabilidad de pruebas o la integridad acústica. **Deben resolverse documentalmente antes de cerrar la fase documental o aprobar P1.**

### A-01 · Corregir ID de paper erróneo de HT-Demucs (`2211.00541` → `2211.08553`)
- **Problema que resuelve:** cita de un paper ajeno (*Logic-Based Explainability in Machine Learning*) como fuente primaria de HT-Demucs.
- **Fundamento técnico:** verificado en `arxiv.org` (`arXiv:2211.08553` = *Hybrid Transformers for Music Source Separation*).
- **Beneficio esperado:** trazabilidad primaria exacta del observador instrumental prioritario.
- **Coste o complejidad adicional:** mínimo (sustitución puntual de texto en dos archivos).
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§10.2, §13) y `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` (fila `Demucs4 / HT-Demucs`, columna 20).

### A-02 · Definir política formal de propiedad de los coros y voces secundarias (*backings*)
- **Problema que resuelve:** contradicción semántica entre *Reverb Removal* (Maestro §16.2, coros/laterales en `C` / lado voz) y *MVSEP Karaoke* (V3.1 §6.1, Maestro §16.3, coros en `Back-instrum` / lado instrumental).
- **Fundamento técnico:** si SDV y SDI tienen definiciones distintas de qué contiene la "voz", las métricas de contaminación, la resta `R = Mix - (SDV + SDI)` y la comparación H4 dejan de ser comparables.
- **Beneficio esperado:** habilita comparaciones justas H1–H4 y evita duplicación o pérdida de coros al combinar salidas.
- **Coste o complejidad adicional:** bajo (decisión de diseño documental de Cris/Will antes de ejecutar pruebas).
- **Riesgo de introducir nuevos artefactos:** nulo en fase documental; reduce directamente el riesgo de artefactos futuros.
- **Documento / sección a modificar:** `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` (§2, §15.2, §16) y `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§5.4, §6.2, §11-H4).

### A-03 · Documentar el riesgo de colapso mono L/R en `anvuew` y el mapeo de `anvuew_v2_mt_3` / `sucial_mt_4`
- **Problema que resuelve:** el objetivo prioritario del SDV incluye espacialidad estéreo e información independiente L/R, pero `anvuew/dereverb_mel_band_roformer` está entrenado en voz seca mono y `anvuew/dereverb_room` es mono.
- **Fundamento técnico:** declarado literalmente en las fichas oficiales de Hugging Face (`anvuew/dereverb_mel_band_roformer` y `anvuew/dereverb_room`).
- **Beneficio esperado:** evita dañar voces dobladas/estéreo en *Tristania* y *Epica* y distingue qué checkpoint `anvuew` tiene el bug de alineación (`19.1729`/`18.8050`) vs corregido (`mono_20.4029`).
- **Coste o complejidad adicional:** bajo (documentación y marca de verificación `[NC]` para `anvuew_v2_mt_3` / `sucial_mt_4`).
- **Riesgo de introducir nuevos artefactos:** nulo en fase documental.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§5.3, §10.1, §10.5, §11-H2, §13) y `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` (fila `Familia dry-vocal`).

### A-04 · Corregir §6.4 (`18,64` de BS-RoFormer) y §6.5 (`"conserva la instrumental intacta"`) en V3.1
- **Problema que resuelve:** (1) atribución ambigua del SDR `18,64` de `BS Roformer 124 bands` dentro del punto de `SCNet XL IHF`; (2) afirmación técnicamente errónea de que restar `noreverb` del `Mix` deja la instrumental "intacta".
- **Fundamento técnico:** separación entre tablas/modelos (§4.1 vs §4.5) y propagación de errores de fase/fuga en sustracción de señales.
- **Beneficio esperado:** evita decisiones erróneas sobre SCNet XL IHF y sobre limpieza post-SDI.
- **Coste o complejidad adicional:** mínimo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§6.4 línea 239 y §6.5 línea 245).

### A-05 · Separar `R_intra` y `R_inter` y definir diagnóstico del residual
- **Problema que resuelve:** usar `R = Mix - (SDV + SDI)` indistintamente cuando SDV y SDI provienen de un mismo modelo frente a dos familias distintas (*Reverb Removal* + *Karaoke*).
- **Fundamento técnico:** cruzar salidas de modelos distintos produce cancelaciones de fase, duplicación de coros o diferencias de ganancia no atribuibles a pérdida real.
- **Beneficio esperado:** evita reinyectar falsos residuos y dota al proyecto de una taxonomía objetiva (bandas, Mid/Side, correlación cruzada `SDV`↔`SDI`, escucha crítica).
- **Coste o complejidad adicional:** bajo (especificación conceptual + futuros cálculos ligeros sin Librosa).
- **Riesgo de introducir nuevos artefactos:** nulo en fase documental.
- **Documento / sección a modificar:** `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` (§4, §16.4) y `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§9).

### A-06 · Incorporar requisito de remuestreo 48 kHz ↔ 44,1 kHz y distinción `GEGLU`/`SiLU` para SubRoformer
- **Problema que resuelve:** incompatibilidad no gestionada entre el flujo del proyecto (**44,1 kHz estéreo**) y los checkpoints oficiales de `SubRoformer` (**48 kHz**).
- **Fundamento técnico:** confirmado en `ArchiMickey/SubRoformer/docs/checkpoints.md` (`base` = GEGLU; `perceptual_finetuned` = SiLU; ambos a 48 kHz).
- **Beneficio esperado:** garantiza comparaciones justas en H4 y evita alterar transitorios agudos o desalinear muestras silenciosamente.
- **Coste o complejidad adicional:** bajo en documentación; moderado en ejecución futura si se activa SubRoformer local.
- **Riesgo de introducir nuevos artefactos:** bajo si se usa remuestreo de alta calidad documentado; nulo al documentarlo ahora.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§4.4, §7.2, §10.3, §11-H4) y `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` (fila `SubRoformer`).

### A-07 · Operacionalizar H1–H4 e incorporar C4 (enrutamiento híbrido) con protocolo de escucha ciega y sin Librosa
- **Problema que resuelve:** las hipótesis actuales carecen de ventanas, umbrales, *loudness matching*, límite de 7,8 s de `htdemucs_ft`, estratificación de segmentos para metal sinfónico y mención del stack ligero sin Librosa.
- **Fundamento técnico:** sin variables controladas, una prueba futura solo detecta diferencias entre modelos, no mejoras perceptuales reales. Además, bajo/batería y cuerdas/guitarras medias presentan colisiones espectrales opuestas (justificando **C4** junto a C1, C2 y C3).
- **Beneficio esperado:** convierte P1 (si Cris/Will la aprueban) en un experimento reproducible y falsable.
- **Coste o complejidad adicional:** bajo-medio (diseño de protocolo documental de 1 página).
- **Riesgo de introducir nuevos artefactos:** nulo en fase documental.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§7.1, §11) y `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` (columna `Estrategia de entrada (H4)`).

### A-08 · Separar explícitamente inferencia remota (MVSEP) de procesamiento local (Android/Termux)
- **Problema que resuelve:** ambigüedad entre lo ya comprobado en Android/Termux (carga/estéreo/44,1 kHz/alineación) y la ejecución real de modelos neuronales pesados.
- **Fundamento técnico:** `BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT` y `DeFormer` (ref. H100 80 GB) no deben asumirse ejecutables en dispositivo móvil estándar; sí lo es el análisis/álgebra en flotante sin Librosa.
- **Beneficio esperado:** expectativas realistas de memoria, tiempo, cuotas (`5/día`) y reproducibilidad de versiones en MVSEP.
- **Coste o complejidad adicional:** bajo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§1, §8, §10.5, §12).

---

## CATEGORÍA B — Mejoras recomendables

No bloquean el avance documental ni la experimentación inicial, pero elevan el rigor, la claridad y la trazabilidad.

### B-01 · Añadir `[HD]` a la leyenda de §0 de V3.1 y precisar licencia `MIT` del repo `starrytong/SCNet`
- **Problema que resuelve:** etiqueta `[HD]` usada sin definir en §0; licencia de repo oficial `SCNet` figuraba como `DESCONOCIDO`.
- **Fundamento técnico:** consistencia editorial y API oficial de GitHub (`license: MIT` en `starrytong/SCNet`; mantener `DESCONOCIDO` para checkpoints comunitarios en MVSEP).
- **Beneficio esperado:** elimina ambigüedades de lectura y trazabilidad.
- **Coste o complejidad adicional:** mínimo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§0, §10.5, §13) y CSV (fila `SCNet`).

### B-02 · Diferenciar explícitamente qué afirmaciones vienen del paper vs. de checkpoints comunitarios y registrar `becruily`/`anvuew` relevantes
- **Problema que resuelve:** evitar transferir `+0,43/+0,58 dB` (`Mel-Band` paper) o capacidades de bajo (`SCNet XL bass`) a otros checkpoints de la misma arquitectura.
- **Fundamento técnico:** fichas verificadas de `anvuew/karaoke_bs_roformer` (`gpl-3.0`) y familia `becruily` en HF (dentro de las familias ya incluidas, sin ampliar taxonomía).
- **Beneficio esperado:** mayor precisión al elegir checkpoints concretos si se aprueba P1.
- **Coste o complejidad adicional:** bajo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§4.1, §4.2, §4.5, §13).

### B-03 · Documentar advertencia sobre `"loudness más consistente"` en Mel-Band RoFormer
- **Problema que resuelve:** esa observación cualitativa del paper puede ocultar compresión perceptual de matices dinámicos expresivos.
- **Fundamento técnico:** deducción técnica (`[DT]`) derivada de la cita de `arXiv:2310.01809` frente al requisito de dinámica expresiva (Maestro §2.1).
- **Beneficio esperado:** dirige la escucha crítica de H1 a pasajes suaves vs clímax vocal.
- **Coste o complejidad adicional:** mínimo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§5.1, §10.1, §11-H1).

### B-04 · Aclarar orden cronológico de Rondas 2 y 3 en `REGISTRO_DE_CAMBIOS_V3.1.md` y política de §14
- **Problema que resuelve:** Ronda 2 aparece fechada `20-12-2026` y Ronda 3 `19-12-2026` (diferencia UTC vs hora local), y §14 mantiene dos preguntas no localizadas indefinidamente.
- **Fundamento técnico:** higiene de control de versiones y auditoría.
- **Beneficio esperado:** historial cronológico inequívoco y cierre ordenado de pendientes históricos.
- **Coste o complejidad adicional:** mínimo.
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `REGISTRO_DE_CAMBIOS_V3.1.md` (cabecera) e `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§14).

### B-05 · Protocolo de registro de ejecuciones externas en MVSEP
- **Problema que resuelve:** las opciones de MVSEP pueden cambiar internamente sin aviso ni hash público del checkpoint.
- **Fundamento técnico:** buena práctica de reproducibilidad cuando se depende de un servicio cerrado.
- **Beneficio esperado:** trazabilidad futura exacta de cada stem (fecha, nombre literal del desplegable, opciones marcadas, formato y bit depth descargado).
- **Coste o complejidad adicional:** mínimo (una plantilla de metadatos en Markdown/JSON).
- **Riesgo de introducir nuevos artefactos:** nulo.
- **Documento / sección a modificar:** `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` (§12 o anexo operativo).

---

## CATEGORÍA C — Investigación futura

Ideas valiosas que **no justifican retrasar** el cierre documental ni la construcción/prueba inicial acotada.

### C-01 · Evaluar `DeFormer` como extractor multi-familia solo en fase 2 (GPU externa)
- **Problema que resuelve:** descomposición directa en 12 familias sin encadenar modelos por instrumento.
- **Fundamento técnico:** `arXiv:2612.27220`, `docs/deformer.md` de MSST (`44100 Hz`, 2 canales, sin máscaras). Limitaciones actuales: MoisesDB bajo en cuerdas (`2,36`) y piano (`3,11`), hardware ref. H100, `CC-BY-NC 4.0`, formulario `extra_gated_fields`.
- **Beneficio esperado:** cobertura instrumental amplia si una versión futura mejora generalización orquestal.
- **Coste o complejidad adicional:** alto (GPU dedicada y trámite de acceso/licencia).
- **Riesgo de introducir nuevos artefactos:** medio-alto por bajo cSDR actual en cuerdas/teclados.
- **Documento / sección a modificar:** mantener en horizonte (§4.8, §8).

### C-02 · Evaluar viabilidad local de formatos cuantizados (`GGUF` `f16`/`q8_0`) de SubRoformer en ARM64
- **Problema que resuelve:** reducir dependencia de MVSEP para extracción de batería.
- **Fundamento técnico:** existen archivos `.gguf` oficiales en `archimickey/SubRoformer`, con licencia `MIT`.
- **Beneficio esperado:** posible autonomía local en batería si la calidad no se degrada.
- **Coste o complejidad adicional:** alto (compilación/runtime ARM64 + remuestreo 48↔44,1 kHz + pruebas de memoria).
- **Riesgo de introducir nuevos artefactos:** medio (cuantización `q8_0` + remuestreo).
- **Documento / sección a modificar:** §4.4 / §12 (solo como nota de horizonte).

### C-03 · Diferenciación acústica entre reverberación vocal e instrumental y voces guturales/operísticas
- **Problema que resuelve:** ningún modelo auditado resuelve de forma verificada la separación de sala compartida ni reporta métricas en metal sinfónico.
- **Fundamento técnico:** limitación intrínseca del dominio y de los datasets actuales (`MUSDB18-HQ`, `Multisong`, `MoisesDB`).
- **Beneficio esperado:** orientar futuras pruebas específicas sobre *Tristania* y *Epica*.
- **Coste o complejidad adicional:** medio-alto (requiere escucha crítica y eventualmente referencias propias).
- **Riesgo de introducir nuevos artefactos:** bajo si se mantiene como línea de evaluación y no como posproceso agresivo automático.
- **Documento / sección a modificar:** §5.5 / §6.5 / §12.

### C-04 · Fusión/selección avanzada por canal L/R o M/S con *crossfade* de fase controlada
- **Problema que resuelve:** explorar mejoras estéreo tras validar que los modelos individuales no bastan.
- **Fundamento técnico:** alto riesgo de desplazamiento de imagen estéreo y *comb filtering* si se intenta antes de validar modelos base y observadores.
- **Beneficio esperado:** eventual ganancia puntual en colas o panificados extremos.
- **Coste o complejidad adicional:** alto.
- **Riesgo de introducir nuevos artefactos:** **alto** (artefactos de fase y desplazamiento estéreo).
- **Documento / sección a modificar:** §12 (fuera de P1 inicial).

---

## Orden sugerido de ejecución documental (si Cris y Will lo aprueban)

1. Aplicar en un solo parche documental controlado los ítems **A-01 a A-08** y **B-01 a B-04** (sin cambiar ninguna decisión de §11 del encargo).
2. Mantener copia trazable de la versión V3.1 actual (commit `219fe25f3f5d17bce5da34ee1bee4f783ff7522f`) antes de emitir una eventual `V3.2`.
3. Solo después de la revisión de Cris y aprobación de Will, decidir si se aprueba **P1** (con el protocolo operacionalizado de A-07 y B-05).
