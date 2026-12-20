# Fuentes y Referencias — Investigación Independiente de Consensos Adaptativos (V1)

- **Proyecto:** `Project-Alice-SDV-SDI`
- **Autoría:** Gemini AI / Antigravity
- **Alcance:** Registro trazable de literatura primaria, documentación oficial y referencias internas consultadas durante la investigación independiente V1.

---

## 0. Leyenda de verificación y disciplina de enlaces

- **`[DOC]`**: Fuente primaria oficial, documentación técnica o repositorio verificado directamente en esta sesión.
- **`[RP]`**: Publicación académica o preprint (`arXiv`) verificado por búsqueda/metadatos en esta sesión.
- **`[DT]`**: Principio matemático/DSP estándar derivado en el informe.
- **`[HIP]`**: Hipótesis de trabajo propuesta para futura validación empírica.
- **`[NC]`**: No comprobado / pendiente de verificación.

**Regla estricta de trazabilidad:** únicamente se incluyen URLs o identificadores `arXiv` **confirmados directamente en esta sesión**. Para publicaciones clásicas consultadas por metadatos académicos (sede, año y autores) sin descarga directa del PDF en el contenedor, se cita la referencia bibliográfica completa **sin inventar enlaces ni IDs**.

---

## 1. Ensambles en separación de fuentes musicales (MSS) y filtrado espacial

1. **`[DOC]` ZFTurbo / Roman Solovyev — `Music-Source-Separation-Training` (`docs/ensemble.md` / `ensemble.py`)**
   - Repositorio oficial: `https://github.com/ZFTurbo/Music-Source-Separation-Training`
   - Aporte utilizado: Taxonomía operativa `avg_wave`, `median_wave`, `min_wave`, `max_wave`, `avg_fft`, `median_fft`, `min_fft`, `max_fft`. Documenta explícitamente que `avg_wave` igualó o superó en SDR en experimentos del autor, que `median_fft` solo resulta útil con $\ge 3$ modelos, que `min_fft` es conservador y `max_fft` agresivo, y que añadir un modelo de baja calidad degrada el ensamble.

2. **`[RP]` Uhlich, S., Porcu, M., Giron, F., Enenkl, M., Kemp, T., Takahashi, N., & Mitsufuji, Y. (2017)**
   - Título: *Improving Music Source Separation Based on Deep Neural Networks through Data Augmentation and Network Blending*.
   - Sede: IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2017).
   - Aporte utilizado: Fusión lineal (*blending*) de salidas neuronales combinada con filtrado espacial multicanal de Wiener (MWF) en SiSEC DSD100.

3. **`[RP]` Nugraha, A. A., Liutkus, A., & Vincent, E. (2016)**
   - Título: *Multichannel Audio Source Separation With Deep Neural Networks*.
   - Sede: IEEE/ACM Transactions on Audio, Speech, and Language Processing (TASLP), 2016.
   - Aporte utilizado: Uso de *priors* espectrales DNN dentro del marco de covarianza espacial y filtrado multicanal de Wiener (MWF).

4. **`[RP]` Rouard, S., Massa, F., & Défossez, A. (2022/2023) — HT-Demucs**
   - Título: *Hybrid Transformers for Music Source Separation*.
   - Identificador verificado: `arXiv:2211.08553` — `https://arxiv.org/abs/2211.08553` (presentado en ICASSP 2023).
   - Aporte utilizado: Contexto arquitectónico híbrido tiempo/frecuencia con atención cruzada (referenciado como familia observadora distinta de RoFormer). *Nota de corrección histórica:* la auditoría V1 rectificó un ID erróneo previo (`2211.00541`); el ID real confirmado es `2211.08553`.

5. **`[RP]` DeFormer (2026) — Latent-Based Music Source Separation Beyond Four Stems**
   - Identificador verificado: `arXiv:2612.27220` — `https://arxiv.org/abs/2612.27220`
   - Aporte utilizado: Ejemplo documentado de separación latente multipista sin máscaras (12 *stems*, 44,1 kHz, estéreo según documentación consultada), relevante para mostrar por qué la fusión de máscaras reales sobre la mezcla $X$ no es universalmente aplicable. *No se afirma descarga, ejecución ni prueba de pesos.*

---

## 2. Teoría de ensambles, desacuerdo, incertidumbre y calibración

6. **`[RP]` Krogh, A., & Vedelsby, J. (1995)**
   - Título: *Neural Network Ensembles, Cross Validation, and Active Learning*.
   - Sede: Advances in Neural Information Processing Systems (NeurIPS 1995).
   - Aporte utilizado: Teorema de descomposición de ambigüedad (el error del ensamble equivale al error medio ponderado menos la ambigüedad/diversidad; errores correlacionados anulan la ventaja del ensamble).

