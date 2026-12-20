# REGISTRO DE CORRECCIONES — AUDITORÍA SDV-SDI V1.1

**Proyecto:** Proyecto Alice SDV-SDI
**Dirección técnica:** Cris · **Propietario y autoridad final:** Will · **Ejecución documental:** Gemini AI / Antigravity
**Fecha:** 2026-12-19 (hora local `-08:00` / 2026-12-20 UTC)
**Commit base de referencia:** `a4897cc18907cf3d720b6252c2f72bbd8eb5b5fe` (rama `main`)

---

## 1. Archivos creados en esta entrega (`docs/auditoria/correcciones/`)

No se ha modificado, sobrescrito ni eliminado ningún archivo original del repositorio (`docs/` ni `docs/auditoria/`).

| Archivo nuevo | Función | Relación con hallazgos originales |
|---|---|---|
| `docs/auditoria/correcciones/CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.1.md` | Corrección controlada de hallazgos de la auditoría V1 con separación explícita entre `[DOC]`, `[RP]`, `[USER]`, `[DT]`, `[HIP]` y `[NC]` | C-01 (`HC-01`), C-02 (`HC-02`), C-03 (`HC-03`), C-04 (`HC-04` rectificado), C-05 (`HC-05`), C-06 (`HC-06`), mejoras secundarias 1–6 |
| `docs/auditoria/correcciones/PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.md` | Texto exacto propuesto por sección para actualizar V3.1, CSV, Maestro y Registro V3.1 (pendiente de aprobación) | P-01 a P-10 + ajustes en CSV, Maestro y Registro V3.1 |
| `docs/auditoria/correcciones/REGISTRO_CORRECCIONES_V1.1.md` | Este registro de trazabilidad, motivos e historial | Control de cambios |

---

## 2. Trazabilidad de correcciones respecto a la Auditoría V1

| Código instrucción | Hallazgo V1 relacionado | Cambio / ajuste realizado | Motivo |
|---|---|---|---|
| **C-01** | `HC-01` | Corrección propuesta de `arXiv:2211.00541` → `arXiv:2211.08553` sin tocar otras referencias | Cita primaria errónea verificada en `arxiv.org` |
| **C-02** | `HC-02` | Reconoce que Maestro §15.2 **ya define** la intención de coros; aclara no-exclusividad SDV/SDI entre familias, descarta tercer stem coral obligatorio y no asume `Mix = SDV + SDI` | Evitar presentar como inexistente una decisión ya escrita y no forzar partición matemática artificial |
| **C-03** | `HC-03` | Distingue limitación *mono* de entrenamiento vs. bug de alineación (`19.1729`/`18.8050` vs `mono_20.4029`); prohíbe atribuirlo automáticamente a `anvuew_v2_mt_3`/`sucial_mt_4` (`[NC]`); define requisitos de evaluación estéreo/L-R sin descartar la familia | Evitar generalizaciones indebidas y proteger espacialidad estéreo |
| **C-04** | `HC-04` *(rectificado)* | Corrige la afirmación de V1 de que SubRoformer exporta a 48 kHz; distingue (1) config/checkpoint publicado (48 kHz), (2) frecuencia interna no verificada (`[NC]`), (3) **salida efectiva observada por Will (44,1 kHz)** `[USER]`; deja de tratarse como bloqueo | Respetar comprobación directa del propietario y no inventar remuestreo interno |
| **C-05** | `HC-05` | Separa `18,64` (`BS Roformer 124 bands`) de `SCNet XL IHF` (§6.4) y elimina *"conserva la instrumental intacta"* (§6.5) listando los 5 riesgos de la sustracción | Evitar sobrevaloración de modelos y falsa transparencia acústica de restas |
| **C-06** | `HC-06` | Simplifica la distinción `R_intra` vs. `R_inter` sin arquitectura compleja, sin asumir recuperación de contenido en `R_inter` y sin reinyección automática | Claridad operativa sin burocracia técnica |
| **Secundaria #1** | `HM-01` | Propone definir `[HD]` como equivalente histórico de `[DOC]` en §0 | Consistencia editorial |
| **Secundaria #2** | `HM-03` | Propone precisar licencia `MIT` del repo oficial `starrytong/SCNet`, separándola de checkpoints MVSEP (`DESCONOCIDO`) | Exactitud legal/documental |
| **Secundaria #3** | `HI-02` | Propone explicitar diferencia entre métricas de papers y checkpoints comunitarios | Evitar transferencia injustificada de resultados |
| **Secundaria #4–5** | `HI-05` | Propone separar inferencia remota (MVSEP) de procesamiento local Android/Termux y no asumir ejecución móvil de modelos pesados | Expectativas realistas de ejecución |
| **Secundaria #6** | `HM-02` | Propone aclarar fechas UTC vs hora local (`-08:00`) y autoría por ronda en `REGISTRO_DE_CAMBIOS_V3.1.md` | Trazabilidad cronológica clara |
| **C4 (alcance)** | `HI-01` *(ajustado)* | Retirado como requisito obligatorio; queda solo como nota de hipótesis futura opcional | Cumplir §4 de las instrucciones |

---

## 3. Archivos originales que se propone actualizar (no modificados aún)

1. `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`
2. `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`
3. `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`
4. `docs/REGISTRO_DE_CAMBIOS_V3.1.md`

*(Los documentos de `docs/auditoria/` V1 también se conservan intactos como historial de la primera revisión.)*

---

## 4. Historial resumido y restricciones cumplidas

- `219fe25f3f5d17bce5da34ee1bee4f783ff7522f` — Publicación de V3.1 (ronda 3) en `main`.
- `a4897cc18907cf3d720b6252c2f72bbd8eb5b5fe` — Publicación de Auditoría Técnica Independiente V1 en `docs/auditoria/`.
- **Actual (local, pendiente de sincronización manual a GitHub):** Corrección V1.1 y Propuesta V3.2 en `docs/auditoria/correcciones/`.
- **Restricciones verificadas:** sin código, sin scripts, sin descargas ni ejecuciones de modelos, sin pruebas de audio, sin ganadores acústicos, sin nuevos modelos/familias, **P1 sin aprobar**, **Librosa absolutamente excluido**, **no se declara cerrada la fase documental ni se autoriza la construcción del motor**.

— Fin del registro V1.1 —
