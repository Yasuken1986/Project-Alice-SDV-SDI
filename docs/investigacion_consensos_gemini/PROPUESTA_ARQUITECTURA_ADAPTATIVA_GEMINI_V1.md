# Propuesta Conceptual de Arquitectura Adaptativa SDV-SDI (V1)

- **Proyecto:** `Project-Alice-SDV-SDI`
- **Destinataria / Dirección técnica:** Cris
- **Propietario:** Will
- **Autoría:** Gemini AI / Antigravity (investigación independiente)
- **Estado:** **Propuesta conceptual NO aprobada.** No es especificación final de motor, no autoriza implementación ni construcción de `P1`, y no presupone ganadores acústicos.

---

## 1. Principios de diseño

1. **Asimetría de objetivos:** SDV y SDI poseen funciones de decisión, tolerancias al riesgo y *fallbacks* **separados**. No se impone la restricción dura $\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}} = X$.
2. **Separación cómputo remoto / análisis local:**
   - **Remoto (MVSEP / GPU externa):** ejecución de modelos pesados (*MVSEP Reverb Removal*, *MVSEP Karaoke*, observadores y futuros candidatos).
   - **Local ligero (Android / Termux):** verificación de cabeceras WAV, alineamiento, diagnósticos ligeros y combinadores numéricos en `float32/float64` usando exclusivamente herramientas ligeras (`numpy`, `scipy`, `soundfile`). **`librosa` está absolutamente excluido.**
3. **Primero seguridad de fase, después combinación:** ninguna fusión de señales ocurre sin verificar antes frecuencia de muestreo real, alineamiento temporal y coherencia compleja inter-modelo $\gamma_{ab}$.
4. **Progresión disciplinada:** iniciar en **Nivel 1 (global por canción)** antes de considerar **Nivel 2 (secciones)**; diferir **Nivel 3 (local/corto)** y métodos entrenados (*MoE*, *Temperature Scaling*).
5. **Independencia conceptual:** esta arquitectura no reproduce ni deriva de los «seis consensos» de `SDV-SDI_SGM`.

---

## 2. Diagrama conceptual de flujo (dual asimétrico, Etapa A — Nivel 1)

```mermaid
flowchart TD
    X["Mezcla original X (estéreo 44,1 kHz)"] --> R_SDV["Inferencia remota: candidatos SDV<br/>(Base: MVSEP Reverb Removal + observadores)"]
    X --> R_SDI["Inferencia remota: candidatos SDI<br/>(Base: MVSEP Karaoke + observadores)"]

    R_SDV --> V1["Verificador previo WAV y alineamiento<br/>(FS real, canales, duración, retardo, picos)"]
    R_SDI --> V2["Verificador previo WAV y alineamiento<br/>(FS real, canales, duración, retardo, picos)"]

    V1 --> D1["Diagnóstico ligero SDV (Nivel 1, sin Librosa)<br/>Coherencia γ, desacuerdo D, Mid/Side, colas"]
    V2 --> D2["Diagnóstico ligero SDI (Nivel 1, sin Librosa)<br/>Coherencia γ, desacuerdo D, Mid/Side, transitorios"]

    D1 --> G1{"¿γ >= umbral y<br/>calidad homogénea?"}
    G1 -- "No / alto desacuerdo" --> F1["Fallback seguro SDV:<br/>Base MVSEP Reverb Removal + bandera revisión"]
    G1 -- "Sí" --> S1["Combinador candidato SDV<br/>(selección discreta / avg_wave / Huber si M>=3 diversos)"]

    D2 --> G2{"¿γ >= umbral y<br/>calidad homogénea?"}
    G2 -- "No / alto desacuerdo" --> F2["Fallback seguro SDI:<br/>Base MVSEP Karaoke + bandera revisión"]
    G2 -- "Sí" --> S2["Combinador candidato SDI<br/>(selección discreta / avg_wave / Huber si M>=3 diversos)"]

    S1 --> O1["Salida SDV candidata"]
    F1 --> O1
    S2 --> O2["Salida SDI candidata"]
    F2 --> O2

    O1 -.-> M["Monitor diagnóstico del residual R = X - (SDV + SDI)<br/>(SOLO alerta; NO modifica ni fuerza suma cero)"]
    O2 -.-> M
    X -.-> M
```

### Vista ASCII de respaldo

