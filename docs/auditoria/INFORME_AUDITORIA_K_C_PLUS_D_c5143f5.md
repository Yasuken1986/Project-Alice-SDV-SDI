# Auditoría focalizada: habilitación sintética de k-c-plus-d

**Dictamen final: PASS_LIMITED.** La ruta sintética implementa `M − (C + D)` con el orden L/R conservado, bajo la convención ya confirmada por la dirección. Se aprobaron los casos focalizados de procedencia, sustitución, revocación y controles de la ruta. No se encontraron defectos concretos en el alcance examinado. Esto no acredita procedencia física, validación auditiva ni procesamiento operativo de audio real.

## Identificación y alcance

- Repositorio `Yasuken1986/Project-Alice-SDV-SDI`, rama de implementación indicada `coderabbit/motor-orchestrator-v1`.
- Commit auditado [`c5143f552ff685a1daf825a15add85e4d1dd62f9`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/c5143f552ff685a1daf825a15add85e4d1dd62f9); padre directo `37c468e274cfe1b8e91767d6578ad04fd6091076`; [diff exacto](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/37c468e274cfe1b8e91767d6578ad04fd6091076...c5143f552ff685a1daf825a15add85e4d1dd62f9).
- La dirección estableció C = Vocals-Back / `vocal_backs`, D = Vocals-Lead / `vocal_leads`, E = Vocals-Full / `vocals_full`. Se toma como decisión del proyecto, no como resultado de una investigación documental o auditiva.
- Se inspeccionó el diff completo y únicamente las partes previas necesarias para verificar grafo, procedencia, ejecución y publicación. `git diff --stat` muestra tres archivos: `route_integration.py` elimina la guarda específica, `test_route_integration.py` cambia fixtures/tests y `ROUTE_INTEGRATION.md` documenta la habilitación. No se modificó la implementación durante la auditoría.

## Clasificación por aspecto

