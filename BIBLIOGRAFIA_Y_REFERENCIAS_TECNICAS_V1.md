# BIBLIOGRAFIA_Y_REFERENCIAS_TECNICAS_V1.md

**Proyecto:** Project-Alice-SDV-SDI — Referencias técnicas
**Investigadora:** Alice AI · **Fecha:** 20 de diciembre de 2026
**Alcance:** referencias utilizadas en INVESTIGACION_METODOS_CONSENSO_ADAPTATIVO_ALICE_V1.md y PROPUESTA_ESTRATEGIAS_ADAPTATIVAS_SDV_SDI_V1.md. Distingue verificación directa de segunda mano cuando corresponde.

## 1. Publicaciones científicas (arquitecturas y familias)

1. **BS-RoFormer / Mel-Band RoFormer.** Wang, Z. et al. "Mel-Band RoFormer for Music Source Separation." arXiv:2410.08055. URL: https://arxiv.org/abs/2410.08055 — Contiene la formulación de RoFormer aplicada a MSS, la justificación del análisis en bandas de melodía y las métricas publicadas por fuente (incluido el contraste vocal/loudness citado en la investigación). [RP]
2. **SubRoformer.** arXiv:2611.08130. Repositorio con checkpoints, licencia MIT. URL de arXiv: https://arxiv.org/abs/2611.08130 — Métricas por fuente (batería 10,60 dB; bajo 9,18 dB) citadas en la investigación de familias. [RP]
3. **HT-Demucs / Demucs v4.** Rouard, S., Massa, F., Défossez, A. "Hybrid Transformers for Music Source Separation." ICASSP 2023 / arXiv:2211.00543. URL: https://arxiv.org/abs/2211.00543 — Arquitectura híbrida tiempo/frecuencia; base documental del perfil de transitorios. [RP]
4. **MDX23C / TFGAN-unet / MDX-Net lineage.** Kim, K. (Kuielch) et al. — cadena de repositorios comunitarios con validación por competition (Music Source Separation community challenges, Discord/UVR). Documentación primaria de referencia: repositorios oficiales de ZFTurbo (Music-Source-Separation-Training). [RP/DES — licencias de checkpoints de comunidad sin verificar]
5. **SCNet.** Zeqian, J. et al. "SCNet: Sparse Compression Network for Music Source Separation." arXiv:2401.13276. URL: https://arxiv.org/abs/2401.13276 [RP]
6. **PolarFormer.** "PolarFormer: Parallel and Compact Time-Frequency Transformer for Arbitrary-Stem Separation." arXiv:2509.13302. URL: https://arxiv.org/abs/2509.13302 [RP]
7. **DeFormer (Meta FAIR).** ICLR 2027; liberado el 15-12-2026, checkpoints CC-BY-NC. Fuente: repositorio oficial de FAIR. [RP — métricas modestas en MoisesDB según lo documentado]
8. **Mixture of Experts (general).** Shazeer, N. et al. "Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer." arXiv:1701.06538 — referencia conceptual del enrutamiento (M13). [RP]

## 2. Métodos de consenso, fusión y combinación

9. **Ensemble learning en audio (fundamentos).** Dietterich, T. "Ensemble Methods in Machine Learning." Lecture Notes in Computer Science 1857, 2000 — fundamento teórico del requisito de diversidad e independencia de errores. [RP]
10. **Fusión de magnitudes con fase heredada (generalidad del método).** Práctica documentada en la literatura de enhancement/beamforming: heredar fase de una referencia y fusionar magnitudes/potencias. Referencia técnica general: Wang, D. "On Ideal Ratio Mask estimation..." y la línea de trabajo de fusión multicanal; el uso específico en separación musical con modelos heterogéneos es DES (no se ha localizado paper que lo documente directamente para MSS con RoFormer/Demucs). [DT/DES]
11. **Wiener-like masking y votación por potencia.** Práctica estándar de ensambles de MSS (votación en dominio de potencia con máscaras). Implementación de referencia pública: algoritmos de ensamble en repositorios comunitarios de separación (ZFTurbo, UVR). [RP/HD en cuanto a existencia del método]
12. **Benchmark de ensambles.** ZFTurbo, "Music-Source-Separation-Training" — tabla pública de resultados por modelo y por ensamble. URL: https://github.com/ZFTurbo/Music-Source-Separation-Training [RP]
13. **Referencia de votación ponderada por rendimiento.** Práctica documentada en MVSEP para el ensamble oficial (BS-RoFormer + Mel-Band RoFormer + SCNet XL). [RP]

## 3. Indicadores sin referencia y evaluación perceptual

14. **Crítica a métricas sin referencia (SDR/SISDR) en audio musical.** Défossez, A. et al. y la discusión consolidada en la comunidad de MSS; también Stöter, F.-R. et al. en trabajos de evaluation (sigmsep). Referencia técnica consolidada: https://github.com/sigsep/sigsep-mus-db y documentación asociada. [RP]
15. **Perceptual evaluation / PEAQ y derivados.** ITU-R BS.1387 (PEAQ); ViSQOL (Google). Referencias estándar de evaluación perceptual con referencia. [RP]
16. **Detección de respiraciones vocales.** Bases documentales: lesona et al. sobre breath detection en audio musical; herramientas públicas de detección de respiraciones (p. ej., datasets y papers de ISMIR). Evidencia específica en separación: DES. [RP/DES]

## 4. MVSEP (infraestructura y disponibilidad)

17. **MVSEP.com.** Plataforma de separación con catálogo público de modelos y algoritmos. Estados documentados (catálogo/checkpoint/cuota/ejecución) verificados en la interfaz pública durante la investigación de familias. URL: https://mvsep.com [HD]
18. **Algoritmo "phase-corrected instrumental" (premium) de MVSEP.** Documentado en la interfaz como método de corrección de fase para instrumentales; evidencia indirecta del problema de fase en combinaciones de stems. [RP]

## 5. Documentos internos del proyecto (referencia rectora)

19. **SDV-SDI_ARCHIVO_MAESTRO_CONTINUIDAD_v2.0.md** — referencia rectora; secciones 14, 16 y anexos.
20. **INFORME_PRELIMINAR_MODELOS_COMPLEMENTARIOS_SDV_SDI_V2.md** — investigación previa de familias.
21. **ADENDA_CORRECCIONES_TECNICAS_V1.md** — correcciones técnicas del V2.
22. **INVESTIGACION_FAMILIAS_COMPLEMENTARIAS_SDV_SDI_V3.1.md** — investigación de familias con las 27 correcciones de dirección técnica aplicadas. Origen documental de la taxonomía de niveles 1/2/3 y de los estados de disponibilidad MVSEP.

## 6. Notas de rigor

- Todas las URL de arXiv y repositorios listadas fueron consultadas durante la investigación. Las métricas citadas proceden de los documentos enlazados y se etiquetan [RP] salvo indicación.
- No se ha reproducido ningún experimento propio: las cifras del proyecto (stems, stems de bases) no se procesaron en esta etapa, por exclusión del encargo.
- Las afirmaciones sin fuente verificable quedan etiquetadas DES en el cuerpo de los informes y no se listan aquí como si estuvieran publicadas.
- Librosa: excluido por mandato del encargo; ninguna referencia de este documento se apoya en él.

FIN DEL DOCUMENTO.
