# PROPUESTA DE ACTUALIZACIÓN DOCUMENTAL — SDV-SDI V3.2

**Proyecto:** Proyecto Alice SDV-SDI
**Destinatarios:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**Autoría:** Gemini AI / Antigravity
**Fecha:** 2026-12-19 (hora local `-08:00` / 2026-12-20 UTC)
**Estado:** **PROPUESTA** — los archivos originales **NO han sido modificados ni sobrescritos**. Se conservan intactos en `main` (`a4897cc18907cf3d720b6252c2f72bbd8eb5b5fe`) hasta aprobación explícita.

> **Restricciones respetadas:** no se añaden nuevos modelos ni familias; no se cambian las bases SDV/SDI; **C4** no se convierte en requisito (solo nota de hipótesis futura opcional); **P1** sigue sin aprobación; **Librosa** absolutamente excluido.

---

## 1. Archivos originales que se propone actualizar (solo tras aprobación)

1. `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` → pasaría a V3.2 (conservando copia trazable de V3.1).
2. `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` → actualización puntual de 3 filas (`Demucs4 / HT-Demucs`, `SCNet`, `SubRoformer` y nota `Familia dry-vocal`).
3. `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` → nota aclaratoria breve en §4 y §16.4 (sin alterar decisiones vigentes ni §14).
4. `docs/REGISTRO_DE_CAMBIOS_V3.1.md` → aclaración de zona horaria entre Rondas 2 y 3.

---

## 2. Cambios propuestos en `INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md`

### P-01 · §0 Convenciones de evidencia (líneas 15–23) — Secundaria #1
- **Motivo:** la etiqueta `[HD]` se usa en todo el informe y el CSV sin figurar en §0.
- **Texto propuesto a añadir bajo la línea de `[DOC]`:**
  > - **`[HD]`** — equivalente histórico de `[DOC]` (*Hecho Documentado*), conservado por trazabilidad en tablas previas; en nuevas entradas se utiliza `[DOC]`.

### P-02 · §4.2 y §4.5 — Secundaria #2 y #3 (Papers vs. checkpoints + licencia MIT `SCNet`)
- **Motivo:** diferenciar resultados publicados en papers de checkpoints comunitarios, y registrar la licencia `MIT` del repositorio oficial `starrytong/SCNet`.
- **Texto propuesto en §4.2 (al final del párrafo "En MVSEP"):**
  > Nota de trazabilidad: las cifras `+0,43/+0,58 dB`, la debilidad en bajo y la observación cualitativa *"voces más suaves"* corresponden al modelo del paper de ByteDance (`arXiv:2310.01809`), no necesariamente a los checkpoints comunitarios listados en MVSEP (`gabox`, `@aufr33+viperx`, `becruily`).
- **Texto propuesto en §4.5 (al final de "Qué es"):**
  > Licencia del repositorio oficial `https://github.com/starrytong/SCNet`: **MIT** `[DOC]`. Esta licencia no se extiende automáticamente a checkpoints comunitarios o variantes alojadas en MVSEP (`DESCONOCIDO` `[NC]`).

### P-03 · §4.4 SubRoformer (línea 138) — **C-04**
- **Motivo:** distinguir configuración publicada (48 kHz), frecuencia interna no verificada y **salida efectiva comprobada por Will (44,1 kHz)**; no inventar remuestreo interno ni presentarlo como bloqueo.
- **Texto propuesto (sustituir la última oración de la línea 138):**
  > Respecto a la frecuencia de muestreo deben distinguirse tres conceptos: **(1)** los checkpoints y configuraciones públicos en `ArchiMickey/SubRoformer` (`base` 1,4M con `GEGLU` y `perceptual_finetuned` +200k con `SiLU`) están asociados documentalmente a **48 kHz** `[DOC]`; **(2)** la frecuencia interna empleada durante la inferencia en cada implementación concreta no ha sido verificada aquí (`[NC]`, no se presume remuestreo interno); **(3)** **el archivo exportado observado directamente por Will en el proyecto es de 44,1 kHz** `[USER]`. Por tanto, la frecuencia de muestreo **no constituye un bloqueo** para el proyecto. El rendimiento local en hardware móvil sigue sin verificar `[NC]`.

