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

El cálculo es secuencial y los snapshots por ruta se guardan en disco. Reserva espacio para los cuatro WAV y los temporales de la ruta más grande. El destino debe ser un directorio privado de Termux; se comprueba que ninguno de los cuatro nombres exista antes de calcular y la publicación de cada archivo es atómica y sin reemplazo. Si falla una ruta, se limpia su temporal y las salidas anteriores ya publicadas se conservan. Se escribe WAV IEEE Float32 estéreo L/R a 44.100 Hz, sin normalización ni otros efectos.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8a815a961fd5384d465ec76a1c114f839ef3a2cf18a16f73ad8851dfbf6784e8 -->

## Generar una sola receta

Usa `--route` en `prepare`, `check` o `run` para elegir una receta por invocación. Puedes reutilizar el JSON de siete entradas: la CLI no consulta las rutas de las demás recetas. También puedes usar un JSON reducido con `mix` y las claves de la fila correspondiente.

| Rama | Valor de `--route` | Entradas además de `mix` |
|---|---|---|
| SDV, base | `rr-b` | `rr_b` |
| SDV, alternativa | `rr-a-minus-d` | `rr_a`, `rr_d` |
| SDI, base | `k-e` | `k_e` |
| SDI, alternativa | `k-c-plus-d` | `k_c`, `k_d` |

Por ejemplo, para generar las dos bases por separado en el mismo directorio privado:

```sh
job="$HOME/alice-termux/trabajo.json"
out=$(mktemp -d "$HOME/alice-sdv-sdi.XXXXXX")
python -m alice_sdv_sdi.termux_cli run --route rr-b --job "$job" --output "$out"
python -m alice_sdv_sdi.termux_cli run --route k-e --job "$job" --output "$out"
```

Cada invocación evalúa solo la receta elegida y deja intacta la salida de la otra rama. Si falta un operando de la receta elegida, el comando falla y lo identifica; no cambia de receta automáticamente. Sin `--route` sigue disponible el lote de cuatro resultados.

La selección es del operador: B y E son las bases V1; las relaciones A−D y C+D son alternativas explícitas. Esta vía local no aplica fusiones entre candidatos ni pesos automáticos. El [plan V1](../diseno_motores_adaptativos/PLAN_MOTOR_OPERATIVO_SDV_SDI_V1.md) delimita esas cuatro recetas, y los consensos entre candidatos siguen fuera de esta vía.

## Qué verifican los controles

MATA comprueba formato, estereofonía, frecuencia de 44.100 Hz, formato de muestras compatible, finitud e integridad de lectura. Se exige el mismo número de frames entre las entradas de la ejecución y SHA-256 coincidente al fijar los bytes de cada snapshot. El ejecutor coteja la continuidad e identidad de cada bloque y empareja el frame de índice N con el de índice N. Conserva el orden L/R del contenedor; un WAV extensible debe identificar sus posiciones correctamente.

<!-- /coderabbit-ai-generated:v1 -->

**La procedencia es declarada por el usuario.** No se verifica si las señales están alineadas acústicamente, si tienen la polaridad o fase adecuadas, ni si el contenido se asignó al canal físico correcto. Si las señales sufrieron retrasos, cambios de fase o inversión de canales, la resta puede dar un resultado distinto aunque las cabeceras coincidan. La CLI no corrige desplazamientos ni afirma calidad de separación.

La CLI local no abre el registro de anfitrión ni acepta claves, firmas o políticas. El flujo acreditado anterior se conserva por separado para quienes sí dispongan de esa infraestructura; sus validaciones no se modificaron.

## Evidencia

Se probaron las cuatro salidas, el Mix FLAC, la abstención por entradas inválidas o alteradas y la limpieza ante fallos, con datos sintéticos en Linux x86_64. La comprobación en Android ARM64 y la escucha con música real siguen pendientes.

<!-- /coderabbit-ai-generated:v1 -->