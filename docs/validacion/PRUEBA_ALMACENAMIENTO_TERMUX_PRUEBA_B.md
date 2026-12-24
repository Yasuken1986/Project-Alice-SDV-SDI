<!-- coderabbit-ai-generated:v1 -->

# Prueba de almacenamiento de Prueba B en Termux

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:155d6294290ca69b7b746198f79fd5e33830cdd0f93ca70f490acfcb06c50b9a -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:69069afe2b9097dd626306d5ad0a9fbf29e4ebb200f97d217369b8a158624ec3 -->

Esta comprobación llama a `_deliver_consensus` con un archivo pequeño de texto opaco. El archivo se llama temporalmente `SDV.wav`, pero su contenido declara que **no es audio** y el manifiesto indica `STORAGE_SMOKE_NOT_AUDIO`. No ejecuta el motor ni verifica sonido.

<!-- /coderabbit-ai-generated:v1 -->

## Ejecución en el teléfono

Desde la carpeta del repositorio, con la rama que contiene este script:

```sh
python -B -m scripts.termux_storage_smoke --root "/storage/emulated/0/Download/SGM Music/Proyecto MVSEP/Proyecto renovado Nov/Elis - Die Stadt/CodeRabbit_Audios"
```

Para otra canción, sustituye el argumento por su carpeta `CodeRabbit_Audios`. No debe ser un enlace simbólico. El script informa si `Prueba_B` existía, crea un identificador único y verifica el contenido y SHA-256 contra el manifiesto. Al terminar elimina únicamente los dos archivos y la carpeta de esa prueba. Si creó `Prueba_B`, intenta quitarla solo si está vacía.

`PASS` indica que la entrega, la verificación y la limpieza terminaron. `FAIL` indica que alguna etapa no se completó; conserva el mensaje completo. Si aparece una ruta para revisión manual, inspecciónala antes de retirar nada. Una interrupción forzada puede dejar una carpeta `SDV_median_storage-smoke-...` sin limpiar.

Se comprueban los metadatos de las entradas anteriores, recorriendo la carpeta sin abrir los archivos ni seguir enlaces simbólicos. Esa comprobación no compara sus contenidos. Para evitar interferencias, cierra otras aplicaciones o procesos que estén modificando la carpeta durante la prueba. La función de entrega existente utiliza rutas del sistema: las comprobaciones de enlaces y de identidad no constituyen protección frente a un proceso que sustituya simultáneamente directorios durante su ejecución.

## Si Android deniega acceso

Comprueba que la ruta exista y que Termux tenga permiso de almacenamiento. Ejecuta `termux-setup-storage`, acepta la solicitud de Android y vuelve a intentar el comando. Si sigue fallando, conserva el mensaje de error para diagnosticarlo; no cambies permisos ni elimines archivos a ciegas.

La prueba está pendiente de ejecución en el dispositivo real. No acredita compatibilidad acústica ni valida SDV/SDI.