7. **`[RP]` Lakshminarayanan, B., Pritzel, A., & Blundell, C. (2017) — Deep Ensembles**
   - Título: *Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles*.
   - Identificador verificado: `arXiv:1612.01474` — `https://arxiv.org/abs/1612.01474` (NeurIPS 2017).
   - Aporte utilizado: Cuantificación no bayesiana de incertidumbre mediante ensambles profundos, predicción heteroscedástica $(\mu, \sigma^2)$ con NLL y entrenamiento adversarial; distinción entre incertidumbre aleatoria y epistémica.

8. **`[RP]` Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017) — Temperature Scaling**
   - Título: *On Calibration of Modern Neural Networks*.
   - Identificador verificado: `arXiv:1706.04599` — `https://arxiv.org/abs/1706.04599` (ICML 2017).
   - Aporte utilizado: Evidencia de sobreconfianza en redes modernas profundas y método *post-hoc* *Temperature Scaling* (un único escalar $T > 0$ optimizado sobre validación sin alterar el *ranking*).

---

## 3. *Mixture of Experts*, selección dinámica y enrutamiento por tarea

9. **`[RP]` Jacobs, R. A., Jordan, M. I., Nowlan, S. J., & Hinton, G. E. (1991)**
   - Título: *Adaptive Mixtures of Local Experts*.
   - Sede: Neural Computation, 1991.
   - Aporte utilizado: Formulación clásica de *Mixture of Experts* con red de compuerta (*gating network*).

10. **`[RP]` Shazeer, N., et al. (2017)**
    - Título: *Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer*.
    - Sede: International Conference on Learning Representations (ICLR 2017).
    - Aporte utilizado: Enrutamiento disperso *top-k* con balanceo de carga.

11. **`[RP]` Britto, A. S., Sabourin, R., & Oliveira, L. E. S. (2014)**
    - Título: *Dynamic selection of classifiers — A comprehensive review*.
    - Sede: Pattern Recognition, 2014.
    - Aporte utilizado: Distinción formal entre *Dynamic Classifier Selection* (DCS) y *Dynamic Ensemble Selection* (DES) según competencia local en el espacio de características.

12. **`[RP]` TF-MoE (2026) — Time-Frequency Mixture-of-Experts for Efficient Speech Separation**
    - Identificador verificado: `arXiv:2606.07920` — `https://arxiv.org/abs/2606.07920`
    - Aporte utilizado: Referencia reciente de enrutamiento disperso tiempo-frecuencia sobre bloques Conformer. **Advertencia de dominio:** evaluado en separación de voz (*speech*), **no validado** en música densa ni metal sinfónico (`[NC]`).

13. **`[RP]` Saijo, K., Ebbers, J., Germain, F. G., Wichern, G., & Le Roux, J. (2024/2025) — TUSS**
    - Título: *Task-Aware Unified Source Separation*.
    - Identificador verificado: `arXiv:2410.23987` — `https://arxiv.org/abs/2410.23987` (presentado en ICASSP 2025).
    - Aporte utilizado: Principio conceptual de condicionamiento explícito por tarea para abordar objetivos de separación potencialmente contradictorios. *(Nota de verificación: se descartó un ID cercano erróneo `2410.22350`, que corresponde a diarización audiovisual de hablantes.)*

14. **`[RP]` Downstream-Task-Aware Unified Source Separation (2026)**
    - Identificador verificado: `arXiv:2609.11092` — `https://arxiv.org/abs/2609.11092`
    - Aporte utilizado: Extensión conceptual que reconoce que el criterio óptimo de separación depende del destino posterior (*downstream*) de la señal.

---

## 4. Estadística robusta

15. **`[RP]` Huber, P. J. (1964)**
    - Título: *Robust Estimation of a Location Parameter*.
    - Sede: The Annals of Mathematical Statistics, 1964.
    - Aporte utilizado: M-estimador de Huber (transición suave entre pérdida cuadrática $L_2$ para errores pequeños y lineal $L_1$ para *outliers*).

16. **`[RP]` Weiszfeld, E. (1937)**
    - Título: *Sur le point pour lequel la somme des distances de n points donnés est minimum*.
    - Sede: Tohoku Mathematical Journal, 1937.
    - Aporte utilizado: Algoritmo iterativo de mínimos cuadrados reponderados para la mediana geométrica/espacial (extensible al plano complejo $\mathbb{C}$, invariante ante rotaciones de fase).

---

## 5. Evaluación objetiva y perceptual en separación de audio

