# Investigación Técnica Independiente — Consensos y Fusión Adaptativa para SDV-SDI (V1)

- **Proyecto:** `Project-Alice-SDV-SDI`
- **Destinataria / Dirección técnica:** Cris
- **Propietario:** Will
- **Autoría:** Gemini AI / Antigravity (línea de investigación independiente)
- **Estado:** Investigación documental finalizada para revisión. **NO aprobada. Sin implementación, sin scripts funcionales, sin descargas de modelos y sin pruebas de audio.**
- **Fecha de elaboración:** 2026-12-19 (referencia local de entorno; no se atribuye aprobación ni fecha de cierre).

---

## 0. Convenciones de evidencia y alcance

Para mantener rigor epistémico y trazabilidad, cada afirmación técnica se etiqueta según su base:

- **`[DOC]`**: Dato verificado directamente en documentación primaria, repositorio oficial o artículo científico consultado.
- **`[RP]`**: Referencia o resultado publicado reportado por terceros en literatura revisada por pares o preprints (`arXiv`), no re-ejecutado en este proyecto.
- **`[DT]`**: Deducción técnica derivada de principios matemáticos, DSP o teoría estadística estándar.
- **`[HIP]`**: Hipótesis de trabajo propuesta para futura validación empírica.
- **`[NC]`**: No comprobado / sin evidencia suficiente disponible en esta investigación.

### Regla estricta de independencia y límites

1. Esta investigación **no reutiliza, importa ni toma como plantilla** los «seis consensos» de `SDV-SDI_SGM` ni su nomenclatura, fórmulas, estructura o decisiones. El número de familias analizadas (14) responde únicamente a la taxonomía matemática y algorítmica relevante en separación de fuentes musicales (*Music Source Separation*, MSS) y combinación de predictores.
2. **No se autoriza la construcción del motor**, no se aprueba `P1`, no se declaran ganadores acústicos y no se procesa audio real ni sintético.
3. **Exclusión absoluta de Librosa:** no se propone, recomienda ni presupone `librosa` como dependencia en ninguna etapa de análisis o prototipo. Cualquier cálculo futuro ligero en entorno local (`Android/Termux`) se concibe con álgebra numérica y DSP elemental (`numpy`, `scipy`, `soundfile`) `[DT]`.
4. **Decisiones base preservadas de Project Alice `[DOC]`:**
   - Familia base **SDV**: *MVSEP Reverb Removal*.
   - Familia base **SDI**: *MVSEP Karaoke*.
   - Observadores referenciados en documentación del proyecto: *Mel-Band RoFormer* (vocal) y *HT-Demucs FT* (instrumental; paper real *HT-Demucs*: `arXiv:2211.08553`).
   - El **residual** $R = X - (\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}})$ **no debe minimizarse a costa de la calidad perceptual** de SDV o SDI.
   - Audio objetivo del proyecto: estéreo, 44,1 kHz `[DOC]`. En cuanto a *SubRoformer*, la CLI oficial documenta salida a 48 kHz mientras que en el flujo comprobado directamente por Will se obtuvieron exportaciones a 44,1 kHz; la causa y frecuencia interna siguen marcadas `[NC]` y no constituyen un bloqueo.
   - Las pistas de referencia editoriales mencionadas en el proyecto (*Tristania — Lethean River* y *Epica — The Obsessive Devotion*) se citan **solo como contexto de dificultad acústica** (densidad sinfónica, guitarras saturadas, coros, reverberación larga), **nunca como pistas ya probadas**.

---

## 1. Planteamiento del problema y prioridades perceptuales

Sea $X(t) \in \mathbb{R}^{2 \times T}$ (o su transformada de Fourier de tiempo corto $X(f, \tau) \in \mathbb{C}^{2 \times F \times N}$) la mezcla estéreo original de una canción, y sea un conjunto de $M$ salidas candidatas $\{\hat{S}^{(m)}\}_{m=1}^{M}$ producidas por modelos o *checkpoints* distintos (ejecutados de forma remota, p. ej., vía MVSEP o GPU externa) orientadas a dos objetivos **distintos y asimétricos**:

- **Objetivo SDV (*Singing/Dry-like vs. Direct Vocal* según el criterio perceptual del proyecto):** prioriza **naturalidad vocal, timbre, respiraciones, expresión, reverberación original, colas y espacialidad**. Un error por exceso de supresión (voz seca artificial, recortada o metálica) es más dañino que una pequeña presencia ambiental orgánica.
- **Objetivo SDI (*Direct Instrumental*):** prioriza **mínima contaminación vocal, reducción selectiva de reverberación vocal y preservación de instrumentos, ataques, transitorios y espacialidad**. Un error por sangrado vocal inteligible o por emborronamiento de ataques percusivos/cuerdas penaliza severamente la escucha.

La premisa central de esta investigación es la **heterogeneidad entre canciones**: no existe un operador universal óptimo. En una mezcla con voz principal seca y centrada, un modelo conservador o un promedio lineal puede resultar transparente; en una mezcla sinfónica con reverberación extensa, coros y guitarras saturadas, ese mismo promedio puede introducir cancelación de fase, filtrado de peine (*comb filtering*) o pérdida de aire y transitorios `[DT]`.

Por lo tanto, el problema no se formula como «hallar la única fórmula maestra», sino como **diseñar un espacio de estrategias explicables y evaluables** que permitan seleccionar o ponderar salidas **por objetivo (SDV vs. SDI)** y **por contexto acústico**, diferenciando claramente lo que funciona *sin entrenamiento* (*training-free*) de lo que exige calibración o datos etiquetados.

---

## 2. Taxonomía independiente de métodos de consenso, selección y fusión (14 familias)

A continuación se examinan 14 familias matemáticas, estadísticas y arquitectónicas. Todas las ecuaciones y pseudocódigos son **conceptuales** (no ejecutables ni código de producción).

### Familia 1 — Ensamble lineal ponderado en dominio temporal (`avg_wave`)

- **Base matemática:** Combinación convexa muestra a muestra en el dominio del tiempo:
  $$\hat{S}_{\text{wave}}(c, t) = \sum_{m=1}^{M} w_m \, \hat{S}^{(m)}(c, t), \qquad w_m \ge 0,\; \sum_{m=1}^{M} w_m = 1$$
  con $c \in \{L, R\}$ (canales estéreo).
- **Operación:** Alinea temporalmente (submuestra si aplica) y normaliza las salidas candidatas a la misma frecuencia de muestreo y escala de ganancia; luego calcula la suma ponderada directa. Implementado como opción por defecto (`avg_wave`) en `ZFTurbo/Music-Source-Separation-Training` `[DOC]`.
- **Requisitos:** Exacta alineación temporal entre modelos, misma frecuencia de muestreo y polaridad consistente. *Training-free* si los pesos $w_m$ se fijan por heurística; requiere calibración si $w_m$ se optimizan sobre un conjunto de validación.
- **Limitaciones:** Si dos modelos tienen diferencias de fase dependientes de frecuencia o latencias residuales de milisegundos, la suma produce **filtrado de peine** y pérdida de agudos `[DT]`. Si se incluye un modelo claramente inferior, degrada el resultado global, hecho señalado explícitamente en la documentación de ZFTurbo `[DOC]`. No protege contra *outliers* severos.
- **Aplicabilidad a SDV-SDI:** En experimentos reportados por ZFTurbo, `avg_wave` igualó o superó en SDR a otras opciones simples del script `[RP]`. Útil como línea base de referencia (*baseline*) **solo entre modelos de calidad comparable y con alineamiento de fase verificado**. Menos seguro en voces muy reverberantes o con diferencias de retardo entre arquitecturas distintas (p. ej. dominio tiempo vs. STFT).

### Familia 2 — Fusión espectral lineal y compleja en STFT (`avg_fft`)

