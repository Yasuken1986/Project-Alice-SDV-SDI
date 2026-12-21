# Auditoría independiente focalizada — corrección 5C

**Fecha:** 2026-12-21  
**Commit auditado:** [`eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d).  
**Padre de implementación comprobado:** [`8558ed2e2405974c332cdd19efd42f2b1472974f`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/commit/8558ed2e2405974c332cdd19efd42f2b1472974f).  
**Diff de corrección:** https://github.com/Yasuken1986/Project-Alice-SDV-SDI/compare/8558ed2e2405974c332cdd19efd42f2b1472974f...eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d  
**Auditoría previa:** [informe Arena de 5C](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/0ff8f5f39adeca8b2069b06f47c78ac607df2060/docs/auditoria/INFORME_AUDITORIA_ARENA_ETAPA_5C_8558ed2.md).  
**Base y padre de publicación en Arena:** `0ff8f5f39adeca8b2069b06f47c78ac607df2060`, rama `arena/6de41c04-project-alice-sdv-sdi`.

## Dictamen: APROBADA

Los cuatro puntos acordados se consideran resueltos **dentro de la composición sintética auditada**. La suite 5C ejecutada independientemente aprobó **12/12**, una prueba focalizada adicional de reinicio tras revocación aprobó **1/1** y las reproducciones independientes rechazaron alteración de muestras, intercambio L/R, contenido rehasheado, intento distinto y resultado parcial. La revocación durante la ejecución permitió terminar la ejecución ya iniciada y bloqueó la siguiente, conforme a la política indicada.

**Defectos reproducibles pendientes dentro de este alcance: ninguno identificado.** La aprobación no convierte el arnés de pruebas en un anfitrión operativo ni autoriza audio real o MVSEP. No se exige seguridad frente a código que controla el proceso ni persistencia, según el alcance solicitado.

## Alcance, archivos y método

Se inspeccionó el diff del commit exacto y estos cinco archivos modificados:

1. [`alice_sdv_sdi/numeric_executor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/alice_sdv_sdi/numeric_executor.py).
2. [`alice_sdv_sdi/NUMERIC_EXECUTOR.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/alice_sdv_sdi/NUMERIC_EXECUTOR.md).
3. [`alice_sdv_sdi/SYNTHETIC_END_TO_END.md`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/alice_sdv_sdi/SYNTHETIC_END_TO_END.md).
4. [`tests/test_numeric_executor.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/tests/test_numeric_executor.py).
5. [`tests/test_synthetic_end_to_end.py`](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/tests/test_synthetic_end_to_end.py).

Se exportó el árbol exacto a un directorio temporal, eliminado después; se utilizaron exclusivamente WAV generados y datos sintéticos. Los resultados de ejecución indicados son **observados por Arena**, no resultados declarados por CodeRabbit. No se modificó la implementación ni se publicaron correcciones. Este informe es el único archivo nuevo de la auditoría.

## A. Integridad de entrada

