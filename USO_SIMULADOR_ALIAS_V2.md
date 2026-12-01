# Uso del simulador DRY RUN del crosswalk v2

El simulador `simular_alias_crosswalk_v2.py` estudia los cambios de atributos que resultarían de importar los 30 alias PC hacia sus destinos primarios PS3. Es una herramienta de análisis, no un importador.

## Archivos de entrada

Colocar junto al script:

- `EDIT01_PS3.bin`: EDIT01 PS3 auditado, sin modificar.
- `EDIT01_PC.bin`: EDIT01 PC de referencia auditado.
- `EDIT01_PC_EDITADO.bin`: copia de `EDIT01_PC.bin` editada en PES 2009 PC.
- `alias_crosswalk_v2_candidate.csv`: crosswalk de 30 filas.

No editar ni reemplazar los dos archivos de referencia. El EDIT01 editado debe ser una copia independiente.

## Ejecución

```bash
python simular_alias_crosswalk_v2.py --self-test
python simular_alias_crosswalk_v2.py
```

También se pueden indicar rutas explícitas:

```bash
python simular_alias_crosswalk_v2.py --ps3 EDIT01_PS3.bin --pc-baseline EDIT01_PC.bin --pc-edited EDIT01_PC_EDITADO.bin --crosswalk alias_crosswalk_v2_candidate.csv
```

## Salidas

- `alias_crosswalk_v2_dry_run.json`: resumen, hashes, CRC calculados, destinos y detalle completo de diferencias.
- `alias_crosswalk_v2_dry_run.csv`: una fila por atributo/destino con offsets y valores anterior/nuevo.

El CRC PS3 se calcula sobre buffers en memoria para dos escenarios:
1. Solo destinos primarios.
2. Destinos primarios más espejos activos, como escenario hipotético.

El segundo escenario es exclusivamente informativo. Ningún espejo se considera autorizado para importación.

## Reglas de seguridad

- No escribe ni reconstruye ningún binario EDIT01.
- Rechaza CRC, tamaño, cabecera, PID o slot inconsistentes.
- Comprueba que los 26 atributos del baseline coincidan con el destino PS3 actual antes de simular.
- Solo proyecta cambios en los 26 atributos `+0x76..+0x8F`.
- Nombres, plantillas, dorsales y otros campos PS3 permanecen intactos.
- Los cambios en registros PC fuera de los 30 slots del crosswalk se enumeran como no propagados.
- Los 9 espejos con referencia activa y coincidencia exacta se calculan como `mirror_preview_only`; no se incorporan al escenario primario.
- Todos los renglones del manifiesto deben seguir en `candidate_review` y `write_enabled=false`.

## Límites

La conversión matemática de los 26 bytes está cubierta por pruebas automatizadas. En consola solo está validado Attack (YAMASE 73→74); los otros 25 atributos siguen pendientes de validación individual. La simulación no sustituye la prueba de un solo jugador en una copia del EDIT01 y no autoriza escrituras masivas.