- **Base matemática:** Sea $Y^{(m)}(c, f, \tau) = \text{STFT}\big(\hat{S}^{(m)}(c, \cdot)\big) \in \mathbb{C}$. Existen dos variantes:
  - *Compleja (cartesiana):*
    $$\hat{Y}_{\text{cpx}}(c, f, \tau) = \sum_{m=1}^{M} w_m \, Y^{(m)}(c, f, \tau)$$
    Matemáticamente equivalente a `avg_wave` si la STFT es lineal, idéntica y con reconstrucción perfecta (salvo manejo de bordes) `[DT]`.
  - *Polar (magnitud ponderada + fase seleccionada o circular):*
    $$|\hat{Y}| = \sum_{m=1}^{M} w_m |Y^{(m)}|, \qquad \hat{\phi} = \phi^{(m^*)} \text{ o } \arg\!\left(\sum_{m=1}^{M} w_m e^{i\phi^{(m)}}\right)$$
- **Operación:** Transforma cada salida a representación tiempo-frecuencia, combina coeficientes o magnitudes/fases por *bin* $(f, \tau)$ y aplica $\text{iSTFT}$. Documentado en variante de *bins* en `ZFTurbo/ensemble.py` (`avg_fft`) `[DOC]`.
- **Requisitos:** Parámetros STFT idénticos (ventana, `n_fft`, `hop_length`), alineamiento previo de las formas de onda. *Training-free* con pesos fijos o dependientes de banda; calibrable si los pesos por banda de frecuencia se ajustan con datos.
- **Limitaciones:** La combinación de magnitudes con fase de un solo modelo o fase promedio introduce incoherencia de fase y artefactos de *musical noise* o transitorios «lavados» (*smearing*) `[DT]`. La variante polar rompe la linealidad de la STFT.
- **Aplicabilidad a SDV-SDI:** Su valor real aparece cuando los pesos $w_m(f)$ se varían **por banda de frecuencia** (*multiband blending*, p. ej., ponderar más un modelo en graves y otro en aire/presencia) `[DT]` `[HIP]`. Aun así, exige precaución en las frecuencias de cruce (*crossovers*) para evitar huecos de fase.

### Familia 3 — Operadores espectrales no lineales y medias generalizadas (`min_fft`, `max_fft`, media $p$)

- **Base matemática:** Para magnitudes $|Y^{(m)}(c, f, \tau)| \ge 0$:
  - *Mínimo / Máximo por bin:* $\min_m |Y^{(m)}|$, $\max_m |Y^{(m)}|$ (documentados como `min_fft` y `max_fft` en `ZFTurbo/ensemble.py` `[DOC]`).
  - *Media generalizada (potencia $p$):*
    $$M_p(f, \tau) = \left(\sum_{m=1}^{M} w_m |Y^{(m)}(f, \tau)|^p\right)^{1/p}$$
    con casos límite: $p \to -\infty$ ($\min$), $p = -1$ (armónica), $p \to 0$ (geométrica), $p = 1$ (aritmética), $p = 2$ (RMS), $p \to +\infty$ ($\max$).
- **Operación:** En cada *bin* tiempo-frecuencia se aplica el operador no lineal sobre las magnitudes (y usualmente se conserva la fase del modelo más cercano, del más conservador o de la mezcla original) y se reconstruye vía `iSTFT`.
- **Requisitos:** *Training-free*. Requiere STFT de alta resolución consistente y alineamiento previo.
- **Limitaciones:**
  - `min_fft` tiende a ser **demasiado conservador/agresivo hacia la supresión**: reduce sangrados, pero amputa colas de reverberación, armónicos suaves y aire vocal, produciendo *musical noise* cuando un solo modelo falla por subestimación `[DOC]` `[DT]`.
  - `max_fft` es el operador **más agresivo hacia la retención** `[DOC]`: preserva reverberación y cuerpo, pero arrastra cualquier sangrado o artefacto presente en *al menos un* modelo.
  - Los operadores no lineales *bin a bin* destruyen la coherencia armónica natural y violan la conservación energética frente a la mezcla `[DT]`.
- **Aplicabilidad a SDV-SDI:** **Riesgoso en general para SDV** (`min_fft` daña respiraciones y colas; `max_fft` filtra instrumentos). En **SDI**, un `min` acotado o media con $p < 1$ solo tiene sentido como hipótesis exploratoria para suprimir fugas vocales puntuales, con alto riesgo de devorar transitorios de platillos y guitarras acústicas `[HIP]`.

### Familia 4 — Filtrado espacial multicanal de Wiener (MWF)

- **Base matemática:** Dado un modelo de mezcla estéreo $X(f, \tau) = \sum_{j=1}^{J} S_j(f, \tau)$ donde cada fuente tiene densidad espectral de potencia (PSD) estimada $v_j(f, \tau)$ y matriz de covarianza espacial (SCM) $R_j(f, \tau) \in \mathbb{C}^{2 \times 2}$, la estimación de error cuadrático medio mínimo (MMSE) es:
  $$\hat{S}_j(f, \tau) = v_j(f, \tau) R_j(f, \tau) \left(\sum_{k=1}^{J} v_k(f, \tau) R_k(f, \tau)\right)^{-1} X(f, \tau)$$
- **Operación:** Utiliza las salidas de redes neuronales (o su mezcla lineal) como *priors* espectrales para estimar PSD y SCM de cada fuente, y luego proyecta la mezcla original $X$ mediante el filtro multicanal. Respaldado por Nugraha, Liutkus y Vincent (2016) `[RP]` y por Uhlich et al. (2017), quienes aplicaron blending lineal seguido de MWF en SiSEC DSD100 `[RP]`.
- **Requisitos:** Requiere estimación fiable de **todas** las fuentes complementarias (no solo una), regularización numérica para invertir $\Sigma_X$ cuando es mal condicionada, y asunción de fuentes aproximadamente incorrelacionadas y estacionarias en la ventana local. Semi-*training-free* si solo estima PSD/SCM desde las salidas de los modelos existentes; entrenable si las PSD provienen de redes dedicadas.
- **Limitaciones:**
  1. **Asunción espacial rígida:** si la voz principal y un instrumento (p. ej. bajo, caja o guitarra central) comparten posición estéreo (*Mid*), la SCM pierde discriminabilidad espacial `[DT]`.
  2. **Reverberación difusa:** la reverberación vocal no es una fuente puntual; el MWF suele distorsionar colas difusas o reasignarlas erróneamente al instrumental `[DT]`.
  3. **Restricción aditiva forzada:** $\sum \hat{S}_j = X$ obliga a repartir todo el residual entre SDV y SDI, entrando en tensión directa con la regla de Project Alice de *no sacrificar calidad de SDV/SDI por minimizar el residual* `[DT]`.
- **Aplicabilidad a SDV-SDI:** Históricamente potente para SDR global en benchmarks clásicos de 4 *stems* `[RP]`, pero **conceptualmente riesgoso para preservar la reverberación orgánica en SDV** si se aplica de forma dura. Podría evaluarse solo en una fase avanzada y con versiones regularizadas (*soft MWF*).

### Familia 5 — Estimadores estadísticos robustos frente a valores atípicos (*outliers*)

- **Base matemática:** Buscan el estimador central minimizando pérdidas menos sensibles a desviaciones extremas que la norma $L_2$:
  - *Mediana escalar (`median_wave`, `median_fft`):* $\arg\min_z \sum_m |y_m - z|$. Disponible en `ZFTurbo/ensemble.py` `[DOC]`.
  - *Media recortada (*trimmed mean*):* descarta la fracción $\alpha$ de valores extremos inferior y superior antes de promediar.
  - *M-estimador de Huber (Huber, 1964)* `[RP]`: minimiza $\sum_m \rho_\delta(y_m - z)$, donde:
    $$\rho_\delta(e) = \begin{cases} \frac{1}{2} e^2 & |e| \le \delta \\ \delta (|e| - \frac{1}{2}\delta) & |e| > \delta \end{cases}$$
    Combina eficiencia cuadrática de la media en errores pequeños con robustez lineal de la mediana en valores atípicos.
  - *Mediana geométrica / espacial (Weiszfeld, 1937)* `[RP]` en el plano complejo $\mathbb{C}$:
    $$z^* = \arg\min_{z \in \mathbb{C}} \sum_{m=1}^{M} w_m \|Y^{(m)} - z\|_2$$
    Calculada iterativamente mediante pesos inversamente proporcionales a $\|Y^{(m)} - z^{(k)}\|_2 + \varepsilon$. A diferencia de la mediana por componente real/imaginaria, es invariante ante rotaciones de fase `[DT]`.