**Inspección estática:** `SyntheticPipeline.prepare()` guarda `result.data` como bytes en un diccionario local y devuelve una vista `MappingProxyType`; la lectura WAV verifica previamente el hash y número de frames ([líneas 51–71](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/tests/test_synthetic_end_to_end.py#L51-L71)). La composición convierte esos bytes a pares float32 y coteja cada bloque con el intervalo correspondiente de la instantánea antes de entregarlo al simulador ([líneas 101–117](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/tests/test_synthetic_end_to_end.py#L101-L117)).

**Ejecución independiente:** sustituir la muestra izquierda por `L+10` en bloques de la fuente y, separadamente, intercambiar `(L,R)` por `(R,L)` produjeron `Rejected: ('execute', 'ABSTENTION')`; en ambos casos se abortó el staging y no hubo publicación. Alterar la referencia de Mix en el registro antes de autorizar produjo `ABSTENTION` y ninguna publicación. La prueba 5C también verificó que un cambio de referencia durante la ejecución no sustituye la instantánea ya tomada.

**Límite:** el vínculo bloque/instantánea está implementado en el **arnés de prueba**, no como garantía de un futuro anfitrión operativo. La política acordada permite que cambios posteriores al inicio no cancelen retroactivamente una ejecución ya autorizada. No se demuestra resistencia frente a código que controla el proceso.

## B. Integridad de publicación

**Inspección estática:** al terminar `_simulate`, el arnés exige staging completo, toma los bloques del staging cerrado y construye la propuesta con el recibo y la ruta originales. Compara cualquier propuesta con ese objeto mediante `_exact` antes de llamar a `publish`, y verifica contenido, hash, intento, recibo y resultado almacenado después ([líneas 117–138](https://github.com/Yasuken1986/Project-Alice-SDV-SDI/blob/eda2bfff2d45c5802c9c13c2df8cde4ffb5ca81d/tests/test_synthetic_end_to_end.py#L117-L138)).

**Ejecución independiente:** sustituir el contenido por ocho pares `(42,-42)` y recalcular su hash fue rechazado con `publish: proposal differs from executed result`; reemplazar el intento por `other-attempt` produjo el mismo rechazo. Una propuesta con un único frame y hash recalculado también se rechazó; en los tres casos el destino permaneció vacío. La suite verificó además limpieza ante fallos/interrupciones y conservación del destino existente.

**Límite:** la comparación es una propiedad de la composición sintética, no una afirmación de que `publish()` aislado autentique la relación entre recibo y bytes. No existe publicación operativa ni transacción conjunta con el WAV temporal de verificación; esas limitaciones están fuera del alcance acordado.

## C. Conservación estéreo

Las nuevas señales de prueba generan resultados L y R asimétricos. En ejecuciones independientes `rr-b` produjo primer frame `(-1.0,-3.0)` y `k-e` `(-2.0,-6.0)`; los ocho frames de cada resultado tenían canales diferentes. La sustitución de bloques por canales intercambiados se rechazó antes del cálculo, sin publicación. La suite compara el resultado con una expectativa construida leyendo de nuevo los WAV sintéticos. Esto verifica las rutas y datos probados, no calidad acústica ni comportamiento con música real.

## D. Revocación por ejecución

**Inspección estática:** `_simulate` vuelve a validar la autorización al iniciar; el diff elimina la revalidación final. Conforme a la política acordada, la ausencia de esa revalidación final **no se considera defecto**.

**Ejecución independiente:** se revocó una evidencia durante la lectura. La ejecución ya iniciada terminó con `PUBLISHED_SYNTHETIC`; inmediatamente después se intentó otra llamada `_simulate` usando la misma autorización, ruta, coordinador y política. La segunda devolvió `ABSTENTION` y abrió **cero** sesiones de staging. La prueba focalizada del ejecutor también confirmó este comportamiento; la suite 5C comprueba revocación previa y posterior al cálculo.

## Pruebas ejecutadas por Arena

Entorno: Python **3.11.2**, Linux **6.1.158+ x86_64**, entorno virtual temporal con `cryptography==51.0.1` según la dependencia declarada. Comandos desde el árbol exportado:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/alice_5c_audit_env/bin/python -m unittest discover -s tests -p 'test_synthetic_end_to_end.py' -v
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 /tmp/alice_5c_audit_env/bin/python -m unittest -v test_numeric_executor.ExecutorTests.test_revocation_during_execution_blocks_only_next_attempt
```

- Suite 5C: `Ran 12 tests in 0.328s`, `OK`; **12 aprobadas, 0 fallidas, 0 errores, 0 omitidas**.
- Prueba específica del ejecutor: `Ran 1 test in 0.003s`, `OK`; **1 aprobada, 0 fallidas, 0 errores, 0 omitidas**.
- Experimentos independientes adicionales: ejecuciones positivas de ambas ramas; sustitución de muestras y de canales; cambio de referencia antes de ejecutar; sustitución de bytes con hash recalculado, intento y salida parcial; revocación durante ejecución y segundo intento con autorización anterior. Resultados descritos arriba. Estos experimentos no se suman al recuento de unittest.
- Sin advertencias ni excepciones inesperadas; las excepciones `Rejected` descritas son resultados esperados y fueron comprobadas. No se repitieron suites históricas no relacionadas.

## Limitaciones y cierre

El recorrido se ejecutó con fixtures, claves efímeras, reloj controlado y publicación en memoria. El WAV temporal es generado por la prueba y no constituye audio real de usuario. El control de asociación entre datos y recibo vive en el arnés; no acredita autenticación o publicación operativa futuras. No se procesaron canciones, WAV/FLAC de usuarios ni se ejecutaron modelos MVSEP. No se modificaron contratos, rama principal ni rama de CodeRabbit. La corrección 5C se acepta para el alcance sintético y la política de revocación por ejecución especificada.
