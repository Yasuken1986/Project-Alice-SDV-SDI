# Auditoría focalizada: contrato de descriptor de solo lectura

**Dictamen: RESUELTO CON RESERVAS.** El defecto anterior queda corregido para un flujo de archivo cuyo `fileno()` representa el descriptor efectivo, bajo el contrato de registro confiable: `O_RDWR` y `O_WRONLY` se rechazan antes de leer o copiar, incluso si un wrapper de Python dice `rb`; si no se puede consultar el modo, se rechaza. La reserva concreta es de plataforma y confianza: la comprobación requiere `fcntl` y confía en la correspondencia entre `fileno()` y las operaciones del flujo; no acredita flujos o registros arbitrarios y engañosos ni Android.

## Identificación y alcance

- Repositorio `Yasuken1986/Project-Alice-SDV-SDI`, rama de implementación declarada `coderabbit/motor-orchestrator-v1`.
- Commit auditado [`37c468e274cfe1b8e91767d6578ad04fd6091076`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/37c468e274cfe1b8e91767d6578ad04fd6091076), padre `f126c665bf3689983eced7530ae03bfdb5b30a51`; [diff exacto](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/f126c665bf3689983eced7530ae03bfdb5b30a51...37c468e274cfe1b8e91767d6578ad04fd6091076).
- Hallazgo anterior: [informe Arena f126c66](INFORME_AUDITORIA_MEMORIA_RUTAS_f126c66.md), publicado en `79c9ee3292f6c21acb897dae77340fbb95bf89a9`.
- Inspección limitada a [`_verify_file`, trusted_host.py:61–92](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/37c468e274cfe1b8e91767d6578ad04fd6091076/alice_sdv_sdi/trusted_host.py#L61-L92), [`test_file_descriptor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/37c468e274cfe1b8e91767d6578ad04fd6091076/tests/test_file_descriptor.py) y el [cambio documental](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/37c468e274cfe1b8e91767d6578ad04fd6091076/alice_sdv_sdi/ROUTE_INTEGRATION.md#L9). Se comprobó el inventario completo del diff, no se reauditaron otros módulos.

## Hallazgos confirmados

| Comprobación | Resultado y evidencia |
|---|---|
| Descriptor real `O_RDONLY` | **PASS:** aceptado y snapshot idéntico, test `test_read_only_descriptor_creates_verified_snapshot`. |
| `O_RDWR` ordinario y envuelto como `rb` | **PASS:** ambos rechazados, test `test_read_write_descriptor_is_rejected_even_with_read_only_wrapper`. El wrapper `os.fdopen(os.open(path, os.O_RDWR), 'rb')` conserva el descriptor real `O_RDWR`. |
| `O_WRONLY` | **PASS:** rechazado, test `test_write_only_descriptor_is_rejected`. |
| Fallo de `F_GETFL` y ausencia de `fcntl` | **PASS:** `OSError` simulado y ausencia simulada del módulo producen `ValueError`, tests específicos. Son simulaciones en Linux, no ejecuciones en otra plataforma. |
| Orden del rechazo de modo | **PASS:** líneas 63–73 comprueban `F_GETFL` y modo antes de `seek`, `read` y `snapshot.write` (líneas 79–89). Los tests negativos comprueban snapshot vacío. Esto se refiere al rechazo por modo/consulta: ante hash incorrecto, el código puede haber escrito en el snapshot antes de detectar el fallo. |
| Validaciones previas | **PASS:** no cambian `fstat`, archivo regular, `0 < tamaño <= 100.000.000`, referencia exacta, lectura completa y SHA-256 (líneas 74–91); tests cubren referencia/hash, y una prueba adicional cubre directorio, vacío y tamaño excesivo. |
| Vía alternativa | **PASS en el alcance del contrato:** dentro de `_verify_file` la comprobación es incondicional y precede a lectura/copia; no hay fallback de lectura si falla. El inventario del diff muestra que no se modificó el código de rutas/autorización ni las fórmulas. **No se ha examinado exhaustivamente el resto del repositorio para afirmar que ninguna ruta distinta pueda existir**, ni se ha probado resistencia a un registro que mienta sobre su descriptor. |
| Documentación | **PASS con alcance:** la línea 9 describe fielmente la consulta y el rechazo antes de leer/copiar, incluido el fallo seguro sin consulta. La disponibilidad real de `fcntl` en todas las plataformas no se afirma ni se probó. |

El diff entre los commits modifica exactamente `alice_sdv_sdi/trusted_host.py`, `alice_sdv_sdi/ROUTE_INTEGRATION.md` y añade `tests/test_file_descriptor.py`. El único cambio ejecutable es la guarda del descriptor en `_verify_file`; el texto nuevo no altera rutas, fórmulas ni autorización. En este alcance no se encontró otro defecto confirmado.

## Pruebas ejecutadas

Se exportó el commit exacto con `git archive` a un directorio temporal. Entorno: Linux `6.1.158+ x86_64`, Python `3.11.2`, `cryptography 51.0.1`. Los archivos eran pequeños y sintéticos, salvo el archivo disperso de tamaño lógico 100.000.001 bytes de la prueba de límite; no contiene audio.

```sh
git archive 37c468e274cfe1b8e91767d6578ad04fd6091076 | tar -x -C "$DIR"
cd "$DIR"
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_numeric_audit/bin/python -m unittest discover -s tests -p test_file_descriptor.py -v
```

**Resultado:** 6 tests, **OK**. El ejecutable indicado es el entorno virtual local; para reproducir en otro equipo se puede sustituir por un Python 3.11 con `cryptography` instalado. Las pruebas verifican que el snapshot permanezca vacío en los rechazos de acceso y referencia; la prueba de hash se ejecutó sin snapshot.

**Prueba adicional focalizada**, necesaria porque los seis tests nuevos no ejercitan tipo regular ni extremos del tamaño: 1 test, tres subcasos **OK**, directorio, archivo vacío y archivo disperso de `MAX_INPUT_BYTES + 1`, rechazados antes de `seek`, lectura o copia. Se ejecutó únicamente en la exportación temporal y no modifica código. Reproducción equivalente desde la raíz exportada:

```sh
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, os
from alice_sdv_sdi.compatibility_gate import Artifact
from alice_sdv_sdi.trusted_host import _verify_file, MAX_INPUT_BYTES
with TemporaryDirectory() as d:
    empty = Path(d) / 'empty'; empty.touch()
    big = Path(d) / 'big'
    with big.open('wb') as f: f.truncate(MAX_INPUT_BYTES + 1)
    artifact = Artifact('id', hashlib.sha256(b'').hexdigest(), 'ref')
    for label, path in [('directory', Path(d)), ('empty', empty), ('oversize', big)]:
        @contextmanager
        def opened(_):
            fd = os.open(path, os.O_RDONLY)
            class Stream:
                def fileno(self): return fd
                def seek(self, *a): raise AssertionError('unexpected seek')
                def read(self, *a): raise AssertionError('unexpected read')
            try: yield 'ref', Stream()
            finally: os.close(fd)
        registry = type('Registry', (), {'open_artifact': staticmethod(opened)})()
        snapshot = BytesIO()
        try: _verify_file(registry, artifact, snapshot)
        except ValueError as e: assert str(e) == 'expected nonempty input file within 100 MB'
        else: raise AssertionError(label + ' accepted')
        assert snapshot.getvalue() == b''
        print(label, 'rechazado antes de lectura/copia')
PY
```

## Limitaciones, riesgos residuales y exclusiones

- Un sistema sin `fcntl` o con `F_GETFL` no disponible no puede usar esta vía: falla cerrado, no es compatibilidad demostrada. Android y otros sistemas no fueron ensayados.
- `fileno()` es suministrado por el flujo del registro confiable; el código no demuestra que un objeto arbitrario u host deshonesto lea del mismo descriptor que devuelve. No se ha reproducido ni atribuido un ataque dentro del modelo de confianza. `O_RDONLY` tampoco impide por sí mismo que otro descriptor o proceso modifique el mismo archivo; el hash comprueba los bytes leídos, no garantiza inmutabilidad global del filesystem.
- La inspección y los tests cubren la función y el diff, no una revisión integral de rutas alternativas en otros módulos, autorización, concurrencia, memoria, audio real ni seguridad general. No se repitieron RSS ni suites generales; no se ejecutó `execute()` público, `k-c-plus-d`, MVSEP ni canciones. Una aprobación sintética no acredita audio real ni Android.