| Aspecto | Dictamen | Evidencia y alcance |
|---|---|---|
| Corrección algebraica y signos | **PASS** sintético | [`engines.py:54–61`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/engines.py#L54-L61) declara C `+1` y D `+1`; [`_plan:265–274`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/engines.py#L265-L274) forma `estimate-v1` y después `+M − estimate`. `_graph` coteja el plan y los pasos traducidos con el grafo canónico. Fixture exacto: M=(8,−10), C=(2,−1), D=(4,−6), resultado=(2,−3). |
| Canales | **PASS** sintético | [`numeric_executor.py:171–182`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/numeric_executor.py#L171-L182) acumula cada canal independientemente sin permutación; la prueba compara WAV estéreo asimétrico byte a byte. Otra prueba compara 4099 frames variables, incluidos los que cruzan el límite de bloque, contra una fórmula independiente L/R. |
| Integridad de procedencia | **PASS_LIMITED** | [`engines.py:234–253`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/engines.py#L234-L253) exige mismo `ModelRun` para ambos stems y candidato, roles, slots y referencias semánticas; [`route_adapter.py:114–177`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/route_adapter.py#L114-L177) vincula pasada, configuración, evidencia y fuentes con el Mix. El cambio de `pass_id` de D se rechaza antes de abrir archivos. Sustituir los bytes de D con los de otro stem se rechaza por autorización/integridad. Las pruebas acreditan coherencia de registros sintéticos, no origen físico real. |
| Conservación de rutas previas | **PASS_LIMITED** | El diff no modifica recetas ni cálculo; la prueba de cuatro rutas verifica resultados de `rr-b`, `rr-a-minus-d` y `k-e`, además de la nueva. `k-e` sigue usando E (`engines.py:60`), y las anteriores se comprobaron solo en fixtures seleccionados, no exhaustivamente. |
| Autorización, integridad, geometría y publicación | **PASS_LIMITED** | [`route_integration.py:103–134`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/route_integration.py#L103-L134) conserva comprobación de grafo, autorización, fijación verificada, cálculo revalidado y publicación. La ruta alternativa requiere política explícita (`branch_coordinator.py:78–79`). Pruebas focalizadas rechazan revocación anterior y posterior a carga, política que no permite alternativas, geometría incompatible y fallos de escritura/interrupción/link; la prueba de cuatro rutas comprueba no reemplazo. La publicación verifica WAV/hash y usa `os.link` sin reemplazo (`publication.py:277–296`). No es una auditoría integral de seguridad, cortes de energía ni de todos los sistemas de archivos. |
| Cobertura de pruebas | **PASS_LIMITED** | Los tests nuevos cubren fórmula, pasada incompatible, sustitución y revocación. La mutación de procedencia se hace sobre un plan preparado y comprueba rechazo por grafo inválido; no prueba todas las combinaciones de procedencia o todos los modos de sustitución. Se añadieron ensayos temporales para la nueva ruta, sin cambiar el repositorio auditado. |
| `execute()` público | **PASS** estático; **NOT_VERIFIED** dinámico | [`numeric_executor.py:47–51`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/c5143f552ff685a1daf825a15add85e4d1dd62f9/alice_sdv_sdi/numeric_executor.py#L47-L51) devuelve incondicionalmente `ABSTENTION` y no cambia en el diff. No se invocó durante esta auditoría. |
| Audio real y validación auditiva | **NOT_VERIFIED** | No se ejecutó MVSEP ni se usaron canciones o archivos del usuario; no se infiere compatibilidad de producción, Android ni validez acústica. |

## Pruebas ejecutadas

Entorno: Linux x86_64 `6.1.158+`, Python 3.11.2, cryptography 45.0.7, SoundFile 0.13.1, libsndfile 1.2.2, NumPy 2.2.6. Commit exportado con `git archive` a carpeta temporal; únicamente datos sintéticos.

Tres tests existentes, **3/3 OK**:

```sh
git archive c5143f552ff685a1daf825a15add85e4d1dd62f9 | tar -x -C "$DIR"
cd "$DIR"
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v \
  test_route_integration.RouteIntegrationTests.test_four_routes_publish_exact_asymmetric_float32 \
  test_route_integration.RouteIntegrationTests.test_karaoke_derived_route_rejects_incompatible_provenance \
  test_route_integration.RouteIntegrationTests.test_karaoke_derived_route_rejects_substituted_stem_and_revoked_evidence
```

Cinco pruebas adicionales temporales, **5/5 OK**: tres tests existentes se dirigieron exclusivamente a `k-c-plus-d` mediante una subclase del fixture; otros dos comprueban política alternativa denegada y 4099 frames L/R variables. En un primer intento el test de política usó por error el atributo inexistente `branch_policy` del fixture y arrojó `AttributeError`; se corrigió el arnés temporal a `reviewed` y se repitieron los cinco con resultado OK. No fue un fallo de implementación ni se ocultó una prueba fallida.

Reproducción de los cinco desde la exportación con las dependencias indicadas:

```sh
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import struct, unittest
from dataclasses import replace
import soundfile
from test_route_integration import RouteIntegrationTests
from alice_sdv_sdi.route_integration import _run_synthetic_route, RouteIntegrationError
from alice_sdv_sdi.trusted_host import TrustedHost
from alice_sdv_sdi.wav_adapter import _header
class KaraokeAudit(RouteIntegrationTests):
    def fixture(self, recipe, overrides=None, frames=8):
        return super().fixture('k-c-plus-d', overrides, frames)
    def test_deny_alternative(self):
        route, registry, target = self.fixture('k-c-plus-d')
        registry.reviewed = replace(registry.reviewed, allow_alternative=False)
        with self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
            _run_synthetic_route(route, TrustedHost(registry), target)
        self.assert_clean(target)
    def test_varying_frames_across_block_boundary(self):
        frames = 4099
        def generate(fn):
            values = [fn(i) for i in range(frames)]
            return _header(frames*8) + b''.join(struct.pack('<ff', *v) for v in values), values
        m, mv = generate(lambda i: (float((i%7)-3), float((i%11)-5)))
        c, cv = generate(lambda i: (float((i%3)-1), float((i%5)-2)))
        d, dv = generate(lambda i: (float((i%5)-2), float((i%7)-3)))
        route, registry, target = self.fixture('k-c-plus-d', {'mix':m, 'k-C':c, 'k-D':d}, frames)
        result = _run_synthetic_route(route, TrustedHost(registry), target)
        with soundfile.SoundFile(result.path) as f:
            output = bytes(f.buffer_read(frames, dtype='float32'))
        expected = b''.join(struct.pack('<ff', mv[i][0]-(cv[i][0]+dv[i][0]),
                                        mv[i][1]-(cv[i][1]+dv[i][1])) for i in range(frames))
        self.assertEqual(output, expected)
names = ('test_revocation_after_loading_wav_stops_before_calculation',
         'test_wrong_mix_geometry_does_not_publish',
         'test_write_failure_interruption_and_link_failure_roll_back',
         'test_deny_alternative', 'test_varying_frames_across_block_boundary')
suite = unittest.TestSuite(KaraokeAudit(name) for name in names)
if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(): raise SystemExit(1)
PY
```

## Hallazgos y reservas

No hay **FAIL** confirmado en el alcance; las limitaciones son las indicadas en la tabla. La autorización y evidencia de las pruebas son sintéticas, con firmas y política de fixture: no se afirma que exista autenticación operativa. Un resultado matemáticamente correcto no prueba calidad de separación ni audición. La publicación sigue condicionada por el filesystem y las reservas previas sobre durabilidad; no se realizó un nuevo ensayo de apagón. No se ejecutó la suite general, `execute()` público, ni archivos reales. El siguiente paso corresponde a la dirección: decidir si este respaldo sintético es suficiente para la fase actual; no habilita por sí solo pruebas con audio real ni autoriza cambios adicionales.