- **Operación:** Se aplica por muestra, por *bin* STFT o por parche tiempo-frecuencia sobre un mínimo de **$M \ge 3$** modelos.
- **Requisitos:** *Training-free* (salvo elección del umbral $\delta$ en Huber o $\alpha$ en *trimmed mean*). Requiere **al menos 3 modelos** (con $M=2$ la mediana colapsa al promedio; ZFTurbo también señala explícitamente que `median_fft` solo es útil con $\ge 3$ entradas `[DOC]`). Mayor coste computacional que la media en el caso de Weiszfeld iterativo.
- **Limitaciones:**
  - Si **2 de 3 modelos comparten el mismo error correlacionado**, la mediana *ratifica el error mayoritario* y descarta al único modelo correcto `[DT]`.
  - En *bins* donde las fuentes oscilan rápidamente, la conmutación discreta de la mediana introduce discontinuidad de derivada y aspereza sutil (*grit*).
- **Aplicabilidad a SDV-SDI:** **Superior al promedio simple** cuando existen $M \ge 3$ modelos realmente diversos (arquitecturas distintas) y se sospechan artefactos esporádicos aislados de un solo modelo (*glitches*, fugas puntuales). El estimador de Huber ofrece un compromiso matemáticamente atractivo porque no introduce saltos bruscos si los modelos concuerdan `[DT]` `[HIP]`.

### Familia 6 — Selección dinámica de modelos (DCS) y selección dinámica de ensambles (DES)

- **Base matemática:** Basada en la taxonomía de Britto, Sabourin y Oliveira (2014) `[RP]`: dado un descriptor de contexto $\mathbf{z}(x)$ del audio o segmento, se estima la competencia local $\hat{C}_m(\mathbf{z})$ de cada modelo $m$ (o subconjunto $E \subseteq \{1,\dots,M\}$) respecto a una vecindad de ejemplos de validación conocidos o reglas de aptitud.
  - **DCS (*Dynamic Classifier/Model Selection*):** selecciona un único ganador: $m^*(\mathbf{z}) = \arg\max_m \hat{C}_m(\mathbf{z})$.
  - **DES (*Dynamic Ensemble Selection*):** selecciona solo el subconjunto competente $E(\mathbf{z}) = \{m : \hat{C}_m(\mathbf{z}) \ge \theta\}$ y luego lo fusiona.
- **Operación:** Primero caracteriza el entorno de entrada (sin necesitar la referencia limpia *ground truth* en inferencia), determina qué familia o modelo demostró mejor desempeño en contextos similares (o cumple criterios estructurales), y delega la salida solo al elegido o al subconjunto competente.
- **Requisitos:** **Requiere datos de calibración/validación etiquetados** (o una tabla de competencia construida mediante evaluación auditiva/métrica controlada en canciones representativas) para estimar $\hat{C}_m(\mathbf{z})$ `[DT]`.
- **Limitaciones:** Si el espacio de características $\mathbf{z}$ no discrimina los modos de fallo reales de MSS, DCS elige mal de forma sistemática. En canciones «fuera de distribución» (*out-of-distribution*, p. ej. una mezcla extrema de *symphonic metal* no representada en calibración), la vecindad de referencia engaña al selector `[DT]`.
- **Aplicabilidad a SDV-SDI:** **Altamente alineada con el propósito del proyecto** a nivel global de canción (Nivel 1) o sección (Nivel 2), porque evita mezclar modelos incompatibles (evitando cancelaciones de fase) al permitir *elegir* el mejor especialista para cada canción en lugar de promediar siempre `[HIP]`.

### Familia 7 — Ponderación adaptativa condicionada por características de la señal (*soft gating* interpretable)

- **Base matemática:** Los pesos de fusión son una función continua y parametrizable del vector de descriptores ligeros $\mathbf{z}$ de la mezcla (o de sus salidas base):
  $$w_m(\mathbf{z}) = \frac{\exp\!\big(g_m(\mathbf{z}) / T\big)}{\sum_{k=1}^{M} \exp\!\big(g_k(\mathbf{z}) / T\big)}$$
  donde $g_m(\mathbf{z})$ es una función interpretable (reglas suaves, combinación lineal $\mathbf{a}_m^\top \mathbf{z} + b_m$ o lógica difusa) y $T > 0$ controla la nitidez de la selección ($T \to 0$ converge a selección dura; $T \to \infty$ converge a promedio uniforme).
- **Operación:** Extrae un vector compacto de indicadores físicos ligeros (sin Librosa: energía Mid/Side, relación armónico-percusiva simplificada, factor de cresta, cola de decaimiento energético estimado, entropía espectral), calcula afinidades $g_m(\mathbf{z})$ y asigna pesos suaves.
- **Requisitos:** Versión *heurística*: *training-free* (requiere ajuste manual transparente y pruebas perceptuales futuras). Versión *aprendida*: requiere conjunto etiquetado para ajustar $(\mathbf{a}_m, b_m)$ sin sobreajustar.
- **Limitaciones:** Riesgo de **sobreajuste de reglas heurísticas** si se diseñan demasiados parámetros a partir de pocas canciones de referencia. Si los pesos oscilan rápido, induce modulación tonal.
- **Aplicabilidad a SDV-SDI:** Es el puente más limpio e interpretable entre los métodos estáticos (*training-free*) y los sistemas aprendidos tipo MoE. Permite incorporar explícitamente conocimiento perceptual del proyecto (p. ej., favorecer preservación de colas cuando se detecta ambiente largo) con baja complejidad computacional `[HIP]`.

### Familia 8 — *Mixture of Experts* (MoE) y *gating* disperso (*top-k*)

- **Base matemática:** Introducida por Jacobs, Jordan, Nowlan y Hinton (1991) `[RP]` y escalada con *top-k sparse gating* por Shazeer et al. (2017) `[RP]`:
  $$\hat{S} = \sum_{m \in \text{TopK}(G(\mathbf{z}), k)} G(\mathbf{z})_m \, E_m(X)$$
  donde una red de compuerta (*gating network*) $G(\mathbf{z})$ aprende simultáneamente qué expertos $E_m$ activar y con qué peso, usualmente junto con pérdidas auxiliares de balanceo de carga. En audio reciente, `TF-MoE` (`arXiv:2606.07920`) `[RP]` aplica enrutamiento disperso tiempo-frecuencia sobre bloques Conformer para separación eficiente de voz (*speech*).
- **Operación:** Requiere entrenamiento extremo a extremo (*end-to-end*) o al menos entrenamiento de una red de compuerta sobre representaciones latentes/espectrales junto con *loss* perceptual o SDR sobre pares mezcla/fuente limpia.
- **Requisitos:** **Alto requerimiento de datos** (cientos o miles de pistas multipista alineadas, representativas del género objetivo) y GPU dedicada para entrenamiento. **No es *training-free*.**
- **Limitaciones:**
  1. `TF-MoE` está validado en *speech separation*, no en música densa ni metal sinfónico `[NC]`.
  2. La red de compuerta puede sufrir **colapso de expertos** (activar siempre el mismo experto).
  3. En un flujo donde los modelos base se ejecutan remotamente en caja negra (MVSEP), no existe acceso a las activaciones internas ni gradientes para entrenar un MoE *end-to-end* `[DT]`.
