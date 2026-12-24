<!-- coderabbit-ai-generated:v1 -->

# Hito 7.2 · Importar la evidencia descriptiva de Elis

Desde la raíz del repositorio, con NumPy según [las dependencias de MATA](../../mata/requirements.txt):

```sh
python -B -m alice_sdv_sdi.elis_mata_import \
  --dossier docs/validacion/elis-prueba-b/dossier-integrado.json \
  --review evidencia/elis/elis-prueba-b-revision-tecnica.json \
  --inventory evidencia/elis/inventario_tecnico_elis.json \
  --characterization evidencia/elis/MATA_caracterizacion_Elis.json \
  --summary evidencia/elis/MATA_RESUMEN_Elis.json \
  --csv evidencia/elis/MATA_tramos_Elis.csv \
  --output /tmp/elis-mata-descriptivo.json
```

La salida debe ser un JSON nuevo. El adaptador solo lee los seis documentos; las rutas de fuentes se cotejan de forma léxica bajo la raíz declarada. Verifica los hashes **registrados**, no los bytes de audio. Usa los registros completos para reconstruir M1/M3 y consolidarlos en M5 como `declared_real`. `inputs` y `source_links` conservan las huellas de los documentos, los punteros y la procedencia guardada. Una fuente sin medición permanece sin `read` ni `analysis`. Las discrepancias en registros presentes se rechazan.

`historical_mix_profile` conserva la caracterización y el resumen con su método original y contrasta las columnas CSV con el JSON sin incorporar otra copia de los tramos. La asociación de ese perfil al Mix se respalda por nombre y geometría; no hay una huella independiente del audio medido en el perfil. Las mediciones originales, el perfil histórico y el estado de evidencia operativa permanecen separados.

La vista SDV usa `rr_b` y la SDI usa `k_e` como referencias descriptivas. Ambos resultados son `ABSTAIN`. El adaptador no ejecuta M2, M4 o S06 ni importa evidencia sintética. Los dominios y la procedencia declarados por los documentos no autentican su origen. La salida siempre mantiene en falso generación y ejecución.

Pruebas: `python -B -m unittest discover -s tests -p 'test_elis_mata_import.py' -v`.