### P-04 · §5.3 Reverberación y espacialidad (línea 196) — **C-03**
- **Motivo:** separar limitación *mono* vs. bug de alineación en `anvuew`, no atribuirlos automáticamente a `anvuew_v2_mt_3`/`sucial_mt_4`, y definir qué debe evaluarse sin descartar la familia.
- **Texto propuesto (añadir al final del punto sobre `Sucial/anvuew` en §5.3):**
  > **Distinción crítica en `anvuew/dereverb_mel_band_roformer` `[DOC]`:** no debe confundirse el **bug de alineación** (presente en `sdr_19.1729` y `less_aggressive_sdr_18.8050`, corregido en `mono_sdr_20.4029`) con la **limitación por entrenamiento con voz seca *mono*** (inherente al conjunto de entrenamiento de la ficha, que puede afectar voces estéreo, dobladas o panoramizadas; `anvuew/dereverb_room` es también `Channels: mono`). **Salvaguarda:** esta advertencia **no** se atribuye automáticamente a `anvuew_v2_mt_3` ni a `sucial_mt_4` (Maestro §3), cuya correspondencia exacta con los checkpoints públicos actuales sigue siendo **DESCONOCIDO (`[NC]`)**. No se descarta la familia; su evaluación debe incluir: **imagen estéreo, diferencias L/R, voces dobladas y coros, timbre/naturalidad, y ambiente/colas de reverberación** `[TEST]`.

### P-05 · §6.4 Conservación de cuerpo y espacialidad (línea 239) — **C-05**
- **Motivo:** eliminar atribución errónea del `18,64` de `BS Roformer 124 bands` dentro del bullet de `SCNet XL IHF`.
- **Texto propuesto (sustituir la línea 239):**
  > - **SCNet XL IHF** `[3RD/RP]`: SDR instrumental publicado en Multisong ~18,4 según variantes de fullness de la página de algoritmos `[RP, no comparar entre tablas]` (nota: la cifra **18,64** citada previamente pertenece a **`BS Roformer 124 bands (ver. 2026.07)`**, ver §4.1, **no** a `SCNet XL IHF`).

### P-06 · §6.5 Posible reducción selectiva de reverb vocal (línea 245) — **C-05**
- **Motivo:** corregir la afirmación de que restar `noreverb` del `Mix` *"conserva la instrumental intacta"*.
- **Texto propuesto (sustituir la línea 245):**
  > - Aplicar Reverb Removal al stem vocal (y no al mix) busca actuar sobre el canal vocal `[DT]`, pero reconstruir la instrumental por resta (`Mix − noreverb`) **no es una operación acústicamente transparente ni garantiza dejar la instrumental intacta**: puede introducir **fugas de voz, pérdidas instrumentales, errores de fase, alteraciones de amplitud y artefactos transitorios**. El residuo obtenido (`Mix − noreverb`) tampoco debe asumirse como reverberación pura `[HIP]`.

### P-07 · §7.1 / §8 — Coros y no-exclusividad SDV/SDI (**C-02**) y plano remoto vs. local (Secundarias #4 y #5)
- **Texto propuesto a añadir en §8 (debajo de la tabla de roles):**
  > **Aclaración sobre coros y complementariedad (`C-02`):** el Archivo Maestro (§15.2) **ya establece** la intención sonora: SDV debe preservar voz principal, coros, dobles y armonías deliberadas; SDI debe reducir contaminación vocal, coros y voces secundarias cuando sea viable. No obstante, cuando SDV y SDI proceden de familias o procedimientos distintos (`Reverb Removal` y `MVSEP Karaoke`), **no** son necesariamente salidas exclusivas ni complementarias: no debe asumirse `Mix = SDV + SDI`, no se exige asignar todos los coros a una única salida y **no se introduce un tercer stem coral obligatorio**. Las fugas, duplicaciones y pérdidas de coros se evalúan perceptualmente.
  >
  > **Separación de planos de ejecución:** se distingue entre **(a) inferencia remota** en MVSEP (sujeta a cuotas y versiones del servicio) y **(b) procesamiento local en Android/Termux** (análisis y álgebra en flotante, **sin Librosa**). El dispositivo móvil **no** debe asumirse capaz de ejecutar automáticamente cualquier modelo pesado (`BS-RoFormer 124 bands`, `SCNet XL`, `HT-Demucs FT`, `DeFormer`).
- **Nota sobre C4 en §7.1 (sin convertirlo en requisito):**
  > *Nota opcional de horizonte:* una eventual estrategia híbrida por instrumento (**C4**) **no** se incorpora como requisito ni altera el alcance de H4 (C1 vs. C2, con C3 como alternativa adicional); queda únicamente como hipótesis futura opcional.