- **Aplicabilidad a SDV-SDI:** **Inadecuada y prematura para el prototipo inicial** del proyecto. Útil únicamente como referencia conceptual o eventual meta a muy largo plazo si se dispusiera de corpus multipista propio y entrenamiento en GPU.

### Familia 9 — Ensambles profundos, descomposición de ambigüedad e incertidumbre heteroscedástica

- **Base matemática:**
  - *Descomposición de ambigüedad de Krogh y Vedelsby (1995)* `[RP]`: para un ensamble convexo $\bar{S} = \sum_m w_m \hat{S}^{(m)}$ respecto a la fuente verdadera $S$:
    $$\underbrace{(\bar{S} - S)^2}_{\text{Error del ensamble}} = \underbrace{\sum_{m} w_m (\hat{S}^{(m)} - S)^2}_{\text{Error medio ponderado}} - \underbrace{\sum_{m} w_m (\hat{S}^{(m)} - \bar{S})^2}_{\text{Ambigüedad (desacuerdo)}}$$
    Demuestra formalmente que la ganancia del ensamble es exactamente igual a la diversidad real (varianza ponderada) de las predicciones. Si todos los modelos cometen el mismo error, la ambigüedad es cero y el ensamble **no aporta ninguna mejora**.
  - *Deep Ensembles (Lakshminarayanan, Pritzel y Blundell, 2017, `arXiv:1612.01474`)* `[RP]`: estima incertidumbre combinando varianza intra-modelo (aleatoria, mediante predicción heteroscedástica de $\mu, \sigma^2$ con NLL) y varianza entre modelos (epistémica).
- **Operación:** Mide la dispersión inter-modelo $D(f, \tau) = \sum_m w_m |Y^{(m)} - \bar{Y}|^2$ para cuantificar **dónde y cuándo** el sistema carece de certeza. No produce por sí sola la salida final, sino un **mapa de incertidumbre** utilizable por el selector o por auditoría humana.
- **Requisitos:** La varianza inter-modelo simple es *training-free* (basta $\ge 2$–$3$ modelos diversos). La incertidumbre aleatoria heteroscedástica requiere modelos entrenados específicamente con cabezal de varianza (no disponibles en MVSEP estándar) `[DT]`.
- **Limitaciones:** El desacuerdo captura **varianza, no sesgo compartido**. Si tres modelos basados en RoFormer o entrenados con el mismo corpus coinciden en recortar una cola de reverberación, la varianza será baja (falsa confianza) mientras el error real es alto `[DT]`.
- **Aplicabilidad a SDV-SDI:** **Excelente como herramienta de diagnóstico** (alertar cuándo conviene revisión humana o recurrir a un *fallback* conservador en lugar de fusionar a ciegas), aunque insuficiente por sí sola como criterio de calidad absoluta.

### Familia 10 — Calibración *post-hoc* de confianza (*Temperature Scaling*, isotónica, ordinal)

- **Base matemática:** Basada en Guo, Pleiss, Sun y Weinberger (2017, `arXiv:1706.04599`) `[RP]`: las redes neuronales modernas son sistemáticamente **sobreconfiadas** (alta capacidad, regularización y *batch normalization* distorsionan sus probabilidades).
  - *Temperature Scaling:* reescala *logits* mediante un único escalar $T > 0$ ajustado en validación para minimizar el *Expected Calibration Error* (ECE) o la NLL sin alterar el *ranking*: $\hat{q} = \sigma(z / T)$.
  - *Regresión isotónica / binning:* mapeo no paramétrico monótono entre puntuación cruda y probabilidad empírica de éxito.
  - *Calibración ordinal (*rank*):* alinea puntuaciones de modelos heterogéneos a una escala común mediante percentiles o *z-scores*.
- **Operación:** Antes de comparar o ponderar salidas de confianza de dos fuentes distintas (p. ej. un predictor de calidad vocal vs. una energía de desacuerdo), se transforman sus puntajes a una escala probabilística comparable.
- **Requisitos:** **Requiere conjunto de validación calibrado** con referencias humanas o métricas fiables (p. ej. juicios de escucha controlados o MUSHRA). Sin datos de referencia, *Temperature Scaling* no tiene objetivo que optimizar.
- **Limitaciones:** Los modelos de separación disponibles como exportación de audio (WAV) **no exponen *logits* internos ni probabilidades nativas** `[DT]`. Por tanto, solo se puede calibrar confianza derivada externamente (puntuaciones *proxy* o estimadores de desacuerdo). Además, Torcoli et al. (2021) `[RP]` muestran que las métricas objetivas de audio suelen generalizar mal fuera de su dominio.
- **Aplicabilidad a SDV-SDI:** No aplicable a la salida WAV cruda de la Etapa 1, pero **conceptual e imprescindible en una etapa futura** si se mezclan puntajes de confianza de múltiples indicadores o modelos clasificadores auxiliares, evitando que una señal ruidosa domine los pesos por escala arbitraria.

### Familia 11 — Fusión de señales vs. fusión de decisiones/máscaras vs. selección de *stems*

- **Base matemática y niveles de abstracción:**
  1. *Fusión de señales (*signal-level*):* combina directamente formas de onda $\hat{S}^{(m)}(t)$ o espectrogramas complejos $Y^{(m)}(f, \tau)$.
  2. *Fusión de máscaras/decisiones (*mask/decision-level*):* dadas salidas convertidas a máscaras relativas $M^{(m)}(f, \tau) = \frac{|Y^{(m)}|}{|X| + \varepsilon}$ (acotadas en $[0, 1]$), fusiona las decisiones $\hat{M}(f, \tau) = \mathcal{F}(\{M^{(m)}\})$ y aplica $\hat{Y} = \hat{M} \odot X$.
  3. *Selección discreta a nivel de stem/objetivo:* elige la salida completa de un modelo para cada objetivo sin mezclar señales.
- **Operación:** Compara en qué punto de la tubería se produce la combinación.
- **Requisitos:** *Training-free*. La fusión de máscaras sobre $X$ requiere que el modelo no sea puramente generativo ni altere el alineamiento de fase respecto a la mezcla (p. ej., **no** es trivial para modelos latentes sin máscaras como *DeFormer*, `arXiv:2612.27220` `[RP]`).
- **Limitaciones:**
  - *Señal:* sensible a diferencias de fase y ganancia entre modelos.
  - *Máscara sobre $X$:* hereda la **fase de la mezcla original** (donde voz e instrumentos están superpuestos), lo que empeora la separación en solapamientos densos y limita la mejora real cuando los modelos base ya estiman fase compleja `[DT]`.
  - *Selección de stem:* pierde la ganancia de reducción de varianza del ensamble, pero garantiza **coherencia interna de fase y timbre del modelo ganador**.
- **Aplicabilidad a SDV-SDI:** Fundamental para no mezclar paradigmas incompatibles. La fusión de máscaras reales sobre $X$ puede ser inferior a la señal directa de modelos modernos basados en RoFormer o arquitecturas híbridas; la **selección discreta o fusión de señales alineadas** suele ser más respetuosa con la fase estimada `[DT]` `[HIP]`.

### Familia 12 — Selección y conmutación por regiones temporales (*overlap-add* y *crossfades*)

- **Base matemática:** Divide la pista en segmentos temporales $I_k = [t_k, t_k + L_k]$ con solapamiento $\Delta$, asigna una estrategia o peso $w_m^{(k)}$ por región, y recompone con ventanas complementarias (*power-complementary* o *amplitude-complementary* según correlación):
  - Si las dos señales están correlacionadas ($\rho \approx 1$, coherentes en fase): *crossfade* lineal $a(u) + b(u) = 1$ (evita pico de $+3\text{ dB}$).
  - Si las dos señales están poco correlacionadas ($\rho \approx 0$, p. ej. texturas reverberantes distintas): *crossfade* de potencia constante $a(u)^2 + b(u)^2 = 1$ (evita caída de $-3\text{ dB}$).
