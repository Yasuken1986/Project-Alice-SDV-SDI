<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1070fb0e3759c2a45decfc52e5bf691c1669106bac28a8449ffb0f3f9a2cbac1 -->

# Etapa 5C · Integración sintética

La composición vive en tests/test_synthetic_end_to_end.py. Genera archivos WAV float32 estéreo a 44.100 Hz en un directorio temporal, los valida con geometría y SHA-256 esperados y proyecta sus muestras en los fixtures sintéticos de M1. Esa proyección no es una acreditación M1 de audio real. El SHA-256 vinculado en el manifiesto corresponde al WAV original, cuyos bytes verifica el anfitrión, no a la representación de muestras en memoria.

El adaptador prepara la ruta con el manifiesto vinculado. El anfitrión de prueba usa claves Ed25519 efímeras, un reloj controlado y un registro local. La compuerta y el coordinador reales deciden a partir de las evidencias firmadas. Antes de ejecutar se revalida la autorización. La simulación usa la misma instancia de coordinador que la emitió y revalida al entrar. Las revocaciones posteriores se aplican a nuevas ejecuciones; no invalidan el cálculo iniciado ni su publicación sintética. El arnés no reemplaza decisiones ni desactiva comprobaciones. Las rutas ejercitadas son rr-b (SDV) y k-e (SDI); no se cambia ninguna fórmula.

El arnés fija una instantánea inmutable de los bytes float32 verificados y comprueba cada bloque L/R contra ella antes de calcular. Antes de publicar, coteja la propuesta con el staging cerrado, la ruta, el intento y el recibo originales; recomputar el hash de otros bytes no basta. El publicador confirma ese resultado en memoria. La prueba vuelve a consultar el registro y compara el resultado con los bloques preparados y una expectativa independiente. Además escribe y relee un WAV temporal separado para verificar el transporte de salida y que las entradas queden intactas. El hash del WAV incluye su cabecera y es distinto del hash de sus muestras.

## Reproducción

```sh
python3 -m venv /tmp/alice5c
/tmp/alice5c/bin/python -m pip install -r alice_sdv_sdi/requirements-host.txt
PYTHONDONTWRITEBYTECODE=1 /tmp/alice5c/bin/python -m unittest discover -s tests -p 'test_synthetic_end_to_end.py' -v
```

Los casos negativos incluyen firma inválida, caducidad, revocación, falta de evidencia, conflicto, alcance incorrecto, cambios de referencia y contenido, revalidación antes y durante el cálculo, WAV incompatible, colisión, fallos e interrupciones. Los tests comprueban que el resultado fallido no se publica y que no queda staging parcial aceptado.

## Límites

Las credenciales y el registro son de prueba. La asociación entre recibo y bytes se comprueba en el arnés local; no es una frontera contra código con control del proceso. La escritura temporal de verificación no forma una transacción conjunta con la publicación en memoria. No hay autoridades reales, persistencia, publicación de audio operativo, ni garantías acústicas. execute() público sigue devolviendo ABSTENTION. No se ejecutó MVSEP.


<!-- /coderabbit-ai-generated:v1 -->