```text
  [Mezcla X: estéreo 44,1 kHz]
         |
         +---> (Remoto MVSEP) ---> Candidatos SDV ---> [Verificador FS/Alineam.] ---> [Diag. SDV: γ, D, M/S]
         |                                                                                    |
         |                                                                           +--------+--------+
         |                                                                           | γ baja / D alta | γ OK
         |                                                                           v                 v
         |                                                                 [Base Reverb Rem.]   [Combinador SDV]
         |                                                                           +--------+--------+
         |                                                                                    v
         |                                                                           [SDV candidata]
         |
         +---> (Remoto MVSEP) ---> Candidatos SDI ---> [Verificador FS/Alineam.] ---> [Diag. SDI: γ, D, M/S]
                                                                                              |
                                                                                     +--------+--------+
                                                                                     | γ baja / D alta | γ OK
                                                                                     v                 v
                                                                           [Base Karaoke]       [Combinador SDI]
                                                                                     +--------+--------+
                                                                                              v
                                                                                     [SDI candidata]

         [Monitor de Residual R = X - (SDV + SDI)]  <-- Solo lectura / alertas de anomalía (sin forzar R -> 0)
```

---

## 3. Verificador previo de integridad y alineamiento

Antes de calcular cualquier indicador o promedio sobre los WAV exportados por modelos remotos `[DOC]` `[DT]`:

1. **Inspección de cabecera real:** leer frecuencia de muestreo (`sr`), número de canales (esperado: 2), profundidad de bits y longitud en muestras. **No asumir `sr` a partir del nombre del modelo** (ejemplo documentado del proyecto: *SubRoformer* documenta 48 kHz en CLI oficial, pero Will observó 44,1 kHz en su flujo real `[DOC]`, con causa `[NC]`).
2. **Normalización de formato:** convertir internamente a `float32/float64` (sin *clipping* ni dithering intermedio) y verificar si existe desajuste de longitud de bordes.
3. **Detección de retardo relativo ($\Delta t$):** correlación cruzada acotada por bloques (sin Librosa) entre cada observador y la base. Si $|\Delta t|$ supera el margen submuestra o varía a lo largo de la pista (*drift* temporal), **bloquear la fusión de señales** y permitir únicamente selección discreta `[DT]`.
4. **Chequeo de polaridad y ganancia:** verificar que el signo no esté invertido ($\rho < 0$) y que no exista un desajuste de volumen artificial (p. ej. $-3\text{ dB}$ o $+6\text{ dB}$ por convención de normalización) que sesgue promedios o medianas.

---

## 4. Pseudocódigo conceptual (NO ejecutable)

El siguiente esquema ilustra la lógica de decisión **Nivel 1** propuesta como hipótesis de estudio (`[HIP]`):

```text
PROCEDIMIENTO evaluar_rama_independiente(rama, mezcla_X, base_S0, observadores, umbrales):

    // Paso 1: Integridad física (nunca asumir FS ni alineamiento)
    PARA cada archivo s EN [base_S0] + observadores:
        SI no coincide_sr_o_canales(s, mezcla_X):
            marcar_advertencia(s, "DISCREPANCIA_FORMATO")
            SI requiere_fusion: bloquear_s_para_fusion(s)

        retardo = estimar_retardo_cruzado(s, base_S0)
        SI abs(retardo) > umbrales.max_retardo_permitido:
            marcar_advertencia(s, "DESALINEADO")
            bloquear_s_para_fusion(s)

    elegibles = filtrar_candidatos_alineados_y_polaridad_ok(base_S0, observadores)

    // Paso 2: Diagnósticos ligeros por bloques (float32, sin Librosa)
    SI len(elegibles) < 2:
        RETORNAR base_S0, ESTADO="SOLO_BASE_SIN_FUSION"

    coherencia_gamma = calcular_coherencia_compleja_media(elegibles, banda_critica(rama))
    desacuerdo_D     = calcular_dispersion_relativa(elegibles)
    perfil_ms        = calcular_relacion_mid_side(base_S0, mezcla_X)
    regiones_alerta  = registrar_secciones_con_baja_coherencia(elegibles)  // SOLO observador en Nivel 1

    // Paso 3: Regla conservadora de seguridad (evitar cancelación de fase)
    SI coherencia_gamma < umbrales.gamma_min(rama):
        RETORNAR base_S0, ESTADO="FALLBACK_BAJA_COHERENCIA", ALERTAS=regiones_alerta

    SI desacuerdo_D > umbrales.desacuerdo_max(rama):
        // Alto desacuerdo: NO promediar a ciegas (riesgo de voz fantasma / artefacto medio)
        RETORNAR base_S0, ESTADO="FALLBACK_ALTO_DESACUERDO", ALERTAS=regiones_alerta

    // Paso 4: Política asimétrica por rama (SDV vs. SDI)
    SI rama == "SDV":
        // Prioridad: timbre, respiraciones, colas, espacialidad
        // Nunca aplicar min_fft ni supresión agresiva
        SI len(elegibles) >= 3 Y diversidad_arquitectonica(elegibles) Y no_degrada_side:
            candidato = mediana_geometrica_o_huber(elegibles)
        SINO:
            candidato = avg_wave_alineado(elegibles)

    SINO SI rama == "SDI":
        // Prioridad: baja contaminación vocal, ataques, transitorios, espacio
        // Vigilar preservación de envolvente transitoria
        SI len(elegibles) >= 3 Y diversidad_arquitectonica(elegibles):
            candidato = mediana_geometrica_o_huber(elegibles)
        SINO:
            candidato = avg_wave_alineado(elegibles)

    RETORNAR candidato, ESTADO="CANDIDATO_LISTO_PARA_ESCUCHA", ALERTAS=regiones_alerta
```

> **Advertencia sobre sesgo compartido:** `diversidad_arquitectonica(elegibles)` es una verificación documental manual (evitar contar dos *checkpoints* de la misma arquitectura como dos opiniones independientes).

---

## 5. Hoja de ruta evolutiva por etapas (condicionada a validación futura)

| Etapa | Nivel de adaptación | Alcance permitido | Condición de entrada | Estado actual |
| :--- | :--- | :--- | :--- | :--- |
| **Etapa A — Prototipo mínimo** | **Nivel 1** (global por canción) | Verificador de integridad + diagnósticos en modo observador + comparación ciega (`base` vs. `avg_wave` vs. `Huber/mediana` con $M \ge 3$ diversos) en escucha controlada tipo MUSHRA (`ITU-R BS.1534`). | Autorización expresa de Dirección Técnica (Cris) y Owner (Will). | **No iniciada / No autorizada.** |
| **Etapa B — Adaptación macro** | **Nivel 2** (por sección musical) | Solo si Etapa A demuestra canciones con secciones opuestas irresolubles por una decisión global. Requiere detector ligero de cambios de arreglo + *crossfades* lineales (si $\rho \approx 1$) o de potencia constante (si $\rho \approx 0$). | Evidencia auditiva documentada de que Nivel 1 falla en canciones mixtas concretas. | **Diferida.** |
| **Etapa C — Calibración / Aprendizaje** | **Nivel 2** calibrado o **soft gating** / **Temperature Scaling** | Ajuste de umbrales ($\gamma_{\min}$, $D_{\max}$, $\delta$ de Huber) o reglas lineales sobre un corpus etiquetado de evaluaciones auditivas reales. | Dataset perceptual propio suficiente para evitar sobreajuste (`Torcoli et al., 2021`). | **Diferida.** |
| **Excluida en el horizonte actual** | **Nivel 3** (*frame*/corto) y **MoE *end-to-end*** | Requeriría multipistas masivos, GPU de entrenamiento y acceso interno a pesos (no disponible en cajas negras MVSEP). | Cambio mayor de infraestructura y objetivos del proyecto. | **Descartada por ahora.** |

---

## 6. Protocolo de evaluación futura sugerido (referencia conceptual)

Para no depender de métricas engañosas como SDR aislado (`Cano et al., 2016`; `Torcoli et al., 2021` `[RP]`):

1. **Escucha ciega comparativa** inspirada en **ITU-R BS.1534 (MUSHRA)** `[RP]`, presentando simultáneamente la base y las candidatas con etiquetas aleatorizadas y escucha repetible.
2. **Evaluación separada de SDV y SDI:** nunca promediar una única nota conjunta; una mejora de $+10$ puntos en SDI no compensa una pérdida perceptible de naturalidad o cola de reverberación en SDV.
3. **Listas de verificación perceptual específicas:**
   - *SDV:* respiraciones, consonantes iniciales, timbre en registros agudos, decaimiento natural de colas, sensación de espacio estéreo, ausencia de eco hueco o sonido metálico.
   - *SDI:* ausencia de voz inteligible, ausencia de «fantasmas» de reverberación vocal sobre partes tranquilas, firmeza del ataque en bombo/caja/guitarras, claridad en platillos, estabilidad de imagen estéreo.
4. **Control del residual $R$:** revisarlo solo para descartar desastres (fugas masivas perdidas por ambas ramas o duplicación de energía).

---

> **Aviso de cierre:** Este documento es una propuesta arquitectónica conceptual derivada de investigación documental. **No constituye autorización de código, no fija umbrales numéricos definitivos ni aprueba el motor SDV-SDI.**