- **Operación:** Identifica regiones homogéneas (secciones musicales o bloques temporales largos) y transiciona suavemente entre estrategias usando rampas largas en zonas de baja energía vocal o cambio de sección.
- **Requisitos:** *Training-free* si las fronteras se definen externamente o por cambio energético/silencio vocal; calibrable si se apoya en segmentación automática.
- **Limitaciones:** Cambios rápidos o frecuentes (ventanas cortas) producen **bombeo tímbrico (*timbral pumping*)**, saltos audibles en la cola de reverberación o modulación de fondo `[DT]`. Elegir mal el tipo de *crossfade* genera baches o crestas de sonoridad en la transición.
- **Aplicabilidad a SDV-SDI:** Razonable **únicamente en escala macro (cambios de sección claros)** y con rampas suaves (p. ej. cientos de milisegundos a segundos en transiciones), nunca conmutando nerviosamente frame a frame `[HIP]`.

### Familia 13 — Enrutamiento asimétrico e independiente para objetivos múltiples (SDV vs. SDI)

- **Base matemática:** En lugar de optimizar una única función $\mathcal{F}(X) \mapsto (\hat{S}_{\text{SDV}}, \hat{S}_{\text{SDI}})$ atada a la restricción $\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}} = X$, define **dos operadores independientes o débilmente acoplados**:
  $$\hat{S}_{\text{SDV}} = \mathcal{F}_{\text{SDV}}\big(\{\hat{S}^{(m)}_{\text{SDV}}\}, \mathbf{z}_{\text{SDV}}\big), \qquad \hat{S}_{\text{SDI}} = \mathcal{F}_{\text{SDI}}\big(\{\hat{S}^{(k)}_{\text{SDI}}\}, \mathbf{z}_{\text{SDI}}\big)$$
  Conceptualmente análogo a la idea de `TUSS` (*Task-Aware Unified Source Separation*, `arXiv:2410.23987`) `[RP]` y su extensión *Downstream-Task-Aware* (`arXiv:2609.11092`) `[RP]`, que reconocen que **tareas distintas e incluso contradictorias** requieren comportamiento distinto en inferencia (aquí no se propone entrenar un modelo único tipo TUSS, sino adoptar el principio arquitectónico de desacoplar el criterio por destino).
- **Operación:** La selección, pesos, tolerancia a desacuerdo y *fallback* se parametrizan por separado para SDV y SDI. Un diagnóstico compartido ligero puede informar a ambos, pero el criterio de decisión diverge (ver §4).
- **Requisitos:** *Training-free* como estructura arquitectónica; permite usar métodos simples en una rama y distintos en la otra.
- **Limitaciones:** Renunciar a la suma exacta significa que el residual $R = X - (\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}})$ puede dejar de ser cero y requerir **monitoreo diagnóstico** (para detectar si ambos perdieron la misma energía o si ambos la retuvieron duplicada), sin forzar su minimización.
- **Aplicabilidad a SDV-SDI:** **Pilar central recomendado** para Project Alice, perfectamente coherente con la decisión base de usar familias diferentes (*MVSEP Reverb Removal* para SDV y *MVSEP Karaoke* para SDI) y con la regla editorial sobre el residual `[DOC]` `[DT]`.

### Familia 14 — Fusión sensible a coherencia de fase inter-modelo y descomposición Mid/Side *(extensión adicional)*

- **Base matemática:** Para señales estéreo $(L, R)$, define:
  $$M = \frac{L + R}{\sqrt{2}}, \qquad S = \frac{L - R}{\sqrt{2}}$$
  y calcula la coherencia compleja local entre dos candidatos $a, b$ en un parche tiempo-frecuencia $\Omega$:
  $$\gamma_{ab}(\Omega) = \frac{\left|\sum_{(f,\tau)\in\Omega} Y^{(a)} \big(Y^{(b)}\big)^*\right|}{\sqrt{\sum_\Omega |Y^{(a)}|^2 \cdot \sum_\Omega |Y^{(b)}|^2} + \varepsilon} \in [0, 1]$$
  Si $\gamma_{ab} \approx 1$, el promedio lineal/complejo es seguro frente a cancelación destructiva; si $\gamma_{ab}$ es bajo, el promedio destruye energía (cancelación de fase), por lo que el operador degrada automáticamente hacia **selección del candidato de referencia** o hacia ponderación muy sesgada. Además, en el plano *Mid/Side* el comportamiento difiere: el *Mid* concentra voz principal, bajo y bombo; el *Side* concentra reverberación estéreo, coros panoramizados y amplitud instrumental `[DT]`.
- **Operación:** Evalúa coherencia antes de autorizar cualquier fusión de señales. Opcionalmente aplica distintas políticas conservadoras en *Mid* vs. *Side* (ej. no suprimir agresivamente *Side* en SDV para proteger espacialidad).
- **Requisitos:** *Training-free* (pura álgebra FFT/compleja ligera). Sensible a la elección del tamaño de parche $\Omega$ y a retardos globales previos (exige alineamiento previo).
- **Limitaciones:** **No distingue cuál de dos modelos incoherentes tiene razón**; solo indica que *mezclarlos cancelará fase*. Una relación *Mid/Side* alta tampoco implica ausencia de instrumentos centrales (caja, bajo, guitarra rítmica mono) `[DT]`.
- **Aplicabilidad a SDV-SDI:** **Salvaguarda técnica de alto valor** `[HIP]` `[DT]` como compuerta previa (*gate* de seguridad) a cualquier promedio de señales, especialmente en mezclas ricas en estéreo artificial, coros dobles y reverberaciones largas.

---

### Tabla resumen: *Training-free* vs. Calibrado / Entrenado

No debe asumirse que los métodos más complejos producen mejor calidad perceptual `[DT]`.

| Categoría | Familias incluidas | Ventaja principal | Riesgo principal |
| :--- | :--- | :--- | :--- |
| **Puramente *training-free* (sin ajuste de datos)** | 1 (pesos fijos), 2 (pesos fijos), 3, 4 (PSD desde salidas), 5 (mediana / Weiszfeld), 9 (solo varianza), 11, 12, 13, 14 | Aplicables de inmediato con pocas canciones, auditables, cero riesgo de sobreajuste en entrenamiento. | No aprenden sesgos de modelos ni saben cuál arquitectura es mejor en un género nuevo. |
| **Ligeramente parametrizables / calibrables** | 1–2 (pesos por banda), 5 (Huber $\delta$, *trimmed* $\alpha$), 6 (DCS/DES con tabla validada), 7 (*soft gating* lineal), 10 (*Temperature Scaling* / isotónica) | Adaptables por tipo de canción con conjuntos pequeños/medianos de validación controlada. | Riesgo de sobreajuste si hay pocos ejemplos auditivos o métricas objetivo engañosas (Torcoli et al., 2021) `[RP]`. |
| **Altamente entrenados (*end-to-end*)** | 8 (MoE / *top-k gating*), 9 (incertidumbre aleatoria heteroscedástica dentro de la red) | Máxima capacidad expresiva y granularidad TF en teoría (`TF-MoE` en *speech*). | Requieren cientos/miles de multipistas, GPU, acceso a pesos internos; inviables sobre cajas negras remotas (MVSEP) y alto riesgo de sobreajuste de dominio. |

---

## 3. Caracterización de canciones y niveles de adaptación

### 3.1 Evaluación de indicadores acústicos: utilidad vs. trampas

Todos los indicadores siguientes pueden estimarse sin `librosa`, usando operaciones matriciales y espectrales básicas (`numpy`, `scipy`, `soundfile`) sobre WAV estéreo 44,1 kHz `[DT]`. **Ninguno constituye una métrica de calidad por sí solo.**

