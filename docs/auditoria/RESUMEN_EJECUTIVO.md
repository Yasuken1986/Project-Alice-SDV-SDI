# RESUMEN EJECUTIVO — AUDITORÍA TÉCNICA SDV-SDI V1

**Para:** Cris (Dirección técnica) · Will (Propietario y autoridad final)
**De:** Gemini AI / Antigravity
**Fecha:** 2026-12-19
**Base auditada:** `Yasuken1986/Project-Alice-SDV-SDI` · rama `main` · commit `219fe25f3f5d17bce5da34ee1bee4f783ff7522f`

---

## Veredicto

> **2. APTO CON CORRECCIONES DOCUMENTALES**

La investigación V3.1 **no necesita repetirse** y el conjunto de familias seleccionado es adecuado en alcance (sin necesidad de añadir nuevas arquitecturas). Sin embargo, antes de cerrar la fase documental, aprobar P1 o construir el motor, deben corregirse **defectos concretos y delimitados** detectados en la auditoría. **Esta auditoría no aprueba P1 ni autoriza la construcción del motor.**

---

## Hallazgos que requieren atención inmediata de dirección

1. **Propiedad de coros y *backings* (decisión de diseño pendiente):** las bases vigentes tienen semánticas incompatibles (`Reverb Removal` en Maestro §16.2 incluye coros/laterales en el lado voz; `MVSEP Karaoke` deja coros en el lado instrumental). Sin fijar esta regla, H4 y el residual `R` no son comparables.
2. **Riesgo de colapso mono L/R en `anvuew`:** la ficha oficial de `anvuew/dereverb_mel_band_roformer` indica entrenamiento **mono** (y `anvuew/dereverb_room` es mono), lo que puede degradar voces estéreo/dobladas y contradice la prioridad espacial del SDV. Además, `19.1729`/`18.8050` tienen un bug de alineación (`mono_20.4029` lo corrige).
3. **Incompatibilidad 48 kHz vs. 44,1 kHz en `SubRoformer`:** ambos checkpoints oficiales (`base` GEGLU y `perceptual` SiLU) operan a **48 kHz**, exigiendo control explícito de remuestreo frente al estándar de **44,1 kHz** del proyecto.
4. **Residual `R_intra` vs. `R_inter`:** combinar `SDV` (*Reverb Removal*) con `SDI` (*Karaoke*) mezcla dos familias distintas y puede duplicar coros o cancelar fase. Debe separarse `R_intra` (mismo pipeline) de `R_inter` (cruce de familias) y diagnosticar el residual antes de cualquier reinyección.
5. **Errores factuales puntuales verificados:**
   - Paper erróneo para HT-Demucs: `arXiv:2211.00541` (*Logic-Based Explainability*) debe sustituirse por **`arXiv:2211.08553`** (*Hybrid Transformers for Music Source Separation*).
   - En V3.1 §6.4 se mezcla `18,64` (`BS-RoFormer 124 bands`) en el punto de `SCNet XL IHF`.
   - En V3.1 §6.5 se afirma erróneamente que restar `noreverb` del `Mix` deja la instrumental *"intacta"*.
6. **Operacionalización de H1–H4 + C4:** definir ventanas, umbrales, *loudness matching* en PVA ciega, límite de 7,8 s de `htdemucs_ft`, stack ligero **sin Librosa**, e incluir **C4** (enrutamiento híbrido por tipo de instrumento) como alternativa adicional comparable junto a C1, C2 y C3.
7. **Frontera operativa Android/Termux vs. MVSEP:** separar explícitamente la inferencia de modelos pesados (servicio remoto/GPU externa) del análisis y álgebra local en flotante.

---

## Recomendación final

1. **Conservar intactas** todas las decisiones técnicas vigentes (bases SDV/SDI, Mel-Band, HT-Demucs FT, SCNet multifunción, C2 como hipótesis inicial, PolarFormer condicionado, SubRoformer reserva, MDX23C reevaluable, DeFormer horizonte, P1 sin aprobar, exclusión absoluta de Librosa).
2. **Autorizar un único ajuste documental** con las correcciones de Categoría A (y mejoras B-01 a B-04) descritas en `PROPUESTA_OPTIMIZACION_DOCUMENTAL_SDV_SDI_V1.md`, preservando la trazabilidad de la versión V3.1 actual.
3. **Decidir como dirección técnica** la política de propiedad de los coros/backings (SDV vs SDI vs tercer stem `BV/Choir`) antes de pasar a cualquier prueba experimental.

---

## Entregables generados en `docs/auditoria/`

- `docs/auditoria/AUDITORIA_TECNICA_INDEPENDIENTE_SDV_SDI_V1.md`
- `docs/auditoria/MATRIZ_RIESGOS_Y_MEJORAS_SDV_SDI_V1.csv`
- `docs/auditoria/PROPUESTA_OPTIMIZACION_DOCUMENTAL_SDV_SDI_V1.md`
- `docs/auditoria/RESUMEN_EJECUTIVO.md`

*Los documentos originales de `docs/` no han sido modificados ni sobrescritos.*

*A la espera de la auditoría independiente de Cris y la decisión de Will.*