17. **`[RP]` Stöter, F.-R., Liutkus, A., & Ito, N. (2018) — SiSEC 2018 / MUSDB18 / BSSEval v4**
    - Título: *The 2018 Signal Separation Evaluation Campaign*.
    - Identificador verificado: `arXiv:1804.06267` — `https://arxiv.org/abs/1804.06267`
    - Aporte utilizado: Marco estándar MUSDB18 y `museval` (SDR, SIR, SAR, ISR) usado como referencia histórica en la comunidad MSS.

18. **`[RP]` Emiya, V., Vincent, E., Harlander, N., & Hohmann, V. (2011) — PEASS**
    - Título: *Subjective and Objective Quality Assessment of Audio Source Separation*.
    - Sede: IEEE Transactions on Audio, Speech, and Language Processing, vol. 19, no. 7, pp. 2046–2057, 2011.
    - Aporte utilizado: Descomposición perceptual de errores (distorsión de objetivo, interferencia y artefactos) orientada a correlacionar mejor con juicios subjetivos humanos que las razones energéticas clásicas.

19. **`[RP]` Cano, E., Fitzgerald, D., & Brandenburg, K. (2016)**
    - Título: *Evaluation of quality of sound source separation algorithms: Human perception vs quantitative metrics*.
    - Sede: EUSIPCO / IEEE (literatura de evaluación de separación de audio, 2016).
    - Aporte utilizado: Evidencia de la desconexión entre métricas tipo BSS Eval y valoraciones perceptuales humanas.

20. **`[RP]` Ward, D., Wierstorf, H., Mason, R. D., Grais, E. M., & Plumbley, M. D. (2018)**
    - Título: *Predicting the Perception of Singing-Voice Separation*.
    - Sede: Conferencia / literatura de evaluación perceptual en separación de voz cantada, 2018.
    - Aporte utilizado: Limitaciones y predicción perceptual específica para separación de voz cantada.

21. **`[RP]` Torcoli, M., Kastner, T., & Herre, J. (2021)**
    - Título: *Objective Measures of Perceptual Audio Quality Reviewed: An Evaluation of Their Application Domain Dependence*.
    - Sede: IEEE/ACM Transactions on Audio, Speech, and Language Processing, 2021.
    - Aporte utilizado: Evaluación de múltiples métricas objetivas (incluyendo PEASS, BSSEval, PESQ, PEAQ, POLQA y 2f-model) en 14 pruebas de escucha; concluye que la mayoría generaliza mal fuera de su dominio específico.

22. **`[RP]` ITU-R BS.1534 (MUSHRA)**
    - Título: *Method for the subjective assessment of intermediate quality level of audio systems*.
    - Organismo: International Telecommunication Union (ITU).
    - Aporte utilizado: Diseño conceptual recomendado para futuras escuchas ciegas comparativas (múltiples estímulos simultáneos, referencia oculta, anclas, escala continua 0–100).

---

## 6. Documentación interna del proyecto `Project-Alice-SDV-SDI` (preservada intacta)

- `docs/SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md` — decisiones base (SDV: *MVSEP Reverb Removal*, SDI: *MVSEP Karaoke*, reglas sobre residual y criterios editoriales).
- `docs/INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md` y `docs/MATRIZ_COMPARATIVA_FAMILIAS_V3.1.csv` — catálogo documental previo.
- `docs/auditoria/correcciones/CORRECCION_AUDITORIA_TECNICA_SDV_SDI_V1.2.md` y `docs/auditoria/correcciones/PROPUESTA_ACTUALIZACION_DOCUMENTAL_V3.2.1.md` — cierre documental previo (incluye: aclaración `SubRoformer` 48 kHz CLI oficial vs. 44,1 kHz observado por Will con causa `[NC]`; corrección `HT-Demucs arXiv:2211.08553`; y precaución sobre `anvuew/dereverb_mel_band_roformer` sin atribuir capacidades entre *checkpoints* no verificados).

---

## 7. Exclusiones explícitas de esta investigación

| Elemento excluido | Motivo |
| :--- | :--- |
| **Librería `librosa`** | Exclusión absoluta fijada por la dirección del proyecto; no recomendada ni requerida en ningún módulo. |
| **Los «seis consensos» de `SDV-SDI_SGM`** | Regla estricta de independencia: no se copiaron nombres, fórmulas, estructura ni decisiones, ni se asumió un número fijo de 6 métodos. |
| **ID `arXiv:2410.22350`** | Descartado por error de atribución en búsqueda preliminar (corresponde a diarización audiovisual, no a TUSS; el ID real de TUSS es `arXiv:2410.23987`). |
| **ID `arXiv:2010.02502`** | Descartado (corresponde a DDIM, no a separación de audio). |
| **ID `arXiv:2211.00541`** | Descartado históricamente desde auditoría V1 (el ID real de HT-Demucs es `arXiv:2211.08553`). |