| Indicador | Utilidad real para seleccionar estrategia | Trampa o falso positivo frecuente |
| :--- | :--- | :--- |
| **1. Densidad instrumental** | Distingue pasajes íntimos (voz + piano) de muros sonoros (guitarras saturadas + orquesta + batería), donde el solapamiento espectral dispara el desacuerdo. | Una mezcla muy comprimida (*loudness war*) parece «densa» en energía RMS aunque tenga pocos instrumentos simultáneos. |
| **2. Distribución espectral** | Indica presencia de energía en graves críticos (bajo/bombo), banda vocal media (300 Hz–4 kHz) y aire/brillo (8–16 kHz) para vigilar posibles pérdidas tonales. | Guitarras distorsionadas y platillos inundan la misma zona de presencia y aire que sibilancias y respiración vocal; un espectro brillante no implica voz clara. |
| **3. Complejidad vocal** | Diferencia voz solista estable de melodías con vibrato extremo, melismas, guturales, cambios de registro o rápidos saltos dinámicos que suelen confundir separadores. | Es difícil de estimar *solo* desde la mezcla $X$ sin sesgo del propio modelo separador (dependencia circular). |
| **4. Reverberación / ambiente** | Clave para decidir si un modelo agresivo de *dereverb* destruiría el carácter espacial de SDV o si conviene proteger colas. | Colas de *pads* de sintetizador, guitarras con *delay*/reverb o cuerdas sostenidas se confunden fácilmente con reverberación vocal en estimaciones ciegas. |
| **5. Dobles voces, coros y armonías** | Alerta cuando el concepto mismo de «voz principal» frente a «coro/fondo» es ambiguo; eleva el riesgo de artefactos en el límite entre SDV y SDI. | Una voz doblada en estéreo tiene firma similar a un coro pequeño; en análisis ciego puede confundirse con un instrumento armónico panoramizado. |
| **6. Distribución estéreo (*Mid/Side*)** | Permite medir cuánto del material vive centrado (*Mid*) frente a lateral (*Side*) y vigilar preservación de anchura estéreo tras la separación. | Mezclas antiguas o *indie* pueden tener voz paneada; las baterías, bajos y guitarras rítmicas frecuentemente ocupan el *Mid* junto con la voz. |
| **7. Dinámica y cambios de sección** | Ayuda a detectar transiciones marcadas (intro suave $\to$ estribillo sinfónico) para decidir si una única estrategia global es insuficiente. | Un golpe aislado de batería o un *crescendo* no implican cambio real de régimen tímbrico ni justifican conmutar modelos. |
| **8. Instrumentos espectralmente confundibles** | Identifica presencia de timbres con formantes cercanos a la voz (violonchelo, oboe, violín solista, guitarras *lead* con *wah*/saturación, coros sintetizados) que elevan el riesgo de extracción errónea. | En mezcla densa sin etiquetas previas, distinguir un *lead* de guitarra o cuerda de una voz humana aguda exige un clasificador entrenado (que también puede fallar). |
| **9. Acuerdo / desacuerdo inter-modelo** | Señal *training-free* directa de dónde divergen las arquitecturas; excelente detector de regiones problemáticas o de posible fallo aislado. | **Trampa crítica:** bajo desacuerdo puede reflejar *sesgo compartido* (todos se equivocan igual), no acierto. Alto desacuerdo tampoco revela *cuál* modelo acierta. |
| **10. Estabilidad entre regiones** | Indica si un modelo se comporta de forma consistente a lo largo de la canción o si exhibe colapsos bruscos/erráticos en secciones puntuales. | Una canción con cambios de arreglo reales también produce variación legítima entre regiones; confundir cambio musical con inestabilidad penaliza modelos buenos. |

### 3.2 Comparación de los 3 niveles de adaptación

| Dimensión | Nivel 1 — Global por canción | Nivel 2 — Por sección musical (verso, estribillo, puente, solo) | Nivel 3 — Local / ventanas cortas (segundos o *frames* STFT) |
| :--- | :--- | :--- | :--- |
| **Unidad de decisión** | Toda la pista ($T$ completo). | Macro-segmentos ($\sim 10$–$60\text{ s}$) delimitados por cambios de arreglo. | Ventanas cortas ($< 2\text{ s}$) o *bins* $(f, \tau)$. |
| **Riesgo de artefactos de transición** | **Nulo** (sin conmutaciones internas). | Bajo–medio si se aplican *crossfades* largos en fronteras adecuadas. | **Alto** (bombeo tímbrico, cortes de reverberación, *musical noise*, pérdida de cohesión de fase). |
| **Coherencia perceptual global** | **Alta**: la voz y el escenario estéreo mantienen un mismo «espacio acústico» de principio a fin. | Media–alta: aceptable si cada sección suena coherente internamente y no salta el timbre de la sala. | Baja si se selecciona un modelo distinto por ventana; puede fragmentar la naturalidad de una sola frase cantada. |
| **Sensibilidad a errores de indicadores** | Baja (se promedia evidencia sobre toda la pista). | Media (sensible a segmentación errónea o cambios dinámicos cortos). | **Muy alta** (ruido estadístico y decisiones erráticas por ventana). |
| **Complejidad e interpretabilidad** | **Baja y totalmente auditable.** | Media (requiere detector de fronteras + gestión de *crossfade*). | Alta (requiere calibración fina o red neuronal tipo MoE). |
| **Requisito de datos / calibración** | Bajo (incluso usable con reglas *training-free* simples). | Medio (necesita pruebas auditivas en transiciones). | Alto (difícil validar perceptualidad sin escucha masiva o entrenamiento). |

**Recomendación para un primer prototipo:** **Nivel 1 (global por canción)**, acompañado de **diagnósticos locales solo en modo observador** (sin conmutar la señal) para registrar *en qué secciones* divergen los modelos `[DT]` `[HIP]`. El **Nivel 2** debe reservarse para una segunda etapa *únicamente* si las pruebas auditivas futuras confirman que canciones con contrastes extremos (p. ej. intro acústica vs. estribillo sinfónico denso) no quedan bien resueltas por una sola decisión global. El **Nivel 3** se descarta para la etapa inicial por su alto riesgo de artefactos de conmutación y opacidad auditiva.

---

## 4. SDV y SDI como dos objetivos distintos

### 4.1 Selección separada vs. ligeramente coordinada

Existen tres posturas arquitectónicas posibles:

1. **Acoplamiento estricto (residual forzado):** $\hat{S}_{\text{SDI}} = X - \hat{S}_{\text{SDV}}$ (o viceversa). **Inconveniente para este proyecto:** cualquier sobre-extracción de instrumentos en SDV deja un agujero en SDI, y cualquier limpieza de reverberación en SDV contamina directamente SDI. Viola las prioridades del proyecto `[DT]`.
2. **Separación total:** rama SDV y rama SDI operan de forma completamente ciega entre sí. Permite optimizar cada objetivo sin compromisos forzosos. **Riesgo único:** ausencia de control ante fallos catastróficos simultáneos (p. ej. ambos modelos eliminan una frase vocal entera o ambos dejan el mismo sangrado).
3. **Separación operativa con coordinación ligera de diagnóstico (recomendada):** cada rama tiene su **propio conjunto de candidatos, propio selector/fusión y propia regla de *fallback***, pero comparten un módulo diagnóstico que *solo alerta* (no corrige ni fuerza suma cero) cuando el residual $R$ presenta energía vocal inteligible inesperada o anomalías extremas de fase `[HIP]`.

### 4.2 Estrategias asimétricas sobre la misma familia de modelos

Incluso si ambas ramas observan un mismo conjunto de *stems* o comparten un observador auxiliar, la **tolerancia al riesgo difiere de forma opuesta**:

- **En SDV (prioridad: naturalidad, respiraciones, colas, espacialidad):**
  - Preferir **selección discreta o fusión muy conservadora con alta coherencia de fase**.
  - Evitar `min_fft`, supresión espectral dura y *MWF* rígido que amputen colas de reverberación o generen sonido metálico.
  - Penalizar cualquier estrategia que altere el decaimiento natural del ambiente o introduzca desplazamiento tímbrico en consonantes/respiraciones.
  - Ante alto desacuerdo inter-modelo: **no promediar ciegamente**; degradar al candidato base de confianza (**MVSEP Reverb Removal**) o solicitar escucha humana.
