<!-- coderabbit-ai-generated:v1 -->

# Hito 7.3 · Comparación dirigida de auxiliares de Elis

El [informe JSON versionado](COMPARACION_DESCRIPTIVA_HITO_7_3.json) compara exclusivamente los descriptores M3 guardados de cada auxiliar con su referencia: **SDV: B de Reverb Removal (`rr_b`, `mt_9`)**; **SDI: E de Karaoke (`k_e`, `mt_8`)**. Incluye SHA-256 registrados de fuentes, huellas de los documentos e índices en el informe de Hito 7.2. El `model_id` de referencia identifica su posición en el catálogo; no completa la procedencia del archivo.

| Rama | Auxiliar | Δ RMS L | Δ RMS R |
|---|---|---:|---:|
| SDV | `mt_171` | −0,000961 | −0,000924 |
| SDV | `mt_4` | +0,002369 | +0,002200 |
| SDV | `mt_163` | −0,000678 | −0,000587 |
| SDV | `mt_189` | −0,000649 | −0,000665 |
| SDI | `mt_171` | +0,002853 | +0,002987 |
| SDI | `mt_4` | −0,002203 | −0,002130 |
| SDI | `mt_163` | +0,002842 | +0,002860 |
| SDI | `mt_189` | +0,001937 | +0,001863 |

Los valores de la tabla son diferencias de amplitud lineal, auxiliar menos referencia, redondeadas para esta vista. El JSON conserva los valores originales. Cada uno de los ocho pares tiene 15 contrastes escalares: RMS, energía, pico, DC, balance, fracción lateral y correlación L/R sin centrar según los canales o representaciones guardados. Los 16 periodogramas emparejados (dos por par) tienen cuadrículas coincidentes, pero se marcan `NOT_COMPARABLE` en este informe porque se omite el contraste vectorial. No se vuelcan sus arrays, no se crean métricas nuevas y `mt_81` queda `NOT_AVAILABLE` en ambas ramas.

Las diferencias de nivel o estéreo permiten localizar qué descriptor revisar. Por ejemplo, los RMS de Mel-Band están por encima de B en SDV y por debajo de E en SDI en ambos canales. Este dato no establece una preferencia. Un contraste espectral entre estimaciones tampoco sería el espectro del residual ni demostraría contaminación. Los auxiliares conservan procedencia `PARTIAL`; faltan confirmación del alcance semántico, correspondencia temporal y acreditación de la operación concreta. **SDV y SDI siguen en `ABSTAIN`**, sin clasificación, selección, ejecución ni generación.

## Reproducción

Crear `/tmp/elis-h73-input.json` según la [guía de Hito 7.2](../ADAPTADOR_MATA_ELIS_HITO_7_2.md), usando esa ruta como salida. Después, desde la raíz:

```sh
python -B -m alice_sdv_sdi.elis_descriptor_comparison \
  --input /tmp/elis-h73-input.json \
  --output /tmp/elis-h73-comparison.json
python -B -m unittest discover -s tests -p 'test_elis_descriptor_comparison.py' -v
```

Pasaron cuatro pruebas focalizadas; dos ejecuciones de la CLI desde el mismo informe importado produjeron JSON idénticos. El comando solo abre el informe de Hito 7.2 y escribe un JSON nuevo. No abre audio ni ejecuta M2, M4, S06 o MVSEP.
