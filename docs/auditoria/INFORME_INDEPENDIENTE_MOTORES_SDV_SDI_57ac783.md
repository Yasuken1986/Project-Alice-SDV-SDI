# Auditoría independiente: primera estructura modular SDV/SDI

**Fecha:** 2026-12-21  
**Commit auditado:** [`57ac783493913c718bd5539a6f4ea81e8be482db`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/57ac783493913c718bd5539a6f4ea81e8be482db)  
**Rama objetivo observada:** `coderabbit/project-collaboration-kickoff/87b1f3e1`, que apuntaba al commit indicado.  
**Método:** lectura directa de los objetos Git y ejecución independiente sobre una exportación temporal del árbol exacto; no se consultó como evidencia ningún informe de CodeRabbit. El presente informe se publica en una rama distinta, sin modificar los archivos auditados.

## Alcance y archivos examinados

- [`alice_sdv_sdi/engines.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/57ac783493913c718bd5539a6f4ea81e8be482db/alice_sdv_sdi/engines.py), incluida `_decide`, planificación, compuerta y render sintético.
- [`tests/test_sdv_sdi_engines.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/57ac783493913c718bd5539a6f4ea81e8be482db/tests/test_sdv_sdi_engines.py).
- [`alice_sdv_sdi/README.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/57ac783493913c718bd5539a6f4ea81e8be482db/alice_sdv_sdi/README.md).

No se ejecutaron modelos MVSEP, no se procesó audio real ni se reabrió el contrato MATA. Esta auditoría no repite investigaciones generales de carga, frecuencia de muestreo, canales o alineación. No cubre todos los posibles datos malformados, consumidores ni integraciones futuras.

## Hallazgos estáticos

1. **Dirección y recetas.** `RECIPES` (líneas 54–64) define para SDV estimaciones instrumentales y para SDI estimaciones vocales; `_plan` construye en ambos casos `M − estimación` (265–274). Las nueve rutas registradas son:

| Motor | Familia | Ruta | Estimación restada |
|---|---|---|---|
| SDV | Reverb Removal | rr-b | B instrumental |
| SDV | Reverb Removal | rr-a-minus-d | A restaurado − D voz seca |
| SDV | Reverb Removal | rr-m-minus-e | M − E voz completa |
| SDI | Reverb Removal | rr-e | E voz completa |
| SDI | Reverb Removal | rr-d-plus-c | D voz seca + C reverberante |
| SDI | Karaoke | k-e | E voz completa |
| SDI | Karaoke | k-c-plus-d | C coros + D voz principal |
| SDV | Karaoke | k-b | B instrumental |
| SDV | Karaoke | k-a-minus-c | A instrumental con coros − C coros |

   Los signos y roles corresponden a la tabla del README y a los casos sintéticos. `rr-m-minus-e` conserva las dos operaciones; no se simplifica algebraicamente la ejecución. La interpretación de C y D está separada por familia. `rr-d-plus-c` exige además referencia semántica de la estimación derivada; esto no demuestra por sí solo que C sea exclusivamente vocal.
2. **Complementos.** Las cuatro familias `BS_ROFORMER`, `MEL_BAND`, `BS_POLARFORMER` y `SUBROFORMER` aceptan `direct` con un stem instrumental para SDV o vocal completo para SDI (65–66, 214–225, 249–253); la correspondencia real del stem es una declaración de entrada, no una inferencia verificada por el motor.
3. **Ámbito y procedencia.** `_plan` compara `Run` y `ModelRun` completos, valida los campos declarados, el hash de configuración y `add_opt2` de Karaoke, y rechaza slots repetidos, roles incorrectos y referencias semánticas ausentes (234–253). Esto bloquea diferencias **representadas en metadatos**, no demuestra que esos metadatos o referencias correspondan a la procedencia real de los bytes. La integridad de bytes fixture se verifica al renderizar, no la autenticidad de la procedencia.
4. **MATA y abstención.** Las referencias MATA se conservan como observaciones y no intervienen en `_assess` ni acreditan operaciones (163–170, 279–314, 322–332). Se exige evidencia sintética específica por operación; formatos que no sean el fixture sintético declarado permanecen sin acreditación operativa. Sin ruta admisible se devuelve abstención. La evidencia es una atestación suministrada externamente; el módulo no establece por sí mismo la verdad física de dichas declaraciones.
5. **Selección con política.** Tras rechazar IDs de candidatos duplicados, `_decide` valida ámbito de motor y ejecución, referencia no vacía, IDs preferidos únicos y coincidencia completa de cada candidato preferido con uno de la decisión (334–346). Itera `policy.preferred` en su propio orden (347–351), no en el de `candidates`. El agotamiento devuelve revisión si existe alguna ruta admisible fuera de la política, o abstención si no la hay; nunca selecciona una base externa (352–353).
6. **Sin política.** Con una sola base admisible, se selecciona automáticamente incluso si hay alternativas no base admisibles; sin base única, cualquier ruta admisible lleva a revisión (354–359). Este comportamiento coincide con el README y con una prueba del repositorio. Si el requisito «varias alternativas admisibles sin política» pretendiera exigir revisión también cuando coexiste una base única con alternativas, existe una ambigüedad de especificación y la implementación no cumpliría esa interpretación más estricta. Debe decidirse explícitamente antes de cambiarla; no se afirma aquí que sea un defecto inequívoco.

## Comprobaciones independientes y defectos

La prueba existente verifica las nueve fórmulas, los complementos en ambos motores, MATA, procedencia declarada y casos de selección. Además, se ejecutó un pequeño experimento independiente, en memoria, usando los constructores sintéticos de la suite:

- Con tres candidatos admisibles y política `(k-b, rr-b)`, las listas de entrada `(rr-b, k-b, direct)` y `(direct, rr-b, k-b)` seleccionaron ambas `k-b` (`SYNTHETIC_ROUTE`).
- Sin política, dos alternativas admisibles sin base produjeron `REVIEW_REQUIRED` y ninguna selección. Con base admisible única y alternativas admisibles, ambas permutaciones seleccionaron `rr-b` (`SYNTHETIC_BASE`), confirmando la ambigüedad indicada.
- Un ID de candidato duplicado produjo `ABSTENTION` sin selección.

**Defectos inequívocos reproducibles dentro del alcance:** ninguno identificado. Esto no constituye prueba de ausencia de defectos. Los controles de procedencia y semántica dependen de datos declarados y no equivalen a autenticación independiente.

## Resultado real de pruebas sintéticas

Se exportó el árbol del commit a un directorio temporal y se ejecutó allí exactamente:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_sdv_sdi_engines.py' -v
```

- **11 pruebas ejecutadas, 11 aprobadas, 0 fallidas, 0 errores, 0 omitidas**; salida final `Ran 11 tests in 0.009s` y `OK`. Los subtests están incluidos en esos 11 métodos, no se contabilizan como pruebas adicionales.
- **Python 3.11.2; Linux 6.1.158+ x86_64.** Se deshabilitó la escritura de bytecode y se eliminó la exportación temporal tras la ejecución.
- No aparecieron advertencias ni excepciones inesperadas. Las excepciones esperadas por pruebas negativas fueron capturadas por `assertRaisesRegex`.
- Ejecución independiente real, no mera revisión de un informe previo. Las comprobaciones adicionales anteriores se ejecutaron separadamente; no forman parte del recuento de 11 pruebas.

## Limitaciones y dictamen separado

- **Revisión estática:** favorable con reservas. La estructura y las restricciones de selección examinadas son coherentes con el README; queda por aclarar la interpretación de múltiples rutas sin política y no se verifica la veracidad externa de los metadatos.
- **Pruebas sintéticas:** favorables para los casos ejecutados; no prueban exhaustividad ni calidad sonora. Las muestras y las evidencias son fixtures declarados, no audio real.
- **Preparación para la siguiente etapa:** apta para revisión y desarrollo posterior controlado, no para operación productiva. Quedan pendientes la aclaración de selección, verificación independiente de compatibilidad real y procedencia, autoridad de políticas, semántica de checkpoints/modos y validación de la futura integración/render.
- **Validación con audio real:** **NO REALIZADA**. No se declara ganador ni validación para producción.