- **En SDI (prioridad: baja contaminación vocal, preservación de ataques/transitorios y espacio):**
  - Puede tolerar operadores más selectivos de reducción de fuga vocal *solo* si se vigila que no atenúen transitorios de batería, plectro ni armónicos agudos de cuerdas/platillos.
  - Sensible al **efecto de reverberación fantasma vocal**: si una cola de reverberación vocal persiste en SDI, no debe limpiarse a costa de enmascarar los ataques instrumentales ni secar la sala natural de las guitarras/batería.
  - Ante alto desacuerdo inter-modelo: degradar al candidato base de confianza (**MVSEP Karaoke**) o emplear estimador robusto solo cuando existan $\ge 3$ salidas de calidad comparable y alta coherencia de fase.

### 4.3 Patologías acústicas críticas en la fusión

| Patología | Causa matemática / DSP | Impacto perceptual en SDV | Impacto perceptual en SDI |
| :--- | :--- | :--- | :--- |
| **Cancelación de fase / filtro de peine** | Promediar salidas con retardos submilimétricos o desfases $\Delta \phi \approx \pi$ dependientes de frecuencia. | Voz hueca, adelgazamiento, pérdida de presencia y sibilancias irregulares. | Platillos y guitarras metálicas, estéreo colapsado, pérdida de cuerpo en graves. |
| **Pérdida de coherencia de fase / *smearing*** | Mezclar magnitudes de varios modelos conservando una fase arbitraria o promediada circularmente. | Pérdida de nitidez consonántica y respiraciones difusas. | **Daño severo en transitorios:** bombo/caja «blandos», pérdida de ataque de cuerdas. |
| **Desplazamiento tímbrico** | Ponderación no lineal o desigual por bandas sin compensar curvas espectrales entre modelos. | Voz irreconocible, más nasal o artificialmente brillante. | Balance irreal entre batería, guitarras y orquesta. |
| **Reducción artificial de reverberación** | Operadores `min_fft`, mediana con exceso de modelos secos o *dereverb* agresivo mal ponderado. | **Fallo grave en SDV:** voz «cortada» al final de frase, pérdida de cola y espacialidad original. | Aceptable *solo* si elimina cola vocal sin secar la reverberación propia de los instrumentos (difícil en mezclas densas). |

---

## 5. Desacuerdo, confianza e incertidumbre

### 5.1 Errores correlacionados y sesgos compartidos

De la descomposición de ambigüedad de Krogh y Vedelsby (1995) `[RP]` se deduce una advertencia fundamental: **el tamaño del ensamble no equivale a diversidad efectiva**. Si tres salidas provienen de variantes de la misma familia arquitectónica o de *checkpoints* entrenados con el mismo corpus y función de pérdida, sus errores estarán fuertemente correlacionados:
- El desacuerdo medido $\sum w_m |Y^{(m)} - \bar{Y}|^2$ será engañosamente pequeño (**falsa confianza**).
- Un estimador por mayoría o mediana (`median_fft`) **consolidará el error común** en lugar de corregirlo `[DT]`.

Por ello, cualquier evaluación de desacuerdo futura requiere **diversidad real de familias** (p. ej., combinar el modelo base especializado en *reverb/karaoke* con observadores de paradigmas distintos como RoFormer en tiempo-frecuencia vs. HT-Demucs FT híbrido tiempo/frecuencia), verificando siempre que la calidad individual sea comparable para no degradar el conjunto (advertencia explícita de ZFTurbo `[DOC]`).

### 5.2 Confianza local vs. confianza global y detección de *outliers*

- **Confianza global** resume estabilidad media a lo largo de la pista; útil para decidir si un modelo tuvo un fallo catastrófico de principio a fin, pero **oculta fallos cortos severos** (p. ej., un pasaje de 10 segundos con coro agudo donde la voz desaparece).
- **Confianza local** detecta regiones anómalas (*glitches*, fugas puntuales, caídas de fase); su riesgo es el exceso de falsas alarmas ante eventos musicales legítimos (gritos, *stops* de batería, cambios bruscos de dinámica).
- **Detección de *outliers*:** cuando $M \ge 3$ modelos diversos compiten y uno se desvía drásticamente (en energía RMS, correlación cruzada o distancia $L_2$/Huber respecto a la mediana geométrica), existen **dos hipótesis opuestas**:
  1. Ese modelo sufrió un *glitch* o colapso → conviene descartarlo.
  2. Ese modelo fue el *único* que resolvió correctamente una ambigüedad difícil (p. ej. un solo de violín confundido con voz) → descartarlo por minoritario destruye el mejor resultado `[DT]`.
  **Conclusión:** el desacuerdo extremo **no debe resolverse automáticamente por votación mayoritaria** sin control; debe tratarse como una **bandera de incertidumbre alta** que favorece degradar al *baseline* seguro o marcar la región para auditoría humana.

### 5.3 Selección única vs. multifusión bajo desacuerdo

- **Con desacuerdo bajo + alta coherencia de fase ($\gamma_{ab}$ alta):** la multifusión lineal (`avg_wave`) o de Huber reduce varianza de pequeños artefactos con riesgo bajo de cancelación `[DT]`.
- **Con desacuerdo alto o baja coherencia de fase ($\gamma_{ab}$ baja):** **promediar es peligroso**; la mezcla de dos interpretaciones opuestas (p. ej. un modelo conserva un coro y otro lo elimina) produce un resultado intermedio «fantasma» con sangrado parcial y cancelación de fase. En ese escenario, **la selección discreta de un único modelo** coherente (DCS o *fallback* al base) suele ser acústicamente más limpia que un promedio `[DT]` `[HIP]`.

---

## 6. Consideraciones prácticas de entorno (sin Librosa)

Conforme a la realidad operativa de Project Alice `[DOC]`:

- **Inferencia de modelos pesados (MVSEP / GPU externa):** las salidas candidatas se generan fuera del teléfono y llegan como archivos de audio estéreo (objetivo 44,1 kHz). El verificador previo debe comprobar **frecuencia de muestreo real, canales, duración exacta, nivel de pico y alineamiento temporal** antes de cualquier cálculo. (Recordatorio documental: en *SubRoformer*, la CLI oficial indica 48 kHz mientras Will observó 44,1 kHz en su flujo; la discrepancia debe verificarse por cabecera real del archivo, nunca asumirse `[DOC]` `[NC]`.)
- **Análisis y álgebra ligera local (Android / Termux):** factible conceptualmente con `numpy`, `scipy` y `soundfile` (**sin `librosa`**) para: lectura WAV en `float32/float64`, correlación cruzada de alineamiento, RMS, factor de cresta, relación Mid/Side, STFT/iSTFT puntual en diagnóstico, coherencia $\gamma_{ab}$, desacuerdo inter-modelo y promedios/medianas/Huber `[DT]`.
- **Límite de memoria en móvil:** cargar simultáneamente múltiples canciones largas estéreo en `float64` para STFT densas puede agotar RAM; todo análisis futuro deberá procesarse por bloques (*streaming/chunked*) `[DT]`.

---

## 7. Veredicto final

### 7.1 Métodos que merecen consideración