### P-08 · §9 Relación con la sección 16 del Maestro — **C-06** (`R_intra` vs `R_inter`)
- **Texto propuesto (añadir como punto 4 en §9):**
  > 4. **Distinción conceptual del residual (`R_intra` vs. `R_inter`):**
  >    - **`R_intra`:** discrepancia residual entre salidas asociadas a una **misma familia o procedimiento** de separación, bajo condiciones comparables.
  >    - **`R_inter`:** discrepancia algebraica al combinar salidas provenientes de **familias o procedimientos independientes**.
  >    No se asume que `R_inter` represente contenido musical perdido ni recuperable, y **no se autoriza reinyección automática del residual**. Cualquier evaluación futura del residual debe considerar contenido vocal e instrumental, reverberación, coros, fase y correlación, diferencias L/R, artefactos y escucha crítica (sin crear una arquitectura compleja de análisis en esta etapa).

### P-09 · §10.2 (línea 334) y §13 (línea 407) — **C-01** (`arXiv:2211.08553`)
- **Texto propuesto:**
  - En §10.2 línea 334: sustituir `arXiv:2211.00541` por **`arXiv:2211.08553`**.
  - En §13 línea 407: sustituir `https://arxiv.org/abs/2211.00541` por **`https://arxiv.org/abs/2211.08553`**.
  - En §13 línea 402 (fila `SCNet`): añadir `licencia repo oficial: MIT (no extensible automáticamente a checkpoints MVSEP [NC])`.
  - *(No modificar ninguna otra referencia de §13 sin error demostrable.)*

### P-10 · §10.5 Estado de disponibilidad (filas `SCNet`, `SubRoformer`, `dry/other`) — **C-03, C-04, Secundaria #2**
- `SCNet`: columna Licencia → `MIT (repo oficial starrytong/SCNet) [DOC]; checkpoints MVSEP: DESCONOCIDO [NC]`.
- `SubRoformer`: añadir en nota/acceso → `config/checkpoint HF: 48 kHz [DOC]; salida observada por Will: 44,1 kHz [USER]; no es bloqueo`.
- `dry/other`: añadir referencia breve → `anvuew: entrenamiento mono ≠ bug alineación (19.1729/18.8050 vs mono_20.4029); correspondencia con anvuew_v2_mt_3/sucial_mt_4: [NC]`.

---

## 3. Cambios propuestos en `MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv`

- **Fila `Demucs4 / HT-Demucs` (columna 20 `Fuente directa / trazabilidad`):** sustituir `https://arxiv.org/abs/2211.00541` por **`https://arxiv.org/abs/2211.08553`**.
- **Fila `SCNet` (columna 17 `Licencia y restricciones de uso`):** sustituir `DESCONOCIDO` por `MIT (repo oficial starrytong/SCNet) [DOC]; checkpoints comunitarios en MVSEP: DESCONOCIDO [NC]`.
- **Fila `SubRoformer` (columna 18 `Nota clave`):** añadir `Checkpoints/config HF asociados a 48 kHz (base GEGLU / perceptual SiLU) [DOC]; salida efectiva observada por Will: 44,1 kHz [USER]; no es bloqueo`.
- **Fila `Familia dry-vocal (Sucial/anvuew)` (columna 18 `Nota clave`):** añadir `En anvuew, limitación de entrenamiento mono ≠ bug de alineación (corregido en mono_20.4029); correspondencia con anvuew_v2_mt_3/sucial_mt_4: [NC]`.

---

## 4. Cambios propuestos en `SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md`

*(Cambios mínimos aditivos; no se altera ninguna decisión ni §14.)*

- **§4 (al final de la sección, tras línea 230):** añadir nota breve con la distinción **`R_intra`** vs. **`R_inter`**, aclarando que no se asume que `R_inter` sea contenido perdido recuperable y que no se autoriza reinyección automática.
- **§16.4 (junto a la precaución de la línea 799):** añadir aclaración de que las salidas SDV y SDI de familias distintas (`Reverb Removal` y `MVSEP Karaoke`) no constituyen necesariamente componentes exclusivos ni complementarios (no asumir `Mix = SDV + SDI` ni imponer tercer stem coral obligatorio; evaluar fugas/duplicaciones/pérdidas de coros perceptualmente).

---

## 5. Cambio propuesto en `REGISTRO_DE_CAMBIOS_V3.1.md`

- **Cabecera (línea 5):** aclarar la zona horaria para evitar aparente inversión cronológica:
  > **Ronda 1:** 19-12-2026 · **Ronda 2:** 20-12-2026 (UTC) · **Ronda 3:** 19-12-2026 (hora local `-08:00` / 20-12-2026 UTC) · **Autoría:** Alice AI (rondas 1–2); Gemini AI / Antigravity (ronda 3).

---

*Estos cambios solo deben aplicarse a los documentos originales una vez aprobados por Cris y Will, preservando la versión anterior por trazabilidad.*
