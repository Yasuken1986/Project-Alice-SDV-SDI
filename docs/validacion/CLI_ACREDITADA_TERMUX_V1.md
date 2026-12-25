<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5320bf8af0b559d90aeb164aae1d513e48bf3795f362f22d2adb634a86248bc2 -->

# CLI local SDV/SDI en Termux

Usa los siete archivos locales. Para WAV, la CLI funciona con Python sin paquetes de terceros; si el Mix es FLAC, instala los requisitos existentes de MATA en el entorno de Python de Termux. No necesita instalar `requirements-host.txt` para la vía local.

## Seleccionar archivos

Guarda un JSON con exactamente las siete claves siguientes. Cada ruta es absoluta o relativa al directorio del JSON. Cambia los valores por los nombres de tus archivos. Selecciona A y D de una misma pasada de Reverb Removal, y C y D de una misma pasada de Karaoke.

```json
{
  "mix": "Mix.flac",
  "rr_b": "Reverb-B.wav",
  "rr_a": "Reverb-A.wav",
  "rr_d": "Reverb-D.wav",
  "k_e": "Karaoke-Vocals-Full.wav",
  "k_c": "Karaoke-Vocals-Back.wav",
  "k_d": "Karaoke-Vocals-Lead.wav"
}
```

## Preparar, comprobar y ejecutar

Desde la raíz del repositorio, con el archivo JSON ya creado:

```sh
job="$HOME/alice-termux/trabajo.json"
python -m alice_sdv_sdi.termux_cli prepare --job "$job"
python -m alice_sdv_sdi.termux_cli check --job "$job"
```

Ambos comandos leen las siete entradas por bloques y muestran geometría, SHA-256, las cuatro operaciones y el estado de verificación. No generan WAV. Si reportan error, corrige la entrada antes de ejecutar. Una vez que quieras iniciar el cálculo:

```sh
out=$(mktemp -d "$HOME/alice-sdv-sdi.XXXXXX") &&
python -m alice_sdv_sdi.termux_cli run --job "$job" --output "$out"
```

| Archivo | Fórmula |
|---|---|
| `SDV_rr-b.wav` | M − B |
| `SDV_rr-a-minus-d.wav` | M − (A − D) |
| `SDI_k-e.wav` | M − E |
| `SDI_k-c-plus-d.wav` | M − (C + D) |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3555a3309b10ab114528cb59573d67d6efa0c4b3eca929c0e5a0a1b0de42a8bd -->

El cálculo sigue siendo secuencial y la salida conserva WAV IEEE Float32, estéreo L/R a 44.100 Hz, sin normalización ni efectos. `--output` acepta un directorio privado existente o, en Android, un directorio existente y escribible bajo `/storage/emulated/<usuario>/`. Puedes indicar la ruta entre comillas si contiene espacios.

En almacenamiento compartido, el motor calcula en un temporal privado bajo `$HOME` y copia el WAV cerrado a un temporal en el montaje de destino. Verifica formato, geometría y SHA-256 de la copia antes de publicarla con `renameat2(RENAME_NOREPLACE)`. El montaje se comprueba antes del cálculo. Si no admite esa operación o Termux carece de permisos, se detiene; el destino privado sigue disponible. Evita que otras aplicaciones modifiquen el directorio durante la entrega.

Reserva espacio para las copias de los operandos y un WAV temporal en Termux, y para los cuatro WAV en el destino. Los fallos controlados limpian los temporales propios y conservan los WAV ya publicados. Un cierre forzado puede dejar un directorio temporal oculto; no se garantiza durabilidad tras una pérdida de energía.

<!-- /coderabbit-ai-generated:v1 -->

## Qué verifican los controles

MATA comprueba formato, estereofonía, frecuencia de 44.100 Hz, formato de muestras compatible, finitud e integridad de lectura. Se exige el mismo número de frames entre las siete fuentes y SHA-256 coincidente al fijar los bytes de cada snapshot. El ejecutor coteja la continuidad e identidad de cada bloque y empareja el frame de índice N con el de índice N. Conserva el orden L/R del contenedor; un WAV extensible debe identificar sus posiciones correctamente.

**La procedencia es declarada por el usuario.** No se verifica si las señales están alineadas acústicamente, si tienen la polaridad o fase adecuadas, ni si el contenido se asignó al canal físico correcto. Si las señales sufrieron retrasos, cambios de fase o inversión de canales, la resta puede dar un resultado distinto aunque las cabeceras coincidan. La CLI no corrige desplazamientos ni afirma calidad de separación.

La CLI local no abre el registro de anfitrión ni acepta claves, firmas o políticas. El flujo acreditado anterior se conserva por separado para quienes sí dispongan de esa infraestructura; sus validaciones no se modificaron.

## Evidencia

Se probaron las cuatro salidas, el Mix FLAC, la abstención por entradas inválidas o alteradas y la limpieza ante fallos, con datos sintéticos en Linux x86_64. La comprobación en Android ARM64 y la escucha con música real siguen pendientes.

<!-- /coderabbit-ai-generated:v1 -->