1. **Enrutamiento asimétrico independiente SDV vs. SDI (Familia 13)** como arquitectura rectora: evita que compromisos de SDI dañen la naturalidad vocal de SDV o viceversa.
2. **Compuerta de seguridad por coherencia de fase y análisis Mid/Side (Familia 14)** antes de cualquier combinación de señales: evita cancelación destructiva y filtro de peine.
3. **Selección discreta dinámica / por reglas simples a Nivel 1 (DCS/DES, Familia 6 y *soft gating* interpretable, Familia 7)** como candidatos principales para elegir estrategia por canción sin sobreajuste.
4. **Ensamble lineal temporal alineado (`avg_wave`, Familia 1)** como *baseline* de referencia únicamente entre salidas de calidad similar y alta coherencia de fase.
5. **Estimadores robustos (mediana geométrica compleja / Huber, Familia 5)** exclusivamente cuando existan **$M \ge 3$** modelos realmente diversos y se verifique coherencia suficiente.
6. **Diagnóstico de desacuerdo inter-modelo (Familia 9, solo varianza)** como detector de incertidumbre y disparador de *fallback* conservador o escucha humana (nunca como oráculo de calidad).
7. **Conmutación por sección con *crossfades* (Familia 12)** solo como **extensión de segunda etapa (Nivel 2)** si las pruebas futuras demuestran insuficiencia de Nivel 1.

### 7.2 Métodos inadecuados o prematuros (y por qué)

- **Operadores extremos `min_fft` y `max_fft` (Familia 3) para SDV:** `min_fft` amputa respiraciones, colas y armónicos suaves; `max_fft` arrastra sangrado instrumental `[DOC]` `[DT]`. En SDI solo serían exploratorios con alto riesgo sobre transitorios.
- **MWF rígido / residual forzado $\hat{S}_{\text{SDV}} + \hat{S}_{\text{SDI}} = X$ (Familia 4):** entra en conflicto directo con la regla de no sacrificar calidad perceptual por minimizar el residual y deteriora reverberación difusa `[DT]`.
- **Fusión de máscaras reales sobre la mezcla $X$ (Familia 11 variante máscara):** hereda fase contaminada de la mezcla y no encaja con modelos latentes sin máscaras (p. ej. *DeFormer*) `[DT]` `[RP]`.
- **MoE *end-to-end* con *top-k sparse gating* (Familia 8):** exige grandes corpus multipista, GPU de entrenamiento y acceso a internos de los modelos; inviable sobre salidas WAV de caja negra (MVSEP) y no validado en metal sinfónico (`TF-MoE` proviene de *speech*) `[RP]` `[DT]`.
- **Calibración *post-hoc* (Familia 10) en ausencia de datos:** requiere conjunto de validación perceptual; además, las exportaciones WAV no entregan *logits* nativos `[DT]`.
- **Adaptación local agresiva Nivel 3 (ventana corta / *frame*):** riesgo muy alto de bombeo tímbrico, cortes de reverberación y decisiones ruidosas imposibles de auditar sin escucha extensa `[DT]`.

### 7.3 Estrategias candidatas por tipo de canción *(hipótesis `[HIP]` — no probadas)*

| Perfil de canción (ilustrativo) | Estrategia candidata para SDV | Estrategia candidata para SDI | Notas de precaución |
| :--- | :--- | :--- | :--- |
| **Voz seca y centrada, arreglo ligero** | Selección directa de base (*MVSEP Reverb Removal*) o `avg_wave` con observador vocal si $\gamma_{ab}$ es alta. | Selección directa de base (*MVSEP Karaoke*) o `avg_wave` con observador instrumental alineado. | Riesgo bajo; cualquier sobreprocesamiento es innecesario. |
| **Voz muy reverberante / atmosférica** | **Selección discreta conservadora** (evitar promediar con modelos secos ni usar `min_fft`); proteger energía *Side*. | Base *Karaoke* vigilando colas vocales residuales sin secar la sala de los instrumentos. | Máxima prioridad a no amputar colas en SDV. |
| **Densidad sinfónica / guitarras saturadas** *(contexto de referencia editorial, p. ej. *Tristania — Lethean River* o *Epica — The Obsessive Devotion*; **no probadas**)* | Diagnóstico de desacuerdo obligatorio; preferir selección coherente o Huber ($M \ge 3$ diversos) antes que promedio ingenuo si $\gamma_{ab}$ cae en banda vocal media. | Evaluar desacoplo estricto respecto a SDV; verificar transitorios de batería y presencia de cuerdas/coros antes de aceptar cualquier fusión. | Alto riesgo de sesgo compartido e instrumentos espectralmente confundibles con la voz. |
| **Coros, armonías y dobles voces marcadas** | Selección única coherente según criterio editorial del proyecto (no mezclar dos modelos que discrepen sobre qué voz es principal vs. coro). | Vigilar que las armonías no queden divididas a medias entre SDV y SDI (evitar «fantasmas» por promedio). | **Alto desacuerdo:** nunca promediar a ciegas. |
| **Alta exigencia de transitorios percusivos** | Mantener prioridad vocal natural; no afectar por métricas pensadas para batería. | Evitar fusión polar de magnitudes (smearing) y `min_fft`; preferir dominio temporal alineado o selección discreta. | El daño de fase en bombo/caja es inmediatamente audible. |

### 7.4 Diferencias entre selección global y local

- **Selección global (Nivel 1)** prioriza **consistencia tímbrica, estabilidad espacial y auditabilidad** a costa de no optimizar micro-pasajes que contrasten con el resto de la canción.
- **Selección local (Nivel 2–3)** persigue **ganancia puntual en pasajes difíciles**, pero paga un coste creciente en artefactos de transición, pérdida de coherencia de sala, sensibilidad al ruido de los indicadores y dificultad de validación perceptual.
- Por ello, la complejidad local **solo se justifica si el error del Nivel 1 es mayor que el artefacto introducido por conmutar** `[DT]`.

### 7.5 Estrategias independientes SDV vs. SDI

SDV y SDI **no deben compartir la misma función objetivo, el mismo peso ni el mismo *fallback***:
- **SDV** es adverso a la supresión y a la pérdida de fase/ambiente (prefiere falsos negativos de limpieza antes que voz amputada o metálica).
- **SDI** es adverso a la fuga vocal inteligible y al emborronamiento de transitorios (puede tolerar una selección más decidida, siempre protegiendo ataques e imagen estéreo).
- El residual $R$ permanece exclusivamente como **termómetro diagnóstico**, jamás como métrica a forzar a cero.

### 7.6 Prototipo mínimo razonable para una etapa futura *(NO autorizado hoy)*

Un primer experimento controlado futuro debería ser lo más simple, auditable y reversible posible:

1. **Verificador previo ligero (sin Librosa):** comprobar FS real, canales estéreo, duración, niveles y retardo relativo de alineamiento entre las salidas candidatas.
2. **Diagnóstico descriptivo Nivel 1:** calcular coherencia de fase $\gamma_{ab}$, desacuerdo inter-modelo $D$ y distribución *Mid/Side* por separado para la rama SDV y la rama SDI.
3. **Comparación cerrada y acotada (candidatos *training-free*):** contrastar como máximo 3 estrategias simples por rama en escucha ciega controlada (inspirada en **ITU-R BS.1534 / MUSHRA** `[RP]`):
   - *(a)* Base única (*MVSEP Reverb Removal* para SDV / *MVSEP Karaoke* para SDI).
   - *(b)* `avg_wave` alineado (solo si $\gamma_{ab}$ supera un umbral de seguridad).
   - *(c)* Estimador robusto (Huber o mediana geométrica compleja) únicamente si hay $M \ge 3$ modelos diversos disponibles.
4. **Criterio de seguridad:** si $\gamma_{ab}$ es bajo o el desacuerdo $D$ es extremo, no fusionar y retornar la base segura marcando el caso para revisión auditiva de Will/Cris.
5. **Prohibición de escalar prematuramente:** no introducir Nivel 2, Nivel 3, *soft gating* parametrizado ni *Temperature Scaling* hasta que existan resultados auditivos reproducibles de esta base mínima.

---

> **Aviso de cierre:** Este documento es exclusivamente una investigación documental independiente. **No aprueba `P1`, no declara ganadores acústicos, no constituye el diseño final del motor ni autoriza la implementación o ejecución de pruebas de audio.**
