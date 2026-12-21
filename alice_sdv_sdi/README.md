<!-- coderabbit-ai-generated:v1 -->

# Motores SDV y SDI: primera estructura funcional

`alice_sdv_sdi.engines` registra candidatos, construye operaciones y compara su admisibilidad. La única ejecución de la resta es sintética, en memoria. El módulo no decodifica, exporta ni modifica audio.

Referencias: [diseño funcional V1](../docs/diseno_motores_adaptativos/DISENO_FUNCIONAL_MOTORES_ADAPTATIVOS_SDV_SDI_V1.md), [contrato MATA–motores V1](../docs/diseno_motores_adaptativos/CONTRATO_INTEGRACION_MATA_MOTORES_SDV_SDI_V1.md) y [auditoría algebraica V1.2](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/88c73f77a638af6e3e81df355a8cd05281e6d430/AUDITORIA_RELACIONES_ALGEBRAICAS_SDV_SDI_V1.2.md).

## Registro y recetas

- `Run` identifica la canción, ejecución y Mix original. `Artifact` enlaza la identidad de origen con el resultado y hash de M1. Una lectura completa sirve como evidencia individual de integridad, no de sincronía.
- `ModelRun` identifica proveedor, familia, modelo, checkpoint, versión, pasada, hash de la configuración efectiva y, para Karaoke, `add_opt2`. `Stem` añade el identificador local del stem y una referencia para su semántica confirmada. Una derivación también necesita una referencia a la semántica de la estimación que produce.
- `Candidate` enlaza una receta con sus operandos. La coincidencia de familia o modelo no permite cruzar pasadas, modos ni configuraciones. Los nombres de archivo no prueban el tipo de stem.

| Motor | Familia | Receta | Estimación sustraída del Mix |
|---|---|---|---|
| SDV | Reverb Removal | `rr-b` (base) | B |
| SDV | Reverb Removal | `rr-a-minus-d`, `rr-m-minus-e` | A − D; M − E |
| SDV | Karaoke | `k-b`, `k-a-minus-c` | B; A − C |
| SDI | Karaoke | `k-e` (base), `k-c-plus-d` | E; C + D |
| SDI | Reverb Removal | `rr-e`, `rr-d-plus-c` | E; D + C |

C en Reverb Removal es el componente reverberante y puede contener aportes no vocales; D es voz seca. C en Karaoke son los coros y D la voz principal. Las letras se interpretan dentro de la familia y el modo. M − (M − E) conserva sus dos operaciones y su dependencia de E. El registro no declara que D + C sea una voz completa por el solo hecho de que ambos stems existan. La derivación Karaoke M − C − D, descrita en el diseño general, queda fuera del conjunto inicial solicitado.

BS-Roformer, Mel-Band RoFormer, BS PolarFormer y SubRoformer admiten el registro de salidas directas con receta `direct` y el identificador nativo del stem. Para SDV se requiere una estimación instrumental y para SDI una estimación vocal completa. La salida parcial o con semántica desconocida no se puede registrar como un componente completo.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3599afc157aeba886cc9a8478593e31a9ebe7fe93ddd0f88ea3103a84e32f126 -->

## Compuerta y elección

1. `operations_for` comprueba el ámbito, los roles, la trazabilidad y la geometría de lecturas completas; devuelve diagnósticos de incompatibilidad o de evidencia no acreditada. La operación contiene el Mix, la ruta, los operandos con su orden y signo y el intervalo de frames. Si la estimación es derivada, la resta final referencia esa operación como su segundo operando.
2. La vía sintética exige, para cada operación, un registro único de fixture con correspondencia a nivel de muestras, estructura, escala, polaridad y fase. Un intervalo, hash, configuración u operación distintos no satisfacen la compuerta. Estas declaraciones se reservan para datos de prueba explícitos; la clase no representa una acreditación operativa.
3. `decide_sdv` y `decide_sdi` evalúan las rutas de su propia rama. Una política válida pertenece al motor y a la ejecución, cita una referencia de revisión y enumera candidatos exactos de la decisión sin repetirlos. Solo puede seleccionarse la primera ruta admisible de esa lista. Una política inválida requiere revisión; si la lista válida no ofrece una ruta admisible, se requiere revisión cuando existen rutas admisibles fuera de ella y se devuelve abstención si no existe ninguna. Sin política, si no hay rutas admisibles se devuelve `ABSTENTION`. Solo se selecciona automáticamente la base (`SYNTHETIC_BASE`) si es la única ruta admisible. Una alternativa admisible única o cualquier conjunto con dos o más rutas admisibles requiere `REVIEW_REQUIRED`, incluso si incluye la base. El orden de los candidatos no altera esa decisión. El resultado conserva las evaluaciones y sus motivos.
4. `render_synthetic` solo ejecuta una decisión sintética admisible sobre bytes fixture float64 L/R cuyo hash y tamaño coinciden. Devuelve pares finitos, incluyendo valores fuera de ±1, sin ajuste ni recorte. Un fallo no devuelve resultados parciales. Esta utilidad de pruebas conserva su resultado en memoria; no es el render por bloques de producción.

<!-- /coderabbit-ai-generated:v1 -->

El consumidor puede adjuntar las referencias y estados nativos PRE/POST u otros registros MATA a una decisión. La capa no genera solicitudes ni altera estados. Ni la envolvente o *lag* de M2, ni una comparación de M4, ni un informe completo de M5 pueden autorizar una resta. El adaptador futuro deberá conservar los identificadores de artefactos, la configuración y las operaciones para enlazar esas referencias sin repetir mediciones.

## Pendientes para operar con audio

Se necesita acordar con Will y Cris el mecanismo independiente que verifica la compatibilidad muestra a muestra de los artefactos reales inmutables, la autoridad y alcance de las reglas de respaldo por rama y la confirmación de stems de cada checkpoint y modo. La implementación real necesita además un render por bloques, verificación y cierre de los archivos finales, integración mediante el contrato MATA y validación auditiva por objetivo. El residual, si se implementa, será diagnóstico. No hay consenso, ponderación, selección regional ni automatización perceptual en esta etapa.

## Prueba focalizada

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_sdv_sdi_engines.py' -v
```
