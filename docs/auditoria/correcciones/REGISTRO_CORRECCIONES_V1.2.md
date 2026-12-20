# REGISTRO DE CORRECCIONES — CIERRE DOCUMENTAL SDV-SDI V1.2

**Proyecto:** Proyecto Alice SDV-SDI
**Dirección técnica:** Cris · **Propietario y autoridad final:** Will · **Ejecución documental:** Gemini AI / Antigravity
**Fecha de elaboración:** 2026-12-19 (`-08:00`, metadato de sesión)
**Commit base de referencia:** `465c9da852d92fc086f0043a5368dd290bbc51e6` (`2026-12-20T05:05:26Z`, rama `main`)

---

## 1. Archivos creados en esta entrega (`docs/auditoria/correcciones/`)

**No se sobrescribieron ni modificaron** las versiones anteriores (`V1.1`, `V3.2`), los entregables de `docs/auditoria/` (V1) ni ninguno de los documentos originales de `docs/`.

| Archivo nuevo | Función | Relación con versiones previas |
|---|---|---|
| `docs/auditoria/correcciones/CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.2.md` | Versión final de la corrección de auditoría con los dos ajustes V1.2 aplicados (secciones ya aceptadas conservadas intactas) | Sustituye documentalmente a `V1.1` (sin borrarla) |
| `docs/auditoria/correcciones/PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.1.md` | Propuesta final de cambios para V3.1, CSV, Maestro y Registro V3.1 con los dos ajustes V1.2 aplicados | Sustituye documentalmente a `V3.2` (sin borrarla) |
| `docs/auditoria/correcciones/REGISTRO_CORRECCIONES_V1.2.md` | Este registro final de trazabilidad y cierre documental | Extiende `REGISTRO_CORRECCIONES_V1.1.md` (sin borrarlo) |

---

## 2. Ajustes incorporados en V1.2 (alcance estricto)

| Ajuste V1.2 | Secciones actualizadas | Corrección aplicada | Motivo |
|---|---|---|---|
| **Corrección 1 — SubRoformer y frecuencia de muestreo** | `CORRECCION_..._V1.2.md` (`C-04`, §4); `PROPUESTA_..._V3.2.1.md` (`P-03`, `P-10`, CSV `SubRoformer`) | Diferencia explícitamente: **(1)** salida CLI oficial documentada a **48 kHz** `[DOC]`; **(2)** archivos exportados a **44,1 kHz** observados directamente por Will `[USER]`; **(3)** causa de la diferencia y frecuencia interna no determinadas documentalmente (`[NC]`, sin afirmar remuestreo interno). Sin generalizar ni tratar como bloqueo. Conserva **SubRoformer** como **reserva para batería** | Evitar generalizaciones y mantener rigor entre documentación oficial y observación directa del proyecto |
| **Corrección 2 — Fechas y zonas horarias** | `CORRECCION_..._V1.2.md` (cabecera, §2 #6); `PROPUESTA_..._V3.2.1.md` (cabecera, §5) | Retirada la atribución no verificable de `(UTC)` a la **Ronda 2** (se conserva `20-12-2026` sin zona horaria inventada). Conservada `19-12-2026` en **Ronda 1** sin zona horaria inventada. En **Ronda 3**, separada la fecha del registro (`19-12-2026`) de las marcas temporales verificables (sesión `2026-12-19T20:36:05-08:00` y commit GitHub `2026-12-20T04:40:05Z`). Sin alterar fechas históricas | No atribuir zonas horarias sin marca temporal verificable |

*(Las correcciones `C-01`, `C-02`, `C-03`, `C-05`, `C-06` y las mejoras secundarias #1–#5 ya aceptadas en V1.1 permanecen sin cambios.)*

---

## 3. Historial completo de commits en `main` (referencia verificable)

- `219fe25f3f5d17bce5da34ee1bee4f783ff7522f` (`2026-12-20T04:40:05Z`) — Publicación de V3.1 (ronda 3) en `docs/`.
- `a4897cc18907cf3d720b6252c2f72bbd8eb5b5fe` (`2026-12-20T04:56:44Z`) — Publicación de Auditoría Técnica Independiente V1 en `docs/auditoria/`.
- `465c9da852d92fc086f0043a5368dd290bbc51e6` (`2026-12-20T05:05:26Z`) — Publicación de Corrección V1.1 y Propuesta V3.2 en `docs/auditoria/correcciones/`.
- **Actual (pendiente de sincronización manual a GitHub):** Cierre documental V1.2 en `docs/auditoria/correcciones/`.

---

## 4. Confirmación de alcance y originales intactos

- **Documentos originales intactos:** `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`, `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`, `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`, `docs/REGISTRO_DE_CAMBIOS_V3.1.md`, `docs/auditoria/*` (V1) y versiones `V1.1`/`V3.2` de `docs/auditoria/correcciones/`.
- **Decisiones preservadas:** MVSEP Reverb Removal (SDV), MVSEP Karaoke (SDI), Mel-Band RoFormer (observador vocal), HT-Demucs FT (observador instrumental), SCNet (multifunción según checkpoint), PolarFormer (condicionado), SubRoformer (reserva para batería), MDX23C (reevaluable para guitarras), DeFormer (horizonte futuro), C1/C2/C3 sin cambios, C4 no es requisito, **P1 sin aprobar**, **Librosa absolutamente excluido**.
- **Tareas no realizadas (dentro del límite de autorización):** sin código, sin scripts, sin pruebas sintéticas/funcionales/auditivas, sin descargas ni inferencias de modelos, sin ganador acústico, sin diseño/construcción del motor.

*Último encargo documental de esta etapa. A la espera de sincronización manual y posterior dirección técnica de Cris.*

— Fin del registro V1.2 —
