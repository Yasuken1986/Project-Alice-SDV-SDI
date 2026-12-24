<!-- coderabbit-ai-generated:v1 -->

# Etapa 1 · MATA → Prueba B → S06 (solo señales sintéticas)

Entrada Python: `alice_sdv_sdi.prueba_b_adjudication.diagnose_synthetic(trials)`. Devuelve un diccionario serializable con `json.dumps(..., allow_nan=False)`. No es el comando de adjudicación S02 ni admite rutas de audio. Ejemplo ejecutable de construcción de un lote: [fixture y prueba de ambas ramas](../../tests/test_mata_pipeline.py). Desde la raíz, con [dependencias MATA](../../mata/requirements.txt):

```sh
python -B -m unittest discover -s tests -p 'test_mata_pipeline.py' -v
```

## Contrato

Cada [Trial](../../alice_sdv_sdi/mata_evidence.py) declara una operación hipotética `engines:v1:direct` con Mix (+1) y estimación (−1), sus dos buffers, referencia independiente del componente sintético esperado con contexto y artefacto esperado, configuración espectral, regiones, ventana RMS y márgenes de búsqueda (hops de M2 y frames de la correlación directa). Todos los buffers son `SyntheticStereo`: bytes inmutables float32 LE L/R a 44100 Hz; SHA-256 de esos bytes, identificador y referencia `synthetic:<id>`. Son fixtures pequeñas en memoria, no un formato de archivo ni acreditaciones de proveedor.

Un lote comparte canción, ejecución y Mix. La clave es rama + candidato. SDV exige instrumental y SDI voz completa (slot vocals). Se rechazan identidades ambiguas de lote. Un error individual de lectura, ámbito, configuración o geometría da abstención con causa y sin registros positivos. El adaptador comprueba la operación sin crear una ruta ejecutable. La procedencia declarada del ensayo no certifica un modelo real.

- M1 valida bloques, cobertura, valores finitos y hashes; M2 mide cada par contra el Mix, por tercio y canal, conservando guardas y cola. Sin calibración operativa conserva insufficient. M3 observa la canción y cada región en su rejilla propia, con bandas definidas por el llamador.
- M4 conserva su resultado estricto (ABSTAINED sin correspondencia verificada). En paralelo, descriptive_pairs compara descriptores agregados en las coordenadas declaradas del ensayo, por índice de comparación, con diferencia candidato menos referencia. No resta señales. M5 enlaza las observaciones, M2 y las limitaciones; puede quedar incomplete aunque la ejecución termine.
- El verificador especializado reutiliza la correlación directa de Prueba B entre componente conocido y candidato. Reporta pico y lag en frames, solapamiento exacto al lag observado, primera diferencia, inversión e intercambio L/R exactos. El signo y la escala solo se deducen de proporcionalidad exacta en señales variables: productos cruzados respecto del máximo absoluto en float64 sobre float32. La fase y coherencia de una frecuencia compartida requieren dos ventanas completas de 4096; no certifican el resto del espectro. Un retardo con coincidencia en el solapamiento no prueba identidad en los extremos. El silencio no acredita polaridad.
- Cada criterio conserva el ID del registro en trace. El prefijo es SHA-256 del JSON de verification (Python json.dumps, sort_keys=True, allow_nan=False, UTF-8), que incluye la operación, referencia y hash del expediente mata. Se puede reproducir la asociación, no autenticar a un emisor.
- synthetic_s06 usa la clasificación de S06 para el contraste con el componente conocido. Una contradicción exacta produce INCOMPATIBLE en el ensayo. Sin prueba concluyente se conserva UNRESOLVED. En s06, la compuerta real excluye registros sintéticos: ABSTENTION. REVIEW_REQUIRED exige una acción de revisión documentada; ADMISSIBLE exige todas las propiedades acreditadas, incluida la relación pasada–camino. El flujo no aporta credenciales operativas. No hay selección, escritura de audio ni autorización de generación.

Las referencias musicales de Prueba A no son componentes sintéticos conocidos. No usar este recorrido para elevar la procedencia de Elis, adjudicar un ganador ni inferir aptitud acústica real.