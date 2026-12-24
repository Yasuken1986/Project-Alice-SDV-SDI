<!-- coderabbit-ai-generated:v1 -->

# Hito 8.7 — Del catálogo por canción al ensayo dual

El anfitrión crea `handle = start_song_host(settings)` al arrancar. Después llama a `handle(run, model_runs, stems, derivations=(), sdv=..., sdi=...)`. Cada argumento de rama es un `SongBranch(review=TrustedBranchInput(...), planning=orchestrator.BranchInput(...))`. El resultado conserva el catálogo completo de `build_catalog` con sus omisiones y motivos. Una rama omitida devuelve `None`. Cada rama solicitada usa su selector original con las evaluaciones de esa rama; una política o una recomendación no elige el SHA.

## Correspondencia verificable

- Sin SHA, H8.6 presenta la revisión H2 de la canción sin grafo ni recibos. Las propuestas pueden estar sin enlazar: `PRESENT_ALTERNATIVES` o `ABSTAIN` describe H2, no sustituye la decisión individual del motor.
- Con SHA explícito se exige un grafo V2 original y el informe H2 existente. Se cotejan canción, ejecución, Mix, hash y geometría. Cada hoja se vincula a una única evaluación individual sintética admisible por receta, slot, rol, fuente, hash, semántica declarada, pasada, modelo y configuración. Se devuelve el ID de cada candidato en orden base, auxiliar. Solo se enlazan RR B o Karaoke E y, opcionalmente, un auxiliar directo. Las derivaciones se conservan en el catálogo.
- El slot de la receta corresponde a Source.slot; el nombre nativo lo verifica H8.2 contra H2. Se exige el identificador exacto del modelo y el modo de configuración según route_adapter (add_opt2 como texto para Karaoke). Sin modo verificable, no hay enlace. Los hashes del registro sintético deben corresponder a los arrays H8.2, nunca se equipara el hash de un archivo a uno de muestras.
- H8.5/H8.2 comprueban plan, grafo, procedencia declarada, coeficientes y evidencia de arrays. Ni Candidate ni Decision contienen todos esos datos. Los debe aportar el llamador por separado. Una evidencia individual no acredita el consenso. CALCULABLE solo describe aritmética sintética.

## Límite de confianza

H8.6 permite la vista previa sin selección. Su ruta explícita puede alcanzar H5 Preflight.check → H4 Controller.check → consensus.evaluate incluso sin inventario ni recibos cuando existe un perfil. Para respetar la prohibición de S06, H8.7 detiene esa parte: la selección usa únicamente el ensayo en memoria de H8.5 y devuelve confianza BLOCKED, sin preflight. Los recibos y aprobaciones se rechazan. No hay inventario, permisos, ejecutor ni publicación de audio. Una futura verificación completa requeriría autorizar S06 o disponer de una interfaz original de comprobación previa que se detenga antes de esa llamada.

## Pruebas

`python -B -m unittest discover -s tests -p test_synthetic_song.py -v`. Para incluir los dos casos con contratos originales, usar la [composición de checkouts](FRONTERA_CONFIANZA_SINTETICA.md#pruebas) con H6 en `7571e29ba5d827aefa52898ce0cdbc23ae520297` y módulo `test_synthetic_song`. Solo fixtures y claves efímeras